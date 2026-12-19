import 'package:flutter/foundation.dart';

enum GroomingFocusArea {
  skinCare(
    code: 'skin_care',
    label: 'Skin care',
    subtitle: 'Cleansing, hydration, and daily protection',
  ),
  beardCare(
    code: 'beard_care',
    label: 'Beard care',
    subtitle: 'Softening, skin comfort underneath, and conditioning',
  ),
  hairCare(
    code: 'hair_care',
    label: 'Hair care',
    subtitle: 'Scalp comfort, wash cadence, and lightweight control',
  ),
  generalHygiene(
    code: 'general_hygiene',
    label: 'General hygiene',
    subtitle: 'Body care, freshness, and tool upkeep',
  );

  const GroomingFocusArea({
    required this.code,
    required this.label,
    required this.subtitle,
  });

  final String code;
  final String label;
  final String subtitle;

  static GroomingFocusArea? fromCode(String? raw) {
    if (raw == null) return null;
    for (final v in values) {
      if (v.code == raw) return v;
    }
    return null;
  }
}

enum SkinTypeOption {
  normal('normal', 'Normal'),
  dry('dry', 'Dry'),
  oily('oily', 'Oily'),
  combination('combination', 'Combination'),
  sensitive('sensitive', 'Sensitive'),
  notSure('not_sure', 'Not sure');

  const SkinTypeOption(this.code, this.label);
  final String code;
  final String label;

  static SkinTypeOption? fromCode(String? raw) {
    if (raw == null) return null;
    for (final v in values) {
      if (v.code == raw) return v;
    }
    return null;
  }
}

enum SkinConcernOption {
  drynessFlaking('dryness_flaking', 'Dryness or flaking'),
  excessShine('excess_shine', 'Excess shine'),
  ingrownHairs('ingrown_hairs', 'Razor bumps / ingrown hairs'),
  dullness('dullness', 'Uneven tone / dullness'),
  rednessIrritation('redness_irritation', 'Redness or irritation'),
  none('none', 'None');

  const SkinConcernOption(this.code, this.label);
  final String code;
  final String label;

  static SkinConcernOption? fromCode(String? raw) {
    if (raw == null) return null;
    for (final v in values) {
      if (v.code == raw) return v;
    }
    return null;
  }
}

enum ProductSensitivityOption {
  fragranceFree('fragrance_free', 'Fragrance-free preferred'),
  alcoholFree('alcohol_free', 'Alcohol-free preferred'),
  gentleOnly('gentle_only', 'Gentle formulas only'),
  noneKnown('none_known', 'None known');

  const ProductSensitivityOption(this.code, this.label);
  final String code;
  final String label;

  static ProductSensitivityOption? fromCode(String? raw) {
    if (raw == null) return null;
    for (final v in values) {
      if (v.code == raw) return v;
    }
    return null;
  }
}

enum CurrentRoutineLevel {
  none('none', 'No set routine'),
  basic('basic', 'Basic (wash only)'),
  consistent('consistent', 'Consistent (2–3 steps)'),
  detailed('detailed', 'Detailed (4+ steps)');

  const CurrentRoutineLevel(this.code, this.label);
  final String code;
  final String label;

  static CurrentRoutineLevel? fromCode(String? raw) {
    if (raw == null) return null;
    for (final v in values) {
      if (v.code == raw) return v;
    }
    return null;
  }
}

enum GroomingTimeBudget {
  quick('quick', 'Quick (2–3 min)'),
  balanced('balanced', 'Balanced (5–8 min)'),
  thorough('thorough', 'Thorough (10+ min)');

  const GroomingTimeBudget(this.code, this.label);
  final String code;
  final String label;

  static GroomingTimeBudget? fromCode(String? raw) {
    if (raw == null) return null;
    for (final v in values) {
      if (v.code == raw) return v;
    }
    return null;
  }
}

enum GroomingBudgetTier {
  essential('essential', 'Essential / value'),
  midRange('mid_range', 'Mid-range'),
  premium('premium', 'Premium'),
  flexible('flexible', 'Flexible');

  const GroomingBudgetTier(this.code, this.label);
  final String code;
  final String label;

  static GroomingBudgetTier? fromCode(String? raw) {
    if (raw == null) return null;
    for (final v in values) {
      if (v.code == raw) return v;
    }
    return null;
  }
}

enum RoutineCadence { daily, weekly, monthly }

enum GroomingAdjustmentKind {
  consolidated('Consolidated'),
  deferredToWeekly('Deferred to weekly'),
  omittedForTimeBudget('Omitted (Quick budget)'),
  omittedForSafety('Omitted (safety)');

  const GroomingAdjustmentKind(this.label);
  final String label;
}

@immutable
class GroomingRoutineAdjustment {
  const GroomingRoutineAdjustment({
    required this.kind,
    required this.focusArea,
    required this.title,
    required this.reason,
  });

  final GroomingAdjustmentKind kind;
  final GroomingFocusArea focusArea;
  final String title;
  final String reason;

  Map<String, dynamic> toJson() => {
    'kind': kind.name,
    'focusArea': focusArea.label,
    'title': title,
    'reason': reason,
  };
}

enum GroomingVisualCategory {
  skinCare(code: 'skin_care', label: 'Skin care'),
  beardCare(code: 'beard_care', label: 'Beard care'),
  hairCare(code: 'hair_care', label: 'Hair care'),
  toolsAndProducts(code: 'tools_products', label: 'Tools & products');

  const GroomingVisualCategory({required this.code, required this.label});
  final String code;
  final String label;
}

@immutable
class GroomingVisualEntry {
  const GroomingVisualEntry({
    required this.id,
    required this.category,
    required this.title,
    required this.assetPath,
    required this.whatItIs,
    required this.usedFor,
    required this.whenAppropriate,
    required this.usageGuidance,
    required this.cautions,
    required this.relatedStepIds,
  });

  final String id;
  final GroomingVisualCategory category;
  final String title;
  final String assetPath;
  final String whatItIs;
  final String usedFor;
  final String whenAppropriate;
  final String usageGuidance;
  final String cautions;
  final List<String> relatedStepIds;
}

@immutable
class GroomingRoutineStep {
  const GroomingRoutineStep({
    required this.id,
    required this.cadence,
    required this.focusArea,
    required this.title,
    required this.purpose,
    required this.instructions,
    required this.frequency,
    required this.productCategory,
    required this.usageGuidance,
    required this.practicalAlternative,
    required this.timeEstimateMinutes,
    required this.orderIndex,
    this.dependsOnStepId,
    this.visualReferenceId,
    this.visualAssetPath,
    this.cautionNote,
  });

  final String id;
  final RoutineCadence cadence;
  final GroomingFocusArea focusArea;
  final String title;
  final String purpose;
  final String instructions;
  final String frequency;
  final String productCategory;
  final String usageGuidance;
  final String practicalAlternative;
  final int timeEstimateMinutes;
  final int orderIndex;
  final String? dependsOnStepId;
  final String? visualReferenceId;
  final String? visualAssetPath;
  final String? cautionNote;

  Map<String, dynamic> toJson() => {
    'id': id,
    'cadence': cadence.name,
    'focusArea': focusArea.label,
    'title': title,
    'purpose': purpose,
    'instructions': instructions,
    'frequency': frequency,
    'productCategory': productCategory,
    'usageGuidance': usageGuidance,
    'practicalAlternative': practicalAlternative,
    'timeEstimateMinutes': timeEstimateMinutes,
    'orderIndex': orderIndex,
    if (dependsOnStepId != null) 'dependsOnStepId': dependsOnStepId,
    if (visualReferenceId != null) 'visualReferenceId': visualReferenceId,
    if (visualAssetPath != null) 'visualAssetPath': visualAssetPath,
    if (cautionNote != null) 'cautionNote': cautionNote,
  };
}

@immutable
class GroomingRoutineResult {
  const GroomingRoutineResult({
    required this.summary,
    required this.dailySteps,
    required this.weeklySteps,
    required this.monthlySteps,
    required this.knownInfo,
    required this.unknownInfo,
    required this.safetyDisclaimer,
    this.limitationNote,
    this.budgetAdjustments = const [],
  });

  final String summary;
  final List<GroomingRoutineStep> dailySteps;
  final List<GroomingRoutineStep> weeklySteps;
  final List<GroomingRoutineStep> monthlySteps;
  final List<String> knownInfo;
  final List<String> unknownInfo;
  final String safetyDisclaimer;
  final String? limitationNote;
  final List<GroomingRoutineAdjustment> budgetAdjustments;

  bool get hasMonthlySteps => monthlySteps.isNotEmpty;
}

enum GroomingProfileSyncStatus {
  idle,
  sessionOnly,
  noUpdates,
  synced,
  partial,
  failed,
}

/// Optional read-only hair and beard context reused from the user's profile.
///
/// Sources:
/// - Hair: `styleProfile.hairType`, `styleProfile.appearanceValue('hairLengthCategory')`,
///   `settings.hairPreferences` (fallback `preferences.hairPreferences`),
///   and `settings.hairstyleAdvisor.hairStylingEffort`.
/// - Beard: `styleProfile.appearanceValue('beardPresent')`,
///   `styleProfile.appearanceValue('beardLengthCategory')`,
///   `settings.beardAdvisor.constraints`, `settings.beardAdvisor.beardGoal`,
///   and `settings.beardAdvisor.maintenanceTime`.
@immutable
class GroomingProfileContext {
  const GroomingProfileContext({
    this.hairType,
    this.hairLengthCategory,
    this.hairPreferences = const [],
    this.hairStylingEffort,
    this.beardPresent,
    this.beardLengthCategory,
    this.beardConstraints = const [],
    this.beardGoal,
    this.beardMaintenanceTime,
  });

  final String? hairType;
  final String? hairLengthCategory;
  final List<String> hairPreferences;
  final String? hairStylingEffort;
  final bool? beardPresent;
  final String? beardLengthCategory;
  final List<String> beardConstraints;
  final String? beardGoal;
  final String? beardMaintenanceTime;

  bool get hasHairContext =>
      _hasText(hairType) ||
      _hasText(hairLengthCategory) ||
      hairPreferences.isNotEmpty ||
      _hasText(hairStylingEffort);

  bool get hasBeardContext =>
      beardPresent != null ||
      _hasText(beardLengthCategory) ||
      beardConstraints.isNotEmpty ||
      _hasText(beardGoal) ||
      _hasText(beardMaintenanceTime);

  static bool _hasText(String? v) => v != null && v.trim().isNotEmpty;
}
