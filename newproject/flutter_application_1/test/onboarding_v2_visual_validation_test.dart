import 'dart:convert';
import 'dart:ui' show Tristate;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_assistance_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_context_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_goal_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_result_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_welcome_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

void main() {
  final controllers = <OnboardingJourneyController>[];

  setUpAll(() async {
    final inter = FontLoader('Inter')
      ..addFont(rootBundle.load('assets/fonts/Inter-Variable.ttf'));
    await inter.load();
    final noto = FontLoader('Noto Serif')
      ..addFont(rootBundle.load('assets/fonts/NotoSerif-Variable.ttf'));
    await noto.load();
    final icons = FontLoader('MaterialIcons')
      ..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'));
    await icons.load();
  });

  tearDown(() {
    for (final controller in controllers) {
      controller.dispose();
    }
    controllers.clear();
  });

  OnboardingJourneyController journey({
    OnboardingGoal goal = OnboardingGoal.dressBetter,
    OnboardingAssistance assistance = OnboardingAssistance.guided,
    bool delivered = false,
  }) {
    final controller = OnboardingJourneyController(
      featureEnabled: () => true,
      isGuest: () => false,
      sessionToken: () => null,
    );
    controllers.add(controller);
    controller.startJourney();
    controller.advanceToGoal();
    controller.selectGoal(goal);
    controller.selectAssistance(assistance);
    if (delivered) {
      controller.recordFirstValue(FirstValueClassification.recommendation);
    }
    return controller;
  }

  Widget app(
    OnboardingJourneyController controller,
    Widget screen, {
    double textScale = 1,
  }) => MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: FansivibeTheme.lightTheme,
    home: Builder(
      builder: (context) => MediaQuery(
        data: MediaQuery.of(
          context,
        ).copyWith(textScaler: TextScaler.linear(textScale)),
        child: OnboardingJourneyScope(controller: controller, child: screen),
      ),
    ),
  );

  Widget routedResultApp(OnboardingJourneyController controller) {
    final router = GoRouter(
      initialLocation: '/result',
      routes: [
        GoRoute(
          path: '/result',
          builder: (context, state) => OnboardingJourneyScope(
            controller: controller,
            child: const OnboardingV2ResultScreen(),
          ),
        ),
      ],
    );
    addTearDown(router.dispose);
    return MaterialApp.router(
      debugShowCheckedModeBanner: false,
      theme: FansivibeTheme.lightTheme,
      routerConfig: router,
    );
  }

  OnboardingJourneyController goalScreenJourney() {
    final controller = OnboardingJourneyController(
      featureEnabled: () => true,
      isGuest: () => false,
      sessionToken: () => null,
    );
    controllers.add(controller);
    controller.startJourney();
    controller.advanceToGoal();
    return controller;
  }

  Future<void> sizeTo(WidgetTester tester, Size size) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
  }

  testWidgets('captures named Flutter onboarding screen references', (
    tester,
  ) async {
    await sizeTo(tester, const Size(390, 844));
    final bundledHero = await tester.runAsync(
      () => rootBundle.load('assets/images/onboarding/welcome_hero.jpg'),
    );
    expect(bundledHero?.lengthInBytes, greaterThan(0));

    await tester.pumpWidget(app(journey(), const OnboardingV2WelcomeScreen()));
    await tester.pumpAndSettle();
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 100)),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull, reason: 'Welcome asset loading');
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-welcome-390x844.png'),
    );

    await tester.pumpWidget(
      app(goalScreenJourney(), const OnboardingV2GoalScreen()),
    );
    await tester.pumpAndSettle();
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 100)),
    );
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-goals-390x844.png'),
    );

    await tester.pumpWidget(
      app(journey(), const OnboardingV2AssistanceScreen()),
    );
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-assistance-390x844.png'),
    );

    await tester.pumpWidget(app(journey(), const OnboardingV2ContextScreen()));
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-context-method-390x844.png'),
    );
    await tester.tap(find.text('Answer a few questions'));
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-context-question-390x844.png'),
    );

    await tester.pumpWidget(
      app(
        journey(goal: OnboardingGoal.prepareOccasion),
        OnboardingV2ContextScreen(
          key: const ValueKey('photo-context-screen'),
          pickImage: () async => XFile.fromData(
            base64Decode(
              'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
            ),
            name: 'optional.png',
            mimeType: 'image/png',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Add a photo'));
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-photo-local-only-390x844.png'),
    );

    await tester.pumpWidget(
      routedResultApp(journey(goal: OnboardingGoal.prepareOccasion)),
    );
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-auth-required-390x844.png'),
    );

    await tester.pumpWidget(
      routedResultApp(
        journey(goal: OnboardingGoal.prepareOccasion, delivered: true),
      ),
    );
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('goldens/onb11-continuation-390x844.png'),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'all onboarding layouts scroll at requested widths and large text',
    (tester) async {
      for (final size in const [
        Size(320, 568),
        Size(360, 800),
        Size(390, 844),
        Size(430, 932),
      ]) {
        await sizeTo(tester, size);
        final controller = journey();
        await tester.pumpWidget(
          app(controller, const OnboardingV2WelcomeScreen()),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Get started'));
        expect(tester.takeException(), isNull, reason: 'Welcome at $size');

        await tester.pumpWidget(
          app(controller, const OnboardingV2GoalScreen()),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Get feedback on my look'));
        expect(tester.takeException(), isNull, reason: 'Goals at $size');

        await tester.pumpWidget(
          app(controller, const OnboardingV2AssistanceScreen()),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Talk to my AI Stylist'));
        expect(tester.takeException(), isNull, reason: 'Assistance at $size');

        await tester.pumpWidget(
          app(controller, const OnboardingV2ContextScreen()),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Continue generally'));
        expect(tester.takeException(), isNull, reason: 'Context at $size');

        await tester.pumpWidget(
          app(controller, const OnboardingV2GoalScreen(), textScale: 1.6),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('I’m just exploring'));
        expect(tester.takeException(), isNull, reason: 'Large text at $size');
      }
    },
  );

  testWidgets('goal selection and progress expose accessible semantics', (
    tester,
  ) async {
    await sizeTo(tester, const Size(390, 844));
    final handle = tester.ensureSemantics();
    final controller = goalScreenJourney();
    await tester.pumpWidget(app(controller, const OnboardingV2GoalScreen()));
    await tester.pumpAndSettle();

    final goal = tester.getSemantics(
      find.bySemanticsLabel(RegExp('Dress better')),
    );
    expect(goal.flagsCollection.isButton, isTrue);
    expect(goal.flagsCollection.isSelected, Tristate.isFalse);
    controller.selectGoal(OnboardingGoal.dressBetter);
    await tester.pump();
    expect(
      tester
          .getSemantics(find.bySemanticsLabel(RegExp('Dress better')))
          .flagsCollection
          .isSelected,
      Tristate.isTrue,
    );

    await tester.pumpWidget(
      app(controller, const OnboardingV2AssistanceScreen()),
    );
    await tester.pumpAndSettle();
    expect(
      tester.getSemantics(find.bySemanticsLabel('Onboarding progress')).value,
      '40 percent',
    );
    expect(
      tester
          .getSemantics(find.bySemanticsLabel('Back'))
          .flagsCollection
          .isButton,
      isTrue,
    );
    expect(tester.takeException(), isNull);
    handle.dispose();
  });
}
