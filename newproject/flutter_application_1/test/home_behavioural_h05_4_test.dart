import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/features/profile/data/preference_suggestion.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';

class _FakeHomeRepo implements HomeExperienceRepository {
  _FakeHomeRepo({this.savedCount = 0});
  int savedCount;

  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async {
    if (!customer.authenticated) return const HomeSummary.unavailable();
    final now = DateTime(2026, 12, 15);
    return switch (source) {
      HomeSource.savedLooks =>
        savedCount > 0
            ? HomeSummary.ready(now, count: savedCount)
            : HomeSummary.empty(now),
      HomeSource.wardrobe => HomeSummary.empty(now),
      HomeSource.history || HomeSource.progress => const HomeSummary.unavailable(),
    };
  }
}

class _FakeContextPort implements HomeContextPort {
  _FakeContextPort(this.contextToReturn);
  HomeCustomerContext contextToReturn;

  @override
  Future<HomeCustomerContext> readContext(HomeCustomer customer) async =>
      contextToReturn.copyWith(customer: customer);

  @override
  Future<HomeCustomerContext?> persistQuestionAnswer({
    required HomeCustomer customer,
    required HomeContextualQuestion question,
    required String value,
  }) async => null;
}

class _FakeBehaviouralPort implements HomeBehaviouralEvidencePort {
  _FakeBehaviouralPort(this.handler);
  Future<HomeBehaviouralEvidenceResult> Function(
    HomeCustomer customer,
    HomeCustomerContext context,
  ) handler;
  final List<String> dismissedIds = [];

  @override
  Future<HomeBehaviouralEvidenceResult> readEvidence({
    required HomeCustomer customer,
    required HomeCustomerContext context,
  }) => handler(customer, context);

  @override
  Future<bool> dismissSuggestion({
    required HomeCustomer customer,
    required String suggestionId,
    required HomeTaskDomain domain,
  }) async {
    dismissedIds.add(suggestionId);
    return true;
  }
}

class _FakeKnowledgePort implements HomeKnowledgePort {
  _FakeKnowledgePort(this.records);
  final List<HomeKnowledgeRecord> records;

  @override
  Future<HomeKnowledgeQueryResult> fetchQualifiedKnowledge({
    required HomeCustomer customer,
    required HomeCustomerContext context,
  }) async => HomeKnowledgeQueryResult(
    availability: records.isEmpty
        ? HomeDependencyAvailability.empty
        : HomeDependencyAvailability.ready,
    epoch: customer.epoch,
    records: records,
    checkedAt: DateTime(2026, 12, 15),
  );
}

class _FakeSuggestionProfileRepo implements UserProfileRepository, PreferenceSuggestionRepository {
  PreferenceSuggestionBatch? batchToReturn;
  final List<PreferenceSuggestionAction> reviewedActions = [];

  @override
  Future<PreferenceSuggestionBatch?> fetchPreferenceSuggestions() async =>
      batchToReturn;

  @override
  Future<({int status, UserProfile? profile})> reviewPreferenceSuggestion({
    required PreferenceSuggestion suggestion,
    required PreferenceSuggestionAction action,
    required int expectedVersion,
  }) async {
    reviewedActions.add(action);
    return (status: 200, profile: null);
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => null;
}

HomeCustomerContext _ctx({
  int epoch = 1,
  bool authenticated = true,
  bool learningEnabled = true,
  DateTime? cutoffAt,
  String? styleType,
  HomeHardConstraints hardConstraints = const HomeHardConstraints(),
}) {
  final customer = (epoch: epoch, authenticated: authenticated, name: 'Alex');
  return HomeCustomerContext(
    customer: customer,
    profileAvailability: HomeDependencyAvailability.ready,
    styleType: styleType != null
        ? HomeContextFact<String>(
            key: 'styleType',
            value: styleType,
            authority: HomeInformationAuthority.confirmedPreference,
            freshness: HomeFreshness.current,
            source: 'user_profile',
          )
        : const HomeContextFact<String>.unknown('styleType'),
    hardConstraints: hardConstraints,
    learningPermission: HomeLearningPermission(
      available: true,
      enabled: learningEnabled,
      evidenceCutoffAt: cutoffAt,
    ),
    checkedAt: DateTime(2026, 12, 15, 12),
  );
}

HomeKnowledgeRecord _pubRecord(
  String id,
  HomeTaskDomain domain,
  String title,
) => HomeKnowledgeRecord(
  conceptId: id,
  conceptKind: 'look',
  domain: domain,
  title: title,
  summary: 'Curated $title guidance.',
  publicationState: HomeKnowledgePublicationState.published,
  mappingKind: HomeConceptMappingKind.exact,
  source: 'ffo_published',
  claimScope: HomeKnowledgeClaimScope.generalEducation,
  evidenceRefs: const ['ev-1'],
  evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
);

void main() {
  final now = DateTime(2026, 12, 15, 12);

  group('Package B & C — Evidence integrity & interest resolution', () {
    const resolver = HomeInterestResolver(
      policy: HomeBehaviouralPolicy(allowFixtureEvaluation: true),
    );

    test('single click does not establish confirmed preference or emerging interest', () {
      final interests = resolver.resolve(
        context: _ctx(),
        now: now,
        events: [
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 'ev-1',
            eventType: 'product_click',
            stage: HomeBehaviouralStage.click,
            subjectId: 'hair-crop',
            subjectDomain: HomeTaskDomain.hair,
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(hours: 2)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
        ],
      );
      expect(interests, isEmpty);
    });

    test('duplicate replay of same semanticActionId counts once; distinct events qualify', () {
      final duplicateReplay = resolver.resolve(
        context: _ctx(),
        now: now,
        events: [
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 'ev-1',
            semanticActionId: 'act-1',
            eventType: 'product_click',
            stage: HomeBehaviouralStage.click,
            subjectId: 'hair-crop',
            subjectDomain: HomeTaskDomain.hair,
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(hours: 3)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 'ev-2',
            semanticActionId: 'act-1',
            eventType: 'product_click',
            stage: HomeBehaviouralStage.click,
            subjectId: 'hair-crop',
            subjectDomain: HomeTaskDomain.hair,
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(hours: 2)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
        ],
      );
      expect(duplicateReplay, isEmpty);

      final distinct = resolver.resolve(
        context: _ctx(),
        now: now,
        events: [
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 'ev-1',
            semanticActionId: 'act-1',
            eventType: 'product_click',
            stage: HomeBehaviouralStage.click,
            subjectId: 'hair-crop',
            subjectDomain: HomeTaskDomain.hair,
            subjectLabel: 'Textured Crop',
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(days: 2)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 'ev-2',
            semanticActionId: 'act-2',
            eventType: 'look_select',
            stage: HomeBehaviouralStage.selection,
            subjectId: 'hair-crop',
            subjectDomain: HomeTaskDomain.hair,
            subjectLabel: 'Textured Crop',
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(hours: 4)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
        ],
      );
      expect(distinct, hasLength(1));
      expect(distinct.single.reasonLabel, 'Related to your recent hair exploration.');
      expect(distinct.single.isFromSaveOnly, isFalse);
    });

    test('rejects impressions, unsupported types, unauthorized purpose, withdrawn and stale events', () {
      final interests = resolver.resolve(
        context: _ctx(),
        now: now,
        events: [
          for (var i = 0; i < 3; i++) ...[
            HomeBehaviouralEvent(
              ownerEpoch: 1,
              eventId: 'imp-$i',
              eventType: 'product_impression',
              stage: HomeBehaviouralStage.impression,
              subjectId: 'imp-sub',
              subjectDomain: HomeTaskDomain.hair,
              source: 'discovery_events',
              occurredAt: now.subtract(Duration(hours: i + 1)),
              purpose: HomeEvidencePurpose.homePersonalization,
              consentEligible: true,
            ),
            HomeBehaviouralEvent(
              ownerEpoch: 1,
              eventId: 'unsup-$i',
              eventType: 'look_save',
              stage: HomeBehaviouralStage.unsupported,
              subjectId: 'unsup-sub',
              subjectDomain: HomeTaskDomain.hair,
              source: 'discovery_events',
              occurredAt: now.subtract(Duration(hours: i + 1)),
              purpose: HomeEvidencePurpose.homePersonalization,
              consentEligible: true,
            ),
            HomeBehaviouralEvent(
              ownerEpoch: 1,
              eventId: 'unauth-$i',
              eventType: 'product_click',
              stage: HomeBehaviouralStage.click,
              subjectId: 'unauth-sub',
              subjectDomain: HomeTaskDomain.hair,
              source: 'discovery_events',
              occurredAt: now.subtract(Duration(hours: i + 1)),
              purpose: HomeEvidencePurpose.analyticsOnly,
              consentEligible: true,
            ),
            HomeBehaviouralEvent(
              ownerEpoch: 1,
              eventId: 'withdrawn-$i',
              eventType: 'product_click',
              stage: HomeBehaviouralStage.click,
              subjectId: 'withdrawn-sub',
              subjectDomain: HomeTaskDomain.hair,
              source: 'discovery_events',
              occurredAt: now.subtract(Duration(hours: i + 1)),
              purpose: HomeEvidencePurpose.homePersonalization,
              consentEligible: true,
              withdrawnOrDeleted: true,
            ),
            HomeBehaviouralEvent(
              ownerEpoch: 1,
              eventId: 'stale-$i',
              eventType: 'product_click',
              stage: HomeBehaviouralStage.click,
              subjectId: 'stale-sub',
              subjectDomain: HomeTaskDomain.hair,
              source: 'discovery_events',
              occurredAt: now.subtract(const Duration(days: 20)),
              purpose: HomeEvidencePurpose.homePersonalization,
              consentEligible: true,
            ),
          ],
        ],
      );
      expect(interests, isEmpty);
    });

    test('save-only uses revisit wording and unsave cancels prior save', () {
      final savedOnly = resolver.resolve(
        context: _ctx(),
        now: now,
        events: [
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 's1',
            eventType: 'product_save',
            stage: HomeBehaviouralStage.save,
            subjectId: 'blazer',
            subjectDomain: HomeTaskDomain.clothing,
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(days: 2)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 's2',
            eventType: 'product_save',
            stage: HomeBehaviouralStage.save,
            subjectId: 'blazer',
            subjectDomain: HomeTaskDomain.clothing,
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(days: 1)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
        ],
      );
      expect(savedOnly, hasLength(1));
      expect(savedOnly.single.isFromSaveOnly, isTrue);
      expect(savedOnly.single.reasonLabel, 'Revisit a reference you saved.');

      final unsaved = resolver.resolve(
        context: _ctx(),
        now: now,
        events: [
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 's1',
            eventType: 'product_save',
            stage: HomeBehaviouralStage.save,
            subjectId: 'blazer',
            subjectDomain: HomeTaskDomain.clothing,
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(days: 2)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
          HomeBehaviouralEvent(
            ownerEpoch: 1,
            eventId: 'u1',
            eventType: 'product_unsave',
            stage: HomeBehaviouralStage.unsave,
            subjectId: 'blazer',
            subjectDomain: HomeTaskDomain.clothing,
            source: 'discovery_events',
            occurredAt: now.subtract(const Duration(hours: 1)),
            purpose: HomeEvidencePurpose.homePersonalization,
            consentEligible: true,
          ),
        ],
      );
      expect(unsaved, isEmpty);
    });
  });

  group('Package D — Opportunity ranking & diversity', () {
    const oppResolver = HomeOpportunityResolver();
    final hairInterest = HomeEmergingInterest(
      domain: HomeTaskDomain.hair,
      subjectId: 'hair-crop',
      label: 'Textured Crop',
      distinctEventCount: 3,
      lastObservedAt: now.subtract(const Duration(hours: 1)),
      source: 'discovery_events',
      reasonLabel: 'Related to your recent hair exploration.',
    );

    test('explicit intention and confirmed preference outrank emerging interest; hard constraints block', () {
      final candidates = [
        HomeOpportunityCandidate(
          id: 'c-hair',
          title: 'Textured Crop',
          description: 'Hair look.',
          destination: HomeDestination.hairstyle,
          domain: HomeTaskDomain.hair,
          claimScope: HomeKnowledgeClaimScope.generalEducation,
          referenceId: 'hair-crop',
          knowledgeRecord: _pubRecord('hair-crop', HomeTaskDomain.hair, 'Textured Crop'),
        ),
        HomeOpportunityCandidate(
          id: 'c-cloth',
          title: 'Wool Blazer',
          description: 'Tailored layer.',
          destination: HomeDestination.outfit,
          domain: HomeTaskDomain.clothing,
          category: 'outerwear',
          styleTag: 'Classic',
          claimScope: HomeKnowledgeClaimScope.generalEducation,
          referenceId: 'wool-blazer',
          knowledgeRecord: _pubRecord('wool-blazer', HomeTaskDomain.clothing, 'Wool Blazer'),
        ),
      ];

      // Confirmed preference (Tier 5) beats emerging interest (Tier 6).
      final prefRanked = oppResolver.evaluateAndRank(
        context: _ctx(styleType: 'Classic'),
        candidates: candidates,
        hasWardrobeItems: false,
        emergingInterests: [hairInterest],
      );
      expect(prefRanked.first.candidate.id, 'c-cloth');
      expect(prefRanked.first.priorityTier, 5);

      // Hard constraint blocks excluded category even with affinity.
      final constrained = oppResolver.evaluateAndRank(
        context: _ctx(
          styleType: 'Classic',
          hardConstraints: const HomeHardConstraints(avoidCategories: ['outerwear']),
        ),
        candidates: candidates,
        hasWardrobeItems: false,
        emergingInterests: [hairInterest],
      );
      expect(constrained.map((d) => d.candidate.id), isNot(contains('c-cloth')));
    });

    test('domain diversity preserves clothing/grooming discovery alongside repeated hair interests', () {
      final candidates = [
        for (var i = 0; i < 3; i++)
          HomeOpportunityCandidate(
            id: 'h-$i',
            title: 'Hair $i',
            description: 'Hair.',
            destination: HomeDestination.hairstyle,
            domain: HomeTaskDomain.hair,
            claimScope: HomeKnowledgeClaimScope.generalEducation,
            referenceId: 'hair-$i',
            knowledgeRecord: _pubRecord('hair-$i', HomeTaskDomain.hair, 'Hair $i'),
          ),
        HomeOpportunityCandidate(
          id: 'g-1',
          title: 'Beard Trim',
          description: 'Grooming.',
          destination: HomeDestination.grooming,
          domain: HomeTaskDomain.grooming,
          claimScope: HomeKnowledgeClaimScope.generalEducation,
          referenceId: 'beard-1',
          knowledgeRecord: _pubRecord('beard-1', HomeTaskDomain.grooming, 'Beard Trim'),
        ),
      ];

      final ranked = oppResolver.evaluateAndRank(
        context: _ctx(),
        candidates: candidates,
        hasWardrobeItems: false,
        emergingInterests: [hairInterest],
        maxResults: 3,
      );
      expect(ranked, hasLength(3));
      expect(
        ranked.any((d) => d.candidate.domain == HomeTaskDomain.grooming),
        isTrue,
      );
    });
  });

  group('Package E & F — Controller, LearningControls, Lifecycle & E2E', () {
    test('learning disabled before load & in-flight rejects late responses and preserves explicit/saved state', () async {
      final session = ValueNotifier<int>(1);
      addTearDown(session.dispose);
      final completer = Completer<HomeBehaviouralEvidenceResult>();
      var currentCtx = _ctx(styleType: 'Minimalist', learningEnabled: true);

      final controller = HomeExperienceController(
        repository: _FakeHomeRepo(savedCount: 2),
        currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
        sessionChanges: session,
        contextPort: _FakeContextPort(currentCtx),
        behaviouralPort: _FakeBehaviouralPort((_, _) => completer.future),
        behaviouralPolicy: const HomeBehaviouralPolicy(allowFixtureEvaluation: true),
        now: () => now,
      );
      addTearDown(controller.dispose);

      final refreshFuture = controller.refresh();
      await Future<void>.delayed(Duration.zero);

      // Disable learning while behavioural fetch is in flight.
      currentCtx = _ctx(styleType: 'Minimalist', learningEnabled: false);
      (controller.contextPort as _FakeContextPort).contextToReturn = currentCtx;
      await controller.refresh();

      completer.complete(
        HomeBehaviouralEvidenceResult(
          availability: HomeDependencyAvailability.ready,
          epoch: 1,
          events: [
            HomeBehaviouralEvent(
              ownerEpoch: 1,
              eventId: 'late-1',
              eventType: 'product_click',
              stage: HomeBehaviouralStage.click,
              subjectId: 'hair-crop',
              subjectDomain: HomeTaskDomain.hair,
              source: 'discovery_events',
              occurredAt: now,
              purpose: HomeEvidencePurpose.homePersonalization,
              consentEligible: true,
            ),
          ],
        ),
      );
      await refreshFuture;

      expect(controller.experience.emergingInterests, isEmpty);
      expect(controller.experience.context!.styleType.value, 'Minimalist');
      expect(controller.experience.resources[HomeSource.savedLooks]?.count, 2);
    });

    test('learning reset cutoff excludes older evidence even after re-enabling', () async {
      final session = ValueNotifier<int>(1);
      addTearDown(session.dispose);
      final cutoff = now.subtract(const Duration(hours: 6));

      final controller = HomeExperienceController(
        repository: _FakeHomeRepo(),
        currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
        sessionChanges: session,
        contextPort: _FakeContextPort(_ctx(learningEnabled: true, cutoffAt: cutoff)),
        behaviouralPort: _FakeBehaviouralPort(
          (customer, _) async => HomeBehaviouralEvidenceResult(
            availability: HomeDependencyAvailability.ready,
            epoch: customer.epoch,
            events: [
              for (var i = 0; i < 3; i++)
                HomeBehaviouralEvent(
                  ownerEpoch: customer.epoch,
                  eventId: 'old-$i',
                  eventType: 'product_click',
                  stage: HomeBehaviouralStage.click,
                  subjectId: 'hair-crop',
                  subjectDomain: HomeTaskDomain.hair,
                  source: 'discovery_events',
                  occurredAt: cutoff.subtract(Duration(hours: i + 1)),
                  purpose: HomeEvidencePurpose.homePersonalization,
                  consentEligible: true,
                ),
            ],
          ),
        ),
        behaviouralPolicy: const HomeBehaviouralPolicy(allowFixtureEvaluation: true),
        now: () => now,
      );
      addTearDown(controller.dispose);

      await controller.refresh();
      expect(controller.experience.emergingInterests, isEmpty);
    });

    test('account switch and logout isolate behavioural evidence', () async {
      final session = ValueNotifier<int>(1);
      addTearDown(session.dispose);
      HomeCustomer current = (epoch: 1, authenticated: true, name: 'Alex');

      final controller = HomeExperienceController(
        repository: _FakeHomeRepo(),
        currentCustomer: () => current,
        sessionChanges: session,
        contextPort: _FakeContextPort(_ctx(epoch: 1)),
        behaviouralPort: _FakeBehaviouralPort(
          (customer, _) async => HomeBehaviouralEvidenceResult(
            availability: HomeDependencyAvailability.ready,
            epoch: customer.epoch,
            events: customer.epoch == 1
                ? [
                    for (var i = 0; i < 2; i++)
                      HomeBehaviouralEvent(
                        ownerEpoch: 1,
                        eventId: 'a-$i',
                        eventType: 'product_click',
                        stage: HomeBehaviouralStage.click,
                        subjectId: 'hair-crop',
                        subjectDomain: HomeTaskDomain.hair,
                        subjectLabel: 'Textured Crop',
                        source: 'discovery_events',
                        occurredAt: now.subtract(Duration(hours: i + 1)),
                        purpose: HomeEvidencePurpose.homePersonalization,
                        consentEligible: true,
                      ),
                  ]
                : const [],
          ),
        ),
        behaviouralPolicy: const HomeBehaviouralPolicy(allowFixtureEvaluation: true),
        now: () => now,
      );
      addTearDown(controller.dispose);

      await controller.refresh();
      expect(controller.experience.emergingInterests, hasLength(1));

      // Switch to account B.
      current = (epoch: 2, authenticated: true, name: 'Sam');
      (controller.contextPort as _FakeContextPort).contextToReturn = _ctx(epoch: 2);
      session.value = 2;
      await Future<void>.delayed(Duration.zero);
      expect(controller.experience.emergingInterests, isEmpty);

      // Logout.
      current = (epoch: 3, authenticated: false, name: null);
      session.value = 3;
      await Future<void>.delayed(Duration.zero);
      expect(controller.experience.emergingInterests, isEmpty);
    });

    testWidgets('end-to-end AdaptiveHomeBehaviouralPort with PreferenceSuggestion API payload renders in HomeFoundationScreen', (
      tester,
    ) async {
      final session = ValueNotifier<int>(1);
      addTearDown(session.dispose);
      final fakeProfileRepo = _FakeSuggestionProfileRepo()
        ..batchToReturn = const PreferenceSuggestionBatch(
          profileVersion: 4,
          evidenceLimitReached: false,
          suggestions: [
            PreferenceSuggestion(
              id: 'sug-minimal',
              group: 'style',
              value: 'minimalist',
              label: 'Minimalist tailoring',
              distinctTargets: 3,
              limitation: 'Derived from recent wardrobe favorites.',
            ),
          ],
        );
      final behaviouralPort = AdaptiveHomeBehaviouralPort(
        currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
        profileRepository: fakeProfileRepo,
        now: () => now,
      );

      await tester.pumpWidget(
        MaterialApp(
          home: HomeFoundationScreen(
            repository: _FakeHomeRepo(),
            currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
            sessionChanges: session,
            navigate: (_, _) {},
            contextPort: _FakeContextPort(_ctx()),
            knowledgePort: _FakeKnowledgePort([
              _pubRecord('blazer-1', HomeTaskDomain.clothing, 'Minimalist Blazer'),
            ]),
            behaviouralPort: behaviouralPort,
            now: () => now,
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Minimalist Blazer'), findsOneWidget);
      expect(find.text('Related to your recent clothing exploration.'), findsOneWidget);
    });
  });
}
