import 'package:bwp_donor_app/core/constants/currency_formatter.dart';
import 'package:bwp_donor_app/core/models/domain_models.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('CurrencyFormatter', () {
    test('formats whole rupee paise cleanly', () {
      expect(CurrencyFormatter.formatPaise(100), '₹1');
      expect(CurrencyFormatter.formatPaise(10000), '₹100');
      expect(CurrencyFormatter.formatPaise(50000), '₹500');
    });

    test('formats fractional paise with two decimals', () {
      expect(CurrencyFormatter.formatPaise(150), '₹1.50');
      expect(CurrencyFormatter.formatPaise(10050), '₹100.50');
    });
  });

  group('Backend Contract Models', () {
    test('parses CauseItem matching openapi.json MockCauseItem', () {
      final cause = CauseItem.fromJson(
        const {
          'id': '00000000-0000-4000-8000-000000000101',
          'title': 'Monastic Healthcare & Medicine Support',
          'description': 'Essential medical aid',
          'category': 'HEALTHCARE',
          'status': 'ACTIVE',
          'min_allocation_paise': 10000,
        },
        isMockContract: true,
      );

      expect(cause.id, '00000000-0000-4000-8000-000000000101');
      expect(cause.status, CauseStatus.active);
      expect(cause.minAllocationPaise, 10000);
      expect(cause.isMockContract, isTrue);
    });

    test('parses DonationPreviewResponse without faking verified payment', () {
      final preview = DonationPreviewResponse.fromJson(const {
        'mock': true,
        'notice': 'MOCK_MODE response only',
        'cause_id': '00000000-0000-4000-8000-000000000101',
        'amount_paise': 50000,
        'currency': 'INR',
        'simulated_provider': 'MOCK',
        'creates_verified_payment': false,
        'creates_ledger_entry': false,
      });

      expect(preview.mock, isTrue);
      expect(preview.createsVerifiedPayment, isFalse);
      expect(preview.createsLedgerEntry, isFalse);
      expect(preview.amountPaise, 50000);
    });
  });
}
