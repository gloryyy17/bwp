import 'package:flutter/services.dart';

/// Encrypted token vault backed by Android Keystore AES-256-GCM via MethodChannel,
/// with an in-memory fallback for widget/unit test environments.
class SecureTokenStorage {
  SecureTokenStorage({MethodChannel? channel})
      : _channel = channel ?? const MethodChannel('org.bwp.welfare/secure_storage');

  final MethodChannel _channel;
  final Map<String, String> _memoryFallback = {};

  static const String accessTokenKey = 'bwp_access_token';
  static const String refreshTokenKey = 'bwp_refresh_token';
  static const String userCacheKey = 'bwp_user_profile';

  Future<void> write(String key, String value) async {
    _memoryFallback[key] = value;
    try {
      await _channel.invokeMethod<bool>('write', {'key': key, 'value': value});
    } on MissingPluginException {
      // Unit/widget tests run without Android platform channels.
    }
  }

  Future<String?> read(String key) async {
    try {
      final result = await _channel.invokeMethod<String?>('read', {'key': key});
      if (result != null) {
        _memoryFallback[key] = result;
      }
      return result;
    } on MissingPluginException {
      return _memoryFallback[key];
    }
  }

  Future<void> delete(String key) async {
    _memoryFallback.remove(key);
    try {
      await _channel.invokeMethod<bool>('delete', {'key': key});
    } on MissingPluginException {
      // Ignored in test environment.
    }
  }

  Future<void> clearAll() async {
    _memoryFallback.clear();
    try {
      await _channel.invokeMethod<bool>('deleteAll');
    } on MissingPluginException {
      // Ignored in test environment.
    }
  }
}
