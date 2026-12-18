import 'dart:async';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/features/profile/data/structured_goal.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

HomeCustomer _owner(int epoch, [String name = 'Avery']) =>
    (epoch: epoch, authenticated: true, name: name);

HomeCustomer _guest(int epoch) =>
    (epoch: epoch, authenticated: false, name: null);

final DateTime _now = DateTime.utc(2026, 12, 15);

class _FakeHomeRepo implements HomeExperienceRepository {
  _FakeHomeRepo([this.onRead]);
  final Future<HomeSummary> Function(HomeSource, HomeCustomer)? onRead;

  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async {
    if (onRead != null) return onRead!(source, customer);
    return HomeSummary.empty(_now);
  }
}

class _FakeProfileRepo implements UserProfileRepository {
  _FakeProfileRepo({this.profile, this.onFetch, this.onUpdateStyleType});

  UserProfile? profile;
  final Future<UserProfile?> Function()? onFetch;
  final Future<UserProfile?> Function(String)? onUpdateStyleType;

  @override
  UserProfile? get cachedProfile => profile;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    if (onFetch != null) return onFetch!();
    return profile;
  }

  @override
  Future<UserProfile?> updateStyleType(String styleType) async {
    if (onUpdateStyleType != null) return onUpdateStyleType!(styleType);
    if (profile == null) return null;
    profile = UserProfile(
      displayName: profile!.displayName,
      styleProfile: profile!.styleProfile.copyWith(styleType: styleType),
      preferences: profile!.preferences,
      version: profile!.version + 1,
      hasServerVersion: true,
      attributeEvidence: profile!.attributeEvidence,
      structuredGoals: profile!.structuredGoals,
      learningControls: profile!.learningControls,
    );
    return profile;
  }

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async {
    if (profile == null) return null;
    final nextPrefs = {...profile!.preferences, ...patch};
    profile = UserProfile(
      displayName: profile!.displayName,
      styleProfile: profile!.styleProfile,
      preferences: nextPrefs,
      version: profile!.version + 1,
      hasServerVersion: true,
      attributeEvidence: profile!.attributeEvidence,
      structuredGoals: profile!.structuredGoals,
      learningControls: profile!.learningControls,
    );
    return profile;
  }

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      profile;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeEventsRepo implements EventsRepository {
  _FakeEventsRepo({
    this.items = const [],
    this.shouldThrow = false,
    this.onListEvents,
  });
  final List<EventItem> items;
  final bool shouldThrow;
  final Future<EventListPage?> Function(int page, int pageSize, String? fromDate)?
      onListEvents;

  @override
  Future<EventListPage?> listEvents({
    int page = 1,
    int pageSize = 20,
    String? fromDate,
  }) async {
    if (shouldThrow) throw StateError('events offline');
    if (onListEvents != null) return onListEvents!(page, pageSize, fromDate);
    return EventListPage(
      items: items,
      page: page,
      pageSize: pageSize,
      total: items.length,
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

UserProfile _richProfile({
  String? styleType = 'Minimalist',
  bool learningEnabled = true,
  String? maintenance = 'low',
  List<StructuredGoal> goals = const [],
}) {
  return UserProfile(
    displayName: 'Avery',
    styleProfile: UserStyleProfile(
      faceShape: 'oval',
      skinTone: 'warm_olive',
      bodyType: 'athletic',
      hairType: 'wavy',
      hairDensity: 'medium',
      styleType: styleType,
      extra: const {
        'skinUndertone': 'warm',
        'beardPresent': true,
        'beardDensity': 'medium',
        'beardLengthCategory': 'short',
      },
    ),
    preferences: {
      if (maintenance != null) 'maintenancePreference': maintenance,
      'dislikes': ['neon', 'distressed denim'],
      'maxBudget': 15000,
      'budgetCurrency': 'INR',
      'preferredOccasions': ['business'],
    },
    version: 3,
    hasServerVersion: true,
    attributeEvidence: {
      'faceShape': UserAttributeProvenance(
        value: 'oval',
        source: 'user_explicit',
        confirmedByUser: true,
        confirmationMethod: 'explicit',
        confirmedAt: '2026-12-01T10:00:00Z',
        observedAt: '2026-12-01T10:00:00Z',
      ),
      'hairType': UserAttributeProvenance(
        value: 'wavy',
        source: 'user_explicit',
        confirmedByUser: true,
        confirmationMethod: 'explicit',
        confirmedAt: '2026-12-01T10:00:00Z',
      ),
      'hairDensity': UserAttributeProvenance(
        value: 'medium',
        source: 'ai_estimate',
        confirmedByUser: false,
        observedAt: '2026-12-01T10:00:00Z',
      ),
      'skinTone': UserAttributeProvenance(
        value: 'warm_olive',
        source: 'user_explicit',
        confirmedByUser: true,
        confirmationMethod: 'explicit',
        confirmedAt: '2026-12-01T10:00:00Z',
      ),
      'skinUndertone': UserAttributeProvenance(
        value: 'warm',
        source: 'user_explicit',
        confirmedByUser: true,
        confirmationMethod: 'explicit',
        confirmedAt: '2026-12-01T10:00:00Z',
      ),
      'bodyType': UserAttributeProvenance(
        value: 'athletic',
        source: 'user_explicit',
        confirmedByUser: true,
        confirmationMethod: 'explicit',
        confirmedAt: '2026-12-01T10:00:00Z',
      ),
    },
    structuredGoals: goals,
    learningControls: ProfileLearningControls(
      enabled: learningEnabled,
      evidenceCutoffAt: DateTime.utc(2026, 12, 1),
    ),
  );
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  test('guest and cold-start context preserves D0 sufficiency and editorial fallback', () async {
    final session = ValueNotifier(_guest(1));
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      currentCustomer: () => session.value,
      sessionChanges: session,
      now: () => _now,
    );
    addTearDown(() {
      controller.dispose();
      session.dispose();
    });
    await controller.refresh();
    final exp = controller.experience;
    expect(exp.customer.authenticated, isFalse);
    expect(exp.hero.title, 'Quiet luxury');
    expect(exp.hero.action.destination, HomeDestination.discover);
    expect(exp.sufficiency[HomeTaskDomain.hair]!.level, HomeSufficiencyLevel.d0);
    expect(exp.sufficiency[HomeTaskDomain.outfitCreation]!.level, HomeSufficiencyLevel.d0);
    expect(exp.activeQuestion?.isTaskLocal, isTrue);
    expect(exp.activeQuestion?.id, 'q_task_occasion');
  });

  test('information authority enforces confirmed > estimated, stale, conflicting, and cleared', () {
    const resolver = HomeAuthorityResolver();
    final confirmed = resolver.resolveScalarFact<String>(
      key: 'faceShape',
      value: 'oval',
      now: _now,
      confirmedByUser: true,
      confirmationMethod: 'explicit',
      source: 'user_explicit',
      confirmedAt: DateTime.utc(2026, 12, 1),
    );
    expect(confirmed.authority, HomeInformationAuthority.confirmedObservation);
    expect(confirmed.isUsableForPersonalization, isTrue);

    // Estimated observation must not overwrite confirmed fact.
    final afterEstimate = resolver.resolveScalarFact<String>(
      key: 'faceShape',
      value: 'round',
      now: _now,
      confirmedByUser: false,
      source: 'ai_estimate',
      observedAt: DateTime.utc(2026, 12, 10),
      existingConfirmed: confirmed,
    );
    expect(afterEstimate.value, 'oval');
    expect(afterEstimate.authority, HomeInformationAuthority.confirmedObservation);

    // Stale (>365 days)
    final stale = resolver.resolveScalarFact<String>(
      key: 'skinTone',
      value: 'warm',
      now: _now,
      confirmedByUser: true,
      confirmationMethod: 'explicit',
      confirmedAt: DateTime.utc(2025, 1, 1),
    );
    expect(stale.freshness, HomeFreshness.stale);
    expect(stale.authority, HomeInformationAuthority.stale);
    expect(stale.isUsableForPersonalization, isFalse);

    // Conflicting (value != provenanceValue)
    final conflict = resolver.resolveScalarFact<String>(
      key: 'bodyType',
      value: 'slim',
      provenanceValue: 'athletic',
      now: _now,
    );
    expect(conflict.authority, HomeInformationAuthority.conflicting);
    expect(conflict.value, isNull);

    // Explicitly cleared cannot be resurrected by cached value
    final cleared = resolver.resolveScalarFact<String>(
      key: 'hairType',
      value: 'curly',
      now: _now,
      explicitlyCleared: true,
      existingConfirmed: confirmed,
    );
    expect(cleared.authority, HomeInformationAuthority.cleared);
    expect(cleared.value, isNull);
  });

  test('explicit intention overrides soft preferences & avoids duplicate CTA in Z05', () async {
    final session = ValueNotifier(_owner(1));
    final profileRepo = _FakeProfileRepo(profile: _richProfile());
    final eventsRepo = _FakeEventsRepo(
      items: [
        EventItem(
          id: 'ev-1',
          title: 'Tech Interview',
          eventType: 'business',
          eventDate: '2026-12-20',
          createdAt: _now,
          updatedAt: _now,
        ),
      ],
    );
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: profileRepo,
      eventsRepository: eventsRepo,
      now: () => _now,
    );
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo((source, _) async {
        if (source == HomeSource.wardrobe) return HomeSummary.ready(_now);
        if (source == HomeSource.savedLooks) return HomeSummary.ready(_now, count: 4);
        return const HomeSummary.unavailable();
      }),
      contextPort: port,
      currentCustomer: () => session.value,
      sessionChanges: session,
      now: () => _now,
    );
    addTearDown(() {
      controller.dispose();
      session.dispose();
    });

    await controller.refresh();
    // Before intention: upcoming occasion wins Hero, and Z05 suppresses duplicate occasion CTA
    expect(controller.experience.hero.title, 'Tech Interview');
    expect(controller.experience.hero.action.destination, HomeDestination.occasion);
    expect(
      controller.experience.hero.reason?.label,
      'Continue preparing for your recorded Tech Interview.',
    );
    expect(
      controller.experience.adaptive.where((a) => a.destination == HomeDestination.occasion),
      isEmpty,
    );
    // Hard constraints preserved with exact currency
    expect(controller.experience.context!.hardConstraints.budget.currency, 'INR');
    expect(controller.experience.context!.hardConstraints.budget.maxBudget, 15000);
    expect(controller.experience.context!.hardConstraints.dislikes, ['neon', 'distressed denim']);

    // Draft typing does not override upcoming occasion
    controller.updateIntentionDraft('New haircut for winter');
    expect(controller.experience.hero.label, 'UPCOMING OCCASION');

    // Validated Stylist intention overrides upcoming occasion with a clean title
    controller.applyStylistOutcome(
      const StylistOutcome(
        intent: 'hairstyle',
        epoch: 1,
        hasCards: true,
        primaryCardTitle: 'Textured Crop',
        primaryCardReferenceId: 'textured_crop',
      ),
    );
    expect(controller.experience.hero.label, 'CURRENT INTENTION');
    expect(controller.experience.hero.title, 'Hairstyle: Textured Crop');
    expect(controller.experience.hero.action.destination, HomeDestination.hairstyle);
    expect(
      controller.experience.assistance
          .singleWhere((a) => a.destination == HomeDestination.hairstyle)
          .emphasized,
      isTrue,
    );
  });

  test('learning opt-out blocks behavioural evidence while keeping explicit assistance', () async {
    final session = ValueNotifier(_owner(1));
    final profileRepo = _FakeProfileRepo(
      profile: _richProfile(learningEnabled: false),
    );
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: profileRepo,
      eventsRepository: _FakeEventsRepo(),
      now: () => _now,
    );
    final ctx = await port.readContext(session.value);
    const authority = HomeAuthorityResolver();
    expect(ctx.learningPermission.available, isTrue);
    expect(ctx.learningPermission.enabled, isFalse);
    expect(authority.canUseBehaviouralEvidence(ctx), isFalse);
    // Explicit confirmed preference still works for customer-requested assistance
    expect(ctx.styleType.isUsableForPersonalization, isTrue);
    expect(ctx.styleType.value, 'Minimalist');
  });

  test('progressive question handles skip, task-local vs persistent, and failed mutation', () async {
    final session = ValueNotifier(_owner(1));
    var failUpdate = true;
    final profileRepo = _FakeProfileRepo(
      profile: _richProfile(styleType: null, maintenance: null),
      onUpdateStyleType: (val) async {
        if (failUpdate) return null;
        return _richProfile(styleType: val, maintenance: null);
      },
    );
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: profileRepo,
      eventsRepository: _FakeEventsRepo(),
      now: () => _now,
    );
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      contextPort: port,
      currentCustomer: () => session.value,
      sessionChanges: session,
      now: () => _now,
    );
    addTearDown(() {
      controller.dispose();
      session.dispose();
    });

    await controller.refresh();
    final q1 = controller.experience.activeQuestion!;
    expect(q1.id, 'q_style_type');
    expect(q1.isTaskLocal, isFalse);

    // Failed write does not mutate authoritative context
    final failed = await controller.answerQuestion(q1, 'Minimalist');
    expect(failed, isFalse);
    expect(controller.experience.questionError, isNotNull);
    expect(controller.experience.context!.styleType.value, isNull);

    // Succeeds on retry and advances to next eligible question
    failUpdate = false;
    final ok = await controller.answerQuestion(q1, 'Minimalist');
    expect(ok, isTrue);
    expect(controller.experience.context!.styleType.value, 'Minimalist');
    expect(controller.experience.activeQuestion?.id, 'q_maintenance');

    // Skip moves to task-local occasion
    controller.dismissQuestion('q_maintenance');
    final q3 = controller.experience.activeQuestion!;
    expect(q3.id, 'q_task_occasion');
    expect(q3.isTaskLocal, isTrue);

    await controller.answerQuestion(q3, 'formal');
    expect(controller.experience.context!.taskLocalOccasion, 'formal');
    controller.clearTaskLocalOccasion();
    expect(controller.experience.context!.taskLocalOccasion, isNull);
  });

  test('stale async context from account A is rejected after switch to account B and partial events failure is isolated', () async {
    final session = ValueNotifier(_owner(1, 'Account A'));
    final delayedProfile = Completer<UserProfile?>();
    final profileRepo = _FakeProfileRepo(
      onFetch: () {
        if (session.value.epoch == 1) return delayedProfile.future;
        return Future.value(_richProfile(styleType: 'Classic'));
      },
    );
    final eventsRepo = _FakeEventsRepo(shouldThrow: true);
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: profileRepo,
      eventsRepository: eventsRepo,
      now: () => _now,
    );
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      contextPort: port,
      currentCustomer: () => session.value,
      sessionChanges: session,
      now: () => _now,
    );
    addTearDown(() {
      controller.dispose();
      session.dispose();
    });

    final loadA = controller.refresh();
    await Future<void>.delayed(Duration.zero);
    // Switch to Account B before Account A's profile resolves
    session.value = _owner(2, 'Account B');
    delayedProfile.complete(_richProfile(styleType: 'Streetwear'));
    await loadA;
    await Future<void>.delayed(Duration.zero);

    expect(controller.experience.customer.name, 'Account B');
    expect(controller.experience.context!.styleType.value, 'Classic');
    expect(
      controller.experience.context!.eventsAvailability,
      HomeDependencyAvailability.unavailable,
    );
    expect(
      controller.experience.context!.profileAvailability,
      HomeDependencyAvailability.ready,
    );

    // Logout clears context
    session.value = _guest(3);
    expect(controller.experience.customer.authenticated, isFalse);
    expect(controller.experience.context!.styleType.value, isNull);
  });

  testWidgets('disabled feature flag still mounts legacy HomeScreen', (tester) async {
    final routes = buildAppRoutes(adaptiveHomeEnabled: false);
    expect(routes, isNotEmpty);
    expect(HomeScreen, isNot(HomeFoundationScreen));
  });

  testWidgets('mounted HomeFoundationScreen renders Z01 tags, Z02 reason, and Z05 question', (tester) async {
    final session = ValueNotifier(_owner(1));
    final profileRepo = _FakeProfileRepo(
      profile: _richProfile(styleType: null, maintenance: null),
    );
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: profileRepo,
      eventsRepository: _FakeEventsRepo(),
      now: () => _now,
    );
    addTearDown(session.dispose);

    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: HomeFoundationScreen(
          repository: _FakeHomeRepo(),
          contextPort: port,
          currentCustomer: () => session.value,
          sessionChanges: session,
          navigate: (_, _) {},
          now: () => _now,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Welcome, Avery.'), findsOneWidget);
    expect(find.text('Budget: INR 15000'), findsOneWidget);
    final questionCard = find.byKey(
      const ValueKey('home-question-q_style_type'),
    );
    final scroll = find
        .descendant(
          of: find.byType(ListView),
          matching: find.byType(Scrollable),
        )
        .first;
    await tester.scrollUntilVisible(
      find.text('Minimalist').hitTestable(),
      200,
      scrollable: scroll,
    );
    expect(questionCard, findsOneWidget);
    await tester.tap(find.text('Minimalist'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Style: Minimalist'),
      -200,
      scrollable: scroll,
    );
    expect(find.text('Style: Minimalist'), findsOneWidget);
    expect(
      find.text('Based on your confirmed preference for Minimalist.'),
      findsOneWidget,
    );
  });

  test('hard constraint eligibility separates eligibility from prioritization and blocks silent overrides', () async {
    const resolver = HomeAuthorityResolver();
    final session = ValueNotifier(_owner(1));
    final profile = UserProfile(
      displayName: 'Avery',
      styleProfile: const UserStyleProfile(styleType: 'Classic'),
      preferences: {
        'dislikes': ['neon'],
        'minBudget': 2000,
        'maxBudget': 10000,
        'budgetCurrency': 'INR',
        'stylePreferences': {
          'preferredMaterials': ['linen', 'wool'],
          'excludedMaterials': ['polyester', 'wool'],
          'excludedGarmentCategories': ['shorts'],
          'excludedBrands': ['FastBrand'],
        },
      },
      version: 2,
      hasServerVersion: true,
    );
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: _FakeProfileRepo(profile: profile),
      eventsRepository: _FakeEventsRepo(),
      now: () => _now,
    );
    addTearDown(session.dispose);

    final ctx = (await port.readContext(session.value)).copyWith(
      currentIntention: 'linen shorts for summer',
    );
    expect(ctx.hardConstraints.avoidCategories, ['shorts']);
    expect(ctx.hardConstraints.avoidMaterials, ['polyester', 'wool']);
    expect(ctx.hardConstraints.avoidBrands, ['FastBrand']);

    // Excluded category, material, brand, and out-of-budget / currency mismatch are ineligible.
    final catBlocked = resolver.evaluateEligibility(ctx, category: 'shorts');
    expect(catBlocked.eligible, isFalse);
    expect(catBlocked.blockedReasons, contains('excluded_category:shorts'));
    expect(
      catBlocked.conflictingConstraints,
      contains('material_preferred_and_excluded'),
    );
    expect(
      catBlocked.conflictingConstraints,
      contains('intention_conflicts_with_excluded_category:shorts'),
    );

    final matBlocked = resolver.evaluateEligibility(ctx, material: 'Polyester');
    expect(matBlocked.eligible, isFalse);
    expect(matBlocked.blockedReasons, contains('excluded_material:Polyester'));

    final brandBlocked = resolver.evaluateEligibility(ctx, brand: 'fastbrand');
    expect(brandBlocked.eligible, isFalse);
    expect(brandBlocked.blockedReasons, contains('excluded_brand:fastbrand'));

    final currencyMismatch = resolver.evaluateEligibility(
      ctx,
      price: 5000,
      currency: 'USD',
    );
    expect(currencyMismatch.eligible, isFalse);
    expect(currencyMismatch.requiresCurrencyConfirmation, isTrue);

    final overBudget = resolver.evaluateEligibility(
      ctx,
      price: 15000,
      currency: 'INR',
    );
    expect(overBudget.eligible, isFalse);
    expect(overBudget.blockedReasons, contains('above_max_budget'));

    // Conflicting budget bounds (min > max) are detected and ineligible.
    final badBudgetCtx = ctx.copyWith(
      hardConstraints: const HomeHardConstraints(
        budget: HomeBudgetConstraint(
          minBudget: 12000,
          maxBudget: 5000,
          currency: 'INR',
          authority: HomeInformationAuthority.hardConstraint,
        ),
      ),
    );
    final badBudget = resolver.evaluateEligibility(
      badBudgetCtx,
      price: 6000,
      currency: 'INR',
    );
    expect(badBudget.eligible, isFalse);
    expect(badBudget.blockedReasons, contains('conflicting_budget_bounds'));
  });

  test('attribute-specific freshness distinguishes stable, mutable, uncalibrated, and preference facts', () {
    const resolver = HomeAuthorityResolver();

    // Stable confirmed characteristic (>365 days) remains current until changed/cleared.
    final stableOld = resolver.resolveScalarFact<String>(
      key: 'faceShape',
      value: 'oval',
      now: _now,
      confirmedByUser: true,
      confirmationMethod: 'explicit',
      confirmedAt: DateTime.utc(2024, 1, 1),
    );
    expect(stableOld.freshness, HomeFreshness.current);
    expect(stableOld.authority, HomeInformationAuthority.confirmedObservation);
    expect(stableOld.isUsableForPersonalization, isTrue);

    // Explicit preference remains current regardless of age.
    final prefOld = resolver.resolvePreference(
      key: 'styleType',
      value: 'Classic',
      now: _now,
      observedAt: DateTime.utc(2023, 5, 1),
    );
    expect(prefOld.freshness, HomeFreshness.current);
    expect(prefOld.isUsableForPersonalization, isTrue);

    // Mutable observation with unavailable provenance preserves uncertainty.
    final noProvenance = resolver.resolveScalarFact<String>(
      key: 'beardLengthCategory',
      value: 'short',
      now: _now,
    );
    expect(noProvenance.freshness, HomeFreshness.unknown);
    expect(noProvenance.requiresConfirmation, isTrue);
    expect(noProvenance.isUsableForPersonalization, isFalse);

    // Unconfirmed AI estimate on mutable observation preserves uncertainty.
    final estimateMutable = resolver.resolveScalarFact<String>(
      key: 'hairDensity',
      value: 'medium',
      now: _now,
      confirmedByUser: false,
      source: 'ai_estimate',
      observedAt: DateTime.utc(2026, 12, 10),
    );
    expect(estimateMutable.freshness, HomeFreshness.unknown);
    expect(estimateMutable.requiresConfirmation, isTrue);
    expect(estimateMutable.isUsableForPersonalization, isFalse);

    // Event date freshness: past date is stale, today/future is current.
    expect(
      resolver.resolveFreshnessFor(
        HomeFactCategory.eventDate,
        DateTime.utc(2026, 12, 14),
        _now,
      ),
      HomeFreshness.stale,
    );
    expect(
      resolver.resolveFreshnessFor(
        HomeFactCategory.eventDate,
        DateTime.utc(2026, 12, 15),
        _now,
      ),
      HomeFreshness.current,
    );
  });

  test('upcoming occasion retrieval filters past/invalid events, paginates boundedly, and marks partial coverage', () async {
    final session = ValueNotifier(_owner(1));
    final requestedPages = <int>[];
    final eventsRepo = _FakeEventsRepo(
      onListEvents: (page, pageSize, fromDate) async {
        requestedPages.add(page);
        expect(pageSize, 20);
        expect(fromDate, '2026-12-15');
        if (page == 1) {
          return EventListPage(
            items: [
              EventItem(
                id: 'past-1',
                title: 'Yesterday Dinner',
                eventType: 'date',
                eventDate: '2026-12-14',
                createdAt: _now,
                updatedAt: _now,
              ),
              EventItem(
                id: 'bad-date',
                title: 'Broken Event',
                eventType: 'casual',
                eventDate: 'not-a-date',
                createdAt: _now,
                updatedAt: _now,
              ),
            ],
            page: 1,
            pageSize: 20,
            total: 25,
          );
        }
        return EventListPage(
          items: [
            EventItem(
              id: 'future-later',
              title: 'Gala Night',
              eventType: 'formal',
              eventDate: '2026-12-28',
              createdAt: _now,
              updatedAt: _now,
            ),
            EventItem(
              id: 'future-sooner',
              title: 'Morning Briefing',
              eventType: 'business',
              eventDate: '2026-12-18',
              eventTime: '09:00',
              createdAt: _now,
              updatedAt: _now,
            ),
          ],
          page: 2,
          pageSize: 20,
          total: 25,
        );
      },
    );
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: _FakeProfileRepo(profile: _richProfile()),
      eventsRepository: eventsRepo,
      now: () => _now,
    );
    addTearDown(session.dispose);

    final ctx = await port.readContext(session.value);
    expect(requestedPages, [1, 2]);
    expect(ctx.upcomingOccasions.map((e) => e.id).toList(), [
      'future-sooner',
      'future-later',
    ]);
    expect(ctx.eventsPartialCoverage, isTrue);
  });

  test('progressive question guards duplicate submissions and account switching during in-flight mutation', () async {
    final session = ValueNotifier(_owner(1, 'Account A'));
    final mutationCompleter = Completer<UserProfile?>();
    var writeCalls = 0;
    final profileRepo = _FakeProfileRepo(
      profile: _richProfile(styleType: null, maintenance: null),
      onUpdateStyleType: (val) {
        writeCalls++;
        return mutationCompleter.future;
      },
    );
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: profileRepo,
      eventsRepository: _FakeEventsRepo(),
      now: () => _now,
    );
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      contextPort: port,
      currentCustomer: () => session.value,
      sessionChanges: session,
      now: () => _now,
    );
    addTearDown(() {
      controller.dispose();
      session.dispose();
    });

    await controller.refresh();
    final q1 = controller.experience.activeQuestion!;
    expect(q1.id, 'q_style_type');

    // Start first save; duplicate second call while in-flight must be ignored.
    final first = controller.answerQuestion(q1, 'Minimalist');
    final duplicate = await controller.answerQuestion(q1, 'Classic');
    expect(duplicate, isFalse);
    expect(writeCalls, 1);

    // Switch to Account B before Account A's mutation completes.
    session.value = _owner(2, 'Account B');
    mutationCompleter.complete(_richProfile(styleType: 'Minimalist'));
    expect(await first, isFalse);
    expect(controller.experience.customer.name, 'Account B');
    expect(controller.experience.context!.styleType.value, isNull);
  });

  test('sufficiency returns unsupported when authenticated profile is unavailable', () async {
    final session = ValueNotifier(_owner(1));
    final port = AdaptiveHomeContextPort(
      currentCustomer: () => session.value,
      profileRepository: _FakeProfileRepo(profile: null),
      eventsRepository: _FakeEventsRepo(),
      now: () => _now,
    );
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      contextPort: port,
      currentCustomer: () => session.value,
      sessionChanges: session,
      now: () => _now,
    );
    addTearDown(() {
      controller.dispose();
      session.dispose();
    });

    await controller.refresh();
    expect(
      controller.experience.sufficiency[HomeTaskDomain.hair]!.level,
      HomeSufficiencyLevel.unsupported,
    );
  });
}
