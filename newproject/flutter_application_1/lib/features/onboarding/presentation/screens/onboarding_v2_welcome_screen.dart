import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/widgets/onboarding_v2_shared.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_editorial.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

class OnboardingV2WelcomeScreen extends StatefulWidget {
  const OnboardingV2WelcomeScreen({super.key});

  @override
  State<OnboardingV2WelcomeScreen> createState() =>
      _OnboardingV2WelcomeScreenState();
}

class _OnboardingV2WelcomeScreenState extends State<OnboardingV2WelcomeScreen> {
  bool _restoreRequested = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_restoreRequested) return;
    _restoreRequested = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) OnboardingJourneyScope.of(context).restoreGuestJourney();
    });
  }

  void _getStarted(
    BuildContext context,
    OnboardingJourneyController controller,
  ) {
    var journey = controller.journey;
    if (!controller.canResumeJourney) {
      controller.clearContext();
      journey = controller.startJourney();
    }
    if (journey == null) return;
    if (journey.currentStep == OnboardingJourneyStep.welcome) {
      controller.advanceToGoal();
    }

    journey = controller.journey;
    if (journey == null) return;
    final route = switch (journey.currentStep) {
      OnboardingJourneyStep.welcome ||
      OnboardingJourneyStep.goal => RouteNames.onboarding2Goal,
      OnboardingJourneyStep.assistance || OnboardingJourneyStep.context =>
        journey.goal == null
            ? RouteNames.onboarding2Goal
            : RouteNames.onboarding2Assistance,
      OnboardingJourneyStep.result => RouteNames.onboarding2Goal,
    };
    context.pushNamed(route, extra: controller);
  }

  @override
  Widget build(BuildContext context) {
    final controller = OnboardingJourneyScope.of(context);
    return OnboardingV2Page(
      padding: const EdgeInsets.fromLTRB(
        FansivibeSpacing.lg,
        FansivibeSpacing.md,
        FansivibeSpacing.lg,
        FansivibeSpacing.lg,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const FansiBrandHeader(),
          const SizedBox(height: FansivibeSpacing.md),
          LayoutBuilder(
            builder: (context, constraints) {
              final height = math.min(
                340.0,
                math.max(230.0, constraints.maxWidth * .82),
              );
              return ClipRRect(
                borderRadius: FansivibeRadius.baseBorder,
                child: SizedBox(
                  height: height,
                  child: Stack(
                    fit: StackFit.expand,
                    children: [
                      Semantics(
                        image: true,
                        label:
                            'A man wearing a dark green jacket and cream knitwear',
                        child: Image.asset(
                          'assets/images/onboarding/welcome_hero.jpg',
                          fit: BoxFit.cover,
                          alignment: const Alignment(0, -.12),
                        ),
                      ),
                      const DecoratedBox(
                        decoration: BoxDecoration(
                          gradient: LinearGradient(
                            begin: Alignment.topCenter,
                            end: Alignment.bottomCenter,
                            colors: [Colors.transparent, Color(0xB31A211B)],
                            stops: [.48, 1],
                          ),
                        ),
                      ),
                      const Positioned(
                        left: FansivibeSpacing.md,
                        bottom: FansivibeSpacing.md,
                        child: Text(
                          'Your style. Your possibilities.',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 15,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
          const SizedBox(height: FansivibeSpacing.md),
          Semantics(
            header: true,
            child: Text(
              'Look better.\nFeel more confident.',
              style: FansivibeTypography.displayLargeWithFamily,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          Text(
            'Find what suits you, make better style decisions, and create looks for your life.',
            style: FansivibeTypography.bodyLargeWithFamily.copyWith(
              color: FansivibeColors.secondary,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.lg),
          FansiButton.primary(
            label: 'Get started',
            icon: Icons.arrow_forward_rounded,
            onPressed: () => _getStarted(context, controller),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          FansiButton.secondary(
            label: 'Explore as a guest',
            icon: Icons.explore_outlined,
            onPressed: () =>
                continueAsGuest(context, controller, skipped: true),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          Wrap(
            alignment: WrapAlignment.center,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(
                'Already have an account? ',
                style: FansivibeTypography.bodyMediumWithFamily,
              ),
              FansiButton.tertiary(
                label: 'Sign in',
                onPressed: () => context.pushNamed(RouteNames.signIn),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
