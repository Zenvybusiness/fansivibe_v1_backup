import 'package:fansivibe/shared/appearance/conditional_guidance.dart';

/// The opt-in grooming guidance contract. Legacy scored models are separate.
enum GuidanceJourney { beard, grooming, composed, supporting }

class GroomingGuidanceRequest {
  const GroomingGuidanceRequest({
    required this.journey,
    this.profiles = const [],
    this.objective,
    this.context = const {},
  });

  final GuidanceJourney journey;
  final List<String> profiles;
  final String? objective;
  final Map<String, Object?> context;

  Map<String, Object?> toJson() => {
    'operation': 'evaluate',
    'contract_version': 'k8r4.v1',
    'journey': journey.name,
    'selection': {
      if (profiles.isNotEmpty) 'profiles': profiles,
      if (objective != null)
        'general': [
          [objective, null],
        ],
      'context': context,
    },
  };
}

enum GuidanceStatus {
  guidance('guidance', 'Supported'),
  conditional('conditional_guidance', 'Conditional guidance'),
  partial('partial_guidance', 'Partial guidance'),
  needsInformation('needs_information', 'More information needed'),
  unavailablePrerequisite(
    'unavailable_prerequisite',
    'Prerequisite unavailable',
  ),
  preservationConflict('preservation_conflict', 'Preservation conflict'),
  physicalIncompatibility('physical_incompatibility', 'Currently incompatible'),
  comfortHold('comfort_hold', 'Paused for comfort'),
  unsupportedAction('unsupported_action', 'Action unsupported'),
  actionWithheld('action_withheld', 'Action withheld'),
  explanationOnly('explanation_only', 'Explanation only'),
  unavailable('knowledge_unavailable', 'Guidance unavailable'),
  failure('processing_failure', 'Guidance could not be loaded');

  const GuidanceStatus(this.wire, this.label);
  final String wire;
  final String label;

  static GuidanceStatus parse(Object? value) => values.firstWhere(
    (status) => status.wire == value,
    orElse: () => throw const FormatException('Unsupported guidance status'),
  );
}

enum GuidanceResultType {
  beard('beard_profile'),
  grooming('general_guidance'),
  composed('composed_activities'),
  supporting('supporting_information');

  const GuidanceResultType(this.wire);
  final String wire;

  static GuidanceResultType parse(Object? value) => values.firstWhere(
    (type) => type.wire == value,
    orElse: () => throw const FormatException('Unsupported guidance result'),
  );
}

typedef GuidanceFinding = ({String dimension, String statement});

class GuidanceAction {
  GuidanceAction.fromJson(Map<String, dynamic> json)
    : activity = json['activity'] as String,
      regions = List<String>.from(json['regions'] as List),
      cadence = json['cadence'] as String?,
      resources = List<String>.from(json['required_resources'] as List),
      required = json['required'] as bool;

  final String activity;
  final List<String> regions;
  final String? cadence;
  final List<String> resources;
  final bool required;
}

typedef GuidanceRegion = ({
  String region,
  String? coverage,
  String? length,
  String? connection,
  String? edge,
});

class GuidanceAssessment {
  GuidanceAssessment.fromJson(Map<String, dynamic> json)
    : type = GuidanceResultType.parse(json['result_type']),
      selection = json['selection'] as String,
      region = json['region'] as String?,
      status = GuidanceStatus.parse(json['status']),
      summary = json['summary'] as String,
      findings = _items(
        json['findings'],
        (item) => (
          dimension: item['dimension'] as String,
          statement: item['statement'] as String,
        ),
      ),
      actions = _items(json['actions'], GuidanceAction.fromJson),
      children = _items(json['children'], GuidanceAssessment.fromJson),
      construction = _items(
        (json['construction'] as Map<String, dynamic>?)?['regions'],
        (item) => (
          region: item['region'] as String,
          coverage: item['coverage'] as String?,
          length: item['length'] as String?,
          connection: item['connection'] as String?,
          edge: item['edge'] as String?,
        ),
      ),
      reusesSavedInformation = _items(
        json['context_basis'],
        (item) => item['source'] == 'owner_record',
      ).contains(true);

  final GuidanceResultType type;
  final String selection;
  final String? region;
  final GuidanceStatus status;
  final String summary;
  final List<GuidanceFinding> findings;
  final List<GuidanceAction> actions;
  final List<GuidanceAssessment> children;
  final List<GuidanceRegion> construction;
  final bool reusesSavedInformation;
}

class GuidanceQuestion {
  GuidanceQuestion.fromJson(Map<String, dynamic> json)
    : key = json['key'] as String,
      prompt = json['question'] as String,
      target = json['answer_target'] as String;

  final String key;
  final String prompt;
  final String target;
}

class GroomingGuidanceResult {
  GroomingGuidanceResult.fromJson(Map<String, dynamic> json)
    : status = GuidanceStatus.parse(json['status']),
      assessments = _items(json['assessments'], GuidanceAssessment.fromJson),
      questions = _items(json['questions'], GuidanceQuestion.fromJson),
      conditionalGuidance = ConditionalGuidance.fromGroomingResponse(json) {
    if (json['contract_version'] != 'k8r4.v1' ||
        json['authorization'] != 'synthetic_only' ||
        json['customer_eligible'] != false ||
        questions.length > 3) {
      throw const FormatException('Unexpected grooming guidance contract');
    }
  }

  final GuidanceStatus status;
  final List<GuidanceAssessment> assessments;
  final List<GuidanceQuestion> questions;
  final ConditionalGuidance? conditionalGuidance;
}

List<T> _items<T>(Object? value, T Function(Map<String, dynamic>) parse) =>
    List.unmodifiable(
      (value as List? ?? const []).map(
        (item) => parse(item as Map<String, dynamic>),
      ),
    );

enum GuidanceFailure {
  network,
  invalidAnswer,
  expired,
  sessionChanged,
  invalidResponse,
}
