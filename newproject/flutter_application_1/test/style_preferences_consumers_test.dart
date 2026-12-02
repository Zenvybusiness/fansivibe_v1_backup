import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

/// E5B: explicit style preferences stay on their own server-owned surface.
///
/// They are read by the preferences editor, must survive unrelated
/// appearance-preference writes, and must never be mirrored into the local
/// `profilePreferences` block the assistant/grooming context reads.
Map<String, dynamic> _profileJson({int version = 1}) => {
  'displayName': 'A',
  'styleProfile': <String, dynamic>{},
  'preferences': {
    'stylePreferences': {
      'preferredColors': <String>[],
      'dislikedColors': ['black'],
      'preferredMaterials': ['cotton'],
    },
    'dislikes': 'loud prints',
    'appearance_goals': 'Refine work outfits',
  },
  'version': version,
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

  test('unrelated preference writes preserve explicit style groups', () async {
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(jsonEncode(_profileJson()), 200);
          }
          return http.Response(jsonEncode(_profileJson(version: 2)), 200);
        }),
      ),
    );
    await repo.fetchProfile();

    final updated = await repo.updatePreferenceFields({'dislikes': 'prints'});
    expect(updated!.preferences['stylePreferences'], {
      'preferredColors': <String>[],
      'dislikedColors': ['black'],
      'preferredMaterials': ['cotton'],
    });
    expect(repo.cachedProfile!.preferences['stylePreferences'], {
      'preferredColors': <String>[],
      'dislikedColors': ['black'],
      'preferredMaterials': ['cotton'],
    });
  });

  test('local appearance context never receives clothing style groups', () async {
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient(
          (_) async => http.Response(jsonEncode(_profileJson()), 200),
        ),
      ),
    );
    await repo.fetchProfile();

    final mirrored = LocalStorage.userProfile['profilePreferences'] as Map;
    expect(mirrored['dislikes'], 'loud prints');
    expect(mirrored['appearanceGoals'], 'Refine work outfits');
    expect(mirrored.containsKey('stylePreferences'), isFalse);
    expect(mirrored.containsKey('preferredColors'), isFalse);
    expect(mirrored.containsKey('preferredMaterials'), isFalse);
  });

  test('an explicitly cleared group stays empty after a refresh', () async {
    final repo = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient(
          (_) async => http.Response(jsonEncode(_profileJson()), 200),
        ),
      ),
    );
    final profile = await repo.fetchProfile();
    final groups =
        profile!.preferences['stylePreferences'] as Map<String, dynamic>;
    expect(groups['preferredColors'], isEmpty);
    expect(groups['dislikedColors'], ['black']);
  });
}
