// ignore_for_file: inference_failure_on_collection_literal
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discovery_edit.dart';
import 'package:fansivibe/features/discover/presentation/widgets/existing_user_for_you_widgets.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/home/data/today_look_models.dart';
import 'package:fansivibe/features/home/data/today_look_repository.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_repository.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_generation_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_coach.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_client.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const String _uuid1 = '78ff3686-c950-4cd6-84c3-7e18d6634dfa';
const String _uuid2 = '4412f646-56a9-4afa-8717-b330da03b3d0';
const String _uuid3 = '9d8f2c1a-3b4e-4f5a-8c6d-7e8f9a0b1c2d';

Map<String, dynamic> _k13Response({
  String overallStatus = 'supported',
  String summary = 'Works for this occasion.',
  List<String> conditionalLimitations = const [],
}) {
  Map<String, dynamic> dim(List<Map<String, dynamic>> findings) => {
    'status': overallStatus,
    'findings': findings,
    'conditions': <String>[],
    'limitations': <String>[],
    'claim_refs': <String>[],
    'evidence_refs': <String>[],
  };
  const subjects = [
    'occasion_and_context_fundamentals',
    'occasion_taxonomy_and_relationships',
    'dress_code_intelligence',
    'formality_and_situational_appropriateness',
    'professional_and_workplace_intelligence',
    'social_festive_and_cultural_occasions',
    'lifestyle_and_daily_routine_intelligence',
    'weather_climate_and_seasonal_intelligence',
    'comfort_movement_and_functional_intelligence',
    'time_effort_and_maintenance_intelligence',
    'budget_and_affordability_intelligence',
    'wardrobe_availability_and_resource_intelligence',
    'travel_and_multi_context_intelligence',
    'personal_goals_preferences_and_adaptation',
    'practical_conflicts_tradeoffs_and_alternatives',
    'contextual_evidence_uncertainty_and_evolution',
  ];
  return {
    'result_type': kOccasionGuidanceResultType,
    'contract_version': kOccasionGuidanceContractVersion,
    'evaluation_version': kOccasionGuidanceEvaluationVersion,
    'evaluation_purpose': 'complete_outfit_evaluation',
    'source_context': null,
    'overall_status': overallStatus,
    'summary': summary,
    'resolved_occasion': {'query': 'office', 'canonical_id': 'occ_office'},
    'operational_mapping_status': 'resolved',
    'applicable_dress_requirements': {},
    'subject_findings': {for (final s in subjects) s: dim(const [])},
    'contextual_suitability_findings': [
      {
        'subject': 'occasion_and_context_fundamentals',
        'status': 'supported',
        'statement': 'This fits the occasion well.',
        'conditions': <String>[],
        'limitations': <String>[],
        'claim_refs': <String>[],
        'evidence_refs': <String>[],
      },
    ],
    'practical_feasibility_findings': const [],
    'conflicts': const [],
    'conditional_limitations': conditionalLimitations,
    'budget_findings': dim(const []),
    'currency': null,
    'ownership_and_availability_evidence': const [],
    'actual_alternative_evaluations': const [],
    'multi_context_findings': {'active': false},
    'preserved_item_identities': const [],
    'missing_information': {'essential': <String>[], 'optional': <String>[]},
    'clarification_questions': const [],
    'user_model_consumption': const [],
    'claim_references': const [],
    'evidence_references': const [],
    'contextual_information_scope': {
      'persisted': false,
      'writes': 0,
      'temporary_scope': true,
    },
    'knowledge_eligibility_state': {
      'customer_eligible': false,
      'synthetic_internal': true,
    },
  };
}

class _Capture {
  final bodies = <Map<String, dynamic>>[];
  OccasionGuidanceClient client({int status = 200}) => OccasionGuidanceClient(
    baseUrl: 'https://example.test',
    client: MockClient((req) async {
      bodies.add(jsonDecode(req.body) as Map<String, dynamic>);
      return http.Response(
        jsonEncode(
          _k13Response(
            overallStatus: status == 503
                ? 'knowledge_unavailable'
                : 'supported',
            conditionalLimitations: const [
              'Reusable pieces can cover multiple days depending on activities.',
            ],
          ),
        ),
        status,
      );
    }),
  );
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
  _FakeOutfitBuilderRepository(this.recommendation);
  final OutfitRecommendation recommendation;

  @override
  Future<OutfitCompositionResult> composeOutfits({
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    int limit = 3,
    String? seed,
    String? weatherContext,
  }) async => OutfitCompositionResult.available(
    OutfitCompositionResponse(
      candidates: [recommendation.toCandidate()],
      totalCandidates: 1,
      occasion: occasion ?? 'office',
      mood: mood ?? 'classic',
      fit: fit ?? 'tailored',
      colorPalette: colorPalette ?? 'navy',
    ),
  );

  @override
  Future<OutfitResult> generateOutfit({
    required String occasion,
    required String mood,
    required String fit,
    required String colorPalette,
    String? seed,
    List<String>? preferredItemIds,
  }) async => OutfitResult.available(recommendation);

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeSavedLooksRepository implements SavedLooksRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeEventsRepository implements EventsRepository {
  @override
  Future<EventListPage?> listEvents({
    int page = 1,
    int pageSize = 20,
    String? fromDate,
  }) async => null;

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
    ForYouDiscoveryResponse(
      items: const [
        ProductRecommendationItem(
          id: 'rec-1',
          title: 'Everyday Tee',
          brand: 'Fansivibe Basics',
          category: 'tops',
          score: 0.8,
          rank: 1,
          scoreBreakdown: ProductScoreBreakdown(
            preferenceMatch: 0.8,
            styleProfileMatch: 0.8,
            wardrobeComplementarity: 0.8,
            budgetAvailability: 0.8,
            totalScore: 0.8,
          ),
          explanation: ProductExplanation(
            summary: 'Matches your basics',
            isSyntheticFixture: false,
            provenance: 'test',
          ),
        ),
      ],
      totalCount: 1,
      page: 1,
      pageSize: 20,
      totalPages: 1,
      hasNext: false,
      hasPrev: false,
      isPersonalized: true,
      appliedContext: UserPersonalizationContextSummary.fromJson({}),
    ),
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
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

OutfitRecommendation _officeRecommendation() =>
    OutfitRecommendation.fromJson(const {
      'id': 'cand-office-1',
      'occasion': 'office',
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

Widget _themed(Widget child) => MaterialApp(
  theme: ThemeData(
    brightness: Brightness.dark,
    scaffoldBackgroundColor: FansivibeColors.background,
  ),
  home: child,
);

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

  group('K13.4 Home / Today\'s Look', () {
    testWidgets('dormant without injected K13 factory', (tester) async {
      await tester.pumpWidget(
        _themed(
          DailyOutfitScreen(
            todayLookRepository: _FakeTodayLookRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Check occasion guidance'), findsNothing);
    });

    testWidgets('forwards actual selected references and occasion', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          DailyOutfitScreen(
            todayLookRepository: _FakeTodayLookRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
            occasionGuidanceServiceFactory: () =>
                OccasionGuidanceService(client: capture.client()),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body['source_context'], 'today');
      expect(body['occasion'], 'date');
      expect(body['selected_item_ids'], [_uuid1, _uuid2]);
      expect(body['record_references'], [
        {'kind': 'wardrobe', 'record_id': _uuid1},
        {'kind': 'wardrobe', 'record_id': _uuid2},
      ]);
      expect(find.text('This fits the occasion well.'), findsOneWidget);
    });

    testWidgets('503 knowledge unavailable keeps Today\'s Look intact', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          DailyOutfitScreen(
            todayLookRepository: _FakeTodayLookRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
            occasionGuidanceServiceFactory: () =>
                OccasionGuidanceService(client: capture.client(status: 503)),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Evening Polish'), findsWidgets);
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();
      expect(find.text('Evening Polish'), findsWidgets);
      expect(find.text('Check again'), findsOneWidget);
    });
  });

  group('K13.4 Wardrobe', () {
    testWidgets('availability override reaches the outgoing request', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      final item = WardrobeItemData(
        id: _uuid1,
        name: 'Oxford Shirt',
        category: 'tops',
        color: 'blue',
        material: 'cotton',
        fit: 'tailored',
      );
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          WardrobeItemDetailsScreen(
            itemId: item.id,
            item: item,
            repository: _FakeWardrobeRepository(item),
            occasionGuidanceServiceFactory: () =>
                OccasionGuidanceService(client: capture.client()),
          ),
        ),
      );
      await tester.pumpAndSettle();

      final dropdown = find.byType(DropdownButton<OccasionAvailabilityState?>);
      await tester.ensureVisible(dropdown);
      await tester.tap(dropdown);
      await tester.pumpAndSettle();
      await tester.tap(find.text('In laundry').last);
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body['record_references'], [
        {'kind': 'wardrobe', 'record_id': _uuid1},
      ]);
      expect(body['availability_overrides'], [
        {'item_id': _uuid1, 'availability_state': 'in_laundry'},
      ]);
    });
  });

  group('K13.4 AI Stylist result and Builder entry', () {
    testWidgets('recommendation forwards occasion and source context', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          OutfitRecommendationScreen(
            recommendation: _officeRecommendation(),
            request: const OutfitGenerateRequest(
              occasion: 'office',
              mood: 'classic',
              fit: 'tailored',
              colorPalette: 'navy',
            ),
            outfitRepository: _FakeOutfitBuilderRepository(
              _officeRecommendation(),
            ),
            wardrobeRepository: _FakeWardrobeRepository(),
            occasionGuidanceServiceFactory: () =>
                OccasionGuidanceService(client: capture.client()),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body['source_context'], 'outfit_builder');
      expect(body['occasion'], 'office');
      expect((body['items'] as List).single['name'], 'Navy Blazer');
    });

    testWidgets('Builder generation entry reaches K13 panel', (tester) async {
      LocalStorage.authToken = 'tok';
      final capture = _Capture();
      final router = GoRouter(
        initialLocation: '/gen',
        routes: [
          GoRoute(
            path: '/gen',
            builder: (_, _) => OutfitGenerationScreen(
              occasion: 'office',
              mood: 'classic',
              fit: 'tailored',
              colorPalette: 'navy',
              outfitRepository: _FakeOutfitBuilderRepository(
                _officeRecommendation(),
              ),
            ),
          ),
          ...buildAppRoutes(
            isolatedOccasionGuidanceService: () =>
                OccasionGuidanceService(client: capture.client()),
            isolatedWardrobeRepository: _FakeWardrobeRepository(),
            isolatedEventsRepository: _FakeEventsRepository(),
          ),
        ],
      );
      await tester.pumpWidget(
        MaterialApp.router(
          theme: ThemeData(
            brightness: Brightness.dark,
            scaffoldBackgroundColor: FansivibeColors.background,
          ),
          routerConfig: router,
        ),
      );
      for (var i = 0; i < 30; i++) {
        await tester.pump(const Duration(milliseconds: 100));
        if (find.text('Check occasion guidance').evaluate().isNotEmpty) {
          break;
        }
      }
      expect(
        find.text('Check occasion guidance', skipOffstage: false),
        findsOneWidget,
      );
      await tester.ensureVisible(
        find.text('Check occasion guidance', skipOffstage: false),
      );
      await tester.tap(
        find.text('Check occasion guidance', skipOffstage: false),
      );
      await tester.pumpAndSettle();

      expect(capture.bodies, isNotEmpty);
      expect(capture.bodies.last['occasion'], 'office');
      expect(capture.bodies.last['source_context'], 'outfit_builder');
    });
  });

  group('K13.4 Saved Looks', () {
    testWidgets('saved_look reference forwarded without auto restrictions', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      final look = SavedLookItem(
        id: _uuid2,
        title: 'Evening Look',
        sourceContext: 'outfit',
        snapshot: const {'matchScore': 0.9, 'occasionMatch': 'date'},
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
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          SavedLookDetailsScreen(
            look: look,
            savedLooksRepository: _FakeSavedLooksRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
            occasionGuidanceServiceFactory: () =>
                OccasionGuidanceService(client: capture.client()),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body['record_references'], [
        {'kind': 'saved_look', 'record_id': _uuid2},
      ]);
      expect(body['owned_only'], isFalse);
      expect(body['no_purchase'], isFalse);
      expect(body['occasion'], 'date');
    });

    testWidgets('catalog-sourced saved look infers no ownership', (
      tester,
    ) async {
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
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          SavedLookDetailsScreen(
            look: look,
            savedLooksRepository: _FakeSavedLooksRepository(),
            wardrobeRepository: _FakeWardrobeRepository(),
            occasionGuidanceServiceFactory: () =>
                OccasionGuidanceService(client: capture.client()),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body.containsKey('record_references'), isFalse);
      final item = (body['items'] as List).single as Map<String, dynamic>;
      expect(item.containsKey('owned'), isFalse);
    });
  });

  group('K13.4 Discovery', () {
    testWidgets('Complete Look forwards references and real currency', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      final capture = _Capture();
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
                  'currency': 'USD',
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
              'currency': 'USD',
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
        _themed(
          Scaffold(
            body: SingleChildScrollView(
              child: EstablishedUserForYouFeed(
                repository: _FakeDiscoverRepository(
                  completeLooks: completeLooks,
                ),
                wardrobeRepository: _FakeWardrobeRepository(),
                occasionGuidanceServiceFactory: () =>
                    OccasionGuidanceService(client: capture.client()),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Currency correctness: catalog USD shown as dollars, never rupees;
      // owned pieces carry no invented (₹0).
      expect(find.text('\$2499', skipOffstage: false), findsWidgets);
      expect(find.textContaining('(₹0)', skipOffstage: false), findsNothing);
      expect(find.text('OWNED', skipOffstage: false), findsWidgets);

      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body['source_context'], 'complete_look');
      expect(body['record_references'], [
        {'kind': 'wardrobe', 'record_id': _uuid1},
        {'kind': 'catalog', 'record_id': _uuid2},
      ]);
      final items = body['items'] as List;
      expect(items.length, 1);
      final synth = items.single as Map<String, dynamic>;
      expect(synth['source'], 'illustrative');
      expect(synth.containsKey('item_id'), isFalse);
      expect(synth.containsKey('owned'), isFalse);
    });

    testWidgets('Dream Outfit stays illustrative for guests', (tester) async {
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          Scaffold(
            body: SingleChildScrollView(
              child: DiscoveryEdit(
                repository: _FakeDiscoverRepository(),
                occasionGuidanceServiceFactory: () =>
                    OccasionGuidanceService(client: capture.client()),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Dream Outfit'));
      await tester.pumpAndSettle();

      final sheetScroll = find.byType(Scrollable).last;
      await tester.scrollUntilVisible(
        find.text('Check occasion guidance'),
        200,
        scrollable: sheetScroll,
      );
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body['source_context'], 'dream_outfit');
      expect(body.containsKey('record_references'), isFalse);
      final items = body['items'] as List;
      expect(items, isNotEmpty);
      for (final item in items.cast<Map<String, dynamic>>()) {
        expect(item['source'], 'dream');
        expect(item.containsKey('owned'), isFalse);
        expect(item.containsKey('price'), isFalse);
        expect(item.containsKey('item_id'), isFalse);
      }
    });

    testWidgets('product sheet shows real offer currency and catalog ref', (
      tester,
    ) async {
      final capture = _Capture();
      await tester.pumpWidget(
        _themed(
          Scaffold(
            body: ProductOfferComparisonSheet(
              product: const ForYouProductItem(
                id: _uuid3,
                brand: 'Atelier',
                title: 'Navy Oxford Shirt',
                price: '\$42',
                imageAsset: '',
                currency: 'USD',
                rawPrice: 42,
              ),
              initialOffers: const [
                ProductOfferItem(
                  id: 'offer-1',
                  retailer: RetailerSummary(
                    id: 'r1',
                    name: 'Atelier Store',
                    slug: 'atelier',
                    domain: 'atelier.example',
                  ),
                  price: 42,
                  currency: 'EUR',
                  redirectUrl: 'https://example.test/buy',
                ),
              ],
              occasionGuidanceServiceFactory: () =>
                  OccasionGuidanceService(client: capture.client()),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.textContaining('€42'), findsWidgets);
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      final body = capture.bodies.single;
      expect(body['purpose'], 'garment_evaluation');
      expect(body['budget_scope'], 'individual_item');
      expect(body['record_references'], [
        {'kind': 'catalog', 'record_id': _uuid3},
      ]);
    });

    test('ForYou recommendation prices keep actual currency identity', () {
      ProductRecommendationItem item({
        required double? price,
        required String currency,
      }) => ProductRecommendationItem.fromJson({
        'id': _uuid3,
        'title': 'Silk Shirt',
        'brand': 'Atelier',
        'category': 'tops',
        if (price != null) 'price': price,
        if (currency.isNotEmpty) 'currency': currency,
        'imageUrl': '',
        'matchScore': 0.9,
        'score': 90,
        'explanation': {'summary': 'Matches you.', 'reasons': <String>[]},
      });

      expect(
        ForYouProductItem.fromRecommendation(
          item(price: 42, currency: 'USD'),
        ).price,
        '\$42',
      );
      expect(
        ForYouProductItem.fromRecommendation(
          item(price: 42, currency: 'EUR'),
        ).price,
        '€42',
      );
      expect(
        ForYouProductItem.fromRecommendation(
          item(price: 42, currency: 'INR'),
        ).price,
        '₹42',
      );
      final unknown = ForYouProductItem.fromRecommendation(
        item(price: 42, currency: ''),
      );
      expect(unknown.price, '42 (currency unknown)');
      expect(unknown.price.contains('₹'), isFalse);
      expect(
        ForYouProductItem.fromRecommendation(
          item(price: null, currency: 'USD'),
        ).price,
        'Price unavailable',
      );
    });
  });

  group('K13.4 Pack My Bag', () {
    testWidgets('duration reaches trip_duration_days and changes request', (
      tester,
    ) async {
      final capture = _Capture();
      tester.view.physicalSize = const Size(1200, 3200);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        _themed(
          Scaffold(
            body: WardrobeItemCoach(
              item: WardrobeItemData(
                id: _uuid1,
                name: 'Navy Blazer',
                category: 'outerwear',
                color: 'navy',
                material: 'wool',
              ),
              repository: _FakeWardrobeRepository(),
              occasionGuidanceServiceFactory: () =>
                  OccasionGuidanceService(client: capture.client()),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Pack My Bag'));
      await tester.pumpAndSettle();

      Future<void> pickDays(int days) async {
        final dropdown = find.byType(DropdownButton<int>).first;
        await tester.ensureVisible(dropdown);
        await tester.tap(dropdown);
        await tester.pumpAndSettle();
        await tester.tap(find.text('$days').last);
        await tester.pumpAndSettle();
      }

      await pickDays(5);
      await tester.ensureVisible(find.text('Work occasion'));
      await tester.tap(find.text('Work occasion'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      expect(capture.bodies, hasLength(1));
      var body = capture.bodies.single;
      expect(body['trip_duration_days'], 5);
      expect(body['purpose'], 'multi_context_evaluation');
      final contexts = body['contexts'] as List;
      expect(contexts.length, 2);
      expect((contexts[0] as Map)['context_id'], 'travel');
      expect((contexts[1] as Map)['context_id'], 'work');

      // Conditional limitation is shown without sufficiency claims.
      await tester.tap(find.text('Limits and assumptions'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Reusable pieces can cover multiple days'),
        findsOneWidget,
      );
      expect(find.textContaining('sufficient'), findsNothing);

      // Changing duration changes the outgoing request.
      await pickDays(3);
      await tester.ensureVisible(find.text('Check occasion guidance'));
      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();

      expect(capture.bodies, hasLength(2));
      body = capture.bodies.last;
      expect(body['trip_duration_days'], 3);
    });
  });
}
