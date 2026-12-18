import 'package:flutter/foundation.dart';

/// Customer session scope for Home without duplicating an authoritative User Model.
typedef HomeCustomer = ({int epoch, bool authenticated, String? name});

/// Availability state for an independent Home data dependency.
enum HomeAvailability { loading, empty, unavailable, ready }

/// Independent resource/context sources owned or adapted by Home.
enum HomeSource { savedLooks, wardrobe, history, progress }

/// Typed destinations reachable from Home.
enum HomeDestination {
  hairstyle('Find Hairstyle'),
  outfit('Create Outfit'),
  lookCheck('Look Check'),
  occasion('Occasion'),
  grooming('Grooming'),
  discover('Explore Style'),
  savedLooks('Saved Looks'),
  wardrobe('Wardrobe'),
  history('Analysis history'),
  profile('Profile'),
  stylist('Continue in AI Stylist'),
  progress('Open Style Progress'),
  notifications('Notifications');

  const HomeDestination(this.label);
  final String label;
}

/// Authority classification of an observed or declared customer fact.
enum HomeInformationAuthority {
  currentIntention,
  hardConstraint,
  confirmedPreference,
  confirmedObservation,
  estimatedObservation,
  behaviouralInterest,
  stale,
  unknown,
  unavailable,
  conflicting,
  cleared,
}

/// Conservative documented freshness state for Home context facts.
enum HomeFreshness { current, stale, unknown }

/// Availability of an individual context dependency (profile, events, etc.).
enum HomeDependencyAvailability {
  notRequested,
  loading,
  ready,
  empty,
  unavailable,
  unauthorized,
}

/// Domain/task categories for sufficiency and progressive understanding.
enum HomeTaskDomain {
  hair('Hair'),
  beard('Beard'),
  grooming('Grooming'),
  clothing('Clothing'),
  outfitCreation('Outfit creation'),
  occasionPreparation('Occasion preparation');

  const HomeTaskDomain(this.label);
  final String label;
}

/// A single typed personal fact or preference projected into Home with provenance.
@immutable
class HomeContextFact<T> {
  const HomeContextFact({
    required this.key,
    required this.authority,
    required this.freshness,
    this.value,
    this.source,
    this.observedAt,
    this.confirmedAt,
    this.revision,
    this.confidence,
    this.limitations = const [],
    this.requiresConfirmation = false,
  });

  const HomeContextFact.unknown(String key)
    : this(
        key: key,
        authority: HomeInformationAuthority.unknown,
        freshness: HomeFreshness.unknown,
        requiresConfirmation: true,
      );

  const HomeContextFact.unavailable(String key)
    : this(
        key: key,
        authority: HomeInformationAuthority.unavailable,
        freshness: HomeFreshness.unknown,
        requiresConfirmation: true,
      );

  const HomeContextFact.cleared(String key, {DateTime? observedAt})
    : this(
        key: key,
        authority: HomeInformationAuthority.cleared,
        freshness: HomeFreshness.current,
        observedAt: observedAt,
      );

  final String key;
  final T? value;
  final HomeInformationAuthority authority;
  final HomeFreshness freshness;
  final String? source;
  final DateTime? observedAt;
  final DateTime? confirmedAt;
  final int? revision;
  final double? confidence;
  final List<String> limitations;
  final bool requiresConfirmation;

  bool get isConfirmed =>
      authority == HomeInformationAuthority.confirmedObservation ||
      authority == HomeInformationAuthority.confirmedPreference ||
      authority == HomeInformationAuthority.hardConstraint;

  bool get isUsableForPersonalization =>
      value != null &&
      !requiresConfirmation &&
      freshness == HomeFreshness.current &&
      (authority == HomeInformationAuthority.confirmedObservation ||
          authority == HomeInformationAuthority.confirmedPreference ||
          authority == HomeInformationAuthority.hardConstraint ||
          authority == HomeInformationAuthority.currentIntention);
}

/// Preserved budget constraint with explicit currency and scope.
@immutable
class HomeBudgetConstraint {
  const HomeBudgetConstraint({
    this.minBudget,
    this.maxBudget,
    this.currency,
    this.scope = 'general_profile',
    this.authority = HomeInformationAuthority.unknown,
  });

  final num? minBudget;
  final num? maxBudget;
  final String? currency;
  final String scope;
  final HomeInformationAuthority authority;

  bool get hasAnyBound => minBudget != null || maxBudget != null;
  bool get hasCurrency => currency != null && currency!.trim().isNotEmpty;
  bool get isConflicting =>
      minBudget != null && maxBudget != null && minBudget! > maxBudget!;
  bool get isValid => hasAnyBound && hasCurrency && !isConflicting;
}

/// Hard constraints projected from authorized user preferences.
@immutable
class HomeHardConstraints {
  const HomeHardConstraints({
    this.dislikes = const [],
    this.budget = const HomeBudgetConstraint(),
    this.avoidCategories = const [],
    this.avoidMaterials = const [],
    this.avoidBrands = const [],
    this.authority = HomeInformationAuthority.unknown,
  });

  final List<String> dislikes;
  final HomeBudgetConstraint budget;
  final List<String> avoidCategories;
  final List<String> avoidMaterials;
  final List<String> avoidBrands;
  final HomeInformationAuthority authority;

  bool get hasConstraints =>
      dislikes.isNotEmpty ||
      budget.hasAnyBound ||
      avoidCategories.isNotEmpty ||
      avoidMaterials.isNotEmpty ||
      avoidBrands.isNotEmpty;
}

/// Learning permission state projected from `ProfileLearningControls`.
@immutable
class HomeLearningPermission {
  const HomeLearningPermission({
    required this.available,
    required this.enabled,
    this.evidenceCutoffAt,
  });

  const HomeLearningPermission.unavailable()
    : available = false,
      enabled = false,
      evidenceCutoffAt = null;

  final bool available;
  final bool enabled;
  final DateTime? evidenceCutoffAt;
}

/// Upcoming occasion projected from `EventsRepository`.
@immutable
class HomeOccasionSummary {
  const HomeOccasionSummary({
    required this.id,
    required this.title,
    required this.eventType,
    required this.eventDate,
    this.displayDate,
    this.displayTime,
    this.sortTime,
    this.status,
  });

  final String id;
  final String title;
  final String eventType;
  final String eventDate;
  final String? displayDate;
  final String? displayTime;
  final String? sortTime;
  final String? status;
}

/// Active goal projected from `StructuredGoal`.
@immutable
class HomeGoalSummary {
  const HomeGoalSummary({
    required this.id,
    required this.category,
    required this.outcome,
    required this.status,
    this.subject,
    this.priority,
    this.targetDate,
  });

  final String id;
  final String category;
  final String outcome;
  final String status;
  final String? subject;
  final String? priority;
  final String? targetDate;
}

/// Validated, recognized appearance intention produced by Stylist intelligence.
///
/// Never holds unvalidated raw draft text; only created when the intelligence
/// architecture confirms a meaningful appearance-related intention.
@immutable
class HomeValidatedIntention {
  const HomeValidatedIntention({
    required this.domain,
    required this.destination,
    required this.title,
    required this.description,
    required this.ctaLabel,
    this.occasion,
    this.referenceId,
    this.validatedAt,
  });

  final HomeTaskDomain domain;
  final HomeDestination destination;
  final String title;
  final String description;
  final String ctaLabel;
  final String? occasion;
  final String? referenceId;
  final DateTime? validatedAt;
}

/// Owner-scoped, read-only projection of authorized customer context for Home.
///
/// This is NOT a second authoritative User Model; it projects existing
/// repositories (`UserProfileRepository`, `EventsRepository`, `SavedLooksRepository`,
/// `WardrobeRepository`, `StyleJourneyRepository`) with provenance, freshness,
/// and independent dependency availability.
@immutable
class HomeCustomerContext {
  const HomeCustomerContext({
    required this.customer,
    this.checkedAt,
    this.profileAvailability = HomeDependencyAvailability.notRequested,
    this.eventsAvailability = HomeDependencyAvailability.notRequested,
    this.learningAvailability = HomeDependencyAvailability.notRequested,
    this.journeyAvailability = HomeDependencyAvailability.notRequested,
    this.profileRevision,
    this.hasServerRevision = false,
    this.currentIntention,
    this.validatedIntention,
    this.taskLocalOccasion,
    this.confirmedFacts = const {},
    this.styleType = const HomeContextFact.unknown('styleType'),
    this.stylePreferences = const {},
    this.preferredOccasions = const [],
    this.maintenancePreference = const HomeContextFact.unknown(
      'maintenancePreference',
    ),
    this.hardConstraints = const HomeHardConstraints(),
    this.activeGoals = const [],
    this.upcomingOccasions = const [],
    this.eventsPartialCoverage = false,
    this.hasUnfinishedJourney = false,
    this.unfinishedJourneyTitle,
    this.learningPermission = const HomeLearningPermission.unavailable(),
  });

  factory HomeCustomerContext.guest(HomeCustomer customer) =>
      HomeCustomerContext(
        customer: customer,
        profileAvailability: HomeDependencyAvailability.unauthorized,
        eventsAvailability: HomeDependencyAvailability.unauthorized,
        learningAvailability: HomeDependencyAvailability.unauthorized,
        journeyAvailability: HomeDependencyAvailability.unauthorized,
      );

  final HomeCustomer customer;
  final DateTime? checkedAt;
  final HomeDependencyAvailability profileAvailability;
  final HomeDependencyAvailability eventsAvailability;
  final HomeDependencyAvailability learningAvailability;
  final HomeDependencyAvailability journeyAvailability;
  final int? profileRevision;
  final bool hasServerRevision;

  /// Explicit current task intention entered in Z01 (overrides soft prefs).
  final String? currentIntention;

  /// Validated, recognized intention from Stylist intelligence.
  final HomeValidatedIntention? validatedIntention;

  /// Task-local occasion selection (never persisted as long-term profile fact).
  final String? taskLocalOccasion;

  /// Scalar appearance facts keyed by canonical attribute name.
  final Map<String, HomeContextFact<Object>> confirmedFacts;

  /// Explicit style archetype preference.
  final HomeContextFact<String> styleType;

  /// Explicit grouped style preferences (e.g., silhouettes, colors, fits).
  final Map<String, List<String>> stylePreferences;

  /// Explicit preferred occasions.
  final List<String> preferredOccasions;

  /// Explicit maintenance preference.
  final HomeContextFact<String> maintenancePreference;

  /// Applicable hard constraints (dislikes, budget with currency, exclusions).
  final HomeHardConstraints hardConstraints;

  /// Active structured goals (`status == 'active'`).
  final List<HomeGoalSummary> activeGoals;

  /// Upcoming events from `EventsRepository`.
  final List<HomeOccasionSummary> upcomingOccasions;

  /// True when bounded event retrieval did not cover all owned events.
  final bool eventsPartialCoverage;

  /// Supported unfinished journey from `StyleJourneyRepository` if available.
  final bool hasUnfinishedJourney;
  final String? unfinishedJourneyTitle;

  /// Behavioural learning permission state (`LearningControls`).
  final HomeLearningPermission learningPermission;

  HomeCustomerContext copyWith({
    HomeCustomer? customer,
    DateTime? checkedAt,
    HomeDependencyAvailability? profileAvailability,
    HomeDependencyAvailability? eventsAvailability,
    HomeDependencyAvailability? learningAvailability,
    HomeDependencyAvailability? journeyAvailability,
    int? profileRevision,
    bool? hasServerRevision,
    String? currentIntention,
    bool clearIntention = false,
    HomeValidatedIntention? validatedIntention,
    bool clearValidatedIntention = false,
    String? taskLocalOccasion,
    bool clearTaskLocalOccasion = false,
    Map<String, HomeContextFact<Object>>? confirmedFacts,
    HomeContextFact<String>? styleType,
    Map<String, List<String>>? stylePreferences,
    List<String>? preferredOccasions,
    HomeContextFact<String>? maintenancePreference,
    HomeHardConstraints? hardConstraints,
    List<HomeGoalSummary>? activeGoals,
    List<HomeOccasionSummary>? upcomingOccasions,
    bool? eventsPartialCoverage,
    bool? hasUnfinishedJourney,
    String? unfinishedJourneyTitle,
    HomeLearningPermission? learningPermission,
  }) {
    return HomeCustomerContext(
      customer: customer ?? this.customer,
      checkedAt: checkedAt ?? this.checkedAt,
      profileAvailability: profileAvailability ?? this.profileAvailability,
      eventsAvailability: eventsAvailability ?? this.eventsAvailability,
      learningAvailability: learningAvailability ?? this.learningAvailability,
      journeyAvailability: journeyAvailability ?? this.journeyAvailability,
      profileRevision: profileRevision ?? this.profileRevision,
      hasServerRevision: hasServerRevision ?? this.hasServerRevision,
      currentIntention: clearIntention
          ? null
          : (currentIntention ?? this.currentIntention),
      validatedIntention: clearValidatedIntention
          ? null
          : (validatedIntention ?? this.validatedIntention),
      taskLocalOccasion: clearTaskLocalOccasion
          ? null
          : (taskLocalOccasion ?? this.taskLocalOccasion),
      confirmedFacts: confirmedFacts ?? this.confirmedFacts,
      styleType: styleType ?? this.styleType,
      stylePreferences: stylePreferences ?? this.stylePreferences,
      preferredOccasions: preferredOccasions ?? this.preferredOccasions,
      maintenancePreference:
          maintenancePreference ?? this.maintenancePreference,
      hardConstraints: hardConstraints ?? this.hardConstraints,
      activeGoals: activeGoals ?? this.activeGoals,
      upcomingOccasions: upcomingOccasions ?? this.upcomingOccasions,
      eventsPartialCoverage:
          eventsPartialCoverage ?? this.eventsPartialCoverage,
      hasUnfinishedJourney: hasUnfinishedJourney ?? this.hasUnfinishedJourney,
      unfinishedJourneyTitle:
          unfinishedJourneyTitle ?? this.unfinishedJourneyTitle,
      learningPermission: learningPermission ?? this.learningPermission,
    );
  }
}
