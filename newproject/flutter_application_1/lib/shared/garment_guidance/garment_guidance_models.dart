/// Typed client models for the accepted K10.3 garment-guidance contract.
///
/// Only customer-safe presentation fields are modelled. Claim references,
/// evidence references, internal gate controls, and synthetic authorization
/// details stay unparsed so they cannot leak into ordinary guidance.
const String kGarmentGuidanceContractVersion = 'k10.3.v1';

enum GarmentGuidanceStatus {
  supported('supported', 'Supported'),
  supportedWithConditions(
    'supported_with_conditions',
    'Supported with conditions',
  ),
  needsInformation('needs_information', 'More information needed'),
  conflict('conflict', 'Preference decision needed'),
  blocked('blocked', 'Blocked by an exclusion'),
  noAlternative('no_alternative', 'No alternative found'),
  knowledgeUnavailable('knowledge_unavailable', 'Not available yet'),
  evidenceInsufficient('evidence_insufficient', 'Evidence insufficient'),
  processingFailure('processing_failure', 'Could not complete');

  const GarmentGuidanceStatus(this.wireName, this.label);

  final String wireName;
  final String label;

  static GarmentGuidanceStatus parse(String value) {
    for (final status in values) {
      if (status.wireName == value) return status;
    }
    throw FormatException('Unsupported garment guidance status: $value');
  }
}

class GarmentMeasurementInput {
  const GarmentMeasurementInput({
    required this.point,
    required this.value,
    this.unit = 'cm',
    this.definition = 'circumference',
    this.kind = 'garment',
    this.source = 'request',
    this.confirmed = false,
    this.uncertainty,
  });

  final String point;
  final double value;
  final String unit;
  final String definition;
  final String kind;
  final String source;
  final bool confirmed;
  final double? uncertainty;

  Map<String, dynamic> toJson() => {
    'point': point,
    'value': value,
    'unit': unit,
    'definition': definition,
    'kind': kind,
    'source': source,
    'confirmed': confirmed,
    if (uncertainty != null) 'uncertainty': uncertainty,
  };
}

/// One garment submitted for evaluation.
class GarmentGuidanceItem {
  const GarmentGuidanceItem({
    this.itemId,
    this.name,
    this.category,
    this.subcategory,
    this.construction = const [],
    this.fit,
    this.fitConfidence,
    this.silhouette,
    this.material,
    this.textile,
    this.pattern,
    this.color,
    this.sizeLabel,
    this.measurements = const [],
    this.stretch,
    this.properties = const {},
    this.owned = false,
    this.available,
    this.price,
    this.currency,
    this.source = 'request',
  });

  final String? itemId;
  final String? name;
  final String? category;
  final String? subcategory;
  final List<String> construction;
  final String? fit;
  final double? fitConfidence;
  final String? silhouette;
  final String? material;
  final String? textile;
  final String? pattern;
  final String? color;
  final String? sizeLabel;
  final List<GarmentMeasurementInput> measurements;
  final bool? stretch;
  final Map<String, dynamic> properties;
  final bool owned;
  final bool? available;
  final double? price;
  final String? currency;
  final String source;

  Map<String, dynamic> toJson() => {
    if (itemId != null) 'item_id': itemId,
    if (name != null) 'name': name,
    if (category != null) 'category': category,
    if (subcategory != null) 'subcategory': subcategory,
    if (construction.isNotEmpty) 'construction': construction,
    if (fit != null) 'fit': fit,
    if (fitConfidence != null) 'fit_confidence': fitConfidence,
    if (silhouette != null) 'silhouette': silhouette,
    if (material != null) 'material': material,
    if (textile != null) 'textile': textile,
    if (pattern != null) 'pattern': pattern,
    if (color != null) 'color': color,
    if (sizeLabel != null) 'size_label': sizeLabel,
    if (measurements.isNotEmpty)
      'measurements': [for (final item in measurements) item.toJson()],
    if (stretch != null) 'stretch': stretch,
    if (properties.isNotEmpty) 'properties': properties,
    'owned': owned,
    if (available != null) 'available': available,
    if (price != null) 'price': price,
    if (currency != null) 'currency': currency,
    'source': source,
  };
}

class GarmentGuidanceRequest {
  const GarmentGuidanceRequest({
    required this.items,
    this.purpose = 'general',
    this.desiredFit,
    this.desiredSilhouette,
    this.desiredEffect,
    this.desiredChanges = const [],
    this.preserve = const [],
    this.acceptableTradeoffs = const [],
    this.occasion,
    this.temporaryPreferredFit,
    this.temporaryComfortRequirements = const [],
    this.temporaryDressRequirements = const [],
    this.movementRequired = false,
    this.sittingWalking = false,
    this.virtualTryOn = false,
    this.physicalFitRequested = false,
    this.visualRequested = true,
    this.practicalRequested = true,
    this.wantsAlternatives = false,
    this.ownedOnly = false,
    this.noPurchase = false,
    this.candidateItems = const [],
    this.feedback,
  });

  final List<GarmentGuidanceItem> items;
  final String purpose;
  final String? desiredFit;
  final String? desiredSilhouette;
  final String? desiredEffect;
  final List<String> desiredChanges;
  final List<String> preserve;
  final List<String> acceptableTradeoffs;
  final String? occasion;
  final String? temporaryPreferredFit;
  final List<String> temporaryComfortRequirements;
  final List<String> temporaryDressRequirements;
  final bool movementRequired;
  final bool sittingWalking;
  final bool virtualTryOn;
  final bool physicalFitRequested;
  final bool visualRequested;
  final bool practicalRequested;
  final bool wantsAlternatives;
  final bool ownedOnly;
  final bool noPurchase;
  final List<GarmentGuidanceItem> candidateItems;
  final String? feedback;

  String get fingerprint => [
    purpose,
    for (final item in items) _itemFingerprint(item),
    desiredFit ?? '',
    desiredSilhouette ?? '',
    desiredEffect ?? '',
    desiredChanges.join('|'),
    preserve.join('|'),
    acceptableTradeoffs.join('|'),
    occasion ?? '',
    temporaryPreferredFit ?? '',
    temporaryComfortRequirements.join('|'),
    temporaryDressRequirements.join('|'),
    movementRequired,
    sittingWalking,
    virtualTryOn,
    physicalFitRequested,
    visualRequested,
    practicalRequested,
    wantsAlternatives,
    ownedOnly,
    noPurchase,
    for (final item in candidateItems) _itemFingerprint(item),
    feedback ?? '',
  ].join('\u0002');

  Map<String, dynamic> toJson() => {
    'contract_version': kGarmentGuidanceContractVersion,
    'operation': 'evaluate',
    'purpose': purpose,
    'items': [for (final item in items) item.toJson()],
    if (desiredFit != null) 'desired_fit': desiredFit,
    if (desiredSilhouette != null) 'desired_silhouette': desiredSilhouette,
    if (desiredEffect != null) 'desired_effect': desiredEffect,
    if (desiredChanges.isNotEmpty) 'desired_changes': desiredChanges,
    if (preserve.isNotEmpty) 'preserve': preserve,
    if (acceptableTradeoffs.isNotEmpty)
      'acceptable_tradeoffs': acceptableTradeoffs,
    if (occasion != null) 'occasion': occasion,
    if (temporaryPreferredFit != null)
      'temporary_preferred_fit': temporaryPreferredFit,
    if (temporaryComfortRequirements.isNotEmpty)
      'temporary_comfort_requirements': temporaryComfortRequirements,
    if (temporaryDressRequirements.isNotEmpty)
      'temporary_dress_requirements': temporaryDressRequirements,
    'movement_required': movementRequired,
    'sitting_walking': sittingWalking,
    'virtual_tryon': virtualTryOn,
    'physical_fit_requested': physicalFitRequested,
    'visual_requested': visualRequested,
    'practical_requested': practicalRequested,
    'wants_alternatives': wantsAlternatives,
    'owned_only': ownedOnly,
    'no_purchase': noPurchase,
    if (candidateItems.isNotEmpty)
      'candidate_items': [for (final item in candidateItems) item.toJson()],
    if (feedback != null) 'feedback': feedback,
  };
}

String _itemFingerprint(GarmentGuidanceItem item) => [
  item.itemId ?? '',
  item.name ?? '',
  item.category ?? '',
  item.subcategory ?? '',
  item.construction.join('|'),
  item.fit ?? '',
  item.fitConfidence ?? '',
  item.silhouette ?? '',
  item.material ?? '',
  item.textile ?? '',
  item.pattern ?? '',
  item.color ?? '',
  item.sizeLabel ?? '',
  item.stretch ?? '',
  item.owned,
  item.available ?? '',
  item.price ?? '',
  item.currency ?? '',
  item.source,
].join('\u0001');

class GarmentGuidanceFinding {
  const GarmentGuidanceFinding({
    required this.subject,
    required this.status,
    required this.statement,
    this.conditions = const [],
    this.limitations = const [],
  });

  final String subject;
  final String status;
  final String statement;
  final List<String> conditions;
  final List<String> limitations;

  factory GarmentGuidanceFinding.fromJson(Map<String, dynamic> json) =>
      GarmentGuidanceFinding(
        subject: _text(json['subject']),
        status: _text(json['status']),
        statement: _text(json['statement']),
        conditions: _strings(json['conditions']),
        limitations: _strings(json['limitations']),
      );
}

class GarmentGuidanceDimension {
  const GarmentGuidanceDimension({
    required this.key,
    required this.status,
    required this.findings,
    required this.conditions,
    required this.limitations,
  });

  final String key;
  final String status;
  final List<GarmentGuidanceFinding> findings;
  final List<String> conditions;
  final List<String> limitations;

  List<GarmentGuidanceFinding> get safeFindings => [
    for (final finding in findings)
      if (finding.statement.trim().isNotEmpty &&
          finding.status != 'knowledge_unavailable' &&
          finding.status != 'withheld')
        finding,
  ];

  factory GarmentGuidanceDimension.fromJson(
    String key,
    Map<String, dynamic> json,
  ) => GarmentGuidanceDimension(
    key: key,
    status: _text(json['status'], fallback: 'not_assessed'),
    findings: [
      for (final value in _list(json['findings']))
        GarmentGuidanceFinding.fromJson(_map(value)),
    ],
    conditions: _strings(json['conditions']),
    limitations: _strings(json['limitations']),
  );
}

class GarmentGuidanceAlternative {
  const GarmentGuidanceAlternative({
    required this.kind,
    required this.changes,
    this.replacesItemId,
    this.alternativeItemId,
    this.alternativeCanonicalId,
    this.alternativeName,
    this.preserves = const [],
    this.addresses = const [],
    this.limitations = const [],
    this.evidenceRequired = const [],
    this.owned,
    this.available,
    this.affordability = 'unknown',
    this.physicalFitUnknown = true,
  });

  final String kind;
  final String changes;
  final String? replacesItemId;
  final String? alternativeItemId;
  final String? alternativeCanonicalId;
  final String? alternativeName;
  final List<String> preserves;
  final List<String> addresses;
  final List<String> limitations;
  final List<String> evidenceRequired;
  final bool? owned;
  final bool? available;
  final String affordability;
  final bool physicalFitUnknown;

  factory GarmentGuidanceAlternative.fromJson(Map<String, dynamic> json) =>
      GarmentGuidanceAlternative(
        kind: _text(json['kind'], fallback: 'alternative'),
        changes: _text(json['changes']),
        replacesItemId: _nullableText(json['replaces_item_id']),
        alternativeItemId: _nullableText(json['alternative_item_id']),
        alternativeCanonicalId: _nullableText(json['alternative_canonical_id']),
        alternativeName: _nullableText(json['alternative_name']),
        preserves: _strings(json['preserves']),
        addresses: _strings(json['addresses']),
        limitations: _strings(json['limitations']),
        evidenceRequired: _strings(json['evidence_required']),
        owned: _nullableBool(json['owned']),
        available: _nullableBool(json['available']),
        affordability: _text(json['affordability'], fallback: 'unknown'),
        physicalFitUnknown: json['physical_fit_unknown'] != false,
      );
}

class GarmentGuidanceQuestion {
  const GarmentGuidanceQuestion({
    required this.id,
    required this.prompt,
    required this.reason,
    required this.kind,
    this.affects = const [],
    this.options = const [],
  });

  final String id;
  final String prompt;
  final String reason;
  final String kind;
  final List<String> affects;
  final List<String> options;

  bool get isSupported => kind == 'choice' || kind == 'garment';

  factory GarmentGuidanceQuestion.fromJson(Map<String, dynamic> json) =>
      GarmentGuidanceQuestion(
        id: _text(json['question_id']),
        prompt: _text(json['prompt']),
        reason: _text(json['reason']),
        kind: _text(json['kind']),
        affects: _strings(json['affects']),
        options: _strings(json['options']),
      );
}

class GarmentGuidanceResult {
  const GarmentGuidanceResult({
    required this.status,
    required this.summary,
    required this.dimensions,
    required this.resolvedItems,
    required this.physicalFit,
    required this.visual,
    required this.practical,
    required this.preferences,
    required this.context,
    required this.color,
    required this.alternatives,
    required this.questions,
    required this.limitations,
    required this.information,
    required this.eligibility,
    required this.learning,
  });

  final GarmentGuidanceStatus status;
  final String summary;
  final Map<String, GarmentGuidanceDimension> dimensions;
  final List<Map<String, dynamic>> resolvedItems;
  final GarmentGuidanceDimension physicalFit;
  final GarmentGuidanceDimension visual;
  final GarmentGuidanceDimension practical;
  final GarmentGuidanceDimension preferences;
  final GarmentGuidanceDimension context;
  final GarmentGuidanceDimension color;
  final List<GarmentGuidanceAlternative> alternatives;
  final List<GarmentGuidanceQuestion> questions;
  final List<String> limitations;
  final Map<String, dynamic> information;
  final Map<String, dynamic> eligibility;
  final Map<String, dynamic> learning;

  bool get isUnavailable =>
      status == GarmentGuidanceStatus.knowledgeUnavailable ||
      status == GarmentGuidanceStatus.processingFailure;

  bool get isCustomerEligible => eligibility['customer_eligible'] == true;

  List<GarmentGuidanceFinding> get safeFindings => [
    for (final dimension in dimensions.values)
      for (final finding in dimension.findings)
        if (finding.statement.trim().isNotEmpty &&
            finding.status != 'knowledge_unavailable' &&
            finding.status != 'withheld')
          finding,
  ];

  List<String> get allLimitations => [
    ...limitations,
    for (final dimension in dimensions.values) ...dimension.limitations,
  ];

  factory GarmentGuidanceResult.fromJson(Map<String, dynamic> json) {
    if (json['contract_version'] != kGarmentGuidanceContractVersion ||
        json['result_type'] != 'garment_guidance') {
      throw const FormatException('Unexpected garment guidance contract.');
    }
    final rawDimensions = _map(json['dimensions']);
    final dimensions = <String, GarmentGuidanceDimension>{};
    rawDimensions.forEach((key, value) {
      dimensions[key] = GarmentGuidanceDimension.fromJson(key, _map(value));
    });
    GarmentGuidanceDimension dimension(String key, [String? topLevelKey]) =>
        dimensions[key] ??
        GarmentGuidanceDimension.fromJson(key, _map(json[topLevelKey ?? key]));
    return GarmentGuidanceResult(
      status: GarmentGuidanceStatus.parse(_text(json['status'])),
      summary: _text(json['summary']),
      dimensions: dimensions,
      resolvedItems: [
        for (final value in _list(json['resolved_items'])) _map(value),
      ],
      physicalFit: dimension('size_fit', 'physical_fit'),
      visual: dimension('visual_effects', 'visual'),
      practical: dimension('comfort', 'practical'),
      preferences: dimension('preferences'),
      context: dimension('context'),
      color: dimension('color'),
      alternatives: [
        for (final value in _list(json['alternatives']))
          GarmentGuidanceAlternative.fromJson(_map(value)),
      ],
      questions: [
        for (final value in _list(json['questions']))
          GarmentGuidanceQuestion.fromJson(_map(value)),
      ],
      limitations: _strings(json['limitations']),
      information: _map(json['information']),
      eligibility: _map(json['eligibility']),
      learning: _map(json['learning']),
    );
  }
}

enum GarmentGuidanceFailureKind {
  network,
  invalidResponse,
  expired,
  invalidAnswer,
  profileNotFound,
  sessionChanged,
}

class GarmentGuidanceFailure {
  const GarmentGuidanceFailure(this.kind);

  final GarmentGuidanceFailureKind kind;

  String get message => switch (kind) {
    GarmentGuidanceFailureKind.network =>
      'Could not reach garment guidance. Check your connection and try again.',
    GarmentGuidanceFailureKind.invalidResponse =>
      'The garment guidance response could not be read. Try again.',
    GarmentGuidanceFailureKind.expired =>
      'This garment check expired. Start a fresh check.',
    GarmentGuidanceFailureKind.invalidAnswer =>
      'That answer was not accepted. Choose a listed option or enter a supported value.',
    GarmentGuidanceFailureKind.profileNotFound =>
      'Your style profile is not available for garment guidance yet.',
    GarmentGuidanceFailureKind.sessionChanged =>
      'Your sign-in changed. Start a fresh garment check.',
  };

  bool get canRestart => switch (kind) {
    GarmentGuidanceFailureKind.expired ||
    GarmentGuidanceFailureKind.invalidAnswer ||
    GarmentGuidanceFailureKind.sessionChanged ||
    GarmentGuidanceFailureKind.network ||
    GarmentGuidanceFailureKind.invalidResponse => true,
    GarmentGuidanceFailureKind.profileNotFound => false,
  };
}

class GarmentGuidanceOutcome {
  const GarmentGuidanceOutcome({this.result, this.continuation, this.failure});

  final GarmentGuidanceResult? result;
  final String? continuation;
  final GarmentGuidanceFailure? failure;
}

Map<String, dynamic> _map(Object? value) =>
    value is Map ? Map<String, dynamic>.from(value) : const {};

List<dynamic> _list(Object? value) => value is List ? value : const [];

String _text(Object? value, {String fallback = ''}) =>
    value is String && value.isNotEmpty ? value : fallback;

String? _nullableText(Object? value) =>
    value is String && value.isNotEmpty ? value : null;

bool? _nullableBool(Object? value) => value is bool ? value : null;

List<String> _strings(Object? value) => [
  for (final entry in _list(value))
    if (entry is String && entry.isNotEmpty) entry,
];
