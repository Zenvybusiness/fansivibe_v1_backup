import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_engine.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_visual_library.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

void main() {
  group('AS08-R6 — Saved Grooming Continuity & Hair Styling Accuracy', () {
    testWidgets(
      'A & B. SavedLookDetailsScreen displays and shares all grooming disclosures',
      (tester) async {
        String? copied;
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(SystemChannels.platform, (call) async {
              if (call.method == 'Clipboard.setData') {
                copied = (call.arguments as Map)['text'] as String?;
              }
              return null;
            });

        final savedGrooming = SavedLookItem(
          id: 'saved-groom-r6-1',
          title: 'Complete Quick Routine',
          sourceContext: 'grooming',
          snapshot: const {
            'advisorKind': 'grooming',
            'description':
                'Quick (~3 min daily) routine covering skin care, beard care, and daily hygiene, with hair care scheduled weekly.',
            'groomingAdvisorSnapshot': {
              'focusAreas': [
                'Skin care',
                'Beard care',
                'Hair care',
                'General hygiene',
              ],
              'dailySteps': [
                {
                  'id': 'skin_daily_essentials',
                  'title': 'Quick cleanse, moisturize & SPF',
                  'instructions':
                      'Wash with gentle cleanser, then apply moisturizer + SPF.',
                  'frequency': 'Daily (morning)',
                  'productCategory': 'Gentle cleanser + SPF moisturizer',
                },
              ],
              'weeklySteps': [
                {
                  'id': 'hair_weekly_condition',
                  'title': 'Deep scalp & product-buildup rinse',
                  'instructions':
                      'Massage scalp and rinse out any styling residue.',
                  'frequency': '1x per week',
                  'productCategory': 'Balancing shampoo + conditioner',
                },
              ],
              'monthlySteps': [
                {
                  'id': 'monthly_tool_reset',
                  'title': 'Blade, trimmer & brush deep clean',
                  'instructions': 'Brush out guards and sanitize blades.',
                  'frequency': '1x per month',
                  'productCategory': 'Blade brush + clipper oil',
                },
              ],
              'budgetAdjustments': [
                {
                  'kind': 'consolidated',
                  'focusArea': 'Skin care',
                  'title': 'Daily cleanse & SPF moisturize',
                  'reason':
                      'Combined into one 1-minute step to fit your Quick budget.',
                },
                {
                  'kind': 'omittedForTimeBudget',
                  'focusArea': 'Hair care',
                  'title': 'Daily hair styling',
                  'reason':
                      'Daily hair styling is omitted under the Quick (2–3 minute) budget when all four focus areas are selected.',
                },
                {
                  'kind': 'omittedForSafety',
                  'focusArea': 'Skin care',
                  'title': 'Weekly exfoliation',
                  'reason':
                      'Omitted because you noted an active retinoid/retinol.',
                },
              ],
              'limitationNote':
                  'Routine adjustments applied: Daily cleanse & SPF moisturize (consolidated); Daily hair styling (omitted (quick budget)); Weekly exfoliation (omitted (safety)).',
              'safetyDisclaimer':
                  'General cosmetic grooming guidance only — not medical advice.',
            },
          },
          createdAt: DateTime(2026, 12, 19),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.darkTheme,
            home: SavedLookDetailsScreen(look: savedGrooming),
          ),
        );
        await tester.pumpAndSettle();

        // A. Verify all fields are displayed on screen
        expect(
          find.textContaining('Quick (~3 min daily) routine'),
          findsOneWidget,
        );
        expect(find.text('Quick cleanse, moisturize & SPF'), findsOneWidget);
        expect(find.text('Deep scalp & product-buildup rinse'), findsOneWidget);
        expect(find.text('Blade, trimmer & brush deep clean'), findsOneWidget);
        expect(
          find.byKey(const Key('saved_grooming_disclosure_card')),
          findsOneWidget,
        );
        expect(
          find.textContaining('Consolidated: Daily cleanse & SPF moisturize'),
          findsOneWidget,
        );
        expect(
          find.textContaining('Omitted (Quick budget): Daily hair styling'),
          findsOneWidget,
        );
        expect(
          find.textContaining('Omitted (safety): Weekly exfoliation'),
          findsOneWidget,
        );
        expect(
          find.textContaining('Routine adjustments applied:'),
          findsOneWidget,
        );
        expect(
          find.textContaining('General cosmetic grooming guidance only'),
          findsOneWidget,
        );

        // B. Verify Copy to Share output
        await tester.ensureVisible(
          find.byKey(const Key('saved_look_share_button')),
        );
        await tester.tap(find.byKey(const Key('saved_look_share_button')));
        await tester.pumpAndSettle();

        expect(copied, isNotNull);
        expect(copied, contains('Complete Quick Routine'));
        expect(copied, contains('Quick (~3 min daily) routine'));
        expect(copied, contains('Quick cleanse, moisturize & SPF'));
        expect(copied, contains('Deep scalp & product-buildup rinse'));
        expect(copied, contains('Blade, trimmer & brush deep clean'));
        expect(
          copied,
          contains(
            'Consolidated: Daily cleanse & SPF moisturize — Combined into one 1-minute step to fit your Quick budget.',
          ),
        );
        expect(
          copied,
          contains(
            'Omitted (Quick budget): Daily hair styling — Daily hair styling is omitted under the Quick (2–3 minute) budget when all four focus areas are selected.',
          ),
        );
        expect(
          copied,
          contains(
            'Omitted (safety): Weekly exfoliation — Omitted because you noted an active retinoid/retinol.',
          ),
        );
        expect(copied, contains('Routine adjustments applied:'));
        expect(
          copied,
          contains(
            'General cosmetic grooming guidance only — not medical advice.',
          ),
        );
      },
    );

    testWidgets(
      'C. Legacy compatibility and malformed optional adjustment data do not crash',
      (tester) async {
        String? copied;
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(SystemChannels.platform, (call) async {
              if (call.method == 'Clipboard.setData') {
                copied = (call.arguments as Map)['text'] as String?;
              }
              return null;
            });

        // 1. Saved grooming record without budgetAdjustments or limitationNote
        final withoutDisclosures = SavedLookItem(
          id: 'saved-groom-legacy-1',
          title: 'Older Grooming Routine',
          sourceContext: 'grooming',
          snapshot: const {
            'advisorKind': 'grooming',
            'description': 'Simple daily wash.',
            'groomingAdvisorSnapshot': {
              'dailySteps': [
                {'title': 'Cleanse', 'instructions': 'Use mild cleanser.'},
              ],
              'safetyDisclaimer': 'Non-medical guidance.',
            },
          },
          createdAt: DateTime(2026, 12, 10),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: withoutDisclosures),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Older Grooming Routine'), findsOneWidget);
        expect(find.text('Cleanse'), findsOneWidget);
        expect(find.text('Non-medical guidance.'), findsOneWidget);
        expect(
          find.byKey(const Key('saved_grooming_disclosure_card')),
          findsNothing,
        );

        // 2. Malformed optional adjustment data & unknown future kind
        final malformed = SavedLookItem(
          id: 'saved-groom-malformed-1',
          title: 'Malformed Grooming Routine',
          sourceContext: 'grooming',
          snapshot: const {
            'advisorKind': 'grooming',
            'description': 'Routine with mixed adjustment entries.',
            'groomingAdvisorSnapshot': {
              'dailySteps': [
                {'title': 'Wash', 'instructions': 'Rinse face.'},
              ],
              'budgetAdjustments': [
                'not-a-map',
                123,
                {'kind': 42, 'title': null, 'reason': null},
                {
                  'kind': 'futureAdjustmentKind',
                  'title': 'Evening step',
                  'reason': 'Adjusted for future rule.',
                },
              ],
              'limitationNote': 999,
            },
          },
          createdAt: DateTime(2026, 12, 19),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: malformed),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Malformed Grooming Routine'), findsOneWidget);
        expect(
          find.textContaining(
            'Routine adjustment: Evening step — Adjusted for future rule.',
          ),
          findsOneWidget,
        );

        await tester.ensureVisible(
          find.byKey(const Key('saved_look_share_button')),
        );
        await tester.tap(find.byKey(const Key('saved_look_share_button')));
        await tester.pumpAndSettle();
        expect(
          copied,
          contains(
            'Routine adjustment: Evening step — Adjusted for future rule.',
          ),
        );
      },
    );

    test(
      'D. Quick budget with all 4 focus areas omits hair_daily_style as omittedForTimeBudget',
      () {
        final res = GroomingAdvisorEngine.generate(
          focusAreas: GroomingFocusArea.values.toSet(),
          skinType: SkinTypeOption.normal,
          skinConcerns: const {},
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

        final hairAdj = res.budgetAdjustments.firstWhere(
          (a) =>
              a.focusArea == GroomingFocusArea.hairCare &&
              a.title == 'Daily hair styling',
        );
        expect(
          hairAdj.kind,
          equals(GroomingAdjustmentKind.omittedForTimeBudget),
        );
        expect(hairAdj.reason.toLowerCase(), contains('omitted'));
        expect(hairAdj.reason.toLowerCase(), isNot(contains('deferred')));

        expect(res.summary.toLowerCase(), isNot(contains('deferred')));
        expect(res.limitationNote?.toLowerCase(), isNot(contains('deferred')));
        expect(
          res.knownInfo.join(' ').toLowerCase(),
          isNot(contains('deferred')),
        );
      },
    );

    test(
      'E. Other Quick combinations stay <= 3 daily mins and Balanced/Thorough remain unchanged',
      () {
        final all = GroomingFocusArea.values.toList();
        for (var mask = 1; mask < (1 << all.length); mask++) {
          final subset = <GroomingFocusArea>{};
          for (var i = 0; i < all.length; i++) {
            if ((mask & (1 << i)) != 0) subset.add(all[i]);
          }
          final res = GroomingAdvisorEngine.generate(
            focusAreas: subset,
            skinType: SkinTypeOption.normal,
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
            reason: subset.toString(),
          );

          if (subset.length < 4 &&
              subset.contains(GroomingFocusArea.hairCare)) {
            expect(
              res.dailySteps.map((s) => s.id),
              contains('hair_daily_style'),
              reason: subset.toString(),
            );
          }
        }

        for (final budget in [
          GroomingTimeBudget.balanced,
          GroomingTimeBudget.thorough,
        ]) {
          final res = GroomingAdvisorEngine.generate(
            focusAreas: GroomingFocusArea.values.toSet(),
            skinType: SkinTypeOption.normal,
            skinConcerns: const {},
            existingProducts: '',
            sensitivities: const {ProductSensitivityOption.noneKnown},
            currentRoutine: CurrentRoutineLevel.basic,
            availableTime: budget,
            budgetTier: GroomingBudgetTier.flexible,
            preferencesNote: '',
          );
          expect(res.dailySteps.map((s) => s.id), contains('hair_daily_style'));
          expect(
            res.weeklySteps.map((s) => s.id),
            contains('hair_weekly_condition'),
          );
          expect(
            res.monthlySteps.map((s) => s.id),
            contains('monthly_trim_check'),
          );
          expect(res.budgetAdjustments, isEmpty);
        }
      },
    );

    test('F. skin_routine visual metadata includes skin_daily_essentials', () {
      final skinRoutine = GroomingVisualLibrary.byId('skin_routine');
      expect(skinRoutine, isNotNull);
      expect(
        skinRoutine!.relatedStepIds,
        containsAll([
          'skin_cleanse',
          'skin_moisturize_spf',
          'skin_daily_essentials',
        ]),
      );
    });
  });
}
