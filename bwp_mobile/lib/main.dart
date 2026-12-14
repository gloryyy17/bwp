import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:provider/provider.dart';

import 'app/bwp_shell.dart';
import 'core/config/app_config.dart';
import 'core/l10n/app_localizations.dart';
import 'core/platform/android_platform_bridge.dart';
import 'core/state/bwp_app_controller.dart';
import 'core/storage/secure_storage.dart';
import 'core/theme/bwp_theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final controller = BwpAppController(
    config: AppConfig.fromEnvironment(),
    tokenStorage: SecureTokenStorage(),
    platformBridge: AndroidPlatformBridge(),
  )..initialize();

  runApp(BwpApplication(controller: controller));
}

class BwpApplication extends StatelessWidget {
  const BwpApplication({super.key, required this.controller});

  final BwpAppController controller;

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider<BwpAppController>.value(
      value: controller,
      child: Consumer<BwpAppController>(
        builder: (context, app, _) {
          return MaterialApp(
            title: 'BWP — Buddhist Welfare Program',
            debugShowCheckedModeBanner: false,
            theme: BwpTheme.light(),
            darkTheme: BwpTheme.dark(),
            themeMode: app.themeMode,
            locale: app.language.locale,
            supportedLocales: AppLocalizations.supportedLocales,
            localizationsDelegates: const [
              AppLocalizations.delegate,
              GlobalMaterialLocalizations.delegate,
              GlobalWidgetsLocalizations.delegate,
              GlobalCupertinoLocalizations.delegate,
            ],
            home: const BwpRootGate(),
          );
        },
      ),
    );
  }
}
