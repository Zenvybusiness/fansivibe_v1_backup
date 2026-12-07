import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/home/data/today_look_models.dart';
import 'package:fansivibe/features/home/data/today_look_repository.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_repository.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_client.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_models.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_panel.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const _question = {
  'question_id': 'alternatives_scope',
  'prompt': 'Do you want alternatives from your existing wardrobe only?',
  'reason': 'Ownership changes which alternatives are real.',
  'affects': ['alternatives'],
  'kind': 'choice',
  'options': ['owned_only', 'all'],
};

Map<String, Object?> guidance({
  String status = 'supported',
  List<Map<String, Object?>> questions = const [],
}) => {
  'contract_version': 'k10.3.v1',
  'result_type': 'garment_guidance',
  'customer_eligible': false,
  'authorization': 'synthetic_internal',
  'status': status,
  'summary': 'The supplied garment information is supported for this request.',
  'dimensions': {
    'size_fit': {
      'status': 'needs_information',
      'findings': [
        {
          'subject': 'size_fit',
          'status': 'needs_information',
          'statement': 'Garment measurements are missing.',
          'claim_refs': [
            {'internal': 'must not render'},
          ],
          'conditions': <String>[],
          'limitations': <String>[],
        },
      ],
      'conditions': <String>[],
      'limitations': ['A size label alone does not establish physical fit.'],
    },
    'visual_effects': {
      'status': 'supported',
      'findings': [
        {
          'subject': 'visual_effects',
          'status': 'supported',
          'statement': 'Relaxed trousers keep a clean vertical line.',
          'conditions': <String>[],
          'limitations': <String>[],
        },
      ],
      'conditions': <String>[],
      'limitations': <String>[],
    },
    'comfort': {
      'status': 'supported_with_conditions',
      'findings': [
        {
          'subject': 'comfort',
          'status': 'supported_with_conditions',
          'statement': 'Cotton supports everyday movement.',
          'conditions': ['Actual comfort still depends on fit.'],
          'limitations': <String>[],
        },
      ],
      'conditions': <String>[],
      'limitations': <String>[],
    },
    'preferences': {
      'status': 'not_assessed',
      'findings': <Map<String, Object?>>[],
      'conditions': <String>[],
      'limitations': <String>[],
    },
    'context': {
      'status': 'not_assessed',
      'findings': <Map<String, Object?>>[],
      'conditions': <String>[],
      'limitations': <String>[],
    },
    'color': {
      'status': 'withheld',
      'findings': [
        {
          'subject': 'color',
          'status': 'withheld',
          'statement': 'A withheld color judgment must not render.',
          'conditions': <String>[],
          'limitations': <String>[],
        },
      ],
      'conditions': <String>[],
      'limitations': <String>[],
    },
    'garment_identity': {
      'status': 'supported',
      'findings': <Map<String, Object?>>[],
      'conditions': <String>[],
      'limitations': <String>[],
    },
  },
  'resolved_items': [
    {
      'item': {
        'item_id': 'item-1',
        'name': 'Relaxed Trousers',
        'category': 'bottoms',
        'fit': 'relaxed',
      },
      'role': 'bottoms',
      'resolution': 'exact',
      'operational_status': 'supported',
    },
  ],
  'physical_fit': {
    'status': 'needs_information',
    'findings': <Map<String, Object?>>[],
    'conditions': <String>[],
    'limitations': <String>[],
  },
  'visual': {
    'status': 'supported',
    'findings': <Map<String, Object?>>[],
    'conditions': <String>[],
    'limitations': <String>[],
  },
  'practical': {
    'status': 'supported_with_conditions',
    'findings': <Map<String, Object?>>[],
    'conditions': <String>[],
    'limitations': <String>[],
  },
  'preferences': {
    'status': 'not_assessed',
    'findings': <Map<String, Object?>>[],
    'conditions': <String>[],
    'limitations': <String>[],
  },
  'context': {
    'status': 'not_assessed',
    'findings': <Map<String, Object?>>[],
    'conditions': <String>[],
    'limitations': <String>[],
  },
  'color': {
    'status': 'withheld',
    'findings': <Map<String, Object?>>[],
    'conditions': <String>[],
    'limitations': <String>[],
  },
  'alternatives': [
    {
      'kind': 'silhouette',
      'replaces_item_id': 'item-1',
      'alternative_canonical_id': 'straight',
      'alternative_name': 'Straight leg',
      'changes': 'A straighter line removes excess volume.',
      'preserves': ['waist position'],
      'addresses': ['silhouette'],
      'limitations': ['Physical fit remains unknown.'],
      'evidence_required': ['garment measurements'],
      'owned': null,
      'available': null,
      'affordability': 'unknown',
      'physical_fit_unknown': true,
    },
  ],
  'questions': questions,
  'limitations': ['Guidance applies to this check only.'],
  'information': {
    'retrieval': {'wardrobe_complete': true},
  },
  'eligibility': {
    'customer_eligible': false,
    'authorization': 'synthetic_internal',
  },
  'learning': {
    'temporary_only': true,
    'persisted': false,
    'temporary_answers_applied': false,
    'durable_updates': 0,
  },
  'coverage': {'size_fit': 'needs_information'},
};

http.Response fixture({
  String status = 'supported',
  List<Map<String, Object?>>? questions,
  String? continuation,
  int code = 200,
}) => http.Response(
  jsonEncode(guidance(status: status, questions: questions ?? const [])),
  code,
  headers: {if (continuation != null) 'garment-continuation': continuation},
);

GarmentGuidanceService serviceWith(
  Future<http.Response> Function(http.Request) handler,
) => GarmentGuidanceService(
  client: GarmentGuidanceClient(
    client: MockClient(handler),
    baseUrl: 'http://garment.test',
  ),
);

const _request = GarmentGuidanceRequest(
  items: [
    GarmentGuidanceItem(
      itemId: 'item-1',
      name: 'Relaxed Trousers',
      category: 'bottoms',
      fit: 'relaxed',
      material: 'cotton',
      owned: true,
    ),
  ],
  purpose: 'fit_direction',
  occasion: 'date',
  wantsAlternatives: true,
);

class _StubWardrobeRepository implements WardrobeRepository {
  _StubWardrobeRepository(this.item);

  final WardrobeItemData item;

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async => item;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _StubOutfitRepository implements OutfitBuilderRepository {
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
  }) async => const OutfitCompositionResult.noneAvailable();

  @override
  Future<OutfitResult> generateOutfit({
    required String occasion,
    required String mood,
    required String fit,
    required String colorPalette,
    String? seed,
    List<String>? preferredItemIds,
  }) async => OutfitResult.noneAvailable();

  @override
  Future<SavedOutfit?> saveOutfit({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async => null;

  @override
  Future<List<OutfitCandidateItem>> getCandidates({
    required String slot,
    List<String>? currentGarmentIds,
    int limit = 20,
  }) async => const [];

  @override
  Future<OutfitSlotSwapResponse?> swapSlot({
    required OutfitSlotSwapRequest request,
  }) async => null;
}

Widget panelHost(GarmentGuidanceService service) => MaterialApp(
  theme: ThemeData(
    brightness: Brightness.dark,
    scaffoldBackgroundColor: FansivibeColors.background,
  ),
  home: Scaffold(
    body: SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: GarmentGuidancePanel(service: service, request: _request),
    ),
  ),
);

Future<void> pumpPanel(
  WidgetTester tester,
  GarmentGuidanceService service,
) async {
  await tester.pumpWidget(panelHost(service));
  await tester.pump();
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });

  tearDown(LocalStorage.resetForTest);

  group('K10.4 transport', () {
    test('guest evaluate uses the ephemeral endpoint', () async {
      late http.Request captured;
      final client = GarmentGuidanceClient(
        client: MockClient((request) async {
          captured = request;
          return fixture(continuation: 'opaque');
        }),
        baseUrl: 'http://garment.test',
      );

      final outcome = await client.evaluate(_request);

      expect(outcome.continuation, 'opaque');
      expect(captured.method, 'POST');
      expect(captured.url.path, '/v1/analysis/garment/guidance/v1/ephemeral');
      expect(captured.headers['Authorization'], isNull);
      final body = jsonDecode(captured.body) as Map<String, dynamic>;
      expect(body['contract_version'], 'k10.3.v1');
      expect(body['operation'], 'evaluate');
      expect(body.containsKey('user_id'), isFalse);
      expect(body.containsKey('owner_id'), isFalse);
    });

    test('owner evaluate uses the owner endpoint and token', () async {
      LocalStorage.authToken = 'fixture-token';
      late http.Request captured;
      final client = GarmentGuidanceClient(
        client: MockClient((request) async {
          captured = request;
          return fixture();
        }),
        baseUrl: 'http://garment.test',
      );

      await client.evaluate(_request);

      expect(captured.url.path, '/v1/analysis/garment/guidance/v1');
      expect(captured.headers['Authorization'], 'Bearer fixture-token');
    });

    test('answer sends the opaque continuation and one answer', () async {
      late http.Request captured;
      final client = GarmentGuidanceClient(
        client: MockClient((request) async {
          captured = request;
          return fixture();
        }),
        baseUrl: 'http://garment.test',
      );

      await client.answer(
        continuation: 'opaque',
        initial: _request,
        questionId: 'alternatives_scope',
        value: 'owned_only',
        answers: [
          {'key': 'garment_subtype', 'value': 'trousers'},
        ],
      );

      final body = jsonDecode(captured.body) as Map<String, dynamic>;
      expect(body['operation'], 'answer');
      expect(body['continuation'], 'opaque');
      expect(body['initial'], _request.toJson());
      expect(body['answers'], [
        {'key': 'garment_subtype', 'value': 'trousers'},
      ]);
      expect(body['answer'], {
        'key': 'alternatives_scope',
        'value': 'owned_only',
      });
    });

    test(
      '503 knowledge_unavailable is a result, not a transport failure',
      () async {
        final client = GarmentGuidanceClient(
          client: MockClient(
            (_) async => fixture(status: 'knowledge_unavailable', code: 503),
          ),
          baseUrl: 'http://garment.test',
        );

        final outcome = await client.evaluate(_request);

        expect(outcome.failure, isNull);
        expect(
          outcome.result?.status,
          GarmentGuidanceStatus.knowledgeUnavailable,
        );
      },
    );

    test('HTTP failures map to recoverable user states', () async {
      for (final entry in {
        409: GarmentGuidanceFailureKind.expired,
        422: GarmentGuidanceFailureKind.invalidAnswer,
        404: GarmentGuidanceFailureKind.profileNotFound,
        401: GarmentGuidanceFailureKind.sessionChanged,
      }.entries) {
        final client = GarmentGuidanceClient(
          client: MockClient((_) async => http.Response('{}', entry.key)),
          baseUrl: 'http://garment.test',
        );
        final outcome = await client.evaluate(_request);
        expect(outcome.failure?.kind, entry.value);
      }
    });

    test('unknown status and malformed contract fail closed', () async {
      for (final body in [
        {
          'contract_version': 'k10.3.v1',
          'result_type': 'garment_guidance',
          'status': 'invented_success',
        },
        {
          'contract_version': 'k10.2.v1',
          'result_type': 'garment_guidance',
          'status': 'supported',
        },
      ]) {
        final client = GarmentGuidanceClient(
          client: MockClient((_) async => http.Response(jsonEncode(body), 200)),
          baseUrl: 'http://garment.test',
        );
        final outcome = await client.evaluate(_request);
        expect(outcome.result, isNull);
        expect(
          outcome.failure?.kind,
          GarmentGuidanceFailureKind.invalidResponse,
        );
      }
    });

    test('disposed service ignores an in-flight response', () async {
      final response = Completer<http.Response>();
      final service = GarmentGuidanceService(
        client: GarmentGuidanceClient(
          client: MockClient((_) => response.future),
          baseUrl: 'http://garment.test',
        ),
      );

      final pending = service.evaluate(_request);
      service.dispose();
      response.complete(fixture());

      await pending;
    });
  });

  group('K10.4 service', () {
    test('restart clears the previous answer and continuation', () async {
      var calls = 0;
      final service = serviceWith((_) async {
        calls++;
        return calls == 1
            ? fixture(questions: [_question], continuation: 'opaque')
            : fixture();
      });
      addTearDown(service.dispose);

      await service.evaluate(_request);
      expect(service.canAnswerMore, isTrue);
      expect(service.answerableQuestions, hasLength(1));

      await service.answer(service.answerableQuestions.first, 'all');
      expect(service.canAnswerMore, isFalse);

      await service.evaluate(_request);
      expect(service.result?.status, GarmentGuidanceStatus.supported);
      expect(service.canAnswerMore, isFalse);
      expect(service.answerableQuestions, isEmpty);
    });

    test('auth changes discard the live conversation', () async {
      final service = serviceWith(
        (_) async => fixture(questions: [_question], continuation: 'opaque'),
      );
      addTearDown(service.dispose);

      await service.evaluate(_request);
      expect(service.result, isNotNull);

      LocalStorage.authToken = 'fixture-token';
      await AuthSession.clearSession();

      expect(service.result, isNull);
      expect(service.failure, isNull);
      expect(service.canAnswerMore, isFalse);
    });
  });

  group('Garment guidance panel', () {
    testWidgets('requests nothing until the user taps', (tester) async {
      var calls = 0;
      final service = serviceWith((_) async {
        calls++;
        return fixture();
      });
      addTearDown(service.dispose);

      await pumpPanel(tester, service);

      expect(calls, 0);
      expect(find.text('Check garment guidance'), findsOneWidget);
      expect(find.text('Garment Guidance'), findsOneWidget);
    });

    testWidgets('renders fit, visual, practical, alternatives, and limits', (
      tester,
    ) async {
      final service = serviceWith((_) async => fixture());
      addTearDown(service.dispose);

      await pumpPanel(tester, service);
      await tester.tap(find.text('Check garment guidance'));
      await tester.pumpAndSettle();

      expect(find.text('Supported'), findsOneWidget);
      expect(find.text('Internal check'), findsOneWidget);
      expect(find.text('Not customer guidance'), findsOneWidget);
      expect(find.text('Physical fit'), findsOneWidget);
      expect(find.text('Garment measurements are missing.'), findsOneWidget);
      expect(find.text('Visual direction'), findsOneWidget);
      expect(find.text('Practical suitability'), findsOneWidget);
      expect(find.text('Straight leg'), findsOneWidget);
      expect(find.text('Physical fit remains unknown.'), findsOneWidget);
      expect(find.text('must not render'), findsNothing);
      expect(
        find.text('A withheld color judgment must not render.'),
        findsNothing,
      );

      await tester.ensureVisible(find.text('Limits and assumptions'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Limits and assumptions'));
      await tester.pumpAndSettle();
      expect(find.text('Guidance applies to this check only.'), findsOneWidget);
      expect(
        find.text('A size label alone does not establish physical fit.'),
        findsWidgets,
      );
    });

    testWidgets('answers a backend question and applies the continuation', (
      tester,
    ) async {
      var calls = 0;
      final service = serviceWith((_) async {
        calls++;
        return calls == 1
            ? fixture(questions: [_question], continuation: 'opaque')
            : fixture();
      });
      addTearDown(service.dispose);

      await pumpPanel(tester, service);
      await tester.tap(find.text('Check garment guidance'));
      await tester.pumpAndSettle();

      expect(
        find.text('Do you want alternatives from your existing wardrobe only?'),
        findsOneWidget,
      );
      await tester.ensureVisible(find.text('owned only'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('owned only'));
      await tester.pumpAndSettle();

      expect(calls, 2);
      expect(
        find.text('Do you want alternatives from your existing wardrobe only?'),
        findsNothing,
      );
    });

    testWidgets('unavailable guidance is honest and offers an explicit retry', (
      tester,
    ) async {
      final service = serviceWith(
        (_) async => fixture(status: 'knowledge_unavailable', code: 503),
      );
      addTearDown(service.dispose);

      await pumpPanel(tester, service);
      await tester.tap(find.text('Check garment guidance'));
      await tester.pumpAndSettle();

      expect(find.text('Not available yet'), findsOneWidget);
      expect(find.text('Check again'), findsOneWidget);
    });

    testWidgets('expired continuation starts a fresh check on request', (
      tester,
    ) async {
      var calls = 0;
      final service = serviceWith((_) async {
        calls++;
        return calls == 1 ? http.Response('{}', 409) : fixture();
      });
      addTearDown(service.dispose);

      await pumpPanel(tester, service);
      await tester.tap(find.text('Check garment guidance'));
      await tester.pumpAndSettle();

      expect(find.textContaining('expired'), findsOneWidget);
      await tester.tap(find.text('Start a fresh check'));
      await tester.pumpAndSettle();

      expect(calls, 2);
      expect(find.text('Supported'), findsOneWidget);
    });
  });

  group('K10.5 backend contract fixtures', () {
    Future<GarmentGuidanceResult> load(String name) async {
      final raw = await File(
        'test/fixtures/garment_guidance/$name',
      ).readAsString();
      return GarmentGuidanceResult.fromJson(
        Map<String, dynamic>.from(jsonDecode(raw) as Map),
      );
    }

    test('parses actual backend evaluation responses', () async {
      final general = await load('evaluate_supported_with_conditions.json');
      expect(
        general.status,
        GarmentGuidanceStatus.supportedWithConditions,
      );
      expect(general.isCustomerEligible, isFalse);

      final needsInfo = await load('evaluate_needs_information.json');
      expect(needsInfo.status, GarmentGuidanceStatus.needsInformation);
      expect(needsInfo.questions, isNotEmpty);

      final alternatives = await load('evaluate_alternatives_assessed.json');
      expect(alternatives.alternatives, isNotEmpty);
      expect(
        alternatives.alternatives.any((item) => item.kind == 'product'),
        isTrue,
      );
    });
  });

  group('K10.5 feature surfaces', () {
    testWidgets('Wardrobe item details exposes guidance for one item', (
      tester,
    ) async {
      final item = WardrobeMockData.items.first;
      final service = serviceWith((_) async => fixture());

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            brightness: Brightness.dark,
            scaffoldBackgroundColor: FansivibeColors.background,
          ),
          home: WardrobeItemDetailsScreen(
            itemId: item.id,
            repository: _StubWardrobeRepository(item),
            garmentGuidanceServiceFactory: () => service,
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Check garment guidance'));
      expect(find.text('Check garment guidance'), findsOneWidget);
    });

    testWidgets('Outfit recommendation exposes guidance for the outfit', (
      tester,
    ) async {
      final recommendation = OutfitRecommendation.fromJson({
        'title': 'Office Outfit',
        'matchScore': 0.87,
        'components': [
          {
            'id': '78ff3686-c950-4cd6-84c3-7e18d6634dfa',
            'name': 'White Tee',
            'category': 'tops',
            'color': 'white',
            'reason': 'Chosen tops piece for your office outfit',
          },
        ],
        'reasons': ['Matched for Office.'],
        'colorHarmony': 'Neutral palette.',
        'bodyFit': 'Assembled for a relaxed fit.',
        'occasionMatch': 'Matched for office.',
        'styleScoreImpact': '87% ensemble match.',
        'improvementSuggestion': 'Consider footwear.',
        'selectedOccasion': 'office',
        'selectedMood': 'classic',
        'selectedColorPalette': 'warm',
      });
      final service = serviceWith((_) async => fixture());

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            brightness: Brightness.dark,
            scaffoldBackgroundColor: FansivibeColors.background,
          ),
          home: OutfitRecommendationScreen(
            recommendation: recommendation,
            request: const OutfitGenerateRequest(
              occasion: 'office',
              mood: 'classic',
              fit: 'relaxed',
              colorPalette: 'warm',
            ),
            outfitRepository: _StubOutfitRepository(),
            garmentGuidanceServiceFactory: () => service,
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Check garment guidance'));
      expect(find.text('Check garment guidance'), findsOneWidget);
    });
  });

  group('Today\'s Look integration', () {
    testWidgets('wires look components into garment guidance', (tester) async {
      Map<String, dynamic>? capturedBody;
      final service = serviceWith((request) async {
        capturedBody = jsonDecode(request.body) as Map<String, dynamic>;
        return fixture();
      });

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            brightness: Brightness.dark,
            scaffoldBackgroundColor: FansivibeColors.background,
          ),
          home: DailyOutfitScreen(
            todayLookRepository: _FakeTodayLookRepository(),
            garmentGuidanceServiceFactory: () => service,
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(capturedBody, isNull);
      await tester.ensureVisible(find.text('Check garment guidance'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Check garment guidance'));
      await tester.pumpAndSettle();

      final items = capturedBody!['items'] as List<dynamic>;
      expect(items, hasLength(3));
      expect(
        items.map((item) => (item as Map)['name']),
        containsAll([
          'Charcoal Blazer',
          'Off-White Crewneck',
          'Charcoal Trousers',
        ]),
      );
      expect(capturedBody!['occasion'], 'date');
      expect(capturedBody!['wants_alternatives'], isTrue);
    });
  });
}

const String _uuid1 = '78ff3686-c950-4cd6-84c3-7e18d6634dfa';
const String _uuid2 = '4412f646-56a9-4afa-8717-b330da03b3d0';
const String _uuid3 = '9d8f2c1a-3b4e-4f5a-8c6d-7e8f9a0b1c2d';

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
    {
      'id': _uuid3,
      'name': 'Charcoal Trousers',
      'category': 'bottoms',
      'color': 'Charcoal',
      'material': 'Wool',
    },
  ],
  'reasons': ['Grounded in owned wardrobe staples'],
  'wardrobeContext': {'totalItems': 12, 'matchingItems': 3},
  'alternatives': <Map<String, dynamic>>[],
  'selectedItemIds': [_uuid1, _uuid2, _uuid3],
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
