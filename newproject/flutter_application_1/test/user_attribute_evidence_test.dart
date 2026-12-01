import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

void main() {
  group('Canonical scalar evidence', () {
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

    test('late unauthorized PATCH does not sign out the next owner', () async {
      final response = Completer<http.Response>();
      final requestStarted = Completer<void>();
      final client = UserProfileClient(
        client: MockClient((_) {
          requestStarted.complete();
          return response.future;
        }),
      );
      final update = client.updateProfile(styleProfile: {'faceShape': 'oval'});
      await requestStarted.future;
      await AuthSession.saveSession('different-owner');
      response.complete(http.Response('{}', 401));
      expect(await update, isNull);
      expect(AuthSession.token, 'different-owner');
    });

    test(
      '1. Authenticated API hydration loads backend profile authoritatively',
      () async {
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
      },
    );

    test('evidence parsing tolerates older and malformed optional data', () {
      final json = <String, dynamic>{
        'styleProfile': {'faceShape': 'oval', 'skinTone': 'w02'},
        'attributeEvidence': {
          'faceShape': <String, dynamic>{
            'value': 'oval',
            'source': 'future-source',
            'status': 'future-status',
            'confidence': 0.82,
            'source_run_id': 'run',
            'observed_at': '2026-12-01T08:00:00Z',
            'analysis_timestamp': '2026-12-01T08:01:00Z',
            'confirmed_by_user': true,
            'confirmed_at': '2026-12-01T09:00:00Z',
            'model_version': 'model',
            'algorithm_version': 'algorithm',
            'evidence_quality': 'limited',
            'limitations': ['Limited lighting', 42],
          },
          'skinTone': <String, dynamic>{
            'value': 'w02',
            'confidence': 'invalid',
            'observed_at': 42,
            'source': null,
          },
          'bodyType': {'value': 'slim', 'confirmed_by_user': true},
          'other': 42,
        },
      };
      final profile = UserProfile.fromJson(json);
      final face = profile.attributeEvidence['faceShape']!;
      expect(face.source, 'future-source');
      expect(face.status, 'future-status');
      expect(face.confidence, 0.82);
      expect(face.sourceRunId, 'run');
      expect(face.observedAt, '2026-12-01T08:00:00Z');
      expect(face.analysisTimestamp, '2026-12-01T08:01:00Z');
      expect(face.confirmedByUser, isTrue);
      expect(face.confirmedAt, '2026-12-01T09:00:00Z');
      expect(face.modelVersion, 'model');
      expect(face.algorithmVersion, 'algorithm');
      expect(face.evidenceQuality, 'limited');
      expect(face.limitations, ['Limited lighting']);
      expect(profile.attributeEvidence.keys, ['faceShape', 'skinTone']);
      final skin = profile.attributeEvidence['skinTone']!;
      expect(skin.confidence, isNull);
      expect(skin.observedAt, isNull);
      expect(skin.analysisTimestamp, isNull);
      expect(skin.source, 'unknown');
      expect(
        UserProfile.fromJson(
          profile.toJson(),
        ).attributeEvidence['faceShape']!.source,
        'future-source',
      );
      json.remove('attributeEvidence');
      expect(UserProfile.fromJson(json).attributeEvidence, isEmpty);
    });

    test(
      'sparse PATCH refreshes evidence and rejects older responses',
      () async {
        final delayed = Completer<http.Response>();
        final received = Completer<void>();
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(
            client: MockClient((request) async {
              if (request.method == 'GET') {
                return _evidenceProfile(1, 'oval', 'vision');
              }
              final json = jsonDecode(request.body) as Map<String, dynamic>;
              if (json['styleProfile'] case {'faceShape': 'round'}) {
                received.complete();
                return delayed.future;
              }
              expect(json, {
                'styleProfile': {'faceShape': 'square'},
              });
              return _evidenceProfile(3, 'square', 'user');
            }),
          ),
        );
        final loaded = await repo.fetchProfile();
        expect(loaded!.attributeEvidence['faceShape']!.confidence, 0.82);
        expect(LocalStorage.userProfile, isNot(contains('attributeEvidence')));
        repo.recordPendingEdit(field: 'skinTone', value: 'w03');
        final older = repo.updateStyleAttributes({'faceShape': 'round'});
        await received.future;
        final changed = await repo.updateStyleAttributes({
          'faceShape': 'square',
        });
        expect(changed!.styleProfile.skinTone, 'w03');
        expect(changed.attributeEvidence['skinTone'], isNull);
        expect(changed.attributeEvidence['faceShape']!.source, 'user');
        expect(changed.attributeEvidence['faceShape']!.confidence, isNull);
        expect(
          repo.cachedProfile!.attributeEvidence['skinTone']!.source,
          'legacy',
        );
        delayed.complete(_evidenceProfile(2, 'round', 'user'));
        expect((await older)!.attributeEvidence['faceShape']!.value, 'square');
        expect(repo.cachedProfile!.version, 3);
      },
    );

    test(
      'account changes discard in-flight evidence and pending edits',
      () async {
        final delayed = Completer<http.Response>();
        final received = Completer<void>();
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(
            client: MockClient((request) async {
              if (request.headers['Authorization'] ==
                  'Bearer test-token-profile') {
                received.complete();
                return delayed.future;
              }
              return _evidenceProfile(1, 'square', 'user');
            }),
          ),
        );
        repo.recordPendingEdit(field: 'faceShape', value: 'round');
        final previous = repo.fetchProfile();
        await received.future;
        await AuthSession.saveSession('different-owner');
        final current = await repo.fetchProfile();
        delayed.complete(_evidenceProfile(99, 'oval', 'vision'));
        expect(await previous, isNull);
        expect(current!.attributeEvidence['faceShape']!.value, 'square');
        expect(repo.pendingEdits, isEmpty);
        await AuthSession.clearSession();
        expect(repo.cachedProfile, isNull);
        expect(await repo.fetchProfile(), isNull);
      },
    );
  });
}

http.Response _evidenceProfile(int version, String face, String source) {
  return http.Response(
    jsonEncode({
      'displayName': 'Owner',
      'version': version,
      'styleProfile': {'faceShape': face, 'skinTone': 'w02'},
      'attributeEvidence': {
        'faceShape': {
          'value': face,
          'source': source,
          'confidence': source == 'vision' ? 0.82 : null,
        },
        'skinTone': {'value': 'w02', 'source': 'legacy'},
      },
    }),
    200,
    headers: {'content-type': 'application/json'},
  );
}
