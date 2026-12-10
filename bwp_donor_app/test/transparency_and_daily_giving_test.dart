import 'package:bwp_donor_app/core/config/app_config.dart';
import 'package:bwp_donor_app/core/l10n/app_localizations.dart';
import 'package:bwp_donor_app/core/models/domain_models.dart';
import 'package:bwp_donor_app/core/storage/secure_token_storage.dart';
import 'package:bwp_donor_app/features/auth/auth_controller.dart';
import 'package:bwp_donor_app/features/daily_giving/daily_giving_controller.dart';
import 'package:bwp_donor_app/features/daily_giving/daily_giving_screen.dart';
import 'package:bwp_donor_app/features/transparency/transparency_controller.dart';
import 'package:bwp_donor_app/features/transparency/transparency_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fake_api_client.dart';

Widget _wrapWithApp(Widget child) {
  return MaterialApp(
    supportedLocales: AppLocalizations.supportedLocales,
    localizationsDelegates: const [
      AppLocalizations.delegate,
      GlobalMaterialLocalizations.delegate,
      GlobalWidgetsLocalizations.delegate,
      GlobalCupertinoLocalizations.delegate,
    ],
    home: child,
  );
}

void main() {
  testWidgets(
    'TransparencyScreen displays collected, utilized, remaining, reports & About BWP',
    (tester) async {
      final controller = TransparencyController(apiClient: FakeBwpApiClient());

      await tester.pumpWidget(
        _wrapWithApp(TransparencyScreen(controller: controller)),
      );
      await tester.pumpAndSettle();

      expect(find.text('₹15,000'), findsOneWidget);
      expect(find.text('₹9,000'), findsWidgets);
      expect(find.text('₹6,000'), findsWidgets);
      expect(find.text('Mobile Clinic Outreach'), findsOneWidget);
      expect(
        find.text('About Buddhist Welfare Program (BWP)'),
        findsOneWidget,
      );
    },
  );

  testWidgets(
    'DailyGivingScreen displays collective counter and creates/pauses mandate',
    (tester) async {
      final api = FakeBwpApiClient();
      final authController = AuthController(
        config: const AppConfig(
          apiBaseUrl: 'http://10.0.2.2:8000',
          mockMode: false,
        ),
        apiClient: api,
        tokenStorage: MemoryTokenStorage(),
      );
      await authController.login(
        email: 'asha@example.org',
        password: 'password123',
      );
      await authController.refreshKycStatus();

      final dailyController = DailyGivingController(apiClient: api);

      await tester.pumpWidget(
        _wrapWithApp(
          DailyGivingScreen(
            controller: dailyController,
            authController: authController,
            onOpenAuth: () {},
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('412'), findsOneWidget);
      expect(find.text('₹412'), findsOneWidget);

      await tester.tap(find.text('Pause').first);
      await tester.pumpAndSettle();

      expect(find.text('PAUSED'), findsOneWidget);
      expect(MandateFrequency.monthly.dailyRupeeAmountPaise, 3000);
    },
  );
}
