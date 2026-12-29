import 'package:flutter/widgets.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';

class OnboardingJourneyScope
    extends InheritedNotifier<OnboardingJourneyController> {
  const OnboardingJourneyScope({
    required OnboardingJourneyController controller,
    required super.child,
    super.key,
  }) : super(notifier: controller);

  static OnboardingJourneyController of(BuildContext context) {
    final scope = context
        .dependOnInheritedWidgetOfExactType<OnboardingJourneyScope>();
    assert(
      scope != null,
      'OnboardingJourneyScope is missing above this route.',
    );
    return scope!.notifier!;
  }

  static OnboardingJourneyController? maybeOf(BuildContext context) => context
      .dependOnInheritedWidgetOfExactType<OnboardingJourneyScope>()
      ?.notifier;
}
