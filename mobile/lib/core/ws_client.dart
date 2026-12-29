import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'config.dart';

typedef WsEventCallback = void Function(String event, Map<String, dynamic> data);

class UserWebSocketClient {
  WebSocketChannel? _channel;
  StreamSubscription<dynamic>? _sub;
  Timer? _retryTimer;
  bool _disposed = false;

  void connect(String userId, WsEventCallback onEvent) {
    _disposed = false;
    _open(userId, onEvent);
  }

  void _open(String userId, WsEventCallback onEvent) {
    if (_disposed) return;
    try {
      final uri = Uri.parse('${AppConfig.wsBaseUrl}/ws/user/$userId');
      _channel = WebSocketChannel.connect(uri);
      _sub = _channel!.stream.listen(
        (raw) {
          try {
            final parsed = jsonDecode(raw.toString()) as Map<String, dynamic>;
            final event = parsed['event']?.toString() ?? '';
            final data = parsed['data'] is Map
                ? Map<String, dynamic>.from(parsed['data'] as Map)
                : <String, dynamic>{};
            if (event.isNotEmpty) onEvent(event, data);
          } catch (_) {
            // ignore malformed frame
          }
        },
        onError: (_) => _scheduleRetry(userId, onEvent),
        onDone: () => _scheduleRetry(userId, onEvent),
      );
    } catch (_) {
      _scheduleRetry(userId, onEvent);
    }
  }

  void _scheduleRetry(String userId, WsEventCallback onEvent) {
    if (_disposed) return;
    _retryTimer?.cancel();
    _retryTimer = Timer(const Duration(seconds: 3), () => _open(userId, onEvent));
  }

  void dispose() {
    _disposed = true;
    _retryTimer?.cancel();
    _sub?.cancel();
    _channel?.sink.close();
  }
}
