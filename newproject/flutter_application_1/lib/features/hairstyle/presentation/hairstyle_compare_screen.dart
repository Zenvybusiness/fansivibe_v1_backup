import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Screen 9 — "Compare Hairstyles"
class HairstyleCompareScreen extends StatefulWidget {
  const HairstyleCompareScreen({super.key, required this.controller});

  final HairstyleAdvisorController controller;

  @override
  State<HairstyleCompareScreen> createState() => _HairstyleCompareScreenState();
}

class _HairstyleCompareScreenState extends State<HairstyleCompareScreen> {
  bool _selectAlternative = false;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final result = widget.controller.result;
        final current = result?.currentDirection;
        if (result == null || current == null || result.alternatives.isEmpty) {
          return HairstyleAdvisorScaffold(
            title: 'COMPARE HAIRSTYLES',
            body: FansiErrorView(
              message: 'No alternative hairstyles available to compare.',
              onRetry: () => context.pop(),
            ),
          );
        }

        final alternative =
            widget.controller.selectedAlternativeForCompare ??
            result.alternatives.first;
        final selectedOption = _selectAlternative ? alternative : current;

        return HairstyleAdvisorScaffold(
          title: 'COMPARE HAIRSTYLES',
          body: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 8),
              Text(
                'Compare Hairstyles',
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  color: onSurface,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'Select which direction fits best. Your previous choice remains available as an alternative.',
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: secondary,
                ),
              ),
              if (result.alternatives.length > 1) ...[
                const SizedBox(height: 14),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final alt in result.alternatives)
                      ChoiceChip(
                        label: Text(alt.entry.name),
                        selected: alt.entry.id == alternative.entry.id,
                        selectedColor: isLight
                            ? FansivibeColors.primaryContainer
                            : primary.withValues(alpha: 0.22),
                        onSelected: (_) {
                          widget.controller.selectAlternativeForComparison(alt);
                        },
                      ),
                  ],
                ),
              ],
              const SizedBox(height: 18),

              // Visual hairstyle previews side by side
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: _buildPreviewSelectorCard(
                      context,
                      key: const Key('compare_option_current'),
                      roleLabel: 'Current direction',
                      option: current,
                      isSelected: !_selectAlternative,
                      onTap: () => setState(() => _selectAlternative = false),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: _buildPreviewSelectorCard(
                      context,
                      key: const Key('compare_option_alternative'),
                      roleLabel: 'Alternative direction',
                      option: alternative,
                      isSelected: _selectAlternative,
                      onTap: () => setState(() => _selectAlternative = true),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),

              // Comparison table
              AdvisorSurfaceCard(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _buildComparisonRow(
                      context,
                      attribute: 'Overall appearance',
                      valueA: current.entry.overallAppearance,
                      valueB: alternative.entry.overallAppearance,
                    ),
                    _buildDivider(context),
                    _buildComparisonRow(
                      context,
                      attribute: 'Top length',
                      valueA: current.refinement.topLength.label,
                      valueB: alternative.refinement.topLength.label,
                    ),
                    _buildDivider(context),
                    _buildComparisonRow(
                      context,
                      attribute: 'Side transition',
                      valueA: current.refinement.sideTransition.label,
                      valueB: alternative.refinement.sideTransition.label,
                    ),
                    _buildDivider(context),
                    _buildComparisonRow(
                      context,
                      attribute: 'Styling effort',
                      valueA: current.entry.stylingEffort.label,
                      valueB: alternative.entry.stylingEffort.label,
                    ),
                    _buildDivider(context),
                    _buildComparisonRow(
                      context,
                      attribute: 'Maintenance',
                      valueA: current.entry.maintenance,
                      valueB: alternative.entry.maintenance,
                    ),
                    _buildDivider(context),
                    _buildComparisonRow(
                      context,
                      attribute: 'Preserved preferences',
                      valueA: current.preservedPreferenceStatus,
                      valueB: alternative.preservedPreferenceStatus,
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
            ],
          ),
          bottomBar: FansiButton.primary(
            key: const Key('use_this_direction_button'),
            label: 'Use This Direction',
            onPressed: () {
              widget.controller.useDirection(selectedOption);
              context.pop();
            },
          ),
        );
      },
    );
  }

  Widget _buildPreviewSelectorCard(
    BuildContext context, {
    required Key key,
    required String roleLabel,
    required HairstyleDirectionOption option,
    required bool isSelected,
    required VoidCallback onTap,
  }) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;

    return AdvisorSurfaceCard(
      key: key,
      isHighlighted: isSelected,
      padding: const EdgeInsets.all(10),
      onTap: onTap,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          HairstyleAssetPreview(
            assetPath: option.entry.imageAsset,
            label: option.entry.name,
            height: 100,
            borderRadius: FansivibeRadius.smd,
          ),
          const SizedBox(height: 8),
          Text(
            isSelected ? 'Selected direction' : roleLabel,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: FansivibeTypography.labelSmall.copyWith(
              color: isSelected ? (isLight ? primary : onSurface) : secondary,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            option.entry.name,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: FansivibeTypography.bodyLarge.copyWith(
              fontWeight: FontWeight.w600,
              color: onSurface,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildComparisonRow(
    BuildContext context, {
    required String attribute,
    required String valueA,
    required String valueB,
  }) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            attribute,
            style: FansivibeTypography.labelSmall.copyWith(
              color: secondary,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 6),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Text(
                  valueA,
                  style: FansivibeTypography.bodyMedium.copyWith(
                    color: onSurface,
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  valueB,
                  style: FansivibeTypography.bodyMedium.copyWith(
                    color: onSurface,
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildDivider(BuildContext context) => Divider(
    height: 1,
    color: Theme.of(context).colorScheme.outlineVariant.withValues(alpha: 0.45),
  );
}
