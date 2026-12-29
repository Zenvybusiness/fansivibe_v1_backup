import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

void main() {
  late DateTime now;
  late bool enabled;
  late bool guest;
  late String? token;
  late ValueNotifier<int> authChanges;
  late final controllers = <OnboardingJourneyController>[];

  OnboardingJourneyController makeController() {
    final controller = OnboardingJourneyController(
      clock: () => now,
      featureEnabled: () => enabled,
      isGuest: () => guest,
      sessionToken: () => token,
      authChanges: authChanges,
    );
    controllers.add(controller);
    return controller;
  }

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    now = DateTime.utc(2026, 12, 29, 12);
    enabled = true;
    guest = true;
    token = null;
    authChanges = ValueNotifier(0);
  });

  tearDown(() {
    for (final controller in controllers) {
      controller.dispose();
    }
    controllers.clear();
    authChanges.dispose();
    LocalStorage.resetForTest();
  });

  group('stable identifiers', () {
    test('goal and assistance ids remain independent of labels', () {
      expect(OnboardingGoal.values.map((goal) => goal.id), [
        'hair_grooming',
        'dress_better',
        'prepare_occasion',
        'personal_style',
        'wardrobe_use',
        'look_feedback',
      ]);
      expect(
        OnboardingGoal.values.every(
          (goal) => OnboardingGoal.fromId(goal.id) == goal,
        ),
        isTrue,
      );
      expect(OnboardingAssistance.values.map((option) => option.id), [
        'explore',
        'guided',
        'ai_stylist',
      ]);
      expect(
        OnboardingAssistance.values.every(
          (option) => OnboardingAssistance.fromId(option.id) == option,
        ),
        isTrue,
      );
    });
  });

  group('journey state', () {
    test('initializes only when the development feature gate is enabled', () {
      enabled = false;
      expect(makeController().startJourney(), isNull);
      enabled = true;
      final controller = makeController();
      final journey = controller.startJourney()!;
      expect(journey.schemaVersion, onboardingJourneySchemaVersion);
      expect(journey.currentStep, OnboardingJourneyStep.welcome);
      expect(journey.status, OnboardingJourneyStatus.active);
      expect(journey.firstValueStatus, FirstValueStatus.notDelivered);
      expect(journey.ownershipScope, OnboardingOwnershipScope.guestDevice);
      expect(
        journey.expiresAt.difference(journey.createdAt),
        onboardingJourneyRetention,
      );
      expect(controller.advanceToGoal(), isTrue);
      expect(controller.journey!.currentStep, OnboardingJourneyStep.goal);
    });

    test(
      'anonymous context becomes restorable only after explicit guest choice',
      () {
        guest = false;
        final controller = makeController();
        expect(
          controller.startJourney()!.ownershipScope,
          OnboardingOwnershipScope.anonymousMemory,
        );
        expect(LocalStorage.onboardingJourneyCheckpoint, isNull);

        expect(controller.continueAsGuest(), isTrue);
        expect(
          controller.journey!.ownershipScope,
          OnboardingOwnershipScope.guestDevice,
        );
        expect(LocalStorage.savedLocally, isTrue);
        expect(LocalStorage.onboardingJourneyCheckpoint, isNotNull);
      },
    );

    test('authenticated journey cannot be converted to guest', () {
      guest = false;
      token = 'account-a';
      final controller = makeController();
      controller.startJourney();

      expect(controller.continueAsGuest(), isFalse);
      expect(LocalStorage.savedLocally, isFalse);
      expect(
        controller.journey!.ownershipScope,
        OnboardingOwnershipScope.authenticatedMemory,
      );
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
    });

    test('supports valid transitions, optional answers, skip and backward', () {
      final controller = makeController();
      controller.startJourney();
      expect(controller.advanceToGoal(), isTrue);
      expect(
        controller.selectAssistance(OnboardingAssistance.explore),
        isFalse,
      );
      expect(controller.selectGoal(OnboardingGoal.prepareOccasion), isTrue);
      expect(controller.selectAssistance(OnboardingAssistance.guided), isTrue);
      expect(controller.journey!.currentStep, OnboardingJourneyStep.context);
      controller.updateAnswer('occasion_type', 'wedding');
      controller.updateAnswer('timeframe', 'this_week');
      expect(controller.journey!.answers['occasion_type'], 'wedding');
      controller.skipQuestion('timeframe');
      expect(controller.journey!.answers.containsKey('timeframe'), isFalse);
      expect(controller.journey!.skippedQuestionIdentifiers, {'timeframe'});
      controller.updateAnswer('timeframe', 'today');
      expect(controller.journey!.skippedQuestionIdentifiers, isEmpty);
      expect(controller.navigateBackward(), isTrue);
      expect(controller.journey!.currentStep, OnboardingJourneyStep.assistance);
      expect(controller.navigateBackward(), isTrue);
      expect(controller.journey!.currentStep, OnboardingJourneyStep.goal);
      expect(controller.navigateBackward(), isTrue);
      expect(controller.journey!.currentStep, OnboardingJourneyStep.welcome);
      expect(controller.navigateBackward(), isFalse);
    });

    test('changing goal clears assistance and task-specific answers', () {
      final controller = makeController();
      controller.startJourney();
      controller.advanceToGoal();
      controller.selectGoal(OnboardingGoal.prepareOccasion);
      controller.selectAssistance(OnboardingAssistance.guided);
      controller.updateTaskContext('occasion_type', 'wedding');
      controller.updateAnswer('occasion_type', 'wedding');
      controller.skipQuestion('timeframe');

      controller.changeGoal(OnboardingGoal.hairGrooming);

      expect(controller.journey!.goal, OnboardingGoal.hairGrooming);
      expect(controller.journey!.assistance, isNull);
      expect(controller.journey!.temporaryTaskContext, isEmpty);
      expect(controller.journey!.answers, isEmpty);
      expect(controller.journey!.skippedQuestionIdentifiers, isEmpty);
    });

    test('questions alone cannot complete a journey or imply first value', () {
      final controller = makeController();
      controller.startJourney();
      controller.selectGoal(OnboardingGoal.dressBetter);
      controller.selectAssistance(OnboardingAssistance.explore);
      controller.skipQuestion('optional_prompt');
      expect(controller.completeJourney(), isFalse);
      expect(controller.journey!.status, OnboardingJourneyStatus.active);
      expect(
        controller.journey!.firstValueStatus,
        FirstValueStatus.notDelivered,
      );
      expect(controller.journey!.firstValueClassification, isNull);
    });

    test(
      'records first value separately and does not restore result state',
      () {
        final controller = makeController();
        controller.startJourney();
        expect(
          controller.recordFirstValue(FirstValueClassification.insight),
          isTrue,
        );
        expect(
          controller.journey!.firstValueStatus,
          FirstValueStatus.delivered,
        );
        expect(
          controller.journey!.firstValueClassification,
          FirstValueClassification.insight,
        );
        expect(controller.journey!.currentStep, OnboardingJourneyStep.result);
        expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
      },
    );

    test('skip and abandon are terminal and clear saved context', () {
      final skipped = makeController();
      skipped.startJourney();
      expect(skipped.skipJourney(), isTrue);
      expect(skipped.journey!.status, OnboardingJourneyStatus.skipped);
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);

      final abandoned = makeController();
      abandoned.startJourney();
      expect(abandoned.abandonJourney(), isTrue);
      expect(abandoned.journey!.status, OnboardingJourneyStatus.abandoned);
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
    });

    test('completion requires delivered value and remains idempotent', () {
      final controller = makeController();
      controller.startJourney();
      controller.advanceToGoal();
      controller.selectGoal(OnboardingGoal.dressBetter);
      controller.selectAssistance(OnboardingAssistance.guided);

      expect(controller.completeJourney(), isFalse);
      expect(controller.journey!.status, OnboardingJourneyStatus.active);
      expect(
        controller.recordFirstValue(FirstValueClassification.recommendation),
        isTrue,
      );
      expect(controller.journey!.firstValueStatus, FirstValueStatus.delivered);
      expect(controller.completeJourney(), isTrue);
      expect(controller.journey!.status, OnboardingJourneyStatus.completed);
      expect(controller.journey!.firstValueStatus, FirstValueStatus.delivered);
      expect(LocalStorage.onboardingComplete, isTrue);
      expect(controller.completeJourney(), isFalse);
      expect(
        controller.recordFirstValue(FirstValueClassification.action),
        isFalse,
      );
    });

    test('skip is not first value and cannot be completed as continuation', () {
      final controller = makeController();
      controller.startJourney();
      expect(controller.skipJourney(), isTrue);
      expect(controller.journey!.status, OnboardingJourneyStatus.skipped);
      expect(
        controller.journey!.firstValueStatus,
        FirstValueStatus.notDelivered,
      );
      expect(controller.completeJourney(), isFalse);
      expect(LocalStorage.onboardingComplete, isFalse);
    });
  });

  group('safe guest restoration', () {
    test('restores allowlisted progress across controller recreation', () {
      final original = makeController();
      original.startJourney();
      original.advanceToGoal();
      original.selectGoal(OnboardingGoal.wardrobeUse);
      original.selectAssistance(OnboardingAssistance.aiStylist);
      original.updateAnswer('wardrobe_focus', 'reuse_existing');
      original.skipQuestion('timeframe');
      final checkpoint = LocalStorage.onboardingJourneyCheckpoint!;

      final restored = makeController();
      expect(restored.restoreGuestJourney(), isTrue);
      expect(restored.journey!.id, original.journey!.id);
      expect(restored.journey!.goal, OnboardingGoal.wardrobeUse);
      expect(restored.journey!.assistance, OnboardingAssistance.aiStylist);
      expect(restored.journey!.answers, {'wardrobe_focus': 'reuse_existing'});
      expect(restored.journey!.skippedQuestionIdentifiers, {'timeframe'});
      expect(checkpoint, contains('wardrobe_focus'));
    });

    test('context checkpoints keep only approved preference selections', () {
      final controller = makeController();
      controller.startJourney();
      controller.advanceToGoal();
      controller.selectGoal(OnboardingGoal.personalStyle);
      controller.selectAssistance(OnboardingAssistance.guided);
      controller.updateAnswer('personalization_mode', 'manual');
      controller.updateAnswer('style_direction', 'classic');
      controller.updateAnswer('hair_texture', 'curly');
      controller.updateAnswer('wardrobe_tops', 'white_shirt');

      final raw = LocalStorage.onboardingJourneyCheckpoint!;
      expect(raw, contains('personalization_mode'));
      expect(raw, contains('style_direction'));
      expect(raw, contains('classic'));
      expect(raw, isNot(contains('hair_texture')));
      expect(raw, isNot(contains('wardrobe_tops')));

      final restored = makeController();
      expect(restored.restoreGuestJourney(), isTrue);
      expect(restored.journey?.currentStep, OnboardingJourneyStep.context);
      expect(restored.journey?.answers, {
        'personalization_mode': 'manual',
        'style_direction': 'classic',
      });
    });

    test(
      'never serializes free text, images, observations or unknown selections',
      () {
        final controller = makeController();
        controller.startJourney();
        controller.updateAnswer('wardrobe_focus', 'reuse_existing');
        controller.updateAnswer('free_text', 'my private response');
        controller.updateAnswer('face_shape', 'oval');
        controller.updateTaskContext('photo_bytes', 'AAECAwQ=');
        controller.updateTaskContext('analysis_result', 'private result');
        final raw = LocalStorage.onboardingJourneyCheckpoint!;

        expect(raw, contains('reuse_existing'));
        expect(raw, isNot(contains('my private response')));
        expect(raw, isNot(contains('face_shape')));
        expect(raw, isNot(contains('AAECAwQ=')));
        expect(raw, isNot(contains('private result')));
        expect(jsonDecode(raw), isA<Map<String, dynamic>>());
        expect((jsonDecode(raw) as Map<String, dynamic>).keys.toSet(), {
          'schemaVersion',
          'id',
          'goal',
          'assistance',
          'currentStep',
          'temporaryTaskContext',
          'answers',
          'skippedQuestionIdentifiers',
          'status',
          'ownershipScope',
          'createdAt',
          'updatedAt',
          'expiresAt',
        });
      },
    );

    test(
      'rejects malformed data, unknown fields and unknown schema versions',
      () {
        final controller = makeController();
        controller.startJourney();
        final valid = Map<String, dynamic>.from(
          controller.journey!.toRestorationJson(),
        );

        for (final raw in [
          '{broken',
          jsonEncode({...valid, 'unexpected': true}),
          jsonEncode({...valid, 'schemaVersion': 99}),
          jsonEncode({...valid, 'goal': 'unknown_goal'}),
          jsonEncode({
            ...valid,
            'answers': {'wardrobe_focus': 'free text'},
          }),
          jsonEncode({...valid, 'currentStep': 'context'}),
          jsonEncode({...valid, 'currentStep': 'result'}),
        ]) {
          LocalStorage.onboardingJourneyCheckpoint = raw;
          expect(makeController().restoreGuestJourney(), isFalse);
          expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
        }
      },
    );

    test('expires exactly at 24 hours from creation', () {
      final original = makeController();
      original.startJourney();
      now = now.add(const Duration(hours: 24));

      final restored = makeController();
      expect(restored.restoreGuestJourney(), isFalse);
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
      expect(original.expireJourney(), isTrue);
      expect(original.journey!.status, OnboardingJourneyStatus.expired);
    });

    test('disabled feature does not start or restore a journey', () {
      final original = makeController();
      original.startJourney();
      final saved = LocalStorage.onboardingJourneyCheckpoint;
      enabled = false;
      final disabled = makeController();
      expect(disabled.startJourney(), isNull);
      expect(disabled.restoreGuestJourney(), isFalse);
      expect(LocalStorage.onboardingJourneyCheckpoint, saved);
      expect(original.advanceToGoal(), isFalse);
    });

    test('authenticated or anonymous journeys stay in memory', () {
      guest = false;
      token = 'account-a';
      final controller = makeController();
      expect(
        controller.startJourney()!.ownershipScope,
        OnboardingOwnershipScope.authenticatedMemory,
      );
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);

      token = null;
      expect(
        makeController().startJourney()!.ownershipScope,
        OnboardingOwnershipScope.anonymousMemory,
      );
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
    });

    test(
      'guest conversion, account switch, logout and session expiry invalidate context',
      () {
        final controller = makeController();
        controller.startJourney();
        expect(LocalStorage.onboardingJourneyCheckpoint, isNotNull);

        token = 'account-a';
        guest = false;
        authChanges.value++;
        expect(controller.journey, isNull);
        expect(LocalStorage.onboardingJourneyCheckpoint, isNull);

        controller.startJourney();
        token = 'account-b';
        authChanges.value++;
        expect(controller.journey, isNull);

        controller.startJourney();
        token = null;
        authChanges.value++;
        expect(controller.journey, isNull);
      },
    );

    test('clear context removes memory and persisted checkpoint', () {
      final controller = makeController();
      controller.startJourney();
      controller.clearContext();
      expect(controller.journey, isNull);
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
    });

    test('non-string checkpoint storage is discarded safely', () async {
      SharedPreferences.setMockInitialValues({
        'onboarding_v2_journey_v1': {'unexpected': 'shape'},
      });
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
      expect(LocalStorage.onboardingJourneyCheckpoint, isNull);
    });
  });
}
