import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/learning_controls_section.dart';
import 'package:fansivibe/features/profile/presentation/privacy_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> _setup() async {
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  AuthSession.resetForTest();
  await AuthSession.saveSession('privacy-test-token');
}

Map<String, dynamic> _profileJson({
  bool learning = true,
  int version = 5,
}) => {
  'displayName': 'Alex Rivera',
  'styleProfile': {
    'faceShape': 'oval',
    'skinTone': 'w02',
    'hairType': 'wavy',
  },
  'preferences': {
    'explicit_style_preferences': {
      'preferredColors': ['sage'],
      'dislikedColors': <String>[],
    },
    'lifestyle': {
      'dailyRoutine': 'mixed',
      'workEnvironment': ['office'],
    },
  },
  'structuredGoals': [
    {
      'goalId': 'g-1',
      'category': 'hair',
      'desiredOutcome': 'Healthier hair',
      'status': 'active',
      'createdAt': '2026-01-01T00:00:00Z',
      'updatedAt': '2026-01-01T00:00:00Z',
    },
  ],
  'learningControls': {
    'enabled': learning,
    'evidenceCutoffAt': null,
  },
  'settings': <String, dynamic>{},
  'flags': <String, dynamic>{},
  'version': version,
};

void main() {
  group('Privacy screen', () {
    testWidgets('saves separate versioned personalization permissions', (tester) async {
      await _setup();
      Map<String, dynamic>? body;
      final repo = UserProfileRepositoryImpl(client: UserProfileClient(
        client: MockClient((request) async {
          final profile = _profileJson();
          if (request.url.path.endsWith('/privacy-controls')) {
            body = jsonDecode(request.body) as Map<String, dynamic>;
            profile['version'] = 6;
            (profile['preferences'] as Map<String, dynamic>)['privacy_controls'] = {
              'persistentPersonalization': body!['persistentPersonalization'],
              'crossTabPersonalization': body!['crossTabPersonalization'],
            };
          }
          return http.Response(jsonEncode(profile), 200);
        }),
      ));
      await tester.pumpWidget(MaterialApp(home: PrivacyScreen(repository: repo)));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Persistent personalization'));
      await tester.tap(find.text('Persistent personalization'));
      await tester.pumpAndSettle();
      expect(body?['expectedVersion'], 5);
      expect(body?['persistentPersonalization'], false);
      expect(body?['crossTabPersonalization'], true);
    });
    testWidgets('shows stored information and enforces learning controls', (
      tester,
    ) async {
      await _setup();
      Map<String, dynamic>? controlBody;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'POST' &&
                request.url.path.endsWith('/learning-controls')) {
              controlBody = jsonDecode(request.body) as Map<String, dynamic>;
              return http.Response(
                jsonEncode(_profileJson(learning: false, version: 6)),
                200,
              );
            }
            return http.Response(
              jsonEncode(_profileJson(learning: controlBody == null)),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: PrivacyScreen(repository: repo),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('What is stored'), findsOneWidget);
      expect(find.text('2 of 4 primary values'), findsOneWidget);
      expect(find.text('1 set'), findsOneWidget);
      expect(find.text('1 saved'), findsOneWidget);
      expect(find.byType(LearningControlsSection), findsOneWidget);

      await tester.ensureVisible(find.text('Behavioral learning'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Behavioral learning'));
      await tester.pumpAndSettle();

      expect(controlBody?['action'], 'disable');
      expect(controlBody?['expectedVersion'], 5);
    });

    testWidgets('copies authenticated server export with declared scope', (tester) async {
      await _setup();
      String? copied;
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(SystemChannels.platform, (call) async {
            if (call.method == 'Clipboard.setData') {
              copied = (call.arguments as Map)['text'] as String?;
            }
            return null;
          });
      addTearDown(
        () => TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(SystemChannels.platform, null),
      );
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async {
              expect(request.headers['Authorization'], 'Bearer privacy-test-token');
              return http.Response(jsonEncode(request.url.path.endsWith('/export')
                  ? {'schemaVersion': 1, 'scope': {'includedFamilies': ['saved_looks']}, 'records': {'saved_looks': [{'id': 'server-look'}]}}
                  : _profileJson()), 200);
            },
          ),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: PrivacyScreen(repository: repo),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Copy personal data export'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Copy personal data export'));
      await tester.pumpAndSettle();

      expect(copied, contains('server-look'));
      expect(copied, contains('includedFamilies'));
      expect(find.text('Personal data export copied as JSON, including its scope.'), findsOneWidget);
    });

    testWidgets('guest sees a sign-in boundary instead of account controls', (
      tester,
    ) async {
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      AuthSession.resetForTest();
      await AuthSession.clearSession();
      LocalStorage.savedLocally = true;

      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: const PrivacyScreen(),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('You are browsing on this device.'), findsOneWidget);
      expect(find.text('Sign in'), findsOneWidget);
      expect(find.byType(LearningControlsSection), findsNothing);
    });
  });
}
