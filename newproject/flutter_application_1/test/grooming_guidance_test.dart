import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/grooming/data/grooming_client.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_service.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_input_screen.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_result_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const request = GroomingGuidanceRequest(
  journey: GuidanceJourney.grooming,
  objective: 'eyebrow_refinement',
);

Map<String, Object?> assessment({
  String type = 'general_guidance',
  String selection = 'eyebrow_refinement',
  String status = 'conditional_guidance',
  String summary = 'Compare the existing outline before proceeding.',
  List<Map<String, Object?>> actions = const [],
  List<Map<String, Object?>> children = const [],
  List<Map<String, Object?>> findings = const [],
}) => {
  'result_type': type,
  'selection': selection,
  'status': status,
  'summary': summary,
  'actions': actions,
  'children': children,
  'findings': findings,
};

const toolsQuestion = {
  'key': 'tools',
  'question': 'Which compatible tools are available?',
  'answer_target': 'tools',
  'affected': ['eyebrow_refinement'],
};

const arrange = {
  'activity': 'reversible_brow_arrangement',
  'regions': ['brows'],
  'required_resources': ['comb'],
  'required': true,
  'cadence': null,
};

http.Response fixtureResponse({
  String status = 'conditional_guidance',
  String version = 'k8r4.v1',
  List<Map<String, Object?>>? assessments,
  List<Map<String, Object?>> questions = const [],
  String? receipt,
  int code = 200,
}) => http.Response(
  jsonEncode({
    'contract_version': version,
    'status': status,
    'authorization': 'synthetic_only',
    'customer_eligible': false,
    'assessments': assessments ?? [assessment(status: status)],
    'questions': questions,
  }),
  code,
  headers: {if (receipt != null) 'Grooming-Continuation': receipt},
);

GroomingService serviceWith(
  Future<http.Response> Function(http.Request) handler,
) => GroomingService(client: GroomingClient(client: MockClient(handler)));

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  tearDown(LocalStorage.resetForTest);

  test(
    'guest and signed-in transport stay separate and omit owner data',
    () async {
      var count = 0;
      final client = GroomingClient(
        client: MockClient((request) async {
          expect(request.method, 'POST');
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(
            body.keys,
            unorderedEquals([
              'operation',
              'contract_version',
              'journey',
              'selection',
            ]),
          );
          if (count++ == 0) {
            expect(
              request.url.path,
              '/v1/analysis/grooming/guidance/v1/ephemeral',
            );
            expect(request.headers['Authorization'], isNull);
          } else {
            expect(request.url.path, '/v1/analysis/grooming/guidance/v1');
            expect(request.headers['Authorization'], 'Bearer fixture-token');
          }
          return fixtureResponse(receipt: 'opaque');
        }),
      );
      addTearDown(client.dispose);
      expect(
        (await client.postGuidance(request.toJson())).continuation,
        'opaque',
      );
      LocalStorage.authToken = 'fixture-token';
      expect(
        (await client.postGuidance(request.toJson())).result.status,
        GuidanceStatus.conditional,
      );
    },
  );

  test(
    'parses all result kinds and rejects unknown contracts and types',
    () async {
      final client = GroomingClient(
        client: MockClient(
          (_) async => fixtureResponse(
            status: 'partial_guidance',
            assessments: [
              assessment(
                type: 'beard_profile',
                selection: 'grooming-full-beard',
              ),
              assessment(actions: [arrange]),
              assessment(
                type: 'composed_activities',
                status: 'partial_guidance',
                children: [
                  assessment(actions: [arrange]),
                  assessment(
                    selection: 'neckline_refinement',
                    status: 'knowledge_unavailable',
                  ),
                ],
              ),
              assessment(type: 'supporting_information'),
            ],
          ),
        ),
      );
      addTearDown(client.dispose);
      final result = (await client.postGuidance(request.toJson())).result;
      expect(
        result.assessments.map((item) => item.type),
        GuidanceResultType.values,
      );
      expect(
        result.assessments[2].children[1].status,
        GuidanceStatus.unavailable,
      );
      for (final body in [
        fixtureResponse(version: 'unknown'),
        fixtureResponse(assessments: [assessment(type: 'unknown')]),
        fixtureResponse(code: 503),
      ]) {
        final unsupported = GroomingClient(
          client: MockClient((_) async => body),
        );
        addTearDown(unsupported.dispose);
        await expectLater(
          unsupported.postGuidance(request.toJson()),
          throwsA(GuidanceFailure.invalidResponse),
        );
      }
    },
  );

  test('503 unavailable is typed and discards a continuation header', () async {
    final client = GroomingClient(
      client: MockClient(
        (_) async => fixtureResponse(
          status: 'knowledge_unavailable',
          code: 503,
          receipt: 'unusable',
          assessments: [],
        ),
      ),
    );
    addTearDown(client.dispose);
    final result = await client.postGuidance(request.toJson());
    expect(result.result.status, GuidanceStatus.unavailable);
    expect(result.continuation, isNull);
  });

  test(
    'answers replace the receipt, allow correction, and stop without a fresh header',
    () async {
      final submitted = <Map<String, dynamic>>[];
      final service = serviceWith((request) async {
        submitted.add(jsonDecode(request.body) as Map<String, dynamic>);
        return switch (submitted.length) {
          1 => fixtureResponse(
            status: 'needs_information',
            questions: [toolsQuestion],
            receipt: 'first',
          ),
          2 => fixtureResponse(
            receipt: 'second',
            assessments: [
              assessment(actions: [arrange]),
            ],
          ),
          _ => fixtureResponse(status: 'unavailable_prerequisite'),
        };
      });
      addTearDown(service.dispose);
      await service.evaluateGuidance(request);
      final question = service.guidance!.questions.single;
      await service.answerGuidance(question, ['comb']);
      expect(service.guidance!.assessments.single.actions.single.resources, [
        'comb',
      ]);
      await service.answerGuidance(question, <String>[]);
      expect(service.guidance!.status, GuidanceStatus.unavailablePrerequisite);
      expect(service.canRefineGuidance, isFalse);
      expect(submitted[1]['continuation'], 'first');
      expect(submitted[2]['continuation'], 'second');
      expect(submitted[2]['answer'], {'key': 'tools', 'value': <String>[]});
      await service.answerGuidance(question, ['comb']);
      expect(submitted.length, 3);
    },
  );

  test(
    'invalid and expired answers preserve the assessment and restart without replay',
    () async {
      var count = 0;
      final service = serviceWith((request) async {
        return switch (++count) {
          2 => http.Response('{}', 422),
          3 => http.Response('{}', 409),
          _ => fixtureResponse(
            status: 'needs_information',
            questions: [toolsQuestion],
            receipt: 'new',
          ),
        };
      });
      addTearDown(service.dispose);
      await service.evaluateGuidance(request);
      final original = service.guidance;
      final question = original!.questions.single;
      await service.answerGuidance(question, ['comb']);
      expect(service.guidanceFailure, GuidanceFailure.invalidAnswer);
      expect(identical(service.guidance, original), isTrue);
      await service.answerGuidance(question, ['comb']);
      expect(service.canRefineGuidance, isFalse);
      expect(service.guidanceFailure, GuidanceFailure.expired);
      await service.restartGuidance();
      expect(count, 4);
      expect(service.guidance!.questions.single.key, 'tools');
    },
  );

  test(
    'duplicate answers are ignored and stale results clear on auth change',
    () async {
      var count = 0;
      final delayed = Completer<http.Response>();
      final sent = Completer<void>();
      final service = serviceWith((_) async {
        if (++count == 1) {
          return fixtureResponse(
            status: 'needs_information',
            questions: [toolsQuestion],
            receipt: 'old',
          );
        }
        sent.complete();
        return delayed.future;
      });
      addTearDown(service.dispose);
      await service.evaluateGuidance(request);
      final question = service.guidance!.questions.single;
      final pending = service.answerGuidance(question, ['comb']);
      await service.answerGuidance(question, ['comb']);
      await sent.future;
      expect(count, 2);
      expect(service.guidance, isNotNull);
      LocalStorage.authToken = 'new-fixture-token';
      AuthSession.authVersion.value++;
      delayed.complete(fixtureResponse(receipt: 'stale'));
      await pending;
      expect(service.guidance, isNull);
      expect(service.canRefineGuidance, isFalse);
      expect(service.guidanceFailure, GuidanceFailure.sessionChanged);
    },
  );

  testWidgets(
    'typed input reuses the existing journey and needs no face attributes',
    (tester) async {
      GroomingGuidanceRequest? captured;
      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (_, _) =>
                const GroomingInputScreen(isolatedGuidance: true),
          ),
          GoRoute(
            path: '/processing',
            name: RouteNames.groomingProcessing,
            builder: (_, state) {
              captured = state.extra as GroomingGuidanceRequest;
              return const Scaffold(body: Text('Processing'));
            },
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.tap(find.text('Grooming'));
      await tester.pumpAndSettle();
      expect(find.text('Face Shape'), findsNothing);
      await tester.ensureVisible(find.text('Eyebrow refinement'));
      await tester.tap(find.text('Eyebrow refinement'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Analyze Style'));
      await tester.tap(find.text('Analyze Style'));
      await tester.pumpAndSettle();
      expect(captured?.objective, 'eyebrow_refinement');
      expect(captured?.context, isEmpty);
    },
  );

  for (final width in [340.0, 1280.0]) {
    testWidgets('partial guidance and refinement render at width $width', (
      tester,
    ) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = Size(width, 780);
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final delayed = Completer<http.Response>();
      var calls = 0;
      final service = serviceWith((_) async {
        if (++calls > 1) return delayed.future;
        return fixtureResponse(
          status: 'partial_guidance',
          questions: [toolsQuestion],
          receipt: 'opaque',
          assessments: [
            assessment(
              type: 'composed_activities',
              selection: 'combined_minimal',
              status: 'partial_guidance',
              children: [
                assessment(actions: [arrange]),
                assessment(
                  selection: 'neckline_refinement',
                  status: 'knowledge_unavailable',
                ),
              ],
            ),
          ],
        );
      });
      await service.evaluateGuidance(request);
      await tester.pumpWidget(
        MaterialApp(
          home: GroomingResultScreen(
            faceShape: '',
            beardStyle: '',
            beardDensity: '',
            beardColor: '',
            guidanceService: service,
          ),
        ),
      );
      expect(find.text('Partial guidance'), findsOneWidget);
      expect(find.text('Guidance unavailable'), findsOneWidget);
      expect(find.text('Arrange brows without removing hair'), findsOneWidget);
      expect(find.textContaining('%'), findsNothing);
      expect(find.text('Save'), findsNothing);
      await tester.ensureVisible(find.widgetWithText(FilterChip, 'Comb'));
      await tester.tap(find.widgetWithText(FilterChip, 'Comb'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Submit answer'));
      await tester.tap(find.text('Submit answer'));
      await tester.pump();
      expect(
        find.bySemanticsLabel('Updating grooming assessment'),
        findsWidgets,
      );
      expect(find.text('Arrange brows without removing hair'), findsOneWidget);
      delayed.complete(
        fixtureResponse(
          receipt: 'replacement',
          assessments: [
            assessment(summary: 'Updated guidance', actions: [arrange]),
          ],
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Updated guidance'), findsOneWidget);
      expect(find.text('Change last temporary answer'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    });
  }

  testWidgets(
    'unavailable fixture keeps typed result and offers no Save or fallback',
    (tester) async {
      final service = serviceWith(
        (_) async => fixtureResponse(
          status: 'knowledge_unavailable',
          code: 503,
          assessments: [],
        ),
      );
      await service.evaluateGuidance(request);
      await tester.pumpWidget(
        MaterialApp(
          home: GroomingResultScreen(
            faceShape: '',
            beardStyle: '',
            beardDensity: '',
            beardColor: '',
            guidanceService: service,
          ),
        ),
      );
      expect(find.text('Guidance unavailable'), findsOneWidget);
      expect(find.textContaining('Save'), findsNothing);
      expect(find.text('Isolated fixture preview'), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
    },
  );
  testWidgets(
    'existing named routes carry guidance into result and details only with fixture injection',
    (tester) async {
      var services = 0;
      var calls = 0;
      final router = GoRouter(
        initialLocation: '/stylist/grooming',
        routes: buildAppRoutes(
          isolatedGroomingService: () {
            services++;
            return serviceWith((_) async {
              calls++;
              return fixtureResponse(
                assessments: [
                  assessment(
                    actions: [arrange],
                    findings: [
                      {
                        'dimension': 'preservation',
                        'statement': 'Keep the existing arch.',
                      },
                    ],
                  ),
                ],
              );
            });
          },
        ),
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.tap(find.text('Grooming').last);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Eyebrow refinement'));
      await tester.tap(find.text('Eyebrow refinement'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Analyze Style'));
      await tester.tap(find.text('Analyze Style'));
      await tester.pumpAndSettle();
      expect(services, 1);
      expect(calls, 1);
      expect(find.text('Grooming Results'), findsOneWidget);
      await tester.ensureVisible(find.text('View details'));
      await tester.tap(find.text('View details'));
      await tester.pumpAndSettle();
      expect(find.text('Grooming Details'), findsOneWidget);
      await tester.tap(find.text('Preservation'));
      await tester.pumpAndSettle();
      expect(find.text('Keep the existing arch.'), findsOneWidget);
      AuthSession.authVersion.value++;
      await tester.pumpAndSettle();
      expect(find.text('Keep the existing arch.'), findsNothing);
      await tester.pumpWidget(const SizedBox());
    },
  );
}
