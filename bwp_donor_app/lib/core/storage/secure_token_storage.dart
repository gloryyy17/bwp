import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Abstraction for encrypted credential and preference persistence.
abstract class TokenStorage {
  Future<String?> readAccessToken();
  Future<String?> readRefreshToken();
  Future<void> saveTokens({
    required String accessToken,
    required String refreshToken,
  });
  Future<void> clearTokens();

  Future<String?> readLanguageCode();
  Future<void> saveLanguageCode(String code);
}

/// Production implementation backed by Android Keystore / EncryptedSharedPreferences.
class SecureTokenStorage implements TokenStorage {
  SecureTokenStorage({FlutterSecureStorage? storage})
      : _storage = storage ??
            const FlutterSecureStorage(
              aOptions: AndroidOptions(encryptedSharedPreferences: true),
            );

  static const _accessTokenKey = 'bwp_access_token';
  static const _refreshTokenKey = 'bwp_refresh_token';
  static const _languageCodeKey = 'bwp_language_code';

  final FlutterSecureStorage _storage;

  @override
  Future<String?> readAccessToken() => _storage.read(key: _accessTokenKey);

  @override
  Future<String?> readRefreshToken() => _storage.read(key: _refreshTokenKey);

  @override
  Future<void> saveTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    await _storage.write(key: _accessTokenKey, value: accessToken);
    await _storage.write(key: _refreshTokenKey, value: refreshToken);
  }

  @override
  Future<void> clearTokens() async {
    await _storage.delete(key: _accessTokenKey);
    await _storage.delete(key: _refreshTokenKey);
  }

  @override
  Future<String?> readLanguageCode() => _storage.read(key: _languageCodeKey);

  @override
  Future<void> saveLanguageCode(String code) =>
      _storage.write(key: _languageCodeKey, value: code);
}

/// In-memory storage for unit and widget tests without platform channels.
class MemoryTokenStorage implements TokenStorage {
  String? _accessToken;
  String? _refreshToken;
  String? _languageCode;

  @override
  Future<String?> readAccessToken() async => _accessToken;

  @override
  Future<String?> readRefreshToken() async => _refreshToken;

  @override
  Future<void> saveTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    _accessToken = accessToken;
    _refreshToken = refreshToken;
  }

  @override
  Future<void> clearTokens() async {
    _accessToken = null;
    _refreshToken = null;
  }

  @override
  Future<String?> readLanguageCode() async => _languageCode;

  @override
  Future<void> saveLanguageCode(String code) async {
    _languageCode = code;
  }
}
