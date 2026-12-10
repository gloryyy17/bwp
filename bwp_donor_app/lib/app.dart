import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'core/config/app_config.dart';
import 'core/l10n/app_localizations.dart';
import 'core/network/api_client.dart';
import 'core/storage/secure_token_storage.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/auth_controller.dart';
import 'features/daily_giving/daily_giving_controller.dart';
import 'features/donate/donation_controller.dart';
import 'features/my_giving/my_giving_controller.dart';
import 'features/shell/bwp_shell_page.dart';
import 'features/shell/shell_controller.dart';
import 'features/transparency/transparency_controller.dart';

class BwpDonorApp extends StatefulWidget {
  const BwpDonorApp({
    super.key,
    required this.config,
    required this.tokenStorage,
    required this.apiClient,
    this.initialLanguage = BwpLanguage.en,
  });

  final AppConfig config;
  final TokenStorage tokenStorage;
  final BwpApiClient apiClient;
  final BwpLanguage initialLanguage;

  @override
  State<BwpDonorApp> createState() => _BwpDonorAppState();
}

class _BwpDonorAppState extends State<BwpDonorApp> {
  late final LocaleController _localeController;
  late final BwpShellController _shellController;
  late final AuthController _authController;
  late final DonationController _donationController;
  late final MyGivingController _myGivingController;
  late final TransparencyController _transparencyController;
  late final DailyGivingController _dailyGivingController;

  @override
  void initState() {
    super.initState();
    _localeController = LocaleController(widget.initialLanguage);
    _shellController = BwpShellController(
      config: widget.config,
      apiClient: widget.apiClient,
    );
    _authController = AuthController(
      config: widget.config,
      apiClient: widget.apiClient,
      tokenStorage: widget.tokenStorage,
    );
    _donationController = DonationController(
      config: widget.config,
      apiClient: widget.apiClient,
    );
    _myGivingController = MyGivingController(apiClient: widget.apiClient);
    _transparencyController =
        TransparencyController(apiClient: widget.apiClient);
    _dailyGivingController = DailyGivingController(apiClient: widget.apiClient);
  }

  @override
  void dispose() {
    _localeController.dispose();
    _shellController.dispose();
    _authController.dispose();
    _donationController.dispose();
    _myGivingController.dispose();
    _transparencyController.dispose();
    _dailyGivingController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: _localeController,
      builder: (context, _) {
        return MaterialApp(
          debugShowCheckedModeBanner: false,
          onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
          theme: BwpTheme.light(),
          locale: _localeController.locale,
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          home: BwpShellPage(
            controller: _shellController,
            authController: _authController,
            donationController: _donationController,
            myGivingController: _myGivingController,
            transparencyController: _transparencyController,
            dailyGivingController: _dailyGivingController,
            localeController: _localeController,
            tokenStorage: widget.tokenStorage,
          ),
        );
      },
    );
  }
}
