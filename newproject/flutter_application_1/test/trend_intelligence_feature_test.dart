// ignore_for_file: inference_failure_on_collection_literal
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_repository.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/trending/data/trending_models.dart';
import 'package:fansivibe/features/trending/data/trending_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_client.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_client.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_panel.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const String _uuid1 = '78ff3686-c950-4cd6-84c3-7e18d6634dfa';
const String _uuid2 = '4412f646-56a9-4afa-8717-b330da03b3d0';

Map<String, dynamic> _k14AuthorizedResponse(String concept) => {
  'contractVersion': 'k14.3.v1',
  'resultType': 'trend_evaluation',
  'status': 'internal_evaluation',
  'evaluationVersion': 'k14.2.v1',
  'policyStatus': 'approved_production',
  'conceptResolution': {
    'rawTerm': concept,
    'classification': 'exact',
    'canonicalIds': ['trend.$concept'],
  },
  'signalAssessments': [],
  'trendStrength': 0.72,
  'lifecycle': {
    'stage': 'rising',
    'd6Stage': 'rising',
    'isTemporarySpike': false,
    'sustainedPeriods': 3,
    'reasons': ['consistent upward signal'],
  },
  'freshness': {
    'status': 'fresh',
    'freshestAgeHours': 8.0,
    'oldestAgeHours': 240.0,
    'referenceTimeSource': 'source_timestamp',
    'futureDatedExcluded': 0,
    'retrievalTimeIgnored': true,
  },
  'geographicApplicability': {
    'observedGeographies': ['IN'],
    'requestedGeography': 'IN',
    'status': 'applicable',
    'isRegionalOnly': true,
    'note': 'Observed in IN.',
  },
  'seasonalApplicability': {
    'status': 'applicable',
    'observedSeasons': ['winter'],
    'requestedSeason': 'winter',
  },
  'evidenceAgreement': {
    'coverageCount': 4,
    'distinctSources': 2,
    'independentUnderlyingSources': 2,
    'agreementStatus': 'corroborated',
    'disagreements': [],
    'sufficiency': 'sufficient',
    'confidence': 0.8,
    'syntheticExcludedCount': 0,
  },
  'availabilityAndAdoption': {
    'marketAvailability': 'available',
    'observedAdoption': 'emerging',
    'demandSignalAvailable': false,
  },
  'personalRelevance': {
    'relevanceStatus': 'relevant',
    'practicalFeasibility': 'feasible',
    'supportingReasons': ['Aligns with your style preferences'],
    'hardExclusions': [],
    'practicalConstraints': [],
    'wardrobeCompatibility': 'compatible',
    'appearanceCompatibility': 'unavailable',
    'styleAdaptationNotes': ['Style with neutral layers.'],
    'missingInformation': [],
    'userModelConsumption': [],
  },
  'repositoryStatuses': [],
  'provenanceClasses': ['persisted'],
  'personalContextSource': 'owner_profile',
  'eligibility': {
    'staticKnowledgeCustomerEligible': true,
    'dynamicObservationsPresent': true,
    'internalEvaluationComplete': true,
    'customerEligible': true,
    'releaseAuthorized': true,
    'reasons': <String>[],
  },
  'knowledgeRefs': [],
  'unknownInformation': [],
  'limitations': ['Direct consumer demand is not measured.'],
};

Map<String, dynamic> _k13Response() {
  Map<String, dynamic> dim(String statement) => {
    'status': 'supported',
    'findings': [
      {
        'subject': 'occasion_and_context_fundamentals',
        'status': 'supported',
        'statement': statement,
        'conditions': <String>[],
        'limitations': <String>[],
        'claim_refs': <String>[],
        'evidence_refs': <String>[],
      },
    ],
    'conditions': <String>[],
    'limitations': <String>[],
    'claim_refs': <String>[],
    'evidence_refs': <String>[],
  };
  return {
    'result_type': kOccasionGuidanceResultType,
    'contract_version': kOccasionGuidanceContractVersion,
    'evaluation_version': kOccasionGuidanceEvaluationVersion,
    'evaluation_purpose': 'complete_outfit_evaluation',
    'overall_status': 'supported',
    'summary': 'Fits the occasion well.',
    'subject_findings': {
      'occasion_and_context_fundamentals': dim('Appropriate for work.'),
    },
    'practical_conflicts': <String>[],
    'adaptations': <String>[],
    'alternatives': <Map<String, dynamic>>[],
    'clarification_questions': <Map<String, dynamic>>[],
    'limitations': <String>[],
    'claim_refs': <String>[],
    'evidence_refs': <String>[],
  };
}

class _FakeTrendingRepo implements TrendingRepository {
  @override
  Future<TrendingFeedResult> getTrendingFeed({String? region, int? limit}) async {
    return TrendingFeedResult.page(
      TrendingFeed(
        region: 'IN',
        generatedAt: '2026-12-01T00:00:00Z',
        isStale: false,
        items: [
          const TrendingItem(
            trendId: 'trend-relaxed-tailoring',
            displayName: 'Relaxed Tailoring',
            category: 'outerwear',
            region: 'IN',
            velocity: 0.5,
            confidence: 0.8,
            freshnessHours: 4.0,
            supportingSignals: 2,
            sources: ['google_trends_in'],
            provenance: [],
            matchedProducts: [],
          ),
        ],
      ),
    );
  }

  @override
  Future<TrendingDetailResult> getTrendDetail({required String trendId}) async {
    return const TrendingDetailResult.notFound();
  }
}

class _FakeOutfitRepo extends OutfitBuilderRepositoryImpl {}

class _FakeWardrobeRepo extends WardrobeRepositoryImpl {
  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async =>
      const WardrobeItemData(
        id: _uuid1,
        name: 'Relaxed Wool Blazer',
        category: 'Outerwear',
        color: 'Charcoal',
        material: 'Wool',
        fit: 'Relaxed',
      );
}

TrendIntelligenceService _fakeTrendService({List<String>? requestLog}) {
  return TrendIntelligenceService(
    client: TrendIntelligenceClient(
      baseUrl: 'https://api.test.local',
      client: MockClient((req) async {
        final decoded = jsonDecode(req.body) as Map<String, dynamic>;
        requestLog?.add(decoded['conceptQuery'] as String);
        return http.Response(
          jsonEncode(
            _k14AuthorizedResponse(decoded['conceptQuery'] as String),
          ),
          200,
        );
      }),
    ),
  );
}

OccasionGuidanceService _fakeOccasionService() {
  return OccasionGuidanceService(
    client: OccasionGuidanceClient(
      baseUrl: 'https://api.test.local',
      client: MockClient(
        (_) async => http.Response(jsonEncode(_k13Response()), 200),
      ),
    ),
  );
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
    await AuthSession.saveSession('test-owner-token');
  });

  group('K14.4 Surface Integrations (S, T, U, V, Y)', () {
    test('S. Home production defaults keep TrendingRepository uninjected', () {
      const home = HomeScreen();
      expect(home.trendingRepository, isNull);
      expect(home.trendIntelligenceServiceFactory, isNull);
      final fakeRepo = _FakeTrendingRepo();
      expect(fakeRepo, isNotNull);
    });

    testWidgets('T. Discovery TrendingCandidateCard opens TrendIntelligencePanel when injected', (tester) async {
      final requests = <String>[];
      final service = _fakeTrendService(requestLog: requests);

      const item = DiscoveryTrendItem(
        concept: 'relaxed tailoring',
        canonicalName: 'Relaxed Tailoring',
        category: 'outerwear',
        catalogActivityStatus: 'rising',
        observationCount: 10,
        distinctProducts: 5,
        distinctSources: 2,
        firstObservedAt: '2026-11-01T00:00:00Z',
        lastObservedAt: '2026-12-01T00:00:00Z',
        confidence: 0.8,
        fixtureDerived: false,
        publishable: true,
        explanation: DiscoveryTrendItemExplanation(
          summary: 'Observed in catalog.',
          evidenceType: 'catalog_activity',
          demandSignalAvailable: false,
        ),
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: SizedBox(
                width: 220,
                child: Builder(
                  builder: (context) => TrendingCandidateCard(
                    item: item,
                    onExploreTrend: () {
                      showModalBottomSheet<void>(
                        context: context,
                        builder: (_) => SingleChildScrollView(
                          child: Padding(
                            padding: const EdgeInsets.all(16),
                            child: TrendIntelligencePanel(
                              service: service,
                              request: const TrendEvaluationRequest(
                                conceptQuery: 'Relaxed Tailoring',
                              ),
                            ),
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
            ),
          ),
        ),
      );

      // No automatic request on build
      expect(requests, isEmpty);

      await tester.tap(find.text('Explore trend'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Explore trend intelligence'));
      await tester.pumpAndSettle();

      expect(requests, ['Relaxed Tailoring']);
      expect(find.text("What's Trending"), findsOneWidget);
      service.dispose();
    });

    testWidgets('U & Y. AI Stylist preserves recommendations and coexists with K13 OccasionGuidancePanel', (tester) async {
      final trendRequests = <String>[];
      const rec = OutfitRecommendation(
        title: 'Minimalist Work Look',
        matchScore: 90,
        reasons: ['Clean silhouette'],
        snapshot: {},
        components: [
          OutfitComponent(
            id: _uuid2,
            name: 'Relaxed Wool Blazer',
            category: 'Outerwear',
            color: 'Charcoal',
            reason: 'Structured',
          ),
        ],
        colorHarmony: 'Neutral monochrome',
        bodyFit: 'Relaxed',
        occasionMatch: 'Work',
        styleScoreImpact: '+2',
        improvementSuggestion: 'Add watch',
        selectedOccasion: 'Work',
        selectedMood: 'Minimalist',
        selectedColorPalette: 'Neutrals',
      );

      await tester.pumpWidget(
        MaterialApp(
          home: OutfitRecommendationScreen(
            recommendation: rec,
            request: const OutfitGenerateRequest(
              occasion: 'Work',
              mood: 'Minimalist',
              fit: 'Relaxed',
              colorPalette: 'Neutrals',
            ),
            outfitRepository: _FakeOutfitRepo(),
            wardrobeRepository: _FakeWardrobeRepo(),
            occasionGuidanceServiceFactory: _fakeOccasionService,
            trendIntelligenceServiceFactory: () =>
                _fakeTrendService(requestLog: trendRequests),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Existing recommendation preserved
      expect(find.text('Your outfit'), findsOneWidget);
      expect(find.text('Relaxed Wool Blazer'), findsWidgets);
      // Both K13 and K14 panels present and user-triggered
      expect(find.text('Occasion Guidance'), findsOneWidget);
      expect(find.text('Trend Intelligence'), findsOneWidget);
      expect(trendRequests, isEmpty);

      await tester.ensureVisible(find.text('Explore trend intelligence'));
      await tester.tap(find.text('Explore trend intelligence'));
      await tester.pumpAndSettle();

      expect(trendRequests, ['Minimalist']);
      expect(find.text("What's Trending"), findsOneWidget);
    });

    testWidgets('V & Y. Wardrobe Item Details preserves functionality and coexists with K13 OccasionGuidancePanel', (tester) async {
      final trendRequests = <String>[];

      await tester.pumpWidget(
        MaterialApp(
          home: WardrobeItemDetailsScreen(
            itemId: _uuid1,
            item: const WardrobeItemData(
              id: _uuid1,
              name: 'Relaxed Wool Blazer',
              category: 'Outerwear',
              color: 'Charcoal',
              material: 'Wool',
              fit: 'Relaxed',
            ),
            repository: _FakeWardrobeRepo(),
            occasionGuidanceServiceFactory: _fakeOccasionService,
            trendIntelligenceServiceFactory: () =>
                _fakeTrendService(requestLog: trendRequests),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Relaxed Wool Blazer'), findsWidgets);
      expect(find.text('Occasion Guidance'), findsOneWidget);
      expect(find.text('Trend Intelligence'), findsOneWidget);
      expect(trendRequests, isEmpty);

      await tester.ensureVisible(find.text('Explore trend intelligence'));
      await tester.tap(find.text('Explore trend intelligence'));
      await tester.pumpAndSettle();

      expect(trendRequests, ['Relaxed Wool Blazer']);
      expect(find.text("What's Trending"), findsOneWidget);
    });
  });
}
