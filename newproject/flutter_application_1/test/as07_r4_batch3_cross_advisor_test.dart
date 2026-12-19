import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_engine.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/advisor_context/grooming_sensitivity_context.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeProfileRepo extends UserProfileRepositoryImpl {
  _FakeProfileRepo({this.profile});

  UserProfile? profile;
  UserProfile? cached;
  int fetchCalls = 0;
  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> settingsPatches = [];

  @override
  UserProfile? get cachedProfile => cached;

  @override
  void clearCache() {
    cached = null;
  }

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    fetchCalls++;
    if (profile != null && !profile!.isLocalFallback) {
      cached = profile;
    }
    return profile;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(Map<String, dynamic>.from(patch));
    final current = profile ?? cached;
    if (current == null) return null;
    final mergedStyle = Map<String, dynamic>.from(
      current.styleProfile.toJson(),
    );
    for (final entry in patch.entries) {
      if (entry.key != 'expectedVersion') {
        mergedStyle[entry.key] = entry.value;
      }
    }
    final next = current.copyWith(
      styleProfile: UserStyleProfile.fromJson(mergedStyle),
      version: current.version + 1,
    );
    profile = next;
    cached = next;
    return next;
  }

  @override
  Future<UserProfile?> updateSettings(Map<String, dynamic> patch) async {
    settingsPatches.add(Map<String, dynamic>.from(patch));
    final current = profile ?? cached;
    if (current == null) return null;
    final mergedSettings = Map<String, dynamic>.from(current.settings);
    for (final entry in patch.entries) {
      if (entry.key != 'expectedVersion') {
        mergedSettings[entry.key] = entry.value;
      }
    }
    final next = current.copyWith(
      settings: mergedSettings,
      version: current.version + 1,
    );
    profile = next;
    cached = next;
    return next;
  }
}

UserProfile _richProfile({
  String hairType = 'curly',
  String hairLengthCategory = 'medium',
  List<String> hairPreferences = const ['Keep length on top'],
  String hairStylingEffort = 'minimal',
  bool beardPresent = true,
  String beardLengthCategory = 'short',
  List<String> beardConstraints = const [
    BeardConstraintOptions.sensitiveNeckSkin,
    BeardConstraintOptions.avoidDailyRazor,
    BeardConstraintOptions.keepNaturalCheekLine,
  ],
  String beardGoal = 'maintain_current',
  List<String> groomingSensitivities = const [
    'fragrance_free',
    'alcohol_free',
    'gentle_only',
  ],
  String groomingAvailableTime = 'quick',
  String maintenancePreference = 'high',
  Map<String, dynamic> extraSettings = const {
    'themeMode': 'dark',
    'notificationsEnabled': true,
  },
}) {
  return UserProfile(
    displayName: 'Jordan',
    styleProfile: UserStyleProfile.fromJson({
      'hairType': hairType,
      'hairLengthCategory': hairLengthCategory,
      'beardPresent': beardPresent,
      'beardLengthCategory': beardLengthCategory,
    }),
    preferences: {'maintenancePreference': maintenancePreference},
    settings: {
      ...extraSettings,
      'hairPreferences': hairPreferences,
      'hairstyleAdvisor': {'hairStylingEffort': hairStylingEffort},
      'beardAdvisor': {'beardGoal': beardGoal, 'constraints': beardConstraints},
      'groomingAdvisor': {
        'sensitivities': groomingSensitivities,
        'availableTime': groomingAvailableTime,
      },
    },
    version: 3,
    hasServerVersion: true,
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('token-user-a');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  group('1. Grooming Advisor cross-feature reuse', () {
    test('1. Existing hair type is reused when hairCare is active', () async {
      final repo = _FakeProfileRepo(profile: _richProfile(hairType: 'curly'));
      final controller = GroomingAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.toggleFocusArea(GroomingFocusArea.hairCare);
      final result = await controller.generateRoutine();

      expect(
        result.knownInfo,
        contains(
          predicate<String>(
            (s) => s.contains('Hair type: Curly (from profile)'),
          ),
        ),
      );
      final hairStep = result.dailySteps.firstWhere(
        (s) => s.id == 'hair_daily_style',
      );
      expect(hairStep.instructions.toLowerCase(), contains('curly'));
    });

    test('2. Existing hair length is reused', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(hairLengthCategory: 'long'),
      );
      final controller = GroomingAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.toggleFocusArea(GroomingFocusArea.hairCare);
      final result = await controller.generateRoutine();

      expect(
        result.knownInfo,
        contains(
          predicate<String>(
            (s) => s.contains('Hair length: Long (from profile)'),
          ),
        ),
      );
      final weeklyHair = result.weeklySteps.firstWhere(
        (s) => s.id == 'hair_weekly_condition',
      );
      expect(weeklyHair.usageGuidance.toLowerCase(), contains('long'));
    });

    test('3. Existing hair preferences are reused', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(
          hairPreferences: ['Keep length on top', 'Avoid daily styling'],
          groomingAvailableTime: 'balanced',
        ),
      );
      final controller = GroomingAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.toggleFocusArea(GroomingFocusArea.hairCare);
      final result = await controller.generateRoutine();

      expect(
        result.knownInfo,
        contains(
          predicate<String>(
            (s) =>
                s.contains('Hair preferences:') &&
                s.contains('Keep length on top') &&
                s.contains('(from profile)'),
          ),
        ),
      );
      final monthlyTrim = result.monthlySteps.firstWhere(
        (s) => s.id == 'monthly_trim_check',
      );
      expect(monthlyTrim.instructions.toLowerCase(), contains('top length'));
    });

    test(
      '4. Existing beard presence and length are reused when beardCare is active',
      () async {
        final repo = _FakeProfileRepo(
          profile: _richProfile(
            beardPresent: true,
            beardLengthCategory: 'stubble',
          ),
        );
        final controller = GroomingAdvisorController(profileRepository: repo);
        addTearDown(controller.dispose);

        await controller.loadExistingProfileIfNeeded();
        controller.toggleFocusArea(GroomingFocusArea.beardCare);
        final result = await controller.generateRoutine();

        expect(
          result.knownInfo,
          contains(
            predicate<String>(
              (s) => s.contains('Beard: Stubble (from profile)'),
            ),
          ),
        );
        final beardDaily = result.dailySteps.firstWhere(
          (s) => s.id == 'beard_daily_condition',
        );
        expect(beardDaily.instructions.toLowerCase(), contains('stubble'));
      },
    );

    test(
      '5. beardPresent == false does not generate existing-beard maintenance steps',
      () async {
        final repo = _FakeProfileRepo(
          profile: _richProfile(beardPresent: false, beardLengthCategory: ''),
        );
        final controller = GroomingAdvisorController(profileRepository: repo);
        addTearDown(controller.dispose);

        await controller.loadExistingProfileIfNeeded();
        controller.toggleFocusArea(GroomingFocusArea.beardCare);
        final result = await controller.generateRoutine();

        expect(
          result.dailySteps.any((s) => s.id == 'beard_daily_condition'),
          isFalse,
        );
        expect(
          result.weeklySteps.any((s) => s.id == 'beard_weekly_wash'),
          isFalse,
        );
        expect(
          result.knownInfo,
          contains(
            predicate<String>(
              (s) => s.contains('Clean-shaven') && s.contains('(from profile)'),
            ),
          ),
        );
      },
    );

    test('6. Beard constraints are respected', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(
          beardPresent: true,
          beardLengthCategory: 'short',
          beardConstraints: const [
            BeardConstraintOptions.sensitiveNeckSkin,
            BeardConstraintOptions.avoidDailyRazor,
            BeardConstraintOptions.keepNaturalCheekLine,
          ],
        ),
      );
      final controller = GroomingAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.toggleFocusArea(GroomingFocusArea.beardCare);
      final result = await controller.generateRoutine();

      expect(
        result.knownInfo,
        contains(
          predicate<String>(
            (s) =>
                s.contains('Beard constraints:') &&
                s.contains('Sensitive neck skin') &&
                s.contains('(from profile)'),
          ),
        ),
      );
      final beardDaily = result.dailySteps.firstWhere(
        (s) => s.id == 'beard_daily_condition',
      );
      expect(
        beardDaily.cautionNote?.toLowerCase(),
        contains('sensitive neck skin'),
      );
      final beardWash = result.weeklySteps.firstWhere(
        (s) => s.id == 'beard_weekly_wash',
      );
      expect(
        beardWash.instructions.toLowerCase(),
        contains('natural cheek line'),
      );
      expect(beardWash.instructions.toLowerCase(), contains('trimmer'));
    });

    test('7. Inactive focus areas do not consume irrelevant context', () async {
      final repo = _FakeProfileRepo(profile: _richProfile());
      final controller = GroomingAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      // Default focus is skinCare only (neither hairCare nor beardCare active).
      final result = await controller.generateRoutine();

      expect(result.knownInfo.any((s) => s.contains('Hair type:')), isFalse);
      expect(result.knownInfo.any((s) => s.contains('Hair length:')), isFalse);
      expect(
        result.knownInfo.any((s) => s.contains('Hair preferences:')),
        isFalse,
      );
      expect(result.knownInfo.any((s) => s.contains('Beard')), isFalse);
    });

    test('8. Empty/new profile preserves existing behavior', () async {
      final repo = _FakeProfileRepo(
        profile: const UserProfile(
          displayName: 'New User',
          styleProfile: UserStyleProfile(),
          version: 1,
          hasServerVersion: true,
        ),
      );
      final controller = GroomingAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.toggleFocusArea(GroomingFocusArea.hairCare);
      controller.toggleFocusArea(GroomingFocusArea.beardCare);
      final result = await controller.generateRoutine();

      expect(controller.profileContext, isNull);
      expect(
        result.dailySteps.any((s) => s.id == 'beard_daily_condition'),
        isTrue,
      );
      expect(result.dailySteps.any((s) => s.id == 'hair_daily_style'), isTrue);
      expect(result.knownInfo.any((s) => s.contains('Hair type:')), isFalse);
      expect(result.knownInfo.any((s) => s.contains('Beard:')), isFalse);
    });
  });

  group('2. Beard Advisor Grooming sensitivity reuse', () {
    test('9. Grooming fragranceFree sensitivity is surfaced', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(groomingSensitivities: ['fragrance_free']),
      );
      final controller = BeardAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.selectCurrentLength(BeardCurrentLength.short);
      controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
      controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
      final result = await controller.generateRecommendation();

      expect(
        result.knownInfo,
        contains(
          predicate<String>(
            (s) => s.contains('from profile') && s.contains('Fragrance-free'),
          ),
        ),
      );
      expect(
        result.currentDirection!.maintenanceRequirements,
        contains(
          predicate<String>((s) => s.toLowerCase().contains('fragrance-free')),
        ),
      );
    });

    test('10. Grooming alcoholFree sensitivity is surfaced', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(groomingSensitivities: ['alcohol_free']),
      );
      final controller = BeardAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.selectCurrentLength(BeardCurrentLength.short);
      controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
      controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
      final result = await controller.generateRecommendation();

      expect(
        result.knownInfo,
        contains(predicate<String>((s) => s.contains('Alcohol-free'))),
      );
      expect(
        result.currentDirection!.maintenanceRequirements,
        contains(predicate<String>((s) => s.toLowerCase().contains('alcohol'))),
      );
    });

    test(
      '11. Grooming gentleOnly is respected without hard-excluding styles',
      () async {
        final repo = _FakeProfileRepo(
          profile: _richProfile(
            beardConstraints: const [],
            groomingSensitivities: ['gentle_only'],
            groomingAvailableTime: 'balanced',
          ),
        );
        final controller = BeardAdvisorController(profileRepository: repo);
        addTearDown(controller.dispose);

        await controller.loadExistingProfileIfNeeded();
        controller.selectGoal(BeardGoal.cleanShaven);
        controller.selectCurrentLength(BeardCurrentLength.cleanShaven);
        controller.selectAppearanceStyle(BeardAppearanceStyle.minimal);
        controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
        final result = await controller.generateRecommendation();

        // Valid clean-shaven style is NOT hard-excluded by gentleOnly.
        expect(result.hasEligibleRecommendation, isTrue);
        expect(result.currentDirection!.entry.id, 'beard-clean-shaven');
        expect(
          result.currentDirection!.maintenanceRequirements,
          contains(
            predicate<String>((s) => s.toLowerCase().contains('gentle')),
          ),
        );
      },
    );

    test(
      '12. Grooming lowMaintenance influences compatible guidance',
      () async {
        final result = BeardAdvisorEngine.recommend(
          goal: BeardGoal.growBeard,
          currentLength: BeardCurrentLength.stubble,
          coverage: BeardCoverageOption.even,
          growthDirection: BeardGrowthDirectionOption.downward,
          currentHabits: '',
          appearanceStyle: BeardAppearanceStyle.natural,
          maintenanceTime: null,
          constraints: const {},
          customNotes: '',
          groomingSensitivities: const GroomingSensitivityContext(
            lowMaintenance: true,
          ),
        );

        expect(result.hasEligibleRecommendation, isTrue);
        expect(result.currentDirection!.entry.maintenanceEffort, 'low');
        expect(
          result.currentDirection!.whySuitable,
          contains(
            predicate<String>(
              (s) => s.toLowerCase().contains('low-maintenance'),
            ),
          ),
        );
      },
    );

    test('13. Local override does not overwrite Grooming settings', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(groomingSensitivities: ['fragrance_free']),
      );
      final controller = BeardAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.setLocalSensitivityOverride(
        const GroomingSensitivityContext(alcoholFree: true),
      );
      controller.selectCurrentLength(BeardCurrentLength.short);
      controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
      controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
      final result = await controller.generateRecommendation();

      expect(
        result.knownInfo,
        contains(
          predicate<String>(
            (s) => s.contains('local override') && s.contains('Alcohol-free'),
          ),
        ),
      );
      // Grooming settings in profile remain untouched.
      expect(
        repo.profile!.settings['groomingAdvisor']['sensitivities'],
        equals(['fragrance_free']),
      );
      expect(
        repo.settingsPatches.any((p) => p.containsKey('groomingAdvisor')),
        isFalse,
      );
    });

    test(
      '14. Existing beard recommendation tests remain valid without context',
      () {
        final result = BeardAdvisorEngine.recommend(
          goal: BeardGoal.maintainCurrent,
          currentLength: BeardCurrentLength.short,
          coverage: BeardCoverageOption.even,
          growthDirection: BeardGrowthDirectionOption.downward,
          currentHabits: 'Wash daily',
          appearanceStyle: BeardAppearanceStyle.wellGroomed,
          maintenanceTime: BeardMaintenanceTime.moderate,
          constraints: const {BeardConstraintOptions.avoidSharpLines},
          customNotes: '',
        );

        expect(result.hasEligibleRecommendation, isTrue);
        expect(result.currentDirection!.entry.requiresSharpLines, isFalse);
        expect(
          result.knownInfo.any((s) => s.contains('Grooming preferences')),
          isFalse,
        );
      },
    );
  });

  group('3. Hairstyle Advisor Grooming sensitivity reuse', () {
    test(
      '15. Grooming sensitivities are surfaced as non-medical cautions',
      () async {
        final repo = _FakeProfileRepo(
          profile: _richProfile(
            groomingSensitivities: [
              'fragrance_free',
              'alcohol_free',
              'gentle_only',
            ],
            groomingAvailableTime: 'quick',
          ),
        );
        final controller = HairstyleAdvisorController(profileRepository: repo);
        addTearDown(controller.dispose);

        await controller.loadExistingProfileIfNeeded();
        final result = await controller.generateDirection();
        final guide = controller.buildBarberGuide();

        expect(
          result.knownInfo,
          contains(
            predicate<String>(
              (s) =>
                  s.contains('from profile') &&
                  s.contains('Fragrance-free') &&
                  s.contains('Alcohol-free') &&
                  s.contains('Gentle formulas only'),
            ),
          ),
        );
        expect(
          result.currentDirection!.tradeOffs,
          contains(
            predicate<String>(
              (s) => s.toLowerCase().contains('fragrance-free'),
            ),
          ),
        );
        expect(
          result.currentDirection!.tradeOffs,
          contains(
            predicate<String>((s) => s.toLowerCase().contains('alcohol-heavy')),
          ),
        );
        expect(guide!.stylingRoutine.toLowerCase(), contains('fragrance-free'));
      },
    );

    test('16. Local override does not overwrite Grooming settings', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(groomingSensitivities: ['fragrance_free']),
      );
      final controller = HairstyleAdvisorController(profileRepository: repo);
      addTearDown(controller.dispose);

      await controller.loadExistingProfileIfNeeded();
      controller.setLocalSensitivityOverride(
        const GroomingSensitivityContext(gentleOnly: true),
      );
      final result = await controller.generateDirection();

      expect(
        result.knownInfo,
        contains(
          predicate<String>(
            (s) =>
                s.contains('local override') &&
                s.contains('Gentle formulas only'),
          ),
        ),
      );
      expect(
        repo.profile!.settings['groomingAdvisor']['sensitivities'],
        equals(['fragrance_free']),
      );
      expect(
        repo.settingsPatches.any((p) => p.containsKey('groomingAdvisor')),
        isFalse,
      );
    });

    test(
      '17. Existing hairStylingEffort remains separate from maintenancePreference',
      () async {
        final repo = _FakeProfileRepo(
          profile: _richProfile(
            hairStylingEffort: 'minimal',
            maintenancePreference: 'high',
          ),
        );
        final controller = HairstyleAdvisorController(profileRepository: repo);
        addTearDown(controller.dispose);

        await controller.loadExistingProfileIfNeeded();
        expect(controller.stylingPreference, StylingPreferenceOption.minimal);

        controller.selectStylingPreference(StylingPreferenceOption.moderate);
        await controller.generateDirection();

        expect(
          repo.profile!.preferences['maintenancePreference'],
          equals('high'),
        );
        expect(
          repo.profile!.settings['hairstyleAdvisor']['hairStylingEffort'],
          equals('moderate'),
        );
      },
    );

    test(
      '18. Existing hard exclusions and recommendation behavior remain intact',
      () async {
        final repo = _FakeProfileRepo(
          profile: _richProfile(
            hairType: 'straight',
            hairLengthCategory: 'short',
            hairPreferences: const [
              HairPreservationOptions.avoidVeryShortSides,
              HairPreservationOptions.avoidDailyStyling,
              HairPreservationOptions.avoidHighMaintenance,
            ],
            groomingSensitivities: const ['fragrance_free', 'gentle_only'],
          ),
        );
        final controller = HairstyleAdvisorController(profileRepository: repo);
        addTearDown(controller.dispose);

        await controller.loadExistingProfileIfNeeded();
        final result = await controller.generateDirection();

        expect(result.hasEligibleRecommendation, isTrue);
        expect(result.currentDirection!.entry.hasVeryShortSides, isFalse);
        expect(result.currentDirection!.entry.requiresDailyStyling, isFalse);
        expect(result.currentDirection!.entry.isHighMaintenance, isFalse);
      },
    );
  });

  group('4. Security, consent, and account isolation', () {
    test('19. Guest users cannot read authenticated profile context', () async {
      await AuthSession.clearSession();
      final repo = _FakeProfileRepo(profile: _richProfile());

      final grooming = GroomingAdvisorController(profileRepository: repo);
      final beard = BeardAdvisorController(profileRepository: repo);
      final hair = HairstyleAdvisorController(profileRepository: repo);
      addTearDown(() {
        grooming.dispose();
        beard.dispose();
        hair.dispose();
      });

      await grooming.loadExistingProfileIfNeeded();
      await beard.loadExistingProfileIfNeeded();
      await hair.loadExistingProfileIfNeeded();

      expect(repo.fetchCalls, 0);
      expect(grooming.profileContext, isNull);
      expect(beard.groomingSensitivityContext, isNull);
      expect(hair.groomingSensitivityContext, isNull);
    });

    test('20. Account switching clears reused context', () async {
      final repo = _FakeProfileRepo(profile: _richProfile());
      final grooming = GroomingAdvisorController(profileRepository: repo);
      final beard = BeardAdvisorController(profileRepository: repo);
      final hair = HairstyleAdvisorController(profileRepository: repo);
      addTearDown(() {
        grooming.dispose();
        beard.dispose();
        hair.dispose();
      });

      await grooming.loadExistingProfileIfNeeded();
      await beard.loadExistingProfileIfNeeded();
      await hair.loadExistingProfileIfNeeded();

      expect(grooming.profileContext, isNotNull);
      expect(beard.groomingSensitivityContext, isNotNull);
      expect(hair.groomingSensitivityContext, isNotNull);

      await AuthSession.saveSession('token-user-b');

      expect(grooming.profileContext, isNull);
      expect(beard.groomingSensitivityContext, isNull);
      expect(hair.groomingSensitivityContext, isNull);
    });

    test(
      '21. rememberDetails false prevents writes while allowing valid profile read',
      () async {
        final repo = _FakeProfileRepo(profile: _richProfile());
        final grooming = GroomingAdvisorController(profileRepository: repo);
        addTearDown(grooming.dispose);

        grooming.setRememberDetails(false);
        await grooming.loadExistingProfileIfNeeded();
        expect(grooming.profileContext, isNotNull);

        grooming.toggleFocusArea(GroomingFocusArea.hairCare);
        final result = await grooming.generateRoutine();

        expect(
          result.knownInfo,
          contains(
            predicate<String>(
              (s) => s.contains('Hair type: Curly (from profile)'),
            ),
          ),
        );
        expect(repo.settingsPatches, isEmpty);
        expect(repo.stylePatches, isEmpty);
      },
    );

    test('22. Session-only overrides do not persist', () async {
      final repo = _FakeProfileRepo(
        profile: _richProfile(groomingSensitivities: ['fragrance_free']),
      );
      final beard = BeardAdvisorController(profileRepository: repo);
      final hair = HairstyleAdvisorController(profileRepository: repo);
      addTearDown(() {
        beard.dispose();
        hair.dispose();
      });

      await beard.loadExistingProfileIfNeeded();
      await hair.loadExistingProfileIfNeeded();

      beard.setLocalSensitivityOverride(
        const GroomingSensitivityContext(alcoholFree: true),
      );
      hair.setLocalSensitivityOverride(
        const GroomingSensitivityContext(gentleOnly: true),
      );

      beard.selectCurrentLength(BeardCurrentLength.short);
      beard.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
      beard.selectMaintenanceTime(BeardMaintenanceTime.moderate);
      await beard.generateRecommendation();
      await hair.generateDirection();

      expect(
        repo.profile!.settings['groomingAdvisor']['sensitivities'],
        equals(['fragrance_free']),
      );
    });

    test('23. Unrelated profile settings survive all operations', () async {
      final repo = _FakeProfileRepo(profile: _richProfile());
      final grooming = GroomingAdvisorController(profileRepository: repo);
      final beard = BeardAdvisorController(profileRepository: repo);
      final hair = HairstyleAdvisorController(profileRepository: repo);
      addTearDown(() {
        grooming.dispose();
        beard.dispose();
        hair.dispose();
      });

      await grooming.loadExistingProfileIfNeeded();
      grooming.toggleFocusArea(GroomingFocusArea.hairCare);
      await grooming.generateRoutine();

      await beard.loadExistingProfileIfNeeded();
      beard.selectCurrentLength(BeardCurrentLength.short);
      beard.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
      beard.selectMaintenanceTime(BeardMaintenanceTime.moderate);
      await beard.generateRecommendation();

      await hair.loadExistingProfileIfNeeded();
      await hair.generateDirection();

      expect(repo.profile!.settings['themeMode'], equals('dark'));
      expect(repo.profile!.settings['notificationsEnabled'], isTrue);
      expect(
        repo.profile!.preferences['maintenancePreference'],
        equals('high'),
      );
    });
  });
}
