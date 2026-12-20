import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_engine.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_details_screen.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_routine_screen.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_focus_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeProfileRepo extends UserProfileRepositoryImpl {
  _FakeProfileRepo({this.initialProfile, this.failSettings = false});

  UserProfile? initialProfile;
  bool failSettings;
  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> settingsPatches = [];

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    return initialProfile;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(Map<String, dynamic>.from(patch));
    return initialProfile;
  }

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    settingsPatches.add(Map<String, dynamic>.from(settingsPatch));
    if (failSettings) return null;
    final nextVersion = (initialProfile?.version ?? 1) + 1;
    final mergedSettings =
        Map<String, dynamic>.from(initialProfile?.settings ?? const {})..addAll(
          Map<String, dynamic>.from(settingsPatch)..remove('expectedVersion'),
        );
    initialProfile =
        (initialProfile ??
                UserProfile(
                  displayName: 'Test',
                  styleProfile: const UserStyleProfile(),
                  version: 1,
                ))
            .copyWith(settings: mergedSettings, version: nextVersion);
    return initialProfile;
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('test-token');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  group('GroomingAdvisorEngine', () {
    test('omits monthly steps when quick skin-care only', () {
      final res = GroomingAdvisorEngine.generate(
        focusAreas: const {GroomingFocusArea.skinCare},
        skinType: SkinTypeOption.normal,
        skinConcerns: const {},
        existingProducts: 'Gentle cleanser',
        sensitivities: const {ProductSensitivityOption.noneKnown},
        currentRoutine: CurrentRoutineLevel.basic,
        availableTime: GroomingTimeBudget.quick,
        budgetTier: GroomingBudgetTier.essential,
        preferencesNote: '',
      );
      expect(res.dailySteps, isNotEmpty);
      expect(res.hasMonthlySteps, isFalse);
      expect(res.safetyDisclaimer, contains('does not diagnose'));
    });

    test(
      'includes monthly steps when appropriate and surfaces missing info',
      () {
        final res = GroomingAdvisorEngine.generate(
          focusAreas: const {
            GroomingFocusArea.skinCare,
            GroomingFocusArea.beardCare,
            GroomingFocusArea.generalHygiene,
          },
          skinType: SkinTypeOption.notSure,
          skinConcerns: const {SkinConcernOption.ingrownHairs},
          existingProducts: '',
          sensitivities: const {},
          currentRoutine: CurrentRoutineLevel.none,
          availableTime: GroomingTimeBudget.balanced,
          budgetTier: GroomingBudgetTier.midRange,
          preferencesNote: '',
        );
        expect(res.dailySteps.length, greaterThanOrEqualTo(4));
        expect(res.weeklySteps, isNotEmpty);
        expect(res.hasMonthlySteps, isTrue);
        expect(res.unknownInfo.length, 3);
        expect(res.limitationNote, isNotNull);
      },
    );
  });

  group('GroomingAdvisorController profile & persistence', () {
    test('hydrates groomingAdvisor without overwriting beardAdvisor', () async {
      final repo = _FakeProfileRepo(
        initialProfile: UserProfile(
          displayName: 'Sam',
          styleProfile: const UserStyleProfile(),
          settings: const {
            'beardAdvisor': {'beardGoal': 'grow_beard'},
            'groomingAdvisor': {
              'focusAreas': ['skin_care', 'hair_care'],
              'skinType': 'combination',
              'availableTime': 'balanced',
            },
          },
          version: 4,
        ),
      );
      final controller = GroomingAdvisorController(profileRepository: repo);
      await controller.loadExistingProfileIfNeeded();

      expect(
        controller.focusAreas,
        equals({GroomingFocusArea.skinCare, GroomingFocusArea.hairCare}),
      );
      expect(controller.skinType, SkinTypeOption.combination);
      expect(controller.availableTime, GroomingTimeBudget.balanced);

      await controller.generateRoutine();
      expect(repo.stylePatches, isEmpty);
      expect(repo.settingsPatches.last.containsKey('groomingAdvisor'), isTrue);
      expect(repo.settingsPatches.last.containsKey('beardAdvisor'), isFalse);
      expect(
        repo.initialProfile!.settings['beardAdvisor'],
        equals({'beardGoal': 'grow_beard'}),
      );
      expect(controller.profileSyncStatus, GroomingProfileSyncStatus.synced);
      controller.dispose();
    });

    test(
      'handles remember=false, guest mode, failure, and account switch',
      () async {
        final repo = _FakeProfileRepo(
          initialProfile: UserProfile(
            displayName: 'Sam',
            styleProfile: const UserStyleProfile(),
            version: 1,
          ),
          failSettings: true,
        );
        final controller = GroomingAdvisorController(profileRepository: repo);
        controller.setRememberDetails(false);
        await controller.generateRoutine();
        expect(repo.settingsPatches, isEmpty);

        controller.setRememberDetails(true);
        await controller.generateRoutine();
        expect(controller.profileSyncStatus, GroomingProfileSyncStatus.failed);

        await AuthSession.clearSession();
        LocalStorage.savedLocally = true;
        await controller.generateRoutine();
        expect(
          controller.profileSyncStatus,
          GroomingProfileSyncStatus.sessionOnly,
        );

        LocalStorage.savedLocally = false;
        controller.selectSkinType(SkinTypeOption.oily);
        await AuthSession.saveSession('token-2');
        expect(controller.skinType, isNull);
        expect(controller.result, isNull);
        controller.dispose();
      },
    );

    test('saves routine with advisorKind=grooming and handles retry', () async {
      var calls = 0;
      final savedClient = SavedLooksClient(
        client: MockClient((request) async {
          calls++;
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['sourceContext'], 'grooming');
          expect(body['lookId'], isNull);
          expect(body['snapshot']['advisorKind'], 'grooming');
          if (calls == 1) return http.Response('error', 500);
          return http.Response('{"id":"g1"}', 201);
        }),
      );
      final controller = GroomingAdvisorController(
        profileRepository: _FakeProfileRepo(),
        savedLooksClient: savedClient,
      );
      await controller.generateRoutine();
      expect(await controller.saveCurrentRoutine(), isFalse);
      expect(controller.routineSaved, isFalse);
      expect(await controller.saveCurrentRoutine(), isTrue);
      expect(controller.routineSaved, isTrue);
      controller.dispose();
    });
  });

  group('SavedLooks reopening & responsive dark mode', () {
    testWidgets(
      'reopens saved beard look and saved grooming routine independently',
      (tester) async {
        final beardSaved = SavedLookItem(
          id: 'b-1',
          title: 'Short Boxed Beard',
          sourceContext: 'grooming',
          createdAt: DateTime(2026, 12, 19),
          snapshot: const {
            'advisorKind': 'beard',
            'description': 'Structured 6–8 mm beard',
            'reasons': ['Matches your well-groomed preference.'],
            'beardAdvisorSnapshot': {
              'overallAppearance': 'Balanced jawline framing.',
              'tradeOffs': ['Needs edging twice weekly.'],
              'refinement': {'length': 'Short (5–9 mm)'},
              'barberGuide': {
                'practicalInstructions': ['Target style: Short Boxed Beard.'],
                'whatToPreserve': ['Keep moustache'],
                'whatToChange': ['Taper sideburns'],
                'maintenanceSchedule': ['Trim every 4–5 days.'],
                'confirmWithBarber': ['Confirm guard size.'],
              },
            },
          },
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: beardSaved),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.text('BEARD LOOK'), findsOneWidget);
        expect(find.text('Barber Instructions'), findsOneWidget);

        final groomingSaved = SavedLookItem(
          id: 'g-1',
          title: 'Skin care Routine',
          sourceContext: 'grooming',
          createdAt: DateTime(2026, 12, 19),
          snapshot: const {
            'advisorKind': 'grooming',
            'description': 'Personalized skin care routine.',
            'groomingAdvisorSnapshot': {
              'dailySteps': [
                {
                  'title': 'Gentle facial cleanse',
                  'instructions': 'Wash with lukewarm water.',
                  'frequency': 'Daily',
                  'productCategory': 'Hydrating cleanser',
                },
              ],
              'safetyDisclaimer': 'General grooming guidance only.',
            },
          },
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: groomingSaved),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.text('GROOMING ROUTINE'), findsOneWidget);
        expect(find.text('Gentle facial cleanse'), findsOneWidget);
      },
    );

    testWidgets(
      'renders Grooming Advisor cleanly at 320px, 165% scale, dark mode',
      (tester) async {
        tester.view.physicalSize = const Size(320, 640);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);

        final controller = GroomingAdvisorController(
          profileRepository: _FakeProfileRepo(),
        );
        controller.selectSkinType(SkinTypeOption.sensitive);
        controller.selectAvailableTime(GroomingTimeBudget.thorough);
        await controller.generateRoutine();

        for (final screen in [
          GroomingFocusScreen(controller: controller),
          GroomingAdvisorDetailsScreen(controller: controller),
          GroomingAdvisorRoutineScreen(controller: controller),
        ]) {
          await tester.pumpWidget(
            MediaQuery(
              data: const MediaQueryData(
                size: Size(320, 640),
                textScaler: TextScaler.linear(1.65),
              ),
              child: MaterialApp(theme: FansivibeTheme.darkTheme, home: screen),
            ),
          );
          await tester.pumpAndSettle();
          expect(
            tester.takeException(),
            isNull,
            reason: 'Overflow on ${screen.runtimeType}',
          );
        }
        controller.dispose();
      },
    );
  });
}
