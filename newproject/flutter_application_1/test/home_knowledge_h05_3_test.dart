import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/features/knowledge/data/knowledge_api_models.dart';
import 'package:fansivibe/features/knowledge/data/knowledge_repository.dart';

class _FakeHomeRepo implements HomeExperienceRepository {
  _FakeHomeRepo({this.hasWardrobe = false, this.savedCount = 0});

  bool hasWardrobe;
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
      HomeSource.wardrobe =>
        hasWardrobe ? HomeSummary.ready(now) : HomeSummary.empty(now),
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

class _FakeKnowledgePort implements HomeKnowledgePort {
  _FakeKnowledgePort(this.handler);
  Future<HomeKnowledgeQueryResult> Function(
    HomeCustomer customer,
    HomeCustomerContext context,
  ) handler;

  @override
  Future<HomeKnowledgeQueryResult> fetchQualifiedKnowledge({
    required HomeCustomer customer,
    required HomeCustomerContext context,
  }) => handler(customer, context);
}

class _FakeKnowledgeRepository implements KnowledgeRepository {
  KnowledgeLookList? looksToReturn;
  bool shouldThrow = false;

  @override
  Future<KnowledgeLookList?> listLooks({int page = 1, int pageSize = 20}) async {
    if (shouldThrow) throw Exception('network_error');
    return looksToReturn;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => null;
}

HomeCustomerContext _signedInContext({
  int epoch = 1,
  String? styleType,
  HomeHardConstraints hardConstraints = const HomeHardConstraints(),
  List<HomeOccasionSummary> occasions = const [],
  List<HomeGoalSummary> goals = const [],
  Map<String, HomeContextFact<String>> confirmedFacts = const {},
}) {
  final customer = (epoch: epoch, authenticated: true, name: 'Alex');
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
    upcomingOccasions: occasions,
    activeGoals: goals,
    confirmedFacts: confirmedFacts,
    checkedAt: DateTime(2026, 12, 15),
  );
}

void main() {
  group('Package B — Knowledge qualification', () {
    const qualifier = HomeKnowledgeQualifier();

    test('admits published exact and equivalent records with supported evidence', () {
      final ctx = _signedInContext(styleType: 'Minimalist');
      final exact = HomeKnowledgeRecord(
        conceptId: 'garment-navy-blazer',
        conceptKind: 'garment',
        domain: HomeTaskDomain.clothing,
        title: 'Structured Navy Blazer',
        summary: 'Versatile tailored layer.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.exact,
        source: 'ffo_published',
        claimScope: HomeKnowledgeClaimScope.contextualAssistance,
        evidenceRefs: const ['ev-001'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
      );
      final equivalent = HomeKnowledgeRecord(
        conceptId: 'color-charcoal',
        conceptKind: 'color',
        domain: HomeTaskDomain.clothing,
        title: 'Charcoal Neutral',
        summary: 'Pairs cleanly with cool-toned palettes.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.equivalent,
        source: 'ffo_published',
        claimScope: HomeKnowledgeClaimScope.preferenceRelevance,
        evidenceRefs: const ['ev-002'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
      );

      final q1 = qualifier.qualify(exact, ctx);
      final q2 = qualifier.qualify(equivalent, ctx);
      expect(q1.disposition, HomeKnowledgeDisposition.eligibleCustomerClaim);
      expect(q1.canDisplayCustomerClaim, isTrue);
      expect(q2.disposition, HomeKnowledgeDisposition.eligibleCustomerClaim);
      expect(q2.canDisplayCustomerClaim, isTrue);
    });

    test('rejects draft, reviewed-only, and fixture-only records', () {
      final ctx = _signedInContext();
      for (final state in [
        HomeKnowledgePublicationState.draft,
        HomeKnowledgePublicationState.reviewed,
      ]) {
        final record = HomeKnowledgeRecord(
          conceptId: 'hair-french-crop',
          conceptKind: 'hair',
          domain: HomeTaskDomain.hair,
          title: 'French Crop',
          summary: 'Short textured top.',
          publicationState: state,
          mappingKind: HomeConceptMappingKind.exact,
          source: 'ffo_corpus',
          claimScope: HomeKnowledgeClaimScope.generalEducation,
          evidenceRefs: const ['ev-1'],
          evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
        );
        final qualified = qualifier.qualify(record, ctx);
        expect(
          qualified.disposition,
          HomeKnowledgeDisposition.ineligibleDraftOrUnapproved,
        );
        expect(qualified.canDisplayCustomerClaim, isFalse);
        expect(qualified.canDisplayGeneralEducation, isFalse);
      }

      final fixtureRecord = HomeKnowledgeRecord(
        conceptId: 'ffo-synthetic-01',
        conceptKind: 'garment',
        domain: HomeTaskDomain.clothing,
        title: 'Fixture Garment',
        summary: 'Synthetic test fixture.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.exact,
        source: 'Synthetic eligibility fixture',
        claimScope: HomeKnowledgeClaimScope.contextualAssistance,
        evidenceRefs: const ['ev-syn'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
        isFixtureOnly: true,
      );
      final qFixture = qualifier.qualify(fixtureRecord, ctx);
      expect(qFixture.disposition, HomeKnowledgeDisposition.ineligibleFixtureOnly);
      expect(qFixture.canDisplayCustomerClaim, isFalse);
    });

    test('rejects approximate mapping as exact factual proof', () {
      final ctx = _signedInContext();
      final approx = HomeKnowledgeRecord(
        conceptId: 'grooming-stubble',
        conceptKind: 'grooming',
        domain: HomeTaskDomain.grooming,
        title: 'Classic Stubble',
        summary: 'Approximate match only.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.approximate,
        source: 'knowledge_catalog',
        claimScope: HomeKnowledgeClaimScope.contextualAssistance,
        evidenceRefs: const ['ev-1'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
      );
      final q = qualifier.qualify(approx, ctx);
      expect(q.disposition, HomeKnowledgeDisposition.retrievalOnly);
      expect(q.canDisplayCustomerClaim, isFalse);
    });

    test('rejects missing evidence, conflicting, withdrawn, and unverified media', () {
      final ctx = _signedInContext();
      final missingEv = HomeKnowledgeRecord(
        conceptId: 'c1',
        conceptKind: 'garment',
        domain: HomeTaskDomain.clothing,
        title: 'Citation without support',
        summary: 'Has ref string but standing is missingEvidence.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.exact,
        source: 'ffo',
        claimScope: HomeKnowledgeClaimScope.contextualAssistance,
        evidenceRefs: const ['cit-1'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.missingEvidence,
      );
      expect(
        qualifier.qualify(missingEv, ctx).disposition,
        HomeKnowledgeDisposition.ineligibleMissingFacts,
      );

      final conflicting = HomeKnowledgeRecord(
        conceptId: 'c2',
        conceptKind: 'garment',
        domain: HomeTaskDomain.clothing,
        title: 'Conflicting',
        summary: 'Conflicting evidence.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.exact,
        source: 'ffo',
        claimScope: HomeKnowledgeClaimScope.generalEducation,
        evidenceRefs: const ['ev-1'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.conflicting,
      );
      expect(
        qualifier.qualify(conflicting, ctx).disposition,
        HomeKnowledgeDisposition.ineligibleConflicting,
      );

      final withdrawn = HomeKnowledgeRecord(
        conceptId: 'c3',
        conceptKind: 'garment',
        domain: HomeTaskDomain.clothing,
        title: 'Withdrawn',
        summary: 'Withdrawn.',
        publicationState: HomeKnowledgePublicationState.withdrawn,
        mappingKind: HomeConceptMappingKind.exact,
        source: 'ffo',
        claimScope: HomeKnowledgeClaimScope.generalEducation,
        evidenceRefs: const ['ev-1'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.withdrawnOrSuperseded,
      );
      expect(
        qualifier.qualify(withdrawn, ctx).disposition,
        HomeKnowledgeDisposition.ineligibleWithdrawn,
      );

      final badMedia = HomeKnowledgeRecord(
        conceptId: 'c4',
        conceptKind: 'garment',
        domain: HomeTaskDomain.clothing,
        title: 'Bad Media',
        summary: 'Unverified media.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.exact,
        source: 'ffo',
        claimScope: HomeKnowledgeClaimScope.generalEducation,
        evidenceRefs: const ['ev-1'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
        mediaAsset: 'assets/images/unverified.png',
        mediaVerified: false,
      );
      final qMedia = qualifier.qualify(badMedia, ctx);
      expect(qMedia.canDisplayMedia, isFalse);
      expect(qMedia.withheldReasons, contains('unverified_media_association'));

      final missingFacts = HomeKnowledgeRecord(
        conceptId: 'c5',
        conceptKind: 'hair',
        domain: HomeTaskDomain.hair,
        title: 'Requires Face Shape',
        summary: 'Needs confirmed faceShape.',
        publicationState: HomeKnowledgePublicationState.published,
        mappingKind: HomeConceptMappingKind.exact,
        source: 'ffo',
        claimScope: HomeKnowledgeClaimScope.contextualAssistance,
        evidenceRefs: const ['ev-1'],
        evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
        requiredFacts: const ['faceShape'],
      );
      final qMissing = qualifier.qualify(missingFacts, ctx);
      expect(qMissing.disposition, HomeKnowledgeDisposition.ineligibleMissingFacts);
      expect(qMissing.missingFacts, contains('faceShape'));
    });
  });

  group('Package C — Customer opportunity eligibility & priority', () {
    const resolver = HomeOpportunityResolver();

    test('enforces excluded category, material, brand, budget & currency', () {
      final ctx = _signedInContext(
        styleType: 'Minimalist',
        hardConstraints: const HomeHardConstraints(
          avoidCategories: ['shorts'],
          avoidMaterials: ['polyester'],
          avoidBrands: ['FastBrand'],
          budget: HomeBudgetConstraint(
            minBudget: 50,
            maxBudget: 200,
            currency: 'USD',
            authority: HomeInformationAuthority.hardConstraint,
          ),
        ),
      );

      final catBlocked = resolver.evaluateCandidate(
        context: ctx,
        hasWardrobeItems: true,
        candidate: const HomeOpportunityCandidate(
          id: 'opp1',
          title: 'Linen Shorts',
          description: 'Summer shorts',
          destination: HomeDestination.outfit,
          domain: HomeTaskDomain.clothing,
          claimScope: HomeKnowledgeClaimScope.preferenceRelevance,
          category: 'shorts',
          styleTag: 'Minimalist',
        ),
      );
      expect(catBlocked.eligible, isFalse);
      expect(catBlocked.rejectionReasons, contains('excluded_category:shorts'));

      final matBlocked = resolver.evaluateCandidate(
        context: ctx,
        hasWardrobeItems: true,
        candidate: const HomeOpportunityCandidate(
          id: 'opp2',
          title: 'Blended Jacket',
          description: 'Cotton and polyester blend',
          destination: HomeDestination.outfit,
          domain: HomeTaskDomain.clothing,
          claimScope: HomeKnowledgeClaimScope.preferenceRelevance,
          materials: ['cotton', 'polyester'],
        ),
      );
      expect(matBlocked.eligible, isFalse);
      expect(matBlocked.rejectionReasons, contains('excluded_material:polyester'));

      final brandBlocked = resolver.evaluateCandidate(
        context: ctx,
        hasWardrobeItems: true,
        candidate: const HomeOpportunityCandidate(
          id: 'opp3',
          title: 'Tee',
          description: 'Basic tee',
          destination: HomeDestination.outfit,
          domain: HomeTaskDomain.clothing,
          claimScope: HomeKnowledgeClaimScope.preferenceRelevance,
          brand: 'FastBrand',
        ),
      );
      expect(brandBlocked.eligible, isFalse);
      expect(brandBlocked.rejectionReasons, contains('excluded_brand:FastBrand'));

      final currencyMismatch = resolver.evaluateCandidate(
        context: ctx,
        hasWardrobeItems: true,
        candidate: const HomeOpportunityCandidate(
          id: 'opp4',
          title: 'Coat',
          description: 'Wool coat',
          destination: HomeDestination.outfit,
          domain: HomeTaskDomain.clothing,
          claimScope: HomeKnowledgeClaimScope.preferenceRelevance,
          price: 150,
          currency: 'EUR',
        ),
      );
      expect(currencyMismatch.eligible, isFalse);
      expect(currencyMismatch.rejectionReasons, contains('budget_currency_mismatch'));
    });

    test('rejects unknown strict-constraint applicability and stale mutable facts', () {
      final ctx = _signedInContext(
        hardConstraints: const HomeHardConstraints(
          avoidMaterials: ['wool'],
          budget: HomeBudgetConstraint(
            maxBudget: 150,
            currency: 'USD',
            authority: HomeInformationAuthority.hardConstraint,
          ),
        ),
        confirmedFacts: {
          'hairLength': HomeContextFact<String>(
            key: 'hairLength',
            value: 'medium',
            authority: HomeInformationAuthority.stale,
            freshness: HomeFreshness.stale,
            observedAt: DateTime(2025, 1, 1),
          ),
        },
      );

      final strictUnknown = resolver.evaluateCandidate(
        context: ctx,
        hasWardrobeItems: false,
        candidate: const HomeOpportunityCandidate(
          id: 'strict1',
          title: 'Unpriced Sweater',
          description: 'Missing price and material.',
          destination: HomeDestination.outfit,
          domain: HomeTaskDomain.clothing,
          claimScope: HomeKnowledgeClaimScope.contextualAssistance,
          requiresStrictConstraintVerification: true,
        ),
      );
      expect(strictUnknown.eligible, isFalse);
      expect(
        strictUnknown.rejectionReasons,
        containsAll([
          'unknown_strict_material_constraint',
          'unknown_strict_budget_constraint',
        ]),
      );

      final staleHair = resolver.evaluateCandidate(
        context: ctx,
        hasWardrobeItems: false,
        candidate: const HomeOpportunityCandidate(
          id: 'hair1',
          title: 'Hairstyle Update',
          description: 'Uses current hair length.',
          destination: HomeDestination.hairstyle,
          domain: HomeTaskDomain.hair,
          claimScope: HomeKnowledgeClaimScope.contextualAssistance,
          requiredMutableFacts: ['hairLength'],
        ),
      );
      expect(staleHair.eligible, isFalse);
      expect(
        staleHair.rejectionReasons,
        contains('insufficient_or_stale_appearance_fact:hairLength'),
      );
    });

    test('explicit intention takes Tier 1 priority and suppresses duplicates', () {
      final ctx = _signedInContext(styleType: 'Minimalist').copyWith(
        currentIntention: 'Need a clean haircut',
      );
      final results = resolver.evaluateAndRank(
        context: ctx,
        hasWardrobeItems: false,
        candidates: const [
          HomeOpportunityCandidate(
            id: 'pref1',
            title: 'Minimalist Edit',
            description: 'Preference',
            destination: HomeDestination.discover,
            domain: HomeTaskDomain.clothing,
            claimScope: HomeKnowledgeClaimScope.preferenceRelevance,
            styleTag: 'Minimalist',
          ),
          HomeOpportunityCandidate(
            id: 'hair_a',
            title: 'Textured Crop',
            description: 'Haircut',
            destination: HomeDestination.hairstyle,
            domain: HomeTaskDomain.hair,
            claimScope: HomeKnowledgeClaimScope.generalEducation,
            referenceId: 'textured_crop',
          ),
          HomeOpportunityCandidate(
            id: 'hair_b',
            title: 'Textured Crop Duplicate',
            description: 'Duplicate ref',
            destination: HomeDestination.hairstyle,
            domain: HomeTaskDomain.hair,
            claimScope: HomeKnowledgeClaimScope.generalEducation,
            referenceId: 'textured_crop',
          ),
        ],
      );
      expect(results.length, 2);
      expect(results.first.candidate.id, 'hair_a');
      expect(results.first.priorityTier, 1);
      expect(results.last.candidate.id, 'pref1');
      expect(results.last.priorityTier, 5);
    });
  });

  group('Packages D & E — Home composition, Decision Intelligence, Handoff & Reliability', () {
    test('dormant K8-K14 / SharedDecisionSession remain inactive & handoff never auto-submits', () async {
      final notifier = ValueNotifier<int>(1);
      addTearDown(notifier.dispose);
      final controller = HomeExperienceController(
        repository: _FakeHomeRepo(hasWardrobe: true, savedCount: 2),
        currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
        sessionChanges: notifier,
        contextPort: _FakeContextPort(
          _signedInContext(
            styleType: 'Classic',
            hardConstraints: const HomeHardConstraints(
              avoidBrands: ['FastBrand'],
              budget: HomeBudgetConstraint(
                maxBudget: 250,
                currency: 'USD',
                authority: HomeInformationAuthority.hardConstraint,
              ),
            ),
            occasions: const [
              HomeOccasionSummary(
                id: 'ev1',
                title: 'Client Dinner',
                eventType: 'formal',
                eventDate: '2026-12-20',
              ),
            ],
          ),
        ),
        knowledgePort: _FakeKnowledgePort(
          (customer, _) async => HomeKnowledgeQueryResult(
            availability: HomeDependencyAvailability.ready,
            epoch: customer.epoch,
            records: const [
              HomeKnowledgeRecord(
                conceptId: 'textured_quiff',
                conceptKind: 'look',
                domain: HomeTaskDomain.hair,
                title: 'Textured Quiff',
                summary: 'Structured volume with natural texture.',
                publicationState: HomeKnowledgePublicationState.published,
                mappingKind: HomeConceptMappingKind.exact,
                source: 'knowledge_catalog',
                claimScope: HomeKnowledgeClaimScope.generalEducation,
                evidenceRefs: ['Adds clean vertical proportion.'],
                evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
              ),
            ],
          ),
        ),
      );
      addTearDown(controller.dispose);

      await controller.refresh();
      final exp = controller.experience;

      expect(exp.decisionStatus.generalKnowledge, HomeEvaluatorState.available);
      expect(exp.decisionStatus.personalCompatibility, HomeEvaluatorState.dormant);
      expect(exp.decisionStatus.practicalFeasibility, HomeEvaluatorState.dormant);
      expect(exp.decisionStatus.detailedRecommendation, HomeEvaluatorState.dormant);
      expect(exp.decisionStatus.sharedDecisionSessionActive, isFalse);
      expect(exp.decisionStatus.dormantGates, containsAll(['K8', 'K14']));
      expect(exp.insights, isNotEmpty);

      final action = controller.intentionAction('Outfit for Client Dinner');
      expect(action.destination, HomeDestination.stylist);
      expect(action.handoff, isNotNull);
      expect(action.handoff!.authEpoch, 1);
      expect(action.handoff!.intention, 'Outfit for Client Dinner');
      expect(action.handoff!.referenceId, isNull); // Never invented
      expect(action.handoff!.constraintSummary, contains('Budget <= USD 250'));
      expect(action.handoff!.constraintSummary, contains('Exclude brands: FastBrand'));
    });

    test('rejects stale knowledge response across account transition & supports retry', () async {
      final notifier = ValueNotifier<int>(1);
      addTearDown(notifier.dispose);
      var current = (epoch: 1, authenticated: true, name: 'Alex');
      final completer = Completer<HomeKnowledgeQueryResult>();
      var calls = 0;

      final controller = HomeExperienceController(
        repository: _FakeHomeRepo(),
        currentCustomer: () => current,
        sessionChanges: notifier,
        knowledgePort: _FakeKnowledgePort((customer, _) {
          calls++;
          if (calls == 1) return completer.future;
          return Future.value(
            HomeKnowledgeQueryResult(
              availability: HomeDependencyAvailability.ready,
              epoch: customer.epoch,
              records: const [
                HomeKnowledgeRecord(
                  conceptId: 'side_part',
                  conceptKind: 'look',
                  domain: HomeTaskDomain.hair,
                  title: 'Side Part',
                  summary: 'Clean classic parting.',
                  publicationState: HomeKnowledgePublicationState.published,
                  mappingKind: HomeConceptMappingKind.exact,
                  source: 'knowledge_catalog',
                  claimScope: HomeKnowledgeClaimScope.generalEducation,
                  evidenceRefs: ['Balanced structure.'],
                  evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
                ),
              ],
            ),
          );
        }),
      );
      addTearDown(controller.dispose);

      final firstRefresh = controller.refresh();
      // Switch account before first response arrives
      current = (epoch: 2, authenticated: true, name: 'Sam');
      notifier.value = 2;

      completer.complete(
        const HomeKnowledgeQueryResult(
          availability: HomeDependencyAvailability.ready,
          epoch: 1,
          records: [
            HomeKnowledgeRecord(
              conceptId: 'stale_doc',
              conceptKind: 'look',
              domain: HomeTaskDomain.hair,
              title: 'Stale Account Look',
              summary: 'Should be rejected.',
              publicationState: HomeKnowledgePublicationState.published,
              mappingKind: HomeConceptMappingKind.exact,
              source: 'knowledge_catalog',
              claimScope: HomeKnowledgeClaimScope.generalEducation,
              evidenceRefs: ['Ref'],
              evidenceStanding: HomeKnowledgeEvidenceStanding.supported,
            ),
          ],
        ),
      );
      await firstRefresh;
      await Future<void>.delayed(Duration.zero);

      expect(
        controller.experience.insights.any((i) => i.title == 'Stale Account Look'),
        isFalse,
      );
      expect(controller.experience.customer.epoch, 2);
    });

    testWidgets('AdaptiveHomeKnowledgePort handles unavailable knowledge and retry in UI', (
      tester,
    ) async {
      final notifier = ValueNotifier<int>(1);
      addTearDown(notifier.dispose);
      final fakeRepo = _FakeKnowledgeRepository()..shouldThrow = true;
      final port = AdaptiveHomeKnowledgePort(
        currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
        knowledgeRepository: fakeRepo,
      );

      await tester.pumpWidget(
        MaterialApp(
          home: HomeFoundationScreen(
            repository: _FakeHomeRepo(),
            currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
            sessionChanges: notifier,
            navigate: (_, _) {},
            knowledgePort: port,
          ),
        ),
      );
      await tester.pumpAndSettle();

      for (var i = 0; i < 4; i++) {
        if (find.text('Fashion knowledge unavailable').evaluate().isNotEmpty) {
          break;
        }
        await tester.drag(find.byType(ListView), const Offset(0, -400));
        await tester.pumpAndSettle();
      }
      expect(find.text('Fashion knowledge unavailable'), findsOneWidget);
      expect(find.text('Retry'), findsOneWidget);

      fakeRepo
        ..shouldThrow = false
        ..looksToReturn = const KnowledgeLookList(
          items: [
            KnowledgeLook(
              code: 'classic_pompadour',
              title: 'Classic Pompadour',
              description: 'Clean swept volume.',
              reasons: ['Suits structured styling'],
              stylingTips: 'Use matte clay.',
              maintenance: 'Trim every 3 weeks.',
              bestFor: 'Formal and smart casual.',
            ),
          ],
          page: 1,
          pageSize: 4,
          total: 1,
        );

      await tester.tap(find.text('Retry'));
      await tester.pumpAndSettle();

      expect(find.text('Classic Pompadour'), findsOneWidget);
    });

    test('AdaptiveHomeKnowledgePort preserves unknown FFO metadata from KnowledgeLook API payload', () async {
      final fakeRepo = _FakeKnowledgeRepository()
        ..looksToReturn = const KnowledgeLookList(
          items: [
            KnowledgeLook(
              code: 'textured_crop',
              title: 'Textured Crop',
              description: 'Low-maintenance textured top.',
              reasons: ['Catalog styling note'],
              stylingTips: 'Matte paste.',
              maintenance: '4 weeks.',
              bestFor: 'Casual.',
            ),
          ],
          page: 1,
          pageSize: 4,
          total: 1,
        );
      final port = AdaptiveHomeKnowledgePort(
        currentCustomer: () => (epoch: 1, authenticated: true, name: 'Alex'),
        knowledgeRepository: fakeRepo,
      );

      final result = await port.fetchQualifiedKnowledge(
        customer: (epoch: 1, authenticated: true, name: 'Alex'),
        context: _signedInContext(),
      );

      expect(result.availability, HomeDependencyAvailability.ready);
      expect(result.records, hasLength(1));
      final rec = result.records.single;
      expect(rec.publicationState, HomeKnowledgePublicationState.unknown);
      expect(rec.mappingKind, HomeConceptMappingKind.unresolved);
      expect(rec.evidenceStanding, HomeKnowledgeEvidenceStanding.missingEvidence);
      expect(rec.evidenceRefs, isEmpty);
      expect(rec.mediaVerified, isFalse);
      expect(rec.isAuthorizedPublicCatalog, isTrue);
      expect(rec.claimScope, HomeKnowledgeClaimScope.generalEducation);

      const qualifier = HomeKnowledgeQualifier();
      final qualified = qualifier.qualify(rec, _signedInContext(styleType: 'Classic'));
      expect(qualified.disposition, HomeKnowledgeDisposition.eligibleGeneralEducation);
      expect(qualified.canDisplayGeneralEducation, isTrue);
      expect(qualified.canDisplayCustomerClaim, isFalse);
      expect(qualified.withheldReasons, contains('ffo_metadata_unknown_catalog_only'));
    });
  });
}
