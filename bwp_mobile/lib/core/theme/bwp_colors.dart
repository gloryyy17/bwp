import 'package:flutter/material.dart';

/// BWP (Buddhist Welfare Program) Light-first semantic color system:
/// clean white & light-blue surfaces with Deep Navy Blue, Buddhist-inspired
/// Cobalt Blue, Welfare Teal, and warm Saffron/Golden accents.
abstract final class BwpColors {
  // Primary Navy Blue & Buddhist-Inspired Blue
  static const Color royalBlue = Color(0xFF16296B);
  static const Color royalBlueDark = Color(0xFF0F1D4F);
  static const Color cobaltBlue = Color(0xFF2548B8);
  static const Color cobaltLight = Color(0xFF60A5FA);
  static const Color blueSoft = Color(0xFFE6EDFF);
  static const Color lightBlueCard = Color(0xFFF3F7FF);

  // Welfare Teal Accents
  static const Color skyAccent = Color(0xFF0D9488);
  static const Color tealDark = Color(0xFF0F766E);
  static const Color skyLight = Color(0xFF2DD4BF);
  static const Color skySoft = Color(0xFFD5F7F2);

  // Warm Saffron / Golden Accents
  static const Color saffron = Color(0xFFD98218);
  static const Color saffronLight = Color(0xFFF5B041);
  static const Color saffronSoft = Color(0xFFFEF3DC);

  static const Color indigoMist = Color(0xFFEEF2FF);

  // Light Surfaces (White & Very Light Blue-White)
  static const Color lightBackground = Color(0xFFF7F9FD);
  static const Color lightSurface = Color(0xFFFFFFFF);
  static const Color lightSurfaceVariant = Color(0xFFEEF3FA);
  static const Color lightOutline = Color(0xFFDCE5F2);
  static const Color lightTextPrimary = Color(0xFF131C31);
  static const Color lightTextSecondary = Color(0xFF526077);

  // Dark Surfaces (retained for explicit dark-mode toggle only)
  static const Color darkBackground = Color(0xFF0B1120);
  static const Color darkSurface = Color(0xFF111827);
  static const Color darkSurfaceVariant = Color(0xFF1E293B);
  static const Color darkOutline = Color(0xFF334155);
  static const Color darkTextPrimary = Color(0xFFF8FAFC);
  static const Color darkTextSecondary = Color(0xFF94A3B8);

  // Semantic Status
  static const Color success = Color(0xFF15803D);
  static const Color successSoft = Color(0xFFDCFCE7);
  static const Color warning = Color(0xFFD97706);
  static const Color warningSoft = Color(0xFFFEF3C7);
  static const Color error = Color(0xFFDC2626);
  static const Color errorSoft = Color(0xFFFEE2E2);
  static const Color info = Color(0xFF0284C7);
  static const Color infoSoft = Color(0xFFE0F2FE);

  // Spacing Scale
  static const double xs = 4;
  static const double sm = 8;
  static const double md = 16;
  static const double lg = 24;
  static const double xl = 32;
}
