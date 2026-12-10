import 'package:bwp_donor_app/app.dart';
import 'package:bwp_donor_app/core/config/app_config.dart';
import 'package:bwp_donor_app/core/storage/secure_token_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fake_api_client.dart';

void main() {
  testWidgets(
    'renders 5 bottom navigation tabs and switches language en -> mr -> hi',
    (WidgetTester tester) async {
      final storage = MemoryTokenStorage();
      await tester.pumpWidget(
        BwpDonorApp(
          config: const AppConfig(
            apiBaseUrl: 'http://10.0.2.2:8000',
            mockMode: true,
          ),
          tokenStorage: storage,
          apiClient: FakeBwpApiClient(),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Home'), findsOneWidget);
      expect(find.text('Causes'), findsOneWidget);
      expect(find.text('Donate'), findsOneWidget);
      expect(find.text('My Giving'), findsOneWidget);
      expect(find.text('Profile'), findsOneWidget);

      expect(
        find.text('Monastic Healthcare & Medicine Support'),
        findsWidgets,
      );

      await tester.tap(find.text('Profile'));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(ChoiceChip, 'मराठी'));
      await tester.pumpAndSettle();

      expect(find.text('मुख्यपृष्ठ'), findsOneWidget);
      expect(find.text('दानकर्ता प्रोफाइल'), findsOneWidget);
      expect(await storage.readLanguageCode(), 'mr');

      await tester.tap(find.widgetWithText(ChoiceChip, 'हिन्दी'));
      await tester.pumpAndSettle();

      expect(find.text('होम'), findsOneWidget);
      expect(find.text('दानदाता प्रोफाइल'), findsOneWidget);
      expect(await storage.readLanguageCode(), 'hi');
    },
  );
}
