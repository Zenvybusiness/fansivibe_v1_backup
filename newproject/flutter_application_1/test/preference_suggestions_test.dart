import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/preference_suggestions_section.dart';
import 'package:fansivibe/features/profile/presentation/preferences_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _id = '354efd65-a94b-5c99-a9ae-1b7cc45f68d3';

http.Response _batch({bool empty = false, int version = 7}) => http.Response(
  jsonEncode({
    'profileVersion': version,
    'policyVersion': 'e7b-v1',
    'evidenceLimitReached': false,
    'suggestions': [
      if (!empty)
        {
          'id': _id,
          'group': 'preferredColors',
          'value': 'navy',
          'label': 'Navy',
          'distinctTargets': 3,
          'limitation': 'Current catalog labels.',
        },
    ],
  }),
  200,
);

http.Response _profile({required bool accepted}) => http.Response(
  jsonEncode({
    'displayName': 'Owner',
    'version': 8,
    'styleProfile': <String, dynamic>{},
    'stylePreferenceOptions': {
      'preferredColors': {'navy': 'Navy'},
    },
    'preferences': {
      if (accepted)
        'stylePreferences': {
          'preferredColors': ['navy'],
        },
    },
  }),
  200,
);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('owner-a');
  });

  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  Widget surface(UserProfileRepositoryImpl repo) => MaterialApp(
    home: Scaffold(
      body: ValueListenableBuilder<int>(
        valueListenable: AuthSession.authVersion,
        builder: (_, version, _) => PreferenceSuggestionsSection(
          key: ValueKey(version),
          repository: repo,
          profileVersion: repo.cachedProfile?.version,
          onReviewed: (_) {},
        ),
      ),
    ),
  );

  for (final accepted in [true, false]) {
    testWidgets(
      accepted ? 'accepts and hydrates' : 'dismisses without promotion',
      (tester) async {
        final ack = Completer<http.Response>();
        var getCount = 0;
        var postCount = 0;
        http.Request? posted;
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(
            client: MockClient((request) async {
              if (request.method == 'GET') return _batch(empty: getCount++ > 0);
              postCount++;
              posted = request;
              return ack.future;
            }),
          ),
        );
        await tester.pumpWidget(surface(repo));
        await tester.pumpAndSettle();
        expect(find.text('Navy'), findsOneWidget);
        expect(
          find.textContaining('3 different catalog items'),
          findsOneWidget,
        );
        final action = find.text(accepted ? 'Accept' : 'Dismiss');
        await tester.tap(action);
        await tester.tap(action);
        await tester.pump();
        expect(postCount, 1);
        expect(repo.cachedProfile, isNull);
        expect(
          posted?.url.path,
          '/v1/users/me/preference-suggestions/$_id/review',
        );
        expect(posted?.headers['Authorization'], 'Bearer owner-a');
        expect(jsonDecode(posted!.body), {
          'expectedVersion': 7,
          'action': accepted ? 'accept' : 'dismiss',
        });
        ack.complete(_profile(accepted: accepted));
        await tester.pumpAndSettle();
        expect(find.text('No suggestions to review.'), findsOneWidget);
        expect(repo.cachedProfile?.version, 8);
        expect(
          repo.cachedProfile?.preferences['stylePreferences'],
          accepted
              ? {
                  'preferredColors': ['navy'],
                }
              : isNull,
        );
      },
    );
  }

  testWidgets('loads, keeps a failed action, and refreshes after conflict', (
    tester,
  ) async {
    final first = Completer<http.Response>();
    var loads = 0;
    var reviews = 0;
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            if (loads++ == 0) return first.future;
            return _batch(empty: loads > 2);
          }
          return http.Response('', reviews++ == 0 ? 500 : 409);
        }),
      ),
    );
    await tester.pumpWidget(surface(repo));
    expect(find.byType(LinearProgressIndicator), findsOneWidget);
    await tester.pump();
    first.complete(http.Response('', 500));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Accept'));
    await tester.pumpAndSettle();
    expect(find.text('Could not save your review. Try again.'), findsOneWidget);
    expect(find.text('Navy'), findsOneWidget);
    await tester.tap(find.text('Accept'));
    await tester.pumpAndSettle();
    expect(
      find.text('Suggestions changed. Review the latest list.'),
      findsOneWidget,
    );
    expect(find.text('Navy'), findsNothing);
    expect(repo.cachedProfile, isNull);
  });

  testWidgets('late owner response is ignored across logout and new login', (
    tester,
  ) async {
    final late = Completer<http.Response>();
    final requests = <String?>[];
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          final token = request.headers['Authorization'];
          requests.add(token);
          return token == 'Bearer owner-a' ? late.future : _batch(empty: true);
        }),
      ),
    );
    await tester.pumpWidget(surface(repo));
    await tester.pump();
    await AuthSession.clearSession();
    await tester.pump();
    expect(find.text('Suggested preferences'), findsNothing);
    await AuthSession.saveSession('owner-b');
    await tester.pumpAndSettle();
    late.complete(_batch());
    await tester.pumpAndSettle();
    expect(find.text('Navy'), findsNothing);
    expect(find.text('No suggestions to review.'), findsOneWidget);
    expect(requests, ['Bearer owner-a', 'Bearer owner-b']);
  });

  testWidgets('acceptance updates the existing Style identity editor', (
    tester,
  ) async {
    var accepted = false;
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.url.path == '/v1/users/me') {
            return http.Response(
              jsonEncode({
                ...jsonDecode(_profile(accepted: false).body) as Map,
                'version': 7,
              }),
              200,
            );
          }
          if (request.method == 'GET') {
            return _batch(empty: accepted, version: accepted ? 8 : 7);
          }
          accepted = true;
          return _profile(accepted: true);
        }),
      ),
    );
    await tester.pumpWidget(
      MaterialApp(home: PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();
    final chip = find.byKey(
      const ValueKey('stylePreference_preferredColors_navy'),
    );
    expect(tester.widget<FilterChip>(chip).selected, isFalse);
    final accept = find.text('Accept');
    await tester.ensureVisible(accept);
    await tester.tap(accept);
    await tester.pumpAndSettle();
    expect(tester.widget<FilterChip>(chip).selected, isTrue);
    expect(find.text('Added to your style preferences.'), findsOneWidget);
  });
}
