import 'package:flutter/material.dart';

/// Original BWP (Buddhist Welfare Program) semantic color system.
///
/// Light mode ("Bodhi Parchment"): warm ivory surfaces, deep sangha maroon,
/// luminous saffron-amber, and bodhi-leaf teal.
/// Dark mode ("Obsidian Vihara"): deep obsidian slate with warm amber & jade accents.
abstract final class BwpColors {
  // Brand Core
  static const Color saffron = Color(0xFFD97706);
  static const Color saffronLight = Color(0xFFF59E0B);
  static const Color saffronSoft = Color(0xFFFEF3C7);

  static const Color sanghaMaroon = Color(0xFF6B1D2F);
  static const Color sanghaMaroonLight = Color(0xFF8C2D43);
  static const Color lotusRose = Color(0xFFE1637F);

  static const Color bodhiTeal = Color(0xFF0F766E);
  static const Color bodhiTealLight = Color(0xFF2DD4BF);
  static const Color bodhiTealSoft = Color(0xFFCCFBF1);

  // Light Surfaces
  static const Color lightBackground = Color(0xFFFAF7F2);
  static const Color lightSurface = Color(0xFFFFFFFF);
  static const Color lightSurfaceVariant = Color(0xFFF2ECE1);
  static const Color lightOutline = Color(0xFFE4DDD1);
  static const Color lightTextPrimary = Color(0xFF1C1917);
  static const Color lightTextSecondary = Color(0xFF665E57);

  // Dark Surfaces
  static const Color darkBackground = Color(0xFF0F1116);
  static const Color darkSurface = Color(0xFF171A22);
  static const Color darkSurfaceVariant = Color(0xFF1F2430);
  static const Color darkOutline = Color(0xFF2D3343);
  static const Color darkTextPrimary = Color(0xFFF5F0E6);
  static const Color darkTextSecondary = Color(0xFFA8A29E);

  // Semantic Status
  static const Color success = Color(0xFF15803D);
  static const Color successSoft = Color(0xFFDCFCE7);
  static const Color warning = Color(0xFFB45309);
  static const Color warningSoft = Color(0xFFFEF3C7);
  static const Color error = Color(0xFFB91C1C);
  static const Color errorSoft = Color(0xFFFEE2E2);
  static const Color info = Color(0xFF0369A1);
  static const Color infoSoft = Color(0xFFE0F2FE);

  // Spacing Scale
  static const double xs = 4;
  static const double sm = 8;
  static const double md = 16;
  static const double lg = 24;
  static const double xl = 32;
}
