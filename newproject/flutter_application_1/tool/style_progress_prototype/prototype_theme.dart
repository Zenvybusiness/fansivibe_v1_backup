import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:flutter/material.dart';

/// Theme and surface helpers for the H06-R3 Style Progress prototype.
///
/// Uses [FansivibeTheme.lightTheme] as the primary light theme and provides a
/// cohesive Digital Atelier dark theme variant for Phase 4 dark-mode review.
abstract final class PrototypeTheme {
  static ThemeData get light => FansivibeTheme.lightTheme;

  static ThemeData get dark {
    const colors = ColorScheme.dark(
      primary: Color(0xFF8EC5A7),
      onPrimary: Color(0xFF0E261B),
      primaryContainer: Color(0xFF1B3B2B),
      onPrimaryContainer: Color(0xFFD5EDE0),
      secondary: Color(0xFFB5C0B2),
      secondaryContainer: Color(0xFF2B2A24),
      onSecondaryContainer: Color(0xFFE7E2D6),
      surface: Color(0xFF141814),
      surfaceContainerLowest: Color(0xFF1A1F1A),
      surfaceContainerLow: Color(0xFF1F251F),
      surfaceContainer: Color(0xFF252C25),
      surfaceContainerHigh: Color(0xFF2C342C),
      surfaceContainerHighest: Color(0xFF343D34),
      onSurface: Color(0xFFF0EDE5),
      onSurfaceVariant: Color(0xFFB3BCB1),
      outline: Color(0xFF7B8579),
      outlineVariant: Color(0xFF394239),
      error: Color(0xFFE68A82),
      onError: Color(0xFF3B120E),
      errorContainer: Color(0xFF4D1E1A),
      onErrorContainer: Color(0xFFFADAD7),
    );
    final controlShape = RoundedRectangleBorder(
      borderRadius: FansivibeRadius.smdBorder,
    );
    const target = Size.square(FansivibeLayout.touchTarget);

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: colors,
      fontFamily: FansivibeTypography.textFamily,
      scaffoldBackgroundColor: colors.surface,
      cardColor: colors.surfaceContainerLow,
      dividerColor: colors.outlineVariant,
      textTheme: TextTheme(
        displayLarge: FansivibeTypography.displayLarge.copyWith(
          color: colors.onSurface,
        ),
        headlineMedium: FansivibeTypography.headlineMedium.copyWith(
          color: colors.onSurface,
        ),
        titleLarge: FansivibeTypography.titleLarge.copyWith(
          color: colors.onSurface,
        ),
        bodyLarge: FansivibeTypography.bodyLarge.copyWith(
          color: colors.onSurface,
        ),
        bodyMedium: FansivibeTypography.bodyMedium.copyWith(
          color: colors.onSurfaceVariant,
        ),
        labelMedium: FansivibeTypography.labelMedium.copyWith(
          color: colors.onSurfaceVariant,
        ),
        labelSmall: FansivibeTypography.labelSmall.copyWith(
          color: colors.onSurfaceVariant,
        ),
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: colors.surface,
        foregroundColor: colors.onSurface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: true,
        titleTextStyle: FansivibeTypography.headlineMedium.copyWith(
          color: colors.onSurface,
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: target,
          backgroundColor: colors.primary,
          foregroundColor: colors.onPrimary,
          shape: controlShape,
          animationDuration: FansivibeLayout.feedbackDuration,
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: target,
          foregroundColor: colors.primary,
          side: BorderSide(color: colors.outline),
          shape: controlShape,
          animationDuration: FansivibeLayout.feedbackDuration,
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          minimumSize: target,
          foregroundColor: colors.primary,
          shape: controlShape,
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: colors.surfaceContainerLow,
        selectedColor: colors.primaryContainer,
        labelStyle: FansivibeTypography.labelSmall.copyWith(
          color: colors.onSurface,
        ),
        side: BorderSide(color: colors.outlineVariant),
        shape: controlShape,
        padding: const EdgeInsets.symmetric(horizontal: FansivibeSpacing.sm),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: colors.surfaceContainerLow,
        contentPadding: const EdgeInsets.all(FansivibeSpacing.md),
        border: OutlineInputBorder(
          borderRadius: FansivibeRadius.smdBorder,
          borderSide: BorderSide(color: colors.outline),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: FansivibeRadius.smdBorder,
          borderSide: BorderSide(color: colors.outline),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: FansivibeRadius.smdBorder,
          borderSide: BorderSide(color: colors.primary, width: 2),
        ),
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(
        color: colors.primary,
        linearTrackColor: colors.primaryContainer,
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: colors.surfaceContainerLow,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: FansivibeRadius.baseBorder),
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: colors.primaryContainer,
        contentTextStyle: FansivibeTypography.bodyMedium.copyWith(
          color: colors.onPrimaryContainer,
        ),
        behavior: SnackBarBehavior.floating,
        shape: controlShape,
      ),
    );
  }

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
