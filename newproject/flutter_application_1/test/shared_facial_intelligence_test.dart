import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_input_screen.dart';
import 'package:fansivibe/features/grooming/presentation/widgets/grooming_widgets.dart';
import 'package:fansivibe/features/hairstyle/presentation/face_scan_screen.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

FacialProfileState _facialState({
  required String journey,
  bool canReuse = true,
  bool needsScan = false,
  String? faceShape = 'oval',
  bool confirmed = false,
}) {
  final subjects = <String, dynamic>{};
  if (faceShape != null) {
    subjects['face_shape'] = {
      'value': faceShape,
      'status': confirmed ? 'confirmed' : 'estimated',
      if (confirmed) 'confirmed_by_user': true,
    };
  }
  return FacialProfileState.fromJson({
    'facialProfile': {
      'schemaVersion': 'facial-profile-v1',
      'subjects': subjects,
    },
    'assessment': {
      'journey': journey,
      'canReuseFacialProfile': canReuse,
      'needsFacialScan': needsScan,
      'needsJourneyAnalysis': true,
      'journeyCompleted': false,
      'requiredSubjects': ['face_shape'],
      'recommendedAction': needsScan
          ? 'rescan_outdated'
          : 'run_journey_analysis',
      if (faceShape != null) 'faceShape': faceShape,
    },
  });
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
    LocalStorage.savedLocally = false;
    LearningService.instance.setFace(const FaceProfile());
  });

  tearDown(() async {
    await AuthSession.clearSession();
    LocalStorage.savedLocally = false;
    LearningService.instance.setFace(const FaceProfile());
  });

  group('SharedFacialProfile models & client', () {
    test('parses 8-subject facial profile and assessment', () {
      final state = FacialProfileState.fromJson({
        'facialProfile': {
          'schemaVersion': 'facial-profile-v1',
          'journeyCompletions': {'initial': '2026-11-28T10:00:00Z'},
          'subjects': {
            'face_shape': {
              'value': 'oval',
              'status': 'confirmed',
              'source': 'user',
              'confirmed_by_user': true,
              'confidence': 1.0,
            },
            'forehead': {
              'value': {'forehead_height_observable': false},
              'status': 'insufficient_evidence',
              'source': 'mediapipe-face-landmarker-v1',
              'experimental': true,
            },
          },
        },
        'assessment': {
          'journey': 'hairstyle',
          'canReuseFacialProfile': true,
          'needsFacialScan': false,
          'needsJourneyAnalysis': true,
          'journeyCompleted': false,
          'recommendedAction': 'run_journey_analysis',
          'faceShape': 'oval',
        },
      });

      expect(state.profile.canonicalFaceShape, 'oval');
      expect(state.profile.subject('face_shape')?.confirmedByUser, isTrue);
      expect(
        state.profile.subject('forehead')?.status,
        'insufficient_evidence',
      );
      expect(state.assessment.canReuseFacialProfile, isTrue);
      expect(state.assessment.needsJourneyAnalysis, isTrue);
    });

    test(
      'UserProfileClient.getFacialProfile returns state on 200 and null on 401',
      () async {
        final client200 = UserProfileClient(
          client: MockClient((request) async {
            expect(request.url.path, '/v1/users/me/facial-profile');
            expect(request.url.queryParameters['journey'], 'beard');
            return http.Response(
              jsonEncode({
                'facialProfile': {
                  'schemaVersion': 'facial-profile-v1',
                  'subjects': {
                    'face_shape': {'value': 'square', 'status': 'estimated'},
                  },
                },
                'assessment': {
                  'journey': 'beard',
                  'canReuseFacialProfile': true,
                  'needsFacialScan': false,
                  'needsJourneyAnalysis': true,
                  'journeyCompleted': false,
                  'recommendedAction': 'run_journey_analysis',
                  'faceShape': 'square',
                },
              }),
              200,
            );
          }),
        );
        final res = await client200.getFacialProfile(journey: 'beard');
        expect(res, isNotNull);
        expect(res!.profile.canonicalFaceShape, 'square');

        final client401 = UserProfileClient(
          client: MockClient((_) async => http.Response('Unauthorized', 401)),
        );
        final res401 = await client401.getFacialProfile(journey: 'beard');
        expect(res401, isNull);

        final clientGrooming = UserProfileClient(
          client: MockClient((request) async {
            expect(request.url.queryParameters['journey'], 'grooming');
            return http.Response(
              jsonEncode({
                'facialProfile': {
                  'schemaVersion': 'facial-profile-v1',
                  'subjects': {
                    'face_shape': {'value': 'oval', 'status': 'estimated'},
                  },
                },
                'assessment': {
                  'journey': 'grooming',
                  'canReuseFacialProfile': true,
                  'needsFacialScan': false,
                  'recommendedAction': 'run_journey_analysis',
                },
              }),
              200,
            );
          }),
        );
        final resGrooming = await clientGrooming.getFacialProfile(
          journey: 'grooming',
        );
        expect(resGrooming?.assessment.journey, 'grooming');
      },
    );
  });

  group('Flutter scan journey reuse UI', () {
    testWidgets(
      'FaceScanScreen shows saved facial profile banner for authenticated user',
      (tester) async {
        await AuthSession.saveSession('test-token');
        LearningService.instance.setFace(const FaceProfile(faceShape: 'oval'));

        await tester.pumpWidget(
          MaterialApp(
            home: FaceScanScreen(
              fetchFacialProfile: () async => FacialProfileState.fromJson({
                'facialProfile': {
                  'schemaVersion': 'facial-profile-v1',
                  'subjects': {
                    'face_shape': {'value': 'oval', 'status': 'estimated'},
                    'face_proportions': {'value': 'balanced', 'status': 'estimated'},
                    'face_width_length': {'value': '0.78', 'status': 'estimated'},
                    'facial_landmarks': {'value': 'detected', 'status': 'estimated'},
                  },
                },
                'assessment': {
                  'journey': 'hairstyle',
                  'canReuseFacialProfile': true,
                  'needsFacialScan': false,
                  'recommendedAction': 'run_journey_analysis',
                },
              }),
            ),
          ),
        );
        await tester.pump();

        expect(
          find.byKey(const Key('saved_facial_profile_banner')),
          findsOneWidget,
        );
        expect(find.text('Use Saved Facial Profile'), findsOneWidget);
      },
    );

    testWidgets(
      'FaceScanScreen hides saved facial profile banner when assessment requires rescan',
      (tester) async {
        await AuthSession.saveSession('test-token');
        LearningService.instance.setFace(const FaceProfile(faceShape: 'oval'));

        await tester.pumpWidget(
          MaterialApp(
            home: FaceScanScreen(
              fetchFacialProfile: () async => FacialProfileState.fromJson({
                'facialProfile': {
                  'schemaVersion': 'facial-profile-v1',
                  'subjects': {
                    'face_shape': {'value': 'oval', 'status': 'estimated'},
                  },
                },
                'assessment': {
                  'journey': 'hairstyle',
                  'canReuseFacialProfile': false,
                  'needsFacialScan': true,
                  'needsJourneyAnalysis': true,
                  'journeyCompleted': false,
                  'requiredSubjects': [
                    'face_shape',
                    'face_proportions',
                    'face_width_length',
                    'facial_landmarks',
                  ],
                  'missingSubjects': [
                    'face_proportions',
                    'face_width_length',
                    'facial_landmarks',
                  ],
                  'recommendedAction': 'complete_missing',
                  'faceShape': 'oval',
                },
              }),
            ),
          ),
        );
        await tester.pump();
        await tester.pump();

        expect(
          find.byKey(const Key('saved_facial_profile_banner')),
          findsNothing,
        );
      },
    );

    testWidgets(
      'FaceScanScreen hides saved facial profile banner for guest user',
      (tester) async {
        await AuthSession.clearSession();
        LocalStorage.savedLocally = true;
        LearningService.instance.setFace(const FaceProfile(faceShape: 'oval'));

        await tester.pumpWidget(const MaterialApp(home: FaceScanScreen()));
        await tester.pump();

        expect(
          find.byKey(const Key('saved_facial_profile_banner')),
          findsNothing,
        );
      },
    );

    testWidgets(
      'GroomingInputScreen pre-populates from local profile without claiming backend reuse',
      (tester) async {
        LearningService.instance.setFace(const FaceProfile(faceShape: 'oval'));

        await tester.pumpWidget(const MaterialApp(home: GroomingInputScreen()));
        await tester.pump();

        expect(
          find.byKey(const Key('grooming_reused_facial_profile_banner')),
          findsNothing,
        );
        expect(find.widgetWithText(GroomingOptionChip, 'Oval'), findsOneWidget);
      },
    );

    testWidgets(
      'GroomingInputScreen requests beard assessment by default and reuses shared profile',
      (tester) async {
        await AuthSession.saveSession('test-token');
        LearningService.instance.setFace(const FaceProfile());
        final requested = <String>[];

        await tester.pumpWidget(
          MaterialApp(
            home: GroomingInputScreen(
              fetchFacialProfile: (journey) async {
                requested.add(journey);
                return _facialState(journey: journey);
              },
            ),
          ),
        );
        await tester.pump();
        await tester.pump();

        expect(requested, ['beard']);
        expect(
          find.byKey(const Key('grooming_reused_facial_profile_banner')),
          findsOneWidget,
        );
        expect(
          find.textContaining('Reusing your saved facial profile (oval)'),
          findsOneWidget,
        );
      },
    );

    testWidgets(
      'GroomingInputScreen requests grooming assessment when Grooming is selected',
      (tester) async {
        await AuthSession.saveSession('test-token');
        LearningService.instance.setFace(const FaceProfile());
        final requested = <String>[];

        await tester.pumpWidget(
          MaterialApp(
            home: GroomingInputScreen(
              fetchFacialProfile: (journey) async {
                requested.add(journey);
                return _facialState(journey: journey);
              },
            ),
          ),
        );
        await tester.pump();
        await tester.pump();

        await tester.tap(find.widgetWithText(GroomingOptionChip, 'Grooming'));
        await tester.pump();
        await tester.pump();

        expect(requested, ['beard', 'grooming']);
        expect(
          find.textContaining('Reusing your saved facial profile (oval)'),
          findsOneWidget,
        );
      },
    );

    testWidgets(
      'GroomingInputScreen hides reuse banner when required face shape is missing',
      (tester) async {
        await AuthSession.saveSession('test-token');
        LearningService.instance.setFace(const FaceProfile());

        await tester.pumpWidget(
          MaterialApp(
            home: GroomingInputScreen(
              fetchFacialProfile: (journey) async => _facialState(
                journey: journey,
                faceShape: null,
                canReuse: false,
                needsScan: true,
              ),
            ),
          ),
        );
        await tester.pump();
        await tester.pump();

        expect(
          find.byKey(const Key('grooming_reused_facial_profile_banner')),
          findsNothing,
        );
        expect(
          find.textContaining('Reusing your saved facial profile'),
          findsNothing,
        );
      },
    );

    testWidgets(
      'GroomingInputScreen reports outdated evidence honestly, never fake reuse',
      (tester) async {
        await AuthSession.saveSession('test-token');
        LearningService.instance.setFace(const FaceProfile());

        await tester.pumpWidget(
          MaterialApp(
            home: GroomingInputScreen(
              fetchFacialProfile: (journey) async => _facialState(
                journey: journey,
                canReuse: false,
                needsScan: true,
              ),
            ),
          ),
        );
        await tester.pump();
        await tester.pump();

        expect(
          find.byKey(const Key('grooming_reused_facial_profile_banner')),
          findsOneWidget,
        );
        expect(find.textContaining('needs a fresh face scan'), findsOneWidget);
        expect(
          find.textContaining('Reusing your saved facial profile'),
          findsNothing,
        );
      },
    );

    testWidgets('GroomingInputScreen preserves a user-confirmed face shape', (
      tester,
    ) async {
      await AuthSession.saveSession('test-token');
      LearningService.instance.setFace(const FaceProfile());

      await tester.pumpWidget(
        MaterialApp(
          home: GroomingInputScreen(
            fetchFacialProfile: (journey) async =>
                _facialState(journey: journey, confirmed: true),
          ),
        ),
      );
      await tester.pump();
      await tester.pump();

      expect(
        find.textContaining('Reusing your saved facial profile (oval)'),
        findsOneWidget,
      );
      expect(find.textContaining('needs a fresh face scan'), findsNothing);
    });
  });
}
