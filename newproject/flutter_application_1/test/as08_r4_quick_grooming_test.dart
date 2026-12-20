import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_engine.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_routine_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });

  group('AS08-R4 Quick Grooming Routine Completeness', () {
    test(
      'A. All four focus areas + Quick keeps <= 3 min, retains hygiene/skin/beard daily, and schedules hair weekly',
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
          (sum, s) => sum + s.timeEstimateMinutes,
        );
        expect(totalDailyMins, lessThanOrEqualTo(3));
        expect(totalDailyMins, equals(3));

        final dailyIds = res.dailySteps.map((s) => s.id).toSet();
        final weeklyIds = res.weeklySteps.map((s) => s.id).toSet();
        final monthlyIds = res.monthlySteps.map((s) => s.id).toSet();

        expect(dailyIds, contains('hygiene_daily_essentials'));
        expect(dailyIds, contains('skin_daily_essentials'));
        expect(dailyIds, contains('beard_daily_condition'));
        expect(weeklyIds, contains('hair_weekly_condition'));
        expect(weeklyIds, contains('beard_weekly_wash'));
        expect(weeklyIds, contains('hygiene_weekly_nails_tools'));
        expect(monthlyIds, contains('monthly_tool_reset'));
        expect(monthlyIds, isNot(contains('monthly_trim_check')));

        // Every selected focus area is represented in the generated routine.
        final allFocusCovered = {
          ...res.dailySteps.map((s) => s.focusArea),
          ...res.weeklySteps.map((s) => s.focusArea),
          ...res.monthlySteps.map((s) => s.focusArea),
        };
        expect(allFocusCovered, equals(GroomingFocusArea.values.toSet()));

        // Dependency integrity: beard_daily_condition depends on skin_daily_essentials.
        final beardDaily = res.dailySteps.firstWhere(
          (s) => s.id == 'beard_daily_condition',
        );
        expect(beardDaily.dependsOnStepId, equals('skin_daily_essentials'));
      },
    );

    test('B. Disclosures match consolidated and omitted steps accurately', () {
      final res = GroomingAdvisorEngine.generate(
        focusAreas: GroomingFocusArea.values.toSet(),
        skinType: SkinTypeOption.normal,
        skinConcerns: const {SkinConcernOption.ingrownHairs},
        existingProducts: '',
        sensitivities: const {ProductSensitivityOption.noneKnown},
        currentRoutine: CurrentRoutineLevel.basic,
        availableTime: GroomingTimeBudget.quick,
        budgetTier: GroomingBudgetTier.essential,
        preferencesNote: '',
      );

      expect(
        res.dailySteps.map((s) => s.id),
        isNot(contains('hair_daily_style')),
      );
      expect(
        res.weeklySteps.map((s) => s.id),
        isNot(contains('hair_daily_style')),
      );
      expect(
        res.weeklySteps.map((s) => s.id),
        contains('hair_weekly_condition'),
      );

      expect(res.budgetAdjustments.length, equals(4));
      expect(
        res.budgetAdjustments.map((a) => a.kind),
        containsAll([
          GroomingAdjustmentKind.consolidated,
          GroomingAdjustmentKind.omittedForTimeBudget,
        ]),
      );
      expect(
        res.budgetAdjustments.map((a) => a.kind),
        isNot(contains(GroomingAdjustmentKind.deferredToWeekly)),
      );

      final hairAdj = res.budgetAdjustments.firstWhere(
        (a) =>
            a.focusArea == GroomingFocusArea.hairCare &&
            a.title == 'Daily hair styling',
      );
      expect(hairAdj.kind, equals(GroomingAdjustmentKind.omittedForTimeBudget));
      expect(hairAdj.reason.toLowerCase(), contains('omitted'));
      expect(hairAdj.reason.toLowerCase(), contains('quick'));
      expect(hairAdj.reason.toLowerCase(), isNot(contains('deferred')));

      // Summary is honest about hair care being weekly, not daily.
      expect(res.summary.toLowerCase(), contains('hair care scheduled weekly'));
      expect(res.summary.toLowerCase(), isNot(contains('deferred')));
      expect(res.limitationNote, isNotNull);
      expect(res.limitationNote!.toLowerCase(), contains('daily hair styling'));
      expect(res.limitationNote!.toLowerCase(), isNot(contains('deferred')));
      expect(res.knownInfo.join(' ').toLowerCase(), contains('consolidated'));
      expect(
        res.knownInfo.join(' ').toLowerCase(),
        contains('omitted (quick budget)'),
      );
      expect(
        res.knownInfo.join(' ').toLowerCase(),
        isNot(contains('deferred')),
      );
    });

    testWidgets(
      'B2. GroomingAdvisorRoutineScreen renders disclosure card cleanly at 320px 165% dark mode',
      (tester) async {
        tester.view.physicalSize = const Size(320, 760);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);

        final controller = GroomingAdvisorController();
        for (final area in GroomingFocusArea.values) {
          if (!controller.focusAreas.contains(area)) {
            controller.toggleFocusArea(area);
          }
        }
        controller.selectSkinType(SkinTypeOption.normal);
        controller.selectAvailableTime(GroomingTimeBudget.quick);
        await controller.generateRoutine();

        await tester.pumpWidget(
          MediaQuery(
            data: const MediaQueryData(
              size: Size(320, 760),
              textScaler: TextScaler.linear(1.65),
            ),
            child: MaterialApp(
              theme: FansivibeTheme.darkTheme,
              home: GroomingAdvisorRoutineScreen(controller: controller),
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(
          find.byKey(const Key('grooming_routine_disclosure_card')),
          findsOneWidget,
        );
        expect(
          find.textContaining('Daily hair styling', findRichText: true),
          findsWidgets,
        );
        expect(
          find.textContaining(
            'Facial cleanse, moisturizer & SPF',
            findRichText: true,
          ),
          findsWidgets,
        );
        expect(
          find.byKey(const Key('grooming_step_img_hygiene_daily_essentials')),
          findsOneWidget,
        );
        expect(
          find.byKey(const Key('grooming_step_img_hair_weekly_condition')),
          findsOneWidget,
        );

        controller.dispose();
      },
    );

    test(
      'C. Balanced and thorough budgets retain full un-consolidated steps',
      () {
        for (final budget in [
          GroomingTimeBudget.balanced,
          GroomingTimeBudget.thorough,
        ]) {
          final res = GroomingAdvisorEngine.generate(
            focusAreas: GroomingFocusArea.values.toSet(),
            skinType: SkinTypeOption.normal,
            skinConcerns: const {SkinConcernOption.ingrownHairs},
            existingProducts: '',
            sensitivities: const {ProductSensitivityOption.noneKnown},
            currentRoutine: CurrentRoutineLevel.basic,
            availableTime: budget,
            budgetTier: GroomingBudgetTier.midRange,
            preferencesNote: '',
          );

          final dailyIds = res.dailySteps.map((s) => s.id).toSet();
          final weeklyIds = res.weeklySteps.map((s) => s.id).toSet();
          final monthlyIds = res.monthlySteps.map((s) => s.id).toSet();

          expect(
            dailyIds,
            containsAll([
              'skin_cleanse',
              'skin_moisturize_spf',
              'beard_daily_condition',
              'hair_daily_style',
              'hygiene_daily_essentials',
            ]),
            reason: budget.name,
          );
          expect(
            weeklyIds,
            containsAll([
              'skin_weekly_exfoliate',
              'beard_weekly_wash',
              'hair_weekly_condition',
              'hygiene_weekly_nails_tools',
            ]),
            reason: budget.name,
          );
          expect(
            monthlyIds,
            containsAll(['monthly_tool_reset', 'monthly_trim_check']),
            reason: budget.name,
          );
          expect(res.budgetAdjustments, isEmpty, reason: budget.name);
        }
      },
    );

    test(
      'D. Safety regressions: alcohol-free, fragrance-free, no-oil, retinoid, and existing product overlaps hold under Quick + 4 areas',
      () {
        final res = GroomingAdvisorEngine.generate(
          focusAreas: GroomingFocusArea.values.toSet(),
          skinType: SkinTypeOption.sensitive,
          skinConcerns: const {SkinConcernOption.ingrownHairs},
          existingProducts:
              'Gentle cleanser, moisturizer, SPF 30, evening retinol, beard oil',
          sensitivities: const {
            ProductSensitivityOption.alcoholFree,
            ProductSensitivityOption.fragranceFree,
          },
          currentRoutine: CurrentRoutineLevel.consistent,
          availableTime: GroomingTimeBudget.quick,
          budgetTier: GroomingBudgetTier.midRange,
          preferencesNote: 'no beard oil please',
        );

        final allSteps = [
          ...res.dailySteps,
          ...res.weeklySteps,
          ...res.monthlySteps,
        ];
        final ids = allSteps.map((s) => s.id).toSet();
        expect(ids.length, equals(allSteps.length));

        for (final id in [
          'skin_daily_essentials',
          'beard_daily_condition',
          'hygiene_daily_essentials',
          'hair_weekly_condition',
          'beard_weekly_wash',
        ]) {
          final step = allSteps.firstWhere((s) => s.id == id);
          final combined =
              '${step.productCategory} ${step.usageGuidance} ${step.cautionNote ?? ''}'
                  .toLowerCase();
          expect(combined, contains('alcohol-free'), reason: id);
        }

        final skinStep = allSteps.firstWhere(
          (s) => s.id == 'skin_daily_essentials',
        );
        expect(
          skinStep.practicalAlternative.toLowerCase(),
          contains('already'),
        );
        expect(skinStep.cautionNote?.toLowerCase(), contains('retinoid'));

        final beardStep = allSteps.firstWhere(
          (s) => s.id == 'beard_daily_condition',
        );
        expect(beardStep.productCategory.toLowerCase(), contains('oil-free'));

        expect(ids, isNot(contains('skin_weekly_exfoliate')));
        expect(
          res.budgetAdjustments.any(
            (a) =>
                a.kind == GroomingAdjustmentKind.omittedForSafety &&
                a.title == 'Weekly surface exfoliation',
          ),
          isTrue,
        );
      },
    );

    test(
      'E. All 1-, 2-, and 3-focus-area combinations under Quick stay <= 3 min, cover all selected areas, and have valid dependencies',
      () {
        const all = GroomingFocusArea.values;
        // Generate all non-empty proper subsets of size 1, 2, 3 (14 subsets).
        for (var mask = 1; mask < (1 << all.length) - 1; mask++) {
          final subset = <GroomingFocusArea>{};
          for (var i = 0; i < all.length; i++) {
            if ((mask & (1 << i)) != 0) {
              subset.add(all[i]);
            }
          }

          final res = GroomingAdvisorEngine.generate(
            focusAreas: subset,
            skinType: SkinTypeOption.combination,
            skinConcerns: const {},
            existingProducts: '',
            sensitivities: const {ProductSensitivityOption.noneKnown},
            currentRoutine: CurrentRoutineLevel.basic,
            availableTime: GroomingTimeBudget.quick,
            budgetTier: GroomingBudgetTier.essential,
            preferencesNote: '',
          );

          final totalDailyMins = res.dailySteps.fold<int>(
            0,
            (sum, s) => sum + s.timeEstimateMinutes,
          );
          expect(
            totalDailyMins,
            lessThanOrEqualTo(3),
            reason: 'Daily mins exceeded 3 for $subset',
          );

          final allSteps = [
            ...res.dailySteps,
            ...res.weeklySteps,
            ...res.monthlySteps,
          ];
          final ids = allSteps.map((s) => s.id).toSet();
          expect(
            ids.length,
            equals(allSteps.length),
            reason: 'Duplicate step IDs for $subset',
          );

          final coveredFocus = allSteps.map((s) => s.focusArea).toSet();
          expect(
            coveredFocus,
            containsAll(subset),
            reason: 'Missing focus area for $subset',
          );

          for (final step in allSteps) {
            if (step.dependsOnStepId != null) {
              expect(
                ids,
                contains(step.dependsOnStepId),
                reason:
                    'Missing dependency ${step.dependsOnStepId} for ${step.id} in $subset',
              );
            }
          }
        }
      },
    );
  });
}
