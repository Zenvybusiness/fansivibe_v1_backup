import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_context_questions.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';

/// Existing feature surfaces that can receive an onboarding handoff.
enum OnboardingFeatureTarget {
  discover,
  hairstyleAdvisor,
  beardAdvisor,
  groomingAdvisor,
  outfitBuilder,
  wardrobe,
  outfitScan,
  assistant,
}

/// Rendered outcomes that are allowed to count as delivered first value.
enum FirstValueEvidence {
  exploreUsableContent,
  advisorResult,
  wardrobeUsableContent,
  outfitRecommendation,
  scanFeedbackResult,
  assistantReply,
  assistantRecommendation,
}

/// Verified, typed inputs accepted by existing feature contracts.
///
/// Only fields relevant to [OnboardingFeaturePlan.target] are populated.
/// Unsupported questionnaire answers stay in the journey context and are
/// reported in [OnboardingFeaturePlan.unsupported] instead of being coerced.
class OnboardingFeaturePrefill {
  const OnboardingFeaturePrefill({
    this.discoverCategory,
    this.discoverStyleFilter,
    this.occasion,
    this.mood,
    this.fit,
    this.hairTexture,
    this.hairStyling,
    this.beardGoal,
    this.beardMaintenance,
    this.groomingFocus,
    this.groomingTime,
    this.assistantDraft,
  });

  final Category? discoverCategory;
  final String? discoverStyleFilter;
  final String? occasion;
  final String? mood;
  final String? fit;
  final HairTextureOption? hairTexture;
  final StylingPreferenceOption? hairStyling;
  final BeardGoal? beardGoal;
  final BeardMaintenanceTime? beardMaintenance;
  final GroomingFocusArea? groomingFocus;
  final GroomingTimeBudget? groomingTime;
  final String? assistantDraft;

  bool get isEmpty =>
      discoverCategory == null &&
      discoverStyleFilter == null &&
      occasion == null &&
      mood == null &&
      fit == null &&
      hairTexture == null &&
      hairStyling == null &&
      beardGoal == null &&
      beardMaintenance == null &&
      groomingFocus == null &&
      groomingTime == null &&
      assistantDraft == null;
}

class OnboardingFeaturePlan {
  const OnboardingFeaturePlan({
    required this.journeyId,
    required this.assistance,
    required this.target,
    required this.prefill,
    required this.transferred,
    required this.unsupported,
    required this.expectedEvidence,
    this.blockedReason,
  });

  final String journeyId;
  final OnboardingAssistance assistance;
  final OnboardingFeatureTarget? target;
  final OnboardingFeaturePrefill prefill;

  /// Verified mappings as `questionId: answer -> contract field`.
  final Map<String, String> transferred;

  /// Questionnaire inputs that no receiving contract accepts unchanged.
  final Map<String, String> unsupported;
  final FirstValueEvidence? expectedEvidence;
  final String? blockedReason;

  bool get isSupported => target != null && blockedReason == null;
}

/// Typed, source-backed adapter for ONB-08A.
abstract final class OnboardingFeatureAdapter {
  static const _targetByGoal = {
    OnboardingGoal.dressBetter: OnboardingFeatureTarget.outfitBuilder,
    OnboardingGoal.prepareOccasion: OnboardingFeatureTarget.outfitBuilder,
    OnboardingGoal.personalStyle: OnboardingFeatureTarget.outfitBuilder,
    OnboardingGoal.wardrobeUse: OnboardingFeatureTarget.wardrobe,
    OnboardingGoal.lookFeedback: OnboardingFeatureTarget.outfitScan,
  };

  static OnboardingFeaturePlan plan(
    OnboardingJourney journey, {
    OnboardingAssistance? assistanceOverride,
  }) {
    final goal = journey.goal;
    final assistance = assistanceOverride ?? journey.assistance;
    if (goal == null || assistance == null) {
      return OnboardingFeaturePlan(
        journeyId: journey.id,
        assistance: assistance ?? OnboardingAssistance.explore,
        target: null,
        prefill: const OnboardingFeaturePrefill(),
        transferred: const {},
        unsupported: const {},
        expectedEvidence: null,
        blockedReason: 'Choose a goal and assistance option first.',
      );
    }

    final answers = _visibleAnswers(goal, journey.answers);
    final out = _Builder(goal, answers);
    final target = switch (assistance) {
      OnboardingAssistance.explore => switch (goal) {
        OnboardingGoal.wardrobeUse => OnboardingFeatureTarget.wardrobe,
        OnboardingGoal.lookFeedback => OnboardingFeatureTarget.outfitScan,
        _ => OnboardingFeatureTarget.discover,
      },
      OnboardingAssistance.aiStylist => OnboardingFeatureTarget.assistant,
      OnboardingAssistance.guided => _guidedTarget(goal, answers),
    };

    if (target == OnboardingFeatureTarget.discover) {
      _mapExplore(goal, answers, out);
    } else if (assistance == OnboardingAssistance.aiStylist) {
      _mapAssistant(goal, out);
    } else if (target != null) {
      _mapGuided(goal, target, answers, out);
    }

    for (final question in OnboardingContextQuestions.forGoal(goal, answers)) {
      if (answers.containsKey(question.id) &&
          !out.transferred.containsKey(question.id) &&
          !out.unsupported.containsKey(question.id)) {
        out.unsupported[question.id] =
            '${answers[question.id]} is not accepted by ${target?.name ?? 'any'} contract.';
      }
    }

    final blockedReason =
        assistance == OnboardingAssistance.guided &&
            goal == OnboardingGoal.hairGrooming &&
            target == null
        ? 'Choose a hair, beard or grooming focus before opening a guided flow.'
        : null;
    return OnboardingFeaturePlan(
      journeyId: journey.id,
      assistance: assistance,
      target: target,
      prefill: out.build(),
      transferred: Map.unmodifiable(out.transferred),
      unsupported: Map.unmodifiable(out.unsupported),
      expectedEvidence: target == null ? null : _evidenceFor(target, goal),
      blockedReason: blockedReason,
    );
  }

  /// Classifies a rendered outcome. Loading, error, empty and screen-open
  /// states have no evidence entry and therefore cannot reach this method.
  static FirstValueClassification classify(
    FirstValueEvidence evidence,
  ) => switch (evidence) {
    FirstValueEvidence.exploreUsableContent =>
      FirstValueClassification.exploration,
    FirstValueEvidence.advisorResult => FirstValueClassification.recommendation,
    FirstValueEvidence.wardrobeUsableContent =>
      FirstValueClassification.insight,
    FirstValueEvidence.outfitRecommendation =>
      FirstValueClassification.recommendation,
    FirstValueEvidence.scanFeedbackResult => FirstValueClassification.feedback,
    FirstValueEvidence.assistantReply =>
      FirstValueClassification.generalGuidance,
    FirstValueEvidence.assistantRecommendation =>
      FirstValueClassification.recommendation,
  };

  static Map<String, String> _visibleAnswers(
    OnboardingGoal goal,
    Map<String, String> answers,
  ) {
    final visible = OnboardingContextQuestions.forGoal(
      goal,
      answers,
    ).map((question) => question.id).toSet();
    return {
      for (final entry in answers.entries)
        if (visible.contains(entry.key)) entry.key: entry.value,
    };
  }

  static OnboardingFeatureTarget? _guidedTarget(
    OnboardingGoal goal,
    Map<String, String> answers,
  ) {
    if (goal != OnboardingGoal.hairGrooming) return _targetByGoal[goal];
    return switch (answers['hair_subgoal']) {
      'hairstyle' => OnboardingFeatureTarget.hairstyleAdvisor,
      'beard' => OnboardingFeatureTarget.beardAdvisor,
      'grooming' => OnboardingFeatureTarget.groomingAdvisor,
      _ => null,
    };
  }

  static FirstValueEvidence _evidenceFor(
    OnboardingFeatureTarget target,
    OnboardingGoal goal,
  ) => switch (target) {
    OnboardingFeatureTarget.discover => FirstValueEvidence.exploreUsableContent,
    OnboardingFeatureTarget.hairstyleAdvisor ||
    OnboardingFeatureTarget.beardAdvisor ||
    OnboardingFeatureTarget.groomingAdvisor => FirstValueEvidence.advisorResult,
    OnboardingFeatureTarget.wardrobe =>
      FirstValueEvidence.wardrobeUsableContent,
    OnboardingFeatureTarget.outfitBuilder =>
      FirstValueEvidence.outfitRecommendation,
    OnboardingFeatureTarget.outfitScan => FirstValueEvidence.scanFeedbackResult,
    OnboardingFeatureTarget.assistant => FirstValueEvidence.assistantReply,
  };

  static void _mapExplore(
    OnboardingGoal goal,
    Map<String, String> answers,
    _Builder out,
  ) {
    out.discoverCategory = switch (goal) {
      OnboardingGoal.hairGrooming => switch (answers['hair_subgoal']) {
        'hairstyle' => Category.hair,
        'beard' => Category.beard,
        'grooming' => Category.grooming,
        _ => Category.grooming,
      },
      OnboardingGoal.prepareOccasion => Category.fullLooks,
      OnboardingGoal.dressBetter ||
      OnboardingGoal.personalStyle => Category.outfits,
      OnboardingGoal.wardrobeUse || OnboardingGoal.lookFeedback => null,
    };
    if (out.discoverCategory != null) {
      if (goal == OnboardingGoal.hairGrooming &&
          answers['hair_subgoal'] != null) {
        out.transferred['hair_subgoal'] =
            '${answers['hair_subgoal']} -> Category.${out.discoverCategory!.name}';
      } else {
        out.transferred['goal'] =
            '${goal.id} -> Category.${out.discoverCategory!.name}';
      }
    }
    final style = switch (answers['dress_direction']) {
      'minimal' => 'minimalist',
      _ => switch (answers['style_direction']) {
        'minimal' => 'minimalist',
        'classic' => 'classic',
        _ => null,
      },
    };
    if (style != null) {
      out.discoverStyleFilter = style;
      final source = answers.containsKey('dress_direction')
          ? 'dress_direction'
          : 'style_direction';
      out.transferred[source] = '${answers[source]} -> StyleFilters.$style';
    }
  }

  static void _mapAssistant(OnboardingGoal goal, _Builder out) {
    final facts = <String>[];
    final answers = out.answers;
    void add(String id) {
      final value = answers[id];
      if (value == null) return;
      facts.add('${_label(id)}: $value');
      out.transferred[id] = '$value -> assistant draft context';
    }

    switch (goal) {
      case OnboardingGoal.hairGrooming:
        add('hair_subgoal');
        add('hair_texture');
        add('beard_focus');
        add('grooming_time');
      case OnboardingGoal.dressBetter:
        add('dress_context');
        add('dress_direction');
        add('dress_priority');
      case OnboardingGoal.prepareOccasion:
        add('occasion_type');
        add('occasion_timeframe');
        add('occasion_clothing');
      case OnboardingGoal.personalStyle:
        add('style_direction');
        add('style_feeling');
        add('style_use');
      case OnboardingGoal.wardrobeUse:
        add('wardrobe_tops');
        add('wardrobe_bottoms');
        add('wardrobe_footwear');
      case OnboardingGoal.lookFeedback:
        add('feedback_target');
        add('feedback_context');
        add('feedback_outfit_concern');
        add('feedback_appearance_concern');
        add('feedback_fit_concern');
    }
    final opening = switch (goal) {
      OnboardingGoal.hairGrooming => 'Help me improve my hair and grooming.',
      OnboardingGoal.dressBetter => 'Help me dress better.',
      OnboardingGoal.prepareOccasion => 'Help me prepare for an occasion.',
      OnboardingGoal.personalStyle => 'Help me discover my personal style.',
      OnboardingGoal.wardrobeUse => 'Help me use my wardrobe better.',
      OnboardingGoal.lookFeedback => 'Help me get useful feedback on my look.',
    };
    out.assistantDraft = [
      opening,
      if (facts.isNotEmpty) 'What I shared:\n${facts.join('\n')}',
    ].join('\n\n');
  }

  static String _label(String id) => switch (id) {
    'hair_subgoal' => 'Hair subgoal',
    'hair_texture' => 'Hair texture',
    'beard_focus' => 'Beard focus',
    'grooming_time' => 'Styling time',
    'dress_context' => 'Dress context',
    'dress_direction' => 'Direction',
    'dress_priority' => 'Priority',
    'occasion_type' => 'Occasion',
    'occasion_timeframe' => 'Timeframe',
    'occasion_clothing' => 'Clothing owned',
    'style_direction' => 'Style direction',
    'style_feeling' => 'Feeling',
    'style_use' => 'Use',
    'wardrobe_tops' => 'Tops',
    'wardrobe_bottoms' => 'Bottoms',
    'wardrobe_footwear' => 'Footwear',
    'feedback_target' => 'Feedback target',
    'feedback_context' => 'Context',
    'feedback_outfit_concern' => 'Outfit concern',
    'feedback_appearance_concern' => 'Appearance concern',
    'feedback_fit_concern' => 'Fit concern',
    _ => id,
  };

  static void _mapGuided(
    OnboardingGoal goal,
    OnboardingFeatureTarget target,
    Map<String, String> answers,
    _Builder out,
  ) {
    if (goal == OnboardingGoal.hairGrooming &&
        answers['hair_subgoal'] != null) {
      out.transferred['hair_subgoal'] =
          '${answers['hair_subgoal']} -> target.${target.name}';
    }
    switch (target) {
      case OnboardingFeatureTarget.hairstyleAdvisor:
        final texture = switch (answers['hair_texture']) {
          'straight' => HairTextureOption.straight,
          'wavy' => HairTextureOption.wavy,
          'curly' => HairTextureOption.curly,
          'unsure' => HairTextureOption.notSure,
          _ => null,
        };
        if (texture != null) {
          out.hairTexture = texture;
          out.transferred['hair_texture'] =
              '${answers['hair_texture']} -> HairTextureOption.${texture.name}';
        }
        final styling = switch (answers['grooming_time']) {
          'under_5' => StylingPreferenceOption.minimal,
          'five_to_fifteen' => StylingPreferenceOption.moderate,
          'flexible' => null,
          _ => null,
        };
        if (styling != null) {
          out.hairStyling = styling;
          out.transferred['grooming_time'] =
              '${answers['grooming_time']} -> StylingPreferenceOption.${styling.name}';
        }
      case OnboardingFeatureTarget.beardAdvisor:
        final goalOption = switch (answers['beard_focus']) {
          'shape' => BeardGoal.reshapeStyle,
          'maintenance' => BeardGoal.maintainCurrent,
          _ => null,
        };
        if (goalOption != null) {
          out.beardGoal = goalOption;
          out.transferred['beard_focus'] =
              '${answers['beard_focus']} -> BeardGoal.${goalOption.name}';
        }
        final time = switch (answers['grooming_time']) {
          'under_5' => BeardMaintenanceTime.minimal,
          'five_to_fifteen' => BeardMaintenanceTime.moderate,
          'flexible' => null,
          _ => null,
        };
        if (time != null) {
          out.beardMaintenance = time;
          out.transferred['grooming_time'] =
              '${answers['grooming_time']} -> BeardMaintenanceTime.${time.name}';
        }
      case OnboardingFeatureTarget.groomingAdvisor:
        // The questionnaire does not ask which grooming area, so no focus area
        // is transferred. Only the verified time budget is mapped.
        final time = switch (answers['grooming_time']) {
          'under_5' => GroomingTimeBudget.quick,
          'five_to_fifteen' => GroomingTimeBudget.balanced,
          'flexible' => null,
          _ => null,
        };
        if (time != null) {
          out.groomingTime = time;
          out.transferred['grooming_time'] =
              '${answers['grooming_time']} -> GroomingTimeBudget.${time.name}';
        }
      case OnboardingFeatureTarget.outfitBuilder:
        final occasion = switch (goal) {
          OnboardingGoal.prepareOccasion => switch (answers['occasion_type']) {
            'interview' => 'interview',
            'date' => 'date',
            'wedding' => 'wedding',
            'workplace' => 'office',
            'party' => 'party',
            _ => null,
          },
          OnboardingGoal.dressBetter => switch (answers['dress_context']) {
            'work' => 'office',
            'everyday' => 'casual',
            _ => null,
          },
          _ => null,
        };
        if (occasion != null) {
          out.occasion = occasion;
          final source = goal == OnboardingGoal.prepareOccasion
              ? 'occasion_type'
              : 'dress_context';
          out.transferred[source] = '${answers[source]} -> occasion.$occasion';
        }
        final direction = goal == OnboardingGoal.personalStyle
            ? answers['style_direction']
            : answers['dress_direction'];
        final mood = switch (direction) {
          'minimal' => 'minimal',
          'classic' => 'classic',
          _ => null,
        };
        if (mood != null) {
          out.mood = mood;
          final source = goal == OnboardingGoal.personalStyle
              ? 'style_direction'
              : 'dress_direction';
          out.transferred[source] = '$direction -> mood.$mood';
        }
        if (goal == OnboardingGoal.dressBetter &&
            answers['dress_priority'] == 'comfort') {
          out.fit = 'relaxed';
          out.transferred['dress_priority'] = 'comfort -> fit.relaxed';
        }
      case OnboardingFeatureTarget.wardrobe:
      case OnboardingFeatureTarget.outfitScan:
      case OnboardingFeatureTarget.discover:
      case OnboardingFeatureTarget.assistant:
        break;
    }
  }
}

class _Builder {
  _Builder(this.goal, this.answers);
  final OnboardingGoal goal;
  final Map<String, String> answers;
  final transferred = <String, String>{};
  final unsupported = <String, String>{};
  Category? discoverCategory;
  String? discoverStyleFilter;
  String? occasion;
  String? mood;
  String? fit;
  HairTextureOption? hairTexture;
  StylingPreferenceOption? hairStyling;
  BeardGoal? beardGoal;
  BeardMaintenanceTime? beardMaintenance;
  GroomingFocusArea? groomingFocus;
  GroomingTimeBudget? groomingTime;
  String? assistantDraft;

  OnboardingFeaturePrefill build() => OnboardingFeaturePrefill(
    discoverCategory: discoverCategory,
    discoverStyleFilter: discoverStyleFilter,
    occasion: occasion,
    mood: mood,
    fit: fit,
    hairTexture: hairTexture,
    hairStyling: hairStyling,
    beardGoal: beardGoal,
    beardMaintenance: beardMaintenance,
    groomingFocus: groomingFocus,
    groomingTime: groomingTime,
    assistantDraft: assistantDraft,
  );
}
