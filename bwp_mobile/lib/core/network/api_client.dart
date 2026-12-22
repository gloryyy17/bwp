import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:http/http.dart' as http;
import 'package:uuid/uuid.dart';

import '../storage/secure_storage.dart';
import 'server_discovery.dart';

/// Structured error mapped from Person A's FastAPI `_error_payload` contract.
class ApiException implements Exception {
  const ApiException({
    required this.statusCode,
    required this.code,
    required this.message,
    this.isNetworkError = false,
  });

  final int statusCode;
  final String code;
  final String message;
  final bool isNetworkError;

  @override
  String toString() => 'ApiException($statusCode, $code): $message';
}

/// Authenticated HTTP client with X-Request-ID correlation and automatic
/// single-flight refresh token rotation on 401 responses.
class BwpApiClient {
  BwpApiClient({
    required this.baseUrl,
    required SecureTokenStorage tokenStorage,
    http.Client? httpClient,
    this.onSessionExpired,
    this.onDiscoverServer,
  })  : _tokenStorage = tokenStorage,
        _http = httpClient ?? http.Client();

  String baseUrl;
  final SecureTokenStorage _tokenStorage;
  final http.Client _http;
  final void Function()? onSessionExpired;
  final Future<String?> Function()? onDiscoverServer;
  final Uuid _uuid = const Uuid();

  Completer<bool>? _refreshCompleter;
  Completer<String?>? _discoveryCompleter;

  void updateBaseUrl(String newBaseUrl) {
    baseUrl = newBaseUrl.endsWith('/')
        ? newBaseUrl.substring(0, newBaseUrl.length - 1)
        : newBaseUrl;
  }

  Future<dynamic> get(
    String path, {
    Map<String, String>? queryParameters,
    bool authenticated = true,
    bool allowDiscovery = true,
  }) {
    return _request(
      'GET',
      path,
      queryParameters: queryParameters,
      authenticated: authenticated,
      allowDiscoveryRetry: allowDiscovery,
    );
  }

  Future<dynamic> post(
    String path, {
    Object? body,
    Map<String, String>? extraHeaders,
    bool authenticated = true,
  }) {
    return _request(
      'POST',
      path,
      body: body,
      extraHeaders: extraHeaders,
      authenticated: authenticated,
    );
  }

  Future<dynamic> patch(
    String path, {
    Object? body,
    bool authenticated = true,
  }) {
    return _request(
      'PATCH',
      path,
      body: body,
      authenticated: authenticated,
    );
  }

  /// Sends raw binary bytes (used for encrypted KYC document uploads) with
  /// bearer auth, correlation ID, and automatic single-flight 401 refresh.
  Future<dynamic> postBytes(
    String path, {
    Map<String, String>? queryParameters,
    required Uint8List bytes,
    required String contentType,
    bool authenticated = true,
    bool allowRetryAfterRefresh = true,
  }) async {
    final uri = Uri.parse('$baseUrl$path').replace(
      queryParameters: queryParameters?.isEmpty ?? true ? null : queryParameters,
    );
    final headers = <String, String>{
      'Accept': 'application/json',
      'Content-Type': contentType,
      'X-Request-ID': _uuid.v4(),
    };
    if (authenticated) {
      final token = await _tokenStorage.read(SecureTokenStorage.accessTokenKey);
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }

    http.Response response;
    try {
      response = await _http
          .post(uri, headers: headers, body: bytes)
          .timeout(const Duration(seconds: 90));
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        code: 'NETWORK_OFFLINE',
        message: 'Cannot reach BWP server. Check your internet or API URL.',
        isNetworkError: true,
      );
    } on TimeoutException {
      throw const ApiException(
        statusCode: 408,
        code: 'TIMEOUT',
        message: 'Document upload timed out. Please try again.',
        isNetworkError: true,
      );
    } on http.ClientException catch (e) {
      throw ApiException(
        statusCode: 0,
        code: 'CLIENT_ERROR',
        message: e.message,
        isNetworkError: true,
      );
    }

    if (response.statusCode == 401 &&
        authenticated &&
        allowRetryAfterRefresh &&
        path != '/api/v1/auth/refresh') {
      final refreshed = await _refreshSession();
      if (refreshed) {
        return postBytes(
          path,
          queryParameters: queryParameters,
          bytes: bytes,
          contentType: contentType,
          authenticated: authenticated,
          allowRetryAfterRefresh: false,
        );
      }
      onSessionExpired?.call();
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.body.isEmpty) return null;
      return jsonDecode(response.body);
    }

    throw _parseError(response);
  }

  Future<dynamic> _request(
    String method,
    String path, {
    Map<String, String>? queryParameters,
    Object? body,
    Map<String, String>? extraHeaders,
    required bool authenticated,
    bool allowRetryAfterRefresh = true,
    bool allowDiscoveryRetry = true,
  }) async {
    final canAutoDiscover = allowDiscoveryRetry &&
        onDiscoverServer != null &&
        ServerDiscovery.isLocalOrPrivateUrl(baseUrl);
    final requestTimeout = canAutoDiscover
        ? const Duration(seconds: 5)
        : const Duration(seconds: 60);
    final uri = Uri.parse('$baseUrl$path').replace(
      queryParameters: queryParameters?.isEmpty ?? true ? null : queryParameters,
    );

    final headers = <String, String>{
      'Accept': 'application/json',
      'X-Request-ID': _uuid.v4(),
      ...?extraHeaders,
    };
    if (body != null) {
      headers['Content-Type'] = 'application/json';
    }
    if (authenticated) {
      final token = await _tokenStorage.read(SecureTokenStorage.accessTokenKey);
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }

    http.Response response;
    try {
      response = await _sendHttp(
        method: method,
        uri: uri,
        headers: headers,
        encodedBody: body == null
            ? null
            : (body is String ? body : jsonEncode(body)),
        timeout: requestTimeout,
      );
    } on ApiException catch (e) {
      if (e.isNetworkError && canAutoDiscover) {
        final discovered = await _discoverServer();
        if (discovered != null && discovered.isNotEmpty) {
          return _request(
            method,
            path,
            queryParameters: queryParameters,
            body: body,
            extraHeaders: extraHeaders,
            authenticated: authenticated,
            allowRetryAfterRefresh: allowRetryAfterRefresh,
            allowDiscoveryRetry: false,
          );
        }
      }
      rethrow;
    }

    if (response.statusCode == 401 &&
        authenticated &&
        allowRetryAfterRefresh &&
        path != '/api/v1/auth/refresh') {
      final refreshed = await _refreshSession();
      if (refreshed) {
        return _request(
          method,
          path,
          queryParameters: queryParameters,
          body: body,
          extraHeaders: extraHeaders,
          authenticated: authenticated,
          allowRetryAfterRefresh: false,
        );
      }
      onSessionExpired?.call();
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.body.isEmpty) return null;
      return jsonDecode(response.body);
    }

    throw _parseError(response);
  }

  Future<http.Response> _sendHttp({
    required String method,
    required Uri uri,
    required Map<String, String> headers,
    required String? encodedBody,
    required Duration timeout,
  }) async {
    try {
      switch (method) {
        case 'GET':
          return await _http.get(uri, headers: headers).timeout(timeout);
        case 'POST':
          return await _http
              .post(uri, headers: headers, body: encodedBody)
              .timeout(timeout);
        case 'PATCH':
          return await _http
              .patch(uri, headers: headers, body: encodedBody)
              .timeout(timeout);
        default:
          throw UnsupportedError('Unsupported HTTP method $method');
      }
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        code: 'NETWORK_OFFLINE',
        message: 'Cannot reach BWP server. Check your internet or API URL.',
        isNetworkError: true,
      );
    } on TimeoutException {
      throw const ApiException(
        statusCode: 408,
        code: 'TIMEOUT',
        message: 'Server request timed out. Please try again.',
        isNetworkError: true,
      );
    } on http.ClientException catch (e) {
      throw ApiException(
        statusCode: 0,
        code: 'CLIENT_ERROR',
        message: e.message,
        isNetworkError: true,
      );
    }
  }

  Future<String?> _discoverServer() async {
    if (_discoveryCompleter != null) {
      return _discoveryCompleter!.future;
    }
    final completer = Completer<String?>();
    _discoveryCompleter = completer;

    try {
      final found = await onDiscoverServer?.call();
      if (found != null && found.isNotEmpty) {
        updateBaseUrl(found);
      }
      completer.complete(found);
      return found;
    } catch (_) {
      completer.complete(null);
      return null;
    } finally {
      _discoveryCompleter = null;
    }
  }

  Future<bool> _refreshSession() async {
    if (_refreshCompleter != null) {
      return _refreshCompleter!.future;
    }
    final completer = Completer<bool>();
    _refreshCompleter = completer;

    try {
      final refreshToken =
          await _tokenStorage.read(SecureTokenStorage.refreshTokenKey);
      if (refreshToken == null || refreshToken.isEmpty) {
        completer.complete(false);
        return false;
      }

      final uri = Uri.parse('$baseUrl/api/v1/auth/refresh');
      final response = await _http
          .post(
            uri,
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
              'X-Request-ID': _uuid.v4(),
            },
            body: jsonEncode({'refresh_token': refreshToken}),
          )
          .timeout(const Duration(seconds: 12));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        await _tokenStorage.write(
          SecureTokenStorage.accessTokenKey,
          data['access_token'] as String,
        );
        await _tokenStorage.write(
          SecureTokenStorage.refreshTokenKey,
          data['refresh_token'] as String,
        );
        completer.complete(true);
        return true;
      }

      await _tokenStorage.delete(SecureTokenStorage.accessTokenKey);
      await _tokenStorage.delete(SecureTokenStorage.refreshTokenKey);
      completer.complete(false);
      return false;
    } catch (_) {
      completer.complete(false);
      return false;
    } finally {
      _refreshCompleter = null;
    }
  }

  ApiException _parseError(http.Response response) {
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic>) {
        final err = decoded['error'];
        if (err is Map<String, dynamic>) {
          return ApiException(
            statusCode: response.statusCode,
            code: err['code']?.toString() ?? 'HTTP_${response.statusCode}',
            message: err['message']?.toString() ?? 'Request failed',
          );
        }
        if (decoded['detail'] != null) {
          return ApiException(
            statusCode: response.statusCode,
            code: 'HTTP_${response.statusCode}',
            message: decoded['detail'].toString(),
          );
        }
      }
    } catch (_) {
      // Fallback below
    }
    return ApiException(
      statusCode: response.statusCode,
      code: 'HTTP_${response.statusCode}',
      message: 'Request failed with status ${response.statusCode}.',
    );
  }
}
