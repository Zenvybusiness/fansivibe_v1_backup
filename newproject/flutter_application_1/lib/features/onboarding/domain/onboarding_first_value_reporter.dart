import 'package:flutter/widgets.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';

/// Scoped first-value delivery for a single active onboarding handoff.
///
/// Destination screens call [report] only after real eligible content or a
/// feature-owned result is rendered. The controller remains the source of
/// truth and makes recording idempotent.
abstract final class OnboardingFirstValueReporter {
  static OnboardingJourneyController? _controller;
  static String? _journeyId;
  static OnboardingFeaturePlan? _plan;
  static void Function()? _listener;

  static void arm(OnboardingJourneyController controller) {
    final journey = controller.journey;
    if (!controller.canResumeJourney || journey == null) {
      clear();
      return;
    }
    final plan = OnboardingFeatureAdapter.plan(journey);
    if (!plan.isSupported || plan.expectedEvidence == null) {
      clear();
      return;
    }
    clear();
    _controller = controller;
    _journeyId = journey.id;
    _plan = plan;
    final plannedGoal = journey.goal;
    final plannedAssistance = journey.assistance;
    _listener = () {
      final current = controller.journey;
      if (!controller.canResumeJourney ||
          current?.id != _journeyId ||
          current?.goal != plannedGoal ||
          current?.assistance != plannedAssistance) {
        clear();
      }
    };
    controller.addListener(_listener!);
  }

  static void clear() {
    if (_controller != null && _listener != null) {
      _controller!.removeListener(_listener!);
    }
    _controller = null;
    _journeyId = null;
    _plan = null;
    _listener = null;
  }

  static bool matches(String? journeyId) =>
      journeyId != null && _journeyId == journeyId && _controller != null;

  static bool report(
    FirstValueEvidence evidence, {
    required String? journeyId,
  }) {
    final controller = _controller;
    final plan = _plan;
    if (controller == null || plan == null || journeyId != _journeyId) {
      return false;
    }
    final journey = controller.journey;
    if (!controller.canResumeJourney) {
      clear();
      return false;
    }
    if (journey == null ||
        journey.id != _journeyId ||
        journey.status != OnboardingJourneyStatus.active ||
        journey.firstValueStatus != FirstValueStatus.notDelivered) {
      return false;
    }
    final expectedEvidence = plan.expectedEvidence;
    if (evidence != expectedEvidence &&
        !(plan.target == OnboardingFeatureTarget.assistant &&
            journey.goal != OnboardingGoal.hairGrooming &&
            evidence == FirstValueEvidence.assistantRecommendation)) {
      return false;
    }
    final recorded = controller.recordFirstValue(
      OnboardingFeatureAdapter.classify(evidence),
    );
    if (recorded) clear();
    return recorded;
  }

  static bool reportFromCurrentRoute(
    BuildContext context,
    FirstValueEvidence evidence, {
    required String? journeyId,
  }) {
    if (!context.mounted || ModalRoute.of(context)?.isCurrent == false) {
      return false;
    }
    return report(evidence, journeyId: journeyId);
  }
}
