import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_engine.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_barber_guide_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_details_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_direction_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_goal_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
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
    final nextVersion = (initialProfile?.version ?? 1) + 1;
    initialProfile =
        (initialProfile ??
                UserProfile(
                  displayName: 'Test',
                  styleProfile: const UserStyleProfile(),
                  version: 1,
                ))
            .copyWith(version: nextVersion);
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

  group('BeardAdvisorEngine', () {
    test('enforces clean-shaven goal exclusion', () {
      final res = BeardAdvisorEngine.recommend(
        goal: BeardGoal.cleanShaven,
        currentLength: BeardCurrentLength.stubble,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.downward,
        currentHabits: '',
        appearanceStyle: BeardAppearanceStyle.minimal,
        maintenanceTime: BeardMaintenanceTime.minimal,
        constraints: const {},
        customNotes: '',
      );
      expect(res.hasEligibleRecommendation, isTrue);
      expect(res.currentDirection!.entry.isCleanShaven, isTrue);
      expect(res.alternatives, isEmpty);
    });

    test('enforces hard exclusions and negated notes', () {
      final res = BeardAdvisorEngine.recommend(
        goal: BeardGoal.growBeard,
        currentLength: BeardCurrentLength.short,
        coverage: BeardCoverageOption.cheeksLessDense,
        growthDirection: BeardGrowthDirectionOption.notSure,
        currentHabits: '',
        appearanceStyle: BeardAppearanceStyle.natural,
        maintenanceTime: BeardMaintenanceTime.minimal,
        constraints: const {
          BeardConstraintOptions.avoidSharpLines,
          BeardConstraintOptions.avoidHeavyBulk,
          BeardConstraintOptions.keepMoustache,
        },
        customNotes: 'no goatee please',
      );
      expect(res.hasEligibleRecommendation, isTrue);
      final name = res.currentDirection!.entry.name.toLowerCase();
      expect(name, isNot(contains('goatee')));
      expect(res.currentDirection!.entry.requiresFullCheeks, isFalse);
      expect(res.currentDirection!.entry.requiresSharpLines, isFalse);
      expect(res.currentDirection!.entry.isHeavyBulk, isFalse);
      expect(res.unknownInfo, isNotEmpty);
    });

    test('returns no eligible recommendation when all styles excluded', () {
      final res = BeardAdvisorEngine.recommend(
        goal: BeardGoal.cleanShaven,
        currentLength: BeardCurrentLength.stubble,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.downward,
        currentHabits: '',
        appearanceStyle: BeardAppearanceStyle.minimal,
        maintenanceTime: BeardMaintenanceTime.minimal,
        constraints: const {BeardConstraintOptions.avoidDailyRazor},
        customNotes: '',
      );
      expect(res.hasEligibleRecommendation, isFalse);
      expect(res.currentDirection, isNull);
      expect(res.limitationNote, isNotNull);
    });

    test('detects refinement conflict and allows relaxation', () {
      final res = BeardAdvisorEngine.recommend(
        goal: BeardGoal.maintainCurrent,
        currentLength: BeardCurrentLength.short,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.downward,
        currentHabits: '',
        appearanceStyle: BeardAppearanceStyle.natural,
        maintenanceTime: BeardMaintenanceTime.moderate,
        constraints: const {BeardConstraintOptions.keepNaturalCheekLine},
        customNotes: '',
      );
      final current = res.currentDirection!;
      final conflict = BeardAdvisorEngine.detectConflict(
        requested: current.refinement.copyWith(
          cheekLine: BeardCheekLine.defined,
        ),
        constraints: const {BeardConstraintOptions.keepNaturalCheekLine},
      );
      expect(conflict, isNotNull);
    });
  });

  group('BeardAdvisorController profile & persistence', () {
    test('hydrates beard profile without touching groomingAdvisor', () async {
      final repo = _FakeProfileRepo(
        initialProfile: UserProfile(
          displayName: 'Alex',
          styleProfile: UserStyleProfile.fromJson(const {
            'beardPresent': true,
            'beardLengthCategory': 'short',
            'beardCoveragePattern': 'even',
          }),
          settings: const {
            'beardAdvisor': {
              'beardGoal': 'reshape_style',
              'appearanceStyle': 'sharp',
              'maintenanceTime': 'moderate',
            },
            'groomingAdvisor': {'skinType': 'sensitive'},
          },
          version: 3,
        ),
      );
      final controller = BeardAdvisorController(profileRepository: repo);
      await controller.loadExistingProfileIfNeeded();

      expect(controller.currentLength, BeardCurrentLength.short);
      expect(controller.coverage, BeardCoverageOption.even);
      expect(controller.goal, BeardGoal.reshapeStyle);
      expect(controller.appearanceStyle, BeardAppearanceStyle.sharp);
      expect(controller.knownFromProfile, containsAll(['length', 'coverage']));

      await controller.generateRecommendation();
      expect(repo.settingsPatches, isNotEmpty);
      expect(repo.settingsPatches.last.containsKey('beardAdvisor'), isTrue);
      expect(repo.settingsPatches.last.containsKey('groomingAdvisor'), isFalse);
      expect(
        repo.initialProfile!.settings['groomingAdvisor'],
        equals({'skinType': 'sensitive'}),
      );
      expect(controller.profileSyncStatus, BeardProfileSyncStatus.synced);
      controller.dispose();
    });

    test('reports partial persistence honestly when settings fail', () async {
      final repo = _FakeProfileRepo(
        initialProfile: UserProfile(
          displayName: 'Alex',
          styleProfile: const UserStyleProfile(),
          version: 2,
        ),
        failSettings: true,
      );
      final controller = BeardAdvisorController(profileRepository: repo);
      controller.selectCurrentLength(BeardCurrentLength.stubble);
      controller.selectAppearanceStyle(BeardAppearanceStyle.natural);
      controller.selectMaintenanceTime(BeardMaintenanceTime.minimal);

      await controller.generateRecommendation();
      expect(controller.profileSyncStatus, BeardProfileSyncStatus.partial);
      expect(controller.profileSyncMessage, contains('Some beard details'));
      controller.dispose();
    });

    test(
      'respects rememberDetails=false, guest mode, and account switch',
      () async {
        final repo = _FakeProfileRepo(
          initialProfile: UserProfile(
            displayName: 'Alex',
            styleProfile: const UserStyleProfile(),
            version: 1,
          ),
        );
        final controller = BeardAdvisorController(profileRepository: repo);
        controller.setRememberDetails(false);
        controller.selectCurrentLength(BeardCurrentLength.short);
        await controller.generateRecommendation();
        expect(repo.stylePatches, isEmpty);
        expect(repo.settingsPatches, isEmpty);

        // Guest mode
        await AuthSession.clearSession();
        LocalStorage.savedLocally = true;
        controller.setRememberDetails(true);
        await controller.generateRecommendation();
        expect(
          controller.profileSyncStatus,
          BeardProfileSyncStatus.sessionOnly,
        );

        // Account switch clears private state
        LocalStorage.savedLocally = false;
        await AuthSession.saveSession('token-2');
        expect(controller.currentLength, isNull);
        expect(controller.result, isNull);
        controller.dispose();
      },
    );

    test(
      'saves beard look with advisorKind=beard and handles failure',
      () async {
        var callCount = 0;
        final savedClient = SavedLooksClient(
          client: MockClient((request) async {
            callCount++;
            final body = jsonDecode(request.body) as Map<String, dynamic>;
            expect(body['sourceContext'], 'grooming');
            expect(body['lookId'], isNull);
            expect(body['snapshot']['advisorKind'], 'beard');
            if (callCount == 1) {
              return http.Response('{"detail":"fail"}', 500);
            }
            return http.Response('{"id":"1"}', 201);
          }),
        );

        final controller = BeardAdvisorController(
          profileRepository: _FakeProfileRepo(),
          savedLooksClient: savedClient,
        );
        controller.selectCurrentLength(BeardCurrentLength.short);
        controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
        controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
        await controller.generateRecommendation();

        final first = await controller.saveCurrentDirection();
        expect(first, isFalse);
        expect(controller.directionSaved, isFalse);

        final second = await controller.saveCurrentDirection(
          fromBarberGuide: true,
        );
        expect(second, isTrue);
        expect(controller.barberGuideSaved, isTrue);
        controller.dispose();
      },
    );
  });

  group('Beard Advisor responsive & dark mode widgets', () {
    testWidgets('renders cleanly at 320px width, 165% text scale, dark mode', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);

      final controller = BeardAdvisorController(
        profileRepository: _FakeProfileRepo(),
      );
      controller.selectCurrentLength(BeardCurrentLength.short);
      controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
      controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
      await controller.generateRecommendation();

      for (final screen in [
        BeardGoalScreen(controller: controller),
        BeardDetailsScreen(controller: controller),
        BeardDirectionScreen(controller: controller),
        BeardBarberGuideScreen(controller: controller),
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
    });
  });
}
