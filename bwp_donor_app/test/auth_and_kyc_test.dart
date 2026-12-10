import 'package:bwp_donor_app/core/config/app_config.dart';
import 'package:bwp_donor_app/core/l10n/app_localizations.dart';
import 'package:bwp_donor_app/core/models/domain_models.dart';
import 'package:bwp_donor_app/core/storage/secure_token_storage.dart';
import 'package:bwp_donor_app/features/auth/auth_controller.dart';
import 'package:bwp_donor_app/features/auth/auth_screen.dart';
import 'package:bwp_donor_app/features/auth/kyc_screen.dart';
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
  group('AuthController', () {
    test('registers user, triggers OTP challenge, and verifies OTP', () async {
      final storage = MemoryTokenStorage();
      final controller = AuthController(
        config: const AppConfig(
          apiBaseUrl: 'http://10.0.2.2:8000',
          mockMode: true,
        ),
        apiClient: FakeBwpApiClient(),
        tokenStorage: storage,
      );

      final registered = await controller.register(
        fullName: 'Asha Donor',
        email: 'asha@example.org',
        password: 'password123',
      );

      expect(registered, isTrue);
      expect(controller.pendingOtpDestination, 'asha@example.org');
      expect(controller.isAuthenticated, isFalse);

      final verified = await controller.verifyOtp('123456');
      expect(verified, isTrue);
      expect(controller.isAuthenticated, isTrue);
      expect(await storage.readAccessToken(), 'otp-access-token');
    });

    test('submits KYC document and updates submission history', () async {
      final storage = MemoryTokenStorage();
      final controller = AuthController(
        config: const AppConfig(
          apiBaseUrl: 'http://10.0.2.2:8000',
          mockMode: false,
        ),
        apiClient: FakeBwpApiClient(),
        tokenStorage: storage,
      );

      final submitted = await controller.submitKyc(
        documentType: KycDocumentType.pan,
        documentReference: 'ABCDE1234F',
      );

      expect(submitted, isTrue);
      expect(controller.kycSubmissions.length, 1);
      expect(controller.kycStatus?.kycStatus, KycStatus.submitted);
      expect(controller.kycStatus?.canDonate, isFalse);
    });
  });

  group('Auth & KYC Screens', () {
    testWidgets('AuthScreen allows login and displays authenticated account',
        (tester) async {
      final controller = AuthController(
        config: const AppConfig(
          apiBaseUrl: 'http://10.0.2.2:8000',
          mockMode: true,
        ),
        apiClient: FakeBwpApiClient(),
        tokenStorage: MemoryTokenStorage(),
      );

      await tester.pumpWidget(_wrapWithApp(AuthScreen(controller: controller)));
      await tester.pumpAndSettle();

      await tester.enterText(
        find.byType(TextFormField).at(0),
        'asha@example.org',
      );
      await tester.enterText(
        find.byType(TextFormField).at(1),
        'password123',
      );
      await tester.tap(find.widgetWithText(FilledButton, 'Sign In'));
      await tester.pumpAndSettle();

      expect(find.text('Asha Donor'), findsOneWidget);
      expect(find.text('asha@example.org'), findsOneWidget);
    });

    testWidgets('KycScreen submits PAN reference', (tester) async {
      final controller = AuthController(
        config: const AppConfig(
          apiBaseUrl: 'http://10.0.2.2:8000',
          mockMode: true,
        ),
        apiClient: FakeBwpApiClient(),
        tokenStorage: MemoryTokenStorage(),
      );

      await tester.pumpWidget(_wrapWithApp(KycScreen(controller: controller)));
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextFormField), 'ABCDE1234F');
      await tester.tap(
        find.widgetWithText(FilledButton, 'Submit for KYC Review'),
      );
      await tester.pumpAndSettle();

      expect(find.text('SUBMITTED'), findsWidgets);
    });
  });
}
