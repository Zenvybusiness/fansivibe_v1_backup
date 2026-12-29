import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/auth/presentation/post_auth_flow.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/pending_auth_intent.dart';

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });

  tearDown(() async {
    OnboardingFirstValueReporter.clear();
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  testWidgets('safe outfit task resumes under the newly authenticated owner', (
    tester,
  ) async {
    final controller = OnboardingJourneyController(featureEnabled: () => true);
    addTearDown(controller.dispose);
    controller.startJourney();
    controller.advanceToGoal();
    controller.selectGoal(OnboardingGoal.dressBetter);
    controller.selectAssistance(OnboardingAssistance.guided);
    controller.updateAnswer('dress_context', 'work');
    controller.updateAnswer('dress_direction', 'minimal');
    controller.updateAnswer('dress_priority', 'comfort');

    recordPendingAuthIntent(
      PendingAuthIntent(
        action: pendingAuthOnboardingOutfitBuilder,
        route: pendingAuthOnboardingOutfitRoute,
        params: const {
          'goal': 'dress_better',
          'occasion': 'office',
          'mood': 'minimal',
          'fit': 'relaxed',
          'photo_path': 'must-not-be-forwarded',
        },
        createdAt: DateTime.now(),
      ),
    );
    await AuthSession.saveSession('new-account-token');
    expect(controller.journey, isNull);

    Map<String, String>? receivedExtra;
    final router = GoRouter(
      initialLocation: '/sign-in',
      routes: [
        GoRoute(
          path: '/sign-in',
          builder: (context, state) => Scaffold(
            body: ElevatedButton(
              onPressed: () => handlePostAuthConversion(context),
              child: const Text('Finish sign in'),
            ),
          ),
        ),
        GoRoute(
          path: pendingAuthOnboardingOutfitRoute,
          builder: (context, state) {
            receivedExtra = state.extra as Map<String, String>?;
            return const Scaffold(body: Text('builder-marker'));
          },
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      OnboardingJourneyScope(
        controller: controller,
        child: MaterialApp.router(routerConfig: router),
      ),
    );
    await tester.tap(find.text('Finish sign in'));
    await tester.pumpAndSettle();

    expect(find.text('builder-marker'), findsOneWidget);
    expect(receivedExtra, {
      'onboardingJourneyId': controller.journey!.id,
      'occasion': 'office',
      'mood': 'minimal',
      'fit': 'relaxed',
    });
    expect(controller.journey!.goal, OnboardingGoal.dressBetter);
    expect(controller.journey!.assistance, OnboardingAssistance.guided);
    expect(
      controller.journey!.ownershipScope,
      OnboardingOwnershipScope.authenticatedMemory,
    );
    expect(controller.journey!.firstValueStatus, FirstValueStatus.notDelivered);
    expect(
      OnboardingFirstValueReporter.matches(controller.journey!.id),
      isTrue,
    );
    expect(LocalStorage.pendingAuthIntent, isNull);
  });
}
