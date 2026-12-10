import 'package:flutter/material.dart';

import 'app.dart';
import 'core/config/app_config.dart';
import 'core/l10n/app_localizations.dart';
import 'core/network/api_client.dart';
import 'core/storage/secure_token_storage.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  final config = AppConfig.fromEnvironment();
  final tokenStorage = SecureTokenStorage();
  final savedLanguageCode = await tokenStorage.readLanguageCode();
  final apiClient = DioBwpApiClient(
    config: config,
    tokenStorage: tokenStorage,
  );

  runApp(
    BwpDonorApp(
      config: config,
      tokenStorage: tokenStorage,
      apiClient: apiClient,
      initialLanguage: BwpLanguage.fromCode(savedLanguageCode),
    ),
  );
}
