import 'dart:convert';

/// Typed client models for the accepted K12.3 aesthetic-guidance contract.
///
/// Matches `backend/app/api/routers/aesthetic_guidance.py` (`k12.3.v1` / `k12.2.v1`).
/// Unknown statuses and unsupported contracts fail closed. Raw claim IDs and
/// technical dimension dumps are parsed for contract integrity but never
/// surfaced as ordinary customer-facing content.
const String kAestheticGuidanceContractVersion = 'k12.3.v1';
const String kAestheticGuidanceEvaluationVersion = 'k12.2.v1';
const String kAestheticGuidanceResultType = 'aesthetic_guidance';

enum AestheticGuidanceStatus {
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

  const AestheticGuidanceStatus(this.wireName, this.label);

  final String wireName;
  final String label;

  static AestheticGuidanceStatus parse(String value) {
    for (final status in values) {
      if (status.wireName == value) return status;
    }
    throw FormatException('Unsupported aesthetic guidance status: $value');
  }
}

enum AestheticOwnershipState {
  verifiedOwned('verified_owned', 'Owned (verified)'),
  selfReportedOwned('self_reported_owned', 'Self-reported owned'),
  illustrative('illustrative', 'Illustrative example'),
  catalog('catalog', 'Catalog item'),
  unowned('unowned', 'Not owned'),
  unknown('unknown', 'Ownership unknown');

  const AestheticOwnershipState(this.wireName, this.label);

  final String wireName;
  final String label;

  static AestheticOwnershipState parse(String? value) {
    if (value == null || value.isEmpty) return AestheticOwnershipState.unknown;
    for (final state in values) {
      if (state.wireName == value) return state;
    }
    return AestheticOwnershipState.unknown;
  }
}

enum AestheticOperation {
  evaluate('evaluate'),
  answer('answer'),
  correct('correct'),
  alternative('alternative');

  const AestheticOperation(this.wireName);
  final String wireName;
}

enum AestheticPurpose {
  generalUnderstanding('general_understanding'),
  garmentEvaluation('garment_evaluation'),
  outfitEvaluation('outfit_evaluation'),
  personalStyleAlignment('personal_style_alignment'),
  desiredExpression('desired_expression'),
  aestheticComparison('aesthetic_comparison'),
  aestheticBlending('aesthetic_blending'),
  transformation('transformation'),
  alternativeComparison('alternative_comparison');

  const AestheticPurpose(this.wireName);
  final String wireName;
}

/// One garment or outfit piece submitted in `items`.
///
/// Preserves null vs false vs true for [owned] and [available], and null vs 0
/// for [price]. Never fabricates product IDs, ownership, or currency.
class AestheticItemInput {
  const AestheticItemInput({
    this.itemId,
    this.name,
    this.category,
    this.subcategory,
    this.role,
    this.color,
    this.colors = const [],
    this.material,
    this.texture,
    this.finish,
    this.pattern,
    this.construction,
    this.fit,
    this.silhouette,
    this.detailing,
    this.footwearSubtype,
    this.accessorySubtype,
    this.catalogStyleTags = const [],
    this.source = 'request',
    this.owned,
    this.available,
    this.price,
    this.currency,
    this.requiresPurchase = false,
    this.properties = const {},
    this.informationState = 'unknown',
  });

  final String? itemId;
  final String? name;
  final String? category;
  final String? subcategory;
  final String? role;
  final String? color;
  final List<String> colors;
  final String? material;
  final String? texture;
  final String? finish;
  final String? pattern;
  final String? construction;
  final String? fit;
  final String? silhouette;
  final String? detailing;
  final String? footwearSubtype;
  final String? accessorySubtype;
  final List<String> catalogStyleTags;
  final String source;
  final bool? owned;
  final bool? available;
  final double? price;
  final String? currency;
  final bool requiresPurchase;
  final Map<String, dynamic> properties;
  final String informationState;

  Map<String, dynamic> toJson() => {
    if (itemId != null && itemId!.isNotEmpty) 'item_id': itemId,
    if (name != null && name!.isNotEmpty) 'name': name,
    if (category != null && category!.isNotEmpty) 'category': category,
    if (subcategory != null && subcategory!.isNotEmpty)
      'subcategory': subcategory,
    if (role != null && role!.isNotEmpty) 'role': role,
    if (color != null && color!.isNotEmpty) 'color': color,
    if (colors.isNotEmpty) 'colors': colors,
    if (material != null && material!.isNotEmpty) 'material': material,
    if (texture != null && texture!.isNotEmpty) 'texture': texture,
    if (finish != null && finish!.isNotEmpty) 'finish': finish,
    if (pattern != null && pattern!.isNotEmpty) 'pattern': pattern,
    if (construction != null && construction!.isNotEmpty)
      'construction': construction,
    if (fit != null && fit!.isNotEmpty) 'fit': fit,
    if (silhouette != null && silhouette!.isNotEmpty) 'silhouette': silhouette,
    if (detailing != null && detailing!.isNotEmpty) 'detailing': detailing,
    if (footwearSubtype != null && footwearSubtype!.isNotEmpty)
      'footwear_subtype': footwearSubtype,
    if (accessorySubtype != null && accessorySubtype!.isNotEmpty)
      'accessory_subtype': accessorySubtype,
    if (catalogStyleTags.isNotEmpty) 'catalog_style_tags': catalogStyleTags,
    'source': source,
    if (owned != null) 'owned': owned,
    if (available != null) 'available': available,
    if (price != null) 'price': price,
    if (currency != null && currency!.trim().length >= 3)
      'currency': currency!.trim(),
    'requires_purchase': requiresPurchase,
    if (properties.isNotEmpty) 'properties': properties,
    'information_state': informationState,
  };
}

/// Server-resolved reference for wardrobe, catalog, or saved-look items.
class AestheticRecordReference {
  const AestheticRecordReference({required this.kind, required this.recordId});

  /// `'wardrobe'`, `'catalog'`, or `'saved_look'`.
  final String kind;
  final String recordId;

  Map<String, dynamic> toJson() => {'kind': kind, 'record_id': recordId};
}

class AestheticAlternativeInput {
  const AestheticAlternativeInput({
    required this.kind,
    this.alternativeId,
    this.item,
    this.recordReference,
    this.items = const [],
    this.replacesItemId,
    this.removesItemId,
    this.preserve = const [],
    this.changes = const [],
    this.requiresPurchase = false,
    this.owned,
  });

  /// `'replace'`, `'add'`, `'remove'`, `'outfit_set'`, `'conceptual'`, `'none'`, `'no_alternative'`.
  final String kind;
  final String? alternativeId;
  final AestheticItemInput? item;
  final AestheticRecordReference? recordReference;
  final List<AestheticItemInput> items;
  final String? replacesItemId;
  final String? removesItemId;
  final List<String> preserve;
  final List<String> changes;
  final bool requiresPurchase;
  final bool? owned;

  Map<String, dynamic> toJson() => {
    if (alternativeId != null && alternativeId!.isNotEmpty)
      'alternative_id': alternativeId,
    'kind': kind,
    if (item != null) 'item': item!.toJson(),
    if (recordReference != null) 'record_reference': recordReference!.toJson(),
    if (items.isNotEmpty) 'items': [for (final i in items) i.toJson()],
    if (replacesItemId != null && replacesItemId!.isNotEmpty)
      'replaces_item_id': replacesItemId,
    if (removesItemId != null && removesItemId!.isNotEmpty)
      'removes_item_id': removesItemId,
    if (preserve.isNotEmpty) 'preserve': preserve,
    if (changes.isNotEmpty) 'changes': changes,
    'requires_purchase': requiresPurchase,
    if (owned != null) 'owned': owned,
  };
}

class TemporaryPreferencesInput {
  const TemporaryPreferencesInput({
    this.preferredAesthetics,
    this.dislikedAesthetics,
    this.explicitExclusions = const [],
    this.desiredExpression,
    this.temporaryDirection,
    this.preferredFit,
    this.occasion,
    this.dressRequirements = const [],
    this.comfortRequirements = const [],
    this.maxBudget,
    this.budgetCurrency,
    this.noPurchase = false,
    this.ownedOnly = false,
    this.freeText,
  });

  /// Null means unset; empty list means explicitly cleared.
  final List<String>? preferredAesthetics;
  final List<String>? dislikedAesthetics;
  final List<String> explicitExclusions;
  final String? desiredExpression;
  final String? temporaryDirection;
  final String? preferredFit;
  final String? occasion;
  final List<String> dressRequirements;
  final List<String> comfortRequirements;
  final double? maxBudget;
  final String? budgetCurrency;
  final bool noPurchase;
  final bool ownedOnly;
  final String? freeText;

  Map<String, dynamic> toJson() => {
    if (preferredAesthetics != null)
      'preferred_aesthetics': preferredAesthetics,
    if (dislikedAesthetics != null) 'disliked_aesthetics': dislikedAesthetics,
    if (explicitExclusions.isNotEmpty)
      'explicit_exclusions': explicitExclusions,
    if (desiredExpression != null && desiredExpression!.isNotEmpty)
      'desired_expression': desiredExpression,
    if (temporaryDirection != null && temporaryDirection!.isNotEmpty)
      'temporary_direction': temporaryDirection,
    if (preferredFit != null && preferredFit!.isNotEmpty)
      'preferred_fit': preferredFit,
    if (occasion != null && occasion!.isNotEmpty) 'occasion': occasion,
    if (dressRequirements.isNotEmpty) 'dress_requirements': dressRequirements,
    if (comfortRequirements.isNotEmpty)
      'comfort_requirements': comfortRequirements,
    if (maxBudget != null) 'max_budget': maxBudget,
    if (budgetCurrency != null && budgetCurrency!.trim().length >= 3)
      'budget_currency': budgetCurrency!.trim(),
    'no_purchase': noPurchase,
    'owned_only': ownedOnly,
    if (freeText != null && freeText!.isNotEmpty) 'free_text': freeText,
  };
}

/// Allowed temporary item correction fields. Protected fields (`owned`,
/// `price`, `currency`, `source`, `available`) are intentionally excluded.
class AestheticCorrectionChanges {
  const AestheticCorrectionChanges({
    this.name,
    this.category,
    this.subcategory,
    this.role,
    this.color,
    this.colors,
    this.material,
    this.texture,
    this.finish,
    this.pattern,
    this.construction,
    this.fit,
    this.silhouette,
    this.detailing,
    this.footwearSubtype,
    this.accessorySubtype,
  });

  final String? name;
  final String? category;
  final String? subcategory;
  final String? role;
  final String? color;
  final List<String>? colors;
  final String? material;
  final String? texture;
  final String? finish;
  final String? pattern;
  final String? construction;
  final String? fit;
  final String? silhouette;
  final String? detailing;
  final String? footwearSubtype;
  final String? accessorySubtype;

  Map<String, dynamic> toJson() => {
    if (name != null && name!.isNotEmpty) 'name': name,
    if (category != null && category!.isNotEmpty) 'category': category,
    if (subcategory != null && subcategory!.isNotEmpty)
      'subcategory': subcategory,
    if (role != null && role!.isNotEmpty) 'role': role,
    if (color != null && color!.isNotEmpty) 'color': color,
    if (colors != null) 'colors': colors,
    if (material != null && material!.isNotEmpty) 'material': material,
    if (texture != null && texture!.isNotEmpty) 'texture': texture,
    if (finish != null && finish!.isNotEmpty) 'finish': finish,
    if (pattern != null && pattern!.isNotEmpty) 'pattern': pattern,
    if (construction != null && construction!.isNotEmpty)
      'construction': construction,
    if (fit != null && fit!.isNotEmpty) 'fit': fit,
    if (silhouette != null && silhouette!.isNotEmpty) 'silhouette': silhouette,
    if (detailing != null && detailing!.isNotEmpty) 'detailing': detailing,
    if (footwearSubtype != null && footwearSubtype!.isNotEmpty)
      'footwear_subtype': footwearSubtype,
    if (accessorySubtype != null && accessorySubtype!.isNotEmpty)
      'accessory_subtype': accessorySubtype,
  };
}

class AestheticGuidanceRequest {
  const AestheticGuidanceRequest({
    this.purpose = AestheticPurpose.outfitEvaluation,
    this.sourceContext,
    this.items = const [],
    this.recordReferences = const [],
    this.targetAesthetics = const [],
    this.desiredExpression,
    this.transformationDirection,
    this.preserve = const [],
    this.selectedItemIds = const [],
    this.pinnedItemIds = const [],
    this.preservedItemIds = const [],
    this.occasion,
    this.dressRequirements = const [],
    this.comfortRequirements = const [],
    this.noPurchase = false,
    this.ownedOnly = false,
    this.maxBudget,
    this.budgetCurrency,
    this.temporaryPreferences,
    this.appearanceContext = const {},
    this.alternatives = const [],
  });

  final AestheticPurpose purpose;
  final String? sourceContext;
  final List<AestheticItemInput> items;
  final List<AestheticRecordReference> recordReferences;
  final List<String> targetAesthetics;
  final String? desiredExpression;
  final String? transformationDirection;
  final List<String> preserve;
  final List<String> selectedItemIds;
  final List<String> pinnedItemIds;
  final List<String> preservedItemIds;
  final String? occasion;
  final List<String> dressRequirements;
  final List<String> comfortRequirements;
  final bool noPurchase;
  final bool ownedOnly;
  final double? maxBudget;
  final String? budgetCurrency;
  final TemporaryPreferencesInput? temporaryPreferences;
  final Map<String, dynamic> appearanceContext;
  final List<AestheticAlternativeInput> alternatives;

  AestheticGuidanceRequest copyWith({
    AestheticPurpose? purpose,
    String? sourceContext,
    List<AestheticItemInput>? items,
    List<AestheticRecordReference>? recordReferences,
    List<String>? targetAesthetics,
    String? desiredExpression,
    bool clearDesiredExpression = false,
    String? transformationDirection,
    bool clearTransformationDirection = false,
    List<String>? preserve,
    List<String>? selectedItemIds,
    List<String>? pinnedItemIds,
    List<String>? preservedItemIds,
    String? occasion,
    List<String>? dressRequirements,
    List<String>? comfortRequirements,
    bool? noPurchase,
    bool? ownedOnly,
    double? maxBudget,
    bool clearMaxBudget = false,
    String? budgetCurrency,
    TemporaryPreferencesInput? temporaryPreferences,
    bool clearTemporaryPreferences = false,
    Map<String, dynamic>? appearanceContext,
    List<AestheticAlternativeInput>? alternatives,
  }) {
    return AestheticGuidanceRequest(
      purpose: purpose ?? this.purpose,
      sourceContext: sourceContext ?? this.sourceContext,
      items: items ?? this.items,
      recordReferences: recordReferences ?? this.recordReferences,
      targetAesthetics: targetAesthetics ?? this.targetAesthetics,
      desiredExpression: clearDesiredExpression
          ? null
          : (desiredExpression ?? this.desiredExpression),
      transformationDirection: clearTransformationDirection
          ? null
          : (transformationDirection ?? this.transformationDirection),
      preserve: preserve ?? this.preserve,
      selectedItemIds: selectedItemIds ?? this.selectedItemIds,
      pinnedItemIds: pinnedItemIds ?? this.pinnedItemIds,
      preservedItemIds: preservedItemIds ?? this.preservedItemIds,
      occasion: occasion ?? this.occasion,
      dressRequirements: dressRequirements ?? this.dressRequirements,
      comfortRequirements: comfortRequirements ?? this.comfortRequirements,
      noPurchase: noPurchase ?? this.noPurchase,
      ownedOnly: ownedOnly ?? this.ownedOnly,
      maxBudget: clearMaxBudget ? null : (maxBudget ?? this.maxBudget),
      budgetCurrency: budgetCurrency ?? this.budgetCurrency,
      temporaryPreferences: clearTemporaryPreferences
          ? null
          : (temporaryPreferences ?? this.temporaryPreferences),
      appearanceContext: appearanceContext ?? this.appearanceContext,
      alternatives: alternatives ?? this.alternatives,
    );
  }

  Map<String, dynamic> toEvaluateJson() => {
    'operation': AestheticOperation.evaluate.wireName,
    'purpose': purpose.wireName,
    if (sourceContext != null && sourceContext!.isNotEmpty)
      'source_context': sourceContext,
    'items': [for (final item in items) item.toJson()],
    'record_references': [for (final ref in recordReferences) ref.toJson()],
    if (targetAesthetics.isNotEmpty) 'target_aesthetics': targetAesthetics,
    if (desiredExpression != null && desiredExpression!.isNotEmpty)
      'desired_expression': desiredExpression,
    if (transformationDirection != null && transformationDirection!.isNotEmpty)
      'transformation_direction': transformationDirection,
    if (preserve.isNotEmpty) 'preserve': preserve,
    if (selectedItemIds.isNotEmpty) 'selected_item_ids': selectedItemIds,
    if (pinnedItemIds.isNotEmpty) 'pinned_item_ids': pinnedItemIds,
    if (preservedItemIds.isNotEmpty) 'preserved_item_ids': preservedItemIds,
    if (occasion != null && occasion!.isNotEmpty) 'occasion': occasion,
    if (dressRequirements.isNotEmpty) 'dress_requirements': dressRequirements,
    if (comfortRequirements.isNotEmpty)
      'comfort_requirements': comfortRequirements,
    'no_purchase': noPurchase,
    'owned_only': ownedOnly,
    if (maxBudget != null) 'max_budget': maxBudget,
    if (budgetCurrency != null && budgetCurrency!.trim().length >= 3)
      'budget_currency': budgetCurrency!.trim(),
    if (temporaryPreferences != null)
      'temporary_preferences': temporaryPreferences!.toJson(),
    if (appearanceContext.isNotEmpty) 'appearance_context': appearanceContext,
    if (alternatives.isNotEmpty)
      'alternatives': [for (final alt in alternatives) alt.toJson()],
  };

  Map<String, dynamic> toAnswerJson({
    required String questionId,
    required String answer,
  }) => {
    'operation': AestheticOperation.answer.wireName,
    'evaluation': toEvaluateJson(),
    'question_id': questionId,
    'answer': answer,
  };

  Map<String, dynamic> toCorrectJson({
    required String itemId,
    required AestheticCorrectionChanges changes,
  }) => {
    'operation': AestheticOperation.correct.wireName,
    'evaluation': toEvaluateJson(),
    'item_id': itemId,
    'corrections': changes.toJson(),
  };

  Map<String, dynamic> toAlternativeJson(
    List<AestheticAlternativeInput> alternatives,
  ) => {
    'operation': AestheticOperation.alternative.wireName,
    'evaluation': toEvaluateJson(),
    'alternatives': [for (final alt in alternatives) alt.toJson()],
  };

  String get fingerprint => jsonEncode(toEvaluateJson());
}

class AestheticQuestion {
  const AestheticQuestion({
    required this.questionId,
    required this.prompt,
    required this.reason,
    required this.affects,
    required this.kind,
    required this.options,
  });

  final String questionId;
  final String prompt;
  final String reason;
  final List<String> affects;
  final String kind;
  final List<String> options;

  bool get isSupported =>
      questionId.isNotEmpty && (kind != 'choice' || options.isNotEmpty);

  factory AestheticQuestion.fromJson(Map<String, dynamic> json) {
    return AestheticQuestion(
      questionId: json['question_id'] as String? ?? '',
      prompt: json['prompt'] as String? ?? '',
      reason: json['reason'] as String? ?? '',
      affects: _stringList(json['affects']),
      kind: json['kind'] as String? ?? 'text',
      options: _stringList(json['options']),
    );
  }
}

class AestheticFinding {
  const AestheticFinding({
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

  factory AestheticFinding.fromJson(Map<String, dynamic> json) {
    return AestheticFinding(
      subject: json['subject'] as String? ?? '',
      status: json['status'] as String? ?? '',
      statement: json['statement'] as String? ?? '',
      conditions: _stringList(json['conditions']),
      limitations: _stringList(json['limitations']),
    );
  }
}

class AestheticPlausibleInterpretation {
  const AestheticPlausibleInterpretation({
    required this.aestheticId,
    this.supportingCharacteristics = const [],
    this.tensions = const [],
    this.missingDomains = const [],
    this.conditional = true,
    this.limitation,
  });

  final String aestheticId;
  final List<String> supportingCharacteristics;
  final List<String> tensions;
  final List<String> missingDomains;
  final bool conditional;
  final String? limitation;

  factory AestheticPlausibleInterpretation.fromJson(Map<String, dynamic> json) {
    return AestheticPlausibleInterpretation(
      aestheticId: json['aesthetic_id'] as String? ?? '',
      supportingCharacteristics: _stringList(
        json['supporting_characteristics'],
      ),
      tensions: _stringList(json['tensions']),
      missingDomains: _stringList(json['missing_domains']),
      conditional: json['conditional'] as bool? ?? true,
      limitation: json['limitation'] as String?,
    );
  }
}

class AestheticAlternativeEvaluation {
  const AestheticAlternativeEvaluation({
    required this.alternativeId,
    required this.kind,
    required this.status,
    required this.classification,
    required this.ownershipStatus,
    this.preservedItems = const [],
    this.preservedCharacteristics = const [],
    this.changedElements = const [],
    this.unresolvedRequirements = const [],
    this.conflicts = const [],
    this.limitations = const [],
    this.reEvaluationStatus,
  });

  final String alternativeId;
  final String kind;
  final String status;
  final String classification;
  final AestheticOwnershipState ownershipStatus;
  final List<String> preservedItems;
  final List<String> preservedCharacteristics;
  final List<String> changedElements;
  final List<String> unresolvedRequirements;
  final List<String> conflicts;
  final List<String> limitations;
  final String? reEvaluationStatus;

  bool get isAccepted =>
      status == 'supported' || status == 'supported_with_conditions';

  factory AestheticAlternativeEvaluation.fromJson(Map<String, dynamic> json) {
    return AestheticAlternativeEvaluation(
      alternativeId: json['alternative_id'] as String? ?? '',
      kind: json['kind'] as String? ?? '',
      status: json['status'] as String? ?? '',
      classification: json['classification'] as String? ?? '',
      ownershipStatus: AestheticOwnershipState.parse(
        json['ownership_status'] as String?,
      ),
      preservedItems: _stringList(json['preserved_items']),
      preservedCharacteristics: _stringList(json['preserved_characteristics']),
      changedElements: _stringList(json['changed_elements']),
      unresolvedRequirements: _stringList(json['unresolved_requirements']),
      conflicts: _stringList(json['conflicts']),
      limitations: _stringList(json['limitations']),
      reEvaluationStatus: json['re_evaluation_status'] as String?,
    );
  }
}

class AestheticEvaluatedItemIdentity {
  const AestheticEvaluatedItemIdentity({
    required this.itemId,
    this.name,
    this.role,
    this.category,
    required this.ownershipState,
    this.owned,
    this.price,
    this.currency,
    this.available,
    this.requiresPurchase = false,
    this.evidenceSource,
  });

  final String itemId;
  final String? name;
  final String? role;
  final String? category;
  final AestheticOwnershipState ownershipState;
  final bool? owned;
  final double? price;
  final String? currency;
  final bool? available;
  final bool requiresPurchase;
  final String? evidenceSource;

  String get displayLabel =>
      (name != null && name!.isNotEmpty) ? name! : itemId;

  factory AestheticEvaluatedItemIdentity.fromJson(Map<String, dynamic> json) {
    final rawPrice = json['price'];
    return AestheticEvaluatedItemIdentity(
      itemId: json['item_id'] as String? ?? '',
      name: json['name'] as String?,
      role: json['role'] as String?,
      category: json['category'] as String?,
      ownershipState: AestheticOwnershipState.parse(
        json['ownership_state'] as String?,
      ),
      owned: json['owned'] as bool?,
      price: rawPrice is num ? rawPrice.toDouble() : null,
      currency: json['currency'] as String?,
      available: json['available'] as bool?,
      requiresPurchase: json['requires_purchase'] as bool? ?? false,
      evidenceSource: json['evidence_source'] as String?,
    );
  }
}

class AestheticGuidanceResult {
  const AestheticGuidanceResult({
    required this.resultType,
    required this.contractVersion,
    required this.evaluationVersion,
    required this.evaluationPurpose,
    required this.overallStatus,
    required this.summary,
    this.sourceContext,
    this.evaluatedItemIdentities = const [],
    this.resolvedAestheticConcepts = const [],
    this.resolvedDesiredExpressions = const [],
    this.supportingCharacteristics = const [],
    this.potentialAestheticTensions = const [],
    this.multiplePlausibleInterpretations = const [],
    this.personalAlignmentFindings = const [],
    this.desiredExpressionFindings = const [],
    this.blendingAndCoherenceFindings = const [],
    this.physicalAndPracticalLimitations = const [],
    this.explicitConflicts = const [],
    this.blockedReasons = const [],
    this.missingEssentialInformation = const [],
    this.missingOptionalInformation = const [],
    this.actualAlternativeEvaluations = const [],
    this.transformationDetails = const {},
    this.clarificationQuestions = const [],
    this.customerEligible = false,
    this.draftOnly = true,
    this.temporaryOnly = true,
    this.persisted = false,
    this.automaticLearning = false,
    this.limitations = const [],
    this.wardrobeRetrievalIncomplete = false,
  });

  final String resultType;
  final String contractVersion;
  final String evaluationVersion;
  final String evaluationPurpose;
  final AestheticGuidanceStatus overallStatus;
  final String summary;
  final String? sourceContext;
  final List<AestheticEvaluatedItemIdentity> evaluatedItemIdentities;
  final List<Map<String, dynamic>> resolvedAestheticConcepts;
  final List<Map<String, dynamic>> resolvedDesiredExpressions;
  final List<Map<String, dynamic>> supportingCharacteristics;
  final List<Map<String, dynamic>> potentialAestheticTensions;
  final List<AestheticPlausibleInterpretation> multiplePlausibleInterpretations;
  final List<AestheticFinding> personalAlignmentFindings;
  final List<AestheticFinding> desiredExpressionFindings;
  final List<AestheticFinding> blendingAndCoherenceFindings;
  final List<String> physicalAndPracticalLimitations;
  final List<String> explicitConflicts;
  final List<String> blockedReasons;
  final List<String> missingEssentialInformation;
  final List<String> missingOptionalInformation;
  final List<AestheticAlternativeEvaluation> actualAlternativeEvaluations;
  final Map<String, dynamic> transformationDetails;
  final List<AestheticQuestion> clarificationQuestions;
  final bool customerEligible;
  final bool draftOnly;
  final bool temporaryOnly;
  final bool persisted;
  final bool automaticLearning;
  final List<String> limitations;
  final bool wardrobeRetrievalIncomplete;

  factory AestheticGuidanceResult.fromJson(Map<String, dynamic> json) {
    final resultType = json['result_type'] as String? ?? '';
    final contractVersion = json['contract_version'] as String? ?? '';
    if (resultType != kAestheticGuidanceResultType) {
      throw FormatException('Unsupported result_type: $resultType');
    }
    if (contractVersion != kAestheticGuidanceContractVersion) {
      throw FormatException(
        'Unsupported aesthetic guidance contract_version: $contractVersion',
      );
    }
    final evalVersion =
        json['evaluation_version'] as String? ??
        kAestheticGuidanceEvaluationVersion;
    final statusRaw = json['overall_status'] as String? ?? '';
    final overallStatus = AestheticGuidanceStatus.parse(statusRaw);

    final eligibility = _map(json['eligibility_state']);
    final boundaries = _map(json['learning_and_persistence_boundaries']);
    final retrieval = _map(json['wardrobe_retrieval_completeness']);

    return AestheticGuidanceResult(
      resultType: resultType,
      contractVersion: contractVersion,
      evaluationVersion: evalVersion,
      evaluationPurpose: json['evaluation_purpose'] as String? ?? '',
      overallStatus: overallStatus,
      summary: json['summary'] as String? ?? '',
      sourceContext: json['source_context'] as String?,
      evaluatedItemIdentities: _mapList(
        json['evaluated_item_identities'],
      ).map(AestheticEvaluatedItemIdentity.fromJson).toList(),
      resolvedAestheticConcepts: _mapList(json['resolved_aesthetic_concepts']),
      resolvedDesiredExpressions: _mapList(
        json['resolved_desired_expressions'],
      ),
      supportingCharacteristics: _mapList(json['supporting_characteristics']),
      potentialAestheticTensions: _mapList(
        json['potential_aesthetic_tensions'],
      ),
      multiplePlausibleInterpretations: _mapList(
        json['multiple_plausible_interpretations'],
      ).map(AestheticPlausibleInterpretation.fromJson).toList(),
      personalAlignmentFindings: _mapList(
        json['personal_alignment_findings'],
      ).map(AestheticFinding.fromJson).toList(),
      desiredExpressionFindings: _mapList(
        json['desired_expression_findings'],
      ).map(AestheticFinding.fromJson).toList(),
      blendingAndCoherenceFindings: _mapList(
        json['blending_and_coherence_findings'],
      ).map(AestheticFinding.fromJson).toList(),
      physicalAndPracticalLimitations: _stringList(
        json['physical_and_practical_limitations'],
      ),
      explicitConflicts: _stringList(json['explicit_conflicts']),
      blockedReasons: _stringList(json['blocked_reasons']),
      missingEssentialInformation: _stringList(
        json['missing_essential_information'],
      ),
      missingOptionalInformation: _stringList(
        json['missing_optional_information'],
      ),
      actualAlternativeEvaluations: _mapList(
        json['actual_alternative_evaluations'],
      ).map(AestheticAlternativeEvaluation.fromJson).toList(),
      transformationDetails: _map(json['transformation_details']),
      clarificationQuestions: _mapList(
        json['clarification_questions'],
      ).map(AestheticQuestion.fromJson).toList(),
      customerEligible: eligibility['customer_eligible'] as bool? ?? false,
      draftOnly: eligibility['k12_knowledge_draft_only'] as bool? ?? true,
      temporaryOnly: boundaries['temporary_only'] as bool? ?? true,
      persisted: boundaries['persisted'] as bool? ?? false,
      automaticLearning: boundaries['automatic_learning'] as bool? ?? false,
      limitations: _stringList(json['limitations']),
      wardrobeRetrievalIncomplete: retrieval['complete'] == false,
    );
  }
}

enum AestheticGuidanceFailureKind {
  network,
  sessionChanged,
  referenceNotFound,
  validationError,
  invalidResponse,
}

class AestheticGuidanceFailure {
  const AestheticGuidanceFailure(this.kind);

  final AestheticGuidanceFailureKind kind;

  String get message {
    switch (kind) {
      case AestheticGuidanceFailureKind.network:
        return 'Could not reach aesthetic guidance right now. Your selections are preserved.';
      case AestheticGuidanceFailureKind.sessionChanged:
        return 'Your account session changed. Previous temporary guidance was cleared.';
      case AestheticGuidanceFailureKind.referenceNotFound:
        return 'One of the referenced items could not be verified for this account.';
      case AestheticGuidanceFailureKind.validationError:
        return 'Some details in this request could not be validated.';
      case AestheticGuidanceFailureKind.invalidResponse:
        return 'Received an unsupported aesthetic guidance response.';
    }
  }

  bool get canRetry =>
      kind == AestheticGuidanceFailureKind.network ||
      kind == AestheticGuidanceFailureKind.invalidResponse;
}

class AestheticGuidanceOutcome {
  const AestheticGuidanceOutcome({this.result, this.failure});

  final AestheticGuidanceResult? result;
  final AestheticGuidanceFailure? failure;
}

List<String> _stringList(Object? raw) {
  if (raw is! List) return const [];
  return [
    for (final item in raw)
      if (item != null && item.toString().trim().isNotEmpty)
        item.toString().trim(),
  ];
}

Map<String, dynamic> _map(Object? raw) {
  if (raw is Map) {
    return Map<String, dynamic>.from(raw);
  }
  return const {};
}

List<Map<String, dynamic>> _mapList(Object? raw) {
  if (raw is! List) return const [];
  return [
    for (final item in raw)
      if (item is Map) Map<String, dynamic>.from(item),
  ];
}
