import 'dart:convert';
import 'dart:math';

/// Strong password validation and cryptographic password suggestion helpers.
abstract final class PasswordValidator {
  static const Set<String> _commonWeakPasswords = {
    'password',
    'password123',
    '12345678',
    '123456789',
    '1234567890',
    'qwerty123',
    'admin123',
    'bwp12345',
    'welcome123',
    'letmein123',
    'iloveyou',
    'india123',
  };

  static const List<String> _wordBank = [
    'Dhamma',
    'Karuna',
    'Maitri',
    'Sangha',
    'Bodhi',
    'Pragya',
    'Sila',
    'Upasana',
  ];

  static const String _symbols = '!@#\$%&*?';

  /// Returns null when valid, or a clear user-facing error message if simple/weak.
  static String? validate(String? value) {
    if (value == null || value.isEmpty) {
      return 'Password is required.';
    }
    if (utf8.encode(value).length > 72) {
      return 'Password must not exceed 72 UTF-8 bytes.';
    }
    final lowered = value.trim().toLowerCase();
    if (_commonWeakPasswords.contains(lowered)) {
      return 'Simple passwords are not accepted. Use the suggested password.';
    }
    if (RegExp(r'^(.)\1+$').hasMatch(value) ||
        lowered.contains('123456') ||
        lowered.contains('abcdef') ||
        lowered.contains('qwerty')) {
      return 'Avoid sequential or repeated characters.';
    }
    if (value.length < 8) {
      return 'Use at least 8 characters.';
    }
    if (!RegExp(r'[A-Z]').hasMatch(value)) {
      return 'Include at least 1 uppercase letter (A-Z).';
    }
    if (!RegExp(r'[a-z]').hasMatch(value)) {
      return 'Include at least 1 lowercase letter (a-z).';
    }
    if (!RegExp(r'\d').hasMatch(value)) {
      return 'Include at least 1 number (0-9).';
    }
    if (!RegExp(r'[!@#$%^&*()_+\-=\[\]{};:"\\|,.<>/?~`]').hasMatch(value)) {
      return 'Include at least 1 special character (e.g. @, #, !).';
    }
    return null;
  }

  /// Score from 0 to 5 for visual strength meter.
  static int strengthScore(String value) {
    if (value.isEmpty) return 0;
    var score = 0;
    if (value.length >= 8) score++;
    if (RegExp(r'[A-Z]').hasMatch(value)) score++;
    if (RegExp(r'[a-z]').hasMatch(value)) score++;
    if (RegExp(r'\d').hasMatch(value)) score++;
    if (RegExp(r'[!@#$%^&*()_+\-=\[\]{};:"\\|,.<>/?~`]').hasMatch(value)) {
      score++;
    }
    if (_commonWeakPasswords.contains(value.trim().toLowerCase())) {
      return 1;
    }
    return score;
  }

  /// Generates a strong, readable cryptographic password.
  static String suggestStrongPassword() {
    final rng = Random.secure();
    final w1 = _wordBank[rng.nextInt(_wordBank.length)];
    final w2 = _wordBank[rng.nextInt(_wordBank.length)];
    final sym = _symbols[rng.nextInt(_symbols.length)];
    final numPart = 10 + rng.nextInt(89);
    return '$w1$sym$w2$numPart!';
  }
}
