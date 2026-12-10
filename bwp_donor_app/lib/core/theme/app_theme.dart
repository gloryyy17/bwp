import 'package:flutter/material.dart';

/// NGO-inspired Material 3 design system for the Buddhist Welfare Program (BWP).
class BwpColors {
  BwpColors._();

  static const Color saffron = Color(0xFFC86D18);
  static const Color saffronDark = Color(0xFF9A4E0B);
  static const Color saffronSoft = Color(0xFFFFF3E0);

  static const Color maroon = Color(0xFF6B1D2F);
  static const Color maroonSoft = Color(0xFFF9EAEE);

  static const Color sage = Color(0xFF2E6F5E);
  static const Color sageSoft = Color(0xFFE7F3EF);

  static const Color background = Color(0xFFFAF7F2);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color surfaceMuted = Color(0xFFF4EFE6);
  static const Color border = Color(0xFFE6DDD0);

  static const Color textPrimary = Color(0xFF1F1A17);
  static const Color textSecondary = Color(0xFF5E534B);

  static const Color success = Color(0xFF1E7A4C);
  static const Color warning = Color(0xFFB45309);
  static const Color error = Color(0xFFB91C1C);
  static const Color info = Color(0xFF1D4ED8);
}

class BwpTheme {
  BwpTheme._();

  static ThemeData light() {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: BwpColors.saffron,
      brightness: Brightness.light,
      primary: BwpColors.saffron,
      onPrimary: Colors.white,
      primaryContainer: BwpColors.saffronSoft,
      onPrimaryContainer: BwpColors.saffronDark,
      secondary: BwpColors.maroon,
      onSecondary: Colors.white,
      secondaryContainer: BwpColors.maroonSoft,
      onSecondaryContainer: BwpColors.maroon,
      tertiary: BwpColors.sage,
      onTertiary: Colors.white,
      tertiaryContainer: BwpColors.sageSoft,
      onTertiaryContainer: BwpColors.sage,
      surface: BwpColors.surface,
      onSurface: BwpColors.textPrimary,
      error: BwpColors.error,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: BwpColors.background,
      appBarTheme: const AppBarTheme(
        backgroundColor: BwpColors.surface,
        foregroundColor: BwpColors.textPrimary,
        elevation: 0,
        scrolledUnderElevation: 1,
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: BwpColors.textPrimary,
          fontSize: 19,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.2,
        ),
      ),
      cardTheme: CardThemeData(
        color: BwpColors.surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: BwpColors.border),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: BwpColors.surface,
        indicatorColor: BwpColors.saffronSoft,
        elevation: 3,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final isSelected = states.contains(WidgetState.selected);
          return TextStyle(
            fontSize: 12,
            fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
            color: isSelected ? BwpColors.saffronDark : BwpColors.textSecondary,
          );
        }),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final isSelected = states.contains(WidgetState.selected);
          return IconThemeData(
            color: isSelected ? BwpColors.saffronDark : BwpColors.textSecondary,
            size: 24,
          );
        }),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: BwpColors.saffron,
          foregroundColor: Colors.white,
          minimumSize: const Size(0, 48),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          textStyle: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: BwpColors.maroon,
          minimumSize: const Size(0, 48),
          side: const BorderSide(color: BwpColors.border),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          textStyle: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: BwpColors.surface,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: BwpColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: BwpColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: BwpColors.saffron, width: 1.5),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: BwpColors.surfaceMuted,
        selectedColor: BwpColors.saffronSoft,
        side: const BorderSide(color: BwpColors.border),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
        ),
        labelStyle: const TextStyle(
          fontSize: 13,
          fontWeight: FontWeight.w500,
          color: BwpColors.textPrimary,
        ),
      ),
      dividerTheme: const DividerThemeData(
        color: BwpColors.border,
        thickness: 1,
      ),
    );
  }
}
