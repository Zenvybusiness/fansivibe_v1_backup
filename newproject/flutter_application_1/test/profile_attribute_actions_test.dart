import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

const choices = {
  ProfileAttribute.faceShape: ('Oval', 'rectangular'),
  ProfileAttribute.skinTone: ('w01', 'w02'),
  ProfileAttribute.bodyType: ('slim', 'curvy'),
  ProfileAttribute.hairType: ('straight', 'wavy'),
  ProfileAttribute.hairDensity: ('dense', 'sparse'),
  ProfileAttribute.styleType: ('Classic', 'Minimalist'),
};

http.Response profile(
  ProfileAttribute attribute,
  String? value,
  int version, {
  bool confirmed = false,
  bool fromUser = false,
  double? confidence,
  String owner = 'Owner',
}) => http.Response(
  jsonEncode({
    'displayName': owner,
    'styleProfile': {attribute.name: value},
    'preferences': {
      'dislikes': ['wool'],
    },
    'settings': <String, dynamic>{},
    'flags': <String, dynamic>{},
    'version': version,
    if (value != null)
      'attributeEvidence': {
        attribute.name: {
          'value': value,
          'source': fromUser ? 'user' : 'scan',
          'status': confirmed ? 'confirmed' : 'unknown',
          'confidence': confidence,
          'confirmed_by_user': confirmed,
          if (confirmed) 'confirmed_at': '2026-12-02T09:00:00Z',
          if (confirmed) 'confirmation_method': 'explicit',
        },
      },
  }),
  200,
);

UserProfileRepositoryImpl repository(
  Future<http.Response> Function(http.Request) handler,
) => UserProfileRepositoryImpl(
  client: UserProfileClient(client: MockClient(handler)),
);

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('owner-token');
  });

  tearDown(AuthSession.clearSession);

  for (final entry in choices.entries) {
    test(
      '${entry.key.name} confirm, correct, then explicitly confirm again',
      () async {
        final attribute = entry.key;
        final (old, replacement) = entry.value;
        var posts = 0;
        final repo = repository((request) async {
          expect(request.headers['Authorization'], 'Bearer owner-token');
          if (request.method == 'GET') return profile(attribute, old, 3);
          expect(request.method, 'POST');
          expect(request.url.path, '/v1/users/me/attribute-actions');
          expect(request.headers['content-type'], 'application/json');
          final step = posts++;
          expect(jsonDecode(request.body), {
            'attribute': attribute.name,
            'action': step == 1 ? 'correct' : 'confirm',
            'expectedValue': step == 2 ? replacement : old,
            'expectedVersion': 3 + step,
            if (step == 1) 'replacementValue': replacement,
          });
          return profile(
            attribute,
            step == 0 ? old : replacement,
            4 + step,
            confirmed: step != 1,
            fromUser: step != 0,
            confidence: step == 0 ? 0.72 : null,
          );
        });
        final reviewed = (await repo.fetchProfile())!;
        expect(
          await repo.applyAttributeAction(
            attribute: attribute,
            reviewed: reviewed,
          ),
          ProfileAttributeActionResult.saved,
        );
        final confirmed = repo.cachedProfile!;
        expect(confirmed.preferences['dislikes'], ['wool']);
        expect(confirmed.attributeEvidence[attribute.name]!.confidence, 0.72);
        expect(
          repo.wasExplicitlyConfirmed(
            confirmed.attributeEvidence[attribute.name]!,
          ),
          isTrue,
        );
        expect(
          await repo.applyAttributeAction(
            attribute: attribute,
            reviewed: confirmed,
            replacement: replacement,
          ),
          ProfileAttributeActionResult.saved,
        );
        final corrected = repo.cachedProfile!;
        final evidence = corrected.attributeEvidence[attribute.name]!;
        expect(evidence.value, replacement);
        expect(evidence.source, 'user');
        expect(evidence.confirmedByUser, isFalse);
        expect(evidence.confidence, isNull);
        expect(
          await repo.applyAttributeAction(
            attribute: attribute,
            reviewed: corrected,
          ),
          ProfileAttributeActionResult.saved,
        );
        expect(
          repo.cachedProfile!.attributeEvidence[attribute.name]!.confidence,
          isNull,
        );
        expect(posts, 3);
      },
    );
  }

  for (final kind in ['stale_profile', 'stale_attribute']) {
    test('$kind refreshes authority without retrying the POST', () async {
      const attribute = ProfileAttribute.hairType;
      final calls = <String>[];
      final repo = repository((request) async {
        calls.add(request.method);
        if (request.method == 'POST') {
          return http.Response(jsonEncode({'kind': kind}), 409);
        }
        return calls.length == 1
            ? profile(attribute, 'straight', 3)
            : profile(attribute, 'curly', 4);
      });
      final old = (await repo.fetchProfile())!;
      expect(
        await repo.applyAttributeAction(attribute: attribute, reviewed: old),
        ProfileAttributeActionResult.changed,
      );
      expect(repo.cachedProfile!.styleProfile.hairType, 'curly');
      expect(repo.canReviewAttributes(old), isFalse);
      expect(repo.canReviewAttributes(repo.cachedProfile!), isTrue);
      expect(
        await repo.applyAttributeAction(attribute: attribute, reviewed: old),
        ProfileAttributeActionResult.changed,
      );
      expect(calls, ['GET', 'POST', 'GET']);
    });
  }

  for (final (status, outcome, refresh) in [
    (401, ProfileAttributeActionResult.sessionEnded, false),
    (404, ProfileAttributeActionResult.missing, true),
    (422, ProfileAttributeActionResult.invalid, false),
    (500, ProfileAttributeActionResult.failed, true),
    (200, ProfileAttributeActionResult.failed, true),
    (0, ProfileAttributeActionResult.timedOut, true),
  ]) {
    test('action failure $status has recovery and no mutation retry', () async {
      const attribute = ProfileAttribute.skinTone;
      final calls = <String>[];
      final repo = repository((request) async {
        calls.add(request.method);
        if (request.method == 'GET') {
          return calls.length == 1
              ? profile(attribute, 'w01', 1)
              : http.Response('', 503);
        }
        if (status == 0) throw TimeoutException('test timeout');
        return http.Response('{"profile": {}}', status);
      });
      final reviewed = (await repo.fetchProfile())!;
      expect(
        await repo.applyAttributeAction(
          attribute: attribute,
          reviewed: reviewed,
          replacement: 'w02',
        ),
        outcome,
      );
      expect(calls, ['GET', 'POST', if (refresh) 'GET']);
      if (status == 401) {
        expect(AuthSession.isAuthenticated, isFalse);
        expect(repo.cachedProfile, isNull);
      } else {
        expect(repo.cachedProfile, same(reviewed));
        expect(repo.canReviewAttributes(reviewed), !refresh);
      }
    });
  }

  for (final (switchAccount, status) in [
    (false, 200),
    (true, 200),
    (true, 401),
  ]) {
    test(
      'late $status is isolated after ${switchAccount ? 'account switch' : 'logout'}',
      () async {
        const attribute = ProfileAttribute.faceShape;
        final response = Completer<http.Response>();
        final repo = repository((request) async {
          if (request.method == 'POST') return response.future;
          return request.headers['Authorization'] == 'Bearer next-token'
              ? profile(attribute, 'heart', 1, owner: 'Next')
              : profile(attribute, 'Oval', 4);
        });
        final reviewed = (await repo.fetchProfile())!;
        final pending = repo.applyAttributeAction(
          attribute: attribute,
          reviewed: reviewed,
          replacement: switchAccount ? 'square' : null,
        );
        if (switchAccount) {
          await AuthSession.saveSession('next-token');
          await repo.fetchProfile();
        } else {
          await AuthSession.clearSession();
        }
        response.complete(
          status == 200
              ? profile(
                  attribute,
                  switchAccount ? 'square' : 'Oval',
                  5,
                  confirmed: !switchAccount,
                  fromUser: switchAccount,
                )
              : http.Response('', status),
        );
        expect(await pending, ProfileAttributeActionResult.sessionEnded);
        expect(repo.cachedProfile?.displayName, switchAccount ? 'Next' : null);
        expect(AuthSession.token, switchAccount ? 'next-token' : null);
      },
    );
  }

  test(
    'late GET and ordinary PATCH cannot replace a newer action response',
    () async {
      const attribute = ProfileAttribute.faceShape;
      final get = Completer<http.Response>();
      final patch = Completer<http.Response>();
      var getCount = 0;
      final repo = repository(
        (request) async => switch (request.method) {
          'GET' =>
            getCount++ == 0 ? profile(attribute, 'Oval', 3) : await get.future,
          'PATCH' => await patch.future,
          _ => profile(attribute, 'square', 5, fromUser: true),
        },
      );
      final reviewed = (await repo.fetchProfile())!;
      final lateGet = repo.fetchProfile(forceRefresh: true);
      final latePatch = repo.updateStyleAttributes({'hairType': 'coily'});
      expect(
        await repo.applyAttributeAction(
          attribute: attribute,
          reviewed: reviewed,
          replacement: 'square',
        ),
        ProfileAttributeActionResult.saved,
      );
      get.complete(profile(attribute, 'Oval', 3));
      patch.complete(profile(attribute, 'Oval', 4));
      expect((await lateGet)!.styleProfile.faceShape, 'square');
      expect((await latePatch)!.styleProfile.faceShape, 'square');
      expect(repo.cachedProfile!.version, 5);
    },
  );

  test(
    'pending edits, missing values, and identical corrections cannot send POST',
    () async {
      const attribute = ProfileAttribute.hairDensity;
      final repo = repository((request) async {
        expect(request.method, 'GET');
        return profile(attribute, 'dense', 2, confidence: 0.8);
      });
      final reviewed = (await repo.fetchProfile())!;
      expect(
        await repo.applyAttributeAction(
          attribute: attribute,
          reviewed: reviewed,
          replacement: 'dense',
        ),
        ProfileAttributeActionResult.invalid,
      );
      expect(
        await repo.applyAttributeAction(
          attribute: ProfileAttribute.bodyType,
          reviewed: reviewed,
        ),
        ProfileAttributeActionResult.missing,
      );
      repo.recordPendingEdit(field: attribute.name, value: 'sparse');
      final pending = (await repo.fetchProfile())!;
      expect(pending.styleProfile.hairDensity, 'sparse');
      expect(pending.attributeEvidence, isEmpty);
      expect(
        await repo.applyAttributeAction(
          attribute: attribute,
          reviewed: pending,
        ),
        ProfileAttributeActionResult.changed,
      );
    },
  );

  test(
    'old compatible profiles without a version render with actions disabled',
    () async {
      final repo = repository(
        (request) async => http.Response(
          '{"displayName":"Owner","styleProfile":{"faceShape":"Oval"},"attributeEvidence":{"faceShape":false}}',
          200,
        ),
      );
      final reviewed = (await repo.fetchProfile())!;
      expect(reviewed.styleProfile.faceShape, 'Oval');
      expect(reviewed.attributeEvidence, isEmpty);
      expect(repo.canReviewAttributes(reviewed), isFalse);
    },
  );

  test(
    'face action keeps the returned evidence and fetches journey assessment',
    () async {
      const attribute = ProfileAttribute.faceShape;
      final calls = <String>[];
      const subjects = {
        'face_shape': {
          'value': 'square',
          'source': 'user',
          'status': 'confirmed',
        },
        'jawline': {
          'value': 'angular',
          'status': 'estimated',
          'analysis_timestamp': '2020-01-01T00:00:00Z',
        },
      };
      final repo = repository((request) async {
        calls.add(request.url.path);
        if (request.url.path.endsWith('/facial-profile')) {
          expect(request.url.queryParameters['journey'], 'hairstyle');
          return http.Response(
            jsonEncode({
              'facialProfile': {'subjects': subjects},
              'assessment': {
                'journey': 'hairstyle',
                'canReuseFacialProfile': false,
                'needsFacialScan': true,
                'outdatedSubjects': ['jawline'],
                'missingSubjects': ['forehead'],
              },
            }),
            200,
          );
        }
        if (request.method == 'GET') return profile(attribute, 'oval', 1);
        final result =
            jsonDecode(profile(attribute, 'square', 2, fromUser: true).body)
                as Map<String, dynamic>;
        result['facialProfile'] = {'subjects': subjects};
        return http.Response(jsonEncode(result), 200);
      });
      final reviewed = (await repo.fetchProfile())!;
      expect(
        await repo.applyAttributeAction(
          attribute: attribute,
          reviewed: reviewed,
          replacement: 'square',
        ),
        ProfileAttributeActionResult.saved,
      );
      expect(
        repo.cachedProfile!.attributeEvidence[attribute.name]!.value,
        'square',
      );
      expect(
        repo.cachedProfile!.facialProfile!
            .subject('jawline')!
            .analysisTimestamp,
        '2020-01-01T00:00:00Z',
      );
      final assessment = (await repo.fetchFacialProfile(
        journey: 'hairstyle',
      ))!.assessment;
      expect(assessment.canReuseFacialProfile, isFalse);
      expect(assessment.needsFacialScan, isTrue);
      expect(assessment.missingSubjects, ['forehead']);
      expect(assessment.outdatedSubjects, ['jawline']);
      expect(calls, [
        '/v1/users/me',
        '/v1/users/me/attribute-actions',
        '/v1/users/me/facial-profile',
      ]);
    },
  );

  test(
    'explicit confirmation survives refresh, clearCache, recreation, and relogin',
    () async {
      final responses = <http.Response>[
        profile(
          ProfileAttribute.faceShape,
          'oval',
          1,
          confirmed: true,
          confidence: 0.7,
        ),
        profile(
          ProfileAttribute.faceShape,
          'oval',
          1,
          confirmed: true,
          confidence: 0.7,
        ),
        profile(
          ProfileAttribute.faceShape,
          'oval',
          1,
          confirmed: true,
          confidence: 0.7,
        ),
        profile(
          ProfileAttribute.faceShape,
          'oval',
          1,
          confirmed: true,
          confidence: 0.7,
        ),
      ];
      var i = 0;
      final repo = repository((_) async => responses[i++]);
      await AuthSession.saveSession('owner-token');

      final first = await repo.fetchProfile(forceRefresh: true);
      expect(
        repo.wasExplicitlyConfirmed(first!.attributeEvidence['faceShape']!),
        isTrue,
      );
      final refreshed = await repo.fetchProfile(forceRefresh: true);
      expect(
        repo.wasExplicitlyConfirmed(refreshed!.attributeEvidence['faceShape']!),
        isTrue,
      );
      repo.clearCache();
      final afterClear = await repo.fetchProfile(forceRefresh: true);
      expect(
        repo.wasExplicitlyConfirmed(
          afterClear!.attributeEvidence['faceShape']!,
        ),
        isTrue,
      );

      final repo2 = repository(
        (_) async => profile(
          ProfileAttribute.faceShape,
          'oval',
          1,
          confirmed: true,
          confidence: 0.7,
        ),
      );
      final recreated = await repo2.fetchProfile(forceRefresh: true);
      expect(
        repo2.wasExplicitlyConfirmed(
          recreated!.attributeEvidence['faceShape']!,
        ),
        isTrue,
      );
      await AuthSession.clearSession();
      await AuthSession.saveSession('owner-token');
      final relogin = await repo2.fetchProfile(forceRefresh: true);
      expect(
        repo2.wasExplicitlyConfirmed(relogin!.attributeEvidence['faceShape']!),
        isTrue,
      );
    },
  );

  test(
    'ambiguous historical confirmation is not treated as explicit',
    () async {
      final ambiguous = http.Response(
        jsonEncode({
          'displayName': 'Owner',
          'styleProfile': {'faceShape': 'oval'},
          'preferences': <String, dynamic>{},
          'settings': <String, dynamic>{},
          'flags': <String, dynamic>{},
          'version': 1,
          'attributeEvidence': {
            'faceShape': {
              'value': 'oval',
              'source': 'user',
              'confirmed_by_user': true,
              'confirmed_at': '2026-12-02T09:00:00Z',
            },
          },
        }),
        200,
      );
      final repo = repository((_) async => ambiguous);
      final prof = await repo.fetchProfile(forceRefresh: true);
      final evidence = prof!.attributeEvidence['faceShape']!;
      expect(evidence.confirmedByUser, isTrue);
      expect(evidence.hasExplicitConfirmation, isFalse);
      expect(repo.wasExplicitlyConfirmed(evidence), isFalse);
    },
  );
}
