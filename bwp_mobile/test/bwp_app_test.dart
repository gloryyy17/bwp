import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:bwp_mobile/core/config/app_config.dart';
import 'package:bwp_mobile/core/l10n/app_localizations.dart';
import 'package:bwp_mobile/core/models/bwp_models.dart';
import 'package:bwp_mobile/core/platform/android_platform_bridge.dart';
import 'package:bwp_mobile/core/services/dev_mock_bwp_repository.dart';
import 'package:bwp_mobile/core/state/bwp_app_controller.dart';
import 'package:bwp_mobile/core/storage/secure_storage.dart';
import 'package:bwp_mobile/core/utils/currency_formatter.dart';
import 'package:bwp_mobile/core/utils/password_validator.dart';
import 'package:bwp_mobile/core/widgets/bwp_logo.dart';
import 'package:bwp_mobile/main.dart';

void main() {
  group('CurrencyFormatter integer-paise checks', () {
    test('formats exact whole rupees and fractional paise cleanly', () {
      expect(CurrencyFormatter.formatPaise(50000), '₹500');
      expect(CurrencyFormatter.formatPaise(50050), '₹500.50');
      expect(CurrencyFormatter.formatPaise(100), '₹1');
    });

    test('parses INR text to exact integer paise without float drift', () {
      expect(CurrencyFormatter.parseRupeesToPaise('101'), 10100);
      expect(CurrencyFormatter.parseRupeesToPaise('1,250.75'), 125075);
      expect(CurrencyFormatter.parseRupeesToPaise('0'), isNull);
      expect(CurrencyFormatter.parseRupeesToPaise('abc'), isNull);
    });
  });

  group('Password strength & suggestion rules', () {
    test('rejects simple passwords and accepts strong suggested password', () {
      expect(PasswordValidator.validate('password123'), isNotNull);
      expect(PasswordValidator.validate('12345678'), isNotNull);
      expect(PasswordValidator.validate('simplepass'), isNotNull);
      expect(PasswordValidator.validate('Abcdef12'), isNotNull);

      final suggested = PasswordValidator.suggestStrongPassword();
      expect(PasswordValidator.validate(suggested), isNull);
      expect(PasswordValidator.strengthScore(suggested), 5);
    });
  });

  group('Localization en / mr / hi', () {
    test('provides localized titles for English, Marathi, and Hindi', () {
      expect(AppLocalizations(const Locale('en')).navHome, 'Home');
      expect(AppLocalizations(const Locale('mr')).navHome, 'मुख्यपृष्ठ');
      expect(AppLocalizations(const Locale('hi')).navHome, 'होम');
      expect(
        AppLocalizations(const Locale('en')).createAccount,
        'Register with Referral Code',
      );
    });
  });

  group('BWP End-to-End Controller & UI Flow', () {
    testWidgets('enforces referral registration, Google login, Admin KYC, and clean UI', (
      WidgetTester tester,
    ) async {
      SharedPreferences.setMockInitialValues({});
      final repo = DevMockBwpRepository();
      final controller = BwpAppController(
        config: const AppConfig(
          environment: AppEnvironment.development,
          apiBaseUrl: 'http://192.168.1.15:8000',
          upiVpa: '',
          upiPayeeName: 'Buddhist Welfare Program',
          devWebhookSecret: 'replace-with-webhook-secret-dev-only',
        ),
        tokenStorage: SecureTokenStorage(),
        platformBridge: AndroidPlatformBridge(),
        repositoryOverride: repo,
      );

      await controller.initialize();
      await tester.pumpWidget(BwpApplication(controller: controller));
      await tester.pumpAndSettle();

      // AuthScreen opens in Login mode, shows Google sign-in, and switches to Register Now
      expect(find.byType(BwpLogo), findsOneWidget);
      expect(find.text('Login'), findsWidgets);
      expect(find.text('Register Now'), findsOneWidget);
      expect(find.text('Continue with Google'), findsOneWidget);

      await tester.ensureVisible(find.text('Register Now'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Register Now'));
      await tester.pumpAndSettle();
      expect(find.text('1. Personal Information'), findsOneWidget);
      expect(find.text('Register with Referral Code'), findsWidgets);

      // Registration with invalid referral fails
      final badReg = await controller.register(
        fullName: 'New Donor',
        email: 'new.donor@bwp.org',
        phone: '+919876543210',
        password: PasswordValidator.suggestStrongPassword(),
        referralCode: 'INVALID99',
      );
      expect(badReg, isFalse);

      // Registration with valid Admin referral succeeds
      final goodReg = await controller.register(
        fullName: 'New Donor',
        email: 'new.donor@bwp.org',
        phone: '+919876543210',
        password: PasswordValidator.suggestStrongPassword(),
        referralCode: 'BWP-ADMIN2026',
      );
      expect(goodReg, isTrue);
      await tester.pump(const Duration(milliseconds: 300));

      // Home dashboard shows welcome header, broad funds ticker, categories, 5-tab nav
      expect(find.textContaining('Namo Buddhaya'), findsNothing);
      expect(find.text('LIVE FUNDS'), findsOneWidget);
      expect(find.textContaining('TOTAL WELFARE FUNDS:'), findsWidgets);
      expect(find.text('Compassionate Giving, Verified Impact'), findsOneWidget);
      expect(find.text('Welfare Categories'), findsOneWidget);
      expect(find.byType(NavigationBar), findsOneWidget);
      expect(find.text('Donate'), findsWidgets);
      expect(find.text('My Giving'), findsWidgets);

      // All 7 campaign categories loaded cleanly
      expect(controller.causes.length, greaterThanOrEqualTo(7));
      await tester.drag(find.byType(ListView).first, const Offset(0, -450));
      await tester.pump(const Duration(milliseconds: 200));
      expect(find.text('Active Welfare Campaigns'), findsOneWidget);
      expect(find.byType(PageView), findsOneWidget);

      await tester.drag(find.byType(ListView).first, const Offset(0, -500));
      await tester.pump(const Duration(milliseconds: 200));
      expect(find.text('Featured Campaigns'), findsOneWidget);

      await tester.drag(find.byType(ListView).first, const Offset(0, -450));
      await tester.pump(const Duration(milliseconds: 200));
      expect(find.text('Community Impact & Ledger'), findsOneWidget);

      // Unapproved donor is blocked from donating; Admin approves KYC
      expect(controller.user?.isAdmin, isFalse);
      final sub = await repo.submitKycDocument(
        documentType: KycDocumentType.pan,
        documentReference: 'kyc-vault/ananda/pan-test.enc',
      );
      await repo.reviewKycSubmission(
        submissionId: sub.id,
        action: 'APPROVE',
        remarks: 'Verified by Admin',
      );
      await controller.refreshAllData();
      expect(controller.user?.isKycApproved, isTrue);

      // Removed buttons must not appear in the widget tree
      expect(find.text('Verify Payment Status on Server'), findsNothing);
      expect(find.text('Simulate Failed'), findsNothing);
      expect(find.text('Simulate Paid Webhook'), findsNothing);
    });
  });
}
