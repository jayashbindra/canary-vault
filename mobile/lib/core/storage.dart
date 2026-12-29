import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Secure local storage wrapper with in-memory fallback for headless/widget tests.
class SecureVaultStorage {
  SecureVaultStorage({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  final FlutterSecureStorage _storage;
  final Map<String, String> _fallback = {};

  static const String tokenKey = 'cv_jwt_token';
  static const String userIdKey = 'cv_user_id';
  static const String userNameKey = 'cv_user_name';
  static const String customerIdKey = 'cv_customer_id';

  Future<void> write(String key, String value) async {
    _fallback[key] = value;
    try {
      await _storage.write(key: key, value: value);
    } catch (_) {
      // Fallback already populated (e.g., widget tests or unsupported web crypto contexts).
    }
  }

  Future<String?> read(String key) async {
    try {
      final val = await _storage.read(key: key);
      if (val != null) return val;
    } catch (_) {
      // ignore and return memory fallback
    }
    return _fallback[key];
  }

  Future<void> clearAll() async {
    _fallback.clear();
    try {
      await _storage.deleteAll();
    } catch (_) {
      // ignore
    }
  }
}
