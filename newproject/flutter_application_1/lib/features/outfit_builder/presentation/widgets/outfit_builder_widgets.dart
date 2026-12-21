import 'package:fansivibe/shared/outfit_score/outfit_score.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_builder_mock_data.dart'
    hide OutfitComponent, OutfitRecommendation;
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_insight_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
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
