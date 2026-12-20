import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/my_plan.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/my_plans_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> _setup() async {
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  AuthSession.resetForTest();
  await AuthSession.saveSession('plans-test-token');
}

Map<String, dynamic> _plan({
  String id = 'plan-1',
  String status = 'active',
  String title = 'Wedding prep',
}) => {
  'planId': id,
  'title': title,
  'status': status,
  'objective': 'Look sharp for the wedding',
  'category': 'occasion_preparation',
  'targetDate': '2026-06-01',
  'priority': 'high',
  'steps': [
    {'title': 'Pick outfit', 'isCompleted': true},
    {'title': 'Check fit', 'isCompleted': false},
  ],
  'createdAt': '2026-01-01T00:00:00Z',
  'updatedAt': '2026-01-01T00:00:00Z',
};

Map<String, dynamic> _profileJson({
  List<Map<String, dynamic>>? plans,
  int version = 5,
}) => {
  'displayName': 'Owner',
  'styleProfile': <String, dynamic>{},
  'preferences': {if (plans != null) 'my_plans': plans},
  'settings': <String, dynamic>{},
  'flags': <String, dynamic>{},
  'version': version,
};

Widget _wrap(Widget child) =>
    MaterialApp(theme: FansivibeTheme.lightTheme, home: child);

void main() {
  group('My Plans', () {
    testWidgets('renders plans from the authoritative profile', (tester) async {
      await _setup();
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async =>
                http.Response(jsonEncode(_profileJson(plans: [_plan()])), 200),
          ),
        ),
      );
      await tester.pumpWidget(_wrap(MyPlansScreen(repository: repo)));
      await tester.pumpAndSettle();

      expect(find.text('Wedding prep'), findsOneWidget);
      expect(find.text('active'), findsOneWidget);
      expect(find.textContaining('1/2 steps'), findsOneWidget);
      expect(find.text('✓ Pick outfit'), findsOneWidget);
    });

    testWidgets('create sends one explicit plan operation', (tester) async {
      await _setup();
      Map<String, dynamic>? sent;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'PATCH') {
              final body = jsonDecode(request.body) as Map<String, dynamic>;
              sent = Map<String, dynamic>.from(body['myPlanEdit'] as Map);
              return http.Response(
                jsonEncode(
                  _profileJson(
                    plans: [
                      _plan(id: 'p-new', title: 'New look', status: 'draft'),
                    ],
                    version: 6,
                  ),
                ),
                200,
              );
            }
            return http.Response(
              jsonEncode(
                _profileJson(
                  plans: sent == null
                      ? []
                      : [
                          _plan(
                            id: 'p-new',
                            title: 'New look',
                            status: 'draft',
                          ),
                        ],
                ),
              ),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(_wrap(MyPlansScreen(repository: repo)));
      await tester.pumpAndSettle();

      await tester.tap(find.byType(FloatingActionButton));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, 'New look');
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();

      expect(sent?['action'], 'create');
      expect((sent?['fields'] as Map)['title'], 'New look');
      expect(find.text('Plan created.'), findsOneWidget);
      expect(find.text('New look'), findsWidgets);
    });

    testWidgets('remove keeps other records but drops the plan', (
      tester,
    ) async {
      await _setup();
      Map<String, dynamic>? sent;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'PATCH') {
              final body = jsonDecode(request.body) as Map<String, dynamic>;
              sent = Map<String, dynamic>.from(body['myPlanEdit'] as Map);
              return http.Response(
                jsonEncode(_profileJson(plans: [], version: 6)),
                200,
              );
            }
            return http.Response(
              jsonEncode(_profileJson(plans: sent == null ? [_plan()] : [])),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(_wrap(MyPlansScreen(repository: repo)));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Remove').first);
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(FilledButton, 'Remove'));
      await tester.pumpAndSettle();

      expect(sent?['action'], 'remove');
      expect(sent?['planId'], 'plan-1');
      expect(find.text('Plan removed.'), findsOneWidget);
      expect(find.text('Wedding prep'), findsNothing);
    });

    testWidgets('failed create reports failure without false success', (
      tester,
    ) async {
      await _setup();
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'PATCH') return http.Response('{}', 500);
            return http.Response(jsonEncode(_profileJson(plans: [])), 200);
          }),
        ),
      );
      await tester.pumpWidget(_wrap(MyPlansScreen(repository: repo)));
      await tester.pumpAndSettle();

      await tester.tap(find.byType(FloatingActionButton));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, 'New look');
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();

      expect(find.text('Plan created.'), findsNothing);
      expect(find.text('Could not save the plan. Try again.'), findsOneWidget);
    });

    testWidgets('saved look handoff prefills and links the plan', (
      tester,
    ) async {
      await _setup();
      Map<String, dynamic>? sent;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'PATCH') {
              final body = jsonDecode(request.body) as Map<String, dynamic>;
              sent = Map<String, dynamic>.from(body['myPlanEdit'] as Map);
              return http.Response(
                jsonEncode(
                  _profileJson(plans: [_plan(id: 'p-new')], version: 6),
                ),
                200,
              );
            }
            return http.Response(
              jsonEncode(
                _profileJson(plans: sent == null ? [] : [_plan(id: 'p-new')]),
              ),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(
          MyPlansScreen(
            repository: repo,
            initialLookId: 'look-9',
            initialTitle: 'Evening look',
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('FROM YOUR SAVED LOOK'), findsOneWidget);
      await tester.tap(find.text('Plan this look'));
      await tester.pumpAndSettle();
      expect(
        tester.widget<TextField>(find.byType(TextField).first).controller?.text,
        'Evening look',
      );
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();

      expect((sent?['fields'] as Map)['linkedLookId'], 'look-9');
    });

    testWidgets('responsive widths and text scales do not overflow', (
      tester,
    ) async {
      await _setup();
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
        tester.platformDispatcher.clearTextScaleFactorTestValue();
      });
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async =>
                http.Response(jsonEncode(_profileJson(plans: [_plan()])), 200),
          ),
        ),
      );
      for (final width in [320.0, 360.0, 800.0]) {
        for (final scale in [1.0, 1.3, 1.75, 2.0]) {
          tester.view.physicalSize = Size(width, 3000);
          tester.view.devicePixelRatio = 1.0;
          tester.platformDispatcher.textScaleFactorTestValue = scale;
          await tester.pumpWidget(_wrap(MyPlansScreen(repository: repo)));
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 200));
          expect(
            tester.takeException(),
            isNull,
            reason: 'width $width, scale $scale',
          );
        }
      }
    });
  });

  group('My Plan executions', () {
    MyPlan planWith(Map<String, dynamic> outcome) => MyPlan.fromJson({
      'planId': 'p1',
      'title': 'Plan',
      'status': 'active',
      'executions': [
        {
          'executionId': 'e1',
          'executedOn': '2026-02-01',
          'isPartial': true,
          'components': ['blazer'],
          'outcome': outcome,
        },
      ],
    })!;

    test('keeps explicit removal and withdrawal markers', () {
      final plan = planWith({
        'overall': 'positive',
        'confidence': 5,
        'withdrawnAt': '2026-02-02T00:00:00Z',
      });
      final outcome = plan.executions.single.outcome!;
      expect(outcome.isWithdrawn, isTrue);
      expect(plan.reflectedExecutions, isEmpty);
      expect(
        (plan.executions.single.toJson()['outcome'] as Map)['withdrawnAt'],
        isNotNull,
      );
    });

    test('a correction replaces ratings but keeps the record identity', () {
      final original = planWith({
        'overall': 'negative',
        'comfort': 1,
        'recordedAt': '2026-02-01T00:00:00Z',
      }).executions.single.outcome!;
      final corrected = original.corrected(
        replacement: const MyPlanOutcome(overall: 'mixed', comfort: 4),
        at: '2026-02-03T00:00:00Z',
        reason: 'Reconsidered after wearing it again',
      );
      expect(corrected.comfort, 4);
      expect(corrected.recordedAt, '2026-02-01T00:00:00Z');
      expect(corrected.isCorrected, isTrue);
      expect(corrected.correctionReason, 'Reconsidered after wearing it again');
    });

    test('every dimension is addressable by its contract key', () {
      int rating(int index) => (index % 5) + 1;
      final outcome = MyPlanOutcome.fromJson({
        for (final (index, dimension) in MyPlanOutcome.dimensions.indexed)
          dimension: rating(index),
      })!;
      for (final (index, dimension) in MyPlanOutcome.dimensions.indexed) {
        expect(outcome.valueFor(dimension), rating(index));
      }
    });
  });
}
