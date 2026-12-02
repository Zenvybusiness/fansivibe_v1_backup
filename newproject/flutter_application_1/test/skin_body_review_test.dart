import 'dart:convert';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/skin_body_review.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> profileJson(Map<String, Object> values, int version) => {
  'displayName': 'Owner',
  'styleProfile': values,
  'version': version,
  'preferences': {'appearanceGoals': 'Work outfits', 'maxBudget': 0},
  'currentAppearanceOptions': {
    'bodyShape': {
      'rectangle': 'Rectangle',
      'triangle': 'Triangle',
      'hourglass': 'Hourglass',
      'oval': 'Oval',
    },
    'bodyType': {
      'slim': 'Slim',
      'average': 'Average',
      'curvy': 'Curvy',
      'plus': 'Plus',
    },
    'skinTone': {'w00': 'W00', 'w01': 'W01'},
  },
  'attributeEvidence': {
    for (final entry in values.entries)
      entry.key: {'value': entry.value, 'source': 'user'},
  },
};

Map<String, dynamic> _estimate(String value) => {
  'value': value,
  'source': 'ollama-vision-v1',
  'source_run_id': 'run',
  'status': 'estimated',
  'confidence': null,
  'limitations': [
    'Image estimate. Visibility and classification accuracy are unverified.',
  ],
};

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('owner-token');
  });

  tearDown(AuthSession.resetForTest);

  testWidgets('accepts an unchanged estimate and corrects another', (
    tester,
  ) async {
    var saves = 0;
    final repository = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(
              jsonEncode(profileJson({'bodyType': 'average'}, 7)),
              200,
            );
          }
          saves++;
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['expectedVersion'], 7);
          expect(body['skinBodyReview'], {
            'runId': 'run',
            'selections': {'bodyShape': null, 'bodyType': 'curvy'},
          });
          return http.Response(
            jsonEncode(
              profileJson({'bodyShape': 'triangle', 'bodyType': 'curvy'}, 8),
            ),
            200,
          );
        }),
      ),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SkinBodyReviewButton(
            runId: 'run',
            repository: repository,
            observations: {
              'bodyShape': _estimate('triangle'),
              'bodyType': _estimate('slim'),
            },
          ),
        ),
      ),
    );
    await tester.tap(find.text('Review body estimates'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Body shape'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Body type'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('bodyType:slim')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Curvy'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Save selected'));
    await tester.pumpAndSettle();

    expect(saves, 1);
    expect(
      find.text('Selected details saved to your profile.'),
      findsOneWidget,
    );
    expect(
      repository.cachedProfile?.styleProfile.appearanceValue('bodyShape'),
      'triangle',
    );
    expect(repository.cachedProfile?.styleProfile.bodyType, 'curvy');
  });

  testWidgets('keeps the review unavailable for foreign or partial evidence', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SkinBodyReviewButton(
            runId: 'run',
            observations: {
              'bodyShape': {
                'value': 'triangle',
                'source_run_id': 'other-run',
                'status': 'estimated',
              },
              'bodyType': {'value': 'slim', 'source_run_id': 'run'},
            },
          ),
        ),
      ),
    );
    expect(find.text('Review body estimates'), findsNothing);
  });
}
