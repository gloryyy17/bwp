import 'package:flutter/material.dart';

import 'bwp_colors.dart';

/// Builds Material 3 Light (default) and Dark White-Navy-Teal themes for BWP.
abstract final class BwpTheme {
  static ThemeData light() {
    const scheme = ColorScheme(
      brightness: Brightness.light,
      primary: BwpColors.royalBlue,
      onPrimary: Colors.white,
      primaryContainer: BwpColors.blueSoft,
      onPrimaryContainer: BwpColors.royalBlueDark,
      secondary: BwpColors.skyAccent,
      onSecondary: Colors.white,
      secondaryContainer: BwpColors.skySoft,
      onSecondaryContainer: BwpColors.tealDark,
      tertiary: BwpColors.cobaltBlue,
      onTertiary: Colors.white,
      tertiaryContainer: BwpColors.indigoMist,
      onTertiaryContainer: BwpColors.royalBlue,
      error: BwpColors.error,
      onError: Colors.white,
      errorContainer: BwpColors.errorSoft,
      onErrorContainer: Color(0xFF7F1D1D),
      surface: BwpColors.lightSurface,
      onSurface: BwpColors.lightTextPrimary,
      surfaceContainerHighest: BwpColors.lightSurfaceVariant,
      onSurfaceVariant: BwpColors.lightTextSecondary,
      outline: BwpColors.lightOutline,
      outlineVariant: Color(0xFFE2E8F0),
    );

    return _buildTheme(scheme, BwpColors.lightBackground);
  }

  static ThemeData dark() {
    const scheme = ColorScheme(
      brightness: Brightness.dark,
      primary: BwpColors.cobaltLight,
      onPrimary: Color(0xFF0B193E),
      primaryContainer: Color(0xFF1E3A8A),
      onPrimaryContainer: Color(0xFFDBEAFE),
      secondary: BwpColors.skyLight,
      onSecondary: Color(0xFF082F49),
      secondaryContainer: Color(0xFF172554),
      onSecondaryContainer: Color(0xFFBFDBFE),
      tertiary: Color(0xFF7DD3FC),
      onTertiary: Color(0xFF0C4A6E),
      tertiaryContainer: Color(0xFF0F2942),
      onTertiaryContainer: Color(0xFFE0F2FE),
      error: Color(0xFFF87171),
      onError: Color(0xFF450A0A),
      errorContainer: Color(0xFF5C1717),
      onErrorContainer: Color(0xFFFECACA),
      surface: BwpColors.darkSurface,
      onSurface: BwpColors.darkTextPrimary,
      surfaceContainerHighest: BwpColors.darkSurfaceVariant,
      onSurfaceVariant: BwpColors.darkTextSecondary,
      outline: BwpColors.darkOutline,
      outlineVariant: Color(0xFF273449),
    );

    return _buildTheme(scheme, BwpColors.darkBackground);
  }

  static ThemeData _buildTheme(ColorScheme scheme, Color scaffoldBg) {
    final isDark = scheme.brightness == Brightness.dark;
    final baseText = isDark
        ? Typography.material2021().white
        : Typography.material2021().black;

    return ThemeData(
      useMaterial3: true,
      fontFamily: 'Poppins',
      colorScheme: scheme,
      scaffoldBackgroundColor: scaffoldBg,
      textTheme: baseText.copyWith(
        headlineMedium: baseText.headlineMedium?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 23,
          fontWeight: FontWeight.w600,
          letterSpacing: -0.3,
          height: 1.28,
          color: scheme.onSurface,
        ),
        headlineSmall: baseText.headlineSmall?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 20,
          fontWeight: FontWeight.w600,
          letterSpacing: -0.2,
          height: 1.32,
          color: scheme.onSurface,
        ),
        titleLarge: baseText.titleLarge?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 18,
          fontWeight: FontWeight.w600,
          height: 1.35,
          color: scheme.onSurface,
        ),
        titleMedium: baseText.titleMedium?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 16,
          fontWeight: FontWeight.w600,
          height: 1.35,
          color: scheme.onSurface,
        ),
        titleSmall: baseText.titleSmall?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 14.5,
          fontWeight: FontWeight.w500,
          height: 1.35,
          color: scheme.onSurface,
        ),
        bodyLarge: baseText.bodyLarge?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 14,
          fontWeight: FontWeight.w400,
          height: 1.5,
          color: scheme.onSurface,
        ),
        bodyMedium: baseText.bodyMedium?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 13.5,
          fontWeight: FontWeight.w400,
          height: 1.48,
          color: scheme.onSurfaceVariant,
        ),
        bodySmall: baseText.bodySmall?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 12,
          fontWeight: FontWeight.w400,
          height: 1.4,
          color: scheme.onSurfaceVariant,
        ),
        labelLarge: baseText.labelLarge?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 14.5,
          fontWeight: FontWeight.w500,
          letterSpacing: 0.1,
        ),
        labelMedium: baseText.labelMedium?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 12,
          fontWeight: FontWeight.w500,
        ),
        labelSmall: baseText.labelSmall?.copyWith(
          fontFamily: 'Poppins',
          fontSize: 11,
          fontWeight: FontWeight.w500,
        ),
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: scheme.surface,
        foregroundColor: scheme.onSurface,
        elevation: 0,
        scrolledUnderElevation: 0.5,
        surfaceTintColor: Colors.transparent,
        centerTitle: false,
        titleTextStyle: TextStyle(
          fontFamily: 'Poppins',
          fontSize: 18,
          fontWeight: FontWeight.w600,
          letterSpacing: -0.2,
          color: scheme.onSurface,
        ),
      ),
      cardTheme: CardThemeData(
        color: scheme.surface,
        elevation: isDark ? 0 : 1,
        shadowColor: BwpColors.royalBlue.withValues(alpha: 0.07),
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(color: scheme.outlineVariant),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: isDark ? BwpColors.darkSurfaceVariant : Colors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        labelStyle: TextStyle(
          fontFamily: 'Poppins',
          fontSize: 13.5,
          fontWeight: FontWeight.w400,
          color: scheme.onSurfaceVariant,
        ),
        hintStyle: TextStyle(
          fontFamily: 'Poppins',
          fontSize: 13.5,
          fontWeight: FontWeight.w400,
          color: scheme.onSurfaceVariant.withValues(alpha: 0.75),
        ),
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
          borderSide: BorderSide(color: scheme.primary, width: 1.6),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: scheme.error),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(48),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          textStyle: const TextStyle(
            fontFamily: 'Poppins',
            fontSize: 14.5,
            fontWeight: FontWeight.w600,
            letterSpacing: 0.1,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size.fromHeight(46),
          side: BorderSide(color: scheme.outline),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          textStyle: const TextStyle(
            fontFamily: 'Poppins',
            fontSize: 14,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          textStyle: const TextStyle(
            fontFamily: 'Poppins',
            fontSize: 13.5,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
      chipTheme: ChipThemeData(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        side: BorderSide(color: scheme.outlineVariant),
        labelStyle: const TextStyle(
          fontFamily: 'Poppins',
          fontSize: 12.5,
          fontWeight: FontWeight.w500,
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: scheme.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 3,
        height: 68,
        indicatorColor: scheme.primaryContainer,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontFamily: 'Poppins',
            fontSize: 11.5,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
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
