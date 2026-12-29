import 'dart:convert';

enum OnboardingGoal {
  hairGrooming('hair_grooming'),
  dressBetter('dress_better'),
  prepareOccasion('prepare_occasion'),
  personalStyle('personal_style'),
  wardrobeUse('wardrobe_use'),
  lookFeedback('look_feedback');

  const OnboardingGoal(this.id);
  final String id;

  static OnboardingGoal? fromId(String? id) => switch (id) {
    'hair_grooming' => hairGrooming,
    'dress_better' => dressBetter,
    'prepare_occasion' => prepareOccasion,
    'personal_style' => personalStyle,
    'wardrobe_use' => wardrobeUse,
    'look_feedback' => lookFeedback,
    _ => null,
  };
}

enum OnboardingAssistance {
  explore('explore'),
  guided('guided'),
  aiStylist('ai_stylist');

  const OnboardingAssistance(this.id);
  final String id;

  static OnboardingAssistance? fromId(String? id) => switch (id) {
    'explore' => explore,
    'guided' => guided,
    'ai_stylist' => aiStylist,
    _ => null,
  };
}

enum OnboardingJourneyStep { welcome, goal, assistance, context, result }

enum OnboardingJourneyStatus { active, skipped, completed, abandoned, expired }

enum OnboardingOwnershipScope {
  anonymousMemory,
  guestDevice,
  authenticatedMemory,
}

enum FirstValueStatus { notDelivered, delivered }

enum FirstValueClassification {
  insight,
  recommendation,
  action,
  feedback,
  exploration,
  generalGuidance,
}

const _safeSelections = <String, Set<String>>{
  'occasion_type': {'work', 'wedding', 'party', 'date', 'travel', 'everyday'},
  'hair_goal': {'low_maintenance', 'new_style', 'grooming_basics'},
  'style_focus': {'everyday', 'work', 'occasion', 'comfort'},
  'wardrobe_focus': {'reuse_existing', 'plan_outfits', 'identify_gaps'},
  'feedback_focus': {'overall', 'color', 'fit', 'occasion'},
  'timeframe': {'today', 'this_week', 'exploring'},
  'personalization_mode': {'manual', 'general'},
  'grooming_time': {'under_5', 'five_to_fifteen', 'flexible'},
  'dress_direction': {
    'minimal',
    'smart_casual',
    'streetwear',
    'unsure',
  },
  'dress_priority': {'comfort', 'versatility', 'polished'},
  'style_direction': {
    'minimal',
    'classic',
    'smart_casual',
    'streetwear',
    'unsure',
  },
  'style_feeling': {'relaxed', 'polished', 'expressive', 'versatile'},
  'style_use': {'everyday', 'work', 'social'},
};

const onboardingJourneySchemaVersion = 1;
const onboardingJourneyRetention = Duration(hours: 24);

class OnboardingJourney {
  const OnboardingJourney({
    required this.id,
    required this.schemaVersion,
    required this.goal,
    required this.assistance,
    required this.currentStep,
    required this.temporaryTaskContext,
    required this.answers,
    required this.skippedQuestionIdentifiers,
    required this.status,
    required this.firstValueStatus,
    required this.firstValueClassification,
    required this.ownershipScope,
    required this.createdAt,
    required this.updatedAt,
    required this.expiresAt,
  });

  final String id;
  final int schemaVersion;
  final OnboardingGoal? goal;
  final OnboardingAssistance? assistance;
  final OnboardingJourneyStep currentStep;
  final Map<String, String> temporaryTaskContext;
  final Map<String, String> answers;
  final Set<String> skippedQuestionIdentifiers;
  final OnboardingJourneyStatus status;
  final FirstValueStatus firstValueStatus;
  final FirstValueClassification? firstValueClassification;
  final OnboardingOwnershipScope ownershipScope;
  final DateTime createdAt;
  final DateTime updatedAt;
  final DateTime expiresAt;

  Map<String, dynamic> toRestorationJson() {
    if (ownershipScope != OnboardingOwnershipScope.guestDevice ||
        status != OnboardingJourneyStatus.active ||
        firstValueStatus != FirstValueStatus.notDelivered ||
        currentStep == OnboardingJourneyStep.result) {
      throw StateError('Only incomplete guest journeys can be restored.');
    }
    return {
      'schemaVersion': schemaVersion,
      'id': id,
      'goal': goal?.id,
      'assistance': assistance?.id,
      'currentStep': currentStep.name,
      'temporaryTaskContext': _allowedSelections(temporaryTaskContext),
      'answers': _allowedSelections(answers),
      'skippedQuestionIdentifiers': skippedQuestionIdentifiers
          .where(_safeSelections.containsKey)
          .toList(),
      'status': status.name,
      'ownershipScope': ownershipScope.name,
      'createdAt': createdAt.toUtc().toIso8601String(),
      'updatedAt': updatedAt.toUtc().toIso8601String(),
      'expiresAt': expiresAt.toUtc().toIso8601String(),
    };
  }

  String toRestorationJsonString() => jsonEncode(toRestorationJson());

  static OnboardingJourney? fromRestorationJson(
    String raw, {
    required DateTime now,
  }) {
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! Map<String, dynamic> ||
          !_restorationFields.containsAll(decoded.keys) ||
          decoded.length != _restorationFields.length ||
          decoded['schemaVersion'] != onboardingJourneySchemaVersion ||
          decoded['status'] != OnboardingJourneyStatus.active.name ||
          decoded['ownershipScope'] !=
              OnboardingOwnershipScope.guestDevice.name) {
        return null;
      }

      final id = decoded['id'];
      final stepName = decoded['currentStep'];
      final createdAt = _date(decoded['createdAt']);
      final updatedAt = _date(decoded['updatedAt']);
      final expiresAt = _date(decoded['expiresAt']);
      final step = _enumByName(OnboardingJourneyStep.values, stepName);
      final context = _readSelections(decoded['temporaryTaskContext']);
      final answers = _readSelections(decoded['answers']);
      final skipped = decoded['skippedQuestionIdentifiers'];
      if (id is! String ||
          !RegExp(r'^journey_[0-9]+_[0-9]+$').hasMatch(id) ||
          step == null ||
          step == OnboardingJourneyStep.result ||
          createdAt == null ||
          updatedAt == null ||
          expiresAt == null ||
          context == null ||
          answers == null ||
          skipped is! List ||
          skipped.any(
            (value) => value is! String || !_safeSelections.containsKey(value),
          )) {
        return null;
      }

      final goalRaw = decoded['goal'];
      final assistanceRaw = decoded['assistance'];
      final goal = goalRaw == null
          ? null
          : OnboardingGoal.fromId(goalRaw is String ? goalRaw : null);
      final assistance = assistanceRaw == null
          ? null
          : OnboardingAssistance.fromId(
              assistanceRaw is String ? assistanceRaw : null,
            );
      final utcNow = now.toUtc();
      final expectedExpiry = createdAt.add(onboardingJourneyRetention);
      if ((goalRaw != null && goal == null) ||
          (assistanceRaw != null && assistance == null) ||
          (assistance != null && goal == null) ||
          (step == OnboardingJourneyStep.assistance && goal == null) ||
          (step == OnboardingJourneyStep.context &&
              (goal == null || assistance == null)) ||
          updatedAt.isBefore(createdAt) ||
          updatedAt.isAfter(utcNow) ||
          createdAt.isAfter(utcNow) ||
          expiresAt != expectedExpiry ||
          !utcNow.isBefore(expiresAt)) {
        return null;
      }

      return OnboardingJourney(
        id: id,
        schemaVersion: onboardingJourneySchemaVersion,
        goal: goal,
        assistance: assistance,
        currentStep: step,
        temporaryTaskContext: context,
        answers: answers,
        skippedQuestionIdentifiers: Set<String>.from(skipped),
        status: OnboardingJourneyStatus.active,
        firstValueStatus: FirstValueStatus.notDelivered,
        firstValueClassification: null,
        ownershipScope: OnboardingOwnershipScope.guestDevice,
        createdAt: createdAt,
        updatedAt: updatedAt,
        expiresAt: expiresAt,
      );
    } catch (_) {
      return null;
    }
  }
}

const _restorationFields = {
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
};

Map<String, String> _allowedSelections(Map<String, String> source) => {
  for (final entry in source.entries)
    if (_safeSelections[entry.key]?.contains(entry.value) ?? false)
      entry.key: entry.value,
};

Map<String, String>? _readSelections(Object? value) {
  if (value is! Map<String, dynamic>) return null;
  final result = <String, String>{};
  for (final entry in value.entries) {
    if (entry.value is! String ||
        !(_safeSelections[entry.key]?.contains(entry.value) ?? false)) {
      return null;
    }
    result[entry.key] = entry.value as String;
  }
  return result;
}

DateTime? _date(Object? value) {
  if (value is! String) return null;
  return DateTime.tryParse(value)?.toUtc();
}

T? _enumByName<T extends Enum>(List<T> values, Object? name) {
  if (name is! String) return null;
  for (final value in values) {
    if (value.name == name) return value;
  }
  return null;
}
