// Wire contracts and domain DTOs for the K14.3 Unified Trend Evaluation API
// (`k14.3.v1`).
//
// Mirrors `backend/app/api/schemas/trend_evaluation.py` verbatim.
// Null, zero, unknown, unavailable, and insufficient-evidence states are
// preserved as distinct values — missing measurements are never converted
// into zeros, and categorical assessments are never turned into fake
// percentages.

class UnsupportedTrendContractException implements Exception {
  const UnsupportedTrendContractException(this.contractVersion);

  final String? contractVersion;

  @override
  String toString() =>
      'UnsupportedTrendContractException(contractVersion: $contractVersion)';
}

/// Explicitly permitted, non-persisted guest context for ephemeral evaluation.
class EphemeralTrendPreferences {
  const EphemeralTrendPreferences({
    this.preferredCategories = const [],
    this.excludedCategories = const [],
    this.preferredAesthetics = const [],
    this.dislikedAesthetics = const [],
    this.preferredColors = const [],
    this.dislikedColors = const [],
    this.maxBudget,
    this.budgetCurrency,
    this.occasion,
  });

  final List<String> preferredCategories;
  final List<String> excludedCategories;
  final List<String> preferredAesthetics;
  final List<String> dislikedAesthetics;
  final List<String> preferredColors;
  final List<String> dislikedColors;
  final double? maxBudget;
  final String? budgetCurrency;
  final String? occasion;

  bool get isEmpty =>
      preferredCategories.isEmpty &&
      excludedCategories.isEmpty &&
      preferredAesthetics.isEmpty &&
      dislikedAesthetics.isEmpty &&
      preferredColors.isEmpty &&
      dislikedColors.isEmpty &&
      maxBudget == null &&
      budgetCurrency == null &&
      occasion == null;

  Map<String, dynamic> toJson() => {
    'preferredCategories': preferredCategories,
    'excludedCategories': excludedCategories,
    'preferredAesthetics': preferredAesthetics,
    'dislikedAesthetics': dislikedAesthetics,
    'preferredColors': preferredColors,
    'dislikedColors': dislikedColors,
    if (maxBudget != null) 'maxBudget': maxBudget,
    if (budgetCurrency != null) 'budgetCurrency': budgetCurrency,
    if (occasion != null) 'occasion': occasion,
  };

  String get fingerprint => [
    preferredCategories.join(','),
    excludedCategories.join(','),
    preferredAesthetics.join(','),
    dislikedAesthetics.join(','),
    preferredColors.join(','),
    dislikedColors.join(','),
    maxBudget?.toString() ?? '',
    budgetCurrency ?? '',
    occasion ?? '',
  ].join('|');
}

/// Request payload for `POST /v1/trends/evaluation/v1` (owner) and
/// `POST /v1/trends/evaluation/v1/ephemeral` (guest).
///
/// Strict `extra="forbid"` on the backend rejects `ownerId`, `synthetic`,
/// `policy`, or `releaseAuthorized` — none of those are ever serialized here.
class TrendEvaluationRequest {
  const TrendEvaluationRequest({
    required this.conceptQuery,
    this.requestedGeography,
    this.requestedSeason,
    this.occasion,
    this.windowStart,
    this.windowEnd,
    this.windowDays = 30,
    this.includePersonalRelevance = true,
    this.ephemeralPreferences,
  });

  final String conceptQuery;
  final String? requestedGeography;
  final String? requestedSeason;
  final String? occasion;
  final DateTime? windowStart;
  final DateTime? windowEnd;
  final int windowDays;
  final bool includePersonalRelevance;
  final EphemeralTrendPreferences? ephemeralPreferences;

  TrendEvaluationRequest copyWith({
    String? conceptQuery,
    String? requestedGeography,
    String? requestedSeason,
    String? occasion,
    DateTime? windowStart,
    DateTime? windowEnd,
    int? windowDays,
    bool? includePersonalRelevance,
    EphemeralTrendPreferences? ephemeralPreferences,
  }) {
    return TrendEvaluationRequest(
      conceptQuery: conceptQuery ?? this.conceptQuery,
      requestedGeography: requestedGeography ?? this.requestedGeography,
      requestedSeason: requestedSeason ?? this.requestedSeason,
      occasion: occasion ?? this.occasion,
      windowStart: windowStart ?? this.windowStart,
      windowEnd: windowEnd ?? this.windowEnd,
      windowDays: windowDays ?? this.windowDays,
      includePersonalRelevance:
          includePersonalRelevance ?? this.includePersonalRelevance,
      ephemeralPreferences: ephemeralPreferences ?? this.ephemeralPreferences,
    );
  }

  Map<String, dynamic> toOwnerJson() => {
    'conceptQuery': conceptQuery.trim(),
    if (requestedGeography != null) 'requestedGeography': requestedGeography,
    if (requestedSeason != null) 'requestedSeason': requestedSeason,
    if (occasion != null) 'occasion': occasion,
    if (windowStart != null) 'windowStart': windowStart!.toUtc().toIso8601String(),
    if (windowEnd != null) 'windowEnd': windowEnd!.toUtc().toIso8601String(),
    'windowDays': windowDays,
    'includePersonalRelevance': includePersonalRelevance,
  };

  Map<String, dynamic> toEphemeralJson() => {
    ...toOwnerJson(),
    if (ephemeralPreferences != null && !ephemeralPreferences!.isEmpty)
      'ephemeralPreferences': ephemeralPreferences!.toJson(),
  };

  String get fingerprint => [
    conceptQuery.trim().toLowerCase(),
    requestedGeography ?? '',
    requestedSeason ?? '',
    occasion ?? '',
    windowStart?.toUtc().toIso8601String() ?? '',
    windowEnd?.toUtc().toIso8601String() ?? '',
    windowDays.toString(),
    includePersonalRelevance.toString(),
    ephemeralPreferences?.fingerprint ?? '',
  ].join('::');
}

class TrendConceptResolution {
  const TrendConceptResolution({
    required this.rawTerm,
    required this.classification,
    required this.canonicalIds,
  });

  final String rawTerm;
  final String classification; // exact | alias | related | ambiguous | unresolved
  final List<String> canonicalIds;

  bool get isUnresolved => classification == 'unresolved';
  bool get isAmbiguous => classification == 'ambiguous';

  factory TrendConceptResolution.fromJson(Map<String, dynamic> json) =>
      TrendConceptResolution(
        rawTerm: json['rawTerm'] as String,
        classification: json['classification'] as String,
        canonicalIds: _stringList(json['canonicalIds']),
      );
}

class TrendWindowMomentum {
  const TrendWindowMomentum({
    required this.windowName,
    required this.windowDays,
    required this.observationCount,
    required this.presentCount,
    required this.direction,
    this.growthRatio,
    this.absoluteChange,
    this.reason,
  });

  final String windowName;
  final int windowDays;
  final int observationCount;
  final int presentCount;
  final String direction;
  final double? growthRatio;
  final double? absoluteChange;
  final String? reason;

  factory TrendWindowMomentum.fromJson(Map<String, dynamic> json) =>
      TrendWindowMomentum(
        windowName: json['windowName'] as String,
        windowDays: (json['windowDays'] as num).toInt(),
        observationCount: (json['observationCount'] as num).toInt(),
        presentCount: (json['presentCount'] as num).toInt(),
        direction: json['direction'] as String,
        growthRatio: (json['growthRatio'] as num?)?.toDouble(),
        absoluteChange: (json['absoluteChange'] as num?)?.toDouble(),
        reason: json['reason'] as String?,
      );
}

class TrendSignalAssessment {
  const TrendSignalAssessment({
    required this.signalKind,
    required this.unit,
    required this.isRelative,
    required this.aggregationInterval,
    required this.geoScope,
    required this.sources,
    required this.observationCount,
    required this.presentCount,
    required this.missingCount,
    required this.explicitZeroCount,
    this.latestValue,
    this.latestObservedAt,
    this.meanValue,
    this.growthRatio,
    this.absoluteChange,
    required this.growthStatus,
    required this.windowMomentum,
    required this.accelerationState,
    this.momentumDelta,
    required this.sustainedPeriods,
    this.persistenceRatio,
    required this.isTemporarySpike,
    required this.isDeclining,
    required this.isDemandClaim,
    required this.nonImplicationNote,
  });

  final String signalKind;
  final String unit;
  final bool isRelative;
  final String aggregationInterval;
  final String geoScope;
  final List<String> sources;
  final int observationCount;
  final int presentCount;
  final int missingCount;
  final int explicitZeroCount;
  final double? latestValue;
  final String? latestObservedAt;
  final double? meanValue;
  final double? growthRatio;
  final double? absoluteChange;
  final String growthStatus;
  final List<TrendWindowMomentum> windowMomentum;
  final String accelerationState;
  final double? momentumDelta;
  final int sustainedPeriods;
  final double? persistenceRatio;
  final bool isTemporarySpike;
  final bool isDeclining;
  final bool isDemandClaim;
  final String nonImplicationNote;

  factory TrendSignalAssessment.fromJson(Map<String, dynamic> json) =>
      TrendSignalAssessment(
        signalKind: json['signalKind'] as String,
        unit: json['unit'] as String,
        isRelative: json['isRelative'] as bool,
        aggregationInterval: json['aggregationInterval'] as String,
        geoScope: json['geoScope'] as String,
        sources: _stringList(json['sources']),
        observationCount: (json['observationCount'] as num).toInt(),
        presentCount: (json['presentCount'] as num).toInt(),
        missingCount: (json['missingCount'] as num).toInt(),
        explicitZeroCount: (json['explicitZeroCount'] as num).toInt(),
        latestValue: (json['latestValue'] as num?)?.toDouble(),
        latestObservedAt: json['latestObservedAt'] as String?,
        meanValue: (json['meanValue'] as num?)?.toDouble(),
        growthRatio: (json['growthRatio'] as num?)?.toDouble(),
        absoluteChange: (json['absoluteChange'] as num?)?.toDouble(),
        growthStatus: json['growthStatus'] as String,
        windowMomentum: (json['windowMomentum'] as List)
            .map(
              (e) => TrendWindowMomentum.fromJson(
                Map<String, dynamic>.from(e as Map),
              ),
            )
            .toList(growable: false),
        accelerationState: json['accelerationState'] as String,
        momentumDelta: (json['momentumDelta'] as num?)?.toDouble(),
        sustainedPeriods: (json['sustainedPeriods'] as num).toInt(),
        persistenceRatio: (json['persistenceRatio'] as num?)?.toDouble(),
        isTemporarySpike: json['isTemporarySpike'] as bool,
        isDeclining: json['isDeclining'] as bool,
        isDemandClaim: json['isDemandClaim'] as bool,
        nonImplicationNote: json['nonImplicationNote'] as String,
      );
}

class TrendLifecycle {
  const TrendLifecycle({
    required this.stage,
    required this.d6Stage,
    required this.isTemporarySpike,
    required this.sustainedPeriods,
    required this.reasons,
  });

  final String stage;
  final String d6Stage;
  final bool isTemporarySpike;
  final int sustainedPeriods;
  final List<String> reasons;

  bool get isInsufficientEvidence => stage == 'insufficient_evidence';

  factory TrendLifecycle.fromJson(Map<String, dynamic> json) => TrendLifecycle(
    stage: json['stage'] as String,
    d6Stage: json['d6Stage'] as String,
    isTemporarySpike: json['isTemporarySpike'] as bool,
    sustainedPeriods: (json['sustainedPeriods'] as num).toInt(),
    reasons: _stringList(json['reasons']),
  );
}

class TrendFreshness {
  const TrendFreshness({
    required this.status,
    this.freshestAgeHours,
    this.oldestAgeHours,
    required this.referenceTimeSource,
    required this.futureDatedExcluded,
    required this.retrievalTimeIgnored,
  });

  final String status;
  final double? freshestAgeHours;
  final double? oldestAgeHours;
  final String referenceTimeSource;
  final int futureDatedExcluded;
  final bool retrievalTimeIgnored;

  bool get isStale => status == 'stale';

  factory TrendFreshness.fromJson(Map<String, dynamic> json) => TrendFreshness(
    status: json['status'] as String,
    freshestAgeHours: (json['freshestAgeHours'] as num?)?.toDouble(),
    oldestAgeHours: (json['oldestAgeHours'] as num?)?.toDouble(),
    referenceTimeSource: json['referenceTimeSource'] as String,
    futureDatedExcluded: (json['futureDatedExcluded'] as num).toInt(),
    retrievalTimeIgnored: json['retrievalTimeIgnored'] as bool,
  );
}

class TrendGeographicApplicability {
  const TrendGeographicApplicability({
    required this.observedGeographies,
    this.requestedGeography,
    required this.status,
    required this.isRegionalOnly,
    required this.note,
  });

  final List<String> observedGeographies;
  final String? requestedGeography;
  final String status;
  final bool isRegionalOnly;
  final String note;

  factory TrendGeographicApplicability.fromJson(Map<String, dynamic> json) =>
      TrendGeographicApplicability(
        observedGeographies: _stringList(json['observedGeographies']),
        requestedGeography: json['requestedGeography'] as String?,
        status: json['status'] as String,
        isRegionalOnly: json['isRegionalOnly'] as bool,
        note: json['note'] as String,
      );
}

class TrendSeasonalApplicability {
  const TrendSeasonalApplicability({
    required this.status,
    required this.observedSeasons,
    this.requestedSeason,
  });

  final String status;
  final List<String> observedSeasons;
  final String? requestedSeason;

  factory TrendSeasonalApplicability.fromJson(Map<String, dynamic> json) =>
      TrendSeasonalApplicability(
        status: json['status'] as String,
        observedSeasons: _stringList(json['observedSeasons']),
        requestedSeason: json['requestedSeason'] as String?,
      );
}

class TrendEvidenceAgreement {
  const TrendEvidenceAgreement({
    required this.coverageCount,
    required this.distinctSources,
    required this.independentUnderlyingSources,
    required this.agreementStatus,
    required this.disagreements,
    required this.sufficiency,
    required this.confidence,
    required this.syntheticExcludedCount,
  });

  final int coverageCount;
  final int distinctSources;
  final int independentUnderlyingSources;
  final String agreementStatus;
  final List<String> disagreements;
  final String sufficiency;
  final double confidence;
  final int syntheticExcludedCount;

  bool get isInsufficient => sufficiency == 'insufficient';
  bool get isConflicting =>
      agreementStatus == 'conflicting' || disagreements.isNotEmpty;

  factory TrendEvidenceAgreement.fromJson(Map<String, dynamic> json) =>
      TrendEvidenceAgreement(
        coverageCount: (json['coverageCount'] as num).toInt(),
        distinctSources: (json['distinctSources'] as num).toInt(),
        independentUnderlyingSources:
            (json['independentUnderlyingSources'] as num).toInt(),
        agreementStatus: json['agreementStatus'] as String,
        disagreements: _stringList(json['disagreements']),
        sufficiency: json['sufficiency'] as String,
        confidence: (json['confidence'] as num).toDouble(),
        syntheticExcludedCount:
            (json['syntheticExcludedCount'] as num).toInt(),
      );
}

class TrendAvailabilityAndAdoption {
  const TrendAvailabilityAndAdoption({
    required this.marketAvailability,
    required this.observedAdoption,
    required this.demandSignalAvailable,
  });

  final String marketAvailability;
  final String observedAdoption;
  final bool demandSignalAvailable;

  factory TrendAvailabilityAndAdoption.fromJson(Map<String, dynamic> json) =>
      TrendAvailabilityAndAdoption(
        marketAvailability: json['marketAvailability'] as String,
        observedAdoption: json['observedAdoption'] as String,
        demandSignalAvailable: json['demandSignalAvailable'] as bool,
      );
}

class TrendPersonalRelevance {
  const TrendPersonalRelevance({
    required this.relevanceStatus,
    required this.practicalFeasibility,
    required this.supportingReasons,
    required this.hardExclusions,
    required this.practicalConstraints,
    required this.wardrobeCompatibility,
    required this.appearanceCompatibility,
    required this.styleAdaptationNotes,
    required this.missingInformation,
    required this.userModelConsumption,
  });

  final String relevanceStatus;
  final String practicalFeasibility;
  final List<String> supportingReasons;
  final List<String> hardExclusions;
  final List<String> practicalConstraints;
  final String wardrobeCompatibility;
  final String appearanceCompatibility;
  final List<String> styleAdaptationNotes;
  final List<String> missingInformation;
  final List<Map<String, String>> userModelConsumption;

  bool get isUnknown => relevanceStatus == 'unknown';

  factory TrendPersonalRelevance.fromJson(Map<String, dynamic> json) =>
      TrendPersonalRelevance(
        relevanceStatus: json['relevanceStatus'] as String,
        practicalFeasibility: json['practicalFeasibility'] as String,
        supportingReasons: _stringList(json['supportingReasons']),
        hardExclusions: _stringList(json['hardExclusions']),
        practicalConstraints: _stringList(json['practicalConstraints']),
        wardrobeCompatibility: json['wardrobeCompatibility'] as String,
        appearanceCompatibility: json['appearanceCompatibility'] as String,
        styleAdaptationNotes: _stringList(json['styleAdaptationNotes']),
        missingInformation: _stringList(json['missingInformation']),
        userModelConsumption: (json['userModelConsumption'] as List)
            .map(
              (e) => Map<String, String>.from(
                (e as Map).map(
                  (k, v) => MapEntry(k.toString(), v?.toString() ?? ''),
                ),
              ),
            )
            .toList(growable: false),
      );
}

class TrendRepositoryFetchStatus {
  const TrendRepositoryFetchStatus({
    required this.sourceName,
    required this.status,
    required this.observationCount,
    required this.syntheticCount,
    this.detail,
  });

  final String sourceName;
  final String status;
  final int observationCount;
  final int syntheticCount;
  final String? detail;

  factory TrendRepositoryFetchStatus.fromJson(Map<String, dynamic> json) =>
      TrendRepositoryFetchStatus(
        sourceName: json['sourceName'] as String,
        status: json['status'] as String,
        observationCount: (json['observationCount'] as num).toInt(),
        syntheticCount: (json['syntheticCount'] as num).toInt(),
        detail: json['detail'] as String?,
      );
}

class TrendEligibility {
  const TrendEligibility({
    required this.staticKnowledgeCustomerEligible,
    required this.dynamicObservationsPresent,
    required this.internalEvaluationComplete,
    required this.customerEligible,
    required this.releaseAuthorized,
    required this.reasons,
  });

  final bool staticKnowledgeCustomerEligible;
  final bool dynamicObservationsPresent;
  final bool internalEvaluationComplete;
  final bool customerEligible;
  final bool releaseAuthorized;
  final List<String> reasons;

  factory TrendEligibility.fromJson(Map<String, dynamic> json) =>
      TrendEligibility(
        staticKnowledgeCustomerEligible:
            json['staticKnowledgeCustomerEligible'] as bool,
        dynamicObservationsPresent: json['dynamicObservationsPresent'] as bool,
        internalEvaluationComplete: json['internalEvaluationComplete'] as bool,
        customerEligible: json['customerEligible'] as bool,
        releaseAuthorized: json['releaseAuthorized'] as bool,
        reasons: _stringList(json['reasons']),
      );
}

class TrendEvaluationResult {
  const TrendEvaluationResult({
    required this.contractVersion,
    required this.resultType,
    required this.status,
    this.evaluationVersion,
    this.policyStatus,
    this.windowStart,
    this.windowEnd,
    this.evaluatedAt,
    this.conceptResolution,
    this.signalAssessments = const [],
    this.trendStrength,
    this.lifecycle,
    this.freshness,
    this.geographicApplicability,
    this.seasonalApplicability,
    this.evidenceAgreement,
    this.availabilityAndAdoption,
    this.personalRelevance,
    this.repositoryStatuses = const [],
    this.provenanceClasses = const [],
    this.personalContextSource,
    this.eligibility,
    this.knowledgeRefs = const [],
    this.unknownInformation = const [],
    this.limitations = const [],
  });

  static const String supportedContractVersion = 'k14.3.v1';
  static const String expectedResultType = 'trend_evaluation';

  final String contractVersion;
  final String resultType;
  final String status;
  final String? evaluationVersion;
  final String? policyStatus;
  final String? windowStart;
  final String? windowEnd;
  final String? evaluatedAt;
  final TrendConceptResolution? conceptResolution;
  final List<TrendSignalAssessment> signalAssessments;
  final double? trendStrength;
  final TrendLifecycle? lifecycle;
  final TrendFreshness? freshness;
  final TrendGeographicApplicability? geographicApplicability;
  final TrendSeasonalApplicability? seasonalApplicability;
  final TrendEvidenceAgreement? evidenceAgreement;
  final TrendAvailabilityAndAdoption? availabilityAndAdoption;
  final TrendPersonalRelevance? personalRelevance;
  final List<TrendRepositoryFetchStatus> repositoryStatuses;
  final List<String> provenanceClasses;
  final String? personalContextSource;
  final TrendEligibility? eligibility;
  final List<Map<String, dynamic>> knowledgeRefs;
  final List<String> unknownInformation;
  final List<String> limitations;

  bool get isKnowledgeUnavailable => status == 'knowledge_unavailable';

  bool get hasSyntheticOrFixtureProvenance =>
      provenanceClasses.any((c) {
        final lower = c.toLowerCase();
        return lower.contains('synthetic') || lower.contains('fixture');
      }) ||
      repositoryStatuses.any((r) {
        final lower = r.status.toLowerCase();
        return lower.contains('synthetic') || lower.contains('fixture');
      });

  bool get isProvisionalPolicy => policyStatus == 'provisional_internal';

  bool get isApprovedPolicy =>
      policyStatus != null &&
      policyStatus!.trim().isNotEmpty &&
      !isProvisionalPolicy &&
      policyStatus!.toLowerCase().startsWith('approved');

  /// Fail-closed customer presentation gate:
  /// requires explicit `customerEligible == true`, `releaseAuthorized == true`,
  /// non-unavailable/non-invalid status, an approved policy, and no
  /// synthetic/fixture provenance.
  bool get isCustomerPresentable =>
      !isKnowledgeUnavailable &&
      status != 'invalid_request' &&
      isApprovedPolicy &&
      !hasSyntheticOrFixtureProvenance &&
      eligibility != null &&
      eligibility!.customerEligible &&
      eligibility!.releaseAuthorized;

  factory TrendEvaluationResult.fromJson(Map<String, dynamic> json) {
    final contractVersion = json['contractVersion'] as String?;
    if (contractVersion != supportedContractVersion) {
      throw UnsupportedTrendContractException(contractVersion);
    }
    final resultType = json['resultType'] as String?;
    if (resultType != expectedResultType) {
      throw const FormatException('Unexpected resultType');
    }
    return TrendEvaluationResult(
      contractVersion: contractVersion!,
      resultType: resultType!,
      status: json['status'] as String,
      evaluationVersion: json['evaluationVersion'] as String?,
      policyStatus: json['policyStatus'] as String?,
      windowStart: json['windowStart'] as String?,
      windowEnd: json['windowEnd'] as String?,
      evaluatedAt: json['evaluatedAt'] as String?,
      conceptResolution: json['conceptResolution'] is Map
          ? TrendConceptResolution.fromJson(
              Map<String, dynamic>.from(json['conceptResolution'] as Map),
            )
          : null,
      signalAssessments: (json['signalAssessments'] as List? ?? const [])
          .map(
            (e) => TrendSignalAssessment.fromJson(
              Map<String, dynamic>.from(e as Map),
            ),
          )
          .toList(growable: false),
      trendStrength: (json['trendStrength'] as num?)?.toDouble(),
      lifecycle: json['lifecycle'] is Map
          ? TrendLifecycle.fromJson(
              Map<String, dynamic>.from(json['lifecycle'] as Map),
            )
          : null,
      freshness: json['freshness'] is Map
          ? TrendFreshness.fromJson(
              Map<String, dynamic>.from(json['freshness'] as Map),
            )
          : null,
      geographicApplicability: json['geographicApplicability'] is Map
          ? TrendGeographicApplicability.fromJson(
              Map<String, dynamic>.from(
                json['geographicApplicability'] as Map,
              ),
            )
          : null,
      seasonalApplicability: json['seasonalApplicability'] is Map
          ? TrendSeasonalApplicability.fromJson(
              Map<String, dynamic>.from(json['seasonalApplicability'] as Map),
            )
          : null,
      evidenceAgreement: json['evidenceAgreement'] is Map
          ? TrendEvidenceAgreement.fromJson(
              Map<String, dynamic>.from(json['evidenceAgreement'] as Map),
            )
          : null,
      availabilityAndAdoption: json['availabilityAndAdoption'] is Map
          ? TrendAvailabilityAndAdoption.fromJson(
              Map<String, dynamic>.from(
                json['availabilityAndAdoption'] as Map,
              ),
            )
          : null,
      personalRelevance: json['personalRelevance'] is Map
          ? TrendPersonalRelevance.fromJson(
              Map<String, dynamic>.from(json['personalRelevance'] as Map),
            )
          : null,
      repositoryStatuses: (json['repositoryStatuses'] as List? ?? const [])
          .map(
            (e) => TrendRepositoryFetchStatus.fromJson(
              Map<String, dynamic>.from(e as Map),
            ),
          )
          .toList(growable: false),
      provenanceClasses: _stringList(json['provenanceClasses']),
      personalContextSource: json['personalContextSource'] as String?,
      eligibility: json['eligibility'] is Map
          ? TrendEligibility.fromJson(
              Map<String, dynamic>.from(json['eligibility'] as Map),
            )
          : null,
      knowledgeRefs: (json['knowledgeRefs'] as List? ?? const [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList(growable: false),
      unknownInformation: _stringList(json['unknownInformation']),
      limitations: _stringList(json['limitations']),
    );
  }
}

enum TrendIntelligenceFailureKind {
  network,
  rateLimited,
  unauthorized,
  knowledgeUnavailable,
  unsupportedContract,
  invalidResponse,
  invalidRequest,
  sessionChanged,
}

class TrendIntelligenceFailure {
  const TrendIntelligenceFailure(this.kind, {this.detail});

  final TrendIntelligenceFailureKind kind;
  final String? detail;

  bool get canRetry =>
      kind == TrendIntelligenceFailureKind.network ||
      kind == TrendIntelligenceFailureKind.rateLimited;

  String get message {
    switch (kind) {
      case TrendIntelligenceFailureKind.knowledgeUnavailable:
        return 'Trending intelligence is currently dormant or unavailable.';
      case TrendIntelligenceFailureKind.rateLimited:
        return 'Too many trend checks right now. Please try again in a moment.';
      case TrendIntelligenceFailureKind.unauthorized:
        return 'Sign in again to check personalized trend relevance.';
      case TrendIntelligenceFailureKind.sessionChanged:
        return 'Your session changed. Run the check again.';
      case TrendIntelligenceFailureKind.unsupportedContract:
        return 'Trend intelligence response version is not supported.';
      case TrendIntelligenceFailureKind.invalidResponse:
        return 'Unable to read trend intelligence response.';
      case TrendIntelligenceFailureKind.invalidRequest:
        return 'Unable to evaluate this fashion concept right now.';
      case TrendIntelligenceFailureKind.network:
        return 'Could not reach trending intelligence. Check your connection.';
    }
  }
}

class TrendIntelligenceOutcome {
  const TrendIntelligenceOutcome({
    this.result,
    this.failure,
    this.httpStatusCode,
  });

  final TrendEvaluationResult? result;
  final TrendIntelligenceFailure? failure;
  final int? httpStatusCode;
}

List<String> _stringList(dynamic value) {
  if (value is! List) return const [];
  return value.map((e) => e as String).toList(growable: false);
}
