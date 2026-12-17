import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:bwp_mobile/core/config/app_config.dart';
import 'package:bwp_mobile/core/platform/android_platform_bridge.dart';
import 'package:bwp_mobile/core/services/dev_mock_bwp_repository.dart';
import 'package:bwp_mobile/core/state/bwp_app_controller.dart';
import 'package:bwp_mobile/core/storage/secure_storage.dart';
import 'package:bwp_mobile/core/utils/campaign_catalog.dart';
import 'package:bwp_mobile/core/utils/password_validator.dart';
import 'package:bwp_mobile/main.dart';

void main() {
  test('all 8 campaign categories use distinct non-duplicate image assets', () {
    expect(CampaignCatalog.categories.length, 8);
    final assets = CampaignCatalog.categories.map((c) => c.assetPath).toSet();
    expect(assets.length, 8);

    final defaultCauses = CampaignCatalog.defaultStructuredCauses();
    expect(defaultCauses.length, 8);
    final causeAssets = defaultCauses.map(CampaignCatalog.assetForCause).toSet();
    expect(causeAssets.length, 8);
  });

  Future<void> verifyResponsiveScreens(
    WidgetTester tester, {
    required Size size,
    required double textScale,
  }) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    SharedPreferences.setMockInitialValues({});
    final repo = DevMockBwpRepository();
    final controller = BwpAppController(
      config: const AppConfig(
        environment: AppEnvironment.development,
        apiBaseUrl: 'http://192.168.1.31:8000',
        upiVpa: 'bwp@upi',
        upiPayeeName: 'Buddhist Welfare Program',
        devWebhookSecret: 'replace-with-webhook-secret-dev-only',
      ),
      tokenStorage: SecureTokenStorage(),
      platformBridge: AndroidPlatformBridge(),
      repositoryOverride: repo,
    );

    await controller.initialize();
    await tester.pumpWidget(
      MediaQuery(
        data: MediaQueryData(
          size: size,
          textScaler: TextScaler.linear(textScale),
        ),
        child: BwpApplication(controller: controller),
      ),
    );
    await tester.pumpAndSettle();

    // Auth Login screen (clean open layout without top bar or Appearance/API clutter)
    expect(find.text('Login'), findsWidgets);
    expect(find.text('Server URL'), findsNothing);
    expect(find.text('Buddhist Welfare Program'), findsNothing);
    expect(find.textContaining('API: http://'), findsNothing);

    // Switch to Register mode
    await tester.ensureVisible(find.text('Register Now'));
    await tester.tap(find.text('Register Now'));
    await tester.pumpAndSettle();
    expect(find.text('1. Personal Information'), findsOneWidget);

    // Complete registration and enter dashboard
    final registered = await controller.register(
      fullName: 'Siddhartha Tester',
      email: 'siddhartha@bwp.org',
      phone: '+919876543210',
      password: PasswordValidator.suggestStrongPassword(),
      referralCode: 'BWP-ADMIN2026',
    );
    expect(registered, isTrue);
    await tester.pump(const Duration(milliseconds: 250));

    // Navigate through all 5 bottom navigation tabs
    for (final label in ['Causes', 'Donate', 'My Giving', 'Profile', 'Home']) {
      await tester.tap(find.text(label).last);
      await tester.pump(const Duration(milliseconds: 250));
      if (label == 'Profile') {
        await tester.drag(find.byType(ListView).last, const Offset(0, -450));
        await tester.pump(const Duration(milliseconds: 200));
        expect(find.text('Language'), findsOneWidget);
        expect(find.text('Appearance'), findsNothing);
        expect(find.text('System'), findsNothing);
      }
    }
  }

  testWidgets('renders cleanly without overflow on small Android screen (320x568)', (
    WidgetTester tester,
  ) async {
    await verifyResponsiveScreens(
      tester,
      size: const Size(320, 568),
      textScale: 1.15,
    );
  });

  testWidgets('renders cleanly without overflow on large Android/tablet screen (800x1280)', (
    WidgetTester tester,
  ) async {
    await verifyResponsiveScreens(
      tester,
      size: const Size(800, 1280),
      textScale: 1.2,
    );
  });
}
