import 'dart:convert';
import 'dart:io';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_engine.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/widgets/beard_advisor_widgets.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_engine.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_visual_library.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/widgets/grooming_advisor_widgets.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/features/profile/presentation/saved_looks_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_hero_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/visual_assets/visual_asset_credits.dart';
import 'package:fansivibe/shared/visual_assets/visual_asset_credits_sheet.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class _FakeSavedLooksRepo implements SavedLooksRepository {
  _FakeSavedLooksRepo(this.items);
  final List<SavedLookItem> items;

  @override
  Future<SavedLookListPage?> listSavedLooks({
    int page = 1,
    int pageSize = 20,
  }) async {
    return SavedLookListPage(
      items: items,
      total: items.length,
      page: page,
      pageSize: pageSize,
    );
  }

  @override
  Future<SavedLookDeleteOutcome?> deleteSavedLook({required String id}) async {
    return SavedLookDeleteOutcome.deleted;
  }

  @override
  Future<SavedLookItem?> getSavedLook({
    required String id,
    bool includeItems = true,
  }) async {
    return null;
  }
}

void main() {
  group('AS08-R2 BeardAdvisorEngine corrections', () {
    test('ASCII and curly apostrophe negation both exclude goatee', () {
      for (final note in [
        "don't want goatee",
        "don't want a goatee",
        'don’t want goatee',
        'don’t want a goatee',
      ]) {
        final res = BeardAdvisorEngine.recommend(
          goal: BeardGoal.reshapeStyle,
          currentLength: BeardCurrentLength.short,
          coverage: BeardCoverageOption.even,
          growthDirection: BeardGrowthDirectionOption.downward,
          currentHabits: '',
          appearanceStyle: BeardAppearanceStyle.sharp,
          maintenanceTime: BeardMaintenanceTime.moderate,
          constraints: const {},
          customNotes: note,
        );
        final allIds = [
          if (res.currentDirection != null) res.currentDirection!.entry.id,
          ...res.alternatives.map((a) => a.entry.id),
        ];
        expect(allIds, isNot(contains('beard-classic-goatee')), reason: note);
        expect(allIds, isNot(contains('beard-extended-goatee')), reason: note);
      }
    });

    test('every incompatible constraint on catalog entries is enforced', () {
      for (final entry in BeardAdvisorEngine.catalog) {
        for (final constraint in entry.incompatibleConstraints) {
          final res = BeardAdvisorEngine.recommend(
            goal: null,
            currentLength: BeardCurrentLength.medium,
            coverage: BeardCoverageOption.even,
            growthDirection: BeardGrowthDirectionOption.downward,
            currentHabits: '',
            appearanceStyle: null,
            maintenanceTime: BeardMaintenanceTime.dedicated,
            constraints: {constraint},
            customNotes: '',
          );
          final allIds = [
            if (res.currentDirection != null) res.currentDirection!.entry.id,
            ...res.alternatives.map((a) => a.entry.id),
          ];
          expect(
            allIds,
            isNot(contains(entry.id)),
            reason: '${entry.id} must be excluded by $constraint',
          );
        }
      }
    });

    test('beard-natural is not classified as heavy bulk', () {
      final natural = BeardAdvisorEngine.findById('beard-natural');
      expect(natural, isNotNull);
      expect(natural!.isHeavyBulk, isFalse);
      expect(
        natural.incompatibleConstraints,
        isNot(contains(BeardConstraintOptions.avoidHeavyBulk)),
      );
      final res = BeardAdvisorEngine.recommend(
        goal: BeardGoal.growBeard,
        currentLength: BeardCurrentLength.medium,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.downward,
        currentHabits: '',
        appearanceStyle: BeardAppearanceStyle.natural,
        maintenanceTime: BeardMaintenanceTime.minimal,
        constraints: const {BeardConstraintOptions.avoidHeavyBulk},
        customNotes: '',
      );
      final allIds = [
        if (res.currentDirection != null) res.currentDirection!.entry.id,
        ...res.alternatives.map((a) => a.entry.id),
      ];
      expect(allIds, contains('beard-natural'));
    });

    test(
      'refinement conflict detects avoidDailyRazor and sensitiveNeckSkin',
      () {
        final razorConflict = BeardAdvisorEngine.detectConflict(
          requested: const BeardRefinement(
            length: BeardRefinementLength.clean,
            cheekLine: BeardCheekLine.natural,
            neckline: BeardNeckline.naturalClean,
            sideburnTransition: BeardSideburnTransition.blended,
            finish: BeardFinish.naturalMatte,
          ),
          constraints: const {BeardConstraintOptions.avoidDailyRazor},
        );
        expect(razorConflict, isNotNull);
        expect(
          razorConflict!.constraintLabel,
          BeardConstraintOptions.avoidDailyRazor,
        );

        final neckConflict = BeardAdvisorEngine.detectConflict(
          requested: const BeardRefinement(
            length: BeardRefinementLength.short,
            cheekLine: BeardCheekLine.defined,
            neckline: BeardNeckline.twoFingersAbove,
            sideburnTransition: BeardSideburnTransition.tapered,
            finish: BeardFinish.crispTrimmed,
          ),
          constraints: const {BeardConstraintOptions.sensitiveNeckSkin},
        );
        expect(neckConflict, isNotNull);
        expect(
          neckConflict!.constraintLabel,
          BeardConstraintOptions.sensitiveNeckSkin,
        );
      },
    );

    test('whySuitable is never empty for any eligible recommendation', () {
      final res = BeardAdvisorEngine.recommend(
        goal: null,
        currentLength: BeardCurrentLength.short,
        coverage: BeardCoverageOption.even,
        growthDirection: BeardGrowthDirectionOption.downward,
        currentHabits: '',
        appearanceStyle: BeardAppearanceStyle.minimal,
        maintenanceTime: BeardMaintenanceTime.moderate,
        constraints: const {},
        customNotes: '',
      );
      expect(res.hasEligibleRecommendation, isTrue);
      expect(res.currentDirection!.whySuitable, isNotEmpty);
      for (final alt in res.alternatives) {
        expect(alt.whySuitable, isNotEmpty, reason: alt.entry.id);
      }
    });
  });

  group('AS08-R2 GroomingAdvisorEngine corrections', () {
    test(
      'propagates alcohol sensitivity to cleanser, moisturizer, beard, hair, and hygiene',
      () {
        final res = GroomingAdvisorEngine.generate(
          focusAreas: GroomingFocusArea.values.toSet(),
          skinType: SkinTypeOption.normal,
          skinConcerns: const {},
          existingProducts: '',
          sensitivities: const {ProductSensitivityOption.alcoholFree},
          currentRoutine: CurrentRoutineLevel.basic,
          availableTime: GroomingTimeBudget.balanced,
          budgetTier: GroomingBudgetTier.midRange,
          preferencesNote: '',
        );

        final allSteps = [...res.dailySteps, ...res.weeklySteps];
        for (final id in [
          'skin_cleanse',
          'skin_moisturize_spf',
          'beard_daily_condition',
          'beard_weekly_wash',
          'hair_daily_style',
          'hair_weekly_condition',
          'hygiene_daily_essentials',
        ]) {
          final step = allSteps.firstWhere((s) => s.id == id);
          final combined =
              '${step.productCategory} ${step.usageGuidance} ${step.cautionNote ?? ''}'
                  .toLowerCase();
          expect(combined, contains('alcohol-free'), reason: id);
        }
      },
    );

    test('detects retinol/retinoid overlap and omits weekly exfoliation', () {
      final res = GroomingAdvisorEngine.generate(
        focusAreas: const {GroomingFocusArea.skinCare},
        skinType: SkinTypeOption.normal,
        skinConcerns: const {
          SkinConcernOption.ingrownHairs,
          SkinConcernOption.dullness,
        },
        existingProducts: 'Evening retinol serum',
        sensitivities: const {},
        currentRoutine: CurrentRoutineLevel.basic,
        availableTime: GroomingTimeBudget.balanced,
        budgetTier: GroomingBudgetTier.midRange,
        preferencesNote: '',
      );
      expect(
        res.weeklySteps.any((s) => s.id == 'skin_weekly_exfoliate'),
        isFalse,
      );
      expect(res.knownInfo.join(' ').toLowerCase(), contains('retinoid'));
    });

    test(
      'detects existing cleanser, moisturizer, SPF, and beard oil overlap',
      () {
        final res = GroomingAdvisorEngine.generate(
          focusAreas: const {
            GroomingFocusArea.skinCare,
            GroomingFocusArea.beardCare,
          },
          skinType: SkinTypeOption.normal,
          skinConcerns: const {},
          existingProducts: 'Gentle cleanser, moisturizer, SPF 30, beard oil',
          sensitivities: const {},
          currentRoutine: CurrentRoutineLevel.consistent,
          availableTime: GroomingTimeBudget.balanced,
          budgetTier: GroomingBudgetTier.midRange,
          preferencesNote: '',
        );
        final cleanse = res.dailySteps.firstWhere(
          (s) => s.id == 'skin_cleanse',
        );
        final hydrate = res.dailySteps.firstWhere(
          (s) => s.id == 'skin_moisturize_spf',
        );
        final beard = res.dailySteps.firstWhere(
          (s) => s.id == 'beard_daily_condition',
        );
        expect(cleanse.practicalAlternative.toLowerCase(), contains('already'));
        expect(hydrate.practicalAlternative.toLowerCase(), contains('already'));
        expect(beard.practicalAlternative.toLowerCase(), contains('already'));
      },
    );

    test(
      'respects Quick 2-3 minute budget when all four focus areas selected',
      () {
        final res = GroomingAdvisorEngine.generate(
          focusAreas: GroomingFocusArea.values.toSet(),
          skinType: SkinTypeOption.normal,
          skinConcerns: const {},
          existingProducts: '',
          sensitivities: const {},
          currentRoutine: CurrentRoutineLevel.basic,
          availableTime: GroomingTimeBudget.quick,
          budgetTier: GroomingBudgetTier.essential,
          preferencesNote: '',
        );
        final totalDailyMins = res.dailySteps.fold<int>(
          0,
          (a, b) => a + b.timeEstimateMinutes,
        );
        expect(totalDailyMins, lessThanOrEqualTo(3));
      },
    );

    test(
      'parses hyphenated fragrance-free and unscented, avoids no oily creams',
      () {
        final res = GroomingAdvisorEngine.generate(
          focusAreas: const {
            GroomingFocusArea.skinCare,
            GroomingFocusArea.beardCare,
          },
          skinType: SkinTypeOption.normal,
          skinConcerns: const {},
          existingProducts: '',
          sensitivities: const {},
          currentRoutine: CurrentRoutineLevel.basic,
          availableTime: GroomingTimeBudget.balanced,
          budgetTier: GroomingBudgetTier.essential,
          preferencesNote: 'fragrance-free, unscented, no oily creams',
        );
        final cleanse = res.dailySteps.firstWhere(
          (s) => s.id == 'skin_cleanse',
        );
        final beard = res.dailySteps.firstWhere(
          (s) => s.id == 'beard_daily_condition',
        );
        expect(
          cleanse.productCategory.toLowerCase(),
          contains('fragrance-free'),
        );
        // "no oily creams" must NOT trigger avoidBeardOil!
        expect(
          beard.productCategory.toLowerCase(),
          isNot(contains('oil-free')),
        );
        expect(beard.productCategory.toLowerCase(), contains('unscented'));
      },
    );
  });

  group('AS08-R2 Asset manifest, rights & attribution', () {
    test(
      'manifest matches all 35 files, registry entries, and rights fields',
      () {
        final manifestFile = File(
          '../../docs/validation/AS08_GROOMING_BEARD_ASSET_MANIFEST.json',
        );
        expect(manifestFile.existsSync(), isTrue);
        final decoded =
            jsonDecode(manifestFile.readAsStringSync()) as Map<String, dynamic>;
        final entries = (decoded['entries'] as List<dynamic>)
            .cast<Map<String, dynamic>>();
        expect(entries.length, 35);
        expect(VisualAssetCreditsRegistry.entries.length, 35);

        for (final m in entries) {
          final assetPath = m['asset_path'] as String;
          expect(File(assetPath).existsSync(), isTrue, reason: assetPath);
          expect(m['copyright_licence_status'], isNotNull);
          expect(m['attribution_compliance'], isNotNull);
          expect(m['model_publicity_rights_status'], isNotNull);
          expect(m['trademark_concerns'], isNotNull);
          expect(m['commercial_release_suitability'], isNotNull);

          final reg = VisualAssetCreditsRegistry.byAssetPath(assetPath);
          expect(reg, isNotNull, reason: assetPath);
        }
      },
    );

    test(
      'catalog and visual library assets map cleanly to credits registry',
      () {
        for (final b in BeardAdvisorEngine.catalog) {
          expect(
            VisualAssetCreditsRegistry.byAssetPath(b.assetPath),
            isNotNull,
            reason: b.id,
          );
        }
        for (final g in GroomingVisualLibrary.entries) {
          expect(
            VisualAssetCreditsRegistry.byAssetPath(g.assetPath),
            isNotNull,
            reason: g.id,
          );
        }
      },
    );

    testWidgets(
      'attribution credits sheet renders creator, source, license, link, and clearance',
      (tester) async {
        await tester.pumpWidget(
          MaterialApp(
            home: Builder(
              builder: (context) => Scaffold(
                body: Center(
                  child: ElevatedButton(
                    onPressed: () => showVisualAssetCreditsSheet(context),
                    child: const Text('Open Credits'),
                  ),
                ),
              ),
            ),
          ),
        );

        await tester.tap(find.text('Open Credits'));
        await tester.pumpAndSettle();

        expect(find.text('Visual Asset Credits & Rights'), findsOneWidget);
        expect(
          find.textContaining('Creator: ', findRichText: true),
          findsWidgets,
        );
        expect(
          find.textContaining('Original source: ', findRichText: true),
          findsWidgets,
        );
        expect(
          find.textContaining('Exact licence: ', findRichText: true),
          findsWidgets,
        );
        expect(
          find.textContaining('Required attribution: ', findRichText: true),
          findsWidgets,
        );
        expect(
          find.textContaining('Source link: ', findRichText: true),
          findsWidgets,
        );
        expect(find.text('Cleared'), findsWidgets);
        await tester.scrollUntilVisible(
          find.text('Not production-cleared'),
          200,
          scrollable: find.byType(Scrollable).last,
        );
        expect(find.text('Not production-cleared'), findsWidgets);
      },
    );

    testWidgets(
      'beard and grooming visual sheets expose Asset credits & rights button',
      (tester) async {
        await tester.pumpWidget(
          MaterialApp(
            home: Builder(
              builder: (context) => Scaffold(
                body: Column(
                  children: [
                    ElevatedButton(
                      onPressed: () => showBeardVisualReferenceSheet(
                        context,
                        entry: BeardAdvisorEngine.catalog.first,
                      ),
                      child: const Text('Beard Sheet'),
                    ),
                    ElevatedButton(
                      onPressed: () => showGroomingVisualDetailSheet(
                        context,
                        entry: GroomingVisualLibrary.entries.first,
                      ),
                      child: const Text('Grooming Sheet'),
                    ),
                  ],
                ),
              ),
            ),
          ),
        );

        await tester.tap(find.text('Beard Sheet'));
        await tester.pumpAndSettle();
        expect(
          find.byKey(const Key('beard_asset_credits_button')),
          findsOneWidget,
        );
        await tester.tap(find.byTooltip('Close'));
        await tester.pumpAndSettle();

        await tester.tap(find.text('Grooming Sheet'));
        await tester.pumpAndSettle();
        expect(
          find.byKey(const Key('grooming_asset_credits_button')),
          findsOneWidget,
        );
      },
    );
  });

  group('AS08-R2 Dark-mode Saved Looks UI & responsive widths', () {
    final sampleLook = SavedLookItem(
      id: 'look-1',
      title: 'Corporate Beard',
      sourceContext: 'grooming',
      createdAt: DateTime(2026, 12, 19),
      snapshot: const {
        'advisorKind': 'beard',
        'styleId': 'beard-corporate',
        'assetPath': 'assets/images/beard/beard_corporate.jpg',
        'description': 'Polished 8–12 mm tailored beard.',
        'reasons': ['Aligned with your goal: maintain current beard.'],
      },
    );

    testWidgets(
      'SavedLooksScreen uses dark surface in dark mode at 320/390/430px',
      (tester) async {
        SharedPreferences.setMockInitialValues({});
        AuthSession.resetForTest();
        await AuthSession.saveSession('r2-dark-mode-token');
        addTearDown(() async {
          AuthSession.resetForTest();
          await AuthSession.clearSession();
        });

        for (final width in [320.0, 390.0, 430.0]) {
          tester.view.physicalSize = Size(width, 844);
          tester.view.devicePixelRatio = 1.0;
          addTearDown(tester.view.resetPhysicalSize);

          await tester.pumpWidget(
            MaterialApp(
              theme: ThemeData.dark(useMaterial3: true),
              home: SavedLooksScreen(
                repository: _FakeSavedLooksRepo([sampleLook]),
              ),
            ),
          );
          await tester.pumpAndSettle();

          final heroMaterial = tester.widget<Material>(
            find
                .descendant(
                  of: find.byType(FansiHeroCard),
                  matching: find.byType(Material),
                )
                .first,
          );
          expect(
            heroMaterial.color,
            isNot(equals(FansivibeColors.surfaceContainer)),
            reason:
                'Dark mode Saved Look card must not use light surface at $width',
          );
          expect(tester.takeException(), isNull);
        }
      },
    );

    testWidgets('SavedLookDetailsScreen uses dark surfaces in dark mode', (
      tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(useMaterial3: true),
          home: SavedLookDetailsScreen(look: sampleLook),
        ),
      );
      await tester.pumpAndSettle();

      final scaffold = tester.widget<Scaffold>(find.byType(Scaffold).first);
      expect(scaffold.backgroundColor, isNot(equals(FansivibeColors.surface)));
      expect(tester.takeException(), isNull);
    });
  });
}
