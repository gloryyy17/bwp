import 'package:intl/intl.dart';

/// Exact integer-paise to Indian Rupee formatting & parsing utilities.
abstract final class CurrencyFormatter {
  static final NumberFormat _inrWhole = NumberFormat.currency(
    locale: 'en_IN',
    symbol: '₹',
    decimalDigits: 0,
  );

  static final NumberFormat _inrDecimal = NumberFormat.currency(
    locale: 'en_IN',
    symbol: '₹',
    decimalDigits: 2,
  );

  /// Formats integer paise to INR (e.g. 50000 -> ₹500, 50050 -> ₹500.50).
  static String formatPaise(int paise, {bool alwaysShowDecimals = false}) {
    final rupees = paise / 100.0;
    if (!alwaysShowDecimals && paise % 100 == 0) {
      return _inrWhole.format(paise ~/ 100);
    }
    return _inrDecimal.format(rupees);
  }

  /// Compact Indian formatting (e.g. ₹12.4L, ₹85.0K).
  static String formatCompactPaise(int paise) {
    final rupees = paise / 100.0;
    if (rupees >= 10000000) {
      return '₹${(rupees / 10000000).toStringAsFixed(2)} Cr';
    }
    if (rupees >= 100000) {
      return '₹${(rupees / 100000).toStringAsFixed(2)} L';
    }
    if (rupees >= 1000) {
      return '₹${(rupees / 1000).toStringAsFixed(1)}K';
    }
    return formatPaise(paise);
  }

  /// Parses an INR decimal text string into exact integer paise without float error.
  /// Returns null when invalid or <= 0.
  static int? parseRupeesToPaise(String raw) {
    final cleaned = raw.trim().replaceAll(',', '').replaceAll('₹', '');
    if (cleaned.isEmpty) return null;
    final match = RegExp(r'^(\d+)(?:\.(\d{1,2}))?$').firstMatch(cleaned);
    if (match == null) return null;

    final whole = int.tryParse(match.group(1)!) ?? 0;
    final fracRaw = match.group(2) ?? '';
    final fracPadded = fracRaw.padRight(2, '0');
    final frac = int.tryParse(fracPadded) ?? 0;
    final total = whole * 100 + frac;
    return total > 0 ? total : null;
  }
}
