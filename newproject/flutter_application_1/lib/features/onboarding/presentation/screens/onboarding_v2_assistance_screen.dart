import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/widgets/onboarding_v2_shared.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

class OnboardingV2AssistanceScreen extends StatelessWidget {
  const OnboardingV2AssistanceScreen({super.key});

  static const _options = [
    (
      id: OnboardingAssistance.explore,
      title: 'Explore independently',
      description: 'Browse ideas and compare inspiration at your own pace.',
      icon: Icons.explore_outlined,
    ),
    (
      id: OnboardingAssistance.guided,
      title: 'Guide me step by step',
      description: 'A few relevant questions to help narrow your direction.',
      icon: Icons.route_outlined,
    ),
    (
      id: OnboardingAssistance.aiStylist,
      title: 'Talk to my AI Stylist',
      description: 'Describe what you need in your own words.',
      icon: Icons.auto_awesome_outlined,
    ),
  ];

  void _back(BuildContext context, OnboardingJourneyController controller) {
    while (controller.journey != null &&
        controller.journey!.currentStep.index >
            OnboardingJourneyStep.goal.index) {
      controller.navigateBackward();
    }
    if (context.canPop()) {
      context.pop();
    } else {
      context.goNamed(RouteNames.onboarding2Goal);
    }
  }

  void _choose(
    BuildContext context,
    OnboardingJourneyController controller,
    OnboardingAssistance assistance,
  ) {
    if (!controller.selectAssistance(assistance)) {
      context.goNamed(RouteNames.onboarding2Welcome);
      return;
    }
    if (assistance == OnboardingAssistance.guided) {
      context.pushNamed(RouteNames.onboarding2Context, extra: controller);
    } else {
      context.goNamed(RouteNames.onboarding2Result, extra: controller);
    }
  }

  @override
  Widget build(BuildContext context) {
    final controller = OnboardingJourneyScope.of(context);
    final journey = controller.journey;
    final goal = journey?.goal;
    final selected = journey?.assistance;
    return OnboardingV2Page(
      padding: EdgeInsets.zero,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OnboardingV2TopBar(
            progress: .40,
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
                    'How can we help?',
                    style: FansivibeTypography.headlineMediumWithFamily,
                  ),
                ),
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  'Your goal: ${goal == null ? 'Choose a goal' : _goalLabel(goal)}',
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
                const SizedBox(height: FansivibeSpacing.md),
                for (final option in _options) ...[
                  Semantics(
                    button: true,
                    selected: selected == option.id,
                    label: '${option.title}. ${option.description}',
                    child: FansivibeCard(
                      variant: selected == option.id
                          ? CardVariant.high
                          : CardVariant.container,
                      padding: const EdgeInsets.all(FansivibeSpacing.md),
                      margin: const EdgeInsets.only(
                        bottom: FansivibeSpacing.sm,
                      ),
                      onTap: () => _choose(context, controller, option.id),
                      child: Row(
                        children: [
                          Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(
                              color: FansivibeColors.primaryContainer,
                              borderRadius: FansivibeRadius.smdBorder,
                            ),
                            child: Icon(
                              option.icon,
                              color: FansivibeColors.primary,
                            ),
                          ),
                          const SizedBox(width: FansivibeSpacing.md),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  option.title,
                                  style: FansivibeTypography
                                      .titleLargeWithFamily
                                      .copyWith(fontSize: 17),
                                ),
                                const SizedBox(height: FansivibeSpacing.xs),
                                Text(
                                  option.description,
                                  style:
                                      FansivibeTypography.bodyMediumWithFamily,
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: FansivibeSpacing.sm),
                          const Icon(Icons.chevron_right_rounded),
                        ],
                      ),
                    ),
                  ),
                ],
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  'You can change how you receive help at any time.',
                  textAlign: TextAlign.center,
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    color: FansivibeColors.secondary,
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

String _goalLabel(OnboardingGoal goal) => switch (goal) {
  OnboardingGoal.hairGrooming => 'Improve my hair and grooming',
  OnboardingGoal.dressBetter => 'Dress better',
  OnboardingGoal.prepareOccasion => 'Prepare for an occasion',
  OnboardingGoal.personalStyle => 'Discover my personal style',
  OnboardingGoal.wardrobeUse => 'Use my wardrobe better',
  OnboardingGoal.lookFeedback => 'Get feedback on my look',
};
