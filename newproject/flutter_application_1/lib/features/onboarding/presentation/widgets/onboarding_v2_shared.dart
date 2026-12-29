import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class OnboardingV2TopBar extends StatelessWidget {
  const OnboardingV2TopBar({
    required this.progress,
    required this.onBack,
    required this.onSkip,
    super.key,
  });

  final double progress;
  final VoidCallback onBack;
  final VoidCallback onSkip;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(
          FansivibeSpacing.md,
          FansivibeSpacing.sm,
          FansivibeSpacing.md,
          FansivibeSpacing.xs,
        ),
        child: Row(
          children: [
            Semantics(
              label: 'Back',
              button: true,
              child: IconButton.filledTonal(
                onPressed: onBack,
                icon: const Icon(Icons.arrow_back_rounded),
                style: IconButton.styleFrom(
                  minimumSize: const Size.square(48),
                  backgroundColor: FansivibeColors.surfaceContainerLowest,
                ),
              ),
            ),
            const Expanded(
              child: Text(
                'FANSIVIBE',
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: FansivibeColors.primary,
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 2.1,
                ),
              ),
            ),
            SizedBox(
              width: 56,
              child: FansiButton.tertiary(label: 'Skip', onPressed: onSkip),
            ),
          ],
        ),
      ),
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: FansivibeSpacing.lg),
        child: Semantics(
          label: 'Onboarding progress',
          value: '${(progress * 100).round()} percent',
          child: ClipRRect(
            borderRadius: FansivibeRadius.fullBorder,
            child: LinearProgressIndicator(
              value: progress,
              minHeight: 3,
              backgroundColor: FansivibeColors.primaryContainer,
              color: FansivibeColors.primary,
            ),
          ),
        ),
      ),
    ],
  );
}

void continueAsGuest(
  BuildContext context,
  OnboardingJourneyController controller, {
  required bool skipped,
}) {
  if (AuthSession.isAuthenticated) {
    controller.clearContext();
    context.goNamed(RouteNames.home);
    return;
  }
  if (skipped && controller.journey?.status == OnboardingJourneyStatus.active) {
    controller.skipJourney();
  } else {
    controller.clearContext();
  }
  // Match the established EntryScreen guest action only after explicit choice.
  LocalStorage.savedLocally = true;
  context.goNamed(RouteNames.discover);
}

class OnboardingContinuationActions extends StatelessWidget {
  const OnboardingContinuationActions({
    required this.controller,
    this.route = '',
    super.key,
  });

  final OnboardingJourneyController controller;
  final String route;

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final journey = controller.journey;
        if (journey?.status != OnboardingJourneyStatus.active ||
            journey?.firstValueStatus != FirstValueStatus.delivered ||
            journey?.goal == null) {
          return const SizedBox.shrink();
        }
        final explorePlan = OnboardingFeatureAdapter.plan(
          journey!,
          assistanceOverride: OnboardingAssistance.explore,
        );
        final assistantPlan = OnboardingFeatureAdapter.plan(
          journey,
          assistanceOverride: OnboardingAssistance.aiStylist,
        );
        final relatedRoute = journey.goal == OnboardingGoal.wardrobeUse
            ? RouteNames.wardrobe
            : RouteNames.discover;
        final relatedLabel = journey.goal == OnboardingGoal.wardrobeUse
            ? 'Open Wardrobe'
            : 'Explore related ideas';

        void completeAndGoHome() {
          if (!AuthSession.isAuthenticated && !controller.continueAsGuest()) {
            return;
          }
          _navigateThenComplete(context, controller, RouteNames.home, '/home');
        }

        void completeAndOpenRelated() {
          if (!AuthSession.isAuthenticated && !controller.continueAsGuest()) {
            return;
          }
          if (relatedRoute == RouteNames.wardrobe) {
            _navigateThenComplete(
              context,
              controller,
              relatedRoute,
              '/wardrobe',
            );
          } else {
            final extra = <String, String>{
              if (explorePlan.prefill.discoverCategory case final category?)
                'initialCategoryLabel': category.label,
              if (explorePlan.prefill.discoverStyleFilter case final style?)
                'initialStyleFilter': style,
            };
            _navigateThenComplete(
              context,
              controller,
              relatedRoute,
              '/discover',
              extra: extra,
            );
          }
        }

        void completeAndAskStylist() {
          _navigateThenComplete(
            context,
            controller,
            RouteNames.assistant,
            '/assistant',
            extra: (
              draft: assistantPlan.prefill.assistantDraft ?? '',
              image: null,
              epoch: AuthSession.authVersion.value,
            ),
          );
        }

        return Padding(
          padding: const EdgeInsets.fromLTRB(
            FansivibeSpacing.md,
            FansivibeSpacing.sm,
            FansivibeSpacing.md,
            FansivibeSpacing.sm,
          ),
          child: DecoratedBox(
            decoration: BoxDecoration(
              color: FansivibeColors.surface,
              border: Border.all(color: FansivibeColors.outlineVariant),
              borderRadius: FansivibeRadius.mdBorder,
            ),
            child: Padding(
              padding: const EdgeInsets.all(FansivibeSpacing.md),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'Your ${_goalLabel(journey.goal!)} result is ready',
                    style: FansivibeTypography.titleLargeWithFamily,
                  ),
                  const SizedBox(height: FansivibeSpacing.xs),
                  Text(
                    'Keep using the feature controls to refine or save this result. Choose where to continue when you are ready.',
                    style: FansivibeTypography.bodyMediumWithFamily,
                  ),
                  const SizedBox(height: FansivibeSpacing.sm),
                  Wrap(
                    spacing: FansivibeSpacing.xs,
                    runSpacing: FansivibeSpacing.xs,
                    children: [
                      FansiButton.primary(
                        label: AuthSession.isAuthenticated
                            ? 'Continue to Home'
                            : 'Continue to Home as guest',
                        onPressed: completeAndGoHome,
                      ),
                      if (route != '/wardrobe')
                        FansiButton.secondary(
                          label: relatedLabel,
                          onPressed: completeAndOpenRelated,
                        ),
                      if (!route.startsWith('/assistant'))
                        FansiButton.tertiary(
                          label: 'Ask AI Stylist',
                          onPressed: completeAndAskStylist,
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  static void _navigateThenComplete(
    BuildContext context,
    OnboardingJourneyController controller,
    String routeName,
    String destination, {
    Object? extra,
  }) {
    final router = GoRouter.of(context);
    router.goNamed(routeName, extra: extra);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (router.routerDelegate.currentConfiguration.uri.path == destination) {
        controller.completeJourney();
      }
    });
  }

  static String _goalLabel(OnboardingGoal goal) => switch (goal) {
    OnboardingGoal.hairGrooming => 'hair and grooming',
    OnboardingGoal.dressBetter => 'style',
    OnboardingGoal.prepareOccasion => 'occasion',
    OnboardingGoal.personalStyle => 'personal style',
    OnboardingGoal.wardrobeUse => 'wardrobe',
    OnboardingGoal.lookFeedback => 'look feedback',
  };
}

class OnboardingV2Page extends StatelessWidget {
  const OnboardingV2Page({
    required this.child,
    this.padding = const EdgeInsets.all(FansivibeSpacing.lg),
    super.key,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 560),
          child: SingleChildScrollView(padding: padding, child: child),
        ),
      ),
    ),
  );
}
