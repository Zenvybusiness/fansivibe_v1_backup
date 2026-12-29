import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/widgets/onboarding_v2_shared.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/pending_auth_intent.dart';

class OnboardingV2ResultScreen extends StatefulWidget {
  const OnboardingV2ResultScreen({super.key});

  @override
  State<OnboardingV2ResultScreen> createState() =>
      _OnboardingV2ResultScreenState();
}

class _OnboardingV2ResultScreenState extends State<OnboardingV2ResultScreen> {
  bool _armed = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_armed) {
      final controller = OnboardingJourneyScope.of(context);
      final journey = controller.journey;
      if (controller.canResumeJourney &&
          journey != null &&
          journey.goal != null &&
          journey.assistance != null) {
        OnboardingFirstValueReporter.arm(controller);
      }
      _armed = true;
    }
  }

  void _openExplore(OnboardingJourneyController controller) {
    final plan = OnboardingFeatureAdapter.plan(controller.journey!);
    controller.continueAsGuest();
    if (controller.journey?.firstValueStatus == FirstValueStatus.notDelivered) {
      OnboardingFirstValueReporter.arm(controller);
    } else {
      OnboardingFirstValueReporter.clear();
    }
    context.goNamed(
      RouteNames.discover,
      extra: <String, String>{
        'onboardingJourneyId': plan.journeyId,
        if (plan.prefill.discoverCategory case final category?)
          'initialCategoryLabel': category.label,
        if (plan.prefill.discoverStyleFilter case final style?)
          'initialStyleFilter': style,
      },
    );
  }

  Future<void> _launch(
    OnboardingJourneyController controller,
    OnboardingFeaturePlan plan,
  ) async {
    final prefill = plan.prefill;
    switch (plan.target) {
      case OnboardingFeatureTarget.discover:
        _openExplore(controller);
      case OnboardingFeatureTarget.assistant:
        OnboardingFirstValueReporter.arm(controller);
        context.goNamed(
          RouteNames.assistant,
          queryParameters: {'onboardingJourneyId': plan.journeyId},
          extra: (
            draft: prefill.assistantDraft ?? '',
            image: null,
            epoch: AuthSession.authVersion.value,
          ),
        );
        break;
      case OnboardingFeatureTarget.hairstyleAdvisor:
        controller.continueAsGuest();
        final advisor = HairstyleAdvisorController(
          onboardingJourneyId: plan.journeyId,
        );
        if (prefill.hairTexture != null) {
          advisor.selectTexture(prefill.hairTexture!);
        }
        if (prefill.hairStyling != null) {
          advisor.selectStylingPreference(prefill.hairStyling!);
        }
        OnboardingFirstValueReporter.arm(controller);
        context.pushNamed(RouteNames.hairstyle, extra: advisor);
        break;
      case OnboardingFeatureTarget.beardAdvisor:
        controller.continueAsGuest();
        final advisor = BeardAdvisorController(
          onboardingJourneyId: plan.journeyId,
        );
        if (prefill.beardGoal != null) advisor.selectGoal(prefill.beardGoal!);
        if (prefill.beardMaintenance != null) {
          advisor.selectMaintenanceTime(prefill.beardMaintenance!);
        }
        OnboardingFirstValueReporter.arm(controller);
        context.pushNamed(RouteNames.beardAdvisor, extra: advisor);
        break;
      case OnboardingFeatureTarget.groomingAdvisor:
        controller.continueAsGuest();
        final advisor = GroomingAdvisorController(
          onboardingJourneyId: plan.journeyId,
        );
        if (prefill.groomingTime != null) {
          advisor.selectAvailableTime(prefill.groomingTime!);
        }
        OnboardingFirstValueReporter.arm(controller);
        context.pushNamed(RouteNames.groomingAdvisor, extra: advisor);
        break;
      case OnboardingFeatureTarget.outfitBuilder:
        OnboardingFirstValueReporter.arm(controller);
        context.pushNamed(
          RouteNames.buildOutfit,
          extra: {
            if (prefill.occasion != null) 'occasion': prefill.occasion!,
            if (prefill.mood != null) 'mood': prefill.mood!,
            if (prefill.fit != null) 'fit': prefill.fit!,
            'onboardingJourneyId': plan.journeyId,
          },
        );
        break;
      case OnboardingFeatureTarget.wardrobe:
        controller.continueAsGuest();
        OnboardingFirstValueReporter.arm(controller);
        context.goNamed(
          RouteNames.wardrobe,
          extra: {'onboardingJourneyId': plan.journeyId},
        );
        break;
      case OnboardingFeatureTarget.outfitScan:
        controller.continueAsGuest();
        OnboardingFirstValueReporter.arm(controller);
        context.goNamed(
          RouteNames.scanOutfit,
          queryParameters: {'onboardingJourneyId': plan.journeyId},
        );
        break;
      case null:
        break;
    }
  }

  Future<void> _signInToContinue(
    BuildContext context,
    OnboardingJourneyController controller,
    OnboardingFeaturePlan plan,
  ) async {
    final goal = controller.journey?.goal;
    if (goal == null) return;
    recordPendingAuthIntent(
      PendingAuthIntent(
        action: pendingAuthOnboardingOutfitBuilder,
        route: pendingAuthOnboardingOutfitRoute,
        params: {
          'goal': goal.id,
          if (plan.prefill.occasion != null) 'occasion': plan.prefill.occasion!,
          if (plan.prefill.mood != null) 'mood': plan.prefill.mood!,
          if (plan.prefill.fit != null) 'fit': plan.prefill.fit!,
        },
        createdAt: DateTime.now(),
      ),
    );
    await context.pushNamed(RouteNames.signIn);
    if (mounted && !AuthSession.isAuthenticated) {
      LocalStorage.pendingAuthIntent = null;
    }
  }

  @override
  Widget build(BuildContext context) {
    final controller = OnboardingJourneyScope.of(context);
    final journey = controller.journey;
    if (journey?.status == OnboardingJourneyStatus.completed) {
      return const SizedBox.shrink();
    }
    if (journey == null ||
        journey.goal == null ||
        journey.assistance == null ||
        journey.status != OnboardingJourneyStatus.active) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) context.goNamed(RouteNames.onboarding2Welcome);
      });
      return const SizedBox.shrink();
    }
    if (journey.firstValueStatus == FirstValueStatus.delivered) {
      return OnboardingV2Page(
        child: OnboardingContinuationActions(
          controller: controller,
          route: '/onboarding/v2/result',
        ),
      );
    }
    final plan = OnboardingFeatureAdapter.plan(journey);
    final needsAuth =
        plan.target == OnboardingFeatureTarget.outfitBuilder &&
        !AuthSession.isAuthenticated;

    return OnboardingV2Page(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            header: true,
            child: Text(
              needsAuth
                  ? 'Sign in to generate outfits'
                  : plan.isSupported
                  ? 'Your next step is ready'
                  : 'Choose how to continue',
              style: FansivibeTypography.headlineMediumWithFamily,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          Text(
            needsAuth
                ? 'Outfit generation and saving need an account. Your onboarding answers stay temporary and are not saved to a profile.'
                : plan.isSupported
                ? _targetCopy(plan)
                : plan.blockedReason ??
                      'No exact feature match exists for these answers. You can still browse Discover.',
            style: FansivibeTypography.bodyMediumWithFamily,
          ),
          if (plan.unsupported.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            FansivibeCard(
              variant: CardVariant.container,
              padding: const EdgeInsets.all(FansivibeSpacing.md),
              child: Text(
                'These answers stay in journey context and are not sent to the feature: ${plan.unsupported.keys.join(', ')}.',
                style: FansivibeTypography.bodyMediumWithFamily,
              ),
            ),
          ],
          const SizedBox(height: FansivibeSpacing.lg),
          if (needsAuth) ...[
            FansiButton.primary(
              label: 'Sign in',
              onPressed: () => _signInToContinue(context, controller, plan),
            ),
            const SizedBox(height: FansivibeSpacing.xs),
            FansiButton.secondary(
              label: 'Explore Discover instead',
              onPressed: () => _openExplore(controller),
            ),
          ] else if (plan.isSupported) ...[
            FansiButton.primary(
              label: _ctaLabel(plan.target!),
              onPressed: () => _launch(controller, plan),
            ),
            if (plan.assistance != OnboardingAssistance.explore) ...[
              const SizedBox(height: FansivibeSpacing.xs),
              FansiButton.tertiary(
                label: 'Explore Discover instead',
                onPressed: () => _openExplore(controller),
              ),
            ],
          ] else
            FansiButton.primary(
              label: 'Browse Discover',
              onPressed: () => _openExplore(controller),
            ),
        ],
      ),
    );
  }

  static String _targetCopy(OnboardingFeaturePlan plan) {
    final target = switch (plan.target!) {
      OnboardingFeatureTarget.discover =>
        'Discover opens with the supported category and style context.',
      OnboardingFeatureTarget.assistant =>
        'Your context is prepared as an editable AI Stylist draft. Nothing is sent until you choose Send.',
      OnboardingFeatureTarget.hairstyleAdvisor ||
      OnboardingFeatureTarget.beardAdvisor ||
      OnboardingFeatureTarget.groomingAdvisor =>
        'Your supported advisor selections are prefilled. The advisor will ask for anything still missing.',
      OnboardingFeatureTarget.outfitBuilder =>
        'Your supported outfit preferences are prefilled in Outfit Builder.',
      OnboardingFeatureTarget.wardrobe =>
        'Wardrobe opens with your real wardrobe items. Questionnaire answers are not treated as owned clothing.',
      OnboardingFeatureTarget.outfitScan =>
        'Outfit Scan opens for a real photo and backend feedback. Your onboarding answers are not analyzed or uploaded as an image.',
    };
    return target;
  }

  static String _ctaLabel(OnboardingFeatureTarget target) => switch (target) {
    OnboardingFeatureTarget.discover => 'Open Discover',
    OnboardingFeatureTarget.assistant => 'Review AI Stylist draft',
    OnboardingFeatureTarget.hairstyleAdvisor => 'Open Hairstyle Advisor',
    OnboardingFeatureTarget.beardAdvisor => 'Open Beard Advisor',
    OnboardingFeatureTarget.groomingAdvisor => 'Open Grooming Advisor',
    OnboardingFeatureTarget.outfitBuilder => 'Open Outfit Builder',
    OnboardingFeatureTarget.wardrobe => 'Open Wardrobe',
    OnboardingFeatureTarget.outfitScan => 'Open Outfit Scan',
  };
}
