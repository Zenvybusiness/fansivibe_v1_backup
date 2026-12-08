import 'dart:convert';

/// Typed client models for the accepted K13.3 occasion, lifestyle & practical
/// guidance contract (`k13.3.v1`).
///
/// Wire names match `backend/app/api/routers/occasion_guidance.py` exactly.
/// The backend forbids unknown fields, so no `contract_version` and no
/// speculative keys are ever serialized. Internal claim/eligibility details
/// are parsed for contract integrity but never surfaced to customers.
const String kOccasionGuidanceContractVersion = 'k13.3.v1';
const String kOccasionGuidanceResultType = 'occasion_practical_guidance';
const String kOccasionGuidanceEvaluationVersion = 'k13.2.v1';

/// Currrencies accepted by the K13 contract. Sends are normalized
/// (trim + upper-case) and unknown codes are omitted rather than invented.
const Set<String> kOccasionSupportedCurrencies = {
  'INR',
  'USD',
  'EUR',
  'GBP',
  'AED',
  'SGD',
  'AUD',
  'CAD',
  'JPY',
};

String? _supportedCurrency(String? code) {
  if (code == null) return null;
  final norm = code.trim().toUpperCase();
  if (norm.isEmpty || !kOccasionSupportedCurrencies.contains(norm)) {
    return null;
  }
  return norm;
}

enum OccasionGuidanceStatus {
  supported('supported', 'Works for this occasion'),
  supportedWithConditions(
    'supported_with_conditions',
    'Works with some adjustments',
  ),
  needsInformation('needs_information', 'A little more information'),
  conflict('conflict', 'Something needs attention'),
  blocked('blocked', 'A requirement cannot be met'),
  noAlternative('no_alternative', 'No suitable alternative here'),
  knowledgeUnavailable('knowledge_unavailable', 'Not available yet');

  const OccasionGuidanceStatus(this.wireName, this.label);

  final String wireName;
  final String label;

  static OccasionGuidanceStatus parse(String value) {
    for (final status in values) {
      if (status.wireName == value) return status;
    }
    throw FormatException('Unsupported occasion guidance status: $value');
  }
}

enum OccasionPurpose {
  generalContextualGuidance('general_contextual_guidance'),
  garmentEvaluation('garment_evaluation'),
  completeOutfitEvaluation('complete_outfit_evaluation'),
  alternativeComparison('alternative_comparison'),
  multiContextEvaluation('multi_context_evaluation');

  const OccasionPurpose(this.wireName);
  final String wireName;
}

enum OccasionExposure {
  indoor('indoor'),
  outdoor('outdoor'),
  mixed('mixed'),
  unknown('unknown');

  const OccasionExposure(this.wireName);
  final String wireName;
}

enum OccasionBudgetScope {
  completeOutfit('complete_outfit'),
  individualItem('individual_item'),
  unknown('unknown');

  const OccasionBudgetScope(this.wireName);
  final String wireName;
}

enum OccasionAvailabilityState {
  available('available'),
  unavailable('unavailable'),
  inLaundry('in_laundry'),
  needsRepair('needs_repair'),
  inStorage('in_storage'),
  unknown('unknown');

  const OccasionAvailabilityState(this.wireName);
  final String wireName;
}

class OccasionExplicitRequirement {
  const OccasionExplicitRequirement({
    required this.requirementId,
    required this.source,
    required this.value,
    this.category = 'dress_code',
    this.hard = true,
  });

  final String requirementId;
  final String source;
  final String value;
  final String category;
  final bool hard;

  Map<String, dynamic> toJson() => {
    'requirement_id': requirementId,
    'source': source,
    'category': category,
    'value': value,
    'hard': hard,
  };
}

/// Self-reported weather is temporary context only — never authoritative.
class OccasionSelfReportedWeather {
  const OccasionSelfReportedWeather({
    this.location,
    this.temperatureC,
    this.conditions = const [],
    this.exposure,
    this.isStale = false,
  });

  final String? location;
  final double? temperatureC;
  final List<String> conditions;
  final OccasionExposure? exposure;
  final bool isStale;

  Map<String, dynamic> toJson() => {
    if (location != null && location!.isNotEmpty) 'location': location,
    if (temperatureC != null) 'temperature_c': temperatureC!.toDouble(),
    if (conditions.isNotEmpty) 'conditions': conditions,
    'exposure': (exposure ?? OccasionExposure.unknown).wireName,
    'is_stale': isStale,
  };
}

/// Server-resolved wardrobe/catalog/saved-look identity.
class OccasionRecordReference {
  const OccasionRecordReference({required this.kind, required this.recordId});

  /// `'wardrobe'`, `'catalog'`, or `'saved_look'`.
  final String kind;
  final String recordId;

  Map<String, dynamic> toJson() => {'kind': kind, 'record_id': recordId};
}

/// Temporary garment description. Null preserves "unknown": fields are only
/// sent when actually supplied, never defaulted into invented facts.
class OccasionTemporaryItem {
  const OccasionTemporaryItem({
    this.itemId,
    this.name,
    this.category,
    this.subcategory,
    this.role,
    this.colors = const [],
    this.material,
    this.construction,
    this.fit,
    this.silhouette,
    this.detailing,
    this.finish,
    this.coverage,
    this.formalitySignals = const [],
    this.aesthetics = const [],
    this.weatherProtection = const [],
    this.movementEase,
    this.footwearSupport,
    this.preparationMinutes,
    this.alreadyPrepared,
    this.careInstructions = const [],
    this.source = 'request',
    this.owned,
    this.availabilityState,
    this.price,
    this.currency,
    this.requiresPurchase = false,
    this.properties = const {},
  });

  final String? itemId;
  final String? name;
  final String? category;
  final String? subcategory;
  final String? role;
  final List<String> colors;
  final String? material;
  final String? construction;
  final String? fit;
  final String? silhouette;
  final String? detailing;
  final String? finish;
  final String? coverage;
  final List<String> formalitySignals;
  final List<String> aesthetics;
  final List<String> weatherProtection;
  final String? movementEase;
  final String? footwearSupport;
  final int? preparationMinutes;
  final bool? alreadyPrepared;
  final List<String> careInstructions;
  final String source;
  final bool? owned;
  final OccasionAvailabilityState? availabilityState;
  final double? price;
  final String? currency;
  final bool requiresPurchase;
  final Map<String, dynamic> properties;

  Map<String, dynamic> toJson() {
    final currencyWire = _supportedCurrency(currency);
    return {
      if (itemId != null && itemId!.isNotEmpty) 'item_id': itemId,
      if (name != null && name!.isNotEmpty) 'name': name,
      if (category != null && category!.isNotEmpty) 'category': category,
      if (subcategory != null && subcategory!.isNotEmpty)
        'subcategory': subcategory,
      if (role != null && role!.isNotEmpty) 'role': role,
      if (colors.isNotEmpty) 'colors': colors,
      if (material != null && material!.isNotEmpty) 'material': material,
      if (construction != null && construction!.isNotEmpty)
        'construction': construction,
      if (fit != null && fit!.isNotEmpty) 'fit': fit,
      if (silhouette != null && silhouette!.isNotEmpty)
        'silhouette': silhouette,
      if (detailing != null && detailing!.isNotEmpty) 'detailing': detailing,
      if (finish != null && finish!.isNotEmpty) 'finish': finish,
      if (coverage != null && coverage!.isNotEmpty) 'coverage': coverage,
      if (formalitySignals.isNotEmpty) 'formality_signals': formalitySignals,
      if (aesthetics.isNotEmpty) 'aesthetics': aesthetics,
      if (weatherProtection.isNotEmpty) 'weather_protection': weatherProtection,
      if (movementEase != null && movementEase!.isNotEmpty)
        'movement_ease': movementEase,
      if (footwearSupport != null && footwearSupport!.isNotEmpty)
        'footwear_support': footwearSupport,
      if (preparationMinutes != null) 'preparation_minutes': preparationMinutes,
      if (alreadyPrepared != null) 'already_prepared': alreadyPrepared,
      if (careInstructions.isNotEmpty) 'care_instructions': careInstructions,
      'source': source,
      if (owned != null) 'owned': owned,
      if (availabilityState != null)
        'availability_state': availabilityState!.wireName,
      if (price != null) 'price': price!.toDouble(),
      if (currencyWire != null) 'currency': currencyWire,
      'requires_purchase': requiresPurchase,
      if (properties.isNotEmpty) 'properties': properties,
    };
  }
}

class OccasionAlternativeInput {
  const OccasionAlternativeInput({
    required this.alternativeId,
    this.replacesItemIds = const [],
    this.removesItemIds = const [],
    this.addsItems = const [],
    this.addsRecordReferences = const [],
    this.preserves = const [],
    this.conceptualOnly = false,
  });

  final String alternativeId;
  final List<String> replacesItemIds;
  final List<String> removesItemIds;
  final List<OccasionTemporaryItem> addsItems;
  final List<OccasionRecordReference> addsRecordReferences;
  final List<String> preserves;
  final bool conceptualOnly;

  Map<String, dynamic> toJson() => {
    'alternative_id': alternativeId,
    if (replacesItemIds.isNotEmpty) 'replaces_item_ids': replacesItemIds,
    if (removesItemIds.isNotEmpty) 'removes_item_ids': removesItemIds,
    if (addsItems.isNotEmpty)
      'adds_items': [for (final i in addsItems) i.toJson()],
    if (addsRecordReferences.isNotEmpty)
      'adds_record_references': [
        for (final r in addsRecordReferences) r.toJson(),
      ],
    if (preserves.isNotEmpty) 'preserves': preserves,
    'conceptual_only': conceptualOnly,
  };
}

class OccasionMultiContext {
  const OccasionMultiContext({
    required this.contextId,
    this.occasion,
    this.operationalVocabulary,
    this.operationalCode,
    this.activity,
    this.venue,
    this.exposure,
    this.explicitRequirements = const [],
    this.weather,
    this.preparationTimeMinutes,
    this.durationHours,
  });

  final String contextId;
  final String? occasion;
  final String? operationalVocabulary;
  final String? operationalCode;
  final String? activity;
  final String? venue;
  final OccasionExposure? exposure;
  final List<OccasionExplicitRequirement> explicitRequirements;
  final OccasionSelfReportedWeather? weather;
  final int? preparationTimeMinutes;
  final double? durationHours;

  Map<String, dynamic> toJson() => {
    'context_id': contextId,
    if (occasion != null && occasion!.isNotEmpty) 'occasion': occasion,
    if (operationalVocabulary != null && operationalVocabulary!.isNotEmpty)
      'operational_vocabulary': operationalVocabulary,
    if (operationalCode != null && operationalCode!.isNotEmpty)
      'operational_code': operationalCode,
    if (activity != null && activity!.isNotEmpty) 'activity': activity,
    if (venue != null && venue!.isNotEmpty) 'venue': venue,
    if (exposure != null) 'exposure': exposure!.wireName,
    if (explicitRequirements.isNotEmpty)
      'explicit_requirements': [
        for (final r in explicitRequirements) r.toJson(),
      ],
    if (weather != null) 'weather': weather!.toJson(),
    if (preparationTimeMinutes != null)
      'preparation_time_minutes': preparationTimeMinutes,
    if (durationHours != null) 'duration_hours': durationHours!.toDouble(),
  };
}

class OccasionAvailabilityOverride {
  const OccasionAvailabilityOverride({
    required this.itemId,
    required this.availabilityState,
  });

  final String itemId;
  final OccasionAvailabilityState availabilityState;

  Map<String, dynamic> toJson() => {
    'item_id': itemId,
    'availability_state': availabilityState.wireName,
  };
}

class OccasionAnswerInput {
  const OccasionAnswerInput({required this.questionId, required this.value});

  final String questionId;
  final String value;

  Map<String, dynamic> toJson() => {'question_id': questionId, 'value': value};
}

class OccasionGuidanceRequest {
  const OccasionGuidanceRequest({
    this.purpose = OccasionPurpose.completeOutfitEvaluation,
    this.sourceContext,
    this.occasion,
    this.operationalVocabulary,
    this.operationalCode,
    this.activity,
    this.venue,
    this.location,
    this.exposure,
    this.dateOrTime,
    this.culturalOrRegionalContext,
    this.eventId,
    this.allowHistoricalEvent = false,
    this.explicitRequirements = const [],
    this.desiredExpression,
    this.temporaryPracticalRequirements = const [],
    this.weather,
    this.preparationTimeMinutes,
    this.durationHours,
    this.tripDurationDays,
    this.contexts = const [],
    this.recordReferences = const [],
    this.items = const [],
    this.selectedItemIds = const [],
    this.preservedItemIds = const [],
    this.availabilityOverrides = const [],
    this.alternatives = const [],
    this.maxBudget,
    this.budgetCurrency,
    this.budgetScope = OccasionBudgetScope.completeOutfit,
    this.softBudgetCap,
    this.ownedOnly = false,
    this.noPurchase = false,
    this.noAcquisition = false,
  });

  final OccasionPurpose purpose;
  final String? sourceContext;
  final String? occasion;
  final String? operationalVocabulary;
  final String? operationalCode;
  final String? activity;
  final String? venue;
  final String? location;
  final OccasionExposure? exposure;
  final String? dateOrTime;
  final String? culturalOrRegionalContext;
  final String? eventId;
  final bool allowHistoricalEvent;
  final List<OccasionExplicitRequirement> explicitRequirements;
  final String? desiredExpression;
  final List<String> temporaryPracticalRequirements;
  final OccasionSelfReportedWeather? weather;
  final int? preparationTimeMinutes;
  final double? durationHours;
  final int? tripDurationDays;
  final List<OccasionMultiContext> contexts;
  final List<OccasionRecordReference> recordReferences;
  final List<OccasionTemporaryItem> items;
  final List<String> selectedItemIds;
  final List<String> preservedItemIds;
  final List<OccasionAvailabilityOverride> availabilityOverrides;
  final List<OccasionAlternativeInput> alternatives;
  final double? maxBudget;
  final String? budgetCurrency;
  final OccasionBudgetScope budgetScope;
  final double? softBudgetCap;
  final bool ownedOnly;
  final bool noPurchase;
  final bool noAcquisition;

  OccasionGuidanceRequest copyWith({
    OccasionPurpose? purpose,
    String? occasion,
    bool clearOccasion = false,
    OccasionExposure? exposure,
    bool clearExposure = false,
    int? preparationTimeMinutes,
    bool clearPreparationTimeMinutes = false,
    double? durationHours,
    int? tripDurationDays,
    List<OccasionMultiContext>? contexts,
    List<OccasionTemporaryItem>? items,
    List<OccasionRecordReference>? recordReferences,
    List<String>? selectedItemIds,
    List<String>? preservedItemIds,
    List<OccasionAvailabilityOverride>? availabilityOverrides,
    List<OccasionAlternativeInput>? alternatives,
    double? maxBudget,
    bool clearMaxBudget = false,
    String? budgetCurrency,
    OccasionBudgetScope? budgetScope,
    bool? ownedOnly,
    bool? noPurchase,
    bool? noAcquisition,
    OccasionSelfReportedWeather? weather,
    bool clearWeather = false,
    String? desiredExpression,
    List<String>? temporaryPracticalRequirements,
  }) {
    return OccasionGuidanceRequest(
      purpose: purpose ?? this.purpose,
      sourceContext: sourceContext,
      occasion: clearOccasion ? null : (occasion ?? this.occasion),
      operationalVocabulary: operationalVocabulary,
      operationalCode: operationalCode,
      activity: activity,
      venue: venue,
      location: location,
      exposure: clearExposure ? null : (exposure ?? this.exposure),
      dateOrTime: dateOrTime,
      culturalOrRegionalContext: culturalOrRegionalContext,
      eventId: eventId,
      allowHistoricalEvent: allowHistoricalEvent,
      explicitRequirements: explicitRequirements,
      desiredExpression: desiredExpression ?? this.desiredExpression,
      temporaryPracticalRequirements:
          temporaryPracticalRequirements ?? this.temporaryPracticalRequirements,
      weather: clearWeather ? null : (weather ?? this.weather),
      preparationTimeMinutes: clearPreparationTimeMinutes
          ? null
          : (preparationTimeMinutes ?? this.preparationTimeMinutes),
      durationHours: durationHours ?? this.durationHours,
      tripDurationDays: tripDurationDays ?? this.tripDurationDays,
      contexts: contexts ?? this.contexts,
      recordReferences: recordReferences ?? this.recordReferences,
      items: items ?? this.items,
      selectedItemIds: selectedItemIds ?? this.selectedItemIds,
      preservedItemIds: preservedItemIds ?? this.preservedItemIds,
      availabilityOverrides:
          availabilityOverrides ?? this.availabilityOverrides,
      alternatives: alternatives ?? this.alternatives,
      maxBudget: clearMaxBudget ? null : (maxBudget ?? this.maxBudget),
      budgetCurrency: budgetCurrency ?? this.budgetCurrency,
      budgetScope: budgetScope ?? this.budgetScope,
      softBudgetCap: softBudgetCap,
      ownedOnly: ownedOnly ?? this.ownedOnly,
      noPurchase: noPurchase ?? this.noPurchase,
      noAcquisition: noAcquisition ?? this.noAcquisition,
    );
  }

  Map<String, dynamic> toEvaluateJson() {
    final currencyWire = _supportedCurrency(budgetCurrency);
    return {
      'operation': 'evaluate',
      'purpose': purpose.wireName,
      if (sourceContext != null && sourceContext!.isNotEmpty)
        'source_context': sourceContext,
      if (occasion != null && occasion!.isNotEmpty) 'occasion': occasion,
      if (operationalVocabulary != null && operationalVocabulary!.isNotEmpty)
        'operational_vocabulary': operationalVocabulary,
      if (operationalCode != null && operationalCode!.isNotEmpty)
        'operational_code': operationalCode,
      if (activity != null && activity!.isNotEmpty) 'activity': activity,
      if (venue != null && venue!.isNotEmpty) 'venue': venue,
      if (location != null && location!.isNotEmpty) 'location': location,
      if (exposure != null) 'exposure': exposure!.wireName,
      if (dateOrTime != null && dateOrTime!.isNotEmpty)
        'date_or_time': dateOrTime,
      if (culturalOrRegionalContext != null &&
          culturalOrRegionalContext!.isNotEmpty)
        'cultural_or_regional_context': culturalOrRegionalContext,
      if (eventId != null && eventId!.isNotEmpty) 'event_id': eventId,
      'allow_historical_event': allowHistoricalEvent,
      if (explicitRequirements.isNotEmpty)
        'explicit_requirements': [
          for (final r in explicitRequirements) r.toJson(),
        ],
      if (desiredExpression != null && desiredExpression!.isNotEmpty)
        'desired_expression': desiredExpression,
      if (temporaryPracticalRequirements.isNotEmpty)
        'temporary_practical_requirements': temporaryPracticalRequirements,
      if (weather != null) 'weather': weather!.toJson(),
      if (preparationTimeMinutes != null)
        'preparation_time_minutes': preparationTimeMinutes,
      if (durationHours != null) 'duration_hours': durationHours!.toDouble(),
      if (tripDurationDays != null) 'trip_duration_days': tripDurationDays,
      if (contexts.isNotEmpty)
        'contexts': [for (final c in contexts) c.toJson()],
      if (recordReferences.isNotEmpty)
        'record_references': [for (final r in recordReferences) r.toJson()],
      if (items.isNotEmpty) 'items': [for (final i in items) i.toJson()],
      if (selectedItemIds.isNotEmpty) 'selected_item_ids': selectedItemIds,
      if (preservedItemIds.isNotEmpty) 'preserved_item_ids': preservedItemIds,
      if (availabilityOverrides.isNotEmpty)
        'availability_overrides': [
          for (final o in availabilityOverrides) o.toJson(),
        ],
      if (alternatives.isNotEmpty)
        'alternatives': [for (final a in alternatives) a.toJson()],
      if (maxBudget != null) 'max_budget': maxBudget!.toDouble(),
      if (currencyWire != null) 'budget_currency': currencyWire,
      'budget_scope': budgetScope.wireName,
      if (softBudgetCap != null) 'soft_budget_cap': softBudgetCap!.toDouble(),
      'owned_only': ownedOnly,
      'no_purchase': noPurchase,
      'no_acquisition': noAcquisition,
    };
  }

  Map<String, dynamic> toAnswerJson({
    required String continuation,
    required List<OccasionAnswerInput> answers,
    required OccasionAnswerInput answer,
  }) => {
    'operation': 'answer',
    'continuation': continuation,
    'initial': toEvaluateJson(),
    if (answers.isNotEmpty) 'answers': [for (final a in answers) a.toJson()],
    'answer': answer.toJson(),
  };

  Map<String, dynamic> toCorrectJson({
    required Map<String, dynamic> corrections,
    String? itemId,
    String? continuation,
    List<OccasionAnswerInput> answers = const [],
  }) => {
    'operation': 'correct',
    'evaluation': toEvaluateJson(),
    if (itemId != null && itemId.isNotEmpty) 'item_id': itemId,
    'corrections': corrections,
    if (continuation != null && continuation.isNotEmpty)
      'continuation': continuation,
    if (answers.isNotEmpty) 'answers': [for (final a in answers) a.toJson()],
  };

  Map<String, dynamic> toAlternativeJson({
    required List<OccasionAlternativeInput> alternatives,
    String? continuation,
    List<OccasionAnswerInput> answers = const [],
  }) => {
    'operation': 'alternative',
    'evaluation': toEvaluateJson(),
    'alternatives': [for (final a in alternatives) a.toJson()],
    if (continuation != null && continuation.isNotEmpty)
      'continuation': continuation,
    if (answers.isNotEmpty) 'answers': [for (final a in answers) a.toJson()],
  };

  String get fingerprint => jsonEncode(toEvaluateJson());
}

// ---------------------------------------------------------------------------
// Response
// ---------------------------------------------------------------------------

class OccasionGuidanceFinding {
  const OccasionGuidanceFinding({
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

  factory OccasionGuidanceFinding.fromJson(Map<String, dynamic> json) =>
      OccasionGuidanceFinding(
        subject: _text(json['subject']),
        status: _text(json['status']),
        statement: _text(json['statement']),
        conditions: _strings(json['conditions']),
        limitations: _strings(json['limitations']),
      );
}

class OccasionSubjectDimension {
  const OccasionSubjectDimension({
    required this.key,
    required this.status,
    required this.findings,
    this.conditions = const [],
    this.limitations = const [],
  });

  final String key;
  final String status;
  final List<OccasionGuidanceFinding> findings;
  final List<String> conditions;
  final List<String> limitations;

  factory OccasionSubjectDimension.fromJson(
    String key,
    Map<String, dynamic> json,
  ) => OccasionSubjectDimension(
    key: key,
    status: _text(json['status']),
    findings: [
      for (final v in _list(json['findings']))
        OccasionGuidanceFinding.fromJson(_map(v)),
    ],
    conditions: _strings(json['conditions']),
    limitations: _strings(json['limitations']),
  );
}

class OccasionPracticalConflict {
  const OccasionPracticalConflict({
    required this.statement,
    this.category = '',
    this.severity = '',
    this.resolutionNote = '',
  });

  final String statement;
  final String category;
  final String severity;
  final String resolutionNote;

  factory OccasionPracticalConflict.fromJson(Map<String, dynamic> json) =>
      OccasionPracticalConflict(
        statement: _text(json['statement']),
        category: _text(json['category']),
        severity: _text(json['severity']),
        resolutionNote: _text(json['resolution_note']),
      );
}

class OccasionOwnershipEvidence {
  const OccasionOwnershipEvidence({
    required this.itemId,
    required this.statement,
  });

  final String itemId;
  final String statement;

  factory OccasionOwnershipEvidence.fromJson(Map<String, dynamic> json) =>
      OccasionOwnershipEvidence(
        itemId: _text(json['item_id']),
        statement: _text(json['statement']),
      );
}

class OccasionAlternativeEvaluation {
  const OccasionAlternativeEvaluation({
    required this.alternativeId,
    required this.kind,
    required this.status,
    this.conceptualOnly = false,
    this.preservedItems = const [],
    this.replacedItems = const [],
    this.addedItems = const [],
    this.removedItems = const [],
    this.improvements = const [],
    this.remainingLimitations = const [],
  });

  final String alternativeId;
  final String kind;
  final String status;
  final bool conceptualOnly;
  final List<String> preservedItems;
  final List<String> replacedItems;
  final List<String> addedItems;
  final List<String> removedItems;
  final List<String> improvements;
  final List<String> remainingLimitations;

  bool get isConceptual => conceptualOnly;

  factory OccasionAlternativeEvaluation.fromJson(Map<String, dynamic> json) =>
      OccasionAlternativeEvaluation(
        alternativeId: _text(json['alternative_id']),
        kind: _text(json['kind']),
        status: _text(json['status']),
        conceptualOnly: json['conceptual_only'] == true,
        preservedItems: _strings(json['preserved_items']),
        replacedItems: _strings(json['replaced_items']),
        addedItems: _strings(json['added_items']),
        removedItems: _strings(json['removed_items']),
        improvements: _strings(json['actual_improvement']),
        remainingLimitations: _strings(json['remaining_limitations']),
      );
}

class OccasionClarificationQuestion {
  const OccasionClarificationQuestion({
    required this.questionId,
    required this.prompt,
    required this.reason,
    required this.kind,
    this.affects = const [],
    this.options = const [],
  });

  final String questionId;
  final String prompt;
  final String reason;
  final String kind;
  final List<String> affects;
  final List<String> options;

  bool get isSupported =>
      questionId.isNotEmpty && (kind != 'choice' || options.isNotEmpty);

  factory OccasionClarificationQuestion.fromJson(Map<String, dynamic> json) =>
      OccasionClarificationQuestion(
        questionId: _text(json['question_id']),
        prompt: _text(json['prompt']),
        reason: _text(json['reason']),
        kind: _text(json['kind'], fallback: 'text'),
        affects: _strings(json['affects']),
        options: _strings(json['options']),
      );
}

class OccasionUserModelConsumption {
  const OccasionUserModelConsumption({
    required this.subject,
    required this.field,
    required this.classification,
  });

  final String subject;
  final String field;
  final String classification;

  factory OccasionUserModelConsumption.fromJson(Map<String, dynamic> json) =>
      OccasionUserModelConsumption(
        subject: _text(json['subject']),
        field: _text(json['field']),
        classification: _text(json['classification']),
      );
}

class OccasionGuidanceResult {
  const OccasionGuidanceResult({
    required this.contractVersion,
    required this.evaluationVersion,
    required this.evaluationPurpose,
    required this.status,
    required this.summary,
    this.sourceContext,
    this.operationalMappingStatus,
    this.resolvedOccasionDisplay,
    this.subjectFindings = const {},
    this.suitabilityStatements = const [],
    this.practicalStatements = const [],
    this.conflicts = const [],
    this.conditionalLimitations = const [],
    this.budgetStatements = const [],
    this.currency,
    this.ownershipEvidence = const [],
    this.alternativeEvaluations = const [],
    this.preservedItemIds = const [],
    this.missingEssential = const [],
    this.missingOptional = const [],
    this.questions = const [],
    this.userModelConsumption = const [],
    this.contextualScope = const {},
    this.customerEligible = false,
  });

  final String contractVersion;
  final String evaluationVersion;
  final String evaluationPurpose;
  final OccasionGuidanceStatus status;
  final String summary;
  final String? sourceContext;
  final String? operationalMappingStatus;
  final String? resolvedOccasionDisplay;
  final Map<String, OccasionSubjectDimension> subjectFindings;
  final List<String> suitabilityStatements;
  final List<String> practicalStatements;
  final List<OccasionPracticalConflict> conflicts;
  final List<String> conditionalLimitations;
  final List<String> budgetStatements;
  final String? currency;
  final List<OccasionOwnershipEvidence> ownershipEvidence;
  final List<OccasionAlternativeEvaluation> alternativeEvaluations;
  final List<String> preservedItemIds;
  final List<String> missingEssential;
  final List<String> missingOptional;
  final List<OccasionClarificationQuestion> questions;
  final List<OccasionUserModelConsumption> userModelConsumption;
  final Map<String, dynamic> contextualScope;
  final bool customerEligible;

  bool get isUnavailable =>
      status == OccasionGuidanceStatus.knowledgeUnavailable;

  bool get isSupportedOrConditional =>
      status == OccasionGuidanceStatus.supported ||
      status == OccasionGuidanceStatus.supportedWithConditions;

  /// Supported practical statements across suitability + budget subjects.
  List<String> get supportedStatements => [
    ...suitabilityStatements,
    for (final dim in subjectFindings.values)
      if (dim.status == 'supported' ||
          dim.status == 'supported_with_conditions')
        for (final f in dim.findings)
          if (f.statement.isNotEmpty &&
              f.status != OccasionGuidanceStatus.knowledgeUnavailable.wireName)
            f.statement,
  ];

  List<String> get allLimitations => [
    ...conditionalLimitations,
    for (final dim in subjectFindings.values) ...dim.limitations,
    for (final alt in alternativeEvaluations) ...alt.remainingLimitations,
  ];

  factory OccasionGuidanceResult.fromJson(Map<String, dynamic> json) {
    if (json['contract_version'] != kOccasionGuidanceContractVersion ||
        json['result_type'] != kOccasionGuidanceResultType) {
      throw const FormatException('Unexpected occasion guidance contract.');
    }
    final subjects = <String, OccasionSubjectDimension>{};
    _map(json['subject_findings']).forEach((key, value) {
      subjects[key] = OccasionSubjectDimension.fromJson(key, _map(value));
    });
    final resolved = _map(json['resolved_occasion']);
    final missing = _map(json['missing_information']);
    final eligibility = _map(json['knowledge_eligibility_state']);
    final budgetDim = _map(json['budget_findings']);

    List<String> statementsOf(Object? raw) => [
      for (final v in _list(raw)) _map(v)['statement'] as String? ?? '',
    ].where((s) => s.trim().isNotEmpty).toList(growable: false);

    return OccasionGuidanceResult(
      contractVersion: _text(json['contract_version']),
      evaluationVersion: _text(json['evaluation_version']),
      evaluationPurpose: _text(json['evaluation_purpose']),
      status: OccasionGuidanceStatus.parse(_text(json['overall_status'])),
      summary: _text(json['summary']),
      sourceContext: _nullableText(json['source_context']),
      operationalMappingStatus: _nullableText(
        json['operational_mapping_status'],
      ),
      resolvedOccasionDisplay:
          _nullableText(resolved['query']) ??
          _nullableText(resolved['canonical_id']),
      subjectFindings: subjects,
      suitabilityStatements: statementsOf(
        json['contextual_suitability_findings'],
      ),
      practicalStatements: statementsOf(json['practical_feasibility_findings']),
      conflicts: [
        for (final v in _list(json['conflicts']))
          OccasionPracticalConflict.fromJson(_map(v)),
      ].where((c) => c.statement.isNotEmpty).toList(growable: false),
      conditionalLimitations: _strings(json['conditional_limitations']),
      budgetStatements: statementsOf(budgetDim['findings']),
      currency: _nullableText(json['currency']),
      ownershipEvidence: [
        for (final v in _list(json['ownership_and_availability_evidence']))
          OccasionOwnershipEvidence.fromJson(_map(v)),
      ],
      alternativeEvaluations: [
        for (final v in _list(json['actual_alternative_evaluations']))
          OccasionAlternativeEvaluation.fromJson(_map(v)),
      ],
      preservedItemIds: _strings(json['preserved_item_identities']),
      missingEssential: _strings(missing['essential']),
      missingOptional: _strings(missing['optional']),
      questions: [
        for (final v in _list(json['clarification_questions']))
          OccasionClarificationQuestion.fromJson(_map(v)),
      ],
      userModelConsumption: [
        for (final v in _list(json['user_model_consumption']))
          OccasionUserModelConsumption.fromJson(_map(v)),
      ],
      contextualScope: _map(json['contextual_information_scope']),
      customerEligible: eligibility['customer_eligible'] == true,
    );
  }
}

enum OccasionGuidanceFailureKind {
  network,
  invalidResponse,
  expired,
  invalidAnswer,
  notFound,
  sessionChanged,
}

class OccasionGuidanceFailure {
  const OccasionGuidanceFailure(this.kind);

  final OccasionGuidanceFailureKind kind;

  String get message => switch (kind) {
    OccasionGuidanceFailureKind.network =>
      'Could not reach occasion guidance right now. Check your connection and try again.',
    OccasionGuidanceFailureKind.invalidResponse =>
      'The occasion guidance response could not be read. Try again.',
    OccasionGuidanceFailureKind.expired =>
      'This check expired. Start a fresh check to continue.',
    OccasionGuidanceFailureKind.invalidAnswer =>
      'That answer was not accepted. Choose a listed option or try again.',
    OccasionGuidanceFailureKind.notFound =>
      'One of the referenced items could not be verified for this account.',
    OccasionGuidanceFailureKind.sessionChanged =>
      'Your sign-in changed. Start a fresh occasion check.',
  };

  bool get canRestart => switch (kind) {
    OccasionGuidanceFailureKind.expired ||
    OccasionGuidanceFailureKind.invalidAnswer ||
    OccasionGuidanceFailureKind.sessionChanged ||
    OccasionGuidanceFailureKind.network ||
    OccasionGuidanceFailureKind.invalidResponse ||
    OccasionGuidanceFailureKind.notFound => true,
  };
}

class OccasionGuidanceOutcome {
  const OccasionGuidanceOutcome({this.result, this.continuation, this.failure});

  final OccasionGuidanceResult? result;
  final String? continuation;
  final OccasionGuidanceFailure? failure;
}

Map<String, dynamic> _map(Object? value) =>
    value is Map ? Map<String, dynamic>.from(value) : const {};

List<dynamic> _list(Object? value) => value is List ? value : const [];

String _text(Object? value, {String fallback = ''}) =>
    value is String && value.isNotEmpty ? value : fallback;

String? _nullableText(Object? value) =>
    value is String && value.isNotEmpty ? value : null;

List<String> _strings(Object? value) => [
  for (final entry in _list(value))
    if (entry is String && entry.isNotEmpty) entry,
];
