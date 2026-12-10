/// Standardized exception matching Person A's FastAPI `_error_payload` shape:
/// `{"error": {"code": "...", "message": "...", "details": ...}}`.
class ApiException implements Exception {
  const ApiException({
    required this.code,
    required this.message,
    this.statusCode,
    this.details,
  });

  factory ApiException.fromResponseBody({
    required int? statusCode,
    required dynamic data,
    String fallbackMessage = 'Request failed',
  }) {
    if (data is Map<String, dynamic> && data['error'] is Map<String, dynamic>) {
      final error = data['error'] as Map<String, dynamic>;
      return ApiException(
        statusCode: statusCode,
        code: error['code'] as String? ?? 'HTTP_${statusCode ?? 0}',
        message: error['message'] as String? ?? fallbackMessage,
        details: error['details'],
      );
    }
    return ApiException(
      statusCode: statusCode,
      code: 'HTTP_${statusCode ?? 0}',
      message: fallbackMessage,
    );
  }

  final int? statusCode;
  final String code;
  final String message;
  final dynamic details;

  @override
  String toString() => 'ApiException($code, status=$statusCode): $message';
}
