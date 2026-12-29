import 'package:flutter/foundation.dart' show ValueNotifier;
import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  final now = DateTime.utc(2026, 12, 29, 12);

  OnboardingJourney journey({
    OnboardingGoal? goal = OnboardingGoal.hairGrooming,
    OnboardingAssistance? assistance = OnboardingAssistance.guided,
    Map<String, String> answers = const {},
  }) => OnboardingJourney(
    id: 'journey-1',
    schemaVersion: onboardingJourneySchemaVersion,
    goal: goal,
    assistance: assistance,
    currentStep: OnboardingJourneyStep.context,
    temporaryTaskContext: const {},
    answers: answers,
    skippedQuestionIdentifiers: const {},
    status: OnboardingJourneyStatus.active,
    firstValueStatus: FirstValueStatus.notDelivered,
    firstValueClassification: null,
    ownershipScope: OnboardingOwnershipScope.anonymousMemory,
    createdAt: now,
    updatedAt: now,
    expiresAt: now.add(onboardingJourneyRetention),
  );

  group('adapter safeguards', () {
    test('missing goal or assistance is blocked, not guessed', () {
      final plan = OnboardingFeatureAdapter.plan(journey(goal: null));
      expect(plan.isSupported, isFalse);
      expect(plan.target, isNull);
      expect(plan.expectedEvidence, isNull);
      expect(plan.blockedReason, isNotNull);
    });

    test('guided hair without subgoal is blocked', () {
      final plan = OnboardingFeatureAdapter.plan(
        journey(answers: const {'grooming_time': 'under_5'}),
      );
      expect(plan.target, isNull);
      expect(plan.blockedReason, contains('focus'));
    });

    test('hidden answers are ignored', () {
      final plan = OnboardingFeatureAdapter.plan(
        journey(
          answers: const {'hair_subgoal': 'beard', 'hair_texture': 'curly'},
        ),
      );
      expect(plan.target, OnboardingFeatureTarget.beardAdvisor);
      expect(plan.unsupported.containsKey('hair_texture'), isFalse);
      expect(plan.prefill.hairTexture, isNull);
    });
  });

  group('all 18 goal and assistance contract combinations', () {
    for (final goal in OnboardingGoal.values) {
      for (final assistance in OnboardingAssistance.values) {
        test('${goal.id} × ${assistance.id}', () {
          final answers =
              goal == OnboardingGoal.hairGrooming &&
                  assistance == OnboardingAssistance.guided
              ? const {'hair_subgoal': 'hairstyle'}
              : const <String, String>{};
          final plan = OnboardingFeatureAdapter.plan(
            journey(goal: goal, assistance: assistance, answers: answers),
          );
          final expectedTarget = switch (assistance) {
            OnboardingAssistance.explore => switch (goal) {
              OnboardingGoal.wardrobeUse => OnboardingFeatureTarget.wardrobe,
              OnboardingGoal.lookFeedback => OnboardingFeatureTarget.outfitScan,
              _ => OnboardingFeatureTarget.discover,
            },
            OnboardingAssistance.aiStylist => OnboardingFeatureTarget.assistant,
            OnboardingAssistance.guided => switch (goal) {
              OnboardingGoal.hairGrooming =>
                OnboardingFeatureTarget.hairstyleAdvisor,
              OnboardingGoal.dressBetter ||
              OnboardingGoal.prepareOccasion ||
              OnboardingGoal.personalStyle =>
                OnboardingFeatureTarget.outfitBuilder,
              OnboardingGoal.wardrobeUse => OnboardingFeatureTarget.wardrobe,
              OnboardingGoal.lookFeedback => OnboardingFeatureTarget.outfitScan,
            },
          };
          final expectedEvidence = switch (expectedTarget) {
            OnboardingFeatureTarget.discover =>
              FirstValueEvidence.exploreUsableContent,
            OnboardingFeatureTarget.hairstyleAdvisor ||
            OnboardingFeatureTarget.beardAdvisor ||
            OnboardingFeatureTarget.groomingAdvisor =>
              FirstValueEvidence.advisorResult,
            OnboardingFeatureTarget.outfitBuilder =>
              FirstValueEvidence.outfitRecommendation,
            OnboardingFeatureTarget.wardrobe =>
              FirstValueEvidence.wardrobeUsableContent,
            OnboardingFeatureTarget.outfitScan =>
              FirstValueEvidence.scanFeedbackResult,
            OnboardingFeatureTarget.assistant =>
              FirstValueEvidence.assistantReply,
          };

          expect(plan.isSupported, isTrue);
          expect(plan.target, expectedTarget);
          expect(plan.expectedEvidence, expectedEvidence);
          expect(plan.journeyId, 'journey-1');
        });
      }
    }
  });

  group('guided mappings', () {
    test('hairstyle maps verified texture and time only', () {
      final plan = OnboardingFeatureAdapter.plan(
        journey(
          answers: const {
            'hair_subgoal': 'hairstyle',
            'hair_texture': 'wavy',
            'grooming_time': 'five_to_fifteen',
          },
        ),
      );
      expect(plan.target, OnboardingFeatureTarget.hairstyleAdvisor);
      expect(plan.prefill.hairTexture, HairTextureOption.wavy);
      expect(plan.prefill.hairStyling, StylingPreferenceOption.moderate);
      expect(plan.expectedEvidence, FirstValueEvidence.advisorResult);
      expect(plan.unsupported, isEmpty);
    });

    test('flexible styling time stays unsupported', () {
      final plan = OnboardingFeatureAdapter.plan(
        journey(
          answers: const {
            'hair_subgoal': 'hairstyle',
            'hair_texture': 'unsure',
            'grooming_time': 'flexible',
          },
        ),
      );
      expect(plan.prefill.hairTexture, HairTextureOption.notSure);
      expect(plan.prefill.hairStyling, isNull);
      expect(plan.unsupported.keys, ['grooming_time']);
    });

    test('beard maps shape and maintenance, leaves length unsupported', () {
      final shaped = OnboardingFeatureAdapter.plan(
        journey(
          answers: const {'hair_subgoal': 'beard', 'beard_focus': 'shape'},
        ),
      );
      expect(shaped.target, OnboardingFeatureTarget.beardAdvisor);
      expect(shaped.prefill.beardGoal, BeardGoal.reshapeStyle);

      final length = OnboardingFeatureAdapter.plan(
        journey(
          answers: const {
            'hair_subgoal': 'beard',
            'beard_focus': 'length',
            'grooming_time': 'under_5',
          },
        ),
      );
      expect(length.prefill.beardGoal, isNull);
      expect(length.prefill.beardMaintenance, BeardMaintenanceTime.minimal);
      expect(length.unsupported.keys, ['beard_focus']);
    });

    test('grooming maps time without inventing a focus area', () {
      final plan = OnboardingFeatureAdapter.plan(
        journey(
          answers: const {
            'hair_subgoal': 'grooming',
            'grooming_time': 'five_to_fifteen',
          },
        ),
      );
      expect(plan.target, OnboardingFeatureTarget.groomingAdvisor);
      expect(plan.prefill.groomingTime, GroomingTimeBudget.balanced);
      expect(plan.prefill.groomingFocus, isNull);
      expect(plan.transferred['hair_subgoal'], contains('groomingAdvisor'));
      expect(plan.unsupported, isEmpty);
    });

    test('occasion maps only verified builder fields', () {
      final plan = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.prepareOccasion,
          answers: const {
            'occasion_type': 'interview',
            'occasion_timeframe': 'tomorrow',
            'occasion_clothing': 'blazer_suit',
          },
        ),
      );
      expect(plan.target, OnboardingFeatureTarget.outfitBuilder);
      expect(plan.prefill.occasion, 'interview');
      expect(plan.prefill.mood, isNull);
      expect(plan.prefill.fit, isNull);
      expect(plan.unsupported.keys.toSet(), {
        'occasion_timeframe',
        'occasion_clothing',
      });
      expect(plan.expectedEvidence, FirstValueEvidence.outfitRecommendation);
    });

    test('dress answers map only exact builder and Discover contracts', () {
      final guided = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.dressBetter,
          answers: const {
            'dress_context': 'social',
            'dress_direction': 'minimal',
            'dress_priority': 'comfort',
          },
        ),
      );
      expect(guided.prefill.occasion, isNull);
      expect(guided.prefill.mood, 'minimal');
      expect(guided.prefill.fit, 'relaxed');
      expect(guided.unsupported.keys, contains('dress_context'));

      final explore = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.dressBetter,
          assistance: OnboardingAssistance.explore,
          answers: const {
            'dress_context': 'work',
            'dress_direction': 'minimal',
            'dress_priority': 'comfort',
          },
        ),
      );
      expect(explore.target, OnboardingFeatureTarget.discover);
      expect(explore.prefill.discoverCategory, Category.outfits);
      expect(explore.prefill.discoverStyleFilter, 'minimalist');
      expect(explore.prefill.occasion, isNull);
      expect(explore.unsupported.keys.toSet(), {
        'dress_context',
        'dress_priority',
      });
    });

    test('wardrobe and scan answers are explicit unsupported context', () {
      final wardrobe = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.wardrobeUse,
          answers: const {'wardrobe_tops': 'white_shirt'},
        ),
      );
      expect(wardrobe.target, OnboardingFeatureTarget.wardrobe);
      expect(wardrobe.prefill.isEmpty, isTrue);
      expect(wardrobe.unsupported.keys, ['wardrobe_tops']);

      final scan = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.lookFeedback,
          answers: const {
            'feedback_target': 'outfit',
            'feedback_context': 'work',
          },
        ),
      );
      expect(scan.target, OnboardingFeatureTarget.outfitScan);
      expect(scan.prefill.isEmpty, isTrue);
      expect(scan.unsupported.keys.toSet(), {
        'feedback_target',
        'feedback_context',
      });
      expect(scan.expectedEvidence, FirstValueEvidence.scanFeedbackResult);
    });
  });

  group('explore and assistant', () {
    test('explore stays intent-matched across all six goals', () {
      final hair = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.hairGrooming,
          assistance: OnboardingAssistance.explore,
        ),
      );
      final wardrobe = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.wardrobeUse,
          assistance: OnboardingAssistance.explore,
        ),
      );
      final feedback = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.lookFeedback,
          assistance: OnboardingAssistance.explore,
        ),
      );

      expect(hair.target, OnboardingFeatureTarget.discover);
      expect(hair.prefill.discoverCategory, Category.grooming);
      expect(wardrobe.target, OnboardingFeatureTarget.wardrobe);
      expect(
        wardrobe.expectedEvidence,
        FirstValueEvidence.wardrobeUsableContent,
      );
      expect(feedback.target, OnboardingFeatureTarget.outfitScan);
      expect(feedback.expectedEvidence, FirstValueEvidence.scanFeedbackResult);
    });

    test('explore conditions category and style from verified values', () {
      final hair = OnboardingFeatureAdapter.plan(
        journey(
          assistance: OnboardingAssistance.explore,
          answers: const {'hair_subgoal': 'beard'},
        ),
      );
      expect(hair.prefill.discoverCategory, Category.beard);
      expect(hair.expectedEvidence, FirstValueEvidence.exploreUsableContent);

      final occasion = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.prepareOccasion,
          assistance: OnboardingAssistance.explore,
          answers: const {'occasion_type': 'wedding'},
        ),
      );
      expect(occasion.prefill.discoverCategory, Category.fullLooks);
      expect(occasion.unsupported.keys, ['occasion_type']);
    });

    test('assistant builds an editable draft with all visible answers', () {
      final plan = OnboardingFeatureAdapter.plan(
        journey(
          goal: OnboardingGoal.prepareOccasion,
          assistance: OnboardingAssistance.aiStylist,
          answers: const {
            'occasion_type': 'interview',
            'occasion_timeframe': 'today',
          },
        ),
      );
      expect(plan.target, OnboardingFeatureTarget.assistant);
      expect(plan.prefill.assistantDraft, contains('interview'));
      expect(plan.prefill.assistantDraft, contains('today'));
      expect(plan.transferred.keys.toSet(), {
        'occasion_type',
        'occasion_timeframe',
      });
      expect(plan.unsupported, isEmpty);
      expect(plan.expectedEvidence, FirstValueEvidence.assistantReply);
    });

    test('first-value rules distinguish guidance from recommendations', () {
      expect(
        OnboardingFeatureAdapter.classify(FirstValueEvidence.assistantReply),
        FirstValueClassification.generalGuidance,
      );
      expect(
        OnboardingFeatureAdapter.classify(FirstValueEvidence.assistantReply),
        FirstValueClassification.generalGuidance,
      );
      expect(
        OnboardingFeatureAdapter.classify(
          FirstValueEvidence.assistantRecommendation,
        ),
        FirstValueClassification.recommendation,
      );
      expect(
        OnboardingFeatureAdapter.classify(
          FirstValueEvidence.exploreUsableContent,
        ),
        FirstValueClassification.exploration,
      );
      expect(
        OnboardingFeatureAdapter.classify(
          FirstValueEvidence.scanFeedbackResult,
        ),
        FirstValueClassification.feedback,
      );
    });
  });

  group('ownership boundary', () {
    late ValueNotifier<int> authChanges;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      authChanges = ValueNotifier(0);
    });

    tearDown(() {
      authChanges.dispose();
      LocalStorage.resetForTest();
    });

    test('anonymous progress converts to guest ownership without loss', () {
      final controller = OnboardingJourneyController(
        clock: () => now,
        featureEnabled: () => true,
        isGuest: () => false,
        sessionToken: () => null,
        authChanges: authChanges,
      );
      addTearDown(controller.dispose);
      controller.startJourney();
      controller.advanceToGoal();
      controller.selectGoal(OnboardingGoal.dressBetter);
      controller.selectAssistance(OnboardingAssistance.guided);
      controller.updateAnswer('dress_direction', 'minimal');
      final before = controller.journey!;
      expect(before.ownershipScope, OnboardingOwnershipScope.anonymousMemory);

      expect(controller.continueAsGuest(), isTrue);

      final after = controller.journey!;
      expect(after.id, before.id);
      expect(after.answers, {'dress_direction': 'minimal'});
      expect(after.ownershipScope, OnboardingOwnershipScope.guestDevice);
      expect(after.firstValueStatus, FirstValueStatus.notDelivered);
      expect(LocalStorage.savedLocally, isTrue);
    });

    test('authenticated journey is never converted to guest', () {
      final controller = OnboardingJourneyController(
        clock: () => now,
        featureEnabled: () => true,
        isGuest: () => false,
        sessionToken: () => 'token',
        authChanges: authChanges,
      );
      addTearDown(controller.dispose);
      final started = controller.startJourney()!;
      expect(
        started.ownershipScope,
        OnboardingOwnershipScope.authenticatedMemory,
      );
      expect(controller.continueAsGuest(), isFalse);
      expect(
        controller.journey!.ownershipScope,
        OnboardingOwnershipScope.authenticatedMemory,
      );
      expect(LocalStorage.savedLocally, isFalse);
    });
  });
}
