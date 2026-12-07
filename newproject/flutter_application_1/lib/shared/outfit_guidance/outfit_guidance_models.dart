import 'dart:convert';

/// Typed client models for the accepted K11.3 outfit-guidance contract.
///
/// Matches `backend/app/api/routers/outfit_guidance.py` (`k11.3.v1` / `k11.2.v1`).
/// Unknown statuses and unsupported contracts fail closed. Raw claim IDs and
/// evidence JSON are parsed for contract integrity but never surfaced as
/// ordinary customer-facing content.
const String kOutfitGuidanceContractVersion = 'k11.3.v1';
const String kOutfitGuidanceEvaluationVersion = 'k11.2.v1';
const String kOutfitGuidanceResultType = 'outfit_guidance';

enum OutfitGuidanceStatus {
  supported('supported', 'Supported'),
  supportedWithConditions(
    'supported_with_conditions',
    'Supported with conditions',
  ),
  needsInformation('needs_information', 'More information needed'),
  conflict('conflict', 'Preference decision needed'),
  blocked('blocked', 'Blocked by a requirement'),
  noAlternative('no_alternative', 'No suitable alternative'),
  knowledgeUnavailable('knowledge_unavailable', 'Not available yet');

  const OutfitGuidanceStatus(this.wireName, this.label);

  final String wireName;
  final String label;

  static OutfitGuidanceStatus parse(String value) {
    for (final status in values) {
      if (status.wireName == value) return status;
    }
    throw FormatException('Unsupported outfit guidance status: $value');
  }
}

enum OutfitOwnershipState {
  verifiedOwned('verified_owned', 'Owned (verified)'),
  selfReportedOwned('self_reported_owned', 'Self-reported owned'),
  illustrative('illustrative', 'Illustrative example'),
  catalog('catalog', 'Catalog item'),
  unowned('unowned', 'Not owned'),
  unknown('unknown', 'Ownership unknown');

  const OutfitOwnershipState(this.wireName, this.label);

  final String wireName;
  final String label;

  static OutfitOwnershipState parse(String? value) {
    if (value == null || value.isEmpty) return OutfitOwnershipState.unknown;
    for (final state in values) {
      if (state.wireName == value) return state;
    }
    return OutfitOwnershipState.unknown;
  }
}

enum OutfitOperation {
  evaluate('evaluate'),
  answer('answer'),
  correct('correct'),
  alternative('alternative');

  const OutfitOperation(this.wireName);
  final String wireName;
}

class OutfitMeasurementInput {
  const OutfitMeasurementInput({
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

/// One garment or outfit piece submitted in `current_items`.
///
/// Preserves null vs false vs true for [owned] and [available], and null vs 0
/// for [price]. Never fabricates product IDs or ownership.
class OutfitItemInput {
  const OutfitItemInput({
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
    this.owned,
    this.available,
    this.price,
    this.currency,
    this.source = 'request',
    this.role,
    this.informationState = 'unknown',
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
  final List<OutfitMeasurementInput> measurements;
  final bool? stretch;
  final Map<String, dynamic> properties;
  final bool? owned;
  final bool? available;
  final double? price;
  final String? currency;
  final String source;
  final String? role;
  final String informationState;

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
      'measurements': [for (final m in measurements) m.toJson()],
    if (stretch != null) 'stretch': stretch,
    if (properties.isNotEmpty) 'properties': properties,
    if (owned != null) 'owned': owned,
    if (available != null) 'available': available,
    if (price != null) 'price': price,
    if (currency != null) 'currency': currency,
    'source': source,
    if (role != null) 'role': role,
    'information_state': informationState,
  };
}

class OutfitRecordReference {
  const OutfitRecordReference({required this.kind, required this.id});

  /// Valid kinds: `warehouse`, `wardrobe`, `catalog`, `saved_look`,
  /// `saved_outfit`, `generated_outfit`.
  final String kind;
  final String id;

  Map<String, dynamic> toJson() => {'kind': kind, 'id': id};
}

class OutfitAlternativeInput {
  const OutfitAlternativeInput({
    required this.alternativeId,
    this.kind = 'replacement',
    this.item,
    this.itemReference,
    this.replacesItemId,
    this.removesItemId,
    this.preserve = const [],
    this.tradeoffs = const [],
    this.changes = const [],
  });

  final String kind;
  final String alternativeId;
  final OutfitItemInput? item;
  final OutfitRecordReference? itemReference;
  final String? replacesItemId;
  final String? removesItemId;
  final List<String> preserve;
  final List<String> tradeoffs;
  final List<String> changes;

  Map<String, dynamic> toJson() => {
    'kind': kind,
    'alternative_id': alternativeId,
    if (item != null) 'item': item!.toJson(),
    if (itemReference != null) 'item_reference': itemReference!.toJson(),
    if (replacesItemId != null) 'replaces_item_id': replacesItemId,
    if (removesItemId != null) 'removes_item_id': removesItemId,
    if (preserve.isNotEmpty) 'preserve': preserve,
    if (tradeoffs.isNotEmpty) 'tradeoffs': tradeoffs,
    if (changes.isNotEmpty) 'changes': changes,
  };
}

class OutfitCorrectionChanges {
  const OutfitCorrectionChanges({
    this.name,
    this.category,
    this.subcategory,
    this.construction,
    this.fit,
    this.fitConfidence,
    this.silhouette,
    this.material,
    this.textile,
    this.pattern,
    this.color,
    this.sizeLabel,
    this.measurements,
    this.stretch,
    this.properties,
    this.role,
    this.informationState,
  });

  final String? name;
  final String? category;
  final String? subcategory;
  final List<String>? construction;
  final String? fit;
  final double? fitConfidence;
  final String? silhouette;
  final String? material;
  final String? textile;
  final String? pattern;
  final String? color;
  final String? sizeLabel;
  final List<OutfitMeasurementInput>? measurements;
  final bool? stretch;
  final Map<String, dynamic>? properties;
  final String? role;
  final String? informationState;

  Map<String, dynamic> toJson() => {
    if (name != null) 'name': name,
    if (category != null) 'category': category,
    if (subcategory != null) 'subcategory': subcategory,
    if (construction != null) 'construction': construction,
    if (fit != null) 'fit': fit,
    if (fitConfidence != null) 'fit_confidence': fitConfidence,
    if (silhouette != null) 'silhouette': silhouette,
    if (material != null) 'material': material,
    if (textile != null) 'textile': textile,
    if (pattern != null) 'pattern': pattern,
    if (color != null) 'color': color,
    if (sizeLabel != null) 'size_label': sizeLabel,
    if (measurements != null)
      'measurements': [for (final m in measurements!) m.toJson()],
    if (stretch != null) 'stretch': stretch,
    if (properties != null) 'properties': properties,
    if (role != null) 'role': role,
    if (informationState != null) 'information_state': informationState,
  };
}

class OutfitCorrection {
  const OutfitCorrection({required this.itemId, required this.changes});

  final String itemId;
  final OutfitCorrectionChanges changes;

  Map<String, dynamic> toJson() => {
    'item_id': itemId,
    'changes': changes.toJson(),
  };
}

class OutfitAnswer {
  const OutfitAnswer({required this.questionId, required this.value});

  final String questionId;
  final String value;

  Map<String, dynamic> toJson() => {'question_id': questionId, 'value': value};
}

class OutfitFeedbackEventInput {
  const OutfitFeedbackEventInput({
    required this.eventType,
    this.itemIds = const [],
    this.combinationItemIds = const [],
    this.occasion,
    this.dimension,
    this.correction = false,
    this.reversal = false,
    this.value,
    this.attribution,
  });

  final String eventType;
  final List<String> itemIds;
  final List<String> combinationItemIds;
  final String? occasion;
  final String? dimension;
  final bool correction;
  final bool reversal;
  final String? value;
  final String? attribution;

  Map<String, dynamic> toJson() => {
    'event_type': eventType,
    if (itemIds.isNotEmpty) 'item_ids': itemIds,
    if (combinationItemIds.isNotEmpty)
      'combination_item_ids': combinationItemIds,
    if (occasion != null) 'occasion': occasion,
    if (dimension != null) 'dimension': dimension,
    'correction': correction,
    'reversal': reversal,
    if (value != null) 'value': value,
    if (attribution != null) 'attribution': attribution,
  };
}

class OutfitGuidanceRequest {
  const OutfitGuidanceRequest({
    this.operation = OutfitOperation.evaluate,
    this.sourceContext,
    this.featureContext,
    this.currentItems = const [],
    this.references = const [],
    this.formulaId,
    this.desiredDirection,
    this.desiredOutcome,
    this.desiredChanges = const [],
    this.preserve = const [],
    this.acceptableTradeoffs = const [],
    this.priority,
    this.successCriteria = const [],
    this.pinnedItemIds = const [],
    this.selectedItemIds = const [],
    this.preservedItemIds = const [],
    this.occasion,
    this.dressRequirements = const [],
    this.comfortRequirements = const [],
    this.practicalRestrictions,
    this.appearanceBoundaries,
    this.temporaryRequirements = const [],
    this.hardRequirements = const [],
    this.noPurchase = false,
    this.ownedOnly = false,
    this.minBudget,
    this.maxBudget,
    this.budgetCurrency,
    this.colorExclusions = const [],
    this.excludedMaterials = const [],
    this.excludedGarmentCategories = const [],
    this.weatherContext,
    this.palette,
    this.feedbackEvents = const [],
    this.alternatives = const [],
    this.alternative,
    this.answer,
    this.correction,
  });

  final OutfitOperation operation;
  final String? sourceContext;
  final String? featureContext;
  final List<OutfitItemInput> currentItems;
  final List<OutfitRecordReference> references;
  final String? formulaId;
  final String? desiredDirection;
  final String? desiredOutcome;
  final List<String> desiredChanges;
  final List<String> preserve;
  final List<String> acceptableTradeoffs;
  final String? priority;
  final List<String> successCriteria;
  final List<String> pinnedItemIds;
  final List<String> selectedItemIds;
  final List<String> preservedItemIds;
  final String? occasion;
  final List<String> dressRequirements;
  final List<String> comfortRequirements;
  final String? practicalRestrictions;
  final String? appearanceBoundaries;
  final List<String> temporaryRequirements;
  final List<String> hardRequirements;
  final bool noPurchase;
  final bool ownedOnly;
  final double? minBudget;
  final double? maxBudget;
  final String? budgetCurrency;
  final List<String> colorExclusions;
  final List<String> excludedMaterials;
  final List<String> excludedGarmentCategories;
  final String? weatherContext;
  final String? palette;
  final List<OutfitFeedbackEventInput> feedbackEvents;
  final List<OutfitAlternativeInput> alternatives;
  final OutfitAlternativeInput? alternative;
  final OutfitAnswer? answer;
  final OutfitCorrection? correction;

  String get fingerprint => jsonEncode(toJson());

  OutfitGuidanceRequest copyWith({
    OutfitOperation? operation,
    String? desiredDirection,
    bool clearDesiredDirection = false,
    List<String>? desiredChanges,
    List<String>? pinnedItemIds,
    List<String>? preservedItemIds,
    bool? noPurchase,
    bool? ownedOnly,
    OutfitAlternativeInput? alternative,
    bool clearAlternative = false,
    OutfitAnswer? answer,
    bool clearAnswer = false,
    OutfitCorrection? correction,
    bool clearCorrection = false,
  }) {
    return OutfitGuidanceRequest(
      operation: operation ?? this.operation,
      sourceContext: sourceContext,
      featureContext: featureContext,
      currentItems: currentItems,
      references: references,
      formulaId: formulaId,
      desiredDirection: clearDesiredDirection
          ? null
          : (desiredDirection ?? this.desiredDirection),
      desiredOutcome: desiredOutcome,
      desiredChanges: desiredChanges ?? this.desiredChanges,
      preserve: preserve,
      acceptableTradeoffs: acceptableTradeoffs,
      priority: priority,
      successCriteria: successCriteria,
      pinnedItemIds: pinnedItemIds ?? this.pinnedItemIds,
      selectedItemIds: selectedItemIds,
      preservedItemIds: preservedItemIds ?? this.preservedItemIds,
      occasion: occasion,
      dressRequirements: dressRequirements,
      comfortRequirements: comfortRequirements,
      practicalRestrictions: practicalRestrictions,
      appearanceBoundaries: appearanceBoundaries,
      temporaryRequirements: temporaryRequirements,
      hardRequirements: hardRequirements,
      noPurchase: noPurchase ?? this.noPurchase,
      ownedOnly: ownedOnly ?? this.ownedOnly,
      minBudget: minBudget,
      maxBudget: maxBudget,
      budgetCurrency: budgetCurrency,
      colorExclusions: colorExclusions,
      excludedMaterials: excludedMaterials,
      excludedGarmentCategories: excludedGarmentCategories,
      weatherContext: weatherContext,
      palette: palette,
      feedbackEvents: feedbackEvents,
      alternatives: alternatives,
      alternative: clearAlternative ? null : (alternative ?? this.alternative),
      answer: clearAnswer ? null : (answer ?? this.answer),
      correction: clearCorrection ? null : (correction ?? this.correction),
    );
  }

  Map<String, dynamic> toJson() => {
    'contract_version': kOutfitGuidanceContractVersion,
    'operation': operation.wireName,
    if (sourceContext != null) 'source_context': sourceContext,
    if (featureContext != null) 'feature_context': featureContext,
    if (currentItems.isNotEmpty)
      'current_items': [for (final item in currentItems) item.toJson()],
    if (references.isNotEmpty)
      'references': [for (final ref in references) ref.toJson()],
    if (formulaId != null) 'formula_id': formulaId,
    if (desiredDirection != null) 'desired_direction': desiredDirection,
    if (desiredOutcome != null) 'desired_outcome': desiredOutcome,
    if (desiredChanges.isNotEmpty) 'desired_changes': desiredChanges,
    if (preserve.isNotEmpty) 'preserve': preserve,
    if (acceptableTradeoffs.isNotEmpty)
      'acceptable_tradeoffs': acceptableTradeoffs,
    if (priority != null) 'priority': priority,
    if (successCriteria.isNotEmpty) 'success_criteria': successCriteria,
    if (pinnedItemIds.isNotEmpty) 'pinned_item_ids': pinnedItemIds,
    if (selectedItemIds.isNotEmpty) 'selected_item_ids': selectedItemIds,
    if (preservedItemIds.isNotEmpty) 'preserved_item_ids': preservedItemIds,
    if (occasion != null) 'occasion': occasion,
    if (dressRequirements.isNotEmpty) 'dress_requirements': dressRequirements,
    if (comfortRequirements.isNotEmpty)
      'comfort_requirements': comfortRequirements,
    if (practicalRestrictions != null)
      'practical_restrictions': practicalRestrictions,
    if (appearanceBoundaries != null)
      'appearance_boundaries': appearanceBoundaries,
    if (temporaryRequirements.isNotEmpty)
      'temporary_requirements': temporaryRequirements,
    if (hardRequirements.isNotEmpty) 'hard_requirements': hardRequirements,
    'no_purchase': noPurchase,
    'owned_only': ownedOnly,
    if (minBudget != null) 'min_budget': minBudget,
    if (maxBudget != null) 'max_budget': maxBudget,
    if (budgetCurrency != null) 'budget_currency': budgetCurrency,
    if (colorExclusions.isNotEmpty) 'color_exclusions': colorExclusions,
    if (excludedMaterials.isNotEmpty) 'excluded_materials': excludedMaterials,
    if (excludedGarmentCategories.isNotEmpty)
      'excluded_garment_categories': excludedGarmentCategories,
    if (weatherContext != null) 'weather_context': weatherContext,
    if (palette != null) 'palette': palette,
    if (feedbackEvents.isNotEmpty)
      'feedback_events': [for (final event in feedbackEvents) event.toJson()],
    if (alternatives.isNotEmpty)
      'alternatives': [for (final alt in alternatives) alt.toJson()],
    if (alternative != null) 'alternative': alternative!.toJson(),
    if (answer != null) 'answer': answer!.toJson(),
    if (correction != null) 'correction': correction!.toJson(),
  };
}

class OutfitFinding {
  const OutfitFinding({
    required this.subject,
    required this.status,
    required this.statement,
    this.claimRefs = const [],
    this.evidenceRefs = const [],
    this.conditions = const [],
    this.limitations = const [],
  });

  final String subject;
  final String status;
  final String statement;
  final List<Map<String, dynamic>> claimRefs;
  final List<Map<String, dynamic>> evidenceRefs;
  final List<String> conditions;
  final List<String> limitations;

  bool get isVisibleCustomerFinding =>
      status != 'knowledge_unavailable' &&
      status != 'evidence_insufficient' &&
      statement.trim().isNotEmpty;

  factory OutfitFinding.fromJson(Map<String, dynamic> json) {
    return OutfitFinding(
      subject: json['subject'] as String? ?? '',
      status: json['status'] as String? ?? '',
      statement: json['statement'] as String? ?? '',
      claimRefs: _mapList(json['claim_refs']),
      evidenceRefs: _mapList(json['evidence_refs']),
      conditions: _stringList(json['conditions']),
      limitations: _stringList(json['limitations']),
    );
  }
}

class OutfitDimension {
  const OutfitDimension({
    required this.status,
    this.findings = const [],
    this.conditions = const [],
    this.limitations = const [],
    this.claimRefs = const [],
    this.evidenceRefs = const [],
  });

  final String status;
  final List<OutfitFinding> findings;
  final List<String> conditions;
  final List<String> limitations;
  final List<Map<String, dynamic>> claimRefs;
  final List<Map<String, dynamic>> evidenceRefs;

  factory OutfitDimension.fromJson(Map<String, dynamic> json) {
    return OutfitDimension(
      status: json['status'] as String? ?? '',
      findings: [
        for (final item in _mapList(json['findings']))
          OutfitFinding.fromJson(item),
      ],
      conditions: _stringList(json['conditions']),
      limitations: _stringList(json['limitations']),
      claimRefs: _mapList(json['claim_refs']),
      evidenceRefs: _mapList(json['evidence_refs']),
    );
  }
}

class OutfitQuestion {
  const OutfitQuestion({
    required this.questionId,
    required this.prompt,
    required this.reason,
    this.affects = const [],
    required this.kind,
    this.options = const [],
  });

  final String questionId;
  final String prompt;
  final String reason;
  final List<String> affects;
  final String kind;
  final List<String> options;

  bool get isSupported =>
      questionId.trim().isNotEmpty &&
      prompt.trim().isNotEmpty &&
      (kind == 'choice' || kind == 'select' ? options.isNotEmpty : true);

  factory OutfitQuestion.fromJson(Map<String, dynamic> json) {
    return OutfitQuestion(
      questionId: json['question_id'] as String? ?? '',
      prompt: json['prompt'] as String? ?? '',
      reason: json['reason'] as String? ?? '',
      affects: _stringList(json['affects']),
      kind: json['kind'] as String? ?? 'text',
      options: _stringList(json['options']),
    );
  }
}

class OutfitAlternativeResult {
  const OutfitAlternativeResult({
    required this.alternativeId,
    required this.kind,
    required this.status,
    this.changes = const [],
    this.preserves = const [],
    this.tradeoffs = const [],
    this.unresolvedRequirements = const [],
    this.conflicts = const [],
    this.claimRefs = const [],
    this.evidenceRefs = const [],
    this.evaluation,
  });

  final String alternativeId;
  final String kind;
  final String status;
  final List<String> changes;
  final List<String> preserves;
  final List<String> tradeoffs;
  final List<String> unresolvedRequirements;
  final List<String> conflicts;
  final List<Map<String, dynamic>> claimRefs;
  final List<Map<String, dynamic>> evidenceRefs;
  final Map<String, dynamic>? evaluation;

  bool get isApplied =>
      status == 'supported' || status == 'supported_with_conditions';

  factory OutfitAlternativeResult.fromJson(Map<String, dynamic> json) {
    return OutfitAlternativeResult(
      alternativeId: json['alternative_id'] as String? ?? '',
      kind: json['kind'] as String? ?? '',
      status: json['status'] as String? ?? '',
      changes: _stringList(json['changes']),
      preserves: _stringList(json['preserves']),
      tradeoffs: _stringList(json['tradeoffs']),
      unresolvedRequirements: _stringList(json['unresolved_requirements']),
      conflicts: _stringList(json['conflicts']),
      claimRefs: _mapList(json['claim_refs']),
      evidenceRefs: _mapList(json['evidence_refs']),
      evaluation: json['evaluation'] is Map
          ? Map<String, dynamic>.from(json['evaluation'] as Map)
          : null,
    );
  }
}

class OutfitSourceOwnership {
  const OutfitSourceOwnership({
    this.itemId,
    this.name,
    this.source,
    required this.ownershipState,
    this.owned,
    this.available,
    this.price,
    this.currency,
  });

  final String? itemId;
  final String? name;
  final String? source;
  final OutfitOwnershipState ownershipState;
  final bool? owned;
  final bool? available;
  final double? price;
  final String? currency;

  factory OutfitSourceOwnership.fromJson(Map<String, dynamic> json) {
    final rawOwnership =
        json['ownership_state'] as String? ??
        json['ownership'] as String? ??
        json['status'] as String?;
    final rawOwned = json['owned'];
    final rawAvailable = json['available'];
    final rawPrice = json['price'];
    return OutfitSourceOwnership(
      itemId: json['item_id'] as String?,
      name: json['name'] as String?,
      source: json['source'] as String?,
      ownershipState: OutfitOwnershipState.parse(rawOwnership),
      owned: rawOwned is bool ? rawOwned : null,
      available: rawAvailable is bool ? rawAvailable : null,
      price: rawPrice is num ? rawPrice.toDouble() : null,
      currency: json['currency'] as String?,
    );
  }
}

class OutfitTransformationItem {
  const OutfitTransformationItem({
    this.itemId,
    this.name,
    this.category,
    this.role,
    this.source,
    this.owned,
    this.available,
    this.price,
    this.currency,
  });

  final String? itemId;
  final String? name;
  final String? category;
  final String? role;
  final String? source;
  final bool? owned;
  final bool? available;
  final double? price;
  final String? currency;

  String get displayLabel => name ?? category ?? itemId ?? 'Outfit piece';

  factory OutfitTransformationItem.fromJson(Map<String, dynamic> json) {
    final rawPrice = json['price'];
    return OutfitTransformationItem(
      itemId: json['item_id'] as String?,
      name: json['name'] as String?,
      category: json['category'] as String?,
      role: json['role'] as String?,
      source: json['source'] as String?,
      owned: json['owned'] is bool ? json['owned'] as bool : null,
      available: json['available'] is bool ? json['available'] as bool : null,
      price: rawPrice is num ? rawPrice.toDouble() : null,
      currency: json['currency'] as String?,
    );
  }
}

class OutfitTransformationReport {
  const OutfitTransformationReport({
    this.added = const [],
    this.removed = const [],
    this.replaced = const [],
    this.preserved = const [],
    this.addedItemIds = const [],
    this.removedItemIds = const [],
    this.replacedItemIds = const [],
    this.replacementItemIds = const [],
    this.preservedItemIds = const [],
    this.unchangedItemIds = const [],
    this.protectedItemIds = const [],
    this.unresolvedRequirements = const [],
    this.applied = false,
  });

  final List<OutfitTransformationItem> added;
  final List<OutfitTransformationItem> removed;
  final List<Map<String, dynamic>> replaced;
  final List<OutfitTransformationItem> preserved;
  final List<String> addedItemIds;
  final List<String> removedItemIds;
  final List<String> replacedItemIds;
  final List<String> replacementItemIds;
  final List<String> preservedItemIds;
  final List<String> unchangedItemIds;
  final List<String> protectedItemIds;
  final List<String> unresolvedRequirements;
  final bool applied;

  bool get isEmpty =>
      added.isEmpty &&
      removed.isEmpty &&
      replaced.isEmpty &&
      preserved.isEmpty &&
      unresolvedRequirements.isEmpty;

  /// Human-readable `old -> new` labels preserving actual replacement identity.
  List<String> get replacedLabels {
    return [for (final entry in replaced) _formatReplacedEntry(entry)];
  }

  static String _formatReplacedEntry(Map<String, dynamic> entry) {
    final removedMap = entry['removed'] is Map
        ? Map<String, dynamic>.from(entry['removed'] as Map)
        : const <String, dynamic>{};
    final addedMap = entry['added'] is Map
        ? Map<String, dynamic>.from(entry['added'] as Map)
        : const <String, dynamic>{};
    final fromLabel =
        (removedMap['name'] as String?) ??
        (removedMap['item_id'] as String?) ??
        (entry['removed_item_id'] as String?) ??
        'Original item';
    final toLabel =
        (addedMap['name'] as String?) ??
        (addedMap['item_id'] as String?) ??
        (entry['replacement_item_id'] as String?) ??
        'Replacement';
    return '$fromLabel → $toLabel';
  }

  factory OutfitTransformationReport.fromJson(Map<String, dynamic> json) {
    final rawApplied = json['applied'];
    final unresolved = _stringList(json['unresolved_requirements']);
    final addedList = [
      for (final item in _mapList(json['added']))
        OutfitTransformationItem.fromJson(item),
    ];
    final removedList = [
      for (final item in _mapList(json['removed']))
        OutfitTransformationItem.fromJson(item),
    ];
    final replacedList = _mapList(json['replaced']);
    final preservedList = [
      for (final item in _mapList(json['preserved']))
        OutfitTransformationItem.fromJson(item),
    ];
    return OutfitTransformationReport(
      added: addedList,
      removed: removedList,
      replaced: replacedList,
      preserved: preservedList,
      addedItemIds: _stringList(json['added_item_ids']),
      removedItemIds: _stringList(json['removed_item_ids']),
      replacedItemIds: _stringList(json['replaced_item_ids']),
      replacementItemIds: _stringList(json['replacement_item_ids']),
      preservedItemIds: _stringList(json['preserved_item_ids']),
      unchangedItemIds: _stringList(json['unchanged_item_ids']),
      protectedItemIds: _stringList(
        json['protected_preserved_item_ids'] ?? json['protected_item_ids'],
      ),
      unresolvedRequirements: unresolved,
      applied: rawApplied is bool ? rawApplied : unresolved.isEmpty,
    );
  }
}

class OutfitGuidanceResult {
  const OutfitGuidanceResult({
    required this.contractVersion,
    required this.evaluationVersion,
    required this.resultType,
    required this.customerEligible,
    required this.authorization,
    required this.overallStatus,
    required this.summary,
    this.sourceContext,
    this.featureContext,
    this.resolvedOutfitItems = const [],
    this.sourceAndOwnership = const [],
    this.compositionRoles = const [],
    this.applicableFormula,
    this.dimensions = const {},
    this.physicalFeasibilityFindings = const [],
    this.visualCoordinationFindings = const [],
    this.practicalSuitabilityFindings = const [],
    this.personalizationFindings = const [],
    this.contextFindings = const [],
    this.missingRequiredRoles = const [],
    this.optionalAdditions = const [],
    this.conflicts = const [],
    this.blocked = const [],
    this.alternatives = const [],
    this.clarificationQuestions = const [],
    this.limitations = const [],
    this.claimReferences = const [],
    this.evidenceReferences = const [],
    this.knowledgeEligibility = const {},
    this.informationConsumption = const [],
    this.learningBoundary = const {},
    this.candidateRetrievalCompleteness = const {},
    this.transformation = const {},
    this.alternativeTransformations = const [],
  });

  final String contractVersion;
  final String evaluationVersion;
  final String resultType;
  final bool customerEligible;
  final String authorization;
  final OutfitGuidanceStatus overallStatus;
  final String summary;
  final String? sourceContext;
  final String? featureContext;
  final List<Map<String, dynamic>> resolvedOutfitItems;
  final List<OutfitSourceOwnership> sourceAndOwnership;
  final List<Map<String, dynamic>> compositionRoles;
  final Map<String, dynamic>? applicableFormula;
  final Map<String, OutfitDimension> dimensions;
  final List<OutfitFinding> physicalFeasibilityFindings;
  final List<OutfitFinding> visualCoordinationFindings;
  final List<OutfitFinding> practicalSuitabilityFindings;
  final List<OutfitFinding> personalizationFindings;
  final List<OutfitFinding> contextFindings;
  final List<String> missingRequiredRoles;
  final List<String> optionalAdditions;
  final List<String> conflicts;
  final List<String> blocked;
  final List<OutfitAlternativeResult> alternatives;
  final List<OutfitQuestion> clarificationQuestions;
  final List<String> limitations;
  final List<Map<String, dynamic>> claimReferences;
  final List<Map<String, dynamic>> evidenceReferences;
  final Map<String, dynamic> knowledgeEligibility;
  final List<Map<String, dynamic>> informationConsumption;
  final Map<String, dynamic> learningBoundary;
  final Map<String, dynamic> candidateRetrievalCompleteness;
  final Map<String, dynamic> transformation;
  final List<Map<String, dynamic>> alternativeTransformations;

  bool get isRetrievalIncomplete =>
      candidateRetrievalCompleteness['complete'] == false &&
      overallStatus != OutfitGuidanceStatus.knowledgeUnavailable;

  String? get retrievalLimitation =>
      candidateRetrievalCompleteness['limitation'] as String?;

  OutfitTransformationReport? get parsedTransformation {
    if (transformation.isEmpty) return null;
    return OutfitTransformationReport.fromJson(transformation);
  }

  factory OutfitGuidanceResult.fromJson(Map<String, dynamic> json) {
    final contractVersion = json['contract_version'] as String?;
    if (contractVersion != kOutfitGuidanceContractVersion) {
      throw FormatException(
        'Unsupported outfit guidance contract_version: $contractVersion',
      );
    }
    final resultType = json['result_type'] as String?;
    if (resultType != kOutfitGuidanceResultType) {
      throw FormatException(
        'Unsupported outfit guidance result_type: $resultType',
      );
    }
    final status = OutfitGuidanceStatus.parse(
      json['overall_status'] as String? ?? '',
    );

    final rawDimensions = json['dimensions'];
    final dimensions = <String, OutfitDimension>{};
    if (rawDimensions is Map) {
      for (final entry in rawDimensions.entries) {
        if (entry.key is String && entry.value is Map) {
          dimensions[entry.key as String] = OutfitDimension.fromJson(
            Map<String, dynamic>.from(entry.value as Map),
          );
        }
      }
    }

    return OutfitGuidanceResult(
      contractVersion: contractVersion!,
      evaluationVersion: json['evaluation_version'] as String? ?? '',
      resultType: resultType!,
      customerEligible: json['customer_eligible'] as bool? ?? false,
      authorization: json['authorization'] as String? ?? '',
      overallStatus: status,
      summary: json['summary'] as String? ?? '',
      sourceContext: json['source_context'] as String?,
      featureContext: json['feature_context'] as String?,
      resolvedOutfitItems: _mapList(json['resolved_outfit_items']),
      sourceAndOwnership: [
        for (final item in _mapList(json['source_and_ownership']))
          OutfitSourceOwnership.fromJson(item),
      ],
      compositionRoles: _mapList(json['composition_roles']),
      applicableFormula: json['applicable_formula'] is Map
          ? Map<String, dynamic>.from(json['applicable_formula'] as Map)
          : null,
      dimensions: dimensions,
      physicalFeasibilityFindings: [
        for (final item in _mapList(json['physical_feasibility_findings']))
          OutfitFinding.fromJson(item),
      ],
      visualCoordinationFindings: [
        for (final item in _mapList(json['visual_coordination_findings']))
          OutfitFinding.fromJson(item),
      ],
      practicalSuitabilityFindings: [
        for (final item in _mapList(json['practical_suitability_findings']))
          OutfitFinding.fromJson(item),
      ],
      personalizationFindings: [
        for (final item in _mapList(json['personalization_findings']))
          OutfitFinding.fromJson(item),
      ],
      contextFindings: [
        for (final item in _mapList(json['context_findings']))
          OutfitFinding.fromJson(item),
      ],
      missingRequiredRoles: _stringList(json['missing_required_roles']),
      optionalAdditions: _stringList(json['optional_additions']),
      conflicts: _stringList(json['conflicts']),
      blocked: _stringList(json['blocked']),
      alternatives: [
        for (final item in _mapList(json['alternatives']))
          OutfitAlternativeResult.fromJson(item),
      ],
      clarificationQuestions: [
        for (final item in _mapList(json['clarification_questions']))
          OutfitQuestion.fromJson(item),
      ],
      limitations: _stringList(json['limitations']),
      claimReferences: _mapList(json['claim_references']),
      evidenceReferences: _mapList(json['evidence_references']),
      knowledgeEligibility: json['knowledge_eligibility'] is Map
          ? Map<String, dynamic>.from(json['knowledge_eligibility'] as Map)
          : const {},
      informationConsumption: _mapList(json['information_consumption']),
      learningBoundary: json['learning_boundary'] is Map
          ? Map<String, dynamic>.from(json['learning_boundary'] as Map)
          : const {},
      candidateRetrievalCompleteness:
          json['candidate_retrieval_completeness'] is Map
          ? Map<String, dynamic>.from(
              json['candidate_retrieval_completeness'] as Map,
            )
          : const {},
      transformation: json['transformation'] is Map
          ? Map<String, dynamic>.from(json['transformation'] as Map)
          : const {},
      alternativeTransformations: _mapList(json['alternative_transformations']),
    );
  }
}

enum OutfitGuidanceFailureKind {
  network(
    'Unable to reach outfit guidance right now. Check your connection and try again.',
    canRetry: true,
  ),
  invalidResponse(
    'Outfit guidance returned an unexpected response.',
    canRetry: true,
  ),
  referenceNotFound(
    'One or more selected items or looks could not be found for this account.',
    canRetry: true,
  ),
  validationError(
    'This outfit guidance request could not be validated.',
    canRetry: true,
  ),
  sessionChanged(
    'Your account session changed. Start a fresh check to continue.',
    canRetry: true,
  );

  const OutfitGuidanceFailureKind(this.message, {this.canRetry = true});

  final String message;
  final bool canRetry;
}

class OutfitGuidanceFailure {
  const OutfitGuidanceFailure(this.kind, {this.detail});

  final OutfitGuidanceFailureKind kind;
  final String? detail;

  String get message => detail ?? kind.message;
  bool get canRetry => kind.canRetry;
}

class OutfitGuidanceOutcome {
  const OutfitGuidanceOutcome({this.result, this.failure});

  final OutfitGuidanceResult? result;
  final OutfitGuidanceFailure? failure;
}

List<String> _stringList(Object? raw) {
  if (raw is! List) return const [];
  return [
    for (final item in raw)
      if (item is String && item.trim().isNotEmpty) item.trim(),
  ];
}

List<Map<String, dynamic>> _mapList(Object? raw) {
  if (raw is! List) return const [];
  return [
    for (final item in raw)
      if (item is Map) Map<String, dynamic>.from(item),
  ];
}
