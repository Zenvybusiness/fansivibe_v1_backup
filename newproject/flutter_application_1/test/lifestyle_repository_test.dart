import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Map<String, dynamic> _profileJson({
  int version = 1,
  Map<String, dynamic>? lifestyle,
}) => {
  'displayName': 'A',
  'styleProfile': <String, dynamic>{},
  'preferences': {
    if (lifestyle != null) 'lifestyle': lifestyle,
    'dislikes': 'loud prints',
  },
  'version': version,
  'lifestyleOptions': {
    'dailyRoutine': {'mixed': 'Mixed', 'mostly_seated': 'Mostly seated'},
    'workEnvironment': {'office': 'Office', 'remote': 'Remote'},
    'regularActivities': {'walking': 'Walking'},
    'comfortRequirements': {'warmth': 'Warmth'},
    'dressRequirements': {'casual': 'Casual'},
  },
};

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('token-a');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  test('hydrates lifestyle and server options', () async {
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient(
          (_) async => http.Response(
            jsonEncode(
              _profileJson(
                lifestyle: {
                  'dailyRoutine': 'mixed',
                  'workEnvironment': ['office'],
                  'lifestyleNote': 'Commutes by bike',
                },
              ),
            ),
            200,
          ),
        ),
      ),
    );

    final profile = await repo.fetchProfile();
    expect(profile!.preferences['lifestyle'], {
      'dailyRoutine': 'mixed',
      'workEnvironment': ['office'],
      'lifestyleNote': 'Commutes by bike',
    });
    expect(profile.lifestyleOptions['dailyRoutine'], {
      'mixed': 'Mixed',
      'mostly_seated': 'Mostly seated',
    });
    expect(profile.preferences['dislikes'], 'loud prints');
  });

  test('sends a versioned sparse lifestyle patch', () async {
    final bodies = <Map<String, dynamic>>[];
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(jsonEncode(_profileJson()), 200);
          }
          bodies.add(jsonDecode(request.body) as Map<String, dynamic>);
          return http.Response(
            jsonEncode(
              _profileJson(
                version: 2,
                lifestyle: {
                  'workEnvironment': ['remote'],
                },
              ),
            ),
            200,
          );
        }),
      ),
    );
    await repo.fetchProfile();

    final result = await repo.updateLifestyle(
      expectedVersion: 1,
      lifestyle: {
        'workEnvironment': ['remote'],
      },
    );
    expect(result.status, 200);
    expect(result.profile!.version, 2);
    expect(bodies, [
      {
        'expectedVersion': 1,
        'lifestyle': {
          'workEnvironment': ['remote'],
        },
      },
    ]);
  });

  test('stale version leaves the cached profile unchanged', () async {
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(jsonEncode(_profileJson()), 200);
          }
          return http.Response(
            jsonEncode({
              'error': {
                'code': 'CONFLICT',
                'message': 'stale',
                'details': {'kind': 'stale_profile'},
              },
            }),
            409,
          );
        }),
      ),
    );
    await repo.fetchProfile();
    final result = await repo.updateLifestyle(
      expectedVersion: 0,
      lifestyle: {'dailyRoutine': 'mixed'},
    );
    expect(result.status, 409);
    expect(result.profile, isNull);
    expect(repo.cachedProfile!.version, 1);
  });

  test('late response after an account switch is discarded', () async {
    final gate = Completer<void>();
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(jsonEncode(_profileJson()), 200);
          }
          await gate.future;
          return http.Response(
            jsonEncode(
              _profileJson(
                version: 2,
                lifestyle: {'dailyRoutine': 'mixed'},
              ),
            ),
            200,
          );
        }),
      ),
    );
    await repo.fetchProfile();
    final pending = repo.updateLifestyle(
      expectedVersion: 1,
      lifestyle: {'dailyRoutine': 'mixed'},
    );
    AuthSession.resetForTest();
    await AuthSession.saveSession('token-b');
    gate.complete();
    final result = await pending;
    expect(result.profile, isNull);
  });

  test('guest updates do not call the client', () async {
    var called = false;
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((_) async {
          called = true;
          return http.Response('{}', 200);
        }),
      ),
    );
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    final result = await repo.updateLifestyle(
      expectedVersion: 1,
      lifestyle: {'dailyRoutine': 'mixed'},
    );
    expect(result.status, 0);
    expect(result.profile, isNull);
    expect(called, isFalse);
  });
}
