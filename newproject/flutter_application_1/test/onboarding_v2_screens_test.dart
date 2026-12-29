import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/auth_guard.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_goal_screen.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_focus_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_share_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_scan_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_screen.dart';
import 'package:fansivibe/features/auth/presentation/screens/sign_in_screen.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_context_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/entry_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_assistance_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_goal_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_welcome_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/pending_auth_intent.dart';

GoRouter _router({
  String initialLocation = '/entry',
  bool enabled = true,
  String? blockedDestination,
}) => GoRouter(
  initialLocation: initialLocation,
  refreshListenable: AuthSession.authVersion,
  routes: buildAppRoutes(adaptiveHomeEnabled: false),
  redirect: (context, state) {
    if (state.uri.path == blockedDestination) return '/entry';
    final controller = state.extra;
    return appRouteRedirect(
      location: state.uri.path,
      isAuthenticated: AuthSession.isAuthenticated,
      isGuest: !AuthSession.isAuthenticated && LocalStorage.savedLocally,
      sessionExpired: AuthSession.sessionExpired,
      onboardingComplete: LocalStorage.onboardingComplete,
      localStateValid: LocalStorage.onboardingEntryStateIsValid,
      onboarding2Enabled: enabled,
      onboarding2JourneyActive:
          controller is OnboardingJourneyController &&
          controller.canResumeJourney,
      onboarding2ContextActive:
          controller is OnboardingJourneyController &&
          controller.canResumeJourney &&
          controller.journey?.currentStep == OnboardingJourneyStep.context &&
          controller.journey?.assistance == OnboardingAssistance.guided,
      onboarding2ResultActive:
          controller is OnboardingJourneyController && controller.canShowResult,
    );
  },
);

Future<(GoRouter router, OnboardingJourneyController controller)> pumpApp(
  WidgetTester tester, {
  String initialLocation = '/entry',
  bool enabled = true,
  String? blockedDestination,
}) async {
  final router = _router(
    initialLocation: initialLocation,
    enabled: enabled,
    blockedDestination: blockedDestination,
  );
  final controller = OnboardingJourneyController(featureEnabled: () => enabled);
  await tester.pumpWidget(
    FansivibeApp(router: router, onboardingJourneyController: controller),
  );
  await tester.pumpAndSettle();
  return (router, controller);
}

Future<void> tapText(WidgetTester tester, String text) async {
  final target = find.text(text).first;
  await tester.ensureVisible(target);
  await tester.tap(target);
  await tester.pumpAndSettle();
}

Uint8List _testPng() => base64Decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
);

void main() {
  final controllers = <OnboardingJourneyController>[];
  final routers = <GoRouter>[];

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });

  tearDown(() async {
    for (final router in routers) {
      router.dispose();
    }
    routers.clear();
    for (final controller in controllers) {
      controller.dispose();
    }
    controllers.clear();
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  Future<(GoRouter, OnboardingJourneyController)> launch(
    WidgetTester tester, {
    String initialLocation = '/entry',
    bool enabled = true,
    String? blockedDestination,
  }) async {
    final result = await pumpApp(
      tester,
      initialLocation: initialLocation,
      enabled: enabled,
      blockedDestination: blockedDestination,
    );
    routers.add(result.$1);
    controllers.add(result.$2);
    return result;
  }

  Future<(GoRouter, OnboardingJourneyController)> launchDeliveredJourney(
    WidgetTester tester, {
    required OnboardingGoal goal,
    Map<String, String> answers = const {},
    String? blockedDestination,
  }) async {
    final (router, controller) = await launch(
      tester,
      blockedDestination: blockedDestination,
    );
    controller.startJourney();
    controller.advanceToGoal();
    controller.selectGoal(goal);
    controller.selectAssistance(OnboardingAssistance.guided);
    for (final entry in answers.entries) {
      controller.updateAnswer(entry.key, entry.value);
    }
    controller.recordFirstValue(FirstValueClassification.recommendation);
    router.goNamed(RouteNames.onboarding2Result, extra: controller);
    await tester.pumpAndSettle();
    return (router, controller);
  }

  testWidgets('welcome renders approved copy, hero and the three actions', (
    tester,
  ) async {
    await launch(tester);

    expect(find.byType(OnboardingV2WelcomeScreen), findsOneWidget);
    expect(find.text('Look better.\nFeel more confident.'), findsOneWidget);
    expect(
      find.text(
        'Find what suits you, make better style decisions, and create looks for your life.',
      ),
      findsOneWidget,
    );
    expect(find.text('Get started'), findsOneWidget);
    expect(find.text('Explore as a guest'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Get started creates one shared journey and opens Goals', (
    tester,
  ) async {
    final (_, controller) = await launch(tester);
    await tapText(tester, 'Get started');

    expect(find.byType(OnboardingV2GoalScreen), findsOneWidget);
    expect(controller.journey?.currentStep, OnboardingJourneyStep.goal);
    expect(
      controller.journey?.ownershipScope,
      OnboardingOwnershipScope.anonymousMemory,
    );
    expect(LocalStorage.savedLocally, isFalse);
  });

  testWidgets('goal cards select each stable goal and retain one controller', (
    tester,
  ) async {
    final (_, controller) = await launch(tester);
    await tapText(tester, 'Get started');
    final goals = [
      ('Improve my hair and grooming', OnboardingGoal.hairGrooming),
      ('Dress better', OnboardingGoal.dressBetter),
      ('Prepare for an occasion', OnboardingGoal.prepareOccasion),
      ('Discover my personal style', OnboardingGoal.personalStyle),
      ('Use my wardrobe better', OnboardingGoal.wardrobeUse),
      ('Get feedback on my look', OnboardingGoal.lookFeedback),
    ];

    for (final (label, goal) in goals) {
      await tapText(tester, label);
      expect(find.byType(OnboardingV2AssistanceScreen), findsOneWidget);
      expect(controller.journey?.goal, goal);
      expect(controller.journey?.currentStep, OnboardingJourneyStep.assistance);
      expect(controller.journey?.answers, isEmpty);
      expect(LocalStorage.savedLocally, isFalse);
      await tester.tap(find.bySemanticsLabel('Back'));
      await tester.pumpAndSettle();
      expect(find.byType(OnboardingV2GoalScreen), findsOneWidget);
      if (goal != goals.last.$2) {
        controller.updateAnswer('wardrobe_focus', 'reuse_existing');
      }
    }
    expect(tester.takeException(), isNull);
  });

  testWidgets('guided context starts with the correct journey for every goal', (
    tester,
  ) async {
    final cases = [
      (OnboardingGoal.hairGrooming, 'What are you looking for?'),
      (OnboardingGoal.dressBetter, 'Where do you want to dress better?'),
      (OnboardingGoal.prepareOccasion, 'What are you preparing for?'),
      (OnboardingGoal.personalStyle, 'Which style direction appeals to you?'),
      (OnboardingGoal.wardrobeUse, 'What tops do you own?'),
      (OnboardingGoal.lookFeedback, 'What would you like feedback on?'),
    ];

    for (final (goal, prompt) in cases) {
      final (router, controller) = await launch(tester);
      controller.startJourney();
      controller.advanceToGoal();
      controller.selectGoal(goal);
      controller.selectAssistance(OnboardingAssistance.guided);
      router.goNamed(RouteNames.onboarding2Context, extra: controller);
      await tester.pumpAndSettle();

      expect(find.byType(OnboardingV2ContextScreen), findsOneWidget);
      await tapText(tester, 'Answer a few questions');
      expect(find.text(prompt), findsOneWidget, reason: goal.id);
      expect(
        controller.journey?.firstValueStatus,
        FirstValueStatus.notDelivered,
      );

      await tester.pumpWidget(const SizedBox.shrink());
    }
  });

  testWidgets('general guidance completes context without claiming a result', (
    tester,
  ) async {
    final (router, controller) = await launch(tester);
    controller.startJourney();
    controller.advanceToGoal();
    controller.selectGoal(OnboardingGoal.wardrobeUse);
    controller.selectAssistance(OnboardingAssistance.guided);
    router.goNamed(RouteNames.onboarding2Context, extra: controller);
    await tester.pumpAndSettle();
    await tapText(tester, 'Continue generally');
    expect(find.text('Thanks for sharing'), findsOneWidget);
    expect(controller.journey?.firstValueStatus, FirstValueStatus.notDelivered);
    expect(find.textContaining('recommendation is ready'), findsNothing);
    expect(
      router.routerDelegate.currentConfiguration.uri.path,
      '/onboarding/v2/context',
    );
  });

  testWidgets('optional photo remains local and is never a first value', (
    tester,
  ) async {
    final controller = OnboardingJourneyController(featureEnabled: () => true);
    controllers.add(controller);
    controller.startJourney();
    controller.advanceToGoal();
    controller.selectGoal(OnboardingGoal.lookFeedback);
    controller.selectAssistance(OnboardingAssistance.guided);

    await tester.pumpWidget(
      MaterialApp(
        home: OnboardingJourneyScope(
          controller: controller,
          child: OnboardingV2ContextScreen(
            pickImage: () async => XFile.fromData(
              _testPng(),
              name: 'look.png',
              mimeType: 'image/png',
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tapText(tester, 'Add a photo');

    expect(find.text('Your photo stays on this screen'), findsOneWidget);
    expect(
      find.textContaining('will not be uploaded, analyzed'),
      findsOneWidget,
    );
    expect(controller.journey?.answers.keys, isNot(contains('photo_bytes')));
    expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
    expect(controller.journey?.firstValueStatus, FirstValueStatus.notDelivered);
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'assistance selection uses the shared journey and honest fallback',
    (tester) async {
      final (_, controller) = await launch(tester);
      await tapText(tester, 'Get started');
      await tapText(tester, 'Dress better');

      await tapText(tester, 'Guide me step by step');
      expect(controller.journey?.assistance, OnboardingAssistance.guided);
      expect(find.byType(OnboardingV2ContextScreen), findsOneWidget);
      expect(find.text('Make it more relevant'), findsOneWidget);
      await tapText(tester, 'Answer a few questions');
      expect(find.text('Where do you want to dress better?'), findsOneWidget);
      await tapText(tester, 'Work');
      await tapText(tester, 'Continue');
      expect(find.text('What direction do you prefer?'), findsOneWidget);
      await tester.tap(find.bySemanticsLabel('Back'));
      await tester.pumpAndSettle();
      expect(find.text('Where do you want to dress better?'), findsOneWidget);
      expect(controller.journey?.answers['dress_context'], 'work');
      await tester.tap(find.bySemanticsLabel('Back'));
      await tester.pumpAndSettle();
      await tester.tap(find.bySemanticsLabel('Back'));
      await tester.pumpAndSettle();
      expect(find.byType(OnboardingV2AssistanceScreen), findsOneWidget);

      await tapText(tester, 'Talk to my AI Stylist');
      await tester.pumpAndSettle();
      expect(find.text('Review AI Stylist draft'), findsOneWidget);
      expect(controller.journey?.assistance, OnboardingAssistance.aiStylist);
      expect(
        controller.journey?.firstValueStatus,
        FirstValueStatus.notDelivered,
      );
      await tapText(tester, 'Review AI Stylist draft');
      await tester.pump();
      expect(find.byType(AssistantScreen), findsOneWidget);
      expect(
        tester
            .widget<AssistantScreen>(find.byType(AssistantScreen))
            .initialDraft,
        isNotNull,
      );
      expect(find.textContaining('Your look is ready'), findsNothing);
      expect(
        controller.journey?.firstValueStatus,
        FirstValueStatus.notDelivered,
      );
    },
  );

  testWidgets('Explore as guest uses the existing Discover guest contract', (
    tester,
  ) async {
    final (router, controller) = await launch(tester);
    await tapText(tester, 'Get started');
    await tapText(tester, 'Dress better');
    await tapText(tester, 'Explore independently');
    expect(find.text('Open Discover'), findsOneWidget);
    expect(LocalStorage.savedLocally, isFalse);
    expect(controller.journey?.firstValueStatus, FirstValueStatus.notDelivered);

    await tapText(tester, 'Open Discover');
    expect(LocalStorage.savedLocally, isTrue);
    expect(AuthSession.isAuthenticated, isFalse);
    expect(
      tester.widget<NavigationBar>(find.byType(NavigationBar)).selectedIndex,
      1,
      reason: router.routerDelegate.currentConfiguration.matches
          .map((match) => match.matchedLocation)
          .join(' -> '),
    );
    final discover = tester.widget<DiscoverScreen>(
      find.byType(DiscoverScreen, skipOffstage: false),
    );
    expect(discover.initialCategoryLabel, 'Outfits');
    expect(discover.onboardingJourneyId, controller.journey?.id);
    expect(controller.journey?.firstValueStatus, FirstValueStatus.delivered);
    expect(
      controller.journey?.firstValueClassification,
      FirstValueClassification.exploration,
    );
  });

  testWidgets('Wardrobe and Look Feedback Explore use relevant features', (
    tester,
  ) async {
    final cases = [
      (OnboardingGoal.wardrobeUse, 'Use my wardrobe better', '/wardrobe'),
      (
        OnboardingGoal.lookFeedback,
        'Get feedback on my look',
        '/stylist/scan-outfit',
      ),
    ];
    for (final (goal, label, route) in cases) {
      LocalStorage.savedLocally = false;
      LocalStorage.authToken = null;
      final (router, controller) = await launch(tester);
      await tapText(tester, 'Get started');
      await tapText(tester, label);
      await tapText(tester, 'Explore independently');
      final destinationLabel = goal == OnboardingGoal.wardrobeUse
          ? 'Open Wardrobe'
          : 'Open Outfit Scan';
      await tester.ensureVisible(find.text(destinationLabel));
      await tester.tap(find.text(destinationLabel));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 400));

      expect(router.routerDelegate.currentConfiguration.uri.path, route);
      expect(LocalStorage.savedLocally, isTrue);
      expect(
        controller.journey!.firstValueStatus,
        FirstValueStatus.notDelivered,
      );
      expect(
        controller.journey!.ownershipScope,
        OnboardingOwnershipScope.guestDevice,
      );
      if (goal == OnboardingGoal.wardrobeUse) {
        expect(find.byType(WardrobeScreen), findsOneWidget);
      } else {
        expect(find.byType(OutfitScanScreen), findsOneWidget);
      }
      await tester.pumpWidget(const SizedBox.shrink());
    }
  });

  testWidgets('advisor routes preserve onboarding and existing owner access', (
    tester,
  ) async {
    final subgoals = {
      'hairstyle': ('Hairstyle', RouteNames.hairstyle, HairstyleShareScreen),
      'beard': ('Beard', RouteNames.beardAdvisor, BeardGoalScreen),
      'grooming': ('Grooming', RouteNames.groomingAdvisor, GroomingFocusScreen),
    };
    for (final owner in ['anonymous', 'guest', 'authenticated']) {
      for (final entry in subgoals.entries) {
        LocalStorage.savedLocally = owner == 'guest';
        LocalStorage.authToken = owner == 'authenticated'
            ? 'existing-session'
            : null;
        final (router, controller) = await launch(tester);
        if (owner != 'anonymous') {
          router.goNamed(entry.value.$2);
          await tester.pumpAndSettle();
          expect(find.byType(entry.value.$3), findsOneWidget);
          expect(LocalStorage.savedLocally, owner == 'guest');
          expect(AuthSession.isAuthenticated, owner == 'authenticated');
          expect(controller.journey, isNull);
          await tester.pumpWidget(const SizedBox.shrink());
          continue;
        }
        controller.startJourney();
        controller.advanceToGoal();
        controller.selectGoal(OnboardingGoal.hairGrooming);
        controller.selectAssistance(OnboardingAssistance.guided);
        controller.updateAnswer('hair_subgoal', entry.key);
        final journeyId = controller.journey!.id;
        router.goNamed(RouteNames.onboarding2Context, extra: controller);
        await tester.pumpAndSettle();
        expect(find.byType(OnboardingV2ContextScreen), findsOneWidget);
        await tapText(tester, 'Continue generally');
        await tapText(tester, 'See your next step');
        expect(LocalStorage.savedLocally, isFalse);
        await tapText(tester, 'Open ${entry.value.$1} Advisor');

        expect(LocalStorage.savedLocally, isTrue);
        expect(AuthSession.isAuthenticated, isFalse);
        expect(
          find.byType(entry.value.$3, skipOffstage: false),
          findsOneWidget,
        );
        expect(controller.journey!.id, journeyId);
        expect(controller.journey!.status, OnboardingJourneyStatus.active);
        expect(
          controller.journey!.firstValueStatus,
          FirstValueStatus.notDelivered,
        );
        expect(
          controller.journey!.ownershipScope,
          OnboardingOwnershipScope.guestDevice,
        );
        await tester.pumpWidget(const SizedBox.shrink());
      }
    }
  });

  testWidgets('Just exploring exits safely as an explicit guest', (
    tester,
  ) async {
    final (_, controller) = await launch(tester);
    await tapText(tester, 'Get started');
    await tapText(tester, 'I’m just exploring');

    expect(find.byType(DiscoverScreen), findsOneWidget);
    expect(LocalStorage.savedLocally, isTrue);
    expect(controller.journey?.status, OnboardingJourneyStatus.skipped);
  });

  testWidgets('matching Discover content consumes the first-value reporter', (
    tester,
  ) async {
    final (_, controller) = await launch(tester);
    await tapText(tester, 'Get started');
    await tapText(tester, 'Dress better');
    await tapText(tester, 'Explore independently');
    await tapText(tester, 'Open Discover');
    final id = controller.journey!.id;
    expect(controller.journey!.firstValueStatus, FirstValueStatus.delivered);
    expect(
      controller.journey!.firstValueClassification,
      FirstValueClassification.exploration,
    );
    expect(OnboardingFirstValueReporter.matches(id), isFalse);
  });

  testWidgets('native tab continuation completes only after first value', (
    tester,
  ) async {
    final (router, controller) = await launch(tester);
    await tapText(tester, 'Get started');
    await tapText(tester, 'Dress better');
    await tapText(tester, 'Explore independently');
    await tapText(tester, 'Open Discover');
    expect(controller.journey!.status, OnboardingJourneyStatus.active);

    controller.recordFirstValue(FirstValueClassification.exploration);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Home').last);
    await tester.pumpAndSettle();

    expect(router.routerDelegate.currentConfiguration.uri.path, '/home');
    expect(controller.journey!.status, OnboardingJourneyStatus.completed);
    expect(LocalStorage.onboardingComplete, isTrue);
  });

  testWidgets('cancelled Outfit Builder sign-in clears its pending intent', (
    tester,
  ) async {
    final (router, controller) = await launch(tester);
    controller.startJourney();
    controller.advanceToGoal();
    controller.selectGoal(OnboardingGoal.dressBetter);
    controller.selectAssistance(OnboardingAssistance.guided);
    router.goNamed(RouteNames.onboarding2Context, extra: controller);
    await tester.pumpAndSettle();
    await tapText(tester, 'Continue generally');
    await tapText(tester, 'See your next step');

    final journeyId = controller.journey!.id;
    await tapText(tester, 'Sign in');
    expect(find.byType(SignInScreen), findsOneWidget);
    final pending = PendingAuthIntent.fromJson(
      jsonDecode(LocalStorage.pendingAuthIntent!) as Map<String, dynamic>,
    );
    expect(pending?.action, pendingAuthOnboardingOutfitBuilder);
    expect(pending?.route, pendingAuthOnboardingOutfitRoute);
    expect(pending?.params['goal'], 'dress_better');
    expect(pending?.params.keys, isNot(contains('photo_path')));

    await tester.pageBack();
    await tester.pumpAndSettle();

    expect(LocalStorage.pendingAuthIntent, isNull);
    expect(controller.journey?.id, journeyId);
    expect(controller.journey?.status, OnboardingJourneyStatus.active);
    expect(controller.journey?.firstValueStatus, FirstValueStatus.notDelivered);
  });

  testWidgets('welcome guest and sign-in actions keep existing contracts', (
    tester,
  ) async {
    final (_, controller) = await launch(tester);
    await tapText(tester, 'Explore as a guest');
    expect(find.byType(DiscoverScreen), findsOneWidget);
    expect(LocalStorage.savedLocally, isTrue);
    expect(controller.journey, isNull);

    await tester.pumpWidget(const SizedBox.shrink());
    LocalStorage.resetForTest();
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await launch(tester, initialLocation: '/onboarding/v2/welcome');
    await tapText(tester, 'Sign in');
    expect(find.byType(SignInScreen), findsOneWidget);
  });

  testWidgets(
    'direct invalid steps return to Welcome; disabled gate keeps Entry',
    (tester) async {
      final (router, _) = await launch(
        tester,
        initialLocation: '/onboarding/v2/goal',
      );
      expect(find.byType(OnboardingV2WelcomeScreen), findsOneWidget);
      expect(
        router.routerDelegate.currentConfiguration.uri.path,
        '/onboarding/v2/welcome',
      );

      await tester.pumpWidget(const SizedBox.shrink());
      final (disabled, _) = await launch(
        tester,
        initialLocation: '/onboarding/v2/welcome',
        enabled: false,
      );
      expect(find.byType(EntryScreen), findsOneWidget);
      expect(disabled.routerDelegate.currentConfiguration.uri.path, '/entry');
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('context and result routes stay on the safe entry fallback', (
    tester,
  ) async {
    final (router, _) = await launch(
      tester,
      initialLocation: '/onboarding/v2/result',
    );
    expect(find.byType(OnboardingV2WelcomeScreen), findsOneWidget);
    expect(
      router.routerDelegate.currentConfiguration.uri.path,
      '/onboarding/v2/welcome',
    );
    expect(find.textContaining('Your look is ready'), findsNothing);
  });

  testWidgets(
    'delivered value continues to Home and cannot reopen onboarding',
    (tester) async {
      final (router, controller) = await launchDeliveredJourney(
        tester,
        goal: OnboardingGoal.dressBetter,
      );
      expect(controller.journey!.status, OnboardingJourneyStatus.active);
      expect(controller.journey!.firstValueStatus, FirstValueStatus.delivered);

      await tapText(tester, 'Continue to Home as guest');
      expect(router.routerDelegate.currentConfiguration.uri.path, '/home');
      expect(controller.journey!.status, OnboardingJourneyStatus.completed);
      expect(controller.journey!.firstValueStatus, FirstValueStatus.delivered);
      expect(LocalStorage.onboardingComplete, isTrue);

      router.goNamed(RouteNames.onboarding2Welcome);
      await tester.pumpAndSettle();
      expect(router.routerDelegate.currentConfiguration.uri.path, '/home');
      expect(find.byType(OnboardingV2WelcomeScreen), findsNothing);
    },
  );

  testWidgets('related continuation preserves supported Discover context', (
    tester,
  ) async {
    final (router, controller) = await launchDeliveredJourney(
      tester,
      goal: OnboardingGoal.prepareOccasion,
      answers: const {'occasion_type': 'wedding'},
    );
    await tapText(tester, 'Explore related ideas');

    expect(router.routerDelegate.currentConfiguration.uri.path, '/discover');
    expect(controller.journey!.status, OnboardingJourneyStatus.completed);
    final discover = tester.widget<DiscoverScreen>(
      find.byType(DiscoverScreen, skipOffstage: false),
    );
    expect(discover.initialCategoryLabel, 'Full Looks');
    expect(discover.onboardingJourneyId, isNull);
  });

  testWidgets('blocked destination does not complete delivered journey', (
    tester,
  ) async {
    final (router, controller) = await launchDeliveredJourney(
      tester,
      goal: OnboardingGoal.prepareOccasion,
      blockedDestination: '/discover',
    );

    await tapText(tester, 'Explore related ideas');
    expect(router.routerDelegate.currentConfiguration.uri.path, '/home');
    expect(controller.journey?.status, OnboardingJourneyStatus.active);
    expect(LocalStorage.onboardingComplete, isFalse);
  });

  testWidgets('AI follow-up is editable and never auto-submitted', (
    tester,
  ) async {
    final (router, controller) = await launchDeliveredJourney(
      tester,
      goal: OnboardingGoal.hairGrooming,
      answers: const {'hair_subgoal': 'hairstyle', 'hair_texture': 'straight'},
    );
    await tapText(tester, 'Ask AI Stylist');

    expect(router.routerDelegate.currentConfiguration.uri.path, '/assistant');
    expect(controller.journey!.status, OnboardingJourneyStatus.completed);
    final assistant = tester.widget<AssistantScreen>(
      find.byType(AssistantScreen),
    );
    expect(assistant.initialDraft, contains('Hair subgoal: hairstyle'));
    expect(assistant.initialDraft, contains('Hair texture: straight'));
    expect(assistant.initialQuery, isNull);
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'welcome and goal screens stay scrollable on narrow mobile width',
    (tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await launch(tester);
      expect(find.byType(OnboardingV2WelcomeScreen), findsOneWidget);
      await tapText(tester, 'Get started');
      await tester.ensureVisible(find.text('Get feedback on my look'));
      expect(tester.takeException(), isNull);
    },
  );
}
