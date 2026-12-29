import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';

enum OnboardingQuestionInputType { singleChoice }

enum OnboardingQuestionDataClass { temporaryContext, safePreference }

class OnboardingQuestionOption {
  const OnboardingQuestionOption(this.id, this.label);

  final String id;
  final String label;
}

class OnboardingContextQuestion {
  const OnboardingContextQuestion({
    required this.id,
    required this.goal,
    required this.subgoal,
    required this.prompt,
    required this.options,
    required this.dataClass,
    this.dependsOnQuestionId,
    this.visibleWhenAnswerIn = const {},
    this.existingFeatureInputContract,
  });

  final String id;
  final OnboardingGoal goal;
  final String subgoal;
  final String prompt;
  final List<OnboardingQuestionOption> options;
  final OnboardingQuestionInputType inputType =
      OnboardingQuestionInputType.singleChoice;
  final bool optional = true;
  final OnboardingQuestionDataClass dataClass;
  final String? dependsOnQuestionId;
  final Set<String> visibleWhenAnswerIn;

  /// No current destination accepts these answers as typed structured input.
  final String? existingFeatureInputContract;

  bool isVisible(Map<String, String> answers) =>
      dependsOnQuestionId == null ||
      visibleWhenAnswerIn.contains(answers[dependsOnQuestionId]);
}

abstract final class OnboardingContextQuestions {
  static const _preference = OnboardingQuestionDataClass.safePreference;
  static const _temporary = OnboardingQuestionDataClass.temporaryContext;

  static const all = <OnboardingContextQuestion>[
    OnboardingContextQuestion(
      id: 'hair_subgoal',
      goal: OnboardingGoal.hairGrooming,
      subgoal: 'hair_grooming',
      prompt: 'What are you looking for?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('hairstyle', 'Hairstyle'),
        OnboardingQuestionOption('beard', 'Beard style'),
        OnboardingQuestionOption('grooming', 'Grooming routine'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'hair_texture',
      goal: OnboardingGoal.hairGrooming,
      subgoal: 'hairstyle',
      prompt: 'How would you describe your hair?',
      dataClass: _temporary,
      dependsOnQuestionId: 'hair_subgoal',
      visibleWhenAnswerIn: {'hairstyle'},
      options: [
        OnboardingQuestionOption('straight', 'Straight'),
        OnboardingQuestionOption('wavy', 'Wavy'),
        OnboardingQuestionOption('curly', 'Curly'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'beard_focus',
      goal: OnboardingGoal.hairGrooming,
      subgoal: 'beard',
      prompt: 'What would you like help with?',
      dataClass: _temporary,
      dependsOnQuestionId: 'hair_subgoal',
      visibleWhenAnswerIn: {'beard'},
      options: [
        OnboardingQuestionOption('shape', 'Shape'),
        OnboardingQuestionOption('length', 'Length'),
        OnboardingQuestionOption('maintenance', 'Maintenance'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'grooming_time',
      goal: OnboardingGoal.hairGrooming,
      subgoal: 'hair_grooming',
      prompt: 'How much styling time suits you?',
      dataClass: _preference,
      dependsOnQuestionId: 'hair_subgoal',
      visibleWhenAnswerIn: {'hairstyle', 'beard', 'grooming'},
      options: [
        OnboardingQuestionOption('under_5', 'Under 5 minutes'),
        OnboardingQuestionOption('five_to_fifteen', '5–15 minutes'),
        OnboardingQuestionOption('flexible', 'Flexible'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'dress_context',
      goal: OnboardingGoal.dressBetter,
      subgoal: 'clothing',
      prompt: 'Where do you want to dress better?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('work', 'Work'),
        OnboardingQuestionOption('everyday', 'Everyday'),
        OnboardingQuestionOption('social', 'Social occasions'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'dress_direction',
      goal: OnboardingGoal.dressBetter,
      subgoal: 'clothing',
      prompt: 'What direction do you prefer?',
      dataClass: _preference,
      options: [
        OnboardingQuestionOption('minimal', 'Minimal'),
        OnboardingQuestionOption('smart_casual', 'Smart casual'),
        OnboardingQuestionOption('streetwear', 'Streetwear'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'dress_priority',
      goal: OnboardingGoal.dressBetter,
      subgoal: 'clothing',
      prompt: 'What matters most?',
      dataClass: _preference,
      options: [
        OnboardingQuestionOption('comfort', 'Comfort'),
        OnboardingQuestionOption('versatility', 'Versatility'),
        OnboardingQuestionOption('polished', 'Polished look'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'occasion_type',
      goal: OnboardingGoal.prepareOccasion,
      subgoal: 'occasion',
      prompt: 'What are you preparing for?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('interview', 'Interview'),
        OnboardingQuestionOption('date', 'Date'),
        OnboardingQuestionOption('wedding', 'Wedding'),
        OnboardingQuestionOption('workplace', 'Workplace'),
        OnboardingQuestionOption('party', 'Party'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'occasion_timeframe',
      goal: OnboardingGoal.prepareOccasion,
      subgoal: 'occasion',
      prompt: 'When is it?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('today', 'Today'),
        OnboardingQuestionOption('tomorrow', 'Tomorrow'),
        OnboardingQuestionOption('this_week', 'This week'),
        OnboardingQuestionOption('later', 'Later'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'occasion_clothing',
      goal: OnboardingGoal.prepareOccasion,
      subgoal: 'occasion',
      prompt: 'What clothing do you have?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('shirt_trousers', 'Shirt & trousers'),
        OnboardingQuestionOption('blazer_suit', 'Blazer or suit'),
        OnboardingQuestionOption('casual_essentials', 'Casual essentials'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'style_direction',
      goal: OnboardingGoal.personalStyle,
      subgoal: 'personal_style',
      prompt: 'Which style direction appeals to you?',
      dataClass: _preference,
      options: [
        OnboardingQuestionOption('minimal', 'Minimal'),
        OnboardingQuestionOption('classic', 'Classic'),
        OnboardingQuestionOption('smart_casual', 'Smart casual'),
        OnboardingQuestionOption('streetwear', 'Streetwear'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'style_feeling',
      goal: OnboardingGoal.personalStyle,
      subgoal: 'personal_style',
      prompt: 'What do you want your style to feel like?',
      dataClass: _preference,
      options: [
        OnboardingQuestionOption('relaxed', 'Relaxed'),
        OnboardingQuestionOption('polished', 'Polished'),
        OnboardingQuestionOption('expressive', 'Expressive'),
        OnboardingQuestionOption('versatile', 'Versatile'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'style_use',
      goal: OnboardingGoal.personalStyle,
      subgoal: 'personal_style',
      prompt: 'Where will you use it most?',
      dataClass: _preference,
      options: [
        OnboardingQuestionOption('everyday', 'Everyday'),
        OnboardingQuestionOption('work', 'Work'),
        OnboardingQuestionOption('social', 'Social events'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'wardrobe_tops',
      goal: OnboardingGoal.wardrobeUse,
      subgoal: 'wardrobe',
      prompt: 'What tops do you own?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('white_shirt', 'White shirt'),
        OnboardingQuestionOption('navy_shirt', 'Navy shirt'),
        OnboardingQuestionOption('grey_tshirt', 'Grey T-shirt'),
        OnboardingQuestionOption('black_polo', 'Black polo'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'wardrobe_bottoms',
      goal: OnboardingGoal.wardrobeUse,
      subgoal: 'wardrobe',
      prompt: 'What bottoms do you own?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('beige_chinos', 'Beige chinos'),
        OnboardingQuestionOption('black_jeans', 'Black jeans'),
        OnboardingQuestionOption('navy_trousers', 'Navy trousers'),
        OnboardingQuestionOption('blue_jeans', 'Blue jeans'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'wardrobe_footwear',
      goal: OnboardingGoal.wardrobeUse,
      subgoal: 'wardrobe',
      prompt: 'What footwear do you own?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('white_sneakers', 'White sneakers'),
        OnboardingQuestionOption('brown_loafers', 'Brown loafers'),
        OnboardingQuestionOption('black_shoes', 'Black shoes'),
        OnboardingQuestionOption('other', 'Other'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'feedback_target',
      goal: OnboardingGoal.lookFeedback,
      subgoal: 'look_feedback',
      prompt: 'What would you like feedback on?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('outfit', 'Complete outfit'),
        OnboardingQuestionOption('appearance', 'Hair & grooming'),
        OnboardingQuestionOption('fit', 'Clothing fit'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'feedback_context',
      goal: OnboardingGoal.lookFeedback,
      subgoal: 'look_feedback',
      prompt: 'What is the context?',
      dataClass: _temporary,
      options: [
        OnboardingQuestionOption('everyday', 'Everyday'),
        OnboardingQuestionOption('work', 'Work'),
        OnboardingQuestionOption('special_occasion', 'Special occasion'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'feedback_outfit_concern',
      goal: OnboardingGoal.lookFeedback,
      subgoal: 'outfit',
      prompt: 'What is your main concern?',
      dataClass: _temporary,
      dependsOnQuestionId: 'feedback_target',
      visibleWhenAnswerIn: {'outfit'},
      options: [
        OnboardingQuestionOption('fit', 'Fit'),
        OnboardingQuestionOption('coordination', 'Coordination'),
        OnboardingQuestionOption('appropriateness', 'Appropriateness'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'feedback_appearance_concern',
      goal: OnboardingGoal.lookFeedback,
      subgoal: 'appearance',
      prompt: 'What is your main concern?',
      dataClass: _temporary,
      dependsOnQuestionId: 'feedback_target',
      visibleWhenAnswerIn: {'appearance'},
      options: [
        OnboardingQuestionOption('styling', 'Styling'),
        OnboardingQuestionOption('grooming', 'Grooming'),
        OnboardingQuestionOption('overall', 'Overall direction'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
    OnboardingContextQuestion(
      id: 'feedback_fit_concern',
      goal: OnboardingGoal.lookFeedback,
      subgoal: 'fit',
      prompt: 'What is your main concern?',
      dataClass: _temporary,
      dependsOnQuestionId: 'feedback_target',
      visibleWhenAnswerIn: {'fit'},
      options: [
        OnboardingQuestionOption('too_tight', 'Feels too tight'),
        OnboardingQuestionOption('too_loose', 'Feels too loose'),
        OnboardingQuestionOption('proportions', 'Overall proportions'),
        OnboardingQuestionOption('unsure', 'Not sure'),
      ],
    ),
  ];

  static List<OnboardingContextQuestion> forGoal(
    OnboardingGoal goal,
    Map<String, String> answers,
  ) => [
    for (final question in all)
      if (question.goal == goal && question.isVisible(answers)) question,
  ];

  static List<OnboardingContextQuestion> forGoalIncludingHidden(
    OnboardingGoal goal,
  ) => [
    for (final question in all)
      if (question.goal == goal) question,
  ];
}
