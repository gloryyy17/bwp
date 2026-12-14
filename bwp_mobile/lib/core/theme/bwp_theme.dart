import 'package:flutter/material.dart';

import 'bwp_colors.dart';

/// Builds original Material 3 Light and Dark themes for BWP.
abstract final class BwpTheme {
  static ThemeData light() {
    const scheme = ColorScheme(
      brightness: Brightness.light,
      primary: BwpColors.saffron,
      onPrimary: Colors.white,
      primaryContainer: BwpColors.saffronSoft,
      onPrimaryContainer: Color(0xFF451A03),
      secondary: BwpColors.sanghaMaroon,
      onSecondary: Colors.white,
      secondaryContainer: Color(0xFFFBE7EC),
      onSecondaryContainer: Color(0xFF4A0F1D),
      tertiary: BwpColors.bodhiTeal,
      onTertiary: Colors.white,
      tertiaryContainer: BwpColors.bodhiTealSoft,
      onTertiaryContainer: Color(0xFF042F2E),
      error: BwpColors.error,
      onError: Colors.white,
      errorContainer: BwpColors.errorSoft,
      onErrorContainer: Color(0xFF7F1D1D),
      surface: BwpColors.lightSurface,
      onSurface: BwpColors.lightTextPrimary,
      surfaceContainerHighest: BwpColors.lightSurfaceVariant,
      onSurfaceVariant: BwpColors.lightTextSecondary,
      outline: BwpColors.lightOutline,
      outlineVariant: Color(0xFFEDE6DA),
    );

    return _buildTheme(scheme, BwpColors.lightBackground);
  }

  static ThemeData dark() {
    const scheme = ColorScheme(
      brightness: Brightness.dark,
      primary: BwpColors.saffronLight,
      onPrimary: Color(0xFF1F1300),
      primaryContainer: Color(0xFF4A2E00),
      onPrimaryContainer: Color(0xFFFDE68A),
      secondary: BwpColors.lotusRose,
      onSecondary: Color(0xFF2B0812),
      secondaryContainer: Color(0xFF4C1423),
      onSecondaryContainer: Color(0xFFFFD9E2),
      tertiary: BwpColors.bodhiTealLight,
      onTertiary: Color(0xFF022C22),
      tertiaryContainer: Color(0xFF0F3D37),
      onTertiaryContainer: Color(0xFF99F6E4),
      error: Color(0xFFF87171),
      onError: Color(0xFF450A0A),
      errorContainer: Color(0xFF5C1717),
      onErrorContainer: Color(0xFFFECACA),
      surface: BwpColors.darkSurface,
      onSurface: BwpColors.darkTextPrimary,
      surfaceContainerHighest: BwpColors.darkSurfaceVariant,
      onSurfaceVariant: BwpColors.darkTextSecondary,
      outline: BwpColors.darkOutline,
      outlineVariant: Color(0xFF242936),
    );

    return _buildTheme(scheme, BwpColors.darkBackground);
  }

  static ThemeData _buildTheme(ColorScheme scheme, Color scaffoldBg) {
    final isDark = scheme.brightness == Brightness.dark;
    final baseText = isDark ? Typography.material2021().white : Typography.material2021().black;

    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: scaffoldBg,
      textTheme: baseText.copyWith(
        headlineMedium: baseText.headlineMedium?.copyWith(
          fontWeight: FontWeight.w800,
          letterSpacing: -0.5,
          color: scheme.onSurface,
        ),
        headlineSmall: baseText.headlineSmall?.copyWith(
          fontWeight: FontWeight.w700,
          letterSpacing: -0.3,
          color: scheme.onSurface,
        ),
        titleLarge: baseText.titleLarge?.copyWith(
          fontWeight: FontWeight.w700,
          color: scheme.onSurface,
        ),
        titleMedium: baseText.titleMedium?.copyWith(
          fontWeight: FontWeight.w600,
          color: scheme.onSurface,
        ),
        bodyLarge: baseText.bodyLarge?.copyWith(
          height: 1.45,
          color: scheme.onSurface,
        ),
        bodyMedium: baseText.bodyMedium?.copyWith(
          height: 1.45,
          color: scheme.onSurfaceVariant,
        ),
        labelLarge: baseText.labelLarge?.copyWith(
          fontWeight: FontWeight.w700,
          letterSpacing: 0.2,
        ),
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: scaffoldBg,
        foregroundColor: scheme.onSurface,
        elevation: 0,
        scrolledUnderElevation: 0.5,
        centerTitle: false,
        titleTextStyle: TextStyle(
          fontSize: 20,
          fontWeight: FontWeight.w800,
          letterSpacing: -0.3,
          color: scheme.onSurface,
        ),
      ),
      cardTheme: CardThemeData(
        color: scheme.surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: BorderSide(color: scheme.outlineVariant),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: isDark ? BwpColors.darkSurfaceVariant : const Color(0xFFFDFBF7),
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: scheme.outline),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: scheme.outline),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: scheme.primary, width: 1.8),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: scheme.error),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          textStyle: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w700,
            letterSpacing: 0.2,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size.fromHeight(48),
          side: BorderSide(color: scheme.outline),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          textStyle: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      chipTheme: ChipThemeData(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        side: BorderSide(color: scheme.outlineVariant),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: scheme.surface,
        elevation: 4,
        height: 70,
        indicatorColor: scheme.primaryContainer,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontSize: 11.5,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            color: selected ? scheme.primary : scheme.onSurfaceVariant,
          );
        }),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }
}
