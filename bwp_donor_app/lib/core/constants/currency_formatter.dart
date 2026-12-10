import 'package:intl/intl.dart';

/// Formats integer paise values from Person A's backend into INR display strings.
///
/// All monetary calculations and payloads stay in integer paise (`int`) to prevent
/// floating-point rounding discrepancies.
class CurrencyFormatter {
  CurrencyFormatter._();

  static final NumberFormat _inrDecimal = NumberFormat.currency(
    locale: 'en_IN',
    symbol: '₹',
    decimalDigits: 2,
  );

  static final NumberFormat _inrWhole = NumberFormat.currency(
    locale: 'en_IN',
    symbol: '₹',
    decimalDigits: 0,
  );

  static String formatPaise(int paise, {bool showZeroPaise = false}) {
    final rupees = paise / 100.0;
    if (!showZeroPaise && paise % 100 == 0) {
      return _inrWhole.format(paise ~/ 100);
    }
    return _inrDecimal.format(rupees);
  }
}
