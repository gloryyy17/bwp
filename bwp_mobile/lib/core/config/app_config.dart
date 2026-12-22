import 'package:flutter/foundation.dart';

enum AppEnvironment {
  development,
  staging,
  production,
}

/// Environment-aware runtime configuration for Person A's FastAPI backend
/// and payment gateway integration.
class AppConfig {
  const AppConfig({
    required this.environment,
    required this.apiBaseUrl,
    required this.upiVpa,
    required this.upiPayeeName,
    required this.devWebhookSecret,
  });

  final AppEnvironment environment;
  final String apiBaseUrl;
  final String upiVpa;
  final String upiPayeeName;
  final String devWebhookSecret;

  bool get isProduction => environment == AppEnvironment.production || kReleaseMode;

  /// Development-only mock sandbox can never run in production/release builds.
  bool get allowDevMockTools => !isProduction;

  static AppConfig fromEnvironment() {
    const envRaw = String.fromEnvironment('BWP_ENV', defaultValue: 'development');
    const urlRaw = String.fromEnvironment(
      'BWP_API_BASE_URL',
      defaultValue: 'https://bwp-1-0mw0.onrender.com',
    );
    const upiVpaRaw = String.fromEnvironment(
      'BWP_UPI_VPA',
      defaultValue: '',
    );
    const upiNameRaw = String.fromEnvironment(
      'BWP_UPI_PAYEE_NAME',
      defaultValue: 'Buddhist Welfare Program',
    );
    // Matches .env.dev.example for local dev contract testing ONLY.
    const devWebhookRaw = String.fromEnvironment(
      'BWP_DEV_WEBHOOK_SECRET',
      defaultValue: 'replace-with-webhook-secret-dev-only',
    );

    final environment = switch (envRaw.toLowerCase()) {
      'production' || 'prod' => AppEnvironment.production,
      'staging' => AppEnvironment.staging,
      _ => kReleaseMode ? AppEnvironment.production : AppEnvironment.development,
    };

    final sanitizedUrl = urlRaw.endsWith('/')
        ? urlRaw.substring(0, urlRaw.length - 1)
        : urlRaw;

    return AppConfig(
      environment: environment,
      apiBaseUrl: sanitizedUrl,
      upiVpa: upiVpaRaw,
      upiPayeeName: upiNameRaw,
      devWebhookSecret: kReleaseMode ? '' : devWebhookRaw,
    );
  }
}
