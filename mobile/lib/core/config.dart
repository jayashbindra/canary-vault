import 'package:flutter/foundation.dart';

/// Backend endpoint configuration.
/// Override at build/run time using:
///   flutter run --dart-define=API_BASE_URL=http://192.168.1.50:8000
class AppConfig {
  static const String _overrideBase = String.fromEnvironment('API_BASE_URL');

  static String get apiBaseUrl {
    if (_overrideBase.isNotEmpty) {
      return _overrideBase.replaceAll(RegExp(r'/$'), '');
    }
    if (kIsWeb) {
      return 'http://localhost:8000';
    }
    // Android emulators map host loopback to 10.0.2.2
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000';
    }
    return 'http://localhost:8000';
  }

  static String get wsBaseUrl {
    return apiBaseUrl.replaceFirst(RegExp(r'^http'), 'ws');
  }
}
