import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_engine.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_barber_guide_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_details_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_direction_screen.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_engine.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_visual_library.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_routine_screen.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_focus_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeProfileRepo extends UserProfileRepositoryImpl {
  UserProfile profile = UserProfile(
    displayName: 'Test User',
    version: 3,
    styleProfile: const UserStyleProfile(
      extra: {
        'beardPresent': true,
        'beardLengthCategory': 'short',
        'beardCoveragePattern': 'even',
      },
    ),
    settings: const {
      'beardAdvisor': {'beardGoal': 'maintain_current'},
      'groomingAdvisor': {'skinType': 'sensitive'},
    },
  );

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async =>
      profile;

  @override
  Future<UserProfile?> updateStyleAttributes(
    Map<String, dynamic> attributes,
  ) async {
    profile = profile.copyWith(version: profile.version + 1);
    return profile;
  }

  @override
  Future<UserProfile?> updateSettings(Map<String, dynamic> settings) async {
    profile = profile.copyWith(
      version: profile.version + 1,
      settings: {...profile.settings, ...settings},
    );
    return profile;
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('as08-test-token');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  group('AS08 Asset & Manifest Verification', () {
    test(
      'every beard style and grooming visual asset exists and is unique',
      () {
        expect(BeardAdvisorEngine.catalog.length, 12);
        final seenPaths = <String>{};

        for (final entry in BeardAdvisorEngine.catalog) {
          expect(entry.assetPath, isNotEmpty);
          expect(
            File(entry.assetPath).existsSync(),
            isTrue,
            reason: 'Missing ${entry.assetPath}',
          );
          expect(
            seenPaths.add(entry.assetPath),
            isTrue,
            reason: 'Duplicate ${entry.assetPath}',
          );
          if (entry.sideAssetPath != null) {
            expect(
              File(entry.sideAssetPath!).existsSync(),
              isTrue,
              reason: 'Missing ${entry.sideAssetPath}',
            );
            expect(seenPaths.add(entry.sideAssetPath!), isTrue);
          }
          expect(entry.recommendedVisualReferences, isNotEmpty);
          expect(entry.lengthCategory, isNotEmpty);
          expect(entry.shapeCharacteristics, isNotEmpty);
          expect(entry.cheekLineCharacteristics, isNotEmpty);
          expect(entry.necklineCharacteristics, isNotEmpty);
          expect(entry.coverageConsiderations, isNotEmpty);
        }

        expect(GroomingVisualLibrary.entries.length, 21);
        for (final entry in GroomingVisualLibrary.entries) {
          expect(
            File(entry.assetPath).existsSync(),
            isTrue,
            reason: 'Missing ${entry.assetPath}',
          );
          expect(
            seenPaths.add(entry.assetPath),
            isTrue,
            reason: 'Duplicate ${entry.assetPath}',
          );
          expect(entry.whatItIs, isNotEmpty);
          expect(entry.usedFor, isNotEmpty);
          expect(entry.whenAppropriate, isNotEmpty);
          expect(entry.usageGuidance, isNotEmpty);
          expect(entry.cautions, isNotEmpty);
        }
      },
    );

    test('AS08 asset manifest JSON matches all 35 local assets', () {
      final manifestFile = File(
        '../../docs/validation/AS08_GROOMING_BEARD_ASSET_MANIFEST.json',
      );
      expect(manifestFile.existsSync(), isTrue);
      final decoded =
          jsonDecode(manifestFile.readAsStringSync()) as Map<String, dynamic>;
      final entries = (decoded['entries'] as List).cast<Map<String, dynamic>>();
      expect(entries.length, 35);
      for (final item in entries) {
        expect(File(item['asset_path'] as String).existsSync(), isTrue);
        expect((item['source'] as String).isNotEmpty, isTrue);
        expect((item['license'] as String).isNotEmpty, isTrue);
        expect((item['attribution_requirements'] as String).isNotEmpty, isTrue);
        expect((item['commercial_use_status'] as String).isNotEmpty, isTrue);
      }
    });
  });

  group('AS08 BeardAdvisorEngine Intelligence', () {
    test(
      'hard exclusions and negated custom notes never promote rejected styles',
      () {
        final res = BeardAdvisorEngine.recommend(
          goal: BeardGoal.reshapeStyle,
          currentLength: BeardCurrentLength.short,
          coverage: BeardCoverageOption.even,
          growthDirection: BeardGrowthDirectionOption.downward,
          currentHabits: '',
          appearanceStyle: BeardAppearanceStyle.sharp,
          maintenanceTime: BeardMaintenanceTime.moderate,
          constraints: const {
            BeardConstraintOptions.avoidHeavyBulk,
            BeardConstraintOptions.avoidSharpLines,
          },
          customNotes:
              'no goatee, avoid van dyke, without balbo, not moustache',
        );

        expect(res.hasEligibleRecommendation, isTrue);
        final allIds = [
          res.currentDirection!.entry.id,
          ...res.alternatives.map((a) => a.entry.id),
        ];
        expect(allIds, isNot(contains('beard-classic-goatee')));
        expect(allIds, isNot(contains('beard-extended-goatee')));
        expect(allIds, isNot(contains('beard-van-dyke')));
        expect(allIds, isNot(contains('beard-balbo')));
        expect(allIds, isNot(contains('beard-moustache')));
        expect(allIds, isNot(contains('beard-short-boxed')));
        expect(allIds, isNot(contains('beard-full')));
      },
    );

    test('handles insufficient evidence and no-eligible-style state', () {
      final insufficient = BeardAdvisorEngine.recommend(
        goal: BeardGoal.maintainCurrent,
        currentLength: BeardCurrentLength.notSure,
        coverage: BeardCoverageOption.notSure,
        growthDirection: BeardGrowthDirectionOption.notSure,
        currentHabits: '',
        appearanceStyle: null,
        maintenanceTime: null,
        constraints: const {},
        customNotes: '',
      );
      expect(insufficient.hasEligibleRecommendation, isTrue);
      expect(insufficient.limitationNote, isNotNull);
      expect(insufficient.unknownInfo.length, 4);

      final noneEligible = BeardAdvisorEngine.recommend(
        goal: BeardGoal.cleanShaven,
        currentLength: BeardCurrentLength.cleanShaven,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.downward,
        currentHabits: '',
        appearanceStyle: BeardAppearanceStyle.minimal,
        maintenanceTime: BeardMaintenanceTime.minimal,
        constraints: const {BeardConstraintOptions.avoidDailyRazor},
        customNotes: '',
      );
      expect(noneEligible.hasEligibleRecommendation, isFalse);
      expect(noneEligible.currentDirection, isNull);
      expect(noneEligible.alternatives, isEmpty);
    });

    test('deterministic ranking and refinement recalculation', () {
      BeardDirectionResult run() => BeardAdvisorEngine.recommend(
        goal: BeardGoal.maintainCurrent,
        currentLength: BeardCurrentLength.short,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.sideways,
        currentHabits: 'trim weekly',
        appearanceStyle: BeardAppearanceStyle.wellGroomed,
        maintenanceTime: BeardMaintenanceTime.moderate,
        constraints: const {BeardConstraintOptions.keepMoustache},
        customNotes: '',
      );

      final r1 = run();
      final r2 = run();
      expect(r1.currentDirection!.entry.id, r2.currentDirection!.entry.id);
      expect(
        r1.alternatives.map((a) => a.entry.id).toList(),
        r2.alternatives.map((a) => a.entry.id).toList(),
      );

      final refined = BeardAdvisorEngine.applyRefinement(
        option: r1.currentDirection!,
        refinement: r1.currentDirection!.refinement.copyWith(
          cheekLine: BeardCheekLine.defined,
        ),
        goal: BeardGoal.maintainCurrent,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.sideways,
        appearanceStyle: BeardAppearanceStyle.wellGroomed,
        maintenanceTime: BeardMaintenanceTime.moderate,
        constraints: const {BeardConstraintOptions.keepMoustache},
        unknownInfo: r1.unknownInfo,
      );
      expect(
        refined.tradeOffs.any((t) => t.contains('Defined cheek lines')),
        isTrue,
      );
    });
  });

  group('AS08 GroomingAdvisorEngine Intelligence', () {
    test('respects sensitivity exclusions, time budget, and no duplicates', () {
      final res = GroomingAdvisorEngine.generate(
        focusAreas: {
          GroomingFocusArea.skinCare,
          GroomingFocusArea.beardCare,
          GroomingFocusArea.hairCare,
          GroomingFocusArea.generalHygiene,
        },
        skinType: SkinTypeOption.sensitive,
        skinConcerns: {
          SkinConcernOption.rednessIrritation,
          SkinConcernOption.ingrownHairs,
        },
        existingProducts: 'Mild BHA wash',
        sensitivities: {
          ProductSensitivityOption.fragranceFree,
          ProductSensitivityOption.alcoholFree,
        },
        currentRoutine: CurrentRoutineLevel.basic,
        availableTime: GroomingTimeBudget.quick,
        budgetTier: GroomingBudgetTier.essential,
        preferencesNote: 'no oil please',
      );

      final allSteps = [
        ...res.dailySteps,
        ...res.weeklySteps,
        ...res.monthlySteps,
      ];
      final ids = allSteps.map((s) => s.id).toSet();
      expect(ids.length, allSteps.length);
      expect(ids, isNot(contains('skin_weekly_exfoliate')));
      expect(ids, isNot(contains('monthly_trim_check')));
      expect(res.dailySteps.every((s) => s.visualAssetPath != null), isTrue);
      final beardDaily = res.dailySteps.firstWhere(
        (s) => s.id == 'beard_daily_condition',
      );
      expect(beardDaily.productCategory.toLowerCase(), contains('oil-free'));
      final totalDailyMins = res.dailySteps.fold<int>(
        0,
        (a, b) => a + b.timeEstimateMinutes,
      );
      expect(totalDailyMins, lessThanOrEqualTo(5));
    });

    test('handles missing info conservatively', () {
      final res = GroomingAdvisorEngine.generate(
        focusAreas: {GroomingFocusArea.skinCare},
        skinType: null,
        skinConcerns: const {},
        existingProducts: '',
        sensitivities: const {},
        currentRoutine: null,
        availableTime: null,
        budgetTier: null,
        preferencesNote: '',
      );
      expect(res.unknownInfo.length, 4);
      expect(res.limitationNote, isNotNull);
      expect(res.dailySteps.first.cautionNote, isNotNull);
    });
  });

  group('AS08 Profile Isolation & Saved Looks Visual Reopening', () {
    test(
      'Beard and Grooming controllers isolate their profile fields',
      () async {
        final repo = _FakeProfileRepo();
        final beard = BeardAdvisorController(profileRepository: repo);
        final grooming = GroomingAdvisorController(profileRepository: repo);

        await beard.loadExistingProfileIfNeeded();
        await grooming.loadExistingProfileIfNeeded();

        expect(beard.goal, BeardGoal.maintainCurrent);
        expect(beard.currentLength, BeardCurrentLength.short);
        expect(grooming.skinType, SkinTypeOption.sensitive);

        beard.dispose();
        grooming.dispose();
      },
    );

    testWidgets('SavedLookDetailsScreen renders beard & grooming visual refs', (
      tester,
    ) async {
      final savedBeardLook = SavedLookItem(
        id: 'sb1',
        title: 'Short Boxed Beard',
        sourceContext: 'grooming',
        createdAt: DateTime(2026, 12, 19),
        snapshot: const {
          'advisorKind': 'beard',
          'id': 'beard-short-boxed',
          'name': 'Short Boxed Beard',
          'description': 'Structured 6–8 mm beard',
          'beardAdvisorSnapshot': {
            'styleId': 'beard-short-boxed',
            'assetPath': 'assets/images/beard/beard_short_boxed.jpg',
            'overallAppearance': 'Neat short beard',
          },
        },
      );

      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: SavedLookDetailsScreen(look: savedBeardLook),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('saved_beard_visual_image')), findsOneWidget);

      final savedGroomingLook = SavedLookItem(
        id: 'sg1',
        title: 'Skin care Routine',
        sourceContext: 'grooming',
        createdAt: DateTime(2026, 12, 19),
        snapshot: const {
          'advisorKind': 'grooming',
          'description': 'Personalized skin care routine',
          'groomingAdvisorSnapshot': {
            'dailySteps': [
              {
                'title': 'Gentle facial cleanse',
                'instructions': 'Wash with lukewarm water.',
                'frequency': 'Daily',
                'productCategory': 'Cleanser',
                'visualAssetPath': 'assets/images/grooming/skin_cleansing.jpg',
              },
            ],
            'weeklySteps': <Map<String, dynamic>>[],
            'monthlySteps': <Map<String, dynamic>>[],
            'safetyDisclaimer': GroomingAdvisorEngine.defaultSafetyDisclaimer,
          },
        },
      );

      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: SavedLookDetailsScreen(look: savedGroomingLook),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(Image), findsWidgets);
    });
  });

  group('AS08 UI Visual Integration, Responsive & Dark Mode', () {
    testWidgets(
      'Beard screens render matching visuals at 320px/165% dark and 430px light',
      (tester) async {
        final controller = BeardAdvisorController(
          profileRepository: _FakeProfileRepo(),
        );
        await controller.generateRecommendation();

        for (final width in [320.0, 430.0]) {
          final isDark = width == 320.0;
          await tester.binding.setSurfaceSize(Size(width, 760));
          await tester.pumpWidget(
            MediaQuery(
              data: MediaQueryData(
                size: Size(width, 760),
                textScaler: TextScaler.linear(isDark ? 1.65 : 1.0),
              ),
              child: MaterialApp(
                theme: FansivibeTheme.lightTheme,
                darkTheme: FansivibeTheme.darkTheme,
                themeMode: isDark ? ThemeMode.dark : ThemeMode.light,
                home: BeardDetailsScreen(controller: controller),
              ),
            ),
          );
          await tester.pumpAndSettle();
          expect(find.text('VISUAL STYLE REFERENCES'), findsOneWidget);

          await tester.pumpWidget(
            MediaQuery(
              data: MediaQueryData(
                size: Size(width, 760),
                textScaler: TextScaler.linear(isDark ? 1.65 : 1.0),
              ),
              child: MaterialApp(
                theme: FansivibeTheme.lightTheme,
                darkTheme: FansivibeTheme.darkTheme,
                themeMode: isDark ? ThemeMode.dark : ThemeMode.light,
                home: BeardDirectionScreen(controller: controller),
              ),
            ),
          );
          await tester.pumpAndSettle();
          expect(find.byKey(const Key('beard_primary_image')), findsOneWidget);

          await tester.pumpWidget(
            MediaQuery(
              data: MediaQueryData(
                size: Size(width, 760),
                textScaler: TextScaler.linear(isDark ? 1.65 : 1.0),
              ),
              child: MaterialApp(
                theme: FansivibeTheme.lightTheme,
                darkTheme: FansivibeTheme.darkTheme,
                themeMode: isDark ? ThemeMode.dark : ThemeMode.light,
                home: BeardBarberGuideScreen(controller: controller),
              ),
            ),
          );
          await tester.pumpAndSettle();
          expect(
            find.byKey(const Key('beard_barber_guide_image')),
            findsOneWidget,
          );
        }

        await tester.binding.setSurfaceSize(null);
        controller.dispose();
      },
    );

    testWidgets(
      'Grooming screens render matching visuals at 320px/165% dark and 430px light',
      (tester) async {
        final controller = GroomingAdvisorController(
          profileRepository: _FakeProfileRepo(),
        );
        await controller.generateRoutine();

        for (final width in [320.0, 430.0]) {
          final isDark = width == 320.0;
          await tester.binding.setSurfaceSize(Size(width, 760));
          await tester.pumpWidget(
            MediaQuery(
              data: MediaQueryData(
                size: Size(width, 760),
                textScaler: TextScaler.linear(isDark ? 1.65 : 1.0),
              ),
              child: MaterialApp(
                theme: FansivibeTheme.lightTheme,
                darkTheme: FansivibeTheme.darkTheme,
                themeMode: isDark ? ThemeMode.dark : ThemeMode.light,
                home: GroomingFocusScreen(controller: controller),
              ),
            ),
          );
          await tester.pumpAndSettle();
          expect(find.text('TECHNIQUE & TOOL VISUAL GUIDE'), findsOneWidget);

          await tester.pumpWidget(
            MediaQuery(
              data: MediaQueryData(
                size: Size(width, 760),
                textScaler: TextScaler.linear(isDark ? 1.65 : 1.0),
              ),
              child: MaterialApp(
                theme: FansivibeTheme.lightTheme,
                darkTheme: FansivibeTheme.darkTheme,
                themeMode: isDark ? ThemeMode.dark : ThemeMode.light,
                home: GroomingAdvisorRoutineScreen(controller: controller),
              ),
            ),
          );
          await tester.pumpAndSettle();
          expect(
            find.byKey(const Key('grooming_step_img_skin_cleanse')),
            findsOneWidget,
          );
        }

        await tester.binding.setSurfaceSize(null);
        controller.dispose();
      },
    );
  });
}
