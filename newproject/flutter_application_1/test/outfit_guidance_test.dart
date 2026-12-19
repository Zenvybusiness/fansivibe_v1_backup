import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discovery_edit.dart';
import 'package:fansivibe/features/discover/presentation/widgets/existing_user_for_you_widgets.dart';
import 'package:fansivibe/features/home/data/today_look_models.dart';
import 'package:fansivibe/features/home/data/today_look_repository.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_repository.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_client.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_panel.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const String _uuid1 = '78ff3686-c950-4cd6-84c3-7e18d6634dfa';
const String _uuid2 = '4412f646-56a9-4afa-8717-b330da03b3d0';
const String _uuid3 = '9d8f2c1a-3b4e-4f5a-8c6d-7e8f9a0b1c2d';

Map<String, dynamic> _k11Response({
  String overallStatus = 'supported',
  String summary = 'Navy shirt and charcoal trousers coordinate well.',
  String contractVersion = kOutfitGuidanceContractVersion,
  String resultType = kOutfitGuidanceResultType,
  List<Map<String, dynamic>> sourceAndOwnership = const [],
  List<Map<String, dynamic>> visualFindings = const [
    {
      'subject': 'outfit_color_coordination',
      'status': 'supported',
      'statement': 'Navy and charcoal form a balanced low-contrast pairing.',
      'claim_refs': [
        {'claim_id': 'claim-k11-internal-001'},
      ],
      'evidence_refs': [
        {'doc_id': 'rule-k11-outfit-color-coordination'},
      ],
    },
  ],
  List<Map<String, dynamic>> personalizationFindings = const [],
  List<String> missingRequiredRoles = const [],
  List<String> optionalAdditions = const [],
  List<String> conflicts = const [],
  List<String> blocked = const [],
  List<Map<String, dynamic>> alternatives = const [],
  List<Map<String, dynamic>> questions = const [],
  List<String> limitations = const [],
  Map<String, dynamic> transformation = const {},
  Map<String, dynamic> retrieval = const {'complete': true, 'bounded': true},
}) {
  return {
    'contract_version': contractVersion,
    'evaluation_version': kOutfitGuidanceEvaluationVersion,
    'result_type': resultType,
    'customer_eligible': false,
    'authorization': 'synthetic_internal',
    'overall_status': overallStatus,
    'summary': summary,
    'dimensions': {
      'outfit_fundamentals_composition': {'status': overallStatus},
    },
    'source_and_ownership': sourceAndOwnership,
    'visual_coordination_findings': visualFindings,
    'personalization_findings': personalizationFindings,
    'missing_required_roles': missingRequiredRoles,
    'optional_additions': optionalAdditions,
    'conflicts': conflicts,
    'blocked': blocked,
    'alternatives': alternatives,
    'clarification_questions': questions,
    'limitations': limitations,
    'transformation': transformation,
    'knowledge_eligibility': {
      'synthetic_internal': true,
      'customer_eligible': false,
    },
    'learning_boundary': {'temporary_only': true, 'persisted': false},
    'candidate_retrieval_completeness': retrieval,
    'future_optional_field': 'ignored_safely',
  };
}

Map<String, dynamic> _todayLookWire() => {
  'title': 'Evening Polish',
  'occasion': 'date',
  'description': 'Clean lines for an evening out.',
  'matchScore': 91,
  'styleScore': 91,
  'components': [
    {
      'id': _uuid1,
      'name': 'Charcoal Blazer',
      'category': 'outerwear',
      'color': 'Charcoal',
      'material': 'Wool',
    },
    {
      'id': _uuid2,
      'name': 'Off-White Crewneck',
      'category': 'tops',
      'color': 'Off-White',
      'material': 'Cotton',
    },
  ],
  'reasons': ['Grounded in owned wardrobe staples'],
  'wardrobeContext': {'totalItems': 12, 'matchingItems': 2},
  'alternatives': <Map<String, dynamic>>[],
  'selectedItemIds': [_uuid1, _uuid2],
};

class _FakeTodayLookRepository implements TodayLookRepository {
  @override
  Future<TodayLookResult> getTodayLook({
    String? city,
    double? latitude,
    double? longitude,
  }) async => TodayLookResult.available(TodayLook.fromJson(_todayLookWire()));

  @override
  Future<TodayLookResult> regenerateTodayLook({
    String? seed,
    String? city,
    double? latitude,
    double? longitude,
  }) async => TodayLookResult.available(TodayLook.fromJson(_todayLookWire()));

  @override
  Future<SavedTodayLook?> saveTodayLook({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async => null;
}

class _FakeWardrobeRepository implements WardrobeRepository {
  _FakeWardrobeRepository([this.item]);
  final WardrobeItemData? item;

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async => item == null ? const [] : [item!];

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async => item;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeOutfitBuilderRepository implements OutfitBuilderRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeSavedLooksRepository implements SavedLooksRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeDiscoverRepository implements DiscoverRepository {
  _FakeDiscoverRepository({this.completeLooks});
  final CompleteLooksDiscoveryResult? completeLooks;

  @override
  Future<ForYouDiscoveryResult> getForYouRecommendations({
    int page = 1,
    int pageSize = 20,
    String? q,
    List<String>? categories,
    List<String>? excludeCategories,
    List<String>? brands,
    List<String>? excludeBrands,
    double? minPrice,
    double? maxPrice,
    String? currency,
    List<String>? colors,
    List<String>? materials,
    List<String>? fits,
    List<String>? silhouettes,
    bool? inStockOnly,
    bool includeSynthetic = true,
    bool isGuest = false,
  }) async => ForYouDiscoveryResult.success(
    ForYouDiscoveryResponse.fromJson(const <String, dynamic>{
      'items': <Map<String, dynamic>>[
        <String, dynamic>{
          'id': _uuid3,
          'title': 'Navy Oxford Shirt',
          'brand': 'Atelier',
          'category': 'tops',
          'price': 1999,
          'currency': 'INR',
          'imageUrl': '',
          'matchScore': 0.9,
          'isSyntheticFixture': true,
        },
      ],
      'totalCount': 1,
      'page': 1,
      'pageSize': 20,
      'totalPages': 1,
      'hasNext': false,
      'hasPrev': false,
      'isPersonalized': false,
      'appliedContext': <String, dynamic>{},
    }),
  );

  @override
  Future<CompleteLooksDiscoveryResult> getCompleteLooks({
    int limit = 10,
    double? maxBudget,
    String? targetOccasion,
    String? targetAesthetic,
    String? anchorProductId,
    String? anchorWardrobeItemId,
    bool allowWardrobe = true,
    bool includeSynthetic = true,
  }) async =>
      completeLooks ??
      const CompleteLooksDiscoveryResult.success(
        CompleteLooksDiscoveryResponse(
          looks: [],
          totalLooks: 0,
          isWardrobeAware: false,
          containsSyntheticFixtures: false,
        ),
      );

  @override
  Future<DiscoveryTrendingResult> getTrending({
    DateTime? windowStart,
    DateTime? windowEnd,
    int limit = 20,
    String? category,
  }) async => DiscoveryTrendingResult.success(
    DiscoveryTrendingResponse.fromJson(const <String, dynamic>{
      'items': <Map<String, dynamic>>[],
      'windowStart': '2026-12-01T00:00:00Z',
      'windowEnd': '2026-12-07T00:00:00Z',
      'generatedAt': '2026-12-07T00:00:00Z',
      'observationCount': 0,
      'catalogActivityStatus': 'none',
      'demandTrendStatus': 'none',
      'confidenceInterpretation': 'low',
      'sourceCoverage': 'none',
    }),
  );

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  setUp(() async {
    TestWidgetsFlutterBinding.ensureInitialized();
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });

  tearDown(() {
    AuthSession.resetForTest();
  });

  group('K11.4 models and serialization', () {
    test(
      'serializes zero budget, null ownership, null price, and references',
      () {
        final request = OutfitGuidanceRequest(
          sourceContext: 'discovery',
          featureContext: 'complete_look',
          currentItems: const [
            OutfitItemInput(
              name: 'Ivory Kurta',
              category: 'top',
              owned: null,
              available: null,
              price: null,
              source: 'illustrative',
            ),
            OutfitItemInput(
              itemId: 'cat-1',
              name: 'Free Gift Belt',
              category: 'accessory',
              owned: false,
              available: false,
              price: 0.0,
              currency: 'INR',
              source: 'catalog',
            ),
          ],
          references: const [
            OutfitRecordReference(kind: 'wardrobe', id: _uuid1),
          ],
          maxBudget: 0.0,
          budgetCurrency: 'INR',
          pinnedItemIds: const [_uuid1],
        );

        final json = request.toJson();
        expect(json['contract_version'], kOutfitGuidanceContractVersion);
        expect(json['operation'], 'evaluate');
        expect(json['max_budget'], 0.0);
        expect(json['budget_currency'], 'INR');
        expect(json['pinned_item_ids'], [_uuid1]);
        expect(json['references'], [
          {'kind': 'wardrobe', 'id': _uuid1},
        ]);

        final items = json['current_items'] as List;
        final first = items[0] as Map<String, dynamic>;
        expect(first.containsKey('owned'), isFalse);
        expect(first.containsKey('available'), isFalse);
        expect(first.containsKey('price'), isFalse);
        expect(first['source'], 'illustrative');

        final second = items[1] as Map<String, dynamic>;
        expect(second['owned'], isFalse);
        expect(second['available'], isFalse);
        expect(second['price'], 0.0);
      },
    );

    test(
      'parses ownership distinctions and fails closed on unknown contract',
      () {
        final result = OutfitGuidanceResult.fromJson(
          _k11Response(
            sourceAndOwnership: const [
              {
                'item_id': 'w1',
                'name': 'Shirt',
                'ownership_state': 'verified_owned',
                'owned': true,
              },
              {
                'item_id': 'g1',
                'name': 'Chinos',
                'ownership_state': 'self_reported_owned',
                'owned': true,
              },
              {'name': 'Draft Loafers', 'ownership_state': 'illustrative'},
              {
                'item_id': 'c1',
                'name': 'Watch',
                'ownership_state': 'catalog',
                'owned': false,
                'price': 0,
                'currency': 'INR',
              },
              {
                'item_id': 'u1',
                'name': 'Jacket',
                'ownership_state': 'unowned',
                'owned': false,
              },
              {'name': 'Unknown Piece', 'ownership_state': 'unknown'},
            ],
          ),
        );

        expect(result.sourceAndOwnership.map((e) => e.ownershipState), [
          OutfitOwnershipState.verifiedOwned,
          OutfitOwnershipState.selfReportedOwned,
          OutfitOwnershipState.illustrative,
          OutfitOwnershipState.catalog,
          OutfitOwnershipState.unowned,
          OutfitOwnershipState.unknown,
        ]);
        expect(result.sourceAndOwnership[3].price, 0.0);
        expect(result.sourceAndOwnership[2].price, isNull);

        expect(
          () => OutfitGuidanceResult.fromJson(
            _k11Response(contractVersion: 'k99.0'),
          ),
          throwsFormatException,
        );
        expect(
          () => OutfitGuidanceResult.fromJson(
            _k11Response(overallStatus: 'mystery'),
          ),
          throwsFormatException,
        );

        final txResult = OutfitGuidanceResult.fromJson(
          _k11Response(
            overallStatus: 'supported_with_conditions',
            transformation: const {
              'added': <Map<String, dynamic>>[],
              'removed': <Map<String, dynamic>>[],
              'replaced': <Map<String, dynamic>>[],
              'preserved': <Map<String, dynamic>>[],
              'protected_preserved_item_ids': [_uuid1],
              'unresolved_requirements': <String>[],
            },
          ),
        );
        expect(
          txResult.overallStatus,
          OutfitGuidanceStatus.supportedWithConditions,
        );
        expect(txResult.parsedTransformation?.protectedItemIds, [_uuid1]);
        expect(txResult.parsedTransformation?.applied, isTrue);

        final replacedResult = OutfitGuidanceResult.fromJson(
          _k11Response(
            overallStatus: 'supported',
            transformation: const {
              'applied': true,
              'replaced': [
                {
                  'removed_item_id': 'shoe-old',
                  'replacement_item_id': 'shoe-new',
                  'removed': {'item_id': 'shoe-old', 'name': 'Old Sneakers'},
                  'added': {'item_id': 'shoe-new', 'name': 'Brown Loafers'},
                },
              ],
            },
          ),
        );
        expect(replacedResult.parsedTransformation?.replacedLabels, [
          'Old Sneakers → Brown Loafers',
        ]);
      },
    );
  });

  group('K11.4 transport and service', () {
    test(
      'guest uses ephemeral endpoint without auth; owner uses owner endpoint with token',
      () async {
        final paths = <String>[];
        final authHeaders = <String?>[];
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            paths.add(req.url.path);
            authHeaders.add(req.headers['Authorization']);
            return http.Response(jsonEncode(_k11Response()), 200);
          }),
        );

        await client.evaluate(const OutfitGuidanceRequest());
        LocalStorage.authToken = 'tok-123';
        await client.evaluate(const OutfitGuidanceRequest());

        expect(paths, [
          '/v1/analysis/outfit/guidance/v1/ephemeral',
          '/v1/analysis/outfit/guidance/v1',
        ]);
        expect(authHeaders, [null, 'Bearer tok-123']);
      },
    );

    test(
      'maps 503 knowledge_unavailable, 404, 422, and network errors',
      () async {
        var code = 503;
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            if (code == -1) throw Exception('offline');
            if (code == 503) {
              return http.Response(
                jsonEncode(
                  _k11Response(overallStatus: 'knowledge_unavailable'),
                ),
                503,
              );
            }
            return http.Response('{}', code);
          }),
        );

        final unavailable = await client.evaluate(
          const OutfitGuidanceRequest(),
        );
        expect(
          unavailable.result?.overallStatus,
          OutfitGuidanceStatus.knowledgeUnavailable,
        );

        code = 404;
        final notFound = await client.evaluate(const OutfitGuidanceRequest());
        expect(
          notFound.failure?.kind,
          OutfitGuidanceFailureKind.referenceNotFound,
        );

        code = 422;
        final validation = await client.evaluate(const OutfitGuidanceRequest());
        expect(
          validation.failure?.kind,
          OutfitGuidanceFailureKind.validationError,
        );

        code = -1;
        final network = await client.evaluate(const OutfitGuidanceRequest());
        expect(network.failure?.kind, OutfitGuidanceFailureKind.network);
      },
    );

    test(
      'stateless answer, temporary correction, alternative, and stale async rejection',
      () async {
        final operations = <String>[];
        final completer = Completer<http.Response>();
        var callCount = 0;

        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            callCount++;
            final body = jsonDecode(req.body) as Map<String, dynamic>;
            operations.add(body['operation'] as String);
            if (callCount == 1) {
              return completer.future;
            }
            return http.Response(
              jsonEncode(
                _k11Response(
                  questions: const [
                    {
                      'question_id': 'q-dir',
                      'prompt': 'Which direction?',
                      'reason': 'Clarifies styling goal',
                      'kind': 'choice',
                      'options': ['more-formal', 'more-relaxed'],
                    },
                  ],
                  transformation: const {
                    'applied': true,
                    'added': [
                      {
                        'item_id': 'loafer-1',
                        'name': 'Brown Loafers',
                        'owned': true,
                      },
                    ],
                    'removed': <Map<String, dynamic>>[],
                    'replaced': <Map<String, dynamic>>[],
                    'preserved': [
                      {
                        'item_id': 'shirt-1',
                        'name': 'Navy Shirt',
                        'owned': true,
                      },
                    ],
                  },
                ),
              ),
              200,
            );
          }),
        );

        final service = OutfitGuidanceService(client: client);
        const req1 = OutfitGuidanceRequest(sourceContext: 'today');
        const req2 = OutfitGuidanceRequest(sourceContext: 'discovery');

        final first = service.evaluate(req1);
        final second = service.evaluate(req2);
        await second;
        completer.complete(
          http.Response(jsonEncode(_k11Response(summary: 'STALE')), 200),
        );
        await first;

        expect(service.result?.summary, isNot('STALE'));
        expect(service.answerableQuestions.length, 1);

        await service.answer(service.answerableQuestions.first, 'more-formal');
        await service.correctTemporaryItem(
          itemId: 'temp-1',
          changes: const OutfitCorrectionChanges(fit: 'tailored'),
        );
        await service.evaluateAlternative(
          const OutfitAlternativeInput(
            alternativeId: 'alt-1',
            kind: 'add',
            item: OutfitItemInput(name: 'Brown Loafers'),
          ),
        );

        expect(operations, [
          'evaluate',
          'evaluate',
          'answer',
          'correct',
          'alternative',
        ]);

        await AuthSession.clearSession();
        expect(service.result, isNull);
        expect(service.pinnedIds, isEmpty);
        service.dispose();
      },
    );
  });

  group('K11.4 shared panel widget behavior', () {
    testWidgets(
      'dormant until tapped, renders supported, partial, conflict, no_alternative, clarification, and 503',
      (tester) async {
        var mode = 'supported';
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            if (mode == '503') {
              return http.Response(
                jsonEncode(
                  _k11Response(overallStatus: 'knowledge_unavailable'),
                ),
                503,
              );
            }
            if (mode == 'partial') {
              return http.Response(
                jsonEncode(
                  _k11Response(
                    overallStatus: 'needs_information',
                    summary: 'Footwear is missing for this outfit.',
                    missingRequiredRoles: const ['footwear'],
                    optionalAdditions: const ['belt', 'watch'],
                    questions: const [
                      {
                        'question_id': 'q-occ',
                        'prompt': 'What occasion is this for?',
                        'reason': 'Determines formality threshold',
                        'kind': 'choice',
                        'options': ['office', 'casual'],
                      },
                    ],
                  ),
                ),
                200,
              );
            }
            if (mode == 'conflict') {
              return http.Response(
                jsonEncode(
                  _k11Response(
                    overallStatus: 'conflict',
                    summary: 'Pinned item conflicts with formal requirement.',
                    conflicts: const [
                      'Pinned sneakers conflict with formal dress code.',
                    ],
                    blocked: const ['Budget cap blocks new leather loafers.'],
                  ),
                ),
                200,
              );
            }
            if (mode == 'no_alternative') {
              return http.Response(
                jsonEncode(
                  _k11Response(
                    overallStatus: 'no_alternative',
                    summary: 'No suitable owned alternative found.',
                    transformation: const {
                      'applied': false,
                      'unresolved_requirements': ['owned_only'],
                    },
                    retrieval: const {
                      'complete': false,
                      'bounded': true,
                      'limitation': 'Wardrobe retrieval was incomplete.',
                    },
                  ),
                ),
                200,
              );
            }
            return http.Response(
              jsonEncode(
                _k11Response(
                  personalizationFindings: const [
                    {
                      'subject': 'style_identity',
                      'status': 'supported',
                      'statement': 'Aligns with your tailored preference.',
                    },
                  ],
                  limitations: const [
                    'Visual coordination only; physical fit not verified.',
                  ],
                ),
              ),
              200,
            );
          }),
        );

        final service = OutfitGuidanceService(client: client);
        addTearDown(service.dispose);

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: OutfitGuidancePanel(
                  service: service,
                  request: const OutfitGuidanceRequest(
                    sourceContext: 'today',
                    currentItems: [
                      OutfitItemInput(itemId: 'shirt-1', name: 'Navy Shirt'),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );

        expect(find.text('Check outfit guidance'), findsOneWidget);
        expect(find.text('Why this outfit works'), findsNothing);

        // 1. Supported
        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();
        expect(find.text('Supported'), findsOneWidget);
        expect(find.text('Why this outfit works'), findsOneWidget);
        expect(find.text('Your requirements'), findsOneWidget);
        expect(find.text('Important limitations'), findsOneWidget);
        expect(find.textContaining('claim-k11-internal-001'), findsNothing);

        // 2. Partial + Clarification
        mode = 'partial';
        await tester.tap(find.text('More formal'));
        await tester.pumpAndSettle();
        expect(find.text('What is missing'), findsOneWidget);
        expect(find.text('Required roles: footwear'), findsOneWidget);
        expect(find.text('Optional additions: belt, watch'), findsOneWidget);
        expect(find.text('What occasion is this for?'), findsOneWidget);

        await tester.ensureVisible(find.text('office'));
        await tester.tap(find.text('office'));
        await tester.pumpAndSettle();
        expect(find.textContaining('Last answer:'), findsOneWidget);

        // 3. Pinned-item conflict
        mode = 'conflict';
        await tester.tap(find.text('Navy Shirt'));
        await tester.pumpAndSettle();
        expect(find.text('Preference decision needed'), findsOneWidget);
        expect(find.textContaining('Pinned sneakers conflict'), findsOneWidget);
        expect(find.textContaining('Budget cap blocks'), findsOneWidget);

        // 4. No suitable alternative + incomplete retrieval
        mode = 'no_alternative';
        await tester.tap(find.text('Owned only'));
        await tester.pumpAndSettle();
        expect(find.text('No suitable alternative'), findsOneWidget);
        expect(find.text('Alternative not applied'), findsOneWidget);
        expect(
          find.textContaining('Wardrobe retrieval was incomplete.'),
          findsOneWidget,
        );

        // 5. Knowledge unavailable (503)
        mode = '503';
        await tester.tap(find.text('Owned only'));
        await tester.pumpAndSettle();
        expect(find.text('Not available yet'), findsOneWidget);
        expect(find.text('Check again'), findsOneWidget);

        // 6. Restore original outfit after no_alternative + verify no persistence
        mode = 'supported';
        await tester.tap(find.text('Check again'));
        await tester.pumpAndSettle();
        expect(find.text('Supported'), findsOneWidget);

        await service.evaluateAlternative(
          const OutfitAlternativeInput(
            alternativeId: 'alt-none',
            kind: 'no_alternative',
          ),
        );
        await tester.pumpAndSettle();
        expect(
          service.baselineResult?.overallStatus,
          OutfitGuidanceStatus.supported,
        );
        service.restoreBaseline();
        await tester.pumpAndSettle();
        expect(find.text('Supported'), findsOneWidget);

        // 7. Supported with conditions, ownership summary, and actual replacement identity
        mode = 'supported';
        await service.evaluateAlternative(
          const OutfitAlternativeInput(
            alternativeId: 'alt-replace',
            kind: 'replacement',
            replacesItemId: 'shoe-old',
            item: OutfitItemInput(itemId: 'shoe-new', name: 'Brown Loafers'),
          ),
        );
        await tester.pumpAndSettle();

        final conditionalClient = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            return http.Response(
              jsonEncode(
                _k11Response(
                  overallStatus: 'supported_with_conditions',
                  summary: 'Works if trousers are hemmed.',
                  sourceAndOwnership: const [
                    {
                      'item_id': 'w1',
                      'name': 'Oxford Shirt',
                      'ownership_state': 'verified_owned',
                      'owned': true,
                    },
                    {
                      'item_id': 'c1',
                      'name': 'Free Belt',
                      'ownership_state': 'catalog',
                      'owned': false,
                      'price': 0,
                      'currency': 'INR',
                    },
                  ],
                  visualFindings: const [
                    {
                      'subject': 'fit_silhouette_proportion',
                      'status': 'supported_with_conditions',
                      'statement': 'Hem length determines clean break.',
                      'conditions': ['Requires slight taper at ankle.'],
                    },
                  ],
                  transformation: const {
                    'applied': true,
                    'replaced': [
                      {
                        'removed_item_id': 'shoe-old',
                        'replacement_item_id': 'shoe-new',
                        'removed': {
                          'item_id': 'shoe-old',
                          'name': 'Old Sneakers',
                        },
                        'added': {
                          'item_id': 'shoe-new',
                          'name': 'Brown Loafers',
                        },
                      },
                    ],
                  },
                ),
              ),
              200,
            );
          }),
        );
        final conditionalService = OutfitGuidanceService(
          client: conditionalClient,
        );
        addTearDown(conditionalService.dispose);
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: OutfitGuidancePanel(
                  service: conditionalService,
                  request: const OutfitGuidanceRequest(sourceContext: 'today'),
                ),
              ),
            ),
          ),
        );
        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();
        expect(find.text('Supported with conditions'), findsOneWidget);
        expect(find.text('Piece status & pricing'), findsOneWidget);
        expect(find.text('Oxford Shirt: Owned (verified)'), findsOneWidget);
        expect(find.text('Free Belt: Catalog item · INR0'), findsOneWidget);
        expect(
          find.text('Replaced: Old Sneakers → Brown Loafers'),
          findsOneWidget,
        );

        final prefs = await SharedPreferences.getInstance();
        expect(prefs.getKeys(), isEmpty);
      },
    );
  });

  group('K11.4 feature integration and dormant default', () {
    test('buildAppRoutes defaults to dormant (no K11 service factory)', () {
      final routes = buildAppRoutes();
      expect(routes, isNotEmpty);
    });

    testWidgets('DailyOutfitScreen is dormant without injected K11 factory', (
      tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            brightness: Brightness.dark,
            scaffoldBackgroundColor: FansivibeColors.background,
          ),
          home: DailyOutfitScreen(
            todayLookRepository: _FakeTodayLookRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Check outfit guidance'), findsNothing);
    });

    testWidgets('DailyOutfitScreen wires K11 panel only when injected', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      Map<String, dynamic>? capturedBody;
      final client = OutfitGuidanceClient(
        baseUrl: 'https://example.test',
        client: MockClient((req) async {
          capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
          return http.Response(jsonEncode(_k11Response()), 200);
        }),
      );

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            brightness: Brightness.dark,
            scaffoldBackgroundColor: FansivibeColors.background,
          ),
          home: DailyOutfitScreen(
            todayLookRepository: _FakeTodayLookRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
            outfitGuidanceServiceFactory: () =>
                OutfitGuidanceService(client: client),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Check outfit guidance'), findsOneWidget);
      await tester.ensureVisible(find.text('Check outfit guidance'));
      await tester.tap(find.text('Check outfit guidance'));
      await tester.pumpAndSettle();
      expect(capturedBody?['selected_item_ids'], [_uuid1, _uuid2]);
      expect(capturedBody?['references'], [
        {'kind': 'wardrobe', 'id': _uuid1},
        {'kind': 'wardrobe', 'id': _uuid2},
      ]);
    });

    testWidgets(
      'WardrobeItemDetailsScreen wires K11 panel with ownedOnly & noPurchase',
      (tester) async {
        LocalStorage.authToken = 'tok';
        final item = WardrobeItemData(
          id: _uuid1,
          name: 'Oxford Shirt',
          category: 'tops',
          color: 'blue',
          material: 'cotton',
          fit: 'tailored',
        );
        Map<String, dynamic>? capturedBody;
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
            return http.Response(jsonEncode(_k11Response()), 200);
          }),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData(
              brightness: Brightness.dark,
              scaffoldBackgroundColor: FansivibeColors.background,
            ),
            home: WardrobeItemDetailsScreen(
              itemId: item.id,
              item: item,
              repository: _FakeWardrobeRepository(item),
              outfitGuidanceServiceFactory: () =>
                  OutfitGuidanceService(client: client),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Check outfit guidance'));
        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();

        expect(capturedBody?['owned_only'], isTrue);
        expect(capturedBody?['no_purchase'], isTrue);
        expect(capturedBody?['references'], [
          {'kind': 'wardrobe', 'id': item.id},
        ]);
      },
    );

    testWidgets('OutfitRecommendationScreen wires K11 panel when injected', (
      tester,
    ) async {
      final rec = OutfitRecommendation.fromJson(const {
        'title': 'Tailored Look',
        'matchScore': 88,
        'components': [
          {
            'id': 'c1',
            'name': 'Navy Blazer',
            'role': 'outerwear',
            'category': 'outerwear',
            'color': 'navy',
            'material': 'wool',
            'reason': 'Structured layer',
          },
        ],
        'reasons': ['Matched for Office.'],
        'colorHarmony': 'Neutral palette.',
        'bodyFit': 'Tailored fit.',
        'occasionMatch': 'Matched for office.',
        'styleScoreImpact': '88% match.',
        'improvementSuggestion': 'Add loafers.',
        'selectedOccasion': 'office',
        'selectedMood': 'classic',
        'selectedColorPalette': 'navy',
      });
      final client = OutfitGuidanceClient(
        baseUrl: 'https://example.test',
        client: MockClient(
          (req) async => http.Response(jsonEncode(_k11Response()), 200),
        ),
      );

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            brightness: Brightness.dark,
            scaffoldBackgroundColor: FansivibeColors.background,
          ),
          home: OutfitRecommendationScreen(
            recommendation: rec,
            request: const OutfitGenerateRequest(
              occasion: 'office',
              mood: 'classic',
              fit: 'tailored',
              colorPalette: 'navy',
            ),
            outfitRepository: _FakeOutfitBuilderRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
            outfitGuidanceServiceFactory: () =>
                OutfitGuidanceService(client: client),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Check outfit guidance'), findsOneWidget);
    });

    testWidgets(
      'SavedLookDetailsScreen wires K11 panel with saved_look reference',
      (tester) async {
        LocalStorage.authToken = 'tok';
        final look = SavedLookItem(
          id: _uuid2,
          title: 'Evening Look',
          sourceContext: 'outfit',
          snapshot: const {'matchScore': 0.9},
          createdAt: DateTime(2026, 12, 7),
          items: const [
            HydratedGarmentItem(
              id: _uuid3,
              name: 'Charcoal Trousers',
              category: 'bottoms',
              color: 'charcoal',
            ),
          ],
        );
        Map<String, dynamic>? capturedBody;
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
            return http.Response(jsonEncode(_k11Response()), 200);
          }),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData(
              brightness: Brightness.dark,
              scaffoldBackgroundColor: FansivibeColors.background,
            ),
            home: SavedLookDetailsScreen(
              look: look,
              savedLooksRepository: _FakeSavedLooksRepository(),
              wardrobeRepository: _FakeWardrobeRepository(),
              outfitGuidanceServiceFactory: () =>
                  OutfitGuidanceService(client: client),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Check outfit guidance'));
        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();

        expect(capturedBody?['references'], [
          {'kind': 'saved_look', 'id': look.id},
        ]);
      },
    );

    testWidgets(
      'DiscoveryEdit Dream Outfit sends illustrative items without fabricated IDs or ownership',
      (tester) async {
        Map<String, dynamic>? capturedBody;
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
            return http.Response(jsonEncode(_k11Response()), 200);
          }),
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: DiscoveryEdit(
                  repository: _FakeDiscoverRepository(),
                  outfitGuidanceServiceFactory: () =>
                      OutfitGuidanceService(client: client),
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await tester.ensureVisible(find.text('Dream Outfit'));
        await tester.tap(find.text('Dream Outfit'));
        await tester.pumpAndSettle();
        expect(find.text('Build your dream outfit'), findsOneWidget);
        await tester.pumpAndSettle();

        final sheetScroll = find.byType(Scrollable).last;
        await tester.scrollUntilVisible(
          find.text('Check outfit guidance'),
          200,
          scrollable: sheetScroll,
        );
        await tester.ensureVisible(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();

        expect(capturedBody?['source_context'], 'dream_outfit');
        final items = capturedBody?['current_items'] as List;
        expect(items, isNotEmpty);
        for (final item in items.cast<Map<String, dynamic>>()) {
          expect(item['source'], 'illustrative');
          expect(item.containsKey('item_id'), isFalse);
          expect(item.containsKey('owned'), isFalse);
          expect(item.containsKey('price'), isFalse);
        }
      },
    );

    testWidgets(
      'EstablishedUserForYouFeed (Complete Looks) wires K11 with valid references and temporary sources',
      (tester) async {
        LocalStorage.authToken = 'tok';
        Map<String, dynamic>? capturedBody;
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
            return http.Response(jsonEncode(_k11Response()), 200);
          }),
        );

        final completeLooks = CompleteLooksDiscoveryResult.success(
          CompleteLooksDiscoveryResponse.fromJson({
            'looks': [
              {
                'lookId': 'look-1',
                'slots': {
                  'top': {
                    'itemId': _uuid1,
                    'source': 'wardrobe',
                    'title': 'Navy Oxford',
                    'category': 'tops',
                    'color': 'navy',
                    'isSyntheticFixture': false,
                  },
                  'bottom': {
                    'itemId': _uuid2,
                    'source': 'catalog',
                    'title': 'Charcoal Chinos',
                    'category': 'bottoms',
                    'color': 'charcoal',
                    'price': 2499,
                    'currency': 'INR',
                    'isSyntheticFixture': false,
                  },
                  'footwear': {
                    'itemId': 'synth-shoe',
                    'source': 'synthetic',
                    'title': 'Example Loafers',
                    'category': 'footwear',
                    'color': 'brown',
                    'isSynthetic': true,
                  },
                },
                'totalCatalogPrice': 2499,
                'currency': 'INR',
                'compatibilityScore': 0.9,
                'compatibilityBreakdown': <String, dynamic>{},
                'compatibilityReasons': ['Balanced colors'],
                'unresolvedConstraints': <String>[],
                'explanation': {'summary': 'Clean smart casual'},
                'isWardrobeAware': true,
                'wardrobeItemCount': 1,
                'catalogItemCount': 1,
                'containsSyntheticFixtures': true,
                'bundlePurchasable': false,
              },
            ],
            'totalLooks': 1,
            'isWardrobeAware': true,
            'containsSyntheticFixtures': true,
          }),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData(
              brightness: Brightness.dark,
              scaffoldBackgroundColor: FansivibeColors.background,
            ),
            home: Scaffold(
              body: SingleChildScrollView(
                child: EstablishedUserForYouFeed(
                  repository: _FakeDiscoverRepository(
                    completeLooks: completeLooks,
                  ),
                  wardrobeRepository: _FakeWardrobeRepository(),
                  outfitGuidanceServiceFactory: () =>
                      OutfitGuidanceService(client: client),
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await tester.ensureVisible(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();

        expect(capturedBody?['source_context'], 'complete_look');
        expect(capturedBody?['references'], [
          {'kind': 'wardrobe', 'id': _uuid1},
          {'kind': 'catalog', 'id': _uuid2},
        ]);
        final items = capturedBody?['current_items'] as List;
        expect(items.length, 1);
        final synth = items.first as Map<String, dynamic>;
        expect(synth['source'], 'illustrative');
        expect(synth.containsKey('item_id'), isFalse);
        expect(synth.containsKey('owned'), isFalse);
      },
    );

    testWidgets(
      'SavedLookDetailsScreen does not impose ownedOnly/noPurchase automatically for catalog looks',
      (tester) async {
        LocalStorage.authToken = 'tok';
        final look = SavedLookItem(
          id: _uuid2,
          title: 'Catalog Inspiration',
          sourceContext: 'discover',
          snapshot: const {'matchScore': 0.9},
          createdAt: DateTime(2026, 12, 7),
          items: const [
            HydratedGarmentItem(
              id: _uuid3,
              name: 'Linen Blazer',
              category: 'outerwear',
              color: 'beige',
            ),
          ],
        );
        Map<String, dynamic>? capturedBody;
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
            return http.Response(jsonEncode(_k11Response()), 200);
          }),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData(
              brightness: Brightness.dark,
              scaffoldBackgroundColor: FansivibeColors.background,
            ),
            home: SavedLookDetailsScreen(
              look: look,
              savedLooksRepository: _FakeSavedLooksRepository(),
              wardrobeRepository: _FakeWardrobeRepository(),
              outfitGuidanceServiceFactory: () =>
                  OutfitGuidanceService(client: client),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Check outfit guidance'));
        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();

        expect(capturedBody?['owned_only'], isFalse);
        expect(capturedBody?['no_purchase'], isFalse);
        expect(capturedBody?['references'], isNull);
        final items = capturedBody?['current_items'] as List;
        expect(items.length, 1);
        expect((items.first as Map)['owned'], isNull);
      },
    );

    testWidgets(
      'OutfitGuidancePanel exposes temporary item correction control in UI',
      (tester) async {
        final requests = <Map<String, dynamic>>[];
        final client = OutfitGuidanceClient(
          baseUrl: 'https://example.test',
          client: MockClient((req) async {
            requests.add(jsonDecode(req.body) as Map<String, dynamic>);
            return http.Response(jsonEncode(_k11Response()), 200);
          }),
        );
        final service = OutfitGuidanceService(client: client);
        const request = OutfitGuidanceRequest(
          sourceContext: 'dream_outfit',
          currentItems: [
            OutfitItemInput(
              name: 'White oxford shirt',
              category: 'tops',
              color: 'white',
              source: 'illustrative',
            ),
          ],
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData(
              brightness: Brightness.dark,
              scaffoldBackgroundColor: FansivibeColors.background,
            ),
            home: Scaffold(
              body: SingleChildScrollView(
                child: OutfitGuidancePanel(service: service, request: request),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await tester.tap(find.text('Check outfit guidance'));
        await tester.pumpAndSettle();

        expect(find.text('Correct item detail'), findsOneWidget);
        await tester.tap(find.text('Correct item detail'));
        await tester.pumpAndSettle();

        await tester.enterText(find.byType(TextField).first, 'ivory');
        await tester.tap(find.text('Apply correction'));
        await tester.pumpAndSettle();

        expect(requests.length, 2);
        expect(requests[1]['operation'], 'correct');
        expect(requests[1]['correction'], {
          'item_id': 'White oxford shirt',
          'changes': {'color': 'ivory'},
        });
      },
    );
  });
}
