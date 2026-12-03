import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/current_appearance_editor.dart';
import 'package:fansivibe/features/profile/presentation/hair_beard_review.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

const facialFields = <String, String>{
  'foreheadHeightCategory': 'short',
  'jawlineShape': 'angular',
  'chinShape': 'square',
  'cheekboneProminence': 'moderate',
};

const facialOptions = <String, Map<String, String>>{
  'foreheadHeightCategory': {
    'short': 'Short',
    'medium': 'Medium',
    'tall': 'Tall',
  },
  'jawlineShape': {
    'rounded': 'Rounded',
    'angular': 'Angular',
    'tapered': 'Tapered',
    'other': 'Other',
  },
  'chinShape': {
    'rounded': 'Rounded',
    'pointed': 'Pointed',
    'square': 'Square',
    'other': 'Other',
  },
  'cheekboneProminence': {'low': 'Low', 'moderate': 'Moderate', 'high': 'High'},
};

const hairBeardOptions = <String, Map<String, String>>{
  'hairCoveragePattern': {
    'even': 'Even',
    'front_less_dense': 'Front less dense',
    'crown_less_dense': 'Crown less dense',
  },
  'hairGrowthDirection': {
    'forward': 'Forward',
    'backward': 'Backward',
    'mixed': 'Mixed',
  },
  'beardCoveragePattern': {
    'even': 'Even',
    'patchy': 'Patchy',
    'chin_less_dense': 'Chin less dense',
  },
  'beardGrowthDirection': {
    'downward': 'Downward',
    'sideways': 'Sideways',
    'mixed': 'Mixed',
  },
};

const fields = <String, Object>{
  'hairTexture': 'fine',
  'hairLengthCategory': 'short',
  'hairCoveragePattern': 'front_less_dense',
  'hairGrowthDirection': 'forward',
  'cowlickPresent': true,
  'hairLengthCm': 12.5,
  'hairColor': 'black',
  'hairlineBoundaryShape': 'rounded',
  ...facialFields,
  'currentHairstyleId': 'side_part',
  'beardPresent': true,
  'currentBeardStyleId': 'classic_stubble',
  'beardCoveragePattern': 'patchy',
  'beardGrowthDirection': 'downward',
  'beardLengthCm': 2.5,
  'beardDensity': 'medium',
  'beardColor': 'brown',
  'beardLengthCategory': 'stubble',
};

Map<String, dynamic> profileJson(Map<String, Object> values, int version) => {
  'displayName': 'Owner',
  'styleProfile': values,
  'version': version,
  'preferences': {'appearanceGoals': 'Work outfits', 'maxBudget': 0},
  'currentAppearanceOptions': {
    for (final entry in fields.entries)
      if (entry.value is String)
        entry.key: {entry.value as String: entry.value},
    ...facialOptions,
    ...hairBeardOptions,
  },
  'attributeEvidence': {
    for (final entry in values.entries)
      entry.key: {'value': entry.value, 'source': 'user'},
  },
};

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('owner-token');
  });

  tearDown(AuthSession.resetForTest);

  testWidgets('image-derived no beard asks before removing profile details', (
    tester,
  ) async {
    var saves = 0;
    final repository = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(
              jsonEncode(
                profileJson({'beardPresent': true, 'beardDensity': 'dense'}, 7),
              ),
              200,
            );
          }
          saves++;
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['hairBeardReview']['confirmBeardClear'], true);
          expect(body['hairBeardReview']['selections'], {'beardPresent': null});
          return http.Response(
            jsonEncode(profileJson({'beardPresent': false}, 8)),
            200,
          );
        }),
      ),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: HairBeardReviewButton(
            runId: 'run',
            repository: repository,
            observations: {
              'beardPresent': {
                'value': false,
                'source_run_id': 'run',
                'status': 'estimated',
              },
            },
          ),
        ),
      ),
    );
    await tester.tap(find.text('Review hair and beard estimates'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Beard presence'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save selected'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(saves, 0);
    await tester.tap(find.text('Save selected'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Remove details'));
    await tester.pumpAndSettle();
    expect(saves, 1);
    expect(
      repository.cachedProfile?.styleProfile.appearanceValue('beardPresent'),
      false,
    );
  });

  testWidgets('reviews selected estimates and reloads after a failed save', (
    tester,
  ) async {
    var attempts = 0;
    final repository = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(
              jsonEncode(profileJson({'hairColor': 'black'}, 7)),
              200,
            );
          }
          expect(jsonDecode(request.body), {
            'expectedVersion': 7,
            'hairBeardReview': {
              'runId': 'run',
              'selections': {'hairColor': null},
              'confirmBeardClear': false,
            },
          });
          if (++attempts == 1) return http.Response('{}', 409);
          final accepted = profileJson({'hairColor': 'gray'}, 8);
          accepted['attributeEvidence'] = {
            'hairColor': {
              'value': 'gray',
              'source': 'ollama-vision-v1',
              'accepted_at': 'now',
            },
          };
          return http.Response(jsonEncode(accepted), 200);
        }),
      ),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: HairBeardReviewButton(
            runId: 'run',
            repository: repository,
            observations: {
              'hairColor': {
                'value': 'gray',
                'source_run_id': 'run',
                'status': 'estimated',
              },
              'hairDensity': {
                'value': 'dense',
                'source_run_id': 'run',
                'status': 'estimated',
              },
            },
          ),
        ),
      ),
    );
    await tester.tap(find.text('Review hair and beard estimates'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Current profile: black'), findsOneWidget);
    expect(find.textContaining('Confidence: Unknown'), findsWidgets);
    await tester.tap(find.text('Hair color'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save selected'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Could not save'), findsOneWidget);
    await tester.tap(find.text('Reload profile'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Hair color'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save selected'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Current profile: gray'), findsOneWidget);
    expect(
      repository.cachedProfile?.attributeEvidence['hairColor']?.acceptedAt,
      'now',
    );
    expect(attempts, 2);
  });

  testWidgets('does not offer acceptance for a guest snapshot after sign-in', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: HairBeardReviewButton(
            observations: {
              'hairColor': {
                'value': 'gray',
                'source_run_id': 'guest',
                'status': 'estimated',
              },
            },
          ),
        ),
      ),
    );
    expect(find.text('Review hair and beard estimates'), findsNothing);
  });

  test(
    'rejects a save response older than the latest hydrated version',
    () async {
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            final version = request.method == 'GET' ? 9 : 8;
            return http.Response(jsonEncode(profileJson(fields, version)), 200);
          }),
        ),
      );
      expect((await repository.fetchProfile())?.version, 9);
      expect(
        await repository.updateStyleAttributes({
          'expectedVersion': 7,
          'hairColor': 'black',
        }),
        isNull,
      );
      expect(repository.cachedProfile?.version, 9);
    },
  );

  test('hydrates and serializes every field including explicit false', () {
    final noBeard = <String, Object>{
      for (final entry in fields.entries)
        if (!entry.key.toLowerCase().contains('beard')) entry.key: entry.value,
      'beardPresent': false,
    };
    final profile = UserProfile.fromJson(profileJson(noBeard, 7));
    expect(profile.styleProfile.appearanceValue('beardPresent'), false);
    expect(profile.styleProfile.appearanceValue('beardColor'), isNull);
    expect(profile.attributeEvidence['beardPresent']?.value, false);
    expect(profile.toJson()['styleProfile'], noBeard);
    final complete = UserProfile.fromJson(profileJson(fields, 8));
    for (final entry in fields.entries) {
      expect(complete.styleProfile.appearanceValue(entry.key), entry.value);
    }
  });

  testWidgets(
    'confirms removal, keeps draft on failure and shows accepted state',
    (tester) async {
      tester.view.physicalSize = const Size(950, 1550);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      var attempts = 0;
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            expect(request.method, 'PATCH');
            expect(jsonDecode(request.body), {
              'expectedVersion': 7,
              'styleProfile': {
                'beardPresent': false,
                'currentBeardStyleId': null,
                'beardCoveragePattern': null,
                'beardGrowthDirection': null,
                'beardLengthCm': null,
                'beardDensity': null,
                'beardColor': null,
                'beardLengthCategory': null,
              },
            });
            if (++attempts == 1) return http.Response('{}', 409);
            return http.Response(
              jsonEncode(profileJson({'beardPresent': false}, 8)),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: CurrentAppearanceEditor(
              profile: UserProfile.fromJson(profileJson(fields, 7)),
              repository: repository,
            ),
          ),
        ),
      );
      Future<void> chooseNo(int revision) async {
        await tester.tap(find.byKey(ValueKey('beardPresent:true:$revision')));
        await tester.pumpAndSettle();
        await tester.tap(find.text('No').last);
        await tester.pumpAndSettle();
      }

      await chooseNo(0);
      expect(find.text('Remove current beard details?'), findsOneWidget);
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();
      expect(attempts, 0);
      await chooseNo(1);
      await tester.tap(find.text('Remove details'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Could not save'), findsOneWidget);
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(find.text('Current appearance saved.'), findsOneWidget);
      expect(
        repository.cachedProfile?.styleProfile.appearanceValue('beardPresent'),
        false,
      );
      expect(
        repository.cachedProfile?.styleProfile.appearanceValue('beardColor'),
        isNull,
      );
    },
  );

  testWidgets('edits and clears optional facial details', (tester) async {
    tester.view.physicalSize = const Size(950, 2600);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final repository = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          expect(request.method, 'PATCH');
          expect(jsonDecode(request.body), {
            'expectedVersion': 7,
            'styleProfile': {
              'foreheadHeightCategory': 'tall',
              'jawlineShape': null,
            },
          });
          final accepted = {...facialFields, 'foreheadHeightCategory': 'tall'}
            ..remove('jawlineShape');
          return http.Response(jsonEncode(profileJson(accepted, 8)), 200);
        }),
      ),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: CurrentAppearanceEditor(
            profile: UserProfile.fromJson(profileJson(fields, 7)),
            repository: repository,
          ),
        ),
      ),
    );
    expect(find.text('Facial details'), findsOneWidget);
    await tester.tap(
      find.byKey(const ValueKey('foreheadHeightCategory:short:0')),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Tall').last);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('jawlineShape:angular:0')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Not set').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();
    expect(find.text('Current appearance saved.'), findsOneWidget);
    final saved = repository.cachedProfile!.styleProfile;
    expect(saved.appearanceValue('foreheadHeightCategory'), 'tall');
    expect(saved.appearanceValue('jawlineShape'), isNull);
    expect(saved.appearanceValue('chinShape'), 'square');
    expect(saved.appearanceValue('cheekboneProminence'), 'moderate');
  });

  testWidgets('edits hair and beard details and validates lengths', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(950, 4200);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    var attempts = 0;
    final repository = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          attempts++;
          expect(jsonDecode(request.body), {
            'expectedVersion': 7,
            'styleProfile': {
              'hairCoveragePattern': 'even',
              'cowlickPresent': false,
              'hairLengthCm': 20.5,
              'beardGrowthDirection': null,
            },
          });
          final accepted = {
            ...fields,
            'hairCoveragePattern': 'even',
            'cowlickPresent': false,
            'hairLengthCm': 20.5,
          }..remove('beardGrowthDirection');
          return http.Response(jsonEncode(profileJson(accepted, 8)), 200);
        }),
      ),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: CurrentAppearanceEditor(
            profile: UserProfile.fromJson(profileJson(fields, 7)),
            repository: repository,
          ),
        ),
      ),
    );

    await tester.tap(
      find.byKey(const ValueKey('hairCoveragePattern:front_less_dense:0')),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Even').last);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('cowlickPresent:true:0')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('No').last);
    await tester.pumpAndSettle();
    await tester.tap(
      find.byKey(const ValueKey('beardGrowthDirection:downward:0')),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Not set').last);
    await tester.pumpAndSettle();

    final length = find.byKey(const ValueKey('hairLengthCm'));
    await tester.ensureVisible(length);
    await tester.enterText(length, '301');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();
    expect(
      find.text('Enter a positive number up to 300 cm, or leave blank.'),
      findsOneWidget,
    );
    expect(attempts, 0);

    await tester.enterText(length, '20.5');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();
    expect(attempts, 1);
    expect(find.text('Current appearance saved.'), findsOneWidget);
    final saved = repository.cachedProfile!.styleProfile;
    expect(saved.appearanceValue('hairCoveragePattern'), 'even');
    expect(saved.appearanceValue('cowlickPresent'), false);
    expect(saved.appearanceValue('hairLengthCm'), 20.5);
    expect(saved.appearanceValue('beardGrowthDirection'), isNull);
  });

  test(
    'discards a current-appearance response after an account change',
    () async {
      final started = Completer<void>();
      final response = Completer<http.Response>();
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) {
            started.complete();
            return response.future;
          }),
        ),
      );
      final saved = repository.updateStyleAttributes({
        'expectedVersion': 7,
        'hairColor': 'black',
      });
      await started.future;
      await AuthSession.saveSession('other-token');
      response.complete(http.Response(jsonEncode(profileJson(fields, 8)), 200));
      expect(await saved, isNull);
      expect(repository.cachedProfile, isNull);
    },
  );
}
