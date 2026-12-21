import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../features/discover/discover.dart';
import '../../features/home/today_look.dart';
import '../../features/home/presentation/home_daily_controller.dart';
import '../../features/learning/learning_summary.dart';
import '../../features/profile/data/saved_looks_models.dart';
import '../../features/trending/data/trending_repository.dart';
import '../../shared/utils/user_session.dart';
import '../../features/events/data/events_repository.dart';
import '../../features/home/data/home_experience_repository.dart';
import '../../features/home/data/style_progress_client.dart';
import '../../features/home/domain/home_experience.dart';
import '../../features/home/presentation/home_foundation_screen.dart';
import '../../features/knowledge/data/knowledge_repository.dart';
import '../../features/profile/data/preference_suggestion.dart';
import '../../features/profile/data/saved_looks_repository.dart';
import '../../features/profile/data/user_profile_models.dart';
import '../../features/profile/data/user_profile_repository.dart';
import '../../features/wardrobe/data/wardrobe_repository.dart';
import '../../features/wardrobe/domain/wardrobe_styling_context.dart';
import '../../shared/auth/auth_session.dart';
import '../../shared/utils/local_storage.dart';
import 'route_names.dart';

typedef HomeStylistDraft = ({String text, int epoch});

HomeCustomer _customer() => (
  epoch: AuthSession.authVersion.value,
  authenticated: AuthSession.isAuthenticated,
  name: AuthSession.isAuthenticated ? LocalStorage.displayName?.trim() : null,
);

Widget buildHomeFoundation(
  WardrobeRepository? wardrobeRepository, {
  UserProfileRepository? userProfileRepository,
  EventsRepository? eventsRepository,
  SavedLooksRepository? savedLooksRepository,
  KnowledgeRepository? knowledgeRepository,
}) {
  SavedLooksRepository? savedLooks = savedLooksRepository;
  WardrobeRepository? wardrobe = wardrobeRepository;
  final profileRepo = userProfileRepository ?? UserProfileRepositoryImpl();
  final eventsRepo = eventsRepository ?? EventsRepositoryImpl();
  final knowledgeRepo = knowledgeRepository ?? KnowledgeRepositoryImpl();
  final today = TodayLookRepositoryImpl();
  final discover = DiscoverRepositoryImpl();
  final trends = TrendingRepositoryImpl();
  final journey = StyleJourneyRepositoryImpl();
  final summary = LearningSummaryRepositoryImpl();
  return HomeFoundationScreen(
    dailySources: HomeDailySources(
      today: today,
      changed: UserSession.notifySavedLooksChanged,
      savedId: (look, epoch) async {
        final repo = savedLooks ??= SavedLooksRepositoryImpl();
        final seen = <String>{};
        final ids = look.selectedItemIds.toSet();
        for (var page = 1; page <= 50; page++) {
          if (_customer().epoch != epoch || !_customer().authenticated) break;
          final batch = await repo.listSavedLooks(page: page, pageSize: 100);
          if (batch == null) break;
          final before = seen.length;
          for (final row in batch.items) {
            seen.add(row.id);
            if (row.sourceContext != 'daily' || row.id.trim().isEmpty) continue;
            final ref = row.snapshot['recommendationId'];
            if (ref != null && look.recommendationId != null) {
              if (ref != look.recommendationId) continue;
            } else if (row.title.trim() != look.title.trim()) {
              continue;
            }
            if (row.selectedItemIds.length == ids.length &&
                row.selectedItemIds.toSet().containsAll(ids)) {
              return row.id;
            }
          }
          if (seen.length == batch.total) return null;
          if (seen.length == before) break;
        }
        throw StateError('Incomplete save coverage');
      },
      remove: (id) async {
        final status = await (savedLooks ??= SavedLooksRepositoryImpl())
            .deleteSavedLook(id: id);
        return status == SavedLookDeleteOutcome.deleted ||
            status == SavedLookDeleteOutcome.alreadyGone;
      },
      insight: () async {
        final data = await (wardrobe ??= WardrobeRepositoryImpl()).getInsight();
        return data?.insight.split('Missing:').first.trim();
      },
      curated: () async {
        // Only a catalogue code can open Discover's look detail route.
        final feed = (await discover.getForYouFeed(limit: 4)).page;
        if (feed == null) return null;
        for (final item in feed.items) {
          if (item.id.trim().isEmpty || item.title.trim().isEmpty) continue;
          return (
            title: item.title,
            image: null,
            label: 'Curated Looks',
            lookId: item.id,
          );
        }
        return null;
      },
      trend: () async {
        final feed = (await trends.getTrendingFeed(limit: 2)).feed;
        if (feed == null) return null;
        for (final item in feed.items) {
          if (item.trendId.isEmpty ||
              item.displayName.trim().isEmpty ||
              item.supportingSignals <= 0) {
            continue;
          }
          return (
            title: item.displayName,
            lookId: null,
            image: item.matchedProducts.firstOrNull?.imageUrl,
            label: feed.isStale
                ? 'Cached trends · ${item.region}'
                : 'Trending Now · ${item.region}',
          );
        }
        return null;
      },
      weeks: () async {
        final history = (await journey.getHistory(limit: 12)).history;
        return history?.chronologicalWeeks.reversed
            .map(
              (w) => (
                period: '${w.shortRangeLabel} · ${w.timezone}',
                days: w.styledDaysCount,
                signals: w.signalsCount,
              ),
            )
            .toList();
      },
      streak: () async => (await summary.getSummary())?.streak,
    ),
    repository: ReadOnlyHomeRepository(
      currentCustomer: _customer,
      savedLooksTotal: () async =>
          (await (savedLooks ??= SavedLooksRepositoryImpl()).listSavedLooks(
            pageSize: 1,
          ))?.total,
      hasWardrobeItems: () async =>
          (await (wardrobe ??= WardrobeRepositoryImpl()).listItems())
              .isNotEmpty,
    ),
    contextPort: AdaptiveHomeContextPort(
      currentCustomer: _customer,
      profileRepository: profileRepo,
      eventsRepository: eventsRepo,
    ),
    knowledgePort: AdaptiveHomeKnowledgePort(
      currentCustomer: _customer,
      knowledgeRepository: knowledgeRepo,
    ),
    behaviouralPort: AdaptiveHomeBehaviouralPort(
      currentCustomer: _customer,
      profileRepository: profileRepo,
    ),
    progressPort: AdaptiveHomeStyleProgressPort(
      currentEpoch: () => AuthSession.authVersion.value,
      isAuthenticated: () => AuthSession.isAuthenticated,
    ),
    challengesPort: AdaptiveHomeChallengesAndOutcomesPort(
      client: StyleProgressClient(),
      currentAuthEpoch: () => AuthSession.authVersion.value,
      isAuthenticated: () => AuthSession.isAuthenticated,
    ),
    loadWardrobeOptions: () async {
      if (!AuthSession.isAuthenticated) return const [];
      final items = await (wardrobe ??= WardrobeRepositoryImpl()).listItems(
        pageSize: 50,
      );
      return [
        for (final item in items)
          if (item.id.isNotEmpty)
            (
              id: item.id,
              label: item.name.trim().isNotEmpty
                  ? item.name.trim()
                  : item.category,
            ),
      ];
    },
    currentCustomer: _customer,
    sessionChanges: AuthSession.authVersion,
    navigate: navigateFromHome,
  );
}

/// Composition-layer adapter projecting existing repositories into
/// [HomeCustomerContext] without coupling Home to other features' internals.
class AdaptiveHomeContextPort implements HomeContextPort {
  AdaptiveHomeContextPort({
    required this.currentCustomer,
    required this.profileRepository,
    required this.eventsRepository,
    this.now = DateTime.now,
  });

  final HomeCustomer Function() currentCustomer;
  final UserProfileRepository profileRepository;
  final EventsRepository eventsRepository;
  final DateTime Function() now;
  final _authority = const HomeAuthorityResolver();

  bool _authorized(HomeCustomer customer) {
    final current = currentCustomer();
    return customer.authenticated &&
        current.authenticated &&
        current.epoch == customer.epoch;
  }

  @override
  Future<HomeCustomerContext> readContext(HomeCustomer customer) async {
    if (!_authorized(customer)) return HomeCustomerContext.guest(customer);

    UserProfile? profile;
    var profileAvail = HomeDependencyAvailability.unavailable;
    List<HomeOccasionSummary> occasions = const [];
    var eventsAvail = HomeDependencyAvailability.unavailable;
    var eventsPartialCoverage = false;

    await Future.wait([
      () async {
        try {
          profile = await profileRepository.fetchProfile();
          profileAvail = profile == null
              ? HomeDependencyAvailability.unavailable
              : HomeDependencyAvailability.ready;
        } catch (_) {
          profileAvail = HomeDependencyAvailability.unavailable;
        }
      }(),
      () async {
        try {
          final currentNow = now();
          final fromDate = _formatDate(currentNow);
          const pageSize = 20;
          const maxPages = 3;
          final eligible = <HomeOccasionSummary>[];
          var pageIdx = 1;
          var fetched = 0;
          var total = 0;
          var anySuccess = false;

          while (pageIdx <= maxPages) {
            final page = await eventsRepository.listEvents(
              page: pageIdx,
              pageSize: pageSize,
              fromDate: fromDate,
            );
            if (page == null) {
              if (!anySuccess) {
                eventsAvail = HomeDependencyAvailability.unavailable;
              }
              break;
            }
            anySuccess = true;
            total = page.total;
            fetched += page.items.length;
            for (final item in page.items) {
              if (item.id.trim().isNotEmpty &&
                  item.title.trim().isNotEmpty &&
                  _isEligibleUpcomingEvent(
                    eventDate: item.eventDate,
                    eventTime: item.eventTime,
                    now: currentNow,
                  )) {
                eligible.add(
                  HomeOccasionSummary(
                    id: item.id,
                    title: item.title,
                    eventType: item.eventType,
                    eventDate: item.eventDate,
                    displayDate: item.displayDate,
                    displayTime: item.displayTime,
                    sortTime: item.eventTime,
                  ),
                );
              }
            }
            if (eligible.isNotEmpty ||
                page.items.isEmpty ||
                fetched >= page.total) {
              break;
            }
            pageIdx++;
          }

          if (anySuccess) {
            eligible.sort((a, b) {
              final dateCmp = a.eventDate.compareTo(b.eventDate);
              if (dateCmp != 0) return dateCmp;
              final timeA = a.sortTime ?? 'ZZ';
              final timeB = b.sortTime ?? 'ZZ';
              final timeCmp = timeA.compareTo(timeB);
              if (timeCmp != 0) return timeCmp;
              return a.id.compareTo(b.id);
            });
            eventsPartialCoverage = total > fetched;
            if (eligible.isEmpty) {
              eventsAvail = HomeDependencyAvailability.empty;
            } else {
              eventsAvail = HomeDependencyAvailability.ready;
              occasions = List.unmodifiable(eligible);
            }
          }
        } catch (_) {
          eventsAvail = HomeDependencyAvailability.unavailable;
        }
      }(),
    ]);

    if (!_authorized(customer)) return HomeCustomerContext.guest(customer);
    return _project(
      customer: customer,
      profile: profile,
      profileAvailability: profileAvail,
      occasions: occasions,
      eventsAvailability: eventsAvail,
      eventsPartialCoverage: eventsPartialCoverage,
    );
  }

  @override
  Future<HomeCustomerContext?> persistQuestionAnswer({
    required HomeCustomer customer,
    required HomeContextualQuestion question,
    required String value,
  }) async {
    if (!_authorized(customer)) return null;
    UserProfile? updated;
    switch (question.destination) {
      case HomeQuestionDestination.profileStyleType:
        updated = await profileRepository.updateStyleType(value);
        break;
      case HomeQuestionDestination.profileMaintenancePreference:
        updated = await profileRepository.updatePreferenceFields({
          'maintenancePreference': value,
        });
        break;
      case HomeQuestionDestination.profilePreferredOccasions:
        final current =
            profileRepository.cachedProfile?.preferences['preferredOccasions'];
        final next = <String>{
          if (current is List) ...current.whereType<String>(),
          value,
        }.toList();
        updated = await profileRepository.updatePreferredOccasions(next);
        break;
      case HomeQuestionDestination.taskLocalOccasion:
      case HomeQuestionDestination.profileRouteFallback:
        return null;
    }
    if (updated == null || !_authorized(customer)) return null;
    return _project(
      customer: customer,
      profile: updated,
      profileAvailability: HomeDependencyAvailability.ready,
      occasions: const [],
      eventsAvailability: HomeDependencyAvailability.notRequested,
    );
  }

  HomeCustomerContext _project({
    required HomeCustomer customer,
    required UserProfile? profile,
    required HomeDependencyAvailability profileAvailability,
    required List<HomeOccasionSummary> occasions,
    required HomeDependencyAvailability eventsAvailability,
    bool eventsPartialCoverage = false,
  }) {
    final stamp = now();
    if (profile == null) {
      return HomeCustomerContext(
        customer: customer,
        checkedAt: stamp,
        profileAvailability: profileAvailability,
        eventsAvailability: eventsAvailability,
        upcomingOccasions: occasions,
        eventsPartialCoverage: eventsPartialCoverage,
      );
    }

    const factKeys = [
      'faceShape',
      'skinTone',
      'bodyType',
      'hairType',
      'hairDensity',
      'beardPresent',
      'beardDensity',
      'beardLengthCategory',
      'skinUndertone',
    ];
    final facts = <String, HomeContextFact<Object>>{};
    for (final key in factKeys) {
      final rawValue =
          profile.styleProfile.scalarValue(key) ??
          profile.styleProfile.appearanceValue(key);
      final evidence = profile.attributeEvidence[key];
      final observedAt = _parseDate(evidence?.observedAt);
      final confirmedAt = _parseDate(evidence?.confirmedAt);
      facts[key] = _authority.resolveScalarFact<Object>(
        key: key,
        value: rawValue,
        now: stamp,
        confirmedByUser: evidence?.confirmedByUser ?? false,
        confirmationMethod: evidence?.confirmationMethod,
        source: evidence?.source,
        observedAt: observedAt,
        confirmedAt: confirmedAt,
        revision: profile.hasServerVersion ? profile.version : null,
        confidence: evidence?.confidence,
        limitations: evidence?.limitations ?? const [],
        provenanceValue: evidence?.value,
      );
    }

    final prefs = profile.preferences;
    final styleType = _authority.resolvePreference(
      key: 'styleType',
      value: profile.styleProfile.styleType,
      now: stamp,
      revision: profile.hasServerVersion ? profile.version : null,
    );
    final maintenance = _authority.resolvePreference(
      key: 'maintenancePreference',
      value:
          prefs['maintenancePreference'] as String? ??
          prefs['maintenance_preference'] as String?,
      now: stamp,
      revision: profile.hasServerVersion ? profile.version : null,
    );

    final stylePrefs = <String, List<String>>{};
    if (prefs['stylePreferences']
        case final Map<Object?, Object?> rawStylePrefs) {
      for (final entry in rawStylePrefs.entries) {
        if (entry.key is String && entry.value is List) {
          stylePrefs[entry.key as String] = List.unmodifiable(
            (entry.value as List).whereType<String>(),
          );
        }
      }
    }

    final rawOccasions =
        prefs['preferredOccasions'] ?? prefs['preferred_occasions'];
    final preferredOccasions = rawOccasions is List
        ? List<String>.unmodifiable(rawOccasions.whereType<String>())
        : const <String>[];

    final dislikes = _parseStringList(prefs['dislikes']);
    final avoidCategories = _mergeStringLists([
      stylePrefs['excludedGarmentCategories'],
      _parseStringList(prefs['avoidCategories'] ?? prefs['avoid_categories']),
    ]);
    final avoidMaterials = _mergeStringLists([
      stylePrefs['excludedMaterials'],
      _parseStringList(
        prefs['excludedMaterials'] ??
            prefs['avoidMaterials'] ??
            prefs['avoid_materials'],
      ),
    ]);
    final avoidBrands = _mergeStringLists([
      stylePrefs['excludedBrands'],
      _parseStringList(
        prefs['brandExclusions'] ??
            prefs['excludedBrands'] ??
            prefs['excluded_brands'],
      ),
    ]);
    final minBudget = prefs['minBudget'] ?? prefs['min_budget'];
    final maxBudget = prefs['maxBudget'] ?? prefs['max_budget'];
    final currency =
        prefs['budgetCurrency'] as String? ??
        prefs['budget_currency'] as String?;

    final hasHardConstraint =
        dislikes.isNotEmpty ||
        minBudget != null ||
        maxBudget != null ||
        avoidCategories.isNotEmpty ||
        avoidMaterials.isNotEmpty ||
        avoidBrands.isNotEmpty;

    final hardConstraints = HomeHardConstraints(
      dislikes: dislikes,
      avoidCategories: avoidCategories,
      avoidMaterials: avoidMaterials,
      avoidBrands: avoidBrands,
      budget: HomeBudgetConstraint(
        minBudget: minBudget is num ? minBudget : null,
        maxBudget: maxBudget is num ? maxBudget : null,
        currency: currency,
        authority: hasHardConstraint
            ? HomeInformationAuthority.hardConstraint
            : HomeInformationAuthority.unknown,
      ),
      authority: hasHardConstraint
          ? HomeInformationAuthority.hardConstraint
          : HomeInformationAuthority.unknown,
    );

    final activeGoals = List<HomeGoalSummary>.unmodifiable([
      for (final goal in profile.structuredGoals)
        if (goal.status.toLowerCase() == 'active')
          HomeGoalSummary(
            id: goal.id,
            category: goal.category,
            outcome: goal.outcome,
            status: goal.status,
            subject: goal.subject,
            priority: goal.priority,
            targetDate: goal.targetDate,
          ),
    ]);

    final learning = profile.learningControls == null
        ? const HomeLearningPermission.unavailable()
        : HomeLearningPermission(
            available: true,
            enabled: profile.learningControls!.enabled,
            evidenceCutoffAt: profile.learningControls!.evidenceCutoffAt,
          );

    return HomeCustomerContext(
      customer: customer,
      checkedAt: stamp,
      profileAvailability: profileAvailability,
      eventsAvailability: eventsAvailability,
      learningAvailability: profile.learningControls == null
          ? HomeDependencyAvailability.unavailable
          : HomeDependencyAvailability.ready,
      profileRevision: profile.hasServerVersion ? profile.version : null,
      hasServerRevision: profile.hasServerVersion,
      confirmedFacts: Map.unmodifiable(facts),
      styleType: styleType,
      stylePreferences: Map.unmodifiable(stylePrefs),
      preferredOccasions: preferredOccasions,
      maintenancePreference: maintenance,
      hardConstraints: hardConstraints,
      activeGoals: activeGoals,
      upcomingOccasions: occasions,
      eventsPartialCoverage: eventsPartialCoverage,
      learningPermission: learning,
    );
  }

  String _formatDate(DateTime dt) =>
      '${dt.year.toString().padLeft(4, '0')}-'
      '${dt.month.toString().padLeft(2, '0')}-'
      '${dt.day.toString().padLeft(2, '0')}';

  bool _isEligibleUpcomingEvent({
    required String eventDate,
    required String? eventTime,
    required DateTime now,
  }) {
    final parts = eventDate.split('-');
    if (parts.length != 3) return false;
    final year = int.tryParse(parts[0]);
    final month = int.tryParse(parts[1]);
    final day = int.tryParse(parts[2]);
    if (year == null || month == null || day == null) return false;
    if (month < 1 || month > 12 || day < 1 || day > 31) return false;
    final parsedDate = DateTime.utc(year, month, day);
    if (parsedDate.year != year ||
        parsedDate.month != month ||
        parsedDate.day != day) {
      return false;
    }
    final today = DateTime.utc(now.year, now.month, now.day);
    if (parsedDate.isBefore(today)) return false;

    if (parsedDate == today &&
        eventTime != null &&
        eventTime.trim().isNotEmpty) {
      final tParts = eventTime.trim().split(':');
      if (tParts.length == 2) {
        final hour = int.tryParse(tParts[0]);
        final minute = int.tryParse(tParts[1]);
        if (hour != null &&
            minute != null &&
            hour >= 0 &&
            hour <= 23 &&
            minute >= 0 &&
            minute <= 59) {
          final eventMinutes = hour * 60 + minute;
          final nowMinutes = now.hour * 60 + now.minute;
          if (eventMinutes < nowMinutes) return false;
        }
      }
    }
    return true;
  }

  List<String> _mergeStringLists(List<List<String>?> sources) {
    final seen = <String>{};
    final result = <String>[];
    for (final list in sources) {
      if (list == null) continue;
      for (final raw in list) {
        final trimmed = raw.trim();
        if (trimmed.isEmpty) continue;
        if (seen.add(trimmed.toLowerCase())) {
          result.add(trimmed);
        }
      }
    }
    return List.unmodifiable(result);
  }

  DateTime? _parseDate(String? raw) =>
      raw == null || raw.trim().isEmpty ? null : DateTime.tryParse(raw);

  List<String> _parseStringList(Object? raw) {
    if (raw is List) {
      return List.unmodifiable(
        raw.whereType<String>().map((e) => e.trim()).where((e) => e.isNotEmpty),
      );
    }
    if (raw is String && raw.trim().isNotEmpty) {
      return List.unmodifiable(
        raw.split(',').map((e) => e.trim()).where((e) => e.isNotEmpty),
      );
    }
    return const [];
  }
}

Future<void> navigateFromHome(BuildContext context, HomeAction action) async {
  if (!action.enabled) return;
  final event = action.event;
  if (event != null &&
      (!AuthSession.isAuthenticated || action.epoch != _customer().epoch)) {
    return;
  }
  final route = switch (action.destination) {
    HomeDestination.hairstyle => RouteNames.hairstyle,
    HomeDestination.outfit => RouteNames.buildOutfit,
    HomeDestination.lookCheck => RouteNames.scanOutfit,
    HomeDestination.occasion =>
      event == null ? RouteNames.events : RouteNames.buildOutfit,
    HomeDestination.grooming => RouteNames.grooming,
    HomeDestination.discover => RouteNames.discover,
    HomeDestination.savedLooks =>
      AuthSession.isAuthenticated ? RouteNames.profileSavedLooks : null,
    HomeDestination.wardrobe =>
      AuthSession.isAuthenticated ? RouteNames.wardrobe : null,
    HomeDestination.history =>
      AuthSession.isAuthenticated ? RouteNames.analysisHistory : null,
    HomeDestination.profile => RouteNames.profile,
    HomeDestination.stylist => RouteNames.assistant,
    HomeDestination.progress || HomeDestination.notifications => null,
  };
  if (route == null) return;
  final stylingOccasion = event?.eventType ?? action.occasion;
  if (route == RouteNames.wardrobe &&
      (event != null || (stylingOccasion?.trim().isNotEmpty ?? false))) {
    await context.pushNamed<void>(
      route,
      extra: WardrobeStylingContext(
        occasion: stylingOccasion == 'business' ? 'office' : stylingOccasion,
        eventId: event?.id,
        eventTitle: event?.title,
        returnDestination: RouteNames.home,
      ).toRouteExtra(),
    );
    return;
  }
  if (route == RouteNames.discover ||
      route == RouteNames.wardrobe ||
      route == RouteNames.profile) {
    context.goNamed(route);
    return;
  }
  final extra = event != null
      ? <String, String>{
          'eventId': event.id,
          'eventTitle': event.title,
          'occasion': event.eventType,
        }
      : action.occasion != null
      ? <String, String>{
          'occasion': action.occasion == 'business'
              ? 'office'
              : action.occasion!,
        }
      : action.destination == HomeDestination.stylist
      ? (action.request ??
            action.handoff ??
            (action.intention != null
                ? (
                    text: action.intention!,
                    epoch: AuthSession.authVersion.value,
                  )
                : null))
      : null;
  await context.pushNamed<void>(route, extra: extra);
}

/// Composition-layer adapter for authorized public knowledge reads
/// (`GET /v1/knowledge/looks`) without loading the full FFO corpus.
class AdaptiveHomeKnowledgePort implements HomeKnowledgePort {
  AdaptiveHomeKnowledgePort({
    required this.currentCustomer,
    required this.knowledgeRepository,
    this.now = DateTime.now,
  });

  final HomeCustomer Function() currentCustomer;
  final KnowledgeRepository knowledgeRepository;
  final DateTime Function() now;

  @override
  Future<HomeKnowledgeQueryResult> fetchQualifiedKnowledge({
    required HomeCustomer customer,
    required HomeCustomerContext context,
  }) async {
    final current = currentCustomer();
    if (current.epoch != customer.epoch ||
        current.authenticated != customer.authenticated) {
      return HomeKnowledgeQueryResult.unavailable(
        epoch: customer.epoch,
        errorReason: 'account_transition',
      );
    }

    try {
      final looks = await knowledgeRepository.listLooks(page: 1, pageSize: 4);
      final after = currentCustomer();
      if (after.epoch != customer.epoch ||
          after.authenticated != customer.authenticated) {
        return HomeKnowledgeQueryResult.unavailable(
          epoch: customer.epoch,
          errorReason: 'stale_account_response',
        );
      }
      if (looks == null) {
        return HomeKnowledgeQueryResult.unavailable(
          epoch: customer.epoch,
          errorReason: 'knowledge_service_unavailable',
        );
      }
      if (looks.items.isEmpty) {
        return HomeKnowledgeQueryResult(
          availability: HomeDependencyAvailability.empty,
          epoch: customer.epoch,
          checkedAt: now(),
        );
      }
      final records = <HomeKnowledgeRecord>[];
      for (final look in looks.items) {
        final lower = '${look.code} ${look.title}'.toLowerCase();
        final domain =
            lower.contains('beard') ||
                lower.contains('stubble') ||
                lower.contains('goatee') ||
                lower.contains('groom')
            ? HomeTaskDomain.grooming
            : HomeTaskDomain.hair;
        records.add(
          HomeKnowledgeRecord(
            conceptId: look.code,
            conceptKind: 'look',
            domain: domain,
            title: look.title,
            summary: look.description,
            publicationState: HomeKnowledgePublicationState.unknown,
            mappingKind: HomeConceptMappingKind.unresolved,
            source: 'knowledge_catalog',
            claimScope: HomeKnowledgeClaimScope.generalEducation,
            evidenceRefs: const [],
            evidenceStanding: HomeKnowledgeEvidenceStanding.missingEvidence,
            mediaVerified: false,
            isAuthorizedPublicCatalog: true,
            limitations: const [
              'Public curated catalog entry; FFO publication, mapping, and personal suitability metadata are absent from this endpoint.',
            ],
          ),
        );
      }
      return HomeKnowledgeQueryResult(
        availability: HomeDependencyAvailability.ready,
        epoch: customer.epoch,
        records: List.unmodifiable(records),
        checkedAt: now(),
      );
    } catch (_) {
      return HomeKnowledgeQueryResult.unavailable(
        epoch: customer.epoch,
        errorReason: 'knowledge_exception',
      );
    }
  }
}

/// Composition-layer adapter for authorized owner-scoped behavioural evidence
/// (`PreferenceSuggestionRepository` gated by `ProfileLearningControls`).
///
/// Raw Discovery interaction event reads (`GET /v1/discovery/events`) do not
/// currently have a customer-facing read endpoint; this adapter never fabricates
/// raw event history.
class AdaptiveHomeBehaviouralPort implements HomeBehaviouralEvidencePort {
  AdaptiveHomeBehaviouralPort({
    required this.currentCustomer,
    required this.profileRepository,
    this.now = DateTime.now,
  });

  final HomeCustomer Function() currentCustomer;
  final UserProfileRepository profileRepository;
  final DateTime Function() now;
  final Map<String, PreferenceSuggestion> _cachedSuggestions = {};
  int? _cachedEpoch;
  int? _cachedProfileVersion;

  @override
  Future<HomeBehaviouralEvidenceResult> readEvidence({
    required HomeCustomer customer,
    required HomeCustomerContext context,
  }) async {
    final current = currentCustomer();
    if (!customer.authenticated ||
        !current.authenticated ||
        current.epoch != customer.epoch ||
        !context.learningPermission.available ||
        !context.learningPermission.enabled) {
      _cachedSuggestions.clear();
      _cachedEpoch = null;
      _cachedProfileVersion = null;
      return HomeBehaviouralEvidenceResult.unauthorized(epoch: customer.epoch);
    }

    if (profileRepository is! PreferenceSuggestionRepository) {
      return HomeBehaviouralEvidenceResult.unavailable(
        epoch: customer.epoch,
        errorReason: 'preference_suggestions_unsupported',
      );
    }

    try {
      final repo = profileRepository as PreferenceSuggestionRepository;
      final batch = await repo.fetchPreferenceSuggestions();
      final after = currentCustomer();
      if (!after.authenticated || after.epoch != customer.epoch) {
        return HomeBehaviouralEvidenceResult.unauthorized(
          epoch: customer.epoch,
        );
      }
      if (batch == null) {
        return HomeBehaviouralEvidenceResult.unavailable(
          epoch: customer.epoch,
          errorReason: 'preference_suggestions_unavailable',
        );
      }
      _cachedSuggestions.clear();
      _cachedEpoch = customer.epoch;
      _cachedProfileVersion = batch.profileVersion;
      final stamp = now();
      final events = <HomeBehaviouralEvent>[];
      for (final suggestion in batch.suggestions) {
        _cachedSuggestions[suggestion.id] = suggestion;
        events.add(
          HomeBehaviouralEvent(
            ownerEpoch: customer.epoch,
            eventId: 'pref_sug_${suggestion.id}',
            semanticActionId: suggestion.id,
            eventType: 'preference_suggestion',
            stage: HomeBehaviouralStage.selection,
            subjectId: suggestion.id,
            subjectDomain: HomeTaskDomain.clothing,
            subjectLabel: suggestion.label,
            source: 'preference_suggestions',
            occurredAt: stamp,
            purpose: HomeEvidencePurpose.preferenceSuggestion,
            consentEligible: true,
            valid: suggestion.distinctTargets > 0,
          ),
        );
      }
      return HomeBehaviouralEvidenceResult(
        availability: events.isEmpty
            ? HomeDependencyAvailability.empty
            : HomeDependencyAvailability.ready,
        epoch: customer.epoch,
        events: List.unmodifiable(events),
        checkedAt: stamp,
      );
    } catch (_) {
      return HomeBehaviouralEvidenceResult.unavailable(
        epoch: customer.epoch,
        errorReason: 'behavioural_exception',
      );
    }
  }

  @override
  Future<bool> dismissSuggestion({
    required HomeCustomer customer,
    required String suggestionId,
    required HomeTaskDomain domain,
  }) async {
    final current = currentCustomer();
    if (!customer.authenticated ||
        !current.authenticated ||
        current.epoch != customer.epoch ||
        _cachedEpoch != customer.epoch) {
      return false;
    }
    final suggestion = _cachedSuggestions[suggestionId];
    final version = _cachedProfileVersion;
    if (suggestion == null ||
        version == null ||
        profileRepository is! PreferenceSuggestionRepository) {
      return false;
    }
    try {
      final repo = profileRepository as PreferenceSuggestionRepository;
      final res = await repo.reviewPreferenceSuggestion(
        suggestion: suggestion,
        action: PreferenceSuggestionAction.dismiss,
        expectedVersion: version,
      );
      return res.status >= 200 && res.status < 300;
    } catch (_) {
      return false;
    }
  }
}
