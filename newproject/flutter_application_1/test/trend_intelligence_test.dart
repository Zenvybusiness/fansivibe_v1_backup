// ignore_for_file: inference_failure_on_collection_literal
import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_client.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_panel.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const String _baseUrl = 'https://api.test.local';

TrendIntelligenceClient _client(
  Future<http.Response> Function(http.Request request) handler,
) => TrendIntelligenceClient(
  client: MockClient(handler),
  baseUrl: _baseUrl,
  timeout: const Duration(seconds: 5),
);

Map<String, dynamic> _k14WireResponse({
  String contractVersion = 'k14.3.v1',
  String status = 'internal_evaluation',
  String? policyStatus = 'approved_production',
  double? trendStrength = 0.62,
  double? latestValue = 74.0,
  double? growthRatio = 0.18,
  String conceptClassification = 'exact',
  List<String> canonicalIds = const ['trend.relaxed_tailoring'],
  String lifecycleStage = 'rising',
  String freshnessStatus = 'fresh',
  String agreementStatus = 'corroborated',
  List<String> disagreements = const [],
  String sufficiency = 'sufficient',
  double confidence = 0.78,
  String relevanceStatus = 'relevant',
  String practicalFeasibility = 'feasible',
  String wardrobeCompatibility = 'compatible',
  String appearanceCompatibility = 'unavailable',
  List<String> provenanceClasses = const ['persisted'],
  bool customerEligible = true,
  bool releaseAuthorized = true,
  List<String> styleAdaptationNotes = const [
    'Pair relaxed tailoring with your existing neutral trousers.',
  ],
  List<String> unknownInformation = const [],
}) => {
  'contractVersion': contractVersion,
  'resultType': 'trend_evaluation',
  'status': status,
  'evaluationVersion': 'k14.2.v1',
  'policyStatus': policyStatus,
  'windowStart': '2026-11-01T00:00:00Z',
  'windowEnd': '2026-12-01T00:00:00Z',
  'evaluatedAt': '2026-12-01T12:00:00Z',
  'conceptResolution': {
    'rawTerm': 'relaxed tailoring',
    'classification': conceptClassification,
    'canonicalIds': canonicalIds,
  },
  'signalAssessments': [
    {
      'signalKind': 'search_interest',
      'unit': 'relative_index_0_100',
      'isRelative': true,
      'aggregationInterval': 'week',
      'geoScope': 'IN',
      'sources': ['google_trends_in'],
      'observationCount': 6,
      'presentCount': 5,
      'missingCount': 1,
      'explicitZeroCount': 0,
      'latestValue': latestValue,
      'latestObservedAt': '2026-11-30T00:00:00Z',
      'meanValue': 68.0,
      'growthRatio': growthRatio,
      'absoluteChange': 12.0,
      'growthStatus': 'rising',
      'windowMomentum': [
        {
          'windowName': '30d',
          'windowDays': 30,
          'observationCount': 6,
          'presentCount': 5,
          'direction': 'up',
          'growthRatio': growthRatio,
          'absoluteChange': 12.0,
          'reason': null,
        },
      ],
      'accelerationState': 'steady',
      'momentumDelta': null,
      'sustainedPeriods': 3,
      'persistenceRatio': 0.83,
      'isTemporarySpike': false,
      'isDeclining': false,
      'isDemandClaim': false,
      'nonImplicationNote':
          'Search interest reflects query volume, not verified consumer demand.',
    },
  ],
  'trendStrength': trendStrength,
  'lifecycle': {
    'stage': lifecycleStage,
    'd6Stage': 'rising',
    'isTemporarySpike': false,
    'sustainedPeriods': 3,
    'reasons': ['sustained multi-week interest'],
  },
  'freshness': {
    'status': freshnessStatus,
    'freshestAgeHours': 12.0,
    'oldestAgeHours': 600.0,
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
    'observedSeasons': ['autumn', 'winter'],
    'requestedSeason': 'winter',
  },
  'evidenceAgreement': {
    'coverageCount': 5,
    'distinctSources': 2,
    'independentUnderlyingSources': 2,
    'agreementStatus': agreementStatus,
    'disagreements': disagreements,
    'sufficiency': sufficiency,
    'confidence': confidence,
    'syntheticExcludedCount': 0,
  },
  'availabilityAndAdoption': {
    'marketAvailability': 'available',
    'observedAdoption': 'emerging',
    'demandSignalAvailable': false,
  },
  'personalRelevance': {
    'relevanceStatus': relevanceStatus,
    'practicalFeasibility': practicalFeasibility,
    'supportingReasons': ['Matches preferred relaxed aesthetic'],
    'hardExclusions': [],
    'practicalConstraints': [],
    'wardrobeCompatibility': wardrobeCompatibility,
    'appearanceCompatibility': appearanceCompatibility,
    'styleAdaptationNotes': styleAdaptationNotes,
    'missingInformation': [],
    'userModelConsumption': [
      {'field': 'preferred_aesthetics', 'usage': 'consumed'},
    ],
  },
  'repositoryStatuses': [
    {
      'sourceName': 'search_interest',
      'status': 'persisted',
      'observationCount': 5,
      'syntheticCount': 0,
      'detail': null,
    },
  ],
  'provenanceClasses': provenanceClasses,
  'personalContextSource': 'owner_profile',
  'eligibility': {
    'staticKnowledgeCustomerEligible': customerEligible,
    'dynamicObservationsPresent': true,
    'internalEvaluationComplete': true,
    'customerEligible': customerEligible,
    'releaseAuthorized': releaseAuthorized,
    'reasons': customerEligible && releaseAuthorized
        ? <String>[]
        : <String>['not_customer_eligible'],
  },
  'knowledgeRefs': [
    {'docId': 'rule-k14-trend-fundamentals', 'status': 'draft'},
  ],
  'unknownInformation': unknownInformation,
  'limitations': ['Direct consumer demand is not measured.'],
};

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
  });

  group('K14.4 Models & Client (A-M)', () {
    test('A & H. Serializes K14.3 request without ownerId/synthetic/policy/releaseAuthorized', () {
      const req = TrendEvaluationRequest(
        conceptQuery: '  relaxed tailoring  ',
        requestedGeography: 'IN',
        requestedSeason: 'winter',
        occasion: 'work',
        windowDays: 30,
        includePersonalRelevance: true,
        ephemeralPreferences: EphemeralTrendPreferences(
          preferredAesthetics: ['minimalist'],
          maxBudget: 5000,
          budgetCurrency: 'INR',
        ),
      );

      final ownerJson = req.toOwnerJson();
      expect(ownerJson['conceptQuery'], 'relaxed tailoring');
      expect(ownerJson['requestedGeography'], 'IN');
      expect(ownerJson.containsKey('ephemeralPreferences'), isFalse);
      expect(ownerJson.containsKey('ownerId'), isFalse);
      expect(ownerJson.containsKey('synthetic'), isFalse);
      expect(ownerJson.containsKey('policy'), isFalse);
      expect(ownerJson.containsKey('releaseAuthorized'), isFalse);

      final guestJson = req.toEphemeralJson();
      expect(guestJson['ephemeralPreferences'], isA<Map<String, dynamic>>());
      expect(guestJson.containsKey('ownerId'), isFalse);
    });

    test('B & C. Parses complete response and preserves null vs zero distinctly', () {
      final parsedNull = TrendEvaluationResult.fromJson(
        _k14WireResponse(trendStrength: null, latestValue: null, growthRatio: null),
      );
      expect(parsedNull.trendStrength, isNull);
      expect(parsedNull.signalAssessments.single.latestValue, isNull);
      expect(parsedNull.signalAssessments.single.growthRatio, isNull);

      final parsedZero = TrendEvaluationResult.fromJson(
        _k14WireResponse(trendStrength: 0.0, latestValue: 0.0, growthRatio: 0.0),
      );
      expect(parsedZero.trendStrength, 0.0);
      expect(parsedZero.signalAssessments.single.latestValue, 0.0);
      expect(parsedZero.signalAssessments.single.growthRatio, 0.0);
    });

    test('E. Unsupported contract version & malformed response fail safely', () async {
      final unsupportedClient = _client(
        (_) async => http.Response(
          jsonEncode(_k14WireResponse(contractVersion: 'k99.0.v1')),
          200,
        ),
      );
      final unsupported = await unsupportedClient.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      expect(
        unsupported.failure?.kind,
        TrendIntelligenceFailureKind.unsupportedContract,
      );

      final malformedClient = _client(
        (_) async => http.Response('not-valid-json', 200),
      );
      final malformed = await malformedClient.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      expect(
        malformed.failure?.kind,
        TrendIntelligenceFailureKind.invalidResponse,
      );
    });

    test('F & G. Selects owner endpoint when authenticated and ephemeral when guest', () async {
      final paths = <String>[];
      final authHeaders = <String?>[];
      final client = _client((req) async {
        paths.add(req.url.path);
        authHeaders.add(req.headers['Authorization']);
        return http.Response(jsonEncode(_k14WireResponse()), 200);
      });

      // Guest
      await client.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      expect(paths.last, TrendIntelligenceClient.guestPath);
      expect(authHeaders.last, isNull);

      // Authenticated
      await AuthSession.saveSession('token-owner-1');
      await client.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      expect(paths.last, TrendIntelligenceClient.ownerPath);
      expect(authHeaders.last, 'Bearer token-owner-1');
    });

    test('L & M. Handles 503 knowledge_unavailable, 429 rate limit, and network errors', () async {
      final client503 = _client(
        (_) async => http.Response(
          jsonEncode(
            _k14WireResponse(
              status: 'knowledge_unavailable',
              customerEligible: false,
              releaseAuthorized: false,
            ),
          ),
          503,
        ),
      );
      final r503 = await client503.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      expect(r503.failure?.kind, TrendIntelligenceFailureKind.knowledgeUnavailable);

      final client429 = _client((_) async => http.Response('rate limited', 429));
      final r429 = await client429.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      expect(r429.failure?.kind, TrendIntelligenceFailureKind.rateLimited);
      expect(r429.failure?.canRetry, isTrue);

      final clientNet = _client((_) async => throw Exception('socket down'));
      final rNet = await clientNet.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      expect(rNet.failure?.kind, TrendIntelligenceFailureKind.network);
      expect(rNet.failure?.canRetry, isTrue);
    });

    test('I, J, K. Auth change clears state/cache, stale response rejected, duplicates prevented', () async {
      await AuthSession.saveSession('user-a');
      final completer = Completer<http.Response>();
      var calls = 0;
      final service = TrendIntelligenceService(
        client: _client((_) {
          calls++;
          return completer.future;
        }),
      );

      final f1 = service.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      // Duplicate while busy -> ignored
      final f2 = service.evaluate(
        const TrendEvaluationRequest(conceptQuery: 'relaxed tailoring'),
      );
      await Future<void>.delayed(Duration.zero);
      expect(calls, 1);
      expect(service.busy, isTrue);

      // Auth change while request in flight -> state cleared & in-flight stale response rejected
      await AuthSession.saveSession('user-b');
      expect(service.busy, isFalse);
      expect(service.result, isNull);

      completer.complete(http.Response(jsonEncode(_k14WireResponse()), 200));
      await Future.wait([f1, f2]);
      expect(service.result, isNull);

      service.dispose();
    });
  });

  group('K14.4 Presentation Gate, UX States & Responsiveness (D, N-R, W, X, Z)', () {
    testWidgets('N, O, P. customerEligible=false, releaseAuthorized=false, synthetic/provisional blocked', (tester) async {
      for (final scenario in [
        _k14WireResponse(customerEligible: false, releaseAuthorized: true),
        _k14WireResponse(customerEligible: true, releaseAuthorized: false),
        _k14WireResponse(
          customerEligible: true,
          releaseAuthorized: true,
          policyStatus: 'provisional_internal',
        ),
        _k14WireResponse(
          customerEligible: true,
          releaseAuthorized: true,
          provenanceClasses: ['synthetic'],
        ),
      ]) {
        final service = TrendIntelligenceService(
          client: _client((_) async => http.Response(jsonEncode(scenario), 200)),
        );
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: TrendIntelligencePanel(
                  service: service,
                  request: const TrendEvaluationRequest(
                    conceptQuery: 'relaxed tailoring',
                  ),
                ),
              ),
            ),
          ),
        );
        await tester.tap(find.text('Explore trend intelligence'));
        await tester.pumpAndSettle();

        expect(find.text("What's Trending"), findsNothing);
        expect(
          find.textContaining('not currently eligible').evaluate().isNotEmpty ||
              find.textContaining('not yet authorized').evaluate().isNotEmpty,
          isTrue,
        );
        service.dispose();
      }
    });

    testWidgets('Q. Isolated fixture rendering works only with allowInternalPreview=true', (tester) async {
      final service = TrendIntelligenceService(
        client: _client(
          (_) async => http.Response(
            jsonEncode(
              _k14WireResponse(
                customerEligible: false,
                releaseAuthorized: false,
                policyStatus: 'provisional_internal',
              ),
            ),
            200,
          ),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: TrendIntelligencePanel(
                service: service,
                request: const TrendEvaluationRequest(
                  conceptQuery: 'relaxed tailoring',
                ),
                allowInternalPreview: true,
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Explore trend intelligence'));
      await tester.pumpAndSettle();

      expect(find.textContaining('Internal fixture preview'), findsOneWidget);
      expect(find.text("What's Trending"), findsOneWidget);
      service.dispose();
    });

    testWidgets('D, W, X, Z. Renders distinct sections, honest unavailable/deferred states, and fits narrow/wide web viewports', (tester) async {
      final service = TrendIntelligenceService(
        client: _client(
          (_) async => http.Response(
            jsonEncode(
              _k14WireResponse(
                lifecycleStage: 'insufficient_evidence',
                freshnessStatus: 'stale',
                agreementStatus: 'conflicting',
                disagreements: ['Search up while editorial flat'],
                relevanceStatus: 'unknown',
                appearanceCompatibility: 'deferred',
              ),
            ),
            200,
          ),
        ),
      );

      for (final size in [const Size(360, 800), const Size(1200, 900)]) {
        await tester.binding.setSurfaceSize(size);
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: TrendIntelligencePanel(
                  service: service,
                  request: const TrendEvaluationRequest(
                    conceptQuery: 'relaxed tailoring',
                  ),
                ),
              ),
            ),
          ),
        );
        if (!service.hasStarted) {
          await tester.tap(find.text('Explore trend intelligence'));
          await tester.pumpAndSettle();
        }
        expect(find.text("What's Trending"), findsOneWidget);
        expect(find.text('Personal Relevance & Practicality'), findsOneWidget);
        expect(find.textContaining('Appearance: Deferred'), findsOneWidget);
        expect(find.textContaining('Observed evidence is stale'), findsOneWidget);
        expect(find.textContaining('Conflicting evidence'), findsOneWidget);
        expect(tester.takeException(), isNull);
      }

      await tester.binding.setSurfaceSize(null);
      service.dispose();
    });

    test('R. Default production appRoutes and HomeScreen keep feature dormant', () {
      expect(appRoutes, isNotEmpty);
      const home = HomeScreen();
      expect(home.trendingRepository, isNull);
      expect(home.trendIntelligenceServiceFactory, isNull);
    });

    test('K14.4R. Fail-closed gate blocks injected_fixture, missing/unknown policyStatus, and invalid_request', () {
      final scenarios = [
        _k14WireResponse(
          customerEligible: true,
          releaseAuthorized: true,
          provenanceClasses: ['injected_fixture'],
        ),
        _k14WireResponse(
          customerEligible: true,
          releaseAuthorized: true,
          policyStatus: null,
        ),
        _k14WireResponse(
          customerEligible: true,
          releaseAuthorized: true,
          policyStatus: 'unknown',
        ),
        _k14WireResponse(
          customerEligible: true,
          releaseAuthorized: true,
          status: 'invalid_request',
        ),
      ];
      for (final raw in scenarios) {
        final parsed = TrendEvaluationResult.fromJson(raw);
        expect(parsed.isCustomerPresentable, isFalse);
      }
    });

    test('K14.4R. Service does not serve stale or expired cached evaluations and invalidates in-flight on empty query', () async {
      var now = DateTime.utc(2026, 12, 8, 10, 0);
      var calls = 0;
      final service = TrendIntelligenceService(
        clock: () => now,
        maxCacheAge: const Duration(minutes: 15),
        client: _client((_) async {
          calls++;
          return http.Response(
            jsonEncode(_k14WireResponse(freshnessStatus: calls == 1 ? 'fresh' : 'stale')),
            200,
          );
        }),
      );

      const req = TrendEvaluationRequest(conceptQuery: 'relaxed tailoring');
      await service.evaluate(req);
      expect(calls, 1);

      // Fresh within TTL -> cache hit
      now = now.add(const Duration(minutes: 5));
      await service.evaluate(req);
      expect(calls, 1);

      // Expired past maxCacheAge -> re-fetches
      now = now.add(const Duration(minutes: 20));
      await service.evaluate(req);
      expect(calls, 2);

      // Second response had freshnessStatus == 'stale' -> must NOT be cached
      await service.evaluate(req);
      expect(calls, 3);

      service.dispose();

      // Empty query while busy cancels prior in-flight response
      final slow = Completer<http.Response>();
      final service2 = TrendIntelligenceService(
        client: _client((_) => slow.future),
      );
      final f1 = service2.evaluate(req);
      await service2.evaluate(const TrendEvaluationRequest(conceptQuery: '   '));
      expect(service2.busy, isFalse);
      expect(service2.failure?.kind, TrendIntelligenceFailureKind.invalidRequest);
      slow.complete(http.Response(jsonEncode(_k14WireResponse()), 200));
      await f1;
      expect(service2.result, isNull);
      expect(service2.failure?.kind, TrendIntelligenceFailureKind.invalidRequest);
      service2.dispose();
    });
  });
}
