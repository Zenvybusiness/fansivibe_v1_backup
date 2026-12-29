import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/widgets/beard_advisor_widgets.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Step 3 of Beard Advisor: Personalized recommendation, refinement, and alternatives.
class BeardDirectionScreen extends StatelessWidget {
  const BeardDirectionScreen({super.key, required this.controller});

  final BeardAdvisorController controller;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final result = controller.result;
        final current = result?.currentDirection;
        if (result != null &&
            result.hasEligibleRecommendation &&
            current != null) {
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (context.mounted) {
              OnboardingFirstValueReporter.reportFromCurrentRoute(
                context,
                FirstValueEvidence.advisorResult,
                journeyId: controller.onboardingJourneyId,
              );
            }
          });
        }

        return BeardAdvisorScaffold(
          title: 'BEARD DIRECTION',
          stepIndex: 3,
          totalSteps: 4,
          body:
              result == null ||
                  !result.hasEligibleRecommendation ||
                  current == null
              ? _buildEmptyOrExcluded(context, result)
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (controller.profileSyncMessage != null) ...[
                      BeardSurfaceCard(
                        padding: const EdgeInsets.all(12),
                        child: Text(
                          controller.profileSyncMessage!,
                          key: const Key('beard_profile_sync_message'),
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: secondary,
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],
                    BeardSurfaceCard(
                      isSelected: true,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const BeardSectionLabel('Recommended style'),
                          const SizedBox(height: 10),
                          BeardVisualThumbnail(
                            key: const Key('beard_primary_image'),
                            assetPath: current.entry.assetPath,
                            label: current.entry.name,
                            height: 196,
                            showZoomHint: true,
                            onTap: () => showBeardVisualReferenceSheet(
                              context,
                              entry: current.entry,
                            ),
                          ),
                          if (current.entry.sideAssetPath != null) ...[
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                BeardVisualThumbnail(
                                  assetPath: current.entry.sideAssetPath!,
                                  label: '${current.entry.name} side view',
                                  width: 84,
                                  height: 64,
                                  onTap: () => showBeardVisualReferenceSheet(
                                    context,
                                    entry: current.entry,
                                  ),
                                ),
                                const SizedBox(width: 10),
                                Expanded(
                                  child: Text(
                                    'Includes front & side visual references. Tap to inspect lines & upkeep.',
                                    style: FansivibeTypography.labelSmall
                                        .copyWith(color: secondary),
                                  ),
                                ),
                              ],
                            ),
                          ],
                          const SizedBox(height: 12),
                          Text(
                            current.entry.name,
                            key: const Key('beard_primary_name'),
                            style: FansivibeTypography.headlineMediumWithFamily
                                .copyWith(color: onSurface),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            current.entry.tagline,
                            style: FansivibeTypography.bodyMediumWithFamily
                                .copyWith(color: secondary),
                          ),
                          const SizedBox(height: 10),
                          Text(
                            current.entry.overallAppearance,
                            style: FansivibeTypography.bodyMediumWithFamily
                                .copyWith(color: onSurface),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 14),

                    _BulletCard(
                      title: 'Why this style suits you',
                      items: current.whySuitable,
                      icon: Icons.check_circle_outline_rounded,
                    ),
                    const SizedBox(height: 12),
                    _BulletCard(
                      title: 'Trade-offs & maintenance',
                      items: [
                        ...current.tradeOffs,
                        ...current.maintenanceRequirements,
                      ],
                      icon: Icons.info_outline_rounded,
                    ),

                    if (result.limitationNote != null ||
                        result.unknownInfo.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      _BulletCard(
                        title: 'Unknown information & limitations',
                        items: [
                          if (result.limitationNote != null)
                            result.limitationNote!,
                          ...result.unknownInfo,
                        ],
                        icon: Icons.help_outline_rounded,
                      ),
                    ],

                    const SizedBox(height: 18),
                    const BeardSectionLabel('Refine your beard details'),
                    const SizedBox(height: 8),

                    if (controller.activeConflict != null) ...[
                      BeardSurfaceCard(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              controller.activeConflict!.explanation,
                              key: const Key('beard_conflict_message'),
                              style: FansivibeTypography.bodyMedium.copyWith(
                                color: theme.colorScheme.error,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            const SizedBox(height: 8),
                            TextButton(
                              onPressed: () => controller.relaxConstraint(
                                controller.activeConflict!.constraintLabel,
                              ),
                              child: Text(
                                'Relax "${controller.activeConflict!.constraintLabel}"',
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 10),
                    ],

                    _RefinementGroup(
                      label: 'Beard length',
                      children: [
                        for (final v in BeardRefinementLength.values)
                          FansiChip(
                            key: Key('refine_length_${v.code}'),
                            label: v.label,
                            selected: current.refinement.length == v,
                            onTap: () => controller.applyRefinement(
                              current.refinement.copyWith(length: v),
                            ),
                          ),
                      ],
                    ),
                    _RefinementGroup(
                      label: 'Cheek line',
                      children: [
                        for (final v in BeardCheekLine.values)
                          FansiChip(
                            key: Key('refine_cheek_${v.code}'),
                            label: v.label,
                            selected: current.refinement.cheekLine == v,
                            onTap: () => controller.applyRefinement(
                              current.refinement.copyWith(cheekLine: v),
                            ),
                          ),
                      ],
                    ),
                    _RefinementGroup(
                      label: 'Neckline',
                      children: [
                        for (final v in BeardNeckline.values)
                          FansiChip(
                            key: Key('refine_neck_${v.code}'),
                            label: v.label,
                            selected: current.refinement.neckline == v,
                            onTap: () => controller.applyRefinement(
                              current.refinement.copyWith(neckline: v),
                            ),
                          ),
                      ],
                    ),
                    _RefinementGroup(
                      label: 'Sideburn transition',
                      children: [
                        for (final v in BeardSideburnTransition.values)
                          FansiChip(
                            key: Key('refine_sideburn_${v.code}'),
                            label: v.label,
                            selected:
                                current.refinement.sideburnTransition == v,
                            onTap: () => controller.applyRefinement(
                              current.refinement.copyWith(
                                sideburnTransition: v,
                              ),
                            ),
                          ),
                      ],
                    ),
                    _RefinementGroup(
                      label: 'Shape & finish',
                      children: [
                        for (final v in BeardFinish.values)
                          FansiChip(
                            key: Key('refine_finish_${v.code}'),
                            label: v.label,
                            selected: current.refinement.finish == v,
                            onTap: () => controller.applyRefinement(
                              current.refinement.copyWith(finish: v),
                            ),
                          ),
                      ],
                    ),

                    if (result.alternatives.isNotEmpty) ...[
                      const SizedBox(height: 16),
                      const BeardSectionLabel('Alternatives'),
                      const SizedBox(height: 8),
                      for (final alt in result.alternatives) ...[
                        BeardSurfaceCard(
                          key: Key('beard_alt_${alt.entry.id}'),
                          onTap: () => controller.useDirection(alt),
                          padding: const EdgeInsets.all(14),
                          child: Row(
                            children: [
                              BeardVisualThumbnail(
                                assetPath: alt.entry.assetPath,
                                label: alt.entry.name,
                                width: 56,
                                height: 56,
                                onTap: () => showBeardVisualReferenceSheet(
                                  context,
                                  entry: alt.entry,
                                  onSelectStyle: () =>
                                      controller.useDirection(alt),
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      alt.entry.name,
                                      style: FansivibeTypography.bodyLarge
                                          .copyWith(
                                            fontWeight: FontWeight.w600,
                                            color: onSurface,
                                          ),
                                    ),
                                    const SizedBox(height: 2),
                                    Text(
                                      alt.entry.tagline,
                                      style: FansivibeTypography.labelSmall
                                          .copyWith(color: secondary),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 8),
                              Text(
                                'Use',
                                style: FansivibeTypography.labelMedium.copyWith(
                                  color: primary,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 8),
                      ],
                    ],

                    if (controller.saveStatusMessage != null) ...[
                      const SizedBox(height: 8),
                      Text(
                        controller.saveStatusMessage!,
                        style: FansivibeTypography.labelSmall.copyWith(
                          color: primary,
                        ),
                      ),
                    ],
                  ],
                ),
          bottomBar: current == null
              ? FansiButton.secondary(
                  label: 'Adjust Preferences',
                  onPressed: () => context.pop(),
                )
              : Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    FansiButton.primary(
                      key: const Key('beard_to_barber_guide'),
                      label: 'Open Barber Guide',
                      onPressed: () => context.pushNamed(
                        RouteNames.beardBarberGuide,
                        extra: controller,
                      ),
                    ),
                    const SizedBox(height: 8),
                    FansiButton.secondary(
                      key: const Key('beard_save_direction'),
                      label: controller.directionSaved
                          ? 'Saved Beard Look'
                          : 'Save Beard Look',
                      onPressed: controller.isSaving
                          ? null
                          : () => controller.saveCurrentDirection(),
                    ),
                  ],
                ),
        );
      },
    );
  }

  Widget _buildEmptyOrExcluded(
    BuildContext context,
    BeardDirectionResult? result,
  ) {
    return BeardSurfaceCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const BeardSectionLabel('No matching style'),
          const SizedBox(height: 8),
          Text(
            result?.limitationNote ??
                'No beard style matched all of your active exclusions.',
            key: const Key('beard_no_match_message'),
            style: FansivibeTypography.bodyMediumWithFamily,
          ),
        ],
      ),
    );
  }
}

class _BulletCard extends StatelessWidget {
  const _BulletCard({
    required this.title,
    required this.items,
    required this.icon,
  });

  final String title;
  final List<String> items;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final primary = theme.colorScheme.primary;
    return BeardSurfaceCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 17, color: primary),
              const SizedBox(width: 6),
              Expanded(child: BeardSectionLabel(title)),
            ],
          ),
          const SizedBox(height: 8),
          for (final item in items) ...[
            Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Text(
                '• $item',
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  color: theme.colorScheme.onSurface,
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _RefinementGroup extends StatelessWidget {
  const _RefinementGroup({required this.label, required this.children});

  final String label;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: FansivibeTypography.labelMedium.copyWith(
              fontWeight: FontWeight.w600,
              color: Theme.of(context).colorScheme.onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Wrap(spacing: 8, runSpacing: 8, children: children),
        ],
      ),
    );
  }
}
