import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/home/data/today_look_models.dart';
import 'package:fansivibe/features/home/data/today_look_repository.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_client.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_models.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_panel.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const _question = {
  'question_id': 'resolve-coat',
  'prompt': 'Which color is the coat?',
  'reason': 'The supplied color was not recognized.',
  'affects': ['relationships'],
  'kind': 'color',
  'options': <String>[],
  'raw_value': 'Mystery blue',
  'item_ids': ['coat-1'],
};

Map<String, Object?> guidance({
  String status = 'supported',
  List<Map<String, Object?>> questions = const [],
  String? continuation,
  int code = 200,
}) => {
  'contract_version': 'k9.3.v1',
  'result_type': 'color_guidance',
  'customer_eligible': false,
  'authorization': 'synthetic_internal',
  'status': status,
  'summary': 'Navy and cream form a clear tonal contrast.',
  'dimensions': {
    'relationships': {
      'status': 'supported',
      'findings': [
        {
          'subject': 'relationships',
          'status': 'supported',
          'statement': 'Navy and cream form a clear tonal pair.',
          'conditions': <String>[],
          'limitations': <String>[],
        },
      ],
      'conditions': <String>[],
      'limitations': <String>[],
      'claim_refs': [
        {'internal': 'must not render'},
      ],
    },
    'appearance_coordination': {
      'status': 'withheld',
      'findings': [
        {
          'subject': 'appearance_coordination',
          'status': 'withheld',
          'statement': 'A near-face appearance judgment must not render.',
          'conditions': <String>[],
          'limitations': <String>[],
        },
      ],
      'conditions': <String>[],
      'limitations': <String>[],
    },
  },
  'resolved_items': [
    {
      'item': {
        'item_id': 'coat-1',
        'name': 'Wool Coat',
        'color': 'Navy',
        'role': 'outerwear',
      },
      'role': 'outerwear',
      'raw': 'Navy',
      'resolution': 'exact',
      'canonical_id': 'navy',
      'canonical_ids': ['navy'],
      'operational_status': 'supported',
      'issue': null,
    },
  ],
  'palette': {
    'requested': 'cool',
    'status': 'supported',
    'interpretation': 'The requested palette leans cool.',
    'conditions': <String>[],
    'limitations': ['Palette membership is qualitative.'],
  },
  'preferences': {
    'preferred': {'state': 'unknown', 'values': <String>[]},
    'disliked': {'state': 'unknown', 'values': <String>[]},
    'exclusions': {'state': 'unknown', 'values': <String>[]},
    'effects': <String>[],
    'conflicts': <String>[],
    'preference_mode': 'merge',
  },
  'alternatives': [
    {
      'replaces_item_id': 'coat-1',
      'replaces_color': 'Navy',
      'alternative_item_id': 'coat-2',
      'alternative_color': 'Charcoal',
      'kind': 'neutral_anchor',
      'available': true,
      'owned': true,
      'affordability': 'owned',
      'reason': 'Charcoal is an available neutral anchor, not an exact match.',
    },
  ],
  'questions': questions,
  'limitations': ['No universal contrast ratio is applied.'],
  'learning': {
    'temporary_only': true,
    'persisted': false,
    'temporary_answers_applied': false,
  },
  'eligibility': {
    'customer_eligible': false,
    'authorization': 'synthetic_internal',
  },
  'coverage': {'relationships': status},
};

http.Response fixture({
  String status = 'supported',
  List<Map<String, Object?>>? questions,
  String? continuation,
  int code = 200,
}) => http.Response(
  jsonEncode(
    guidance(
      status: status,
      questions: questions ?? const [],
      continuation: continuation,
    ),
  ),
  code,
  headers: {if (continuation != null) 'Color-Continuation': continuation},
);

ColorGuidanceService serviceWith(
  Future<http.Response> Function(http.Request) handler,
) => ColorGuidanceService(
  client: ColorGuidanceClient(
    client: MockClient(handler),
    baseUrl: 'http://color.test',
  ),
);

const _request = ColorGuidanceRequest(
  items: [
    ColorGuidanceItem(
      color: 'Navy',
      itemId: 'coat-1',
      name: 'Wool Coat',
      role: 'outerwear',
      category: 'outerwear',
      material: 'wool',
      owned: true,
    ),
  ],
  palette: 'cool',
  occasion: 'date',
  wantsAlternatives: true,
);

Widget panelHost(ColorGuidanceService service) => MaterialApp(
  theme: ThemeData(
    brightness: Brightness.dark,
    scaffoldBackgroundColor: FansivibeColors.background,
  ),
  home: Scaffold(
    body: SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: ColorGuidancePanel(service: service, request: _request),
    ),
  ),
);

Future<void> pumpPanel(
  WidgetTester tester,
  ColorGuidanceService service,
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

  group('K9.3 transport', () {
    test(
      'guest evaluate uses ephemeral transport without owner data',
      () async {
        late http.Request captured;
        final client = ColorGuidanceClient(
          client: MockClient((request) async {
            captured = request;
            return fixture(continuation: 'opaque');
          }),
          baseUrl: 'http://color.test',
        );

        final outcome = await client.evaluate(_request);

        expect(outcome.continuation, 'opaque');
        expect(captured.method, 'POST');
        expect(captured.url.path, '/v1/analysis/color/guidance/v1/ephemeral');
        expect(captured.headers['Authorization'], isNull);
        final body = jsonDecode(captured.body) as Map<String, dynamic>;
        expect(body['contract_version'], 'k9.3.v1');
        expect(body['operation'], 'evaluate');
        expect(body['items'], isA<List<dynamic>>());
        expect(body['wants_alternatives'], isTrue);
        expect(body.containsKey('user_id'), isFalse);
        expect(body.containsKey('owner_id'), isFalse);
      },
    );

    test(
      'owner evaluate uses the owner endpoint with the session token',
      () async {
        LocalStorage.authToken = 'fixture-token';
        late http.Request captured;
        final client = ColorGuidanceClient(
          client: MockClient((request) async {
            captured = request;
            return fixture();
          }),
          baseUrl: 'http://color.test',
        );

        await client.evaluate(_request);

        expect(captured.url.path, '/v1/analysis/color/guidance/v1');
        expect(captured.headers['Authorization'], 'Bearer fixture-token');
        final body = jsonDecode(captured.body) as Map<String, dynamic>;
        expect(body.containsKey('user_id'), isFalse);
      },
    );

    test('answer sends the opaque continuation and a single answer', () async {
      late http.Request captured;
      final client = ColorGuidanceClient(
        client: MockClient((request) async {
          captured = request;
          return fixture();
        }),
        baseUrl: 'http://color.test',
      );

      await client.answer(
        continuation: 'opaque',
        questionId: 'resolve-coat',
        value: 'Ivory',
      );

      final body = jsonDecode(captured.body) as Map<String, dynamic>;
      expect(body['operation'], 'answer');
      expect(body['continuation'], 'opaque');
      expect(body['answer'], {'key': 'resolve-coat', 'value': 'Ivory'});
    });

    test('disposed service ignores an in-flight response', () async {
      final response = Completer<http.Response>();
      final service = ColorGuidanceService(
        client: ColorGuidanceClient(
          client: MockClient((_) => response.future),
          baseUrl: 'http://color.test',
        ),
      );

      final pending = service.evaluate(_request);
      service.dispose();
      response.complete(fixture());

      await pending;
    });

    test(
      '503 knowledge_unavailable is a result, not a transport failure',
      () async {
        final client = ColorGuidanceClient(
          client: MockClient(
            (_) async => fixture(status: 'knowledge_unavailable', code: 503),
          ),
          baseUrl: 'http://color.test',
        );

        final outcome = await client.evaluate(_request);

        expect(outcome.failure, isNull);
        expect(
          outcome.result?.status,
          ColorGuidanceStatus.knowledgeUnavailable,
        );
      },
    );

    test('HTTP failures map to recoverable user states', () async {
      var failureKind = '';
      for (final entry in {
        409: ColorGuidanceFailureKind.expired,
        422: ColorGuidanceFailureKind.invalidAnswer,
        404: ColorGuidanceFailureKind.profileNotFound,
      }.entries) {
        final client = ColorGuidanceClient(
          client: MockClient((_) async => http.Response('{}', entry.key)),
          baseUrl: 'http://color.test',
        );
        final outcome = await client.evaluate(_request);
        failureKind = outcome.failure?.kind.name ?? '';
        expect(outcome.failure?.kind, entry.value);
      }
      expect(failureKind, 'profileNotFound');
    });

    test('malformed success bodies fail closed', () async {
      final client = ColorGuidanceClient(
        client: MockClient(
          (_) async => http.Response('{"contract_version":"k9.4.v0"}', 200),
        ),
        baseUrl: 'http://color.test',
      );

      final outcome = await client.evaluate(_request);

      expect(outcome.result, isNull);
      expect(outcome.failure?.kind, ColorGuidanceFailureKind.invalidResponse);
    });
  });

  group('Color guidance panel', () {
    testWidgets('requests nothing until the user taps', (tester) async {
      var calls = 0;
      final service = serviceWith((_) async {
        calls++;
        return fixture();
      });
      addTearDown(service.dispose);

      await pumpPanel(tester, service);

      expect(calls, 0);
      expect(find.text('Check color guidance'), findsOneWidget);
    });

    testWidgets('renders named swatches, palette, alternatives, limits', (
      tester,
    ) async {
      final service = serviceWith((_) async => fixture());
      addTearDown(service.dispose);

      await pumpPanel(tester, service);
      await tester.tap(find.text('Check color guidance'));
      await tester.pumpAndSettle();

      expect(find.text('Supported'), findsOneWidget);
      expect(
        find.text('Navy and cream form a clear tonal contrast.'),
        findsOneWidget,
      );
      expect(find.text('Navy'), findsOneWidget);
      expect(find.text('Directional alternatives'), findsOneWidget);
      expect(find.textContaining('not an exact match'), findsOneWidget);
      expect(find.text('Owned'), findsOneWidget);
      expect(find.text('must not render'), findsNothing);
      expect(
        find.text('A near-face appearance judgment must not render.'),
        findsNothing,
      );

      await tester.tap(find.text('Limits and assumptions'));
      await tester.pumpAndSettle();
      expect(
        find.text('No universal contrast ratio is applied.'),
        findsOneWidget,
      );
      expect(find.text('Palette membership is qualitative.'), findsOneWidget);
    });

    testWidgets('answers a clarification and applies the continuation', (
      tester,
    ) async {
      var calls = 0;
      final service = serviceWith((request) async {
        calls++;
        if (calls == 1) {
          return fixture(questions: [_question], continuation: 'opaque');
        }
        return fixture();
      });
      addTearDown(service.dispose);

      await pumpPanel(tester, service);
      await tester.tap(find.text('Check color guidance'));
      await tester.pumpAndSettle();

      expect(find.text('Which color is the coat?'), findsOneWidget);
      await tester.enterText(find.byType(TextField), 'Ivory');
      await tester.ensureVisible(find.text('Apply'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Apply'));
      await tester.pumpAndSettle();

      expect(calls, 2);
      expect(find.text('Which color is the coat?'), findsNothing);
    });

    testWidgets('unavailable guidance is honest and offers an explicit retry', (
      tester,
    ) async {
      final service = serviceWith(
        (_) async => fixture(status: 'knowledge_unavailable', code: 503),
      );
      addTearDown(service.dispose);

      await pumpPanel(tester, service);
      await tester.tap(find.text('Check color guidance'));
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
      await tester.tap(find.text('Check color guidance'));
      await tester.pumpAndSettle();

      expect(find.textContaining('expired'), findsOneWidget);
      await tester.tap(find.text('Start a fresh check'));
      await tester.pumpAndSettle();

      expect(calls, 2);
      expect(find.text('Supported'), findsOneWidget);
    });
  });

  group('Today\'s Look integration', () {
    testWidgets('panel is dormant and sends the look colors on tap', (
      tester,
    ) async {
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
            colorGuidanceServiceFactory: () => service,
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(capturedBody, isNull);
      await tester.ensureVisible(find.text('Check color guidance'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Check color guidance'));
      await tester.pumpAndSettle();

      final items = capturedBody!['items'] as List<dynamic>;
      expect(items, hasLength(3));
      expect(
        items.map((item) => (item as Map)['color']),
        containsAll(['Charcoal', 'Off-White']),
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
