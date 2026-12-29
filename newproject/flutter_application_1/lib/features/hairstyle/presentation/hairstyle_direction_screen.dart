import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Screen 5 ("Your Hairstyle Direction") hosting Tab 1: Direction,
/// Tab 2: Adjust (Screen 6), and Tab 3: Possibilities (Screen 7).
class HairstyleDirectionScreen extends StatefulWidget {
  const HairstyleDirectionScreen({
    super.key,
    required this.controller,
    this.initialTabIndex = 0,
  });

  final HairstyleAdvisorController controller;
  final int initialTabIndex;

  @override
  State<HairstyleDirectionScreen> createState() =>
      _HairstyleDirectionScreenState();
}

class _HairstyleDirectionScreenState extends State<HairstyleDirectionScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabController;
  late HairstyleRefinement _draftRefinement;
  String? _syncedDirectionId;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(
      length: 3,
      vsync: this,
      initialIndex: widget.initialTabIndex.clamp(0, 2),
    );
    _syncDraftFromController();
  }

  void _syncDraftFromController() {
    final current = widget.controller.result?.currentDirection;
    if (current != null && _syncedDirectionId != current.entry.id) {
      _syncedDirectionId = current.entry.id;
      _draftRefinement = current.refinement;
    } else if (current == null) {
      _draftRefinement = const HairstyleRefinement();
    }
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final result = widget.controller.result;
        if (result != null && result.currentDirection != null) {
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (mounted) {
              OnboardingFirstValueReporter.reportFromCurrentRoute(
                context,
                FirstValueEvidence.advisorResult,
                journeyId: widget.controller.onboardingJourneyId,
              );
            }
          });
        }
        if (result == null) {
          return Scaffold(
            backgroundColor: theme.scaffoldBackgroundColor,
            appBar: AppBar(title: const Text('Your Hairstyle Direction')),
            body: SafeArea(
              child: FansiErrorView(
                message:
                    'No hairstyle direction is available yet. Share your hair details first.',
                onRetry: () => context.pop(),
              ),
            ),
          );
        }

        _syncDraftFromController();

        return Scaffold(
          backgroundColor: theme.scaffoldBackgroundColor,
          appBar: AppBar(
            backgroundColor: theme.scaffoldBackgroundColor,
            surfaceTintColor: Colors.transparent,
            elevation: 0,
            leading: IconButton(
              icon: Icon(Icons.arrow_back_rounded, color: onSurface),
              tooltip: 'Back',
              onPressed: () => context.pop(),
            ),
            title: Text(
              'Your Hairstyle Direction',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 18,
                color: onSurface,
              ),
            ),
            centerTitle: true,
            bottom: TabBar(
              controller: _tabController,
              labelColor: primary,
              unselectedLabelColor: theme.colorScheme.onSurfaceVariant,
              indicatorColor: primary,
              indicatorWeight: 2.5,
              dividerColor: theme.colorScheme.outlineVariant.withValues(
                alpha: 0.45,
              ),
              tabs: const [
                Tab(key: Key('tab_direction'), text: 'Direction'),
                Tab(key: Key('tab_adjust'), text: 'Adjust'),
                Tab(key: Key('tab_possibilities'), text: 'Possibilities'),
              ],
            ),
          ),
          body: SafeArea(
            child: TabBarView(
              controller: _tabController,
              children: [
                _buildDirectionTab(context, result, isLight),
                _buildAdjustTab(context, result, isLight),
                _buildPossibilitiesTab(context, result),
              ],
            ),
          ),
        );
      },
    );
  }

  // ── Tab 1: Direction (Screen 5) ──
  Widget _buildDirectionTab(
    BuildContext context,
    HairstyleDirectionResult result,
    bool isLight,
  ) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;
    final option = result.currentDirection;
    if (option == null) {
      return _ResponsiveTabScroll(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            AdvisorSurfaceCard(
              key: const Key('no_eligible_direction_card'),
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'No eligible hairstyle direction',
                    style: FansivibeTypography.titleLargeWithFamily.copyWith(
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    result.limitationNote ??
                        'No style in the catalog meets all selected constraints.',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: FansivibeColors.warning,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            FansiButton.primary(
              label: 'Adjust Hair Details',
              icon: Icons.tune_rounded,
              onPressed: () => context.pop(),
            ),
          ],
        ),
      );
    }

    return _ResponsiveTabScroll(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (result.limitationNote != null) ...[
            AdvisorSurfaceCard(
              padding: const EdgeInsets.all(14),
              child: Text(
                result.limitationNote!,
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: FansivibeColors.warning,
                ),
              ),
            ),
            const SizedBox(height: 16),
          ],

          HairstyleAssetPreview(
            assetPath: option.entry.imageAsset,
            label: '${option.entry.name} (Front View)',
            height: 200,
          ),
          if (option.entry.sideImageAsset != null) ...[
            const SizedBox(height: 10),
            HairstyleAssetPreview(
              assetPath: option.entry.sideImageAsset!,
              label: '${option.entry.name} (Side View)',
              height: 160,
            ),
          ] else ...[
            const SizedBox(height: 8),
            Text(
              'Side view reference unavailable for this style — front reference shown.',
              style: FansivibeTypography.labelSmall.copyWith(color: secondary),
            ),
          ],
          const SizedBox(height: 16),

          Text(
            option.entry.name,
            style: FansivibeTypography.headlineMediumWithFamily.copyWith(
              color: onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            option.entry.tagline,
            style: FansivibeTypography.bodyLargeWithFamily.copyWith(
              color: secondary,
            ),
          ),
          const SizedBox(height: 14),

          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _specChip(context, 'Top: ${option.refinement.topLength.label}'),
              _specChip(
                context,
                'Sides: ${option.refinement.sideTransition.label}',
              ),
              _specChip(
                context,
                'Neckline: ${option.refinement.neckline.label}',
              ),
              _specChip(context, 'Finish: ${option.refinement.finish.label}'),
            ],
          ),
          const SizedBox(height: 20),

          _buildBulletCard(
            context,
            title: 'Why this direction',
            icon: Icons.check_circle_outline_rounded,
            items: option.whyThisDirection,
            accentColor: primary,
          ),
          const SizedBox(height: 14),

          _buildBulletCard(
            context,
            title: 'Practical trade-offs',
            icon: Icons.balance_rounded,
            items: option.tradeOffs,
            accentColor: FansivibeColors.warning,
          ),
          const SizedBox(height: 14),

          _buildBulletCard(
            context,
            title: 'Details to confirm',
            icon: Icons.help_outline_rounded,
            items: option.uncertainDetails,
            accentColor: secondary,
          ),
          const SizedBox(height: 14),

          AdvisorSurfaceCard(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'WHAT THIS RECOMMENDATION USES',
                  style: FansivibeTypography.labelSmall.copyWith(
                    letterSpacing: 1.1,
                    color: primary,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 8),
                if (result.knownInfo.isNotEmpty) ...[
                  Text(
                    'Known from profile: ${result.knownInfo.join(' • ')}',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 4),
                ],
                if (result.userProvidedInfo.isNotEmpty) ...[
                  Text(
                    'Provided by you: ${result.userProvidedInfo.join(' • ')}',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 4),
                ],
                if (result.unknownInfo.isNotEmpty)
                  Text(
                    'Unknown / unmeasured: ${result.unknownInfo.join(' • ')}',
                    style: FansivibeTypography.labelSmall.copyWith(
                      color: secondary,
                    ),
                  ),
              ],
            ),
          ),

          if (widget.controller.profileSyncMessage != null) ...[
            const SizedBox(height: 12),
            Text(
              widget.controller.profileSyncMessage!,
              style: FansivibeTypography.labelSmall.copyWith(color: secondary),
            ),
          ],

          if (widget.controller.saveStatusMessage != null) ...[
            const SizedBox(height: 12),
            AdvisorSurfaceCard(
              isHighlighted: widget.controller.directionSaved,
              padding: const EdgeInsets.all(12),
              child: Text(
                widget.controller.saveStatusMessage!,
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: isLight ? primary : onSurface,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          ],

          const SizedBox(height: 22),

          FansiButton.secondary(
            key: const Key('save_direction_button'),
            label: widget.controller.isSaving
                ? 'Saving...'
                : (widget.controller.directionSaved
                      ? 'Direction Saved'
                      : 'Save Direction'),
            icon: widget.controller.directionSaved
                ? Icons.bookmark_added_rounded
                : Icons.bookmark_border_rounded,
            onPressed: widget.controller.isSaving
                ? null
                : () => widget.controller.saveCurrentDirection(),
          ),
          const SizedBox(height: 12),
          FansiButton.primary(
            key: const Key('get_barber_guide_button'),
            label: 'Get Barber Guide',
            icon: Icons.content_cut_rounded,
            onPressed: () => context.pushNamed(
              RouteNames.hairstyleBarberGuide,
              extra: widget.controller,
            ),
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  // ── Tab 2: Adjust (Screen 6) ──
  Widget _buildAdjustTab(
    BuildContext context,
    HairstyleDirectionResult result,
    bool isLight,
  ) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final conflict = widget.controller.activeConflict;

    return _ResponsiveTabScroll(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Adjust Your Hairstyle',
            style: FansivibeTypography.headlineMediumWithFamily.copyWith(
              color: onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Fine-tune length, side transition, neckline, and finish while keeping your protected preferences.',
            style: FansivibeTypography.bodyMedium.copyWith(color: secondary),
          ),
          const SizedBox(height: 18),

          if (conflict != null) ...[
            Container(
              key: const Key('refinement_conflict_banner'),
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: FansivibeColors.warning.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(FansivibeRadius.base),
                border: Border.all(color: FansivibeColors.warning),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Protected preference conflict',
                    style: FansivibeTypography.bodyLarge.copyWith(
                      fontWeight: FontWeight.w600,
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    conflict.explanation,
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      OutlinedButton(
                        key: const Key('relax_constraint_button'),
                        onPressed: () {
                          widget.controller.relaxConstraint(
                            conflict.protectedPreference,
                          );
                        },
                        child: Text('Remove "${conflict.protectedPreference}"'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
          ],

          _buildChoiceGroup<TopLengthChoice>(
            context,
            title: 'Top Length',
            previewAsset: 'assets/images/hairstyle/adjust_top_length.png',
            fallbackIcon: Icons.vertical_align_top_rounded,
            options: TopLengthChoice.values,
            selected: _draftRefinement.topLength,
            labelOf: (o) => o.label,
            keyPrefix: 'adjust_top',
            onSelect: (choice) {
              final next = _draftRefinement.copyWith(topLength: choice);
              setState(() => _draftRefinement = next);
              widget.controller.checkRefinementConflict(next);
            },
          ),
          const SizedBox(height: 18),

          _buildChoiceGroup<SideTransitionChoice>(
            context,
            title: 'Side Transition',
            previewAsset: 'assets/images/hairstyle/adjust_side_transition.png',
            fallbackIcon: Icons.tune_rounded,
            options: SideTransitionChoice.values,
            selected: _draftRefinement.sideTransition,
            labelOf: (o) => o.label,
            keyPrefix: 'adjust_side',
            onSelect: (choice) {
              final next = _draftRefinement.copyWith(sideTransition: choice);
              setState(() => _draftRefinement = next);
              widget.controller.checkRefinementConflict(next);
            },
          ),
          const SizedBox(height: 18),

          _buildChoiceGroup<NecklineChoice>(
            context,
            title: 'Neckline',
            previewAsset: 'assets/images/hairstyle/adjust_neckline.png',
            fallbackIcon: Icons.content_cut_rounded,
            options: NecklineChoice.values,
            selected: _draftRefinement.neckline,
            labelOf: (o) => o.label,
            keyPrefix: 'adjust_neckline',
            onSelect: (choice) {
              final next = _draftRefinement.copyWith(neckline: choice);
              setState(() => _draftRefinement = next);
              widget.controller.checkRefinementConflict(next);
            },
          ),
          const SizedBox(height: 18),

          _buildChoiceGroup<FinishChoice>(
            context,
            title: 'Finish / Texture',
            previewAsset: 'assets/images/hairstyle/adjust_finish.png',
            fallbackIcon: Icons.auto_fix_high_rounded,
            options: FinishChoice.values,
            selected: _draftRefinement.finish,
            labelOf: (o) => o.label,
            keyPrefix: 'adjust_finish',
            onSelect: (choice) {
              final next = _draftRefinement.copyWith(finish: choice);
              setState(() => _draftRefinement = next);
              widget.controller.checkRefinementConflict(next);
            },
          ),
          const SizedBox(height: 24),

          FansiButton.primary(
            key: const Key('update_direction_button'),
            label: 'Update Direction',
            onPressed: () {
              final applied = widget.controller.applyRefinement(
                _draftRefinement,
              );
              if (applied) {
                _tabController.animateTo(0);
              }
            },
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  // ── Tab 3: Possibilities (Screen 7) ──
  Widget _buildPossibilitiesTab(
    BuildContext context,
    HairstyleDirectionResult result,
  ) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;

    final currentOption = result.currentDirection;
    if (currentOption == null) {
      return _ResponsiveTabScroll(
        child: FansiErrorView(
          message:
              result.limitationNote ??
              'No eligible hairstyle direction is available to compare.',
          onRetry: () => context.pop(),
        ),
      );
    }

    return _ResponsiveTabScroll(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Explore Other Directions',
            style: FansivibeTypography.headlineMediumWithFamily.copyWith(
              color: onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Compare or preview alternative directions without losing your current choice (${currentOption.entry.name}).',
            style: FansivibeTypography.bodyMedium.copyWith(color: secondary),
          ),
          const SizedBox(height: 16),

          for (final alt in result.alternatives) ...[
            AdvisorSurfaceCard(
              key: Key('possibility_card_${alt.entry.id}'),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  HairstyleAssetPreview(
                    assetPath: alt.entry.imageAsset,
                    label: alt.entry.name,
                    height: 140,
                  ),
                  const SizedBox(height: 12),
                  Text(
                    alt.entry.name,
                    style: FansivibeTypography.titleLargeWithFamily.copyWith(
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    alt.entry.tagline,
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: secondary,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 6,
                    children: [
                      _specChip(
                        context,
                        'Effort: ${alt.entry.stylingEffort.label}',
                      ),
                      _specChip(
                        context,
                        'Sides: ${alt.refinement.sideTransition.label}',
                      ),
                      _specChip(context, alt.entry.maintenance),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      FilledButton(
                        key: Key('select_alt_${alt.entry.id}'),
                        onPressed: () {
                          widget.controller.useDirection(alt);
                          _tabController.animateTo(0);
                        },
                        child: const Text('Select'),
                      ),
                      OutlinedButton(
                        key: Key('details_alt_${alt.entry.id}'),
                        onPressed: () => _showDetailsSheet(context, alt),
                        child: const Text('View details'),
                      ),
                      TextButton(
                        key: Key('compare_alt_${alt.entry.id}'),
                        onPressed: () async {
                          final beforeId = widget
                              .controller
                              .result
                              ?.currentDirection
                              ?.entry
                              .id;
                          widget.controller.selectAlternativeForComparison(alt);
                          await context.pushNamed(
                            RouteNames.hairstyleCompare,
                            extra: widget.controller,
                          );
                          if (mounted &&
                              widget
                                      .controller
                                      .result
                                      ?.currentDirection
                                      ?.entry
                                      .id !=
                                  beforeId) {
                            _tabController.animateTo(0);
                          }
                        },
                        child: const Text('Compare'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
          ],

          const SizedBox(height: 6),
          FansiButton.primary(
            key: const Key('compare_styles_button'),
            label: 'Compare Styles',
            icon: Icons.compare_arrows_rounded,
            onPressed: result.alternatives.isEmpty
                ? null
                : () async {
                    final beforeId =
                        widget.controller.result?.currentDirection?.entry.id;
                    await context.pushNamed(
                      RouteNames.hairstyleCompare,
                      extra: widget.controller,
                    );
                    if (mounted &&
                        widget.controller.result?.currentDirection?.entry.id !=
                            beforeId) {
                      _tabController.animateTo(0);
                    }
                  },
          ),
          const SizedBox(height: 10),
          FansiButton.tertiary(
            key: const Key('return_to_current_direction_button'),
            label: 'Return to current direction',
            onPressed: () => _tabController.animateTo(0),
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  void _showDetailsSheet(
    BuildContext context,
    HairstyleDirectionOption option,
  ) {
    final theme = Theme.of(context);
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                option.entry.name,
                style: FansivibeTypography.titleLargeWithFamily.copyWith(
                  color: theme.colorScheme.onSurface,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                option.entry.overallAppearance,
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
              const SizedBox(height: 12),
              Text(
                'Styling: ${option.entry.stylingTips}',
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: theme.colorScheme.onSurface,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Maintenance: ${option.entry.maintenance}',
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
              const SizedBox(height: 16),
              FansiButton.primary(
                label: 'Close',
                onPressed: () => Navigator.of(sheetContext).pop(),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildChoiceGroup<T>(
    BuildContext context, {
    required String title,
    required String previewAsset,
    required IconData fallbackIcon,
    required List<T> options,
    required T selected,
    required String Function(T) labelOf,
    required String keyPrefix,
    required ValueChanged<T> onSelect,
  }) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            HairstyleThumbnailPreview(
              assetPath: previewAsset,
              label: title,
              fallbackIcon: fallbackIcon,
              size: 36,
            ),
            const SizedBox(width: 10),
            Text(
              title,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 16,
                color: onSurface,
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final item in options)
              ChoiceChip(
                key: Key('${keyPrefix}_${labelOf(item)}'),
                label: Text(labelOf(item)),
                selected: selected == item,
                selectedColor: isLight
                    ? FansivibeColors.primaryContainer
                    : primary.withValues(alpha: 0.22),
                onSelected: (_) => onSelect(item),
              ),
          ],
        ),
      ],
    );
  }

  Widget _specChip(BuildContext context, String text) {
    final theme = Theme.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: theme.colorScheme.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(FansivibeRadius.full),
      ),
      child: Text(
        text,
        style: FansivibeTypography.labelSmall.copyWith(
          color: theme.colorScheme.onSurface,
        ),
      ),
    );
  }

  Widget _buildBulletCard(
    BuildContext context, {
    required String title,
    required IconData icon,
    required List<String> items,
    required Color accentColor,
  }) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;

    return AdvisorSurfaceCard(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 18, color: accentColor),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  style: FansivibeTypography.titleLargeWithFamily.copyWith(
                    fontSize: 16,
                    color: onSurface,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          for (final item in items) ...[
            Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '•  ',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: accentColor,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  Expanded(
                    child: Text(
                      item,
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: onSurface,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _ResponsiveTabScroll extends StatelessWidget {
  const _ResponsiveTabScroll({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final maxWidth = constraints.maxWidth;
        final horizontalPadding = maxWidth > 600 ? 40.0 : 20.0;
        final contentMaxWidth = maxWidth > 600 ? 580.0 : double.infinity;

        return SingleChildScrollView(
          physics: const BouncingScrollPhysics(),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: contentMaxWidth),
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: horizontalPadding,
                  vertical: 16,
                ),
                child: child,
              ),
            ),
          ),
        );
      },
    );
  }
}
