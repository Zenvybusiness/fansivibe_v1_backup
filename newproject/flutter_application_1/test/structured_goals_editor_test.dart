import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/structured_goals_editor.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> _goal(
  String id,
  String outcome, {
  String status = 'planned',
}) => {
  'goalId': id,
  'category': 'hair',
  'desiredOutcome': outcome,
  'status': status,
  'source': 'user',
  'createdAt': '2026-12-02T10:00:00Z',
  'updatedAt': '2026-12-02T10:00:00Z',
};

http.Response _profile(int version, List<Map<String, dynamic>> goals) =>
    http.Response(
      jsonEncode({
        'displayName': 'Owner',
        'styleProfile': {'hairType': 'wavy'},
        'preferences': {
          'appearanceGoals': 'Keep the original note',
          'maxBudget': 0,
        },
        'version': version,
        'structuredGoals': goals,
        'structuredGoalSubjects': {
          'hair': ['hairType'],
          'other': <String>[],
        },
      }),
      200,
    );

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('goals-owner');
  });
  tearDown(AuthSession.resetForTest);

  testWidgets(
    'creates, edits and removes goals using accepted server responses',
    (tester) async {
      tester.view.physicalSize = const Size(980, 1400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      var version = 5;
      final goals = <Map<String, dynamic>>[];
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'GET') return _profile(version, goals);
            final body = jsonDecode(request.body) as Map<String, dynamic>;
            expect(body['expectedVersion'], version);
            final edit = body['structuredGoalEdit'] as Map<String, dynamic>;
            switch (edit['action']) {
              case 'create':
                final fields = edit['fields'] as Map<String, dynamic>;
                expect(fields['desiredChanges'], 'Keep more length');
                expect(fields['priority'], isNull);
                expect(fields['targetDate'], isNull);
                goals.add({
                  ..._goal('goal-$version', fields['desiredOutcome'] as String),
                  ...fields,
                  'desiredOutcome': '${fields["desiredOutcome"]} (accepted)',
                });
              case 'edit':
                expect(edit['goalId'], 'goal-5');
                expect(edit['fields'], {
                  'status': 'completed',
                  'desiredChanges': null,
                });
                goals[0]['desiredChanges'] = null;
                goals[0]['status'] = 'completed';
              case 'remove':
                goals.removeWhere((goal) => goal['goalId'] == edit['goalId']);
            }
            return _profile(++version, goals);
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: StructuredGoalsEditor(repository: repository)),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('No structured goals yet.'), findsOneWidget);
      Future<void> create(String outcome) async {
        await tester.tap(find.widgetWithText(FilledButton, 'Add goal'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Category'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Hair').last);
        await tester.pumpAndSettle();
        await tester.enterText(find.byType(TextFormField).first, outcome);
        await tester.enterText(
          find.byType(TextFormField).at(1),
          ' Keep more length ',
        );
        await tester.tap(find.text('Save goal'));
        await tester.pumpAndSettle();
      }

      await create('First goal');
      await create('Second goal');
      expect(find.text('First goal (accepted)'), findsOneWidget);
      expect(find.text('Second goal (accepted)'), findsOneWidget);
      await tester.tap(find.text('First goal (accepted)'));
      await tester.pumpAndSettle();
      expect(find.text('Keep more length'), findsOneWidget);
      await tester.enterText(find.byType(TextFormField).at(1), '');
      await tester.tap(find.text('Planned'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Completed').last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save goal'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Hair · Completed'), findsOneWidget);
      await tester.tap(find.byTooltip('Remove goal').first);
      await tester.pumpAndSettle();
      expect(find.text('Remove this goal?'), findsOneWidget);
      await tester.tap(find.text('Remove goal'));
      await tester.pumpAndSettle();
      expect(find.text('First goal (accepted)'), findsNothing);
      expect(find.text('Second goal (accepted)'), findsOneWidget);
      expect(
        repository.cachedProfile?.preferences['appearanceGoals'],
        'Keep the original note',
      );
    },
  );

  testWidgets(
    'keeps drafts and requires a fresh server read after a conflict',
    (tester) async {
      tester.view.physicalSize = const Size(980, 1400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      var reads = 0;
      var writes = 0;
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'GET') {
              reads++;
              return _profile(reads == 1 ? 5 : 6, [
                _goal('one', reads == 1 ? 'Before' : 'Changed elsewhere'),
              ]);
            }
            final body = jsonDecode(request.body) as Map<String, dynamic>;
            expect(body['expectedVersion'], writes < 2 ? 5 : 6);
            if (++writes == 1) return http.Response('{}', 500);
            if (writes == 2) return http.Response('{}', 409);
            return _profile(7, [_goal('one', 'My draft')]);
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: StructuredGoalsEditor(repository: repository)),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Before'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextFormField).first, 'My draft');
      await tester.tap(find.text('Save goal'));
      await tester.pumpAndSettle();
      expect(find.text('My draft'), findsOneWidget);
      await tester.tap(find.text('Save goal'));
      await tester.pumpAndSettle();
      expect(find.text('Save goal'), findsNothing);
      await tester.tap(find.text('Reload goals'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Current saved goal: Changed elsewhere'),
        findsOneWidget,
      );
      expect(find.text('My draft'), findsOneWidget);
      expect(writes, 2);
      await tester.tap(find.text('Save goal'));
      await tester.pumpAndSettle();
      expect(find.text('Goal saved.'), findsOneWidget);
      expect(writes, 3);
    },
  );

  test('drops accepted responses after an account switch', () async {
    final started = Completer<void>();
    final reply = Completer<http.Response>();
    final repository = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) {
          started.complete();
          return reply.future;
        }),
      ),
    );
    final pending = repository.updateStructuredGoal(
      expectedVersion: 5,
      edit: {
        'action': 'create',
        'fields': {'category': 'hair', 'desiredOutcome': 'A goal'},
      },
    );
    await started.future;
    await AuthSession.saveSession('other-owner');
    reply.complete(_profile(6, [_goal('one', 'A goal')]));
    expect((await pending).profile, isNull);
    expect(repository.cachedProfile, isNull);
  });
}
