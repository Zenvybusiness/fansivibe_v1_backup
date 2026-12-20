import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/face_intelligence_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> _setup({bool authenticated = false}) async {
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  AuthSession.resetForTest();
  if (authenticated) {
    await AuthSession.saveSession('face-test-token');
  } else {
    await AuthSession.clearSession();
    LocalStorage.savedLocally = true;
  }
}

Widget _wrap(Widget child) =>
    MaterialApp(theme: FansivibeTheme.lightTheme, home: child);

FacialProfileState _facialState({
  String? faceShape = 'square',
  String status = 'estimated',
  String? analysisTimestamp,
}) => FacialProfileState.fromJson({
  'facialProfile': {
    'subjects': {
      'face_shape': {
        'value': faceShape,
        'status': status,
        'source': 'facial-interpretation-v1',
        'confidence': 0.8,
        'evidence_quality': 'moderate',
        if (analysisTimestamp != null) 'analysis_timestamp': analysisTimestamp,
      },
      'face_proportions': {
        'value': {'classification': 'balanced', 'jaw_to_cheek_ratio': 0.81},
        'status': 'estimated',
        'source': 'facial-interpretation-v1',
        'evidence_quality': 'moderate',
      },
      'facial_landmarks': {
        'value': {'image_quality': 'good'},
        'status': 'estimated',
        'source': 'facial-interpretation-v1',
        'evidence_quality': 'moderate',
      },
    },
  },
  'assessment': {
    'journey': 'initial',
    'canReuseFacialProfile': true,
    'needsFacialScan': false,
    'needsJourneyAnalysis': false,
    'journeyCompleted': true,
    'recommendedAction': 'reuse',
  },
});

Map<String, dynamic> _profileJson({
  String faceShape = 'oval',
  int version = 5,
  bool confirmed = true,
}) => {
  'displayName': 'Alex Rivera',
  'styleProfile': {
    'faceShape': faceShape,
    'foreheadHeightCategory': 'medium',
    'jawlineShape': 'angular',
  },
  'attributeEvidence': {
    'faceShape': {
      'value': faceShape,
      'source': 'user',
      'confirmed_by_user': confirmed,
      if (confirmed) 'confirmation_method': 'explicit',
      if (!confirmed) 'entry_method': 'explicit_correction',
      'status': confirmed ? 'confirmed' : 'unknown',
      'observed_at': '2026-12-01T10:00:00Z',
      'confirmed_at': '2026-12-02T10:00:00Z',
    },
  },
  'preferences': <String, dynamic>{},
  'settings': <String, dynamic>{},
  'flags': <String, dynamic>{},
  'version': version,
};

void main() {
  group('Face Intelligence', () {
    testWidgets('guest sees all eight characteristics with honest states', (
      tester,
    ) async {
      await _setup();
      await tester.pumpWidget(_wrap(const FaceIntelligenceScreen()));
      await tester.pumpAndSettle();

      expect(find.text('Face Intelligence'), findsOneWidget);
      for (final id in [
        'face-shape',
        'face-proportions',
        'forehead',
        'jawline',
        'chin',
        'cheekbones',
        'facial-features',
        'assessment-quality',
      ]) {
        expect(
          find.byKey(ValueKey('face-characteristic-$id')),
          findsOneWidget,
          reason: id,
        );
      }
      expect(find.textContaining('On this device only'), findsOneWidget);
      expect(find.text('Not assessed'), findsWidgets);
    });

    testWidgets('authoritative values render with confirmation state', (
      tester,
    ) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => http.Response(jsonEncode(_profileJson()), 200),
          ),
        ),
      );
      await tester.pumpWidget(
        _wrap(
          FaceIntelligenceScreen(
            repository: repo,
            fetchFacialProfile: () async => _facialState(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('oval'), findsWidgets);
      expect(find.text('Confirmed'), findsWidgets);
      expect(find.textContaining('Source: facial-interpretation-v1'), findsWidgets);
      expect(
        find.textContaining('Unknown (freshness unverified)'),
        findsWidgets,
      );
    });

    testWidgets('manual correction uses the attribute action contract', (
      tester,
    ) async {
      await _setup(authenticated: true);
      var corrected = false;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'POST' &&
                request.url.path.endsWith('/attribute-actions')) {
              corrected = true;
              return http.Response(
                jsonEncode(
                  _profileJson(
                    faceShape: 'square',
                    version: 6,
                    confirmed: false,
                  ),
                ),
                200,
              );
            }
            return http.Response(
              jsonEncode(
                _profileJson(
                  faceShape: corrected ? 'square' : 'oval',
                  version: corrected ? 6 : 5,
                  confirmed: !corrected,
                ),
              ),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(
          FaceIntelligenceScreen(
            repository: repo,
            fetchFacialProfile: () async => _facialState(faceShape: null),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Review / correct').first);
      await tester.pumpAndSettle();
      await tester.tap(find.byType(DropdownButtonFormField<String>));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Square').last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Correct'));
      await tester.pumpAndSettle();

      expect(corrected, isTrue);
      expect(
        find.text('Face shape saved.'),
        findsOneWidget,
        reason: tester
            .widgetList<Text>(find.byType(Text))
            .map((t) => t.data)
            .whereType<String>()
            .join(' | '),
      );
      expect(find.text('square'), findsWidgets);
    });

    testWidgets('failed correction reports failure without false success', (
      tester,
    ) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'POST') {
              return http.Response('{}', 500);
            }
            return http.Response(jsonEncode(_profileJson()), 200);
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(
          FaceIntelligenceScreen(
            repository: repo,
            fetchFacialProfile: () async => _facialState(faceShape: null),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Review / correct').first);
      await tester.pumpAndSettle();
      await tester.tap(find.byType(DropdownButtonFormField<String>));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Square').last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Correct'));
      await tester.pumpAndSettle();

      expect(find.text('Face shape saved.'), findsNothing);
      expect(
        find.text('Could not save face shape. Try again.'),
        findsOneWidget,
      );
    });

    testWidgets('insufficient evidence is displayed, never confirmed', (
      tester,
    ) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => http.Response(
              jsonEncode({
                ..._profileJson(faceShape: ''),
                'styleProfile': <String, dynamic>{},
                'attributeEvidence': <String, dynamic>{},
              }),
              200,
            ),
          ),
        ),
      );
      await tester.pumpWidget(
        _wrap(
          FaceIntelligenceScreen(
            repository: repo,
            fetchFacialProfile: () async => _facialState(
              faceShape: null,
              status: 'insufficient_evidence',
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Insufficient evidence'), findsWidgets);
      expect(find.text('Not assessed'), findsWidgets);
    });

    testWidgets('responsive widths and text scales do not overflow', (
      tester,
    ) async {
      await _setup();
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
        tester.platformDispatcher.clearTextScaleFactorTestValue();
      });
      for (final width in [320.0, 360.0, 800.0]) {
        for (final scale in [1.0, 1.3, 1.75, 2.0]) {
          tester.view.physicalSize = Size(width, 4000);
          tester.view.devicePixelRatio = 1.0;
          tester.platformDispatcher.textScaleFactorTestValue = scale;
          await tester.pumpWidget(_wrap(const FaceIntelligenceScreen()));
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 200));
          expect(
            tester.takeException(),
            isNull,
            reason: 'width $width, text scale $scale',
          );
        }
      }
    });
  });
}
