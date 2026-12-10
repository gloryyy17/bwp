import 'package:bwp_donor_app/app.dart';
import 'package:bwp_donor_app/core/config/app_config.dart';
import 'package:bwp_donor_app/core/l10n/app_localizations.dart';
import 'package:bwp_donor_app/core/models/domain_models.dart';
import 'package:bwp_donor_app/core/storage/secure_token_storage.dart';
import 'package:bwp_donor_app/features/causes/cause_detail_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fake_api_client.dart';

void main() {
  testWidgets(
    'Home category tap filters CausesTab and search filters results',
    (tester) async {
      await tester.pumpWidget(
        BwpDonorApp(
          config: const AppConfig(
            apiBaseUrl: 'http://10.0.2.2:8000',
            mockMode: true,
          ),
          tokenStorage: MemoryTokenStorage(),
          apiClient: FakeBwpApiClient(),
        ),
      );
      await tester.pumpAndSettle();

      // Verify progress bar text renders when server totals exist.
      expect(find.text('Raised: ₹2,500'), findsWidgets);

      // Tap Healthcare category tile on Home -> switches to Causes tab filtered to HEALTHCARE.
      await tester.tap(find.text('Healthcare').first);
      await tester.pumpAndSettle();

      expect(
        find.text('Monastic Healthcare & Medicine Support'),
        findsWidgets,
      );
      expect(
        find.text('Community Education & Scholarship Fund'),
        findsNothing,
      );

      // Clear category filter via "View All" chip and search for Scholarship.
      await tester.tap(find.widgetWithText(FilterChip, 'View All'));
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField), 'Scholarship');
      await tester.pumpAndSettle();

      expect(
        find.text('Community Education & Scholarship Fund'),
        findsWidgets,
      );
    },
  );

  testWidgets('CauseDetailScreen displays verified utilization report',
      (tester) async {
    const cause = CauseItem(
      id: '00000000-0000-4000-8000-000000000101',
      title: 'Monastic Healthcare & Medicine Support',
      description: 'Essential medical aid.',
      category: 'HEALTHCARE',
      status: CauseStatus.active,
      minAllocationPaise: 10000,
      collectedPaise: 250000,
      targetPaise: 500000,
    );

    await tester.pumpWidget(
      MaterialApp(
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        home: CauseDetailScreen(
          initialCause: cause,
          apiClient: FakeBwpApiClient(),
          onDonate: (_) {},
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Q3 Medical Clinic Supplies'), findsOneWidget);
    expect(find.text('VERIFIED'), findsOneWidget);
    expect(find.textContaining('INV-2026-0091'), findsOneWidget);
  });
}
