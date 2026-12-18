import 'package:flutter/foundation.dart';

import 'home_experience.dart';

/// Task-specific information-availability levels (Package C).
///
/// These levels describe information availability ONLY — never appearance
/// quality, personal suitability, or compatibility scores.
enum HomeSufficiencyLevel {
  d0('D0', 'No relevant information'),
  d1('D1', 'Basic relevant information'),
  d2('D2', 'Sufficient information for task'),
  d3('D3', 'Rich, current, relevant information'),
  unsupported('Unsupported', 'Task requirements not established');

  const HomeSufficiencyLevel(this.code, this.description);
  final String code;
  final String description;
}

@immutable
class HomeTaskSufficiency {
  const HomeTaskSufficiency({
    required this.domain,
    required this.level,
    this.availableSignals = const [],
    this.missingSignals = const [],
    this.hasStaleOrConflicting = false,
  });

  final HomeTaskDomain domain;
  final HomeSufficiencyLevel level;
  final List<String> availableSignals;
  final List<String> missingSignals;
  final bool hasStaleOrConflicting;
}

/// Evaluates information availability separately per supported task domain.
///
/// General browsing remains available at [HomeSufficiencyLevel.d0].
enum QuickMode { guided, faceIdeas, occasion, direct, unavailable }

class HomeSufficiencyEvaluator {
  // Only count inputs that the selected Assistant tool actually consumes.
  QuickMode quickMode(HomeExperience model, HomeTaskDomain task) {
    final context = model.context;
    final assessment = model.sufficiency[task];
    if (!model.customer.authenticated ||
        context == null ||
        context.profileAvailability != HomeDependencyAvailability.ready ||
        assessment == null ||
        assessment.level == HomeSufficiencyLevel.unsupported) {
      return QuickMode.guided;
    }
    final signals = assessment.availableSignals;
    if (task == HomeTaskDomain.hair) {
      if (!signals.contains('faceShape')) return QuickMode.guided;
      return assessment.level == HomeSufficiencyLevel.d1 ||
              assessment.hasStaleOrConflicting
          ? QuickMode.faceIdeas
          : QuickMode.direct;
    }
    if (task != HomeTaskDomain.outfitCreation) return QuickMode.guided;
    final limits = context.hardConstraints;
    final budget = limits.budget;
    if (limits.avoidCategories.isNotEmpty ||
        limits.avoidBrands.isNotEmpty ||
        limits.avoidMaterials.isNotEmpty ||
        limits.dislikes.isNotEmpty ||
        (budget.hasAnyBound &&
            (!budget.isValid ||
                budget.currency != 'INR' ||
                budget.minBudget != null))) {
      return QuickMode.unavailable;
    }
    if (!signals.contains('styleType')) return QuickMode.guided;
    return occasions.contains(context.taskLocalOccasion)
        ? QuickMode.direct
        : QuickMode.occasion;
  }

  static const occasions = [
    'casual',
    'office',
    'business',
    'date',
    'party',
    'travel',
    'formal',
  ];

  const HomeSufficiencyEvaluator();

  Map<HomeTaskDomain, HomeTaskSufficiency> evaluateAll(
    HomeCustomerContext context,
    Map<HomeSource, HomeSummary> resources,
  ) {
    return Map.unmodifiable({
      for (final domain in HomeTaskDomain.values)
        domain: evaluate(domain, context, resources),
    });
  }

  HomeTaskSufficiency evaluate(
    HomeTaskDomain domain,
    HomeCustomerContext context,
    Map<HomeSource, HomeSummary> resources,
  ) {
    if (!context.customer.authenticated &&
        (context.currentIntention == null ||
            context.currentIntention!.trim().isEmpty) &&
        context.taskLocalOccasion == null) {
      return HomeTaskSufficiency(
        domain: domain,
        level: HomeSufficiencyLevel.d0,
        missingSignals: _requiredSignals(domain),
      );
    }

    if (context.customer.authenticated &&
        context.profileAvailability == HomeDependencyAvailability.unavailable &&
        context.taskLocalOccasion == null &&
        (context.currentIntention == null ||
            context.currentIntention!.trim().isEmpty)) {
      return HomeTaskSufficiency(
        domain: domain,
        level: HomeSufficiencyLevel.unsupported,
        missingSignals: _requiredSignals(domain),
      );
    }

    final available = <String>[];
    final missing = <String>[];
    var hasStaleOrConflict = false;

    void checkFact(String key, String label) {
      final fact = context.confirmedFacts[key];
      if (fact == null) {
        missing.add(label);
        return;
      }
      if (fact.authority == HomeInformationAuthority.stale ||
          fact.authority == HomeInformationAuthority.conflicting) {
        hasStaleOrConflict = true;
        missing.add(label);
        return;
      }
      if (fact.isUsableForPersonalization) {
        available.add(label);
      } else {
        missing.add(label);
      }
    }

    void checkStyleType() {
      if (context.styleType.isUsableForPersonalization) {
        available.add('styleType');
      } else {
        missing.add('styleType');
      }
    }

    void checkMaintenance() {
      if (context.maintenancePreference.isUsableForPersonalization) {
        available.add('maintenancePreference');
      } else {
        missing.add('maintenancePreference');
      }
    }

    switch (domain) {
      case HomeTaskDomain.hair:
        checkFact('faceShape', 'faceShape');
        checkFact('hairType', 'hairType');
        checkFact('hairDensity', 'hairDensity');
        checkMaintenance();
        break;
      case HomeTaskDomain.beard:
        checkFact('faceShape', 'faceShape');
        checkFact('beardPresent', 'beardPresent');
        checkFact('beardDensity', 'beardDensity');
        checkFact('beardLengthCategory', 'beardLengthCategory');
        break;
      case HomeTaskDomain.grooming:
        checkFact('skinTone', 'skinTone');
        checkFact('skinUndertone', 'skinUndertone');
        checkMaintenance();
        break;
      case HomeTaskDomain.clothing:
        checkFact('bodyType', 'bodyType');
        checkStyleType();
        if (context.hardConstraints.hasConstraints) {
          available.add('constraints');
        }
        break;
      case HomeTaskDomain.outfitCreation:
        checkStyleType();
        final wardrobeReady =
            resources[HomeSource.wardrobe]?.availability ==
            HomeAvailability.ready;
        if (wardrobeReady) {
          available.add('wardrobe');
        } else {
          missing.add('wardrobe');
        }
        if (context.preferredOccasions.isNotEmpty ||
            context.upcomingOccasions.isNotEmpty ||
            context.taskLocalOccasion != null) {
          available.add('occasion');
        } else {
          missing.add('occasion');
        }
        if (context.hardConstraints.hasConstraints) {
          available.add('constraints');
        }
        break;
      case HomeTaskDomain.occasionPreparation:
        if (context.upcomingOccasions.isNotEmpty ||
            context.taskLocalOccasion != null) {
          available.add('occasion');
        } else {
          missing.add('occasion');
        }
        checkStyleType();
        final wardrobeReady =
            resources[HomeSource.wardrobe]?.availability ==
            HomeAvailability.ready;
        if (wardrobeReady) {
          available.add('wardrobe');
        } else {
          missing.add('wardrobe');
        }
        if (context.hardConstraints.hasConstraints) {
          available.add('constraints');
        }
        break;
    }

    final level = _scoreAvailability(
      availableCount: available.length,
      totalCount: available.length + missing.length,
      hasStaleOrConflict: hasStaleOrConflict,
    );

    return HomeTaskSufficiency(
      domain: domain,
      level: level,
      availableSignals: List.unmodifiable(available),
      missingSignals: List.unmodifiable(missing),
      hasStaleOrConflicting: hasStaleOrConflict,
    );
  }

  HomeSufficiencyLevel _scoreAvailability({
    required int availableCount,
    required int totalCount,
    required bool hasStaleOrConflict,
  }) {
    if (availableCount == 0) return HomeSufficiencyLevel.d0;
    if (availableCount == 1) return HomeSufficiencyLevel.d1;
    if (availableCount >= totalCount &&
        !hasStaleOrConflict &&
        totalCount >= 2) {
      return HomeSufficiencyLevel.d3;
    }
    return HomeSufficiencyLevel.d2;
  }

  List<String> _requiredSignals(HomeTaskDomain domain) => switch (domain) {
    HomeTaskDomain.hair => const [
      'faceShape',
      'hairType',
      'hairDensity',
      'maintenancePreference',
    ],
    HomeTaskDomain.beard => const [
      'faceShape',
      'beardPresent',
      'beardDensity',
      'beardLengthCategory',
    ],
    HomeTaskDomain.grooming => const [
      'skinTone',
      'skinUndertone',
      'maintenancePreference',
    ],
    HomeTaskDomain.clothing => const ['bodyType', 'styleType'],
    HomeTaskDomain.outfitCreation => const [
      'styleType',
      'wardrobe',
      'occasion',
    ],
    HomeTaskDomain.occasionPreparation => const [
      'occasion',
      'styleType',
      'wardrobe',
    ],
  };
}
