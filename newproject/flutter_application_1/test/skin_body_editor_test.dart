import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/skin_body_editor.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _size = {
  'category': 'tops',
  'sizeSystem': 'alpha',
  'sizeLabel': 'M',
  'brand': 'Label',
};
const _measurements = {
  'heightCm': 170,
  'shoulderWidthCm': 40,
  'chestCircumferenceCm': 90,
  'waistCircumferenceCm': 75,
  'hipCircumferenceCm': 95,
};

Map<String, dynamic> _profile({bool accepted = false}) => {
  'displayName': 'Owner',
  'version': accepted ? 8 : 7,
  'styleProfile': {
    ..._measurements,
    'skinUndertone': 'neutral',
    'bodyShape': 'rectangle',
    if (accepted) 'heightCm': null,
  },
  'attributeEvidence': {
    if (!accepted)
      'heightCm': {
        'value': 170,
        'source': 'user',
        'measurement_method': 'self_reported_cm',
      },
  },
  'bodyProportions': {
    if (!accepted)
      'shoulderWidthToHeight': {
        'value': 40 / 170,
        'method': 'manual_cm_ratio_v1',
      },
  },
  'preferences': {
    'appearanceGoals': 'Work outfits',
    'maxBudget': 0,
    'clothingSizes': [if (!accepted) _size],
    'preferredFitsByCategory': {'tops': accepted ? 'regular' : 'relaxed'},
  },
  'currentAppearanceOptions': {
    'skinUndertone': {'neutral': 'Neutral'},
    'bodyShape': {'rectangle': 'Rectangle'},
    'garmentCategories': {'tops': 'Tops'},
    'fitOptions': {'relaxed': 'Relaxed', 'regular': 'Regular'},
    'sizeSystems': {'alpha': 'Alpha'},
    'alphaSizes': {'M': 'M', 'L': 'L'},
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

  test(
    'a contextual update response cannot repopulate a switched account',
    () async {
      final started = Completer<void>();
      final reply = Completer<http.Response>();
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) {
            expect(jsonDecode(request.body), {
              'expectedVersion': 7,
              'preferredFits': {'tops': 'regular'},
            });
            started.complete();
            return reply.future;
          }),
        ),
      );
      final saving = repository.updateStyleAttributes({
        'expectedVersion': 7,
        'preferredFits': {'tops': 'regular'},
      });
      await started.future;
      await AuthSession.saveSession('other-owner');
      reply.complete(http.Response(jsonEncode(_profile(accepted: true)), 200));
      expect(await saving, isNull);
      expect(repository.cachedProfile, isNull);
    },
  );

  test(
    'hydrates measurements, independent evidence and read-only proportions',
    () {
      final parsed = UserProfile.fromJson(_profile());
      for (final entry in _measurements.entries) {
        expect(parsed.styleProfile.appearanceValue(entry.key), entry.value);
      }
      expect(parsed.styleProfile.appearanceValue('bodyShape'), 'rectangle');
      expect(parsed.styleProfile.appearanceValue('skinUndertone'), 'neutral');
      expect(
        parsed.attributeEvidence['heightCm']?.measurementMethod,
        'self_reported_cm',
      );
      final roundTrip = UserProfile.fromJson(parsed.toJson());
      expect(roundTrip.bodyProportions, parsed.bodyProportions);
      expect(roundTrip.preferences, parsed.preferences);
    },
  );

  testWidgets(
    'validates units, keeps failed draft, and displays accepted clears and fit',
    (tester) async {
      tester.view.physicalSize = const Size(950, 1500);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      var calls = 0;
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            calls++;
            expect(jsonDecode(request.body), {
              'expectedVersion': 7,
              'styleProfile': {'heightCm': null},
              'clothingSizes': [
                {..._size, 'sizeLabel': null},
              ],
              'preferredFits': {'tops': 'regular'},
            });
            if (calls == 1) return http.Response('{}', 409);
            return http.Response(jsonEncode(_profile(accepted: true)), 200);
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SkinBodyEditor(
              profile: UserProfile.fromJson(_profile()),
              repository: repository,
            ),
          ),
        ),
      );
      final height = find.byKey(const ValueKey('heightCm'));
      await tester.tap(find.text('Analyze body appearance'));
      await tester.pumpAndSettle();
      expect(find.text('Choose photo'), findsOneWidget);
      await tester.tap(find.text('Return to manual editing'));
      await tester.pumpAndSettle();
      expect(find.text('170'), findsOneWidget);
      await tester.enterText(height, '6 ft');
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Enter a positive number in cm'),
        findsOneWidget,
      );
      expect(calls, 0);
      await tester.enterText(height, '');
      await tester.tap(find.byTooltip('Clear size'));
      await tester.tap(find.text('Relaxed'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Regular').last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Could not save'), findsOneWidget);
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(find.text('Skin and body details saved.'), findsOneWidget);
      expect(find.byTooltip('Clear size'), findsNothing);
      expect(
        repository.cachedProfile?.styleProfile.appearanceValue('heightCm'),
        isNull,
      );
      expect(repository.cachedProfile?.preferences['preferredFitsByCategory'], {
        'tops': 'regular',
      });
    },
  );

  testWidgets('a saved body estimate returns to the editor as accepted values', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(950, 1500);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    Map<String, dynamic> bodyProfile(int version, {String? bodyShape}) => {
      'displayName': 'Owner',
      'version': version,
      'styleProfile': {
        ..._measurements,
        'skinUndertone': 'neutral',
        if (bodyShape != null) 'bodyShape': bodyShape,
      },
      'attributeEvidence': <String, dynamic>{},
      'bodyProportions': <String, dynamic>{},
      'preferences': {'appearanceGoals': 'Work outfits', 'maxBudget': 0},
      'currentAppearanceOptions': {
        'skinUndertone': {'neutral': 'Neutral'},
        'bodyShape': {'rectangle': 'Rectangle', 'triangle': 'Triangle'},
        'garmentCategories': {'tops': 'Tops'},
        'fitOptions': {'relaxed': 'Relaxed', 'regular': 'Regular'},
        'sizeSystems': {'alpha': 'Alpha'},
        'alphaSizes': {'M': 'M', 'L': 'L'},
      },
    };

    var version = 7;
    final repository = UserProfileRepositoryImpl(
      client: UserProfileClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(
              jsonEncode(
                bodyProfile(
                  version,
                  bodyShape: version > 7 ? 'triangle' : null,
                ),
              ),
              200,
            );
          }
          expect(jsonDecode(request.body), {
            'expectedVersion': 7,
            'skinBodyReview': {
              'runId': 'body-run',
              'selections': {'bodyShape': null},
            },
          });
          version = 8;
          return http.Response(
            jsonEncode(bodyProfile(8, bodyShape: 'triangle')),
            200,
          );
        }),
      ),
    );

    final png = base64Decode(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jf9sAAAAASUVORK5CYII=',
    );
    final scan = OutfitScanClient(
      client: MockClient((request) async {
        if (request.method == 'POST') {
          return http.Response('{"run_id":"body-run"}', 202);
        }
        return http.Response(
          jsonEncode({
            'status': 'completed',
            'result': {
              'analysisKind': 'bodyAppearance',
              'skinBodyObservations': {
                'bodyShape': {
                  'value': 'triangle',
                  'source': 'ollama-vision-v1',
                  'source_run_id': 'body-run',
                  'status': 'estimated',
                  'confidence': null,
                  'limitations': ['Approximate classification.'],
                },
              },
            },
          }),
          200,
        );
      }),
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SkinBodyEditor(
            profile: UserProfile.fromJson(bodyProfile(7)),
            repository: repository,
            bodyClient: scan,
            pickBodyPhoto: () async =>
                XFile.fromData(png, path: 'body.png', name: 'body.png'),
          ),
        ),
      ),
    );

    await tester.tap(find.text('Analyze body appearance'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Choose photo'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Analyze photo'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Review body estimates'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Body shape'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save selected'));
    await tester.pumpAndSettle();
    expect(
      find.text('Selected details saved to your profile.'),
      findsOneWidget,
    );

    await tester.tap(find.text('Close').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Return to manual editing'));
    await tester.pumpAndSettle();

    expect(find.text('Triangle'), findsOneWidget);
  });
}
