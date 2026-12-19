import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_visual_library.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/widgets/grooming_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Step 1 of Grooming Advisor: Identify focus areas.
class GroomingFocusScreen extends StatefulWidget {
  const GroomingFocusScreen({super.key, this.controller});

  final GroomingAdvisorController? controller;

  @override
  State<GroomingFocusScreen> createState() => _GroomingFocusScreenState();
}

class _GroomingFocusScreenState extends State<GroomingFocusScreen> {
  late final GroomingAdvisorController _controller;
  late final bool _ownsController;

  @override
  void initState() {
    super.initState();
    _ownsController = widget.controller == null;
    _controller = widget.controller ?? GroomingAdvisorController();
    _controller.loadExistingProfileIfNeeded();
  }

  @override
  void dispose() {
    if (_ownsController) {
      _controller.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: _controller,
      builder: (context, _) => GroomingAdvisorScaffold(
        title: 'GROOMING ADVISOR',
        stepIndex: 1,
        totalSteps: 3,
        body: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(FansivibeRadius.lg),
              child: Image.asset(
                'assets/images/discover_cat_grooming.jpg',
                height: 132,
                width: double.infinity,
                fit: BoxFit.cover,
                errorBuilder: (_, _, _) => Container(
                  height: 96,
                  width: double.infinity,
                  color: primary.withValues(alpha: 0.1),
                  child: Icon(Icons.spa_outlined, color: primary, size: 36),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text(
              'What would you like to focus on?',
              style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                color: onSurface,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Select one or more areas to build a practical daily, weekly, and monthly routine.',
              style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                color: secondary,
              ),
            ),
            const SizedBox(height: 16),
            if (_controller.isLoadingProfile)
              const Padding(
                padding: EdgeInsets.only(bottom: 12),
                child: LinearProgressIndicator(minHeight: 2),
              ),
            for (final area in GroomingFocusArea.values) ...[
              GroomingSurfaceCard(
                key: Key('grooming_focus_${area.code}'),
                isSelected: _controller.focusAreas.contains(area),
                padding: const EdgeInsets.all(14),
                onTap: () => _controller.toggleFocusArea(area),
                child: Row(
                  children: [
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(
                        color: primary.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(FansivibeRadius.md),
                      ),
                      child: Icon(_iconForArea(area), color: primary, size: 20),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            area.label,
                            style: FansivibeTypography.bodyLarge.copyWith(
                              fontWeight: FontWeight.w600,
                              color: onSurface,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            area.subtitle,
                            style: FansivibeTypography.labelSmall.copyWith(
                              color: secondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (_controller.focusAreas.contains(area))
                      Icon(
                        Icons.check_circle_rounded,
                        color: primary,
                        size: 20,
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 10),
            ],
            const SizedBox(height: 10),
            const GroomingSectionLabel('Technique & tool visual guide'),
            const SizedBox(height: 4),
            Text(
              'Tap any reference to see usage guidance and cautions.',
              style: FansivibeTypography.labelSmall.copyWith(color: secondary),
            ),
            const SizedBox(height: 8),
            Builder(
              builder: (context) {
                final refs = GroomingVisualLibrary.forFocusAreas(
                  _controller.focusAreas,
                );
                return SizedBox(
                  height:
                      152 +
                      (MediaQuery.textScalerOf(context).scale(14) - 14).clamp(
                            0,
                            24,
                          ) *
                          2,
                  child: ListView.separated(
                    scrollDirection: Axis.horizontal,
                    itemCount: refs.length,
                    separatorBuilder: (_, _) => const SizedBox(width: 10),
                    itemBuilder: (context, index) {
                      final entry = refs[index];
                      return SizedBox(
                        width: 120,
                        child: GroomingSurfaceCard(
                          key: Key('grooming_ref_card_${entry.id}'),
                          padding: const EdgeInsets.all(8),
                          onTap: () => showGroomingVisualDetailSheet(
                            context,
                            entry: entry,
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              GroomingVisualThumbnail(
                                assetPath: entry.assetPath,
                                label: entry.title,
                                width: double.infinity,
                                height: 78,
                                borderRadius: FansivibeRadius.sm,
                              ),
                              const SizedBox(height: 6),
                              Text(
                                entry.title,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: FansivibeTypography.labelSmall.copyWith(
                                  fontWeight: FontWeight.w600,
                                  color: onSurface,
                                ),
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                );
              },
            ),
          ],
        ),
        bottomBar: FansiButton.primary(
          label: 'Continue',
          onPressed: () => context.pushNamed(
            RouteNames.groomingAdvisorDetails,
            extra: _controller,
          ),
        ),
      ),
    );
  }

  IconData _iconForArea(GroomingFocusArea area) => switch (area) {
    GroomingFocusArea.skinCare => Icons.water_drop_outlined,
    GroomingFocusArea.beardCare => Icons.face_retouching_natural,
    GroomingFocusArea.hairCare => Icons.content_cut_rounded,
    GroomingFocusArea.generalHygiene => Icons.clean_hands_outlined,
  };
}
