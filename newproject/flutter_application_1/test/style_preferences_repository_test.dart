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
  Map<String, dynamic>? stylePreferences,
  bool includeOptions = true,
}) => {
  'displayName': 'A',
  'styleProfile': <String, dynamic>{},
  'preferences': {
    if (stylePreferences != null) 'stylePreferences': stylePreferences,
    'dislikes': 'loud prints',
  },
  'version': version,
  if (includeOptions)
    'stylePreferenceOptions': {
      'preferredColors': {'black': 'Black', 'navy': 'Navy'},
      'dislikedColors': {'black': 'Black', 'navy': 'Navy'},
      'preferredAesthetics': {'minimalist': 'Minimalist'},
      'dislikedAesthetics': {'minimalist': 'Minimalist'},
      'preferredMaterials': {'suede': 'Suede'},
      'excludedMaterials': {'suede': 'Suede'},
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

  test('hydrates structured preferences and server options', () async {
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient(
          (_) async => http.Response(
            jsonEncode(
              _profileJson(
                stylePreferences: {
                  'preferredColors': ['black'],
                  'excludedMaterials': ['suede'],
                },
              ),
            ),
            200,
          ),
        ),
      ),
    );

    final profile = await repo.fetchProfile();
    expect(profile!.preferences['stylePreferences'], {
      'preferredColors': ['black'],
      'excludedMaterials': ['suede'],
    });
    expect(profile.stylePreferenceOptions['preferredColors'], {
      'black': 'Black',
      'navy': 'Navy',
    });
    expect(profile.preferences['dislikes'], 'loud prints');
  });

  test(
    'sends a versioned sparse patch and accepts the server response',
    () async {
      final bodies = <Map<String, dynamic>>[];
      var call = 0;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            call++;
            if (request.method == 'GET') {
              return http.Response(jsonEncode(_profileJson()), 200);
            }
            bodies.add(jsonDecode(request.body) as Map<String, dynamic>);
            return http.Response(
              jsonEncode(
                _profileJson(
                  version: 2,
                  stylePreferences: {
                    'preferredColors': ['navy'],
                  },
                ),
              ),
              200,
            );
          }),
        ),
      );
      await repo.fetchProfile();
      expect(call, 1);

      final result = await repo.updateStylePreferences(
        expectedVersion: 1,
        preferences: {
          'preferredColors': ['navy'],
        },
      );
      expect(result.status, 200);
      expect(result.profile!.version, 2);
      expect(bodies, [
        {
          'expectedVersion': 1,
          'stylePreferences': {
            'preferredColors': ['navy'],
          },
        },
      ]);
      expect(repo.cachedProfile!.preferences['stylePreferences'], {
        'preferredColors': ['navy'],
      });
    },
  );

  test('accepts an identical no-op version response', () async {
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(
              jsonEncode(
                _profileJson(
                  stylePreferences: {
                    'preferredColors': ['black'],
                  },
                ),
              ),
              200,
            );
          }
          return http.Response(
            jsonEncode(
              _profileJson(
                stylePreferences: {
                  'preferredColors': ['black'],
                },
              ),
            ),
            200,
          );
        }),
      ),
    );
    await repo.fetchProfile();
    final result = await repo.updateStylePreferences(
      expectedVersion: 1,
      preferences: {
        'preferredColors': ['black'],
      },
    );
    expect(result.status, 200);
    expect(result.profile!.version, 1);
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
    final result = await repo.updateStylePreferences(
      expectedVersion: 0,
      preferences: {
        'preferredColors': ['black'],
      },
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
                stylePreferences: {
                  'preferredColors': ['black'],
                },
              ),
            ),
            200,
          );
        }),
      ),
    );
    await repo.fetchProfile();
    final pending = repo.updateStylePreferences(
      expectedVersion: 1,
      preferences: {
        'preferredColors': ['black'],
      },
    );
    await AuthSession.saveSession('token-b');
    gate.complete();
    final result = await pending;
    expect(result.status, 0);
    expect(result.profile, isNull);
    expect(repo.cachedProfile, isNull);
  });

  test('guest updates do not call the client', () async {
    await AuthSession.clearSession();
    var called = false;
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((_) async {
          called = true;
          return http.Response(jsonEncode(_profileJson()), 200);
        }),
      ),
    );
    final result = await repo.updateStylePreferences(
      expectedVersion: 1,
      preferences: {
        'preferredColors': ['black'],
      },
    );
    expect(result.status, 0);
    expect(result.profile, isNull);
    expect(called, isFalse);
  });
}
