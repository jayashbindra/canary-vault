import 'package:dio/dio.dart';
import 'config.dart';
import 'storage.dart';

class ApiClient {
  ApiClient(this._storage, {Dio? dio})
      : _dio = dio ??
            Dio(
              BaseOptions(
                baseUrl: AppConfig.apiBaseUrl,
                connectTimeout: const Duration(seconds: 6),
                receiveTimeout: const Duration(seconds: 10),
                headers: {'Content-Type': 'application/json'},
              ),
            ) {
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _storage.read(SecureVaultStorage.tokenKey);
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
      ),
    );
  }

  final SecureVaultStorage _storage;
  final Dio _dio;

  Future<Map<String, dynamic>> demoLoginCitizen() async {
    final res = await _dio.post('/api/v1/auth/demo-login', data: {'role': 'citizen'});
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<Map<String, dynamic>> verifyPin(String pin) async {
    final res = await _dio.post(
      '/api/v1/auth/verify-pin',
      data: {'pin': pin, 'client_platform': 'mobile'},
    );
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<void> triggerDuressSilent({String note = 'Panic PIN entered on mobile lock screen'}) async {
    await _dio.post(
      '/api/v1/duress/trigger',
      data: {'client_platform': 'mobile', 'note': note},
    );
  }

  Future<Map<String, dynamic>> getVaultOverview() async {
    final res = await _dio.get('/api/v1/vault/overview');
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<List<dynamic>> getAliases() async {
    final res = await _dio.get('/api/v1/aliases');
    return List<dynamic>.from(res.data as List);
  }

  Future<Map<String, dynamic>> createAlias(String bankOrVendor, String purpose) async {
    final res = await _dio.post(
      '/api/v1/aliases',
      data: {'bank_or_vendor': bankOrVendor, 'purpose': purpose},
    );
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<Map<String, dynamic>> killAlias(String aliasId) async {
    final res = await _dio.post('/api/v1/aliases/$aliasId/kill');
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<Map<String, dynamic>?> getActiveHandshake() async {
    final res = await _dio.get('/api/v1/handshakes/active');
    if (res.data == null) return null;
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<Map<String, dynamic>> confirmHandshake(String sessionId) async {
    final res = await _dio.post('/api/v1/handshakes/$sessionId/confirm');
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<Map<String, dynamic>> checkScam(String inputType, String value) async {
    final res = await _dio.post(
      '/api/v1/scam-check',
      data: {'input_type': inputType, 'value': value},
    );
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<List<dynamic>> getRadar() async {
    final res = await _dio.get('/api/v1/radar');
    return List<dynamic>.from(res.data as List);
  }

  Future<Map<String, dynamic>> getDrills() async {
    final res = await _dio.get('/api/v1/drills');
    return Map<String, dynamic>.from(res.data as Map);
  }

  Future<Map<String, dynamic>> answerDrill(String questionId, int selectedIndex) async {
    final res = await _dio.post(
      '/api/v1/drills/$questionId/answer',
      data: {'selected_index': selectedIndex},
    );
    return Map<String, dynamic>.from(res.data as Map);
  }
}
