import 'package:bwp_donor_app/core/config/app_config.dart';
import 'package:bwp_donor_app/core/l10n/app_localizations.dart';
import 'package:bwp_donor_app/core/models/domain_models.dart';
import 'package:bwp_donor_app/features/donate/donation_controller.dart';
import 'package:bwp_donor_app/features/donate/donation_receipt_screen.dart';
import 'package:bwp_donor_app/features/my_giving/my_giving_controller.dart';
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
  const sampleCause = CauseItem(
    id: '00000000-0000-4000-8000-000000000101',
    title: 'Monastic Healthcare & Medicine Support',
    description: 'Medical aid',
    category: 'HEALTHCARE',
    status: CauseStatus.active,
    minAllocationPaise: 10000,
  );

  group('DonationController', () {
    test('blocks live donation if KYC is not approved', () async {
      final controller = DonationController(
        config: const AppConfig(
          apiBaseUrl: 'http://10.0.2.2:8000',
          mockMode: false,
        ),
        apiClient: FakeBwpApiClient(),
      );

      final intent = await controller.initiateLiveDonation(
        cause: sampleCause,
        rupees: 500,
        kycApproved: false,
      );

      expect(intent, isNull);
      expect(controller.errorMessage, contains('KYC approval'));
    });

    test('creates pending intent and verifies via server before paid status',
        () async {
      final controller = DonationController(
        config: const AppConfig(
          apiBaseUrl: 'http://10.0.2.2:8000',
          mockMode: false,
        ),
        apiClient: FakeBwpApiClient(),
      );

      final intent = await controller.initiateLiveDonation(
        cause: sampleCause,
        rupees: 500,
        kycApproved: true,
      );

      expect(intent, isNotNull);
      expect(intent!.status, DonationIntentStatus.pendingPayment);
      expect(intent.isVerifiedPaid, isFalse);

      final verified = await controller.verifyActivePayment();
      expect(verified, isNotNull);
      expect(verified!.status, DonationIntentStatus.paid);
      expect(verified.isVerifiedPaid, isTrue);
      expect(verified.verificationReference, 'VER-2026-999');
    });
  });

  group('MyGivingController & Receipt', () {
    test('aggregates only PAID donations and excludes FAILED attempts',
        () async {
      final myGiving = MyGivingController(apiClient: FakeBwpApiClient());
      await myGiving.loadHistory(isAuthenticated: true);

      expect(myGiving.donations.length, 2);
      expect(myGiving.verifiedCount, 1);
      expect(myGiving.totalVerifiedPaise, 50000);
      expect(myGiving.monthlySeries.length, 1);
      expect(myGiving.monthlySeries.first.totalPaise, 50000);
    });

    testWidgets('DonationReceiptScreen guards unverified intent',
        (tester) async {
      final pendingIntent = DonationIntentRecord(
        id: 'intent-pending',
        idempotencyKey: 'idem-pending',
        amountPaise: 50000,
        currency: 'INR',
        status: DonationIntentStatus.pendingPayment,
        causeId: sampleCause.id,
        createdAt: DateTime.utc(2026, 12, 10),
      );

      await tester.pumpWidget(
        _wrapWithApp(DonationReceiptScreen(record: pendingIntent)),
      );
      await tester.pumpAndSettle();

      expect(find.text('Awaiting Server Verification'), findsOneWidget);
      expect(find.text('SERVER VERIFIED'), findsNothing);
    });
  });
}
