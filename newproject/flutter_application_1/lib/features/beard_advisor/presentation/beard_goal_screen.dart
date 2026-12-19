import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/widgets/beard_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Step 1 of Beard Advisor: Choose beard goal.
class BeardGoalScreen extends StatefulWidget {
  const BeardGoalScreen({super.key, this.controller});

  final BeardAdvisorController? controller;

  @override
  State<BeardGoalScreen> createState() => _BeardGoalScreenState();
}

class _BeardGoalScreenState extends State<BeardGoalScreen> {
  late final BeardAdvisorController _controller;
  late final bool _ownsController;

  @override
  void initState() {
    super.initState();
    _ownsController = widget.controller == null;
    _controller = widget.controller ?? BeardAdvisorController();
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
      builder: (context, _) => BeardAdvisorScaffold(
        title: 'BEARD ADVISOR',
        stepIndex: 1,
        totalSteps: 4,
        body: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(FansivibeRadius.lg),
              child: Image.asset(
                'assets/images/discover_cat_beards.jpg',
                height: 132,
                width: double.infinity,
                fit: BoxFit.cover,
                alignment: Alignment.topCenter,
                errorBuilder: (_, _, _) => Container(
                  height: 96,
                  width: double.infinity,
                  color: primary.withValues(alpha: 0.1),
                  child: Icon(Icons.face_rounded, color: primary, size: 36),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text(
              'What is your beard goal?',
              style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                color: onSurface,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Choose the direction you want to work toward. We will tailor style options and upkeep to match.',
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
            for (final goal in BeardGoal.values) ...[
              BeardSurfaceCard(
                key: Key('beard_goal_${goal.code}'),
                isSelected: _controller.goal == goal,
                padding: const EdgeInsets.all(14),
                onTap: () => _controller.selectGoal(goal),
                child: Row(
                  children: [
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(
                        color: primary.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(FansivibeRadius.md),
                      ),
                      child: Icon(_iconForGoal(goal), color: primary, size: 20),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            goal.label,
                            style: FansivibeTypography.bodyLarge.copyWith(
                              fontWeight: FontWeight.w600,
                              color: onSurface,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            goal.subtitle,
                            style: FansivibeTypography.labelSmall.copyWith(
                              color: secondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (_controller.goal == goal)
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
          ],
        ),
        bottomBar: FansiButton.primary(
          label: 'Continue',
          onPressed: () =>
              context.pushNamed(RouteNames.beardDetails, extra: _controller),
        ),
      ),
    );
  }

  IconData _iconForGoal(BeardGoal goal) => switch (goal) {
    BeardGoal.cleanShaven => Icons.cleaning_services_outlined,
    BeardGoal.growBeard => Icons.trending_up_rounded,
    BeardGoal.maintainCurrent => Icons.verified_outlined,
    BeardGoal.reshapeStyle => Icons.tune_rounded,
  };
}
