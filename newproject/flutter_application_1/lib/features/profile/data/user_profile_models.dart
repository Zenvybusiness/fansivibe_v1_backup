import 'package:flutter/foundation.dart';
import 'structured_goal.dart';

/// Server-supplied evidence for an accepted scalar profile value.
@immutable
class UserAttributeProvenance {
  final Object value;
  final String source;
  final String? evidenceQuality;
  final String? algorithmVersion;
  final String? modelVersion;
  final String? analysisTimestamp;
  final String? acceptedAt;
  final String? captureTimestamp;
  final String? measurementMethod;
  final String? status;
  final String? sourceRunId;
  final double? confidence;
  final String? observedAt;
  final bool confirmedByUser;
  final String? confirmedAt;
  final String? confirmationMethod;
  final String? entryMethod;
  final List<String> limitations;

  const UserAttributeProvenance({
    required this.value,
    required this.source,
    this.sourceRunId,
    this.confidence,
    this.observedAt,
    this.confirmedByUser = false,
    this.confirmedAt,
    this.confirmationMethod,
    this.entryMethod,
    this.status,
    this.analysisTimestamp,
    this.acceptedAt,
    this.captureTimestamp,
    this.measurementMethod,
    this.modelVersion,
    this.algorithmVersion,
    this.evidenceQuality,
    this.limitations = const [],
  });

  bool get hasExplicitConfirmation =>
      confirmedByUser && confirmationMethod == 'explicit';

  /// Mirrors the backend's explicit-correction protection: a manual
  /// correction outranks older observations even before it is confirmed.
  bool get isExplicitCorrection =>
      entryMethod == 'explicit_correction' || source == 'manual_correction';

  /// True when this value must outrank unconfirmed observations.
  bool get isUserProtected => hasExplicitConfirmation || isExplicitCorrection;

  /// Existing wire states interpreted without inventing new values.
  /// "Not applicable" and "removed" are represented by an absent record.
  bool get isUnknown => status == null || status == 'unknown';
  bool get isEstimatedOrInferred =>
      status == 'estimated' || status == 'inferred';
  bool get isInsufficientEvidence => status == 'insufficient_evidence';
  bool get isPotentiallyOutdated => status == 'outdated';

  factory UserAttributeProvenance.fromJson(Map<String, dynamic> json) {
    String? text(String key) {
      final value = json[key];
      return value is String && value.trim().isNotEmpty ? value : null;
    }

    final confidence = json['confidence'];
    final limitations = json['limitations'];
    final confirmationMethod = text('confirmation_method');
    return UserAttributeProvenance(
      value: json['value'] as Object,
      source: text('source') ?? 'unknown',
      sourceRunId: text('source_run_id'),
      confidence: confidence is num && confidence >= 0 && confidence <= 1
          ? confidence.toDouble()
          : null,
      observedAt: text('observed_at'),
      confirmedByUser: json['confirmed_by_user'] == true,
      confirmedAt: text('confirmed_at'),
      confirmationMethod: confirmationMethod == 'explicit'
          ? confirmationMethod
          : null,
      entryMethod: text('entry_method'),
      status: text('status'),
      analysisTimestamp: text('analysis_timestamp'),
      acceptedAt: text('accepted_at'),
      captureTimestamp: text('capture_timestamp'),
      measurementMethod: text('measurement_method'),
      modelVersion: text('model_version'),
      algorithmVersion: text('algorithm_version'),
      evidenceQuality: text('evidence_quality'),
      limitations: limitations is List
          ? List.unmodifiable(limitations.whereType<String>())
          : const [],
    );
  }

  Map<String, dynamic> toJson() => {
    'value': value,
    'source': source,
    if (status != null) 'status': status,
    if (analysisTimestamp != null) 'analysis_timestamp': analysisTimestamp,
    if (acceptedAt != null) 'accepted_at': acceptedAt,
    if (captureTimestamp != null) 'capture_timestamp': captureTimestamp,
    if (measurementMethod != null) 'measurement_method': measurementMethod,
    if (modelVersion != null) 'model_version': modelVersion,
    if (algorithmVersion != null) 'algorithm_version': algorithmVersion,
    if (evidenceQuality != null) 'evidence_quality': evidenceQuality,
    if (limitations.isNotEmpty) 'limitations': limitations,
    if (sourceRunId != null) 'source_run_id': sourceRunId,
    if (confidence != null) 'confidence': confidence,
    if (observedAt != null) 'observed_at': observedAt,
    'confirmed_by_user': confirmedByUser,
    if (confirmedAt != null) 'confirmed_at': confirmedAt,
    if (confirmationMethod != null) 'confirmation_method': confirmationMethod,
    if (entryMethod != null) 'entry_method': entryMethod,
  };
}

/// Typed representation of the user's style profile (biometrics and archetype).
@immutable
class UserStyleProfile {
  static const measurementFields = [
    'heightCm',
    'shoulderWidthCm',
    'chestCircumferenceCm',
    'waistCircumferenceCm',
    'hipCircumferenceCm',
    'neckCircumferenceCm',
    'upperArmCircumferenceCm',
    'thighCircumferenceCm',
    'inseamCm',
    'armLengthCm',
    'torsoLengthCm',
    'footLengthCm',
  ];
  static const lengthFields = ['hairLengthCm', 'beardLengthCm'];
  static const appearanceMeasurementFields = [
    ...measurementFields,
    ...lengthFields,
  ];
  static const booleanAppearanceFields = ['beardPresent', 'cowlickPresent'];

  static const currentAppearanceFields = [
    'skinUndertone',
    'skinSurfaceAppearance',
    'skinVisibleTexture',
    'skinToneEvenness',
    'bodyShape',
    ...measurementFields,
    'torsoLegProportion',
    'shoulderSlope',
    'usualPostureAppearance',
    'hairTexture',
    'hairLengthCategory',
    'hairCoveragePattern',
    'hairGrowthDirection',
    'cowlickPresent',
    'hairLengthCm',
    'hairColor',
    'hairlineBoundaryShape',
    'foreheadHeightCategory',
    'jawlineShape',
    'chinShape',
    'cheekboneProminence',
    'currentHairstyleId',
    'beardPresent',
    'currentBeardStyleId',
    'beardCoveragePattern',
    'beardGrowthDirection',
    'beardLengthCm',
    'beardDensity',
    'beardColor',
    'beardLengthCategory',
  ];

  Object? appearanceValue(String key) {
    if (!currentAppearanceFields.contains(key)) return null;
    final value = extra[key];
    if (appearanceMeasurementFields.contains(key)) {
      return value is num && value.isFinite && value > 0 ? value : null;
    }
    if (booleanAppearanceFields.contains(key)) {
      return value is bool ? value : null;
    }
    return value is String && value.isNotEmpty ? value : null;
  }

  final String? faceShape;
  final String? skinTone;
  final String? bodyType;
  final String? hairType;
  final String? hairDensity;
  final String? styleType;
  final String? sourceRunId;
  final Map<String, dynamic> extra;

  const UserStyleProfile({
    this.faceShape,
    this.skinTone,
    this.bodyType,
    this.hairType,
    this.hairDensity,
    this.styleType,
    this.sourceRunId,
    this.extra = const {},
  });

  factory UserStyleProfile.fromJson(Map<String, dynamic> json) {
    return UserStyleProfile(
      faceShape: json['faceShape'] as String? ?? json['face_shape'] as String?,
      skinTone: json['skinTone'] as String? ?? json['skin_tone'] as String?,
      bodyType: json['bodyType'] as String? ?? json['body_type'] as String?,
      hairType: json['hairType'] as String? ?? json['hair_type'] as String?,
      hairDensity:
          json['hairDensity'] as String? ?? json['hair_density'] as String?,
      styleType: json['styleType'] as String? ?? json['style_type'] as String?,
      sourceRunId:
          json['sourceRunId'] as String? ?? json['source_run_id'] as String?,
      extra: Map<String, dynamic>.from(json),
    );
  }

  Map<String, dynamic> toJson() => {
    if (faceShape != null) 'faceShape': faceShape,
    if (skinTone != null) 'skinTone': skinTone,
    if (bodyType != null) 'bodyType': bodyType,
    if (hairType != null) 'hairType': hairType,
    if (hairDensity != null) 'hairDensity': hairDensity,
    if (styleType != null) 'styleType': styleType,
    if (sourceRunId != null) 'sourceRunId': sourceRunId,
    ...extra,
  };

  UserStyleProfile copyWith({
    String? faceShape,
    String? skinTone,
    String? bodyType,
    String? hairType,
    String? hairDensity,
    String? styleType,
    String? sourceRunId,
    Map<String, dynamic>? extra,
  }) {
    return UserStyleProfile(
      faceShape: faceShape ?? this.faceShape,
      skinTone: skinTone ?? this.skinTone,
      bodyType: bodyType ?? this.bodyType,
      hairType: hairType ?? this.hairType,
      hairDensity: hairDensity ?? this.hairDensity,
      styleType: styleType ?? this.styleType,
      sourceRunId: sourceRunId ?? this.sourceRunId,
      extra: extra ?? this.extra,
    );
  }

  UserStyleProfile applyPatch(Map<String, dynamic> patch) {
    final merged = <String, dynamic>{...toJson()};
    for (final entry in patch.entries) {
      if (entry.value == null) {
        merged.remove(entry.key);
      } else {
        merged[entry.key] = entry.value;
      }
    }
    return UserStyleProfile.fromJson(merged);
  }

  String? scalarValue(String key) => switch (key) {
    'faceShape' => faceShape,
    'skinTone' => skinTone,
    'bodyType' => bodyType,
    'hairType' => hairType,
    'hairDensity' => hairDensity,
    'styleType' => styleType,
    _ => null,
  };

  /// Whether all 4 primary style biometrics/archetypes are populated.
  bool get isAssessed =>
      faceShape != null &&
      faceShape!.trim().isNotEmpty &&
      faceShape!.toLowerCase() != 'unknown' &&
      faceShape!.toLowerCase() != 'pending assessment' &&
      skinTone != null &&
      skinTone!.trim().isNotEmpty &&
      bodyType != null &&
      bodyType!.trim().isNotEmpty &&
      styleType != null &&
      styleType!.trim().isNotEmpty;

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is UserStyleProfile &&
        other.faceShape == faceShape &&
        other.skinTone == skinTone &&
        other.bodyType == bodyType &&
        other.hairType == hairType &&
        other.hairDensity == hairDensity &&
        other.styleType == styleType &&
        other.sourceRunId == sourceRunId &&
        currentAppearanceFields.every(
          (key) => other.appearanceValue(key) == appearanceValue(key),
        );
  }

  @override
  int get hashCode => Object.hash(
    faceShape,
    skinTone,
    bodyType,
    hairType,
    hairDensity,
    styleType,
    sourceRunId,
    Object.hashAll(currentAppearanceFields.map(appearanceValue)),
  );
}

/// Scalar wire identifiers accepted by the profile action endpoint.
enum ProfileAttribute {
  faceShape,
  skinTone,
  bodyType,
  hairType,
  hairDensity,
  styleType;

  String normalize(String value) {
    final trimmed = value.trim();
    if (this == styleType) return trimmed;
    final lower = trimmed.toLowerCase();
    return this == faceShape && lower == 'rectangle' ? 'rectangular' : lower;
  }
}

/// The authoritative User Profile model returned by `GET /v1/users/me`.
@immutable
class ProfileLearningControls {
  const ProfileLearningControls({required this.enabled, this.evidenceCutoffAt});

  static ProfileLearningControls? parse(Object? raw) {
    if (raw is! Map || raw['enabled'] is! bool) return null;
    final stamp = raw['evidenceCutoffAt'];
    final parsed = stamp is String ? DateTime.tryParse(stamp) : null;
    if (stamp != null && (parsed == null || !parsed.isUtc)) return null;
    return ProfileLearningControls(
      enabled: raw['enabled'] as bool,
      evidenceCutoffAt: parsed,
    );
  }

  final bool enabled;
  final DateTime? evidenceCutoffAt;

  Map<String, Object?> toJson() => {
    'enabled': enabled,
    'evidenceCutoffAt': evidenceCutoffAt?.toIso8601String(),
  };
}

enum LearningControlAction { enable, disable, resetEvidence, resetDismissals }

class UserProfile {
  final String displayName;
  final UserStyleProfile styleProfile;
  final Map<String, dynamic> preferences;
  final Map<String, dynamic> settings;
  final Map<String, dynamic> flags;
  final int version;
  final bool hasServerVersion;
  final bool isLocalFallback;
  final Map<String, dynamic>? memorySummary;
  final SharedFacialProfile? facialProfile;
  final Map<String, UserAttributeProvenance> attributeEvidence;
  final Map<String, Map<String, String>> currentAppearanceOptions;
  final Map<String, Map<String, String>> stylePreferenceOptions;
  final Map<String, Map<String, String>> lifestyleOptions;
  final Map<String, String> budgetCurrencyOptions;
  final Map<String, dynamic> bodyProportions;
  final List<StructuredGoal> structuredGoals;
  final Map<String, List<String>> structuredGoalSubjects;
  final ProfileLearningControls? learningControls;

  const UserProfile({
    required this.displayName,
    required this.styleProfile,
    this.preferences = const {},
    this.settings = const {},
    this.flags = const {},
    required this.version,
    this.hasServerVersion = false,
    this.isLocalFallback = false,
    this.memorySummary,
    this.facialProfile,
    this.attributeEvidence = const {},
    this.currentAppearanceOptions = const {},
    this.stylePreferenceOptions = const {},
    this.lifestyleOptions = const {},
    this.budgetCurrencyOptions = const {},
    this.bodyProportions = const {},
    this.structuredGoals = const [],
    this.structuredGoalSubjects = const {},
    this.learningControls,
  });

  /// True only for a profile that came from the server, not a local mirror.
  bool get isAuthoritativeServerProfile => hasServerVersion && !isLocalFallback;

  /// Customer-authored Style DNA detail map.
  ///
  /// A key holding `null` is an explicit removal marker; an absent key means
  /// the information was never set.
  Map<String, Object?> get styleDnaDetails {
    final raw = preferences['style_dna_details'];
    if (raw is! Map) return const {};
    return Map.unmodifiable({
      for (final entry in raw.entries)
        entry.key.toString(): entry.value,
    });
  }

  /// Server-authoritative face shape, or null when the server has none.
  ///
  /// Precedence mirrors the backend: protected scalar (explicit confirmation
  /// or correction) > usable shared facial subject > stored scalar. Callers
  /// must treat null as unknown or removed and must not fall back to stale
  /// local mirrors while an authoritative server profile is present.
  String? get resolvedFaceShape {
    final scalar = styleProfile.faceShape;
    final evidence = attributeEvidence['face_shape'];
    if (evidence != null && evidence.isUserProtected) {
      final value = evidence.value;
      return value is String && value.trim().isNotEmpty ? value : scalar;
    }
    final facial = facialProfile?.canonicalFaceShape;
    if (facial != null && facial.isNotEmpty) return facial;
    return scalar;
  }

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    final rawStyle = json['styleProfile'] ?? json['style_profile'];
    final style = rawStyle is Map
        ? UserStyleProfile.fromJson(Map<String, dynamic>.from(rawStyle))
        : const UserStyleProfile();
    final rawEvidence = json['attributeEvidence'];
    final evidence = <String, UserAttributeProvenance>{};
    if (rawEvidence is Map) {
      for (final entry in rawEvidence.entries) {
        final key = entry.key;
        final item = entry.value;
        if (key is! String || item is! Map<String, dynamic>) continue;
        final value = style.scalarValue(key) ?? style.appearanceValue(key);
        if (value == null || value == '' || item['value'] != value) continue;
        evidence[key] = UserAttributeProvenance.fromJson(item);
      }
    }
    SharedFacialProfile? facialProfile;
    if (json['facialProfile'] case final Map<String, dynamic> facial) {
      try {
        facialProfile = SharedFacialProfile.fromJson(facial);
      } on TypeError {
        // A malformed optional projection should not prevent profile hydration.
      }
    }
    return UserProfile(
      learningControls: ProfileLearningControls.parse(json['learningControls']),
      displayName:
          json['displayName'] as String? ??
          json['display_name'] as String? ??
          '',
      styleProfile: style,
      attributeEvidence: Map.unmodifiable(evidence),
      structuredGoals: List.unmodifiable([
        if (json['structuredGoals'] case final List<Object?> goals)
          for (final raw in goals)
            if (StructuredGoal.fromJson(raw) case final goal?) goal,
      ]),
      structuredGoalSubjects: {
        if (json['structuredGoalSubjects']
            case final Map<String, dynamic> subjects)
          for (final entry in subjects.entries)
            if (entry.value case final List<Object?> values)
              entry.key: List.unmodifiable(values.whereType<String>()),
      },
      bodyProportions: json['bodyProportions'] is Map<String, dynamic>
          ? Map.unmodifiable(json['bodyProportions'] as Map<String, dynamic>)
          : const {},
      currentAppearanceOptions: {
        if (json['currentAppearanceOptions']
            case final Map<String, dynamic> fields)
          for (final field in fields.entries)
            if (field.value case final Map<String, dynamic> options)
              field.key: {
                for (final option in options.entries)
                  if (option.value is String)
                    option.key: option.value as String,
              },
      },
      stylePreferenceOptions: {
        if (json['stylePreferenceOptions']
            case final Map<String, dynamic> fields)
          for (final field in fields.entries)
            if (field.value case final Map<String, dynamic> options)
              field.key: {
                for (final option in options.entries)
                  if (option.value is String)
                    option.key: option.value as String,
              },
      },
      budgetCurrencyOptions: {
        if (json['budgetCurrencyOptions']
            case final Map<String, dynamic> options)
          for (final entry in options.entries)
            if (entry.value is String) entry.key: entry.value as String,
      },
      lifestyleOptions: {
        if (json['lifestyleOptions'] case final Map<String, dynamic> fields)
          for (final field in fields.entries)
            if (field.value case final Map<String, dynamic> options)
              field.key: {
                for (final option in options.entries)
                  if (option.value is String)
                    option.key: option.value as String,
              },
      },
      preferences: Map<String, dynamic>.from(
        json['preferences'] as Map? ?? const {},
      ),
      settings: Map<String, dynamic>.from(json['settings'] as Map? ?? const {}),
      flags: Map<String, dynamic>.from(json['flags'] as Map? ?? const {}),
      version: json['version'] is int ? json['version'] as int : 1,
      hasServerVersion: json['version'] is int && (json['version'] as int) >= 0,
      facialProfile: facialProfile,
      memorySummary: json['memorySummary'] != null
          ? Map<String, dynamic>.from(json['memorySummary'] as Map)
          : json['memory_summary'] != null
          ? Map<String, dynamic>.from(json['memory_summary'] as Map)
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
    if (learningControls != null)
      'learningControls': learningControls!.toJson(),
    'displayName': displayName,
    'styleProfile': styleProfile.toJson(),
    'preferences': preferences,
    'settings': settings,
    'flags': flags,
    'version': version,
    if (currentAppearanceOptions.isNotEmpty)
      'currentAppearanceOptions': currentAppearanceOptions,
    if (stylePreferenceOptions.isNotEmpty)
      'stylePreferenceOptions': stylePreferenceOptions,
    if (lifestyleOptions.isNotEmpty) 'lifestyleOptions': lifestyleOptions,
    if (budgetCurrencyOptions.isNotEmpty)
      'budgetCurrencyOptions': budgetCurrencyOptions,
    if (bodyProportions.isNotEmpty) 'bodyProportions': bodyProportions,
    if (structuredGoals.isNotEmpty)
      'structuredGoals': structuredGoals.map((goal) => goal.toJson()).toList(),
    if (structuredGoalSubjects.isNotEmpty)
      'structuredGoalSubjects': structuredGoalSubjects,
    if (attributeEvidence.isNotEmpty)
      'attributeEvidence': attributeEvidence.map(
        (key, item) => MapEntry(key, item.toJson()),
      ),
    if (memorySummary != null) 'memorySummary': memorySummary,
  };

  UserProfile copyWith({
    String? displayName,
    UserStyleProfile? styleProfile,
    Map<String, dynamic>? preferences,
    Map<String, dynamic>? settings,
    Map<String, dynamic>? flags,
    int? version,
    Map<String, dynamic>? memorySummary,
    Map<String, UserAttributeProvenance>? attributeEvidence,
  }) {
    final nextStyle = styleProfile ?? this.styleProfile;
    final evidence = attributeEvidence ?? this.attributeEvidence;
    return UserProfile(
      displayName: displayName ?? this.displayName,
      styleProfile: nextStyle,
      attributeEvidence: Map.unmodifiable({
        for (final entry in evidence.entries)
          if ((nextStyle.scalarValue(entry.key) ??
                  nextStyle.appearanceValue(entry.key)) ==
              entry.value.value)
            entry.key: entry.value,
      }),
      preferences: preferences ?? this.preferences,
      settings: settings ?? this.settings,
      flags: flags ?? this.flags,
      version: version ?? this.version,
      hasServerVersion: hasServerVersion,
      isLocalFallback: isLocalFallback,
      memorySummary: memorySummary ?? this.memorySummary,
      facialProfile: facialProfile,
      currentAppearanceOptions: currentAppearanceOptions,
      stylePreferenceOptions: stylePreferenceOptions,
      lifestyleOptions: lifestyleOptions,
      budgetCurrencyOptions: budgetCurrencyOptions,
      bodyProportions: bodyProportions,
      structuredGoals: structuredGoals,
      structuredGoalSubjects: structuredGoalSubjects,
      learningControls: learningControls,
    );
  }

  UserProfile applyPreferencePatch(Map<String, dynamic> patch) {
    final merged = <String, dynamic>{...preferences};
    for (final entry in patch.entries) {
      if (entry.value == null) {
        merged.remove(entry.key);
      } else {
        merged[entry.key] = entry.value;
      }
    }
    return copyWith(preferences: merged);
  }

  /// Empty profile representation for uninitialized or blank state.
  static const empty = UserProfile(
    displayName: '',
    styleProfile: UserStyleProfile(),
    version: 1,
  );

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is UserProfile &&
        other.displayName == displayName &&
        other.styleProfile == styleProfile &&
        other.version == version;
  }

  @override
  int get hashCode => Object.hash(displayName, styleProfile, version);
}

/// Evidence metadata for one of the 8 shared facial-analysis subjects.
@immutable
class FacialSubjectEvidence {
  final dynamic value;
  final String status;
  final String source;
  final double? confidence;
  final String evidenceQuality;
  final String? analysisTimestamp;
  final bool confirmedByUser;
  final List<String> limitations;
  final bool experimental;

  const FacialSubjectEvidence({
    this.value,
    this.status = 'unknown',
    this.source = 'unknown',
    this.confidence,
    this.evidenceQuality = 'unknown',
    this.analysisTimestamp,
    this.confirmedByUser = false,
    this.limitations = const [],
    this.experimental = false,
  });

  bool get isUsable =>
      (status == 'confirmed' ||
          status == 'estimated' ||
          status == 'inferred') &&
      value != null &&
      value.toString().isNotEmpty;

  factory FacialSubjectEvidence.fromJson(Map<String, dynamic> json) {
    final rawLims = json['limitations'];
    return FacialSubjectEvidence(
      value: json['value'],
      status: json['status'] as String? ?? 'unknown',
      source: json['source'] as String? ?? 'unknown',
      confidence: (json['confidence'] as num?)?.toDouble(),
      evidenceQuality: json['evidence_quality'] as String? ?? 'unknown',
      analysisTimestamp: json['analysis_timestamp'] is String
          ? json['analysis_timestamp'] as String
          : null,
      confirmedByUser: json['confirmed_by_user'] as bool? ?? false,
      limitations: rawLims is List
          ? rawLims.map((e) => e.toString()).toList()
          : const [],
      experimental: json['experimental'] as bool? ?? false,
    );
  }
}

/// Shared 8-subject facial profile returned by `/v1/users/me/facial-profile`.
@immutable
class SharedFacialProfile {
  final String schemaVersion;
  final String? updatedAt;
  final Map<String, String> journeyCompletions;
  final Map<String, FacialSubjectEvidence> subjects;

  const SharedFacialProfile({
    this.schemaVersion = 'facial-profile-v1',
    this.updatedAt,
    this.journeyCompletions = const {},
    this.subjects = const {},
  });

  FacialSubjectEvidence? subject(String key) => subjects[key];

  String? get canonicalFaceShape {
    final ev = subjects['face_shape'];
    if (ev != null && ev.isUsable && ev.value is String) {
      return (ev.value as String).trim().toLowerCase();
    }
    return null;
  }

  factory SharedFacialProfile.fromJson(Map<String, dynamic> json) {
    final rawSubjects = json['subjects'];
    final parsedSubjects = <String, FacialSubjectEvidence>{};
    if (rawSubjects is Map) {
      for (final entry in rawSubjects.entries) {
        if (entry.value is Map) {
          parsedSubjects[entry.key.toString()] = FacialSubjectEvidence.fromJson(
            Map<String, dynamic>.from(entry.value as Map),
          );
        }
      }
    }
    final rawCompletions =
        json['journeyCompletions'] ?? json['journey_completions'];
    final parsedCompletions = <String, String>{};
    if (rawCompletions is Map) {
      for (final entry in rawCompletions.entries) {
        if (entry.value != null) {
          parsedCompletions[entry.key.toString()] = entry.value.toString();
        }
      }
    }
    return SharedFacialProfile(
      schemaVersion: json['schemaVersion'] as String? ?? 'facial-profile-v1',
      updatedAt: json['updatedAt'] as String?,
      journeyCompletions: parsedCompletions,
      subjects: parsedSubjects,
    );
  }
}

/// Journey-specific reuse/skip assessment for the shared facial profile.
@immutable
class FacialProfileAssessment {
  final String journey;
  final bool canReuseFacialProfile;
  final bool needsFacialScan;
  final bool needsJourneyAnalysis;
  final bool journeyCompleted;
  final String recommendedAction;
  final String? faceShape;
  final List<String> requiredSubjects;
  final List<String> availableSubjects;
  final List<String> missingSubjects;
  final List<String> outdatedSubjects;
  final List<String> insufficientSubjects;

  const FacialProfileAssessment({
    required this.journey,
    required this.canReuseFacialProfile,
    required this.needsFacialScan,
    required this.needsJourneyAnalysis,
    required this.journeyCompleted,
    required this.recommendedAction,
    this.faceShape,
    this.requiredSubjects = const [],
    this.availableSubjects = const [],
    this.missingSubjects = const [],
    this.outdatedSubjects = const [],
    this.insufficientSubjects = const [],
  });

  factory FacialProfileAssessment.fromJson(Map<String, dynamic> json) {
    List<String> strList(String key) =>
        (json[key] as List?)?.map((e) => e.toString()).toList() ?? const [];

    return FacialProfileAssessment(
      journey: json['journey'] as String? ?? 'initial',
      canReuseFacialProfile: json['canReuseFacialProfile'] as bool? ?? false,
      needsFacialScan: json['needsFacialScan'] as bool? ?? true,
      needsJourneyAnalysis: json['needsJourneyAnalysis'] as bool? ?? true,
      journeyCompleted: json['journeyCompleted'] as bool? ?? false,
      recommendedAction:
          json['recommendedAction'] as String? ?? 'run_initial_scan',
      faceShape: json['faceShape'] as String?,
      requiredSubjects: strList('requiredSubjects'),
      availableSubjects: strList('availableSubjects'),
      missingSubjects: strList('missingSubjects'),
      outdatedSubjects: strList('outdatedSubjects'),
      insufficientSubjects: strList('insufficientSubjects'),
    );
  }
}

@immutable
class FacialProfileState {
  final SharedFacialProfile profile;
  final FacialProfileAssessment assessment;

  /// M2 scalar face shape when it is customer-protected. Null means the
  /// shared facial subject remains the best available evidence.
  final String? authoritativeFaceShape;

  const FacialProfileState({
    required this.profile,
    required this.assessment,
    this.authoritativeFaceShape,
  });

  /// Protected M2 value first, then the shared facial subject.
  String? get resolvedFaceShape =>
      authoritativeFaceShape ?? profile.canonicalFaceShape;

  factory FacialProfileState.fromJson(Map<String, dynamic> json) {
    return FacialProfileState(
      profile: SharedFacialProfile.fromJson(
        Map<String, dynamic>.from(json['facialProfile'] as Map? ?? const {}),
      ),
      assessment: FacialProfileAssessment.fromJson(
        Map<String, dynamic>.from(json['assessment'] as Map? ?? const {}),
      ),
    );
  }
}
