import 'package:flutter/foundation.dart';

/// Field-level provenance metadata matching Batch 1A architecture.
@immutable
class UserAttributeProvenance {
  final dynamic value;
  final String source;
  final String? sourceRunId;
  final double? confidence;
  final String? observedAt;
  final bool confirmedByUser;
  final String? confirmedAt;

  const UserAttributeProvenance({
    required this.value,
    required this.source,
    this.sourceRunId,
    this.confidence,
    this.observedAt,
    this.confirmedByUser = false,
    this.confirmedAt,
  });

  factory UserAttributeProvenance.fromJson(Map<String, dynamic> json) {
    return UserAttributeProvenance(
      value: json['value'],
      source: json['source'] as String? ?? 'unknown',
      sourceRunId: json['source_run_id'] as String?,
      confidence: (json['confidence'] as num?)?.toDouble(),
      observedAt: json['observed_at'] as String?,
      confirmedByUser: json['confirmed_by_user'] as bool? ?? false,
      confirmedAt: json['confirmed_at'] as String?,
    );
  }

  Map<String, dynamic> toJson() => {
    'value': value,
    'source': source,
    if (sourceRunId != null) 'source_run_id': sourceRunId,
    if (confidence != null) 'confidence': confidence,
    if (observedAt != null) 'observed_at': observedAt,
    'confirmed_by_user': confirmedByUser,
    if (confirmedAt != null) 'confirmed_at': confirmedAt,
  };
}

/// Typed representation of the user's style profile (biometrics and archetype).
@immutable
class UserStyleProfile {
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
        other.sourceRunId == sourceRunId;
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
  );
}

/// The authoritative User Profile model returned by `GET /v1/users/me`.
@immutable
class UserProfile {
  final String displayName;
  final UserStyleProfile styleProfile;
  final Map<String, dynamic> preferences;
  final Map<String, dynamic> settings;
  final Map<String, dynamic> flags;
  final int version;
  final Map<String, dynamic>? memorySummary;

  const UserProfile({
    required this.displayName,
    required this.styleProfile,
    this.preferences = const {},
    this.settings = const {},
    this.flags = const {},
    required this.version,
    this.memorySummary,
  });

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      displayName:
          json['displayName'] as String? ??
          json['display_name'] as String? ??
          '',
      styleProfile: json['styleProfile'] != null
          ? UserStyleProfile.fromJson(
              Map<String, dynamic>.from(json['styleProfile'] as Map),
            )
          : json['style_profile'] != null
          ? UserStyleProfile.fromJson(
              Map<String, dynamic>.from(json['style_profile'] as Map),
            )
          : const UserStyleProfile(),
      preferences: Map<String, dynamic>.from(
        json['preferences'] as Map? ?? const {},
      ),
      settings: Map<String, dynamic>.from(json['settings'] as Map? ?? const {}),
      flags: Map<String, dynamic>.from(json['flags'] as Map? ?? const {}),
      version: json['version'] as int? ?? 1,
      memorySummary: json['memorySummary'] != null
          ? Map<String, dynamic>.from(json['memorySummary'] as Map)
          : json['memory_summary'] != null
          ? Map<String, dynamic>.from(json['memory_summary'] as Map)
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
    'displayName': displayName,
    'styleProfile': styleProfile.toJson(),
    'preferences': preferences,
    'settings': settings,
    'flags': flags,
    'version': version,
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
  }) {
    return UserProfile(
      displayName: displayName ?? this.displayName,
      styleProfile: styleProfile ?? this.styleProfile,
      preferences: preferences ?? this.preferences,
      settings: settings ?? this.settings,
      flags: flags ?? this.flags,
      version: version ?? this.version,
      memorySummary: memorySummary ?? this.memorySummary,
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
  final bool confirmedByUser;
  final List<String> limitations;
  final bool experimental;

  const FacialSubjectEvidence({
    this.value,
    this.status = 'unknown',
    this.source = 'unknown',
    this.confidence,
    this.evidenceQuality = 'unknown',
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

  const FacialProfileState({required this.profile, required this.assessment});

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
