import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:flutter/material.dart';

/// Brightness-aware surface and semantic color helpers for Style Progress.
///
/// Derives all primary, neutral, and outline colors from
/// [Theme.of(context).colorScheme] and [FansivibeColors] so light and dark
/// themes stay consistent with the Digital Atelier design system.
abstract final class StyleProgressTheme {
  static bool isDark(BuildContext context) =>
      Theme.of(context).brightness == Brightness.dark;

  static Color cardSurface(BuildContext context) =>
      Theme.of(context).colorScheme.surfaceContainerLowest;

  static Color subtleSurface(BuildContext context) =>
      Theme.of(context).colorScheme.surfaceContainerLow;

  static Color warmAccentSurface(BuildContext context) => isDark(context)
      ? Theme.of(context).colorScheme.secondaryContainer
      : FansivibeColors.sand;

  static Color successColor(BuildContext context) =>
      isDark(context) ? const Color(0xFF7AC49A) : FansivibeColors.success;

  static Color successSurface(BuildContext context) => isDark(context)
      ? const Color(0xFF1A3426)
      : FansivibeColors.successContainer;

  static Color onSuccessSurface(BuildContext context) => isDark(context)
      ? const Color(0xFFCDEBD9)
      : FansivibeColors.onSuccessContainer;

  static Color warningColor(BuildContext context) =>
      isDark(context) ? const Color(0xFFE0B06A) : FansivibeColors.warning;

  static Color warningSurface(BuildContext context) =>
      isDark(context) ? const Color(0xFF332614) : const Color(0xFFF6ECDC);
}
