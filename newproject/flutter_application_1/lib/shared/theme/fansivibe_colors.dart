import 'package:flutter/material.dart';

abstract final class FansivibeColors {
  FansivibeColors._();

  // ── Base layers ──
  static const Color surface = Color(0xFFFAF8F3);
  static const Color surfaceContainerLowest = Color(0xFFFFFCF7);

  // ── Section / card layers ──
  static const Color surfaceContainerLow = Color(0xFFF6F2E9);
  static const Color surfaceContainer = Color(0xFFF1EDE2);
  static const Color surfaceContainerHigh = Color(0xFFEAE5D9);
  static const Color surfaceContainerHighest = Color(0xFFE7E2D6);

  // ── Brand palette ──
  static const Color primary = Color(0xFF204735);
  static const Color primaryContainer = Color(0xFFE3E9D8);
  static const Color onPrimary = Color(0xFFFFFFFF);

  // ── Text ──
  static const Color onSurface = Color(0xFF202620);
  static const Color secondary = Color(0xFF535D52);

  static const Color onPrimaryContainer = Color(0xFF204735);
  static const Color sand = Color(0xFFF0E9D8);
  static const Color outline = Color(0xFF767A6E);
  static const Color disabledSurface = Color(0xFFE8E5DD);
  static const Color disabledText = Color(0xFF686D64);
  static const Color onImage = Colors.white;
  static const Color imageScrim = Color(0xB31A211B);

  // ── Utility ──
  static const Color outlineVariant = Color(0xFFD6D1C2);

  // ── Semantic ──
  static const Color success = Color(0xFF2D6546);
  static const Color successContainer = Color(0xFFE1EADD);
  static const Color onSuccessContainer = Color(0xFF264F37);
  static const Color warning = Color(0xFF825419);
  static const Color error = Color(0xFFA13C34);

  // ── Legacy aliases (kept for backward compatibility; prefer new names) ──
  static const Color accentGold = primary;
  static const Color textPrimary = onSurface;
  static const Color textSecondary = secondary;
  static const Color background = surface;
}
