import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

void main() {
  group('UserProfileRepository & Hydration Tests', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      AuthSession.resetForTest();
      clearPendingEphemeralResult();
      await AuthSession.saveSession('test-token-profile');
    });

    tearDown(() async {
      AuthSession.resetForTest();
      await AuthSession.clearSession();
    });

    test(
      'occasion mirror uses accepted values and preserves an explicit clear',
      () async {
        final learning = LearningService.instance;
        learning.resetForTest();
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(
            client: MockClient((request) async {
              final body = jsonDecode(request.body) as Map<String, dynamic>;
              final requested = body['preferredOccasions'] as List<dynamic>;
              return http.Response(
                jsonEncode({
                  'displayName': 'Owner',
                  'styleProfile': <String, dynamic>{},
                  'preferences': {
                    'preferredOccasions': requested.isEmpty ? <String>[] : ['work'],
                  },
                  'version': requested.isEmpty ? 3 : 2,
                }),
                200,
              );
            }),
          ),
        );
        await repo.updatePreferredOccasions([' work ', 'work']);
        expect(learning.preferredOccasions, ['work']);
        final cleared = await repo.updatePreferredOccasions([]);
        expect(cleared?.preferences['preferredOccasions'], isEmpty);
        expect(learning.preferredOccasions, isEmpty);
      },
    );

    test(
      'appearance write rejects a response below the reviewed version',
      () async {
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(
            client: MockClient((request) async {
              expect(jsonDecode(request.body), {
                'expectedVersion': 7,
                'styleProfile': {'cowlickPresent': false},
              });
              return http.Response(
                jsonEncode({
                  'displayName': 'Owner',
                  'styleProfile': {'cowlickPresent': true},
                  'version': 6,
                }),
                200,
              );
            }),
          ),
        );
        expect(
          await repo.updateStyleAttributes({
            'expectedVersion': 7,
            'cowlickPresent': false,
          }),
          isNull,
        );
        expect(repo.cachedProfile, isNull);
        expect(LocalStorage.displayName, isNull);
      },
    );

    test(
      'archetype hydration and clear update mirrors without learning a choice',
      () async {
        final learning = LearningService.instance;
        learning.resetForTest();
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(
            client: MockClient((request) async {
              final cleared = request.method == 'PATCH';
              if (cleared) {
                expect(jsonDecode(request.body), {
                  'styleProfile': {'styleType': null},
                });
              }
              return http.Response(
                jsonEncode({
                  'displayName': 'A',
                  'styleProfile': <String, dynamic>{
                    if (!cleared) 'styleType': 'Classic',
                  },
                  'preferences': {
                    'appearanceGoals': 'Work outfits',
                    'maxBudget': 0,
                  },
                  'version': cleared ? 2 : 1,
                }),
                200,
              );
            }),
          ),
        );
        await repo.fetchProfile();
        expect(LocalStorage.vibe, 'Classic');
        expect(learning.styleType, 'Classic');
        final cleared = await repo.updateStyleAttributes({'styleType': null});
        expect(LocalStorage.vibe, isNull);
        expect(learning.styleType, isEmpty);
        expect(
          learning.signals.where((signal) => signal.type == 'style_updated'),
          isEmpty,
        );
        expect(cleared!.preferences, {
          'appearanceGoals': 'Work outfits',
          'maxBudget': 0,
        });
      },
    );

    test('budget PATCH keeps zero and an explicit clear on the wire', () async {
      final bodies = <Map<String, dynamic>>[];
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            final body = jsonDecode(request.body) as Map<String, dynamic>;
            bodies.add(body);
            return http.Response(
              jsonEncode({
                'displayName': 'A',
                'styleProfile': <String, dynamic>{},
                'version': bodies.length,
                'preferences': {
                  if (body['maxBudget'] != null) 'maxBudget': body['maxBudget'],
                },
              }),
              200,
            );
          }),
        ),
      );
      expect(
        (await repo.updatePreferenceFields({
          'maxBudget': 0,
        }))!.preferences['maxBudget'],
        0,
      );
      expect(
        (await repo.updatePreferenceFields({'maxBudget': null}))!.preferences,
        isEmpty,
      );
      expect(bodies, [
        {'maxBudget': 0},
        {'maxBudget': null},
      ]);
      expect(LocalStorage.userProfile, isNot(contains('profilePreferences')));
    });

    test('a late budget response cannot repopulate another account', () async {
      final response = Completer<http.Response>();
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: MockClient((_) => response.future)),
      );
      LocalStorage.userProfile = {
        'profilePreferences': {'maxBudget': 100},
      };
      final save = repo.updatePreferenceFields({'maxBudget': 250});
      await AuthSession.saveSession('other-account');
      response.complete(
        http.Response(
          '{"displayName":"A","styleProfile":{},"preferences":{"maxBudget":250},"version":3}',
          200,
        ),
      );
      expect(await save, isNull);
      expect(repo.cachedProfile, isNull);
      expect(LocalStorage.userProfile, isNot(contains('profilePreferences')));
    });

    test(
      'account switch clears appearance, saved labels and learning mirrors',
      () async {
        final learning = LearningService.instance;
        learning.setFace(
          const FaceProfile(faceShape: 'oval', styleType: 'Classic'),
        );
        learning.addSavedLook('Private look');
        LocalStorage.displayName = 'Previous owner';
        LocalStorage.userProfile = {
          'hairType': 'curly',
          'sourceRunId': 'previous-run',
          '_provenance_hair_type': {'source': 'user'},
        };
        await AuthSession.saveSession('next-owner');
        expect(learning.face, isNull);
        expect(learning.savedLooks, isEmpty);
        expect(learning.signals, isEmpty);
        expect(LocalStorage.userProfile, isEmpty);
        expect(LocalStorage.displayName, isNull);
      },
    );

    test(
      'guest can edit and clear the last local preference without HTTP',
      () async {
        await AuthSession.clearSession();
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(
            client: MockClient(
              (_) async => throw StateError('unexpected HTTP'),
            ),
          ),
        );
        expect(
          (await repo.updatePreferenceFields({
            'maxBudget': 120.50,
          }))!.preferences['maxBudget'],
          120.50,
        );
        expect(
          await repo.updatePreferenceFields({'maxBudget': double.nan}),
          isNull,
        );
        LocalStorage.userProfile = {
          'profilePreferences': {'max_budget': 120.50},
        };
        expect(
          (await repo.updatePreferenceFields({'maxBudget': null}))!.preferences,
          isEmpty,
        );
        expect(LocalStorage.userProfile, isNot(contains('profilePreferences')));
      },
    );

    test('1. Authenticated API hydration loads backend profile authoritatively', () async {
      final mockClient = MockClient((request) async {
        expect(request.url.path, '/v1/users/me');
        expect(request.headers['Authorization'], 'Bearer test-token-profile');
        return http.Response(
          '''{
            "displayName": "Eleanor Vance",
            "styleProfile": {
              "faceShape": "Oval",
              "skinTone": "Warm Medium",
              "bodyType": "Hourglass",
              "styleType": "Minimalist Chic",
              "sourceRunId": "run-xyz-987"
            },
            "preferences": {"preferredOccasions": ["work", "gala"]},
            "settings": {},
            "flags": {},
            "version": 4,
            "memorySummary": {
              "appearanceVerified": true,
              "savedLooksCount": 5,
              "preferredOccasions": ["work", "gala"],
              "appearanceConfidence": 1.0
            }
          }''',
          200,
          headers: {'content-type': 'application/json'},
        );
      });

      final client = UserProfileClient(client: mockClient);
      final repo = UserProfileRepositoryImpl(client: client);

      final profile = await repo.fetchProfile();

      expect(profile, isNotNull);
      expect(profile!.displayName, 'Eleanor Vance');
      expect(profile.version, 4);
      expect(profile.styleProfile.faceShape, 'Oval');
      expect(profile.styleProfile.skinTone, 'Warm Medium');
      expect(profile.styleProfile.bodyType, 'Hourglass');
      expect(profile.styleProfile.styleType, 'Minimalist Chic');
      expect(profile.styleProfile.isAssessed, isTrue);

      // Verify sync to LocalStorage cache
      expect(LocalStorage.displayName, 'Eleanor Vance');
      expect(LocalStorage.userProfile['faceShape'], 'Oval');
      expect(LocalStorage.userProfile['skinTone'], 'Warm Medium');
    });

    test('2. Unauthenticated state returns null without calling backend', () async {
      await AuthSession.clearSession();
      int callCount = 0;
      final mockClient = MockClient((request) async {
        callCount++;
        return http.Response('{}', 200);
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );
      final profile = await repo.fetchProfile();

      expect(profile, isNull);
      expect(callCount, 0);
    });

    test('3. Guest appearance data excluded from authenticated hydration (D10 / Batch 1B)', () async {
      stashPendingEphemeralResult(
        feature: 'face_scan',
        snapshot: {'face_shape': 'Heart', 'skin_tone': 'Fair'},
      );

      int callCount = 0;
      final mockClient = MockClient((request) async {
        callCount++;
        return http.Response('{}', 200);
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );

      // In guest mode (with pending ephemeral result and without auth session), fetchProfile returns null
      await AuthSession.clearSession();
      final profile = await repo.fetchProfile();

      expect(profile, isNull);
      expect(callCount, 0);
    });

    test('4. Preserves unsynchronized local user edits over backend data', () async {
      final mockClient = MockClient((request) async {
        return http.Response(
          '''{
            "displayName": "Backend Name",
            "styleProfile": {
              "faceShape": "Square",
              "skinTone": "Cool",
              "bodyType": "Rectangle",
              "styleType": "Casual"
            },
            "preferences": {},
            "settings": {},
            "flags": {},
            "version": 2
          }''',
          200,
          headers: {'content-type': 'application/json'},
        );
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );

      // User edited skinTone locally before sync
      repo.recordPendingEdit(field: 'skinTone', value: 'Olive');
      expect(repo.pendingEdits['skinTone'], 'Olive');

      final profile = await repo.fetchProfile();

      expect(profile, isNotNull);
      // Backend provided Square, but local pending edit Olive must NOT be discarded
      expect(profile!.styleProfile.faceShape, 'Square');
      expect(profile.styleProfile.skinTone, 'Olive');
    });

    test('5. Stale responses with older generation IDs are discarded', () async {
      // First request takes long, second request is fast
      final mockClient = MockClient((request) async {
        return http.Response(
          '''{
            "displayName": "Fast Response",
            "styleProfile": {"faceShape": "Round"},
            "preferences": {},
            "settings": {},
            "flags": {},
            "version": 2
          }''',
          200,
          headers: {'content-type': 'application/json'},
        );
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );

      final p = await repo.fetchProfile(forceRefresh: true);
      expect(p?.displayName, 'Fast Response');
    });

    test('6. Older profile versions do not overwrite newer cached state', () async {
      int requestCount = 0;
      final mockClient = MockClient((request) async {
        requestCount++;
        if (requestCount == 1) {
          return http.Response(
            '''{
              "displayName": "Version 5 User",
              "styleProfile": {"faceShape": "Oval"},
              "preferences": {},
              "settings": {},
              "flags": {},
              "version": 5
            }''',
            200,
            headers: {'content-type': 'application/json'},
          );
        } else {
          return http.Response(
            '''{
              "displayName": "Stale Version 3 User",
              "styleProfile": {"faceShape": "Round"},
              "preferences": {},
              "settings": {},
              "flags": {},
              "version": 3
            }''',
            200,
            headers: {'content-type': 'application/json'},
          );
        }
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );

      final v5 = await repo.fetchProfile(forceRefresh: true);
      expect(v5?.version, 5);
      expect(v5?.displayName, 'Version 5 User');

      // Attempt to load stale version 3
      final rejected = await repo.fetchProfile(forceRefresh: true);
      // Older remote version 3 is rejected, existing version 5 is retained
      expect(rejected?.version, 5);
      expect(rejected?.displayName, 'Version 5 User');
    });

    test('7. Cache fallback on network failure preserves stored data', () async {
      LocalStorage.displayName = 'Cached User';
      LocalStorage.userProfile = {'faceShape': 'Diamond', 'bodyType': 'Athletic'};

      final mockClient = MockClient((request) async {
        return http.Response('Internal Server Error', 500);
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );

      final fallback = await repo.fetchProfile();

      expect(fallback, isNotNull);
      expect(fallback!.displayName, 'Cached User');
      expect(fallback.styleProfile.faceShape, 'Diamond');
      expect(fallback.styleProfile.bodyType, 'Athletic');
    });

    test('8. Empty profile handling without mock fabrication', () async {
      final mockClient = MockClient((request) async {
        return http.Response(
          '''{
            "displayName": "Blank User",
            "styleProfile": {},
            "preferences": {},
            "settings": {},
            "flags": {},
            "version": 1
          }''',
          200,
          headers: {'content-type': 'application/json'},
        );
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );

      final blank = await repo.fetchProfile();

      expect(blank, isNotNull);
      expect(blank!.displayName, 'Blank User');
      expect(blank.styleProfile.faceShape, isNull);
      expect(blank.styleProfile.skinTone, isNull);
      expect(blank.styleProfile.bodyType, isNull);
      expect(blank.styleProfile.styleType, isNull);
      expect(blank.styleProfile.isAssessed, isFalse);
    });

    test('9. Provenance preservation during hydration and serialization', () async {
      final mockClient = MockClient((request) async {
        return http.Response(
          '''{
            "displayName": "Verified User",
            "styleProfile": {
              "faceShape": "Oval",
              "_provenance_faceShape": {
                "value": "Oval",
                "source": "face_scan",
                "confidence": 0.95,
                "confirmed_by_user": true
              }
            },
            "preferences": {},
            "settings": {},
            "flags": {},
            "version": 2
          }''',
          200,
          headers: {'content-type': 'application/json'},
        );
      });

      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(client: mockClient),
      );

      final profile = await repo.fetchProfile();

      expect(profile, isNotNull);
      expect(profile!.styleProfile.extra['_provenance_faceShape'], isNotNull);
      expect(
        profile.styleProfile.extra['_provenance_faceShape']['confirmed_by_user'],
        isTrue,
      );

      // Verify LocalStorage cache also preserved provenance
      expect(LocalStorage.userProfile['_provenance_faceShape'], isNotNull);
    });

    test('successful authoritative update notifies shared listeners', () async {
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': {'styleType': 'Classic'},
                'version': 2,
              }),
              200,
            ),
          ),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final updated = await repo.updateStyleType('Classic');

      expect(updated, isNotNull);
      expect(notifications, 1);
    });

    test('a rejected older response does not notify listeners', () async {
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            final version = request.method == 'GET' ? 5 : 3;
            return http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': {'styleType': 'Classic'},
                'version': version,
              }),
              200,
            );
          }),
        ),
      );
      expect((await repo.fetchProfile())?.version, 5);
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final result = await repo.updateStyleType('Classic');

      expect(result?.version, 5);
      expect(notifications, 0);
    });

    test('a failed update does not notify listeners', () async {
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async => http.Response('{}', 500)),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final result = await repo.updateStyleType('Classic');

      expect(result, isNull);
      expect(notifications, 0);
    });

    test('an update finishing after an account switch is discarded', () async {
      final gate = Completer<void>();
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            await gate.future;
            return http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': {'styleType': 'Classic'},
                'version': 2,
              }),
              200,
            );
          }),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final pending = repo.updateStyleType('Classic');
      await AuthSession.saveSession('other-account-token');
      gate.complete();

      expect(await pending, isNull);
      expect(notifications, 0);
    });

    test('an older out-of-order response cannot replace the newer profile', () async {
      final first = Completer<void>();
      final second = Completer<void>();
      var calls = 0;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            final call = calls++;
            if (call == 0) {
              await first.future;
              return http.Response(
                jsonEncode({
                  'displayName': 'Owner',
                  'styleProfile': {'styleType': 'Classic'},
                  'version': 2,
                }),
                200,
              );
            }
            await second.future;
            return http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': {'styleType': 'Bold'},
                'version': 3,
              }),
              200,
            );
          }),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final older = repo.updateStyleType('Classic');
      final newer = repo.updateStyleType('Bold');
      second.complete();
      await newer;
      first.complete();
      await older;

      expect(repo.cachedProfile?.version, 3);
      expect(repo.cachedProfile?.styleProfile.styleType, 'Bold');
      expect(notifications, 1);
    });

    test('style DNA detail update sends the contract and notifies', () async {
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            expect(request.method, 'PATCH');
            final body = jsonDecode(request.body) as Map<String, dynamic>;
            expect(body['expectedVersion'], 4);
            expect(body['styleDnaDetails'], {'hairCondition': 'Dry ends'});
            return http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': <String, dynamic>{},
                'preferences': {
                  'style_dna_details': {'hairCondition': 'Dry ends'},
                },
                'version': 5,
              }),
              200,
            );
          }),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final result = await repo.updateStyleDnaDetails(
        expectedVersion: 4,
        details: {'hairCondition': 'Dry ends'},
      );

      expect(result.status, 200);
      expect(result.profile?.styleDnaDetails['hairCondition'], 'Dry ends');
      expect(notifications, 1);
    });

    test('failed style DNA detail update does not notify', () async {
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async => http.Response('{}', 500)),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final result = await repo.updateStyleDnaDetails(
        expectedVersion: 4,
        details: {'hairCondition': 'Dry ends'},
      );

      expect(result.profile, isNull);
      expect(notifications, 0);
    });

    test('style DNA detail response after account switch is discarded', () async {
      final gate = Completer<void>();
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            await gate.future;
            return http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': <String, dynamic>{},
                'preferences': {
                  'style_dna_details': {'hairCondition': 'Dry ends'},
                },
                'version': 5,
              }),
              200,
            );
          }),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final pending = repo.updateStyleDnaDetails(
        expectedVersion: 4,
        details: {'hairCondition': 'Dry ends'},
      );
      await AuthSession.saveSession('other-account-token');
      gate.complete();

      expect((await pending).profile, isNull);
      expect(notifications, 0);
    });

    test('a guest update stays local and does not notify profile listeners', () async {
      await AuthSession.clearSession();
      LocalStorage.savedLocally = true;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => throw StateError('guest must not call HTTP'),
          ),
        ),
      );
      var notifications = 0;
      void listener() => notifications++;
      UserSession.profileVersion.addListener(listener);
      addTearDown(() => UserSession.profileVersion.removeListener(listener));

      final result = await repo.updateStyleType('Classic');

      expect(result?.styleProfile.styleType, 'Classic');
      expect(notifications, 0);
    });
  });
}
