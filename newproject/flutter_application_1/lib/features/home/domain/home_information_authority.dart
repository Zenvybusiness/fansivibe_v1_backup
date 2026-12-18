import 'package:flutter/foundation.dart';

import 'home_customer_context.dart';

/// Information category for attribute-specific freshness evaluation.
enum HomeFactCategory {
  stableConfirmedCharacteristic,
  mutableAppearanceObservation,
  explicitPreference,
  budgetConstraint,
  eventDate,
  sessionIntention,
}

/// Result of separating hard-constraint eligibility from soft-preference ranking.
@immutable
class HomeEligibilityResult {
  const HomeEligibilityResult({
    required this.eligible,
    this.blockedReasons = const [],
    this.conflictingConstraints = const [],
    this.requiresCurrencyConfirmation = false,
  });

  final bool eligible;
  final List<String> blockedReasons;
  final List<String> conflictingConstraints;
  final bool requiresCurrencyConfirmation;
}

/// Pure authority, attribute-specific freshness, and precedence rules for Home.
///
/// Aligns with DEC-043 POL-05:
/// - Current confirmed stable characteristics, explicit preferences, and
///   budget constraints remain valid until changed, cleared, or deleted.
/// - Accepted scalar attribute history uses the 365-day retention ceiling.
/// - Unconfirmed or provenance-less mutable observations preserve uncertainty
///   (`HomeFreshness.unknown` + `requiresConfirmation`) instead of assuming
///   a calibrated freshness window that does not exist in the repository.
class HomeAuthorityResolver {
  const HomeAuthorityResolver({this.maxFreshnessAge = const Duration(days: 365)});

  final Duration maxFreshnessAge;

  static const Set<String> stableCharacteristicKeys = {
    'faceShape',
    'skinUndertone',
    'bodyType',
  };

  static HomeFactCategory categoryForScalarKey(String key) =>
      stableCharacteristicKeys.contains(key)
      ? HomeFactCategory.stableConfirmedCharacteristic
      : HomeFactCategory.mutableAppearanceObservation;

  /// Resolves freshness conservatively for scalar attribute history.
  HomeFreshness resolveFreshness(DateTime? observedAt, DateTime now) =>
      resolveFreshnessFor(
        HomeFactCategory.mutableAppearanceObservation,
        observedAt,
        now,
      );

  /// Resolves freshness according to information type without applying a
  /// blanket 365-day threshold to unrelated categories.
  HomeFreshness resolveFreshnessFor(
    HomeFactCategory category,
    DateTime? timestamp,
    DateTime now, {
    bool isExplicitConfirmed = false,
  }) {
    switch (category) {
      case HomeFactCategory.sessionIntention:
        return HomeFreshness.current;
      case HomeFactCategory.explicitPreference:
      case HomeFactCategory.budgetConstraint:
        // DEC-043 POL-05: explicit goals and preferences persist until changed
        // or deleted.
        return HomeFreshness.current;
      case HomeFactCategory.stableConfirmedCharacteristic:
        if (timestamp == null) return HomeFreshness.unknown;
        // Confirmed stable characteristics remain current until changed,
        // cleared, or deleted. Unconfirmed estimates still degrade.
        if (isExplicitConfirmed) return HomeFreshness.current;
        final age = now.difference(timestamp);
        if (age.isNegative) return HomeFreshness.current;
        return age > maxFreshnessAge
            ? HomeFreshness.stale
            : HomeFreshness.unknown;
      case HomeFactCategory.mutableAppearanceObservation:
        if (timestamp == null) return HomeFreshness.unknown;
        final age = now.difference(timestamp);
        if (age.isNegative) return HomeFreshness.current;
        if (age > maxFreshnessAge) return HomeFreshness.stale;
        return isExplicitConfirmed
            ? HomeFreshness.current
            : HomeFreshness.unknown;
      case HomeFactCategory.eventDate:
        if (timestamp == null) return HomeFreshness.unknown;
        final today = DateTime.utc(now.year, now.month, now.day);
        final eventDay = DateTime.utc(
          timestamp.year,
          timestamp.month,
          timestamp.day,
        );
        return eventDay.isBefore(today)
            ? HomeFreshness.stale
            : HomeFreshness.current;
    }
  }

  /// Resolves a scalar fact with provenance, conflict, cleared, and freshness checks.
  ///
  /// - [explicitlyCleared]: prevents older cached/estimated values from resurrecting it.
  /// - [estimatedCandidate]: never overwrites a confirmed fact.
  HomeContextFact<T> resolveScalarFact<T>({
    required String key,
    required T? value,
    required DateTime now,
    bool explicitlyCleared = false,
    bool confirmedByUser = false,
    String? confirmationMethod,
    String? source,
    DateTime? observedAt,
    DateTime? confirmedAt,
    int? revision,
    double? confidence,
    List<String> limitations = const [],
    Object? provenanceValue,
    bool hasConflict = false,
    HomeContextFact<T>? existingConfirmed,
  }) {
    if (explicitlyCleared) {
      return HomeContextFact<T>.cleared(key, observedAt: observedAt);
    }

    if (hasConflict ||
        (value != null && provenanceValue != null && value != provenanceValue)) {
      return HomeContextFact<T>(
        key: key,
        value: null,
        authority: HomeInformationAuthority.conflicting,
        freshness: resolveFreshness(confirmedAt ?? observedAt, now),
        source: source,
        observedAt: observedAt,
        confirmedAt: confirmedAt,
        revision: revision,
        confidence: confidence,
        limitations: limitations,
      );
    }

    if (value == null || (value is String && value.trim().isEmpty)) {
      if (existingConfirmed != null && existingConfirmed.isConfirmed) {
        return existingConfirmed;
      }
      return HomeContextFact<T>.unknown(key);
    }

    final isExplicitConfirmed =
        (confirmedByUser && confirmationMethod == 'explicit') ||
        source == 'user_explicit' ||
        source == 'user';

    if (!isExplicitConfirmed &&
        existingConfirmed != null &&
        existingConfirmed.isConfirmed) {
      // Estimated observations must not overwrite confirmed facts.
      return existingConfirmed;
    }

    final effectiveTime = confirmedAt ?? observedAt;
    final category = categoryForScalarKey(key);
    final freshness = resolveFreshnessFor(
      category,
      effectiveTime,
      now,
      isExplicitConfirmed: isExplicitConfirmed,
    );

    final requiresConfirmation =
        !isExplicitConfirmed || freshness != HomeFreshness.current;

    final authority = freshness == HomeFreshness.stale
        ? HomeInformationAuthority.stale
        : isExplicitConfirmed
        ? HomeInformationAuthority.confirmedObservation
        : HomeInformationAuthority.estimatedObservation;

    return HomeContextFact<T>(
      key: key,
      value: value,
      authority: authority,
      freshness: freshness,
      source: source ?? (isExplicitConfirmed ? 'user_explicit' : 'estimated'),
      observedAt: observedAt,
      confirmedAt: confirmedAt,
      revision: revision,
      confidence: confidence,
      limitations: limitations,
      requiresConfirmation: requiresConfirmation,
    );
  }

  /// Resolves an explicit preference fact (never treated as an inferred estimate).
  HomeContextFact<String> resolvePreference({
    required String key,
    required String? value,
    required DateTime now,
    bool explicitlyCleared = false,
    int? revision,
    DateTime? observedAt,
  }) {
    if (explicitlyCleared) {
      return HomeContextFact<String>.cleared(key, observedAt: observedAt);
    }
    if (value == null || value.trim().isEmpty) {
      return HomeContextFact<String>.unknown(key);
    }
    return HomeContextFact<String>(
      key: key,
      value: value.trim(),
      authority: HomeInformationAuthority.confirmedPreference,
      freshness: HomeFreshness.current,
      source: 'user_preference',
      observedAt: observedAt,
      confirmedAt: observedAt,
      revision: revision,
    );
  }

  /// Returns true if behavioural evidence may be read (never implies new collection).
  bool canUseBehaviouralEvidence(HomeCustomerContext context) =>
      context.customer.authenticated &&
      context.learningPermission.available &&
      context.learningPermission.enabled;

  /// Detects conflicting hard constraints or preference/constraint overlaps.
  List<String> detectConstraintConflicts(HomeCustomerContext context) {
    final conflicts = <String>[];
    final hard = context.hardConstraints;
    if (hard.budget.isConflicting) {
      conflicts.add('budget_min_exceeds_max');
    }

    final prefMaterials = (context.stylePreferences['preferredMaterials'] ?? const [])
        .map((e) => e.trim().toLowerCase())
        .toSet();
    final exclMaterials = hard.avoidMaterials
        .map((e) => e.trim().toLowerCase())
        .toSet();
    if (prefMaterials.intersection(exclMaterials).isNotEmpty) {
      conflicts.add('material_preferred_and_excluded');
    }

    final prefCategories =
        (context.stylePreferences['preferredGarmentCategories'] ?? const [])
            .map((e) => e.trim().toLowerCase())
            .toSet();
    final exclCategories = hard.avoidCategories
        .map((e) => e.trim().toLowerCase())
        .toSet();
    if (prefCategories.intersection(exclCategories).isNotEmpty) {
      conflicts.add('category_preferred_and_excluded');
    }

    final intention = context.currentIntention?.trim().toLowerCase();
    if (intention != null && intention.isNotEmpty) {
      for (final cat in exclCategories) {
        if (cat.isNotEmpty && intention.contains(cat)) {
          conflicts.add('intention_conflicts_with_excluded_category:$cat');
        }
      }
      for (final mat in exclMaterials) {
        if (mat.isNotEmpty && intention.contains(mat)) {
          conflicts.add('intention_conflicts_with_excluded_material:$mat');
        }
      }
      for (final brand in hard.avoidBrands) {
        final b = brand.trim().toLowerCase();
        if (b.isNotEmpty && intention.contains(b)) {
          conflicts.add('intention_conflicts_with_excluded_brand:$b');
        }
      }
    }
    return List.unmodifiable(conflicts);
  }

  /// Evaluates hard-constraint eligibility separately from soft-preference ranking.
  ///
  /// Current explicit intentions override soft preferences, but NEVER silently
  /// override applicable hard constraints (exclusions or valid budget bounds).
  HomeEligibilityResult evaluateEligibility(
    HomeCustomerContext context, {
    String? category,
    String? material,
    String? brand,
    num? price,
    String? currency,
    bool ignoreExplicitTaskConstraints = false,
  }) {
    final hard = context.hardConstraints;
    final blocked = <String>[];
    final conflicts = detectConstraintConflicts(context);
    var requiresCurrencyConfirmation = false;

    bool matchesAny(String? candidate, List<String> exclusions) {
      final norm = candidate?.trim().toLowerCase();
      if (norm == null || norm.isEmpty) return false;
      return exclusions.any((e) => e.trim().toLowerCase() == norm);
    }

    if (matchesAny(category, hard.avoidCategories)) {
      blocked.add('excluded_category:${category!.trim()}');
    }
    if (matchesAny(material, hard.avoidMaterials)) {
      blocked.add('excluded_material:${material!.trim()}');
    }
    if (matchesAny(brand, hard.avoidBrands)) {
      blocked.add('excluded_brand:${brand!.trim()}');
    }

    if (price != null && hard.budget.hasAnyBound) {
      if (hard.budget.isConflicting) {
        blocked.add('conflicting_budget_bounds');
      } else if (!hard.budget.hasCurrency) {
        requiresCurrencyConfirmation = true;
      } else if (currency != null &&
          currency.trim().isNotEmpty &&
          currency.trim().toUpperCase() !=
              hard.budget.currency!.trim().toUpperCase()) {
        requiresCurrencyConfirmation = true;
        blocked.add('budget_currency_mismatch');
      } else {
        if (hard.budget.minBudget != null && price < hard.budget.minBudget!) {
          blocked.add('below_min_budget');
        }
        if (hard.budget.maxBudget != null && price > hard.budget.maxBudget!) {
          blocked.add('above_max_budget');
        }
      }
    }

    // Explicit task intention cannot silently override a hard constraint.
    if (!ignoreExplicitTaskConstraints && conflicts.isNotEmpty) {
      for (final c in conflicts) {
        if (c.startsWith('intention_conflicts_with_')) {
          blocked.add(c);
        }
      }
    }

    return HomeEligibilityResult(
      eligible: blocked.isEmpty && !requiresCurrencyConfirmation,
      blockedReasons: List.unmodifiable(blocked),
      conflictingConstraints: conflicts,
      requiresCurrencyConfirmation: requiresCurrencyConfirmation,
    );
  }

  /// Explicit task-local intention overrides historical soft preferences.
  ///
  /// Note: This selects prioritization focus ONLY; hard-constraint
  /// eligibility must still be enforced independently via [evaluateEligibility].
  String? effectiveTaskFocus(HomeCustomerContext context) {
    final intention = context.currentIntention?.trim();
    if (intention != null && intention.isNotEmpty) return intention;
    final localOccasion = context.taskLocalOccasion?.trim();
    if (localOccasion != null && localOccasion.isNotEmpty) return localOccasion;
    if (context.upcomingOccasions.isNotEmpty) {
      return context.upcomingOccasions.first.title;
    }
    if (context.activeGoals.isNotEmpty) {
      return context.activeGoals.first.outcome;
    }
    if (context.styleType.isUsableForPersonalization) {
      return context.styleType.value;
    }
    return null;
  }
}
