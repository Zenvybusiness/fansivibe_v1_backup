import 'package:flutter/foundation.dart';

/// User's primary goal for their beard journey.
enum BeardGoal {
  cleanShaven(
    code: 'clean_shaven',
    label: 'Keep clean-shaven',
    subtitle: 'Smooth, tidy finish with minimal irritation',
  ),
  growBeard(
    code: 'grow_beard',
    label: 'Grow a beard',
    subtitle: 'Build length and shape with clear milestones',
  ),
  maintainCurrent(
    code: 'maintain_current',
    label: 'Maintain current beard',
    subtitle: 'Keep your existing style sharp and balanced',
  ),
  reshapeStyle(
    code: 'reshape_style',
    label: 'Reshape or change style',
    subtitle: 'Adjust proportions, lines, or overall silhouette',
  );

  const BeardGoal({
    required this.code,
    required this.label,
    required this.subtitle,
  });

  final String code;
  final String label;
  final String subtitle;

  static BeardGoal? fromCode(String? raw) {
    if (raw == null) return null;
    for (final value in values) {
      if (value.code == raw) return value;
    }
    return null;
  }
}

/// Self-reported current beard length.
enum BeardCurrentLength {
  cleanShaven(
    code: 'clean_shaven',
    label: 'Clean-shaven',
    profileValue: null,
    beardPresent: false,
  ),
  stubble(
    code: 'stubble',
    label: 'Stubble',
    profileValue: 'stubble',
    beardPresent: true,
  ),
  short(
    code: 'short',
    label: 'Short',
    profileValue: 'short',
    beardPresent: true,
  ),
  medium(
    code: 'medium',
    label: 'Medium',
    profileValue: 'medium',
    beardPresent: true,
  ),
  long(code: 'long', label: 'Long', profileValue: 'long', beardPresent: true),
  notSure(
    code: 'not_sure',
    label: 'Not sure',
    profileValue: null,
    beardPresent: null,
  );

  const BeardCurrentLength({
    required this.code,
    required this.label,
    required this.profileValue,
    required this.beardPresent,
  });

  final String code;
  final String label;
  final String? profileValue;
  final bool? beardPresent;

  static BeardCurrentLength? fromProfile({
    bool? beardPresent,
    String? beardLengthCategory,
  }) {
    if (beardPresent == false) return BeardCurrentLength.cleanShaven;
    if (beardLengthCategory == null) return null;
    final norm = beardLengthCategory.trim().toLowerCase();
    for (final value in values) {
      if (value.profileValue == norm) return value;
    }
    return null;
  }

  static BeardCurrentLength? fromCode(String? raw) {
    if (raw == null) return null;
    for (final value in values) {
      if (value.code == raw) return value;
    }
    return null;
  }
}

/// Self-reported beard coverage & growth density pattern.
enum BeardCoverageOption {
  even(code: 'even', label: 'Even coverage', profileValue: 'even'),
  patchy(code: 'patchy', label: 'Patchy in spots', profileValue: 'patchy'),
  cheeksLessDense(
    code: 'cheeks_less_dense',
    label: 'Cheeks less dense',
    profileValue: 'cheeks_less_dense',
  ),
  chinLessDense(
    code: 'chin_less_dense',
    label: 'Chin less dense',
    profileValue: 'chin_less_dense',
  ),
  moustacheLessDense(
    code: 'moustache_less_dense',
    label: 'Moustache less dense',
    profileValue: 'moustache_less_dense',
  ),
  notSure(code: 'not_sure', label: 'Not sure', profileValue: null);

  const BeardCoverageOption({
    required this.code,
    required this.label,
    required this.profileValue,
  });

  final String code;
  final String label;
  final String? profileValue;

  static BeardCoverageOption? fromProfileValue(String? raw) {
    if (raw == null) return null;
    final norm = raw.trim().toLowerCase();
    for (final value in values) {
      if (value.profileValue == norm) return value;
    }
    return null;
  }

  static BeardCoverageOption? fromCode(String? raw) {
    if (raw == null) return null;
    for (final value in values) {
      if (value.code == raw) return value;
    }
    return null;
  }
}

/// Self-reported beard growth direction, where known.
enum BeardGrowthDirectionOption {
  downward(code: 'downward', label: 'Downward', profileValue: 'downward'),
  sideways(
    code: 'sideways',
    label: 'Sideways / outward',
    profileValue: 'sideways',
  ),
  mixed(code: 'mixed', label: 'Mixed / swirls', profileValue: 'mixed'),
  notSure(code: 'not_sure', label: 'Not sure', profileValue: null);

  const BeardGrowthDirectionOption({
    required this.code,
    required this.label,
    required this.profileValue,
  });

  final String code;
  final String label;
  final String? profileValue;

  static BeardGrowthDirectionOption? fromProfileValue(String? raw) {
    if (raw == null) return null;
    final norm = raw.trim().toLowerCase();
    for (final value in values) {
      if (value.profileValue == norm) return value;
    }
    return null;
  }

  static BeardGrowthDirectionOption? fromCode(String? raw) {
    if (raw == null) return null;
    for (final value in values) {
      if (value.code == raw) return value;
    }
    return null;
  }
}

/// Desired overall beard appearance.
enum BeardAppearanceStyle {
  natural(code: 'natural', label: 'Natural'),
  wellGroomed(code: 'well_groomed', label: 'Well-groomed'),
  rugged(code: 'rugged', label: 'Rugged'),
  sharp(code: 'sharp', label: 'Sharp'),
  minimal(code: 'minimal', label: 'Minimal');

  const BeardAppearanceStyle({required this.code, required this.label});
  final String code;
  final String label;

  static BeardAppearanceStyle? fromCode(String? raw) {
    if (raw == null) return null;
    for (final value in values) {
      if (value.code == raw) return value;
    }
    return null;
  }
}

/// Available daily/weekly maintenance time.
enum BeardMaintenanceTime {
  minimal(code: 'minimal', label: 'Minimal (2–3 min)'),
  moderate(code: 'moderate', label: 'Moderate (5–10 min)'),
  dedicated(code: 'dedicated', label: 'Dedicated (10+ min)');

  const BeardMaintenanceTime({required this.code, required this.label});
  final String code;
  final String label;

  static BeardMaintenanceTime? fromCode(String? raw) {
    if (raw == null) return null;
    for (final value in values) {
      if (value.code == raw) return value;
    }
    return null;
  }
}

/// Preserve and avoid constraints for Beard Advisor.
abstract final class BeardConstraintOptions {
  static const keepMoustache = 'Keep moustache';
  static const keepNaturalCheekLine = 'Keep natural cheek line';
  static const avoidSharpLines = 'Avoid sharp razor lines';
  static const avoidHeavyBulk = 'Avoid heavy/long bulk';
  static const avoidDailyRazor = 'Avoid daily razor shaving';
  static const sensitiveNeckSkin = 'Sensitive neck skin';

  static const List<String> all = [
    keepMoustache,
    keepNaturalCheekLine,
    avoidSharpLines,
    avoidHeavyBulk,
    avoidDailyRazor,
    sensitiveNeckSkin,
  ];
}

// ── Refinement dimensions ──

enum BeardRefinementLength {
  clean('clean', 'Clean-shaven'),
  stubble('stubble', 'Stubble (1–4 mm)'),
  short('short', 'Short (5–9 mm)'),
  medium('medium', 'Medium (10–18 mm)'),
  long('long', 'Long (20+ mm)');

  const BeardRefinementLength(this.code, this.label);
  final String code;
  final String label;
}

enum BeardCheekLine {
  natural('natural', 'Natural'),
  softlyTapered('softly_tapered', 'Softly tapered'),
  defined('defined', 'Defined crisp line');

  const BeardCheekLine(this.code, this.label);
  final String code;
  final String label;
}

enum BeardNeckline {
  naturalClean('natural_clean', 'Natural clean'),
  twoFingersAbove('two_fingers_above', '2 fingers above Adam’s apple'),
  taperedFade('tapered_fade', 'Tapered neck fade');

  const BeardNeckline(this.code, this.label);
  final String code;
  final String label;
}

enum BeardSideburnTransition {
  blended('blended', 'Blended'),
  tapered('tapered', 'Tapered'),
  defined('defined', 'Defined');

  const BeardSideburnTransition(this.code, this.label);
  final String code;
  final String label;
}

enum BeardFinish {
  naturalMatte('natural_matte', 'Natural matte'),
  conditionedSoft('conditioned_soft', 'Conditioned soft'),
  crispTrimmed('crisp_trimmed', 'Crisp trimmed');

  const BeardFinish(this.code, this.label);
  final String code;
  final String label;
}

@immutable
class BeardRefinement {
  const BeardRefinement({
    required this.length,
    required this.cheekLine,
    required this.neckline,
    required this.sideburnTransition,
    required this.finish,
  });

  final BeardRefinementLength length;
  final BeardCheekLine cheekLine;
  final BeardNeckline neckline;
  final BeardSideburnTransition sideburnTransition;
  final BeardFinish finish;

  BeardRefinement copyWith({
    BeardRefinementLength? length,
    BeardCheekLine? cheekLine,
    BeardNeckline? neckline,
    BeardSideburnTransition? sideburnTransition,
    BeardFinish? finish,
  }) {
    return BeardRefinement(
      length: length ?? this.length,
      cheekLine: cheekLine ?? this.cheekLine,
      neckline: neckline ?? this.neckline,
      sideburnTransition: sideburnTransition ?? this.sideburnTransition,
      finish: finish ?? this.finish,
    );
  }
}

@immutable
class BeardVisualReference {
  const BeardVisualReference({
    required this.assetPath,
    required this.viewLabel,
    required this.caption,
  });

  final String assetPath;
  final String viewLabel;
  final String caption;
}

@immutable
class BeardCatalogEntry {
  const BeardCatalogEntry({
    required this.id,
    required this.name,
    required this.assetPath,
    this.sideAssetPath,
    required this.tagline,
    required this.overallAppearance,
    required this.lengthCategory,
    required this.shapeCharacteristics,
    required this.cheekLineCharacteristics,
    required this.necklineCharacteristics,
    required this.maintenanceEffort,
    required this.coverageConsiderations,
    required this.compatibleConstraints,
    required this.incompatibleConstraints,
    required this.recommendedVisualReferences,
    this.negativeNoteKeywords = const [],
    required this.supportedGoals,
    required this.supportedAppearances,
    required this.requiresFullCheeks,
    this.requiresChinCoverage = true,
    this.requiresMoustacheCoverage = false,
    required this.hasMoustache,
    required this.requiresSharpLines,
    required this.isHeavyBulk,
    required this.isCleanShaven,
    required this.defaultRefinement,
    required this.maintenanceCadence,
    required this.trimmingGuidance,
    required this.bestFor,
  });

  final String id;
  final String name;
  final String assetPath;
  final String? sideAssetPath;
  final String tagline;
  final String overallAppearance;
  final String lengthCategory;
  final String shapeCharacteristics;
  final String cheekLineCharacteristics;
  final String necklineCharacteristics;
  final String maintenanceEffort; // low | medium | high
  final String coverageConsiderations;
  final List<String> compatibleConstraints;
  final List<String> incompatibleConstraints;
  final List<BeardVisualReference> recommendedVisualReferences;
  final List<String> negativeNoteKeywords;
  final List<BeardGoal> supportedGoals;
  final List<BeardAppearanceStyle> supportedAppearances;
  final bool requiresFullCheeks;
  final bool requiresChinCoverage;
  final bool requiresMoustacheCoverage;
  final bool hasMoustache;
  final bool requiresSharpLines;
  final bool isHeavyBulk;
  final bool isCleanShaven;
  final BeardRefinement defaultRefinement;
  final String maintenanceCadence;
  final String trimmingGuidance;
  final String bestFor;
}

@immutable
class BeardDirectionOption {
  const BeardDirectionOption({
    required this.entry,
    required this.refinement,
    required this.whySuitable,
    required this.tradeOffs,
    required this.maintenanceRequirements,
    required this.uncertainDetails,
  });

  final BeardCatalogEntry entry;
  final BeardRefinement refinement;
  final List<String> whySuitable;
  final List<String> tradeOffs;
  final List<String> maintenanceRequirements;
  final List<String> uncertainDetails;
}

@immutable
class BeardDirectionResult {
  const BeardDirectionResult({
    required this.currentDirection,
    required this.alternatives,
    required this.knownInfo,
    required this.userProvidedInfo,
    required this.unknownInfo,
    this.limitationNote,
    this.hasEligibleRecommendation = true,
  });

  final BeardDirectionOption? currentDirection;
  final List<BeardDirectionOption> alternatives;
  final List<String> knownInfo;
  final List<String> userProvidedInfo;
  final List<String> unknownInfo;
  final String? limitationNote;
  final bool hasEligibleRecommendation;
}

@immutable
class BeardRefinementConflict {
  const BeardRefinementConflict({
    required this.constraintLabel,
    required this.explanation,
    required this.attemptedLabel,
  });

  final String constraintLabel;
  final String explanation;
  final String attemptedLabel;
}

@immutable
class BeardBarberGuideData {
  const BeardBarberGuideData({
    required this.styleId,
    required this.styleName,
    required this.assetPath,
    this.sideAssetPath,
    this.visualReferences = const [],
    required this.practicalInstructions,
    required this.whatToPreserve,
    required this.whatToChange,
    required this.maintenanceSchedule,
    required this.confirmWithBarber,
  });

  final String styleId;
  final String styleName;
  final String assetPath;
  final String? sideAssetPath;
  final List<BeardVisualReference> visualReferences;
  final List<String> practicalInstructions;
  final List<String> whatToPreserve;
  final List<String> whatToChange;
  final List<String> maintenanceSchedule;
  final List<String> confirmWithBarber;
}

enum BeardProfileSyncStatus {
  idle,
  sessionOnly,
  noUpdates,
  synced,
  partial,
  failed,
}
