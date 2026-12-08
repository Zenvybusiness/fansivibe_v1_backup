import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_client.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_panel.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/utils/currency_formatter.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const String _baseUrl = 'https://api.test.local';

OccasionGuidanceClient _client(
  Future<http.Response> Function(http.Request request) handler,
) => OccasionGuidanceClient(
  client: MockClient(handler),
  baseUrl: _baseUrl,
  timeout: const Duration(seconds: 5),
);

Map<String, dynamic> _subject(String key, String statement) => {
  'status': 'supported',
  'findings': [
    {
      'subject': key,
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

Map<String, dynamic> _k13Response({
  String overallStatus = 'supported',
  String summary = 'This works for a wedding with your preparation time.',
  List<Map<String, dynamic>> questions = const [],
}) => {
  'contract_version': kOccasionGuidanceContractVersion,
  'evaluation_version': kOccasionGuidanceEvaluationVersion,
  'result_type': kOccasionGuidanceResultType,
  'evaluation_purpose': 'complete_outfit_evaluation',
  'overall_status': overallStatus,
  'summary': summary,
  'subject_findings': {
    'occasion_and_context_fundamentals': _subject(
      'occasion_and_context_fundamentals',
      'A formal dress suits an outdoor wedding.',
    ),
    'comfort_movement_and_functional_intelligence': _subject(
      'comfort_movement_and_functional_intelligence',
      'Heels may be uncomfortable for lawn walking.',
    ),
  },
  'contextual_suitability_findings': [
    {
      'statement': 'A formal dress suits an outdoor wedding.',
      'conditions': <String>[],
      'limitations': <String>[],
      'claim_refs': <String>[],
      'evidence_refs': <String>[],
    },
  ],
  'practical_feasibility_findings': [
    {
      'statement': 'Heels may be uncomfortable on a lawn.',
      'conditions': ['Lawn surface'],
      'limitations': <String>[],
      'claim_refs': <String>[],
      'evidence_refs': <String>[],
    },
  ],
  'conflicts': <Map<String, dynamic>>[],
  'conditional_limitations': <String>[],
  'budget_findings': {
    'findings': [
      {
        'statement': 'The outfit stays within the stated budget.',
        'conditions': <String>[],
        'limitations': <String>[],
        'claim_refs': <String>[],
        'evidence_refs': <String>[],
      },
    ],
  },
  'currency': 'INR',
  'ownership_and_availability_evidence': <Map<String, dynamic>>[],
  'actual_alternative_evaluations': <Map<String, dynamic>>[],
  'preserved_item_identities': <String>[],
  'clarification_questions': questions,
  'user_model_consumption': <Map<String, dynamic>>[],
  'contextual_information_scope': <String, dynamic>{},
  'knowledge_eligibility_state': {'customer_eligible': true},
};

Map<String, dynamic> _question(String id, {String kind = 'text'}) => {
  'question_id': id,
  'prompt': 'Question $id?',
  'reason': 'It changes the guidance.',
  'affects': ['weather'],
  'kind': kind,
  'options': kind == 'choice' ? ['indoor', 'outdoor'] : <String>[],
};

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    LocalStorage.authToken = null;
  });

  group('K13.4 request serialization', () {
    test('evaluate carries no contract version or owner fields', () {
      final json = const OccasionGuidanceRequest(
        occasion: 'wedding',
        exposure: OccasionExposure.outdoor,
        tripDurationDays: 3,
        budgetCurrency: 'USD',
        maxBudget: 500,
      ).toEvaluateJson();

      expect(json['operation'], 'evaluate');
      expect(json['occasion'], 'wedding');
      expect(json['exposure'], 'outdoor');
      expect(json['trip_duration_days'], 3);
      expect(json['budget_currency'], 'USD');
      expect(json['contract_version'], isNull);
      expect(json['owner_id'], isNull);
      expect(json['eligible'], isNull);
    });

    test('unsupported budget currency is omitted', () {
      final json = const OccasionGuidanceRequest(
        budgetCurrency: 'XYZ',
        maxBudget: 500,
      ).toEvaluateJson();
      expect(json.containsKey('budget_currency'), isFalse);
    });

    test('answer embeds the verbatim initial evaluation and history', () {
      const initial = OccasionGuidanceRequest(occasion: 'wedding');
      final json = initial.toAnswerJson(
        continuation: 'cont-1',
        answers: const [
          OccasionAnswerInput(questionId: 'indoor_or_outdoor', value: 'indoor'),
        ],
        answer: const OccasionAnswerInput(
          questionId: 'specify_dress_code',
          value: 'formal',
        ),
      );

      expect(json['operation'], 'answer');
      expect(json['continuation'], 'cont-1');
      expect(json['initial'], initial.toEvaluateJson());
      expect(json['answers'], [
        {'question_id': 'indoor_or_outdoor', 'value': 'indoor'},
      ]);
      expect(json['answer'], {
        'question_id': 'specify_dress_code',
        'value': 'formal',
      });
    });
  });

  group('K13.4 response parsing', () {
    test('parses supported result and continuation header', () async {
      final client = _client(
        (_) async => http.Response(
          jsonEncode(_k13Response(questions: [_question('indoor_or_outdoor')])),
          200,
          headers: {'x-occasion-continuation': 'cont-1'},
        ),
      );

      final outcome = await client.evaluate(
        const OccasionGuidanceRequest(occasion: 'wedding'),
      );

      expect(outcome.failure, isNull);
      expect(outcome.continuation, 'cont-1');
      final result = outcome.result!;
      expect(result.isSupportedOrConditional, isTrue);
      expect(result.summary, contains('wedding'));
      expect(result.supportedStatements, isNotEmpty);
      expect(result.practicalStatements, isNotEmpty);
      expect(result.budgetStatements, isNotEmpty);
      expect(result.questions.single.questionId, 'indoor_or_outdoor');
    });

    test('contract mismatch is an invalid response', () async {
      final client = _client(
        (_) async => http.Response(
          jsonEncode(_k13Response()..['contract_version'] = 'k99.0.v0'),
          200,
        ),
      );
      final outcome = await client.evaluate(const OccasionGuidanceRequest());
      expect(
        outcome.failure?.kind,
        OccasionGuidanceFailureKind.invalidResponse,
      );
    });

    test('503 parses as knowledge_unavailable result', () async {
      final client = _client(
        (_) async => http.Response(
          jsonEncode(_k13Response(overallStatus: 'knowledge_unavailable')),
          503,
        ),
      );
      final outcome = await client.evaluate(const OccasionGuidanceRequest());
      expect(outcome.result?.isUnavailable, isTrue);
      expect(outcome.failure, isNull);
    });
  });

  group('K13.4 client transport', () {
    test('owner uses the owner path and bearer token', () async {
      LocalStorage.authToken = 'tok';
      late http.Request seen;
      final client = _client((request) async {
        seen = request;
        return http.Response(jsonEncode(_k13Response()), 200);
      });

      await client.evaluate(const OccasionGuidanceRequest());
      expect(seen.url.toString(), '$_baseUrl/v1/analysis/occasion/guidance/v1');
      expect(seen.headers['Authorization'], 'Bearer tok');
    });

    test('guest uses the ephemeral path without auth', () async {
      late http.Request seen;
      final client = _client((request) async {
        seen = request;
        return http.Response(jsonEncode(_k13Response()), 200);
      });

      await client.evaluate(const OccasionGuidanceRequest());
      expect(
        seen.url.toString(),
        '$_baseUrl/v1/analysis/occasion/guidance/v1/ephemeral',
      );
      expect(seen.headers.containsKey('Authorization'), isFalse);
    });

    test('guest answer is rejected locally without an HTTP call', () async {
      var calls = 0;
      final client = _client((_) async {
        calls++;
        return http.Response(jsonEncode(_k13Response()), 200);
      });

      final outcome = await client.answer(
        initial: const OccasionGuidanceRequest(),
        answers: const [],
        answer: const OccasionAnswerInput(questionId: 'q', value: 'v'),
        continuation: 'should-not-be-used',
      );
      expect(calls, 0);
      expect(outcome.failure?.kind, OccasionGuidanceFailureKind.invalidAnswer);
    });

    test('maps 401/404/409/422/500 and network failures', () async {
      Future<OccasionGuidanceFailureKind?> status(int code) async {
        final client = _client((_) async => http.Response('{}', code));
        final outcome = await client.evaluate(const OccasionGuidanceRequest());
        return outcome.failure?.kind;
      }

      expect(await status(401), OccasionGuidanceFailureKind.sessionChanged);
      expect(await status(404), OccasionGuidanceFailureKind.notFound);
      expect(await status(409), OccasionGuidanceFailureKind.expired);
      expect(await status(422), OccasionGuidanceFailureKind.invalidAnswer);
      expect(await status(500), OccasionGuidanceFailureKind.invalidResponse);

      final throwing = _client((_) async => throw Exception('offline'));
      final outcome = await throwing.evaluate(const OccasionGuidanceRequest());
      expect(outcome.failure?.kind, OccasionGuidanceFailureKind.network);
    });
  });

  group('K13.4 service', () {
    test('evaluate then answer preserves initial and answer history', () async {
      LocalStorage.authToken = 'tok';
      final bodies = <Map<String, dynamic>>[];
      var call = 0;
      final client = _client((request) async {
        bodies.add(jsonDecode(request.body) as Map<String, dynamic>);
        call++;
        final questions = call <= 2
            ? [
                _question('indoor_or_outdoor', kind: 'choice'),
                _question('specify_dress_code'),
              ]
            : <Map<String, dynamic>>[];
        return http.Response(
          jsonEncode(_k13Response(questions: questions)),
          200,
          headers: {'x-occasion-continuation': 'cont-$call'},
        );
      });
      final service = OccasionGuidanceService(client: client);
      addTearDown(service.dispose);

      await service.evaluate(
        const OccasionGuidanceRequest(occasion: 'wedding'),
      );
      expect(service.canAnswerMore, isTrue);
      expect(service.answerableQuestions.length, 2);

      await service.answer(service.answerableQuestions.first, 'outdoor');
      expect(service.answers.length, 1);
      expect(bodies[1]['operation'], 'answer');
      expect(bodies[1]['initial'], bodies[0]);
      expect(bodies[1]['answer'], {
        'question_id': 'indoor_or_outdoor',
        'value': 'outdoor',
      });

      await service.answer(service.answerableQuestions.last, 'formal');
      expect(service.answers.length, 2);
      expect(bodies[2]['answers'], [
        {'question_id': 'indoor_or_outdoor', 'value': 'outdoor'},
      ]);

      final prefs = await SharedPreferences.getInstance();
      expect(prefs.getKeys().where((key) => key.contains('occasion')), isEmpty);
    });

    test('guest correct is stateless and merges into active request', () async {
      final bodies = <Map<String, dynamic>>[];
      final client = _client((request) async {
        bodies.add(jsonDecode(request.body) as Map<String, dynamic>);
        return http.Response(jsonEncode(_k13Response()), 200);
      });
      final service = OccasionGuidanceService(client: client);
      addTearDown(service.dispose);

      await service.evaluate(const OccasionGuidanceRequest(occasion: 'party'));
      expect(service.canAnswerMore, isFalse);

      await service.correct(corrections: const {'exposure': 'outdoor'});
      expect(bodies[1]['operation'], 'correct');
      expect(bodies[1].containsKey('continuation'), isFalse);
      expect(service.activeRequest?.exposure, OccasionExposure.outdoor);
    });

    test('alternative with continuation sends initial and answers', () async {
      LocalStorage.authToken = 'tok';
      final bodies = <Map<String, dynamic>>[];
      final client = _client((request) async {
        bodies.add(jsonDecode(request.body) as Map<String, dynamic>);
        return http.Response(
          jsonEncode(_k13Response()),
          200,
          headers: {'x-occasion-continuation': 'cont-x'},
        );
      });
      final service = OccasionGuidanceService(client: client);
      addTearDown(service.dispose);

      await service.evaluate(const OccasionGuidanceRequest(occasion: 'office'));
      await service.evaluateAlternatives(const [
        OccasionAlternativeInput(alternativeId: 'alt-1'),
      ]);
      expect(bodies[1]['operation'], 'alternative');
      expect(bodies[1]['continuation'], 'cont-x');
      expect(bodies[1]['evaluation'], bodies[0]);
    });

    test('expired continuation clears state and allows restart', () async {
      LocalStorage.authToken = 'tok';
      var call = 0;
      final client = _client((_) async {
        call++;
        if (call == 1) {
          return http.Response(
            jsonEncode(_k13Response(questions: [_question('a')])),
            200,
            headers: {'x-occasion-continuation': 'cont-old'},
          );
        }
        return http.Response('{}', 409);
      });
      final service = OccasionGuidanceService(client: client);
      addTearDown(service.dispose);

      await service.evaluate(const OccasionGuidanceRequest());
      expect(service.canAnswerMore, isTrue);
      await service.answer(service.answerableQuestions.single, 'yes');
      expect(service.failure?.kind, OccasionGuidanceFailureKind.expired);
      expect(service.canAnswerMore, isFalse);
    });

    test('stale responses are ignored after a newer evaluation', () async {
      final first = Completer<http.Response>();
      final second = Completer<http.Response>();
      var call = 0;
      final client = _client((_) {
        call++;
        return call == 1 ? first.future : second.future;
      });
      final service = OccasionGuidanceService(client: client);
      addTearDown(service.dispose);

      final firstCall = service.evaluate(
        const OccasionGuidanceRequest(occasion: 'wedding'),
      );
      final secondCall = service.evaluate(
        const OccasionGuidanceRequest(occasion: 'office'),
      );
      second.complete(
        http.Response(jsonEncode(_k13Response(summary: 'FRESH')), 200),
      );
      await secondCall;
      first.complete(
        http.Response(jsonEncode(_k13Response(summary: 'STALE')), 200),
      );
      await firstCall;

      expect(service.result?.summary, 'FRESH');
    });

    test('authentication change clears private conversation state', () async {
      LocalStorage.authToken = 'tok';
      final client = _client(
        (_) async => http.Response(
          jsonEncode(_k13Response(questions: [_question('a')])),
          200,
          headers: {'x-occasion-continuation': 'cont-1'},
        ),
      );
      final service = OccasionGuidanceService(client: client);
      addTearDown(service.dispose);

      await service.evaluate(const OccasionGuidanceRequest());
      expect(service.canAnswerMore, isTrue);
      expect(service.hasStarted, isTrue);

      // Simulate sign-out / account switch: service listens to authVersion.
      AuthSession.authVersion.value++;
      expect(service.result, isNull);
      expect(service.answers, isEmpty);
      expect(service.canAnswerMore, isFalse);
      expect(service.hasStarted, isFalse);
    });
  });

  group('K13.4 currency formatter', () {
    test('uses real symbols, codes, and bare amounts without invention', () {
      expect(formatPrice(2499, currency: 'USD'), '\$2499');
      expect(formatPrice(42, currency: 'EUR'), '€42');
      expect(formatPrice(42, currency: 'INR'), '₹42');
      expect(formatPrice(42, currency: 'GBP'), '£42');
      expect(formatPrice(42, currency: 'AED'), 'AED 42');
      expect(formatPrice(42, currency: ''), '42');
      expect(formatPrice(42), '42');
      expect(formatPrice(0, currency: 'USD'), '\$0');
      expect(formatPrice(null, currency: 'USD'), isNull);
      expect(formatPrice(double.nan, currency: 'USD'), isNull);
    });
  });

  group('K13.4 panel', () {
    testWidgets('starts, shows guidance, and answers a question', (
      tester,
    ) async {
      LocalStorage.authToken = 'tok';
      var call = 0;
      final client = _client((request) async {
        call++;
        final questions = call == 1
            ? [_question('indoor_or_outdoor', kind: 'choice')]
            : <Map<String, dynamic>>[];
        return http.Response(
          jsonEncode(_k13Response(questions: questions)),
          200,
          headers: {'x-occasion-continuation': 'cont-$call'},
        );
      });
      final service = OccasionGuidanceService(client: client);
      addTearDown(service.dispose);

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(brightness: Brightness.dark),
          home: Scaffold(
            body: SingleChildScrollView(
              child: OccasionGuidancePanel(
                service: service,
                request: const OccasionGuidanceRequest(occasion: 'wedding'),
              ),
            ),
          ),
        ),
      );

      await tester.tap(find.text('Check occasion guidance'));
      await tester.pumpAndSettle();
      expect(find.textContaining('wedding'), findsWidgets);

      await tester.ensureVisible(find.text('Outdoors', skipOffstage: false));
      await tester.tap(find.text('Outdoors', skipOffstage: false));
      await tester.pumpAndSettle();
      expect(service.answers.length, 1);
    });
  });
}
