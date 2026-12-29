import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/widgets/onboarding_v2_shared.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

class OnboardingV2GoalScreen extends StatelessWidget {
  const OnboardingV2GoalScreen({super.key});

  static const _goals = [
    (
      goal: OnboardingGoal.hairGrooming,
      title: 'Improve my hair and grooming',
      image: 'goal_hair_grooming.jpg',
      alt: 'Man with textured, neatly styled hair',
    ),
    (
      goal: OnboardingGoal.dressBetter,
      title: 'Dress better',
      image: 'goal_dress_better.jpg',
      alt: 'Neutral knitwear and trousers for an everyday outfit',
    ),
    (
      goal: OnboardingGoal.prepareOccasion,
      title: 'Prepare for an occasion',
      image: 'goal_occasion.jpg',
      alt: 'Polished navy suit for a formal occasion',
    ),
    (
      goal: OnboardingGoal.personalStyle,
      title: 'Discover my personal style',
      image: 'goal_personal_style.jpg',
      alt: 'Relaxed smart casual outfit on a city street',
    ),
    (
      goal: OnboardingGoal.wardrobeUse,
      title: 'Use my wardrobe better',
      image: 'goal_wardrobe.jpg',
      alt: 'An organized wardrobe of versatile clothing',
    ),
    (
      goal: OnboardingGoal.lookFeedback,
      title: 'Get feedback on my look',
      image: 'goal_look_feedback.jpg',
      alt: 'Man checking the fit of his outfit in a mirror',
    ),
  ];

  void _back(BuildContext context, OnboardingJourneyController controller) {
    while (controller.journey != null &&
        controller.journey!.currentStep != OnboardingJourneyStep.welcome) {
      controller.navigateBackward();
    }
    if (context.canPop()) {
      context.pop();
    } else {
      context.goNamed(RouteNames.onboarding2Welcome);
    }
  }

  @override
  Widget build(BuildContext context) {
    final controller = OnboardingJourneyScope.of(context);
    final selected = controller.journey?.goal;
    final scale = MediaQuery.textScalerOf(context).scale(14) / 14;
    final cardHeight = math
        .min(320.0, 216.0 + math.max(0.0, scale - 1) * 96.0)
        .toDouble();
    return OnboardingV2Page(
      padding: EdgeInsets.zero,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OnboardingV2TopBar(
            progress: .23,
            onBack: () => _back(context, controller),
            onSkip: () => continueAsGuest(context, controller, skipped: true),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(
              FansivibeSpacing.lg,
              FansivibeSpacing.md,
              FansivibeSpacing.lg,
              FansivibeSpacing.lg,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Semantics(
                  header: true,
                  child: Text(
                    'What would you like to achieve?',
                    style: FansivibeTypography.headlineMediumWithFamily,
                  ),
                ),
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  'Start with what matters to you right now.',
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
                const SizedBox(height: FansivibeSpacing.md),
                GridView.builder(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  itemCount: _goals.length,
                  gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: 2,
                    crossAxisSpacing: FansivibeSpacing.sm + FansivibeSpacing.xs,
                    mainAxisSpacing: FansivibeSpacing.sm + FansivibeSpacing.xs,
                    mainAxisExtent: cardHeight,
                  ),
                  itemBuilder: (context, index) {
                    final item = _goals[index];
                    final isSelected = selected == item.goal;
                    return Semantics(
                      button: true,
                      selected: isSelected,
                      label: item.title,
                      child: Material(
                        color: FansivibeColors.surfaceContainerLowest,
                        borderRadius: FansivibeRadius.smdBorder,
                        clipBehavior: Clip.antiAlias,
                        child: InkWell(
                          onTap: () {
                            if (!controller.selectGoal(item.goal)) return;
                            context.pushNamed(
                              RouteNames.onboarding2Assistance,
                              extra: controller,
                            );
                          },
                          child: DecoratedBox(
                            decoration: BoxDecoration(
                              borderRadius: FansivibeRadius.smdBorder,
                              border: Border.all(
                                color: isSelected
                                    ? FansivibeColors.primary
                                    : FansivibeColors.outlineVariant,
                                width: isSelected ? 2 : 1,
                              ),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                Expanded(
                                  flex: 5,
                                  child: Image.asset(
                                    'assets/images/onboarding/${item.image}',
                                    fit: BoxFit.cover,
                                    semanticLabel: item.alt,
                                  ),
                                ),
                                Expanded(
                                  flex: 4,
                                  child: Padding(
                                    padding: const EdgeInsets.all(
                                      FansivibeSpacing.sm + FansivibeSpacing.xs,
                                    ),
                                    child: Align(
                                      alignment: Alignment.centerLeft,
                                      child: Text(
                                        item.title,
                                        style: FansivibeTypography
                                            .bodyMediumWithFamily
                                            .copyWith(
                                              color: FansivibeColors.onSurface,
                                              fontWeight: FontWeight.w600,
                                            ),
                                      ),
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    );
                  },
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                Center(
                  child: TextButton(
                    onPressed: () =>
                        continueAsGuest(context, controller, skipped: true),
                    child: const Text('I’m just exploring'),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
