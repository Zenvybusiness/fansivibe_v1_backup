import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_context_questions.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';

void main() {
  test('all six goals have optional typed contextual questions', () {
    final expectedFirstQuestion = {
      OnboardingGoal.hairGrooming: 'hair_subgoal',
      OnboardingGoal.dressBetter: 'dress_context',
      OnboardingGoal.prepareOccasion: 'occasion_type',
      OnboardingGoal.personalStyle: 'style_direction',
      OnboardingGoal.wardrobeUse: 'wardrobe_tops',
      OnboardingGoal.lookFeedback: 'feedback_target',
    };

    for (final entry in expectedFirstQuestion.entries) {
      final questions = OnboardingContextQuestions.forGoal(entry.key, const {});
      expect(questions, isNotEmpty, reason: entry.key.id);
      expect(questions.first.id, entry.value);
      expect(questions.every((question) => question.optional), isTrue);
      expect(
        questions.every(
          (question) =>
              question.inputType == OnboardingQuestionInputType.singleChoice &&
              question.options.isNotEmpty &&
              question.existingFeatureInputContract == null,
        ),
        isTrue,
        reason: entry.key.id,
      );
    }
  });

  test('hair focus selects only relevant follow-up questions', () {
    final hairstyle = OnboardingContextQuestions.forGoal(
      OnboardingGoal.hairGrooming,
      const {'hair_subgoal': 'hairstyle'},
    );
    expect(hairstyle.map((question) => question.id), [
      'hair_subgoal',
      'hair_texture',
      'grooming_time',
    ]);

    final beard = OnboardingContextQuestions.forGoal(
      OnboardingGoal.hairGrooming,
      const {'hair_subgoal': 'beard'},
    );
    expect(beard.map((question) => question.id), [
      'hair_subgoal',
      'beard_focus',
      'grooming_time',
    ]);

    final routine = OnboardingContextQuestions.forGoal(
      OnboardingGoal.hairGrooming,
      const {'hair_subgoal': 'grooming'},
    );
    expect(routine.map((question) => question.id), [
      'hair_subgoal',
      'grooming_time',
    ]);
  });

  test('feedback concern options match outfit, appearance and fit targets', () {
    for (final (target, expectedQuestion, firstOption) in [
      ('outfit', 'feedback_outfit_concern', 'fit'),
      ('appearance', 'feedback_appearance_concern', 'styling'),
      ('fit', 'feedback_fit_concern', 'too_tight'),
    ]) {
      final questions = OnboardingContextQuestions.forGoal(
        OnboardingGoal.lookFeedback,
        {'feedback_target': target},
      );
      final concern = questions.last;
      expect(concern.id, expectedQuestion);
      expect(concern.options.first.id, firstOption);
      expect(
        questions
            .where(
              (question) =>
                  question.id.startsWith('feedback_') &&
                  question.id.endsWith('_concern'),
            )
            .length,
        1,
      );
    }
  });

  test(
    'only discrete stable preferences are eligible for checkpoint storage',
    () {
      final persistable = OnboardingContextQuestions.all
          .where(
            (question) =>
                question.dataClass ==
                OnboardingQuestionDataClass.safePreference,
          )
          .map((question) => question.id)
          .toSet();
      expect(persistable, {
        'grooming_time',
        'dress_direction',
        'dress_priority',
        'style_direction',
        'style_feeling',
        'style_use',
      });
      expect(
        OnboardingContextQuestions.all.every(
          (question) =>
              question.dataClass !=
                  OnboardingQuestionDataClass.temporaryContext ||
              !persistable.contains(question.id),
        ),
        isTrue,
      );
    },
  );
}
