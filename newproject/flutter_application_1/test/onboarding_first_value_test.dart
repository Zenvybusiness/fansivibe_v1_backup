import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_result_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

void main() {
  late ValueNotifier<int> authChanges;
  late OnboardingJourneyController controller;
  String? token;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    authChanges = ValueNotifier(0);
    token = null;
    controller = OnboardingJourneyController(
      clock: () => DateTime.utc(2026, 12, 29, 12),
      featureEnabled: () => true,
      isGuest: () => false,
      sessionToken: () => token,
      authChanges: authChanges,
    );
  });

  tearDown(() {
    OnboardingFirstValueReporter.clear();
    controller.dispose();
    authChanges.dispose();
    LocalStorage.resetForTest();
  });

  void prepare(OnboardingGoal goal, OnboardingAssistance assistance) {
    controller.startJourney();
    controller.advanceToGoal();
    controller.selectGoal(goal);
    controller.selectAssistance(assistance);
  }

  group('first-value reporter', () {
    test('requires an active planned journey before arming', () {
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.exploreUsableContent,
          journeyId: null,
        ),
        isFalse,
      );
      controller.startJourney();
      OnboardingFirstValueReporter.arm(controller);
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.exploreUsableContent,
          journeyId: null,
        ),
        isFalse,
      );
    });

    test('records matching journey evidence once with classification', () {
      prepare(OnboardingGoal.dressBetter, OnboardingAssistance.aiStylist);
      OnboardingFirstValueReporter.arm(controller);
      final journeyId = controller.journey!.id;

      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.assistantReply,
          journeyId: 'another-journey',
        ),
        isFalse,
      );
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.assistantReply,
          journeyId: journeyId,
        ),
        isTrue,
      );
      expect(controller.journey!.firstValueStatus, FirstValueStatus.delivered);
      expect(
        controller.journey!.firstValueClassification,
        FirstValueClassification.generalGuidance,
      );
      expect(controller.canShowResult, isTrue);
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.exploreUsableContent,
          journeyId: journeyId,
        ),
        isFalse,
      );
    });

    test('requires an exact journey id and planned evidence', () {
      prepare(OnboardingGoal.dressBetter, OnboardingAssistance.aiStylist);
      OnboardingFirstValueReporter.arm(controller);
      final id = controller.journey!.id;
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.assistantReply,
          journeyId: null,
        ),
        isFalse,
      );
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.exploreUsableContent,
          journeyId: id,
        ),
        isFalse,
      );
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.assistantReply,
          journeyId: 'stale',
        ),
        isFalse,
      );
      expect(
        controller.journey!.firstValueStatus,
        FirstValueStatus.notDelivered,
      );
    });

    test('accepts structured assistant recommendation evidence only', () {
      prepare(OnboardingGoal.lookFeedback, OnboardingAssistance.aiStylist);
      OnboardingFirstValueReporter.arm(controller);
      final id = controller.journey!.id;
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.assistantRecommendation,
          journeyId: id,
        ),
        isTrue,
      );
      expect(
        controller.journey!.firstValueClassification,
        FirstValueClassification.recommendation,
      );
    });

    test('clears binding when ownership changes', () {
      prepare(OnboardingGoal.lookFeedback, OnboardingAssistance.guided);
      OnboardingFirstValueReporter.arm(controller);
      final id = controller.journey!.id;
      token = 'account-two';
      authChanges.value++;
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.scanFeedbackResult,
          journeyId: id,
        ),
        isFalse,
      );
      expect(controller.journey, isNull);
    });

    test(
      'skip and completion clear reporter and reject delayed duplicates',
      () {
        prepare(OnboardingGoal.dressBetter, OnboardingAssistance.aiStylist);
        OnboardingFirstValueReporter.arm(controller);
        final id = controller.journey!.id;

        expect(controller.skipJourney(), isTrue);
        expect(OnboardingFirstValueReporter.matches(id), isFalse);
        expect(
          OnboardingFirstValueReporter.report(
            FirstValueEvidence.assistantReply,
            journeyId: id,
          ),
          isFalse,
        );

        prepare(OnboardingGoal.dressBetter, OnboardingAssistance.aiStylist);
        OnboardingFirstValueReporter.arm(controller);
        final nextId = controller.journey!.id;
        expect(
          OnboardingFirstValueReporter.report(
            FirstValueEvidence.assistantReply,
            journeyId: nextId,
          ),
          isTrue,
        );
        expect(OnboardingFirstValueReporter.matches(nextId), isFalse);
        expect(
          OnboardingFirstValueReporter.report(
            FirstValueEvidence.assistantReply,
            journeyId: nextId,
          ),
          isFalse,
        );
        expect(controller.completeJourney(), isTrue);
        expect(controller.completeJourney(), isFalse);
        expect(OnboardingFirstValueReporter.matches(nextId), isFalse);
      },
    );

    test('ordinary report without an armed journey cannot count', () {
      expect(
        OnboardingFirstValueReporter.report(
          FirstValueEvidence.exploreUsableContent,
          journeyId: 'anything',
        ),
        isFalse,
      );
    });
  });

  testWidgets('builder prefill keeps only exact supported option ids', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: BuildOutfitScreen(
          initialOccasion: 'interview',
          initialMood: 'minimal',
          initialFit: 'relaxed',
        ),
      ),
    );
    await tester.pump();
    expect(find.text('Interview'), findsWidgets);
    expect(find.text('Minimal'), findsWidgets);
    expect(find.text('Relaxed'), findsWidgets);
    expect(tester.takeException(), isNull);
  });

  testWidgets('builder result is auth-gated for anonymous guests', (
    tester,
  ) async {
    prepare(OnboardingGoal.prepareOccasion, OnboardingAssistance.guided);
    controller.updateAnswer('occasion_type', 'interview');

    await tester.pumpWidget(
      MaterialApp(
        home: OnboardingJourneyScope(
          controller: controller,
          child: const OnboardingV2ResultScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Sign in to generate outfits'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
    expect(find.text('Open Outfit Builder'), findsNothing);
    expect(controller.journey!.firstValueStatus, FirstValueStatus.notDelivered);
  });

  testWidgets('covered route cannot report a delayed first-value result', (
    tester,
  ) async {
    prepare(OnboardingGoal.dressBetter, OnboardingAssistance.explore);
    OnboardingFirstValueReporter.arm(controller);
    final id = controller.journey!.id;
    late BuildContext sourceContext;
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) {
            sourceContext = context;
            return const Scaffold(body: Text('source route'));
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    showDialog<void>(
      context: sourceContext,
      builder: (_) => const AlertDialog(content: Text('other route')),
    );
    await tester.pumpAndSettle();

    expect(
      OnboardingFirstValueReporter.reportFromCurrentRoute(
        sourceContext,
        FirstValueEvidence.exploreUsableContent,
        journeyId: id,
      ),
      isFalse,
    );
    expect(controller.journey!.firstValueStatus, FirstValueStatus.notDelivered);
  });
}
