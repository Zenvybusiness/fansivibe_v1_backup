import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/learning_controls_section.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> profile(
  int version,
  bool enabled, {
  bool cutoff = false,
}) => {
  'displayName': 'Owner',
  'version': version,
  'styleProfile': <String, dynamic>{},
  'preferences': {
    'stylePreferences': {
      'preferredColors': ['navy'],
    },
  },
  'learningControls': {
    'enabled': enabled,
    'evidenceCutoffAt': cutoff ? '2026-12-03T00:00:00Z' : null,
  },
};

http.Response response(Map<String, dynamic> value) =>
    http.Response(jsonEncode(value), 200);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final learning = LearningService.instance;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    learning.resetForTest();
    await AuthSession.saveSession('owner-a');
  });

  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
    learning.resetForTest();
  });

  Widget surface(UserProfileRepositoryImpl repo, UserProfile initial) =>
      MaterialApp(
        home: Scaffold(
          body: ValueListenableBuilder<int>(
            valueListenable: AuthSession.authVersion,
            builder: (_, account, _) => SingleChildScrollView(
              child: LearningControlsSection(
                key: ValueKey(account),
                repository: repo,
                profile:
                    repo.cachedProfile ??
                    (AuthSession.token == 'owner-a' ? initial : null),
                onProfile: (_) {},
              ),
            ),
          ),
        ),
      );

  testWidgets(
    'disable and enable are acknowledged; resets confirm and preserve explicit state',
    (tester) async {
      final requests = <Map<String, dynamic>>[];
      final pending = Completer<http.Response>();
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            final body = jsonDecode(request.body) as Map<String, dynamic>;
            requests.add(body);
            if (body['action'] == 'disable') return pending.future;
            if (body['action'] == 'enable') {
              return response(profile(9, true, cutoff: true));
            }
            if (body['action'] == 'resetEvidence') {
              return http.Response('', 500);
            }
            return response(profile(10, true, cutoff: true));
          }),
        ),
      );
      await tester.pumpWidget(
        surface(repo, UserProfile.fromJson(profile(7, true))),
      );
      learning.recordSignal('assistant_navigation', 'guest-free fixture');
      final toggle = find.byType(SwitchListTile);
      await tester.tap(toggle);
      await tester.tap(toggle);
      await tester.pump();
      expect(requests.single, {'action': 'disable', 'expectedVersion': 7});
      expect(tester.widget<SwitchListTile>(toggle).value, isTrue);
      pending.complete(response(profile(8, false)));
      await tester.pumpAndSettle();
      expect(tester.widget<SwitchListTile>(toggle).value, isFalse);
      expect(learning.signals, isEmpty);
      await tester.tap(toggle);
      await tester.pumpAndSettle();
      expect(tester.widget<SwitchListTile>(toggle).value, isTrue);
      expect(
        repo.cachedProfile?.learningControls?.evidenceCutoffAt?.isUtc,
        isTrue,
      );
      expect(learning.allowsLocalBehavior, isFalse);
      await tester.tap(find.text('Reset behavioral learning'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();
      expect(requests, hasLength(2));
      await tester.tap(find.text('Reset behavioral learning'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Reset'));
      await tester.pumpAndSettle();
      expect(
        find.text('Could not save the change. Try again.'),
        findsOneWidget,
      );
      await tester.tap(find.text('Reset dismissed suggestions'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Reset'));
      await tester.pumpAndSettle();
      expect(requests.last, {
        'action': 'resetDismissals',
        'expectedVersion': 9,
      });
      expect(repo.cachedProfile?.preferences['stylePreferences'], {
        'preferredColors': ['navy'],
      });
    },
  );

  testWidgets(
    'stale action refreshes and late response cannot cross accounts',
    (tester) async {
      final late = Completer<http.Response>();
      var posts = 0;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'GET') return response(profile(10, false));
            if (++posts == 1) return http.Response('', 409);
            return late.future;
          }),
        ),
      );
      await tester.pumpWidget(
        surface(repo, UserProfile.fromJson(profile(7, true))),
      );
      await tester.tap(find.byType(SwitchListTile));
      await tester.pumpAndSettle();
      expect(
        find.text('Your profile changed. Review the current controls.'),
        findsOneWidget,
      );
      expect(
        tester.widget<SwitchListTile>(find.byType(SwitchListTile)).value,
        isFalse,
      );
      await tester.tap(find.byType(SwitchListTile));
      await tester.pump();
      await AuthSession.clearSession();
      await tester.pump();
      expect(find.text('Learning & personalization'), findsNothing);
      await AuthSession.saveSession('owner-b');
      late.complete(response(profile(11, true)));
      await tester.pumpAndSettle();
      expect(repo.cachedProfile, isNull);
      expect(find.byType(SwitchListTile), findsNothing);
      expect(find.text('Learning controls are unavailable.'), findsOneWidget);
    },
  );
}
