/// Build-time environment configuration for the BWP Donor application.
class AppConfig {
  const AppConfig({
    required this.apiBaseUrl,
    required this.mockMode,
    this.requestTimeoutSeconds = 15,
  });

  /// Defaults to Android emulator host loopback (10.0.2.2:8000) and mock contract mode
  /// when running locally without --dart-define overrides.
  factory AppConfig.fromEnvironment() {
    const baseUrl = String.fromEnvironment(
      'BWP_API_BASE_URL',
      defaultValue: 'http://10.0.2.2:8000',
    );
    const mockMode = bool.fromEnvironment(
      'BWP_MOCK_MODE',
      defaultValue: true,
    );
    return const AppConfig(
      apiBaseUrl: baseUrl,
      mockMode: mockMode,
    );
  }

  final String apiBaseUrl;
  final bool mockMode;
  final int requestTimeoutSeconds;
}
