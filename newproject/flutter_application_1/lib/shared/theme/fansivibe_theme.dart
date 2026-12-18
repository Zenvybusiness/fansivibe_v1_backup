import 'package:flutter/material.dart';

import 'fansivibe_colors.dart';
import 'fansivibe_layout.dart';
import 'fansivibe_radius.dart';
import 'fansivibe_spacing.dart';
import 'fansivibe_typography.dart';

abstract final class FansivibeTheme {
  static final ThemeData lightTheme = _build();

  // Older widget harnesses use this historical name for the default theme.
  static ThemeData get darkTheme => lightTheme;

  static ThemeData _build() {
    const colors = ColorScheme.light(
      primary: FansivibeColors.primary,
      onPrimary: FansivibeColors.onPrimary,
      primaryContainer: FansivibeColors.primaryContainer,
      onPrimaryContainer: FansivibeColors.onPrimaryContainer,
      secondary: FansivibeColors.secondary,
      secondaryContainer: FansivibeColors.sand,
      onSecondaryContainer: FansivibeColors.onSurface,
      surface: FansivibeColors.surface,
      surfaceContainerLowest: FansivibeColors.surfaceContainerLowest,
      surfaceContainerLow: FansivibeColors.surfaceContainerLow,
      surfaceContainer: FansivibeColors.surfaceContainer,
      surfaceContainerHigh: FansivibeColors.surfaceContainerHigh,
      surfaceContainerHighest: FansivibeColors.surfaceContainerHighest,
      onSurface: FansivibeColors.onSurface,
      onSurfaceVariant: FansivibeColors.secondary,
      outline: FansivibeColors.outline,
      outlineVariant: FansivibeColors.outlineVariant,
      error: FansivibeColors.error,
    );
    final controlShape = RoundedRectangleBorder(
      borderRadius: FansivibeRadius.smdBorder,
    );
    const target = Size.square(FansivibeLayout.touchTarget);
    final stateOverlay = WidgetStateProperty.resolveWith<Color?>((states) {
      if (states.contains(WidgetState.focused)) {
        return colors.onSurface.withValues(alpha: .17);
      }
      if (states.contains(WidgetState.pressed)) {
        return colors.onSurface.withValues(alpha: .13);
      }
      if (states.contains(WidgetState.hovered)) {
        return colors.onSurface.withValues(alpha: .07);
      }
      return null;
    });
    OutlineInputBorder inputBorder(Color color, {double width = 1}) =>
        OutlineInputBorder(
          borderRadius: FansivibeRadius.smdBorder,
          borderSide: BorderSide(color: color, width: width),
        );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colors,
      fontFamily: FansivibeTypography.textFamily,
      scaffoldBackgroundColor: colors.surface,
      cardColor: colors.surfaceContainerLow,
      dividerColor: colors.outlineVariant,
      textTheme: const TextTheme(
        displayLarge: FansivibeTypography.displayLarge,
        headlineMedium: FansivibeTypography.headlineMedium,
        titleLarge: FansivibeTypography.titleLarge,
        bodyLarge: FansivibeTypography.bodyLarge,
        bodyMedium: FansivibeTypography.bodyMedium,
        labelMedium: FansivibeTypography.labelMedium,
        labelSmall: FansivibeTypography.labelSmall,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: colors.surface,
        foregroundColor: colors.onSurface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: true,
        titleTextStyle: FansivibeTypography.headlineMedium,
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: colors.surfaceContainerLowest,
        indicatorColor: colors.primaryContainer,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return FansivibeTypography.labelSmall.copyWith(
            fontSize: 11,
            color: selected ? colors.primary : colors.onSurfaceVariant,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
          );
        }),
        iconTheme: WidgetStateProperty.resolveWith(
          (states) => IconThemeData(
            size: FansivibeLayout.iconSize,
            color: states.contains(WidgetState.selected)
                ? colors.primary
                : colors.onSurfaceVariant,
          ),
        ),
      ),
      navigationRailTheme: NavigationRailThemeData(
        backgroundColor: colors.surfaceContainerLowest,
        indicatorColor: colors.primaryContainer,
        useIndicator: true,
        selectedIconTheme: IconThemeData(color: colors.primary),
        unselectedIconTheme: IconThemeData(color: colors.onSurfaceVariant),
        selectedLabelTextStyle: FansivibeTypography.bodyLarge.copyWith(
          color: colors.primary,
          fontWeight: FontWeight.w700,
        ),
        unselectedLabelTextStyle: FansivibeTypography.bodyMedium,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: target,
          backgroundColor: colors.primary,
          foregroundColor: colors.onPrimary,
          disabledBackgroundColor: FansivibeColors.disabledSurface,
          disabledForegroundColor: FansivibeColors.disabledText,
          shape: controlShape,
          animationDuration: FansivibeLayout.feedbackDuration,
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style:
            OutlinedButton.styleFrom(
              minimumSize: target,
              foregroundColor: colors.primary,
              side: BorderSide(color: colors.outline),
              shape: controlShape,
              animationDuration: FansivibeLayout.feedbackDuration,
            ).copyWith(
              overlayColor: stateOverlay,
              side: WidgetStateProperty.resolveWith((states) {
                if (states.contains(WidgetState.disabled)) {
                  return BorderSide(color: colors.outlineVariant);
                }
                if (states.contains(WidgetState.focused)) {
                  return BorderSide(color: colors.primary, width: 2);
                }
                return BorderSide(color: colors.outline);
              }),
            ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          minimumSize: target,
          foregroundColor: colors.primary,
          shape: controlShape,
        ).copyWith(overlayColor: stateOverlay),
      ),
      iconButtonTheme: IconButtonThemeData(
        style: IconButton.styleFrom(
          minimumSize: target,
          foregroundColor: colors.primary,
        ).copyWith(overlayColor: stateOverlay),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: colors.surfaceContainerLowest,
        selectedColor: colors.primaryContainer,
        secondarySelectedColor: colors.primaryContainer,
        disabledColor: FansivibeColors.disabledSurface,
        labelStyle: FansivibeTypography.labelSmall.copyWith(
          color: colors.onSurface,
        ),
        side: BorderSide(color: colors.outlineVariant),
        shape: controlShape,
        padding: const EdgeInsets.symmetric(horizontal: FansivibeSpacing.sm),
      ),
      segmentedButtonTheme: SegmentedButtonThemeData(
        style: ButtonStyle(
          minimumSize: const WidgetStatePropertyAll(target),
          overlayColor: stateOverlay,
          backgroundColor: WidgetStateProperty.resolveWith(
            (states) => states.contains(WidgetState.selected)
                ? colors.primaryContainer
                : null,
          ),
          foregroundColor: WidgetStateProperty.resolveWith(
            (states) => states.contains(WidgetState.selected)
                ? colors.primary
                : colors.onSurface,
          ),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: colors.surfaceContainerLowest,
        contentPadding: const EdgeInsets.all(FansivibeSpacing.md),
        hintStyle: FansivibeTypography.bodyMedium,
        border: inputBorder(colors.outline),
        enabledBorder: inputBorder(colors.outline),
        disabledBorder: inputBorder(colors.outlineVariant),
        focusedBorder: inputBorder(colors.primary, width: 2),
        errorBorder: inputBorder(colors.error),
        focusedErrorBorder: inputBorder(colors.error, width: 2),
      ),
      iconTheme: IconThemeData(
        color: colors.onSurface,
        size: FansivibeLayout.iconSize,
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(
        color: colors.primary,
        linearTrackColor: colors.primaryContainer,
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: colors.surfaceContainerLowest,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: FansivibeRadius.baseBorder),
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: colors.surfaceContainerLowest,
        surfaceTintColor: Colors.transparent,
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: colors.primary,
        contentTextStyle: FansivibeTypography.bodyMedium.copyWith(
          color: colors.onPrimary,
        ),
        actionTextColor: colors.onPrimary,
        behavior: SnackBarBehavior.floating,
        shape: controlShape,
      ),
    );
  }
}
