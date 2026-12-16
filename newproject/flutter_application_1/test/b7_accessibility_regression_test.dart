import 'dart:convert';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/body_appearance_dialog.dart';
import 'package:fansivibe/features/profile/presentation/current_appearance_editor.dart';
import 'package:fansivibe/features/profile/presentation/hair_beard_review.dart';
import 'package:fansivibe/features/profile/presentation/learning_controls_section.dart';
import 'package:fansivibe/features/profile/presentation/practical_constraints_editor.dart';
import 'package:fansivibe/features/profile/presentation/preference_suggestions_section.dart';
import 'package:fansivibe/features/profile/presentation/preferences_screen.dart';
import 'package:fansivibe/features/profile/presentation/profile_screen.dart';
import 'package:fansivibe/features/profile/presentation/skin_body_editor.dart';
import 'package:fansivibe/features/profile/presentation/skin_body_review.dart';
import 'package:fansivibe/features/profile/presentation/structured_goals_editor.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

UserProfileRepositoryImpl _makeRepo() {
  return UserProfileRepositoryImpl(
    client: UserProfileClient(
      client: MockClient((request) async {
        return http.Response(
          jsonEncode({
            'displayName': 'Synthetic User A',
            'version': 3,
            'styleProfile': {
              'face_shape': 'oval',
              'hair_type': 'wavy',
              'hair_density': 'medium',
              'beard_present': true,
              'skin_undertone': 'warm',
              'body_type': 'slim',
              'body_shape': 'rectangle',
              'style_type': 'classic',
            },
            'preferences': {
              'preferredOccasions': ['business'],
              'preferredAesthetics': ['minimalist'],
              'dislikedAesthetics': ['streetwear'],
              'preferredColors': ['navy'],
              'excludedColors': ['neon'],
              'maxBudget': 125.5,
              'budgetCurrency': 'USD',
              'dailyStylingMinutes': 15,
              'weeklyMaintenanceMinutes': 60,
              'lifestyle': {
                'dailyRoutine': 'office',
                'regularActivities': ['commuting'],
              },
              'structuredGoals': [
                {
                  'id': 'goal-1',
                  'category': 'wardrobe',
                  'subject': 'Workwear',
                  'outcome': 'Sharper smart casual staples',
                  'priority': 'high',
                  'status': 'active',
                },
              ],
            },
            'attributeEvidence': {
              'face_shape': {
                'value': 'oval',
                'source': 'synthetic-fixture',
                'status': 'estimated',
                'confidence': 0.85,
              },
            },
            'preferenceSuggestions': [
              {
                'field': 'preferredColors',
                'value': 'navy',
                'label': 'Navy',
                'reason': 'Saved 2 navy items',
                'confidence': 0.8,
              },
            ],
            'learningControls': {
              'enabled': true,
              'allowBehavioralLearning': true,
            },
            'budgetCurrencyOptions': {
              'USD': 'US dollar',
              'INR': 'Indian rupee',
            },
          }),
          200,
        );
      }),
    ),
  );
}

void main() {
  Future<void> initEnv(WidgetTester tester, double scale) async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    UserSession.displayName = 'Synthetic User A';
    UserSession.hasSavedWardrobeItem = false;
    LocalStorage.savedLookIds = [];
    LearningService.instance.resetForTest();
    AuthSession.resetForTest();
    await AuthSession.saveSession('b7-test-token');
    tester.view.physicalSize = Size(390 * 2, 844 * 2);
    tester.view.devicePixelRatio = 2.0;
    tester.platformDispatcher.textScaleFactorTestValue = scale;
  }

  void resetEnv(WidgetTester tester) {
    tester.platformDispatcher.clearTextScaleFactorTestValue();
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
    AuthSession.resetForTest();
  }

  for (final scale in [1.75, 2.0]) {
    testWidgets('Full MainShell + ProfileScreen at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      await tester.pumpWidget(
        FansivibeApp(
          router: GoRouter(initialLocation: '/profile', routes: appRoutes),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('ProfileScreen at ${scale}x has no overflow', (tester) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(home: ProfileScreen(userProfileRepository: repo)),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('PreferencesScreen at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(home: PreferencesScreen(userProfileRepository: repo)),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('CurrentAppearanceEditor at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      final profile = (await repo.fetchProfile())!;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: CurrentAppearanceEditor(repository: repo, profile: profile),
          ),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('StructuredGoalsEditor at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: StructuredGoalsEditor(repository: repo)),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('PracticalConstraintsEditor at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: PracticalConstraintsEditor(repository: repo)),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('SkinBodyEditor at ${scale}x has no overflow', (tester) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      final profile = (await repo.fetchProfile())!;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SkinBodyEditor(repository: repo, profile: profile),
          ),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('HairBeardReview dialog at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: HairBeardReviewButton(
              runId: 'run-1',
              observations: {
                'hairType': {
                  'value': 'wavy',
                  'source': 'ollama-vision-v1',
                  'source_run_id': 'run-1',
                  'status': 'estimated',
                  'limitations': ['Image estimate.'],
                },
                'hairDensity': {
                  'value': 'medium',
                  'source': 'ollama-vision-v1',
                  'source_run_id': 'run-1',
                  'status': 'estimated',
                  'limitations': ['Image estimate.'],
                },
                'beardPresent': {
                  'value': true,
                  'source': 'ollama-vision-v1',
                  'source_run_id': 'run-1',
                  'status': 'estimated',
                  'limitations': ['Image estimate.'],
                },
              },
              repository: repo,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.byType(HairBeardReviewButton));
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsOneWidget);
    });

    testWidgets('SkinBodyReview dialog at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SkinBodyReviewButton(
              runId: 'run-2',
              observations: {
                'bodyType': {
                  'value': 'slim',
                  'source': 'ollama-vision-v1',
                  'source_run_id': 'run-2',
                  'status': 'estimated',
                  'limitations': ['Image estimate.'],
                },
                'bodyShape': {
                  'value': 'rectangle',
                  'source': 'ollama-vision-v1',
                  'source_run_id': 'run-2',
                  'status': 'estimated',
                  'limitations': ['Image estimate.'],
                },
              },
              repository: repo,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.byType(SkinBodyReviewButton));
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsOneWidget);
    });

    testWidgets('BodyAppearanceDialog at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: BodyAppearanceDialog(repository: repo)),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('LearningControlsSection at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      final profile = (await repo.fetchProfile())!;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: LearningControlsSection(
                repository: repo,
                profile: profile,
                onProfile: (_) {},
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('PreferenceSuggestionsSection at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      final repo = _makeRepo();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: PreferenceSuggestionsSection(
                repository: repo,
                profileVersion: 3,
                onReviewed: (_) {},
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
    });

    testWidgets('PracticalConstraintsEditor validation & save at ${scale}x', (
      tester,
    ) async {
      await initEnv(tester, scale);
      addTearDown(() => resetEnv(tester));
      var patchCalls = 0;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            final isPatch = request.method == 'PATCH';
            if (isPatch) patchCalls++;
            return http.Response(
              jsonEncode({
                'displayName': 'Synthetic User A',
                'version': isPatch ? 4 : 3,
                'styleProfile': <String, dynamic>{},
                'preferences': isPatch
                    ? {
                        'minBudget': 50.0,
                        'maxBudget': 100.0,
                        'budgetCurrency': 'USD',
                      }
                    : <String, dynamic>{},
                'budgetCurrencyOptions': {'USD': 'US dollar'},
              }),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: PracticalConstraintsEditor(repository: repo)),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Unknown currency'));
      await tester.tap(find.text('Unknown currency'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('USD · US dollar').last);
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.byKey(const ValueKey('minBudget')));
      await tester.enterText(find.byKey(const ValueKey('minBudget')), '200');
      await tester.ensureVisible(find.byKey(const ValueKey('maxBudget')));
      await tester.enterText(find.byKey(const ValueKey('maxBudget')), '100');
      await tester.tap(find.text('Save constraints'));
      await tester.pumpAndSettle();

      expect(patchCalls, 0);
      await tester.ensureVisible(
        find.text('Minimum budget must be at most the maximum budget.'),
      );
      expect(
        find.text('Minimum budget must be at most the maximum budget.'),
        findsOneWidget,
      );

      await tester.ensureVisible(find.byKey(const ValueKey('minBudget')));
      await tester.enterText(find.byKey(const ValueKey('minBudget')), '50');
      await tester.tap(find.text('Save constraints'));
      await tester.pumpAndSettle();

      expect(patchCalls, 1);
      await tester.ensureVisible(find.text('Practical constraints saved.'));
      expect(find.text('Practical constraints saved.'), findsOneWidget);
    });
  }
}
