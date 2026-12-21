import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/outfit_score/outfit_score.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_builder_mock_data.dart'
    hide OutfitComponent, OutfitRecommendation;
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeItemData;
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_insight_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/score_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

class OptionChip extends StatelessWidget {
  const OptionChip({
    required this.label,
    required this.icon,
    required this.description,
    required this.isSelected,
    required this.onTap,
    super.key,
  });

  final String label;
  final IconData icon;
  final String description;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final selectedColor = FansivibeColors.accentGold;

    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: isSelected
              ? selectedColor.withValues(alpha: 0.1)
              : FansivibeColors.surface,
          borderRadius: FansivibeRadius.smdBorder,
          border: Border.all(
            color: isSelected
                ? selectedColor.withValues(alpha: 0.6)
                : FansivibeColors.textSecondary.withValues(alpha: 0.15),
            width: isSelected ? 1.5 : 1,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  icon,
                  size: 20,
                  color: isSelected
                      ? selectedColor
                      : FansivibeColors.textSecondary,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    label,
                    style: theme.textTheme.bodyLarge?.copyWith(
                      fontWeight: isSelected
                          ? FontWeight.w600
                          : FontWeight.w500,
                      color: isSelected
                          ? FansivibeColors.textPrimary
                          : FansivibeColors.textSecondary,
                    ),
                  ),
                ),
                if (isSelected)
                  Icon(
                    Icons.check_circle_rounded,
                    size: 18,
                    color: selectedColor,
                  ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              description,
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textSecondary.withValues(alpha: 0.7),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class OptionSection extends StatelessWidget {
  const OptionSection({
    required this.title,
    required this.subtitle,
    required this.options,
    required this.selectedId,
    required this.onSelected,
    this.helper,
    super.key,
  });

  final String title;
  final String subtitle;
  final List<BuilderOption> options;
  final String? selectedId;
  final ValueChanged<String> onSelected;
  final Widget? helper;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
            fontSize: 20,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          subtitle,
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        if (helper != null) ...[const SizedBox(height: 12), helper!],
        const SizedBox(height: 12),
        ...options.map(
          (option) => Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: OptionChip(
              label: option.label,
              icon: option.icon,
              description: option.description,
              isSelected: selectedId == option.id,
              onTap: () => onSelected(option.id),
            ),
          ),
        ),
      ],
    );
  }
}

class ScoreCircle extends StatelessWidget {
  const ScoreCircle({required this.score, required this.label, this.showCompatibility = false, super.key});

  final double? score;
  final String label;
  final bool showCompatibility;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final value = score;
    final points = compatibilityDisplayPoints(value);
    final scoreColor = value == null ? FansivibeColors.textSecondary : _scoreColor(value);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: 100,
          height: 100,
          child: Stack(
            fit: StackFit.expand,
            children: [
              CircularProgressIndicator(
                value: value ?? 0,
                semanticsLabel: points == null
                    ? '${showCompatibility ? "Compatibility" : label} unavailable'
                    : showCompatibility ? "Compatibility" : label,
                semanticsValue: '${points ?? 0}',
                strokeWidth: 6,
                backgroundColor: FansivibeColors.surface,
                valueColor: AlwaysStoppedAnimation<Color>(scoreColor),
              ),
              Center(
                child: Text(
                  points == null ? '—' : showCompatibility ? '$points/100' : '$points%',
                  style: theme.textTheme.displayLarge?.copyWith(
                    fontSize: 28,
                    fontWeight: FontWeight.bold,
                    color: scoreColor,
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        Text(
          points == null ? '$label unavailable' : label,
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
      ],
    );
  }

  Color _scoreColor(double s) => scoreColorFromDouble(s);
}

class MetricCard extends StatelessWidget {
  const MetricCard({
    required this.icon,
    required this.title,
    required this.description,
    this.accentColor,
    super.key,
  });

  final IconData icon;
  final String title;
  final String description;
  final Color? accentColor;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: FansiInsightCard(
        icon: icon,
        title: title,
        body: description,
        accentColor: accentColor ?? FansivibeColors.accentGold,
      ),
    );
  }
}

class OutfitComponentCard extends StatelessWidget {
  const OutfitComponentCard({
    required this.component,
    required this.onReplace,
    this.isPinned = false,
    this.onTogglePin,
    super.key,
  });

  final OutfitComponent component;
  final VoidCallback onReplace;
  final bool isPinned;
  final VoidCallback? onTogglePin;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    // No colorHex on the wire (no server source): neutral accent tint.
    const tint = FansivibeColors.accentGold;

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.smdBorder,
        border: isPinned
            ? Border.all(
                color: FansivibeColors.accentGold.withValues(alpha: 0.5),
                width: 1.5,
              )
            : null,
      ),
      child: Row(
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: tint.withValues(alpha: 0.2),
              borderRadius: FansivibeRadius.smdBorder,
              border: Border.all(color: tint.withValues(alpha: 0.3)),
            ),
            child: ClipRRect(
              borderRadius: FansivibeRadius.smdBorder,
              child: component.imageUrl != null && component.imageUrl!.isNotEmpty
                  ? Image.network(
                      component.imageUrl!,
                      fit: BoxFit.cover,
                      errorBuilder: (context, error, stackTrace) => Center(
                        child: Icon(
                          _categoryIcon(component.category),
                          size: 20,
                          color: tint,
                        ),
                      ),
                    )
                  : Center(
                      child: Icon(
                        _categoryIcon(component.category),
                        size: 20,
                        color: tint,
                      ),
                    ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    if (component.role != null && component.role!.isNotEmpty) ...[
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        margin: const EdgeInsets.only(right: 6),
                        decoration: BoxDecoration(
                          color: FansivibeColors.accentGold.withValues(
                            alpha: 0.15,
                          ),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          component.role!.toUpperCase(),
                          style: const TextStyle(
                            color: FansivibeColors.accentGold,
                            fontSize: 9,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
                    ],
                    Expanded(
                      child: Text(
                        component.name,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          fontWeight: FontWeight.w500,
                          color: FansivibeColors.textPrimary,
                        ),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    if (isPinned) ...[
                      const SizedBox(width: 4),
                      Icon(
                        Icons.push_pin_rounded,
                        size: 14,
                        color: FansivibeColors.accentGold,
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 2),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${component.category} \u2022 ${component.color}',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: FansivibeColors.textSecondary,
                        ),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    if (component.material != null) ...[
                      const SizedBox(width: 4),
                      Flexible(
                        child: Text(
                          component.material!,
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: FansivibeColors.textSecondary.withValues(
                              alpha: 0.7,
                            ),
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 4),
                Text(
                  component.reason,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: FansivibeColors.accentGold.withValues(alpha: 0.8),
                    fontStyle: FontStyle.italic,
                    fontSize: 11,
                  ),
                  overflow: TextOverflow.ellipsis,
                  maxLines: 2,
                ),
              ],
            ),
          ),
          if (onTogglePin != null) ...[
            IconButton(
              icon: Icon(
                isPinned ? Icons.push_pin_rounded : Icons.push_pin_outlined,
                color: isPinned
                    ? FansivibeColors.accentGold
                    : FansivibeColors.textSecondary.withValues(alpha: 0.6),
                size: 20,
              ),
              tooltip: isPinned ? 'Unpin piece' : 'Pin piece',
              onPressed: onTogglePin,
            ),
          ],
          const SizedBox(width: 4),
          Flexible(
            child: FansiButton.secondary(
              label: isPinned ? 'Pinned' : 'Replace',
              onPressed: isPinned ? null : onReplace,
              expanded: false,
            ),
          ),
        ],
      ),
    );
  }

  IconData _categoryIcon(String category) {
    switch (category.toLowerCase()) {
      case 'outerwear':
        return Icons.checkroom_rounded;
      case 'tops':
        return Icons.person_rounded;
      case 'bottoms':
        return Icons.accessibility_rounded;
      case 'one_piece':
        return Icons.checkroom_outlined;
      case 'footwear':
        return Icons.directions_walk_rounded;
      case 'accessories':
        return Icons.diamond_rounded;
      default:
        return Icons.category_rounded;
    }
  }
}

class ScoreBreakdownCard extends StatelessWidget {
  const ScoreBreakdownCard({
    required this.breakdown,
    super.key,
  });

  final ScoreBreakdown breakdown;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.mdBorder,
        border: Border.all(
          color: FansivibeColors.accentGold.withValues(alpha: 0.25),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.analytics_outlined,
                size: 18,
                color: FansivibeColors.accentGold,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Compatibility Score Calculation',
                  style: theme.textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: FansivibeColors.textPrimary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _buildRow('Occasion Match', breakdown.occasionMatch),
          _buildRow('Color Harmony', breakdown.paletteMatch),
          _buildRow('Silhouette Fit', breakdown.fitMatch),
          if (breakdown.preferenceBonus != null)
            _buildRow('Wardrobe Preference Bonus', breakdown.preferenceBonus),
          if (breakdown.feedbackBonus != null)
            _buildRow('Feedback Learning Adjustment', breakdown.feedbackBonus),
          const Divider(color: FansivibeColors.outlineVariant, height: 16),
          Text(
            'Selected rule contributions are in points. Other factors and score limits also affect the total.',
            style: theme.textTheme.bodySmall?.copyWith(
              color: FansivibeColors.textSecondary,
              height: 1.35,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRow(String label, double? points) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Expanded(
            child: Text(
              label,
              style: const TextStyle(
                color: FansivibeColors.textSecondary,
                fontSize: 12,
              ),
            ),
          ),
          const SizedBox(width: 8),
          Text(
            contributionText(points),
            style: const TextStyle(
              color: FansivibeColors.accentGold,
              fontWeight: FontWeight.w600,
              fontSize: 12,
            ),
          ),
        ],
      ),
    );
  }
}

class MissingPiecesSection extends StatelessWidget {
  const MissingPiecesSection({
    required this.missingPieces,
    super.key,
  });

  final List<MissingPieceSuggestion> missingPieces;

  @override
  Widget build(BuildContext context) {
    if (missingPieces.isEmpty) return const SizedBox.shrink();
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(
              Icons.add_shopping_cart_rounded,
              size: 20,
              color: FansivibeColors.accentGold,
            ),
            const SizedBox(width: 8),
            Text(
              'Suggested Additions',
              style: theme.textTheme.headlineMedium?.copyWith(
                fontWeight: FontWeight.w600,
                color: FansivibeColors.textPrimary,
                fontSize: 20,
              ),
            ),
          ],
        ),
        const SizedBox(height: 4),
        Text(
          'Unowned pieces that would elevate this combination (suggestions only)',
          style: theme.textTheme.bodySmall?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: 12),
        ...missingPieces.map(
          (piece) => Container(
            margin: const EdgeInsets.only(bottom: 8),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: FansivibeColors.surfaceContainerLow,
              borderRadius: FansivibeRadius.smdBorder,
              border: Border.all(
                color: FansivibeColors.accentGold.withValues(alpha: 0.2),
              ),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  decoration: BoxDecoration(
                    color: FansivibeColors.surfaceContainerHigh,
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    piece.role.toUpperCase(),
                    style: const TextStyle(
                      color: FansivibeColors.accentGold,
                      fontSize: 10,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        piece.suggestion,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: FansivibeColors.textPrimary,
                          fontSize: 13,
                        ),
                      ),
                      const SizedBox(height: 2),
                      const Text(
                        'Not in wardrobe — suggested item',
                        style: TextStyle(
                          color: FansivibeColors.textSecondary,
                          fontSize: 10,
                          fontStyle: FontStyle.italic,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

/// Shared Digital Atelier header for the three-screen Build Outfit flow.
/// Prefer the existing stack. Only known destinations may be used when a
/// handoff opened the builder without a return stack.
void returnFromOutfitBuilder(BuildContext context, String? destination) {
  if (Navigator.of(context).canPop()) {
    Navigator.of(context).pop();
    return;
  }
  final router = GoRouter.maybeOf(context);
  if (router == null) {
    Navigator.of(context).pop();
    return;
  }
  final safeDestination = switch (destination) {
    RouteNames.wardrobe => RouteNames.wardrobe,
    RouteNames.discover => RouteNames.discover,
    RouteNames.home => RouteNames.home,
    _ => RouteNames.stylist,
  };
  router.goNamed(safeDestination);
}

PreferredSizeWidget buildOutfitAtelierAppBar(
  BuildContext context, {
  VoidCallback? onBack,
}) {
  return AppBar(
    backgroundColor: FansivibeColors.surface,
    surfaceTintColor: Colors.transparent,
    elevation: 0,
    scrolledUnderElevation: 0,
    centerTitle: true,
    title: Text(
      'Fansivibe',
      style: TextStyle(
        fontFamily: FansivibeTypography.displayFamily,
        fontSize: 22,
        fontWeight: FontWeight.w500,
        color: FansivibeColors.onSurface,
      ),
    ),
    leading: IconButton(
      tooltip: 'Back',
      icon: const Icon(Icons.arrow_back, color: FansivibeColors.onSurface),
      onPressed: onBack ?? () => Navigator.of(context).pop(),
    ),
    bottom: PreferredSize(
      preferredSize: const Size.fromHeight(1),
      child: Divider(
        height: 1,
        thickness: 1,
        color: FansivibeColors.outlineVariant.withValues(alpha: 0.65),
      ),
    ),
  );
}

/// Colour swatches for supported [BuilderOption.colorPaletteOptions] IDs.
List<Color> outfitPaletteSwatches(String? paletteId) {
  switch (paletteId) {
    case 'monochrome':
      return const [
        Color(0xFF202620),
        Color(0xFF767A6E),
        Color(0xFFE7E2D6),
      ];
    case 'warm':
      return const [
        Color(0xFF204735),
        Color(0xFFCBBBA0),
        Color(0xFF8C6239),
      ];
    case 'cool':
      return const [
        Color(0xFF204735),
        Color(0xFF4A6B82),
        Color(0xFFD6D1C2),
      ];
    default:
      return [
        FansivibeColors.primary,
        FansivibeColors.sand,
        const Color(0xFF93ACBF),
      ];
  }
}

/// Compact 2×2 selection card for Screen 1 ("Choose your styling preferences").
class OutfitPreferenceCard extends StatelessWidget {
  const OutfitPreferenceCard({
    required this.title,
    required this.icon,
    required this.onTap,
    this.valueLabel,
    this.colorSwatches,
    super.key,
  });

  final String title;
  final IconData icon;
  final String? valueLabel;
  final List<Color>? colorSwatches;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: FansivibeColors.surfaceContainerLowest,
      borderRadius: BorderRadius.circular(14),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: FansivibeColors.outlineVariant.withValues(alpha: 0.85),
            ),
          ),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Row(
                      children: [
                        Icon(icon, size: 18, color: FansivibeColors.primary),
                        const SizedBox(width: 7),
                        Expanded(
                          child: Text(
                            title,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: FansivibeTypography.bodyMediumWithFamily
                                .copyWith(
                                  fontWeight: FontWeight.w600,
                                  color: FansivibeColors.onSurface,
                                ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    if (colorSwatches != null)
                      Row(
                        children: [
                          for (var i = 0; i < colorSwatches!.length; i++) ...[
                            if (i > 0) const SizedBox(width: 6),
                            Container(
                              width: 14,
                              height: 14,
                              decoration: BoxDecoration(
                                color: colorSwatches![i],
                                shape: BoxShape.circle,
                                border: Border.all(
                                  color: FansivibeColors.outlineVariant
                                      .withValues(alpha: 0.8),
                                  width: 0.8,
                                ),
                              ),
                            ),
                          ],
                          if (valueLabel != null) ...[
                            const SizedBox(width: 6),
                            Expanded(
                              child: Text(
                                valueLabel!,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: FansivibeTypography.labelSmallWithFamily
                                    .copyWith(color: FansivibeColors.secondary),
                              ),
                            ),
                          ],
                        ],
                      )
                    else
                      Padding(
                        padding: const EdgeInsets.only(left: 25),
                        child: Text(
                          valueLabel ?? 'Select',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(
                                fontSize: 13,
                                color: valueLabel != null
                                    ? FansivibeColors.secondary
                                    : FansivibeColors.outline,
                              ),
                        ),
                      ),
                  ],
                ),
              ),
              const SizedBox(width: 4),
              const Icon(
                Icons.chevron_right_rounded,
                size: 18,
                color: FansivibeColors.secondary,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Opens a modal bottom sheet to pick from [options] while preserving other prefs.
Future<String?> showOutfitPreferencePicker({
  required BuildContext context,
  required String title,
  required String subtitle,
  required List<BuilderOption> options,
  required String? selectedId,
  Widget? helper,
}) {
  return showModalBottomSheet<String>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    backgroundColor: FansivibeColors.surface,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
    ),
    builder: (sheetContext) {
      return SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 20),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Center(
                  child: Container(
                    width: 36,
                    height: 4,
                    decoration: BoxDecoration(
                      color: FansivibeColors.outlineVariant,
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Text(
                  title,
                  style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                    fontSize: 22,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 4),
                Text(subtitle, style: FansivibeTypography.bodyMediumWithFamily),
                if (helper != null) ...[const SizedBox(height: 12), helper],
                const SizedBox(height: 14),
                for (final option in options)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: _PreferenceSheetOptionTile(
                      option: option,
                      isSelected: option.id == selectedId,
                      onTap: () => Navigator.of(sheetContext).pop(option.id),
                    ),
                  ),
              ],
            ),
          ),
        ),
      );
    },
  );
}

class _PreferenceSheetOptionTile extends StatelessWidget {
  const _PreferenceSheetOptionTile({
    required this.option,
    required this.isSelected,
    required this.onTap,
  });

  final BuilderOption option;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: isSelected
          ? FansivibeColors.primaryContainer
          : FansivibeColors.surfaceContainerLowest,
      borderRadius: BorderRadius.circular(14),
      child: InkWell(
        key: Key('picker_option_${option.id}'),
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: isSelected
                  ? FansivibeColors.primary
                  : FansivibeColors.outlineVariant,
              width: isSelected ? 1.5 : 1,
            ),
          ),
          child: Row(
            children: [
              Icon(
                option.icon,
                size: 20,
                color: isSelected
                    ? FansivibeColors.primary
                    : FansivibeColors.secondary,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      option.label,
                      style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                        fontSize: 15,
                        fontWeight: FontWeight.w600,
                        color: FansivibeColors.onSurface,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      option.description,
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
              if (isSelected)
                const Icon(
                  Icons.check_circle_rounded,
                  size: 20,
                  color: FansivibeColors.primary,
                ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Opens a modal bottom sheet to pick one owned wardrobe garment as anchor.
Future<WardrobeItemData?> showWardrobeAnchorPicker({
  required BuildContext context,
  required WardrobeRepository wardrobeRepository,
  String? selectedItemId,
}) {
  return showModalBottomSheet<WardrobeItemData>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    backgroundColor: FansivibeColors.surface,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
    ),
    builder: (sheetContext) => _WardrobeAnchorPickerSheet(
      wardrobeRepository: wardrobeRepository,
      selectedItemId: selectedItemId,
    ),
  );
}

class _WardrobeAnchorPickerSheet extends StatefulWidget {
  const _WardrobeAnchorPickerSheet({
    required this.wardrobeRepository,
    this.selectedItemId,
  });

  final WardrobeRepository wardrobeRepository;
  final String? selectedItemId;

  @override
  State<_WardrobeAnchorPickerSheet> createState() =>
      _WardrobeAnchorPickerSheetState();
}

class _WardrobeAnchorPickerSheetState
    extends State<_WardrobeAnchorPickerSheet> {
  bool _loading = true;
  String? _error;
  List<WardrobeItemData> _items = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    if (isGuestUser || !AuthSession.isAuthenticated) {
      if (mounted) {
        setState(() {
          _loading = false;
          _error = 'Sign in to anchor a saved garment from your wardrobe.';
        });
      }
      return;
    }
    try {
      final items = await widget.wardrobeRepository.listItems();
      if (!mounted) return;
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Couldn\'t load your wardrobe right now. Please try again.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxHeight: MediaQuery.of(context).size.height * 0.72,
        ),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 36,
                  height: 4,
                  decoration: BoxDecoration(
                    color: FansivibeColors.outlineVariant,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Text(
                'Anchor a wardrobe item',
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  fontSize: 22,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                'Choose one saved garment to build your outfit around.',
                style: FansivibeTypography.bodyMediumWithFamily,
              ),
              const SizedBox(height: 14),
              if (_loading)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 32),
                  child: Center(
                    child: CircularProgressIndicator(
                      color: FansivibeColors.primary,
                    ),
                  ),
                )
              else if (_error != null)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 20),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _error!,
                        style: FansivibeTypography.bodyMediumWithFamily,
                      ),
                      const SizedBox(height: 12),
                      if (!isGuestUser && AuthSession.isAuthenticated)
                        OutlinedButton(
                          onPressed: _load,
                          child: const Text('Retry'),
                        ),
                    ],
                  ),
                )
              else if (_items.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 24),
                  child: Text(
                    'Your wardrobe has no saved garments yet. Add clothes to your wardrobe first.',
                    style: FansivibeTypography.bodyMediumWithFamily,
                  ),
                )
              else
                Flexible(
                  child: ListView.separated(
                    shrinkWrap: true,
                    itemCount: _items.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 8),
                    itemBuilder: (context, index) {
                      final item = _items[index];
                      final selected = item.id == widget.selectedItemId;
                      return Material(
                        color: selected
                            ? FansivibeColors.primaryContainer
                            : FansivibeColors.surfaceContainerLowest,
                        borderRadius: BorderRadius.circular(14),
                        child: InkWell(
                          key: Key('anchor_wardrobe_item_${item.id}'),
                          onTap: () => Navigator.of(context).pop(item),
                          borderRadius: BorderRadius.circular(14),
                          child: Container(
                            padding: const EdgeInsets.all(10),
                            decoration: BoxDecoration(
                              borderRadius: BorderRadius.circular(14),
                              border: Border.all(
                                color: selected
                                    ? FansivibeColors.primary
                                    : FansivibeColors.outlineVariant,
                              ),
                            ),
                            child: Row(
                              children: [
                                _WardrobeThumbnail(
                                  imageUrl: item.imageUrl,
                                  size: 46,
                                ),
                                const SizedBox(width: 12),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        item.name,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: FansivibeTypography
                                            .bodyLargeWithFamily
                                            .copyWith(
                                              fontSize: 15,
                                              fontWeight: FontWeight.w600,
                                            ),
                                      ),
                                      const SizedBox(height: 2),
                                      Text(
                                        '${item.category} · ${item.color}',
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: FansivibeTypography
                                            .bodyMediumWithFamily
                                            .copyWith(fontSize: 12),
                                      ),
                                    ],
                                  ),
                                ),
                                if (selected)
                                  const Icon(
                                    Icons.check_circle_rounded,
                                    color: FansivibeColors.primary,
                                    size: 20,
                                  ),
                              ],
                            ),
                          ),
                        ),
                      );
                    },
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _WardrobeThumbnail extends StatelessWidget {
  const _WardrobeThumbnail({this.imageUrl, this.size = 44});

  final String? imageUrl;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.7),
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: imageUrl != null && imageUrl!.isNotEmpty
          ? Image.network(
              imageUrl!,
              fit: BoxFit.cover,
              errorBuilder: (_, _, _) => const Icon(
                Icons.checkroom_outlined,
                color: FansivibeColors.primary,
                size: 20,
              ),
            )
          : const Icon(
              Icons.checkroom_outlined,
              color: FansivibeColors.primary,
              size: 20,
            ),
    );
  }
}

/// Segmented Look 1 / Look 2 / Look 3 selector for Screen 3.
class OutfitLookSelector extends StatelessWidget {
  const OutfitLookSelector({
    required this.count,
    required this.selectedIndex,
    required this.onSelect,
    this.disabled = false,
    super.key,
  });

  final int count;
  final int selectedIndex;
  final ValueChanged<int> onSelect;
  final bool disabled;

  @override
  Widget build(BuildContext context) {
    if (count <= 0) return const SizedBox.shrink();
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.7),
        ),
      ),
      child: Row(
        children: [
          for (var i = 0; i < count; i++)
            Expanded(
              child: GestureDetector(
                key: Key('candidate_tab_$i'),
                onTap: disabled ? null : () => onSelect(i),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 180),
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  decoration: BoxDecoration(
                    color: i == selectedIndex
                        ? FansivibeColors.primary
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Center(
                    child: Text(
                      'Look ${i + 1}',
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: i == selectedIndex
                            ? FansivibeColors.onPrimary
                            : FansivibeColors.onSurface,
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// Compact right-column garment card for Screen 3 matching the reference.
class OutfitGarmentSlotCard extends StatelessWidget {
  const OutfitGarmentSlotCard({
    required this.component,
    required this.isPinned,
    required this.onTogglePin,
    required this.onReplace,
    required this.onTapDetail,
    this.busy = false,
    super.key,
  });

  final OutfitComponent component;
  final bool isPinned;
  final VoidCallback onTogglePin;
  final VoidCallback onReplace;
  final VoidCallback onTapDetail;
  final bool busy;

  String _formatCategory(String raw) {
    final lower = raw.trim().toLowerCase();
    switch (lower) {
      case 'tops':
      case 'top':
        return 'Top';
      case 'bottoms':
      case 'bottom':
        return 'Bottom';
      case 'outerwear':
        return 'Outerwear';
      case 'footwear':
      case 'shoes':
        return 'Shoes';
      case 'accessories':
      case 'accessory':
        return 'Accessories';
      default:
        if (lower.isEmpty) return 'Piece';
        return '${lower[0].toUpperCase()}${lower.substring(1)}';
    }
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.fromLTRB(10, 10, 10, 10),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLowest,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: isPinned
              ? FansivibeColors.primary
              : FansivibeColors.outlineVariant.withValues(alpha: 0.85),
          width: isPinned ? 1.4 : 1,
        ),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          InkWell(
            key: Key('garment_detail_${component.id}'),
            onTap: onTapDetail,
            borderRadius: BorderRadius.circular(8),
            child: Row(
              children: [
                _WardrobeThumbnail(imageUrl: component.imageUrl, size: 42),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _formatCategory(component.role ?? component.category),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: FansivibeTypography.bodyMediumWithFamily
                            .copyWith(
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                              color: FansivibeColors.onSurface,
                            ),
                      ),
                      const SizedBox(height: 1),
                      Text(
                        component.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: FansivibeTypography.labelSmallWithFamily
                            .copyWith(
                              fontSize: 11,
                              color: FansivibeColors.secondary,
                            ),
                      ),
                    ],
                  ),
                ),
                const Icon(
                  Icons.chevron_right_rounded,
                  size: 18,
                  color: FansivibeColors.secondary,
                ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: _SlotMiniActionButton(
                  key: Key('btn_pin_${component.id}'),
                  icon: isPinned
                      ? Icons.push_pin_rounded
                      : Icons.push_pin_outlined,
                  label: isPinned ? 'Pinned' : 'Pin',
                  selected: isPinned,
                  onTap: busy ? null : onTogglePin,
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: _SlotMiniActionButton(
                  key: Key('btn_replace_${component.id}'),
                  icon: Icons.swap_horiz_rounded,
                  label: 'Replace',
                  selected: false,
                  onTap: busy ? null : onReplace,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _SlotMiniActionButton extends StatelessWidget {
  const _SlotMiniActionButton({
    required this.icon,
    required this.label,
    required this.selected,
    required this.onTap,
    super.key,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: selected
          ? FansivibeColors.primaryContainer
          : FansivibeColors.surfaceContainerLow,
      borderRadius: BorderRadius.circular(8),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(8),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 6),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(8),
            border: Border.all(
              color: selected
                  ? FansivibeColors.primary
                  : FansivibeColors.outlineVariant.withValues(alpha: 0.7),
            ),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                icon,
                size: 13,
                color: selected
                    ? FansivibeColors.primary
                    : FansivibeColors.onSurface,
              ),
              const SizedBox(width: 4),
              Flexible(
                child: Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: FansivibeTypography.labelSmallWithFamily.copyWith(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: selected
                        ? FansivibeColors.primary
                        : FansivibeColors.onSurface,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Honest garment composition preview for Screen 3 left column.
/// Displays the actual wardrobe garment thumbnails rather than claiming an
/// AI-generated person photo.
class OutfitGarmentPreviewCollage extends StatelessWidget {
  const OutfitGarmentPreviewCollage({required this.components, super.key});

  final List<OutfitComponent> components;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.75),
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: components.isEmpty
          ? const Center(
              child: Padding(
                padding: EdgeInsets.all(20),
                child: Icon(
                  Icons.checkroom_outlined,
                  size: 48,
                  color: FansivibeColors.primary,
                ),
              ),
            )
          : Padding(
              padding: const EdgeInsets.all(10),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                children: [
                  for (var i = 0; i < components.length && i < 4; i++) ...[
                    if (i > 0) const SizedBox(height: 8),
                    Expanded(
                      child: Container(
                        width: double.infinity,
                        decoration: BoxDecoration(
                          color: FansivibeColors.surfaceContainerLowest,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                            color: FansivibeColors.outlineVariant.withValues(
                              alpha: 0.5,
                            ),
                          ),
                        ),
                        clipBehavior: Clip.antiAlias,
                        child: components[i].imageUrl?.isNotEmpty == true
                            ? Image.network(
                                components[i].imageUrl!,
                                fit: BoxFit.contain,
                                errorBuilder: (_, _, _) =>
                                    _collageFallback(components[i]),
                              )
                            : _collageFallback(components[i]),
                      ),
                    ),
                  ],
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: FansivibeColors.sand,
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      'Wardrobe preview',
                      style: FansivibeTypography.labelSmallWithFamily.copyWith(
                        fontSize: 11,
                        color: FansivibeColors.secondary,
                      ),
                    ),
                  ),
                ],
              ),
            ),
    );
  }

  Widget _collageFallback(OutfitComponent component) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 6),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.checkroom_outlined,
              color: FansivibeColors.primary,
              size: 22,
            ),
            const SizedBox(height: 4),
            Text(
              component.name,
              textAlign: TextAlign.center,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: FansivibeTypography.labelSmallWithFamily.copyWith(
                fontSize: 10,
                color: FansivibeColors.secondary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// "Why this works" card for Screen 3 backed by actual recommendation reasons.
class OutfitWhyWorksCard extends StatelessWidget {
  const OutfitWhyWorksCard({required this.recommendation, super.key});

  final OutfitRecommendation recommendation;

  @override
  Widget build(BuildContext context) {
    final reasons = recommendation.displayReasons;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: FansivibeColors.sand.withValues(alpha: 0.72),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.75),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.auto_awesome_outlined,
                size: 18,
                color: FansivibeColors.primary,
              ),
              const SizedBox(width: 8),
              Text(
                'Why this works',
                style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: FansivibeColors.onSurface,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (reasons.isEmpty)
            Text(
              'No grounded explanation available.',
              style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                fontSize: 13,
              ),
            )
          else
            for (var i = 0; i < reasons.length; i++) ...[
              if (i > 0) const SizedBox(height: 8),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Padding(
                    padding: EdgeInsets.only(top: 2),
                    child: Icon(
                      Icons.check_circle_rounded,
                      size: 16,
                      color: FansivibeColors.primary,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      reasons[i],
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        fontSize: 13,
                        color: FansivibeColors.onSurface,
                        height: 1.35,
                      ),
                    ),
                  ),
                ],
              ),
            ],
        ],
      ),
    );
  }
}
