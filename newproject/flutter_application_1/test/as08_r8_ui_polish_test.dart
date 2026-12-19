import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_routine_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';

void main() {
  group('AS08-R8 — Final UI Accessibility and Dark-Mode Polish', () {
    SavedLookItem buildSavedGroomingLook() {
      return SavedLookItem(
        id: 'saved-groom-r8-1',
        title: 'Complete Quick Routine',
        sourceContext: 'grooming',
        snapshot: const {
          'advisorKind': 'grooming',
          'description':
              'Quick (~3 min daily) routine covering skin care, beard care, and daily hygiene.',
          'groomingAdvisorSnapshot': {
            'focusAreas': ['Skin care', 'Beard care'],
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
            'safetyDisclaimer':
                'General cosmetic grooming guidance only — not medical advice.',
          },
        },
        createdAt: DateTime(2026, 12, 19),
      );
    }

    testWidgets(
      'Finding 1: SavedLookDetailsScreen step Frequency/Category use theme-aware secondaryColor in light & dark mode',
      (tester) async {
        final look = buildSavedGroomingLook();

        // Light mode: preserves FansivibeColors.textSecondary
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: look),
          ),
        );
        await tester.pumpAndSettle();

        final lightFreq = tester.widget<Text>(
          find.text('Frequency: Daily (morning)'),
        );
        final lightCat = tester.widget<Text>(
          find.text('Category: Gentle cleanser + SPF moisturizer'),
        );
        expect(lightFreq.style?.color, FansivibeColors.textSecondary);
        expect(lightCat.style?.color, FansivibeColors.textSecondary);

        // Dark mode: uses theme.colorScheme.onSurfaceVariant
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.darkTheme,
            home: SavedLookDetailsScreen(look: look),
          ),
        );
        await tester.pumpAndSettle();

        final expectedDarkSecondary =
            FansivibeTheme.darkTheme.colorScheme.onSurfaceVariant;
        for (final label in [
          'Frequency: Daily (morning)',
          'Category: Gentle cleanser + SPF moisturizer',
          'Frequency: 1x per week',
          'Category: Balancing shampoo + conditioner',
          'Frequency: 1x per month',
          'Category: Blade brush + clipper oil',
        ]) {
          final textWidget = tester.widget<Text>(find.text(label));
          expect(
            textWidget.style?.color,
            expectedDarkSecondary,
            reason: 'Dark-mode color mismatch for "$label"',
          );
        }

        // Real dark theme (Brightness.dark) with distinct onSurfaceVariant proves theme-aware lookup
        const customDarkSecondary = Color(0xFFB0BEC5);
        final customDarkTheme = ThemeData.dark(useMaterial3: true).copyWith(
          colorScheme: const ColorScheme.dark(
            onSurfaceVariant: customDarkSecondary,
          ),
        );
        await tester.pumpWidget(
          MaterialApp(
            key: const ValueKey('custom_dark_theme'),
            theme: customDarkTheme,
            home: SavedLookDetailsScreen(look: look),
          ),
        );
        await tester.pumpAndSettle();

        for (final label in [
          'Frequency: Daily (morning)',
          'Category: Gentle cleanser + SPF moisturizer',
          'Frequency: 1x per week',
          'Category: Balancing shampoo + conditioner',
          'Frequency: 1x per month',
          'Category: Blade brush + clipper oil',
        ]) {
          final textWidget = tester.widget<Text>(find.text(label));
          expect(
            textWidget.style?.color,
            customDarkSecondary,
            reason: '"$label" must follow theme.colorScheme.onSurfaceVariant',
          );
        }
      },
    );

    testWidgets(
      'Finding 2: GroomingAdvisorRoutineScreen disclosure card respects OS text scaling (100%, 165%, 200%) without overflow at 320/390/430px',
      (tester) async {
        final controller = GroomingAdvisorController();
        addTearDown(controller.dispose);
        for (final area in GroomingFocusArea.values) {
          if (!controller.focusAreas.contains(area)) {
            controller.toggleFocusArea(area);
          }
        }
        controller.selectSkinType(SkinTypeOption.normal);
        controller.selectAvailableTime(GroomingTimeBudget.quick);
        await controller.generateRoutine();

        const widths = [320.0, 390.0, 430.0];
        const scales = [1.0, 1.65, 2.0];

        for (final width in widths) {
          for (final scale in scales) {
            tester.view.physicalSize = Size(width, 844);
            tester.view.devicePixelRatio = 1.0;
            addTearDown(tester.view.resetPhysicalSize);

            await tester.pumpWidget(
              MediaQuery(
                data: MediaQueryData(
                  size: Size(width, 844),
                  textScaler: TextScaler.linear(scale),
                ),
                child: MaterialApp(
                  theme: width == 320
                      ? FansivibeTheme.darkTheme
                      : FansivibeTheme.lightTheme,
                  home: GroomingAdvisorRoutineScreen(controller: controller),
                ),
              ),
            );
            await tester.pumpAndSettle();

            expect(
              tester.takeException(),
              isNull,
              reason: 'Overflow or exception at width=$width, scale=$scale',
            );

            final cardFinder = find.byKey(
              const Key('grooming_routine_disclosure_card'),
            );
            expect(cardFinder, findsOneWidget);

            // Verify Text.rich is used (not raw RichText with TextScaler.noScaling)
            final richTextInCard = find.descendant(
              of: cardFinder,
              matching: find.byWidgetPredicate(
                (w) => w is Text && w.textSpan != null,
              ),
            );
            expect(
              richTextInCard,
              findsWidgets,
              reason:
                  'Disclosure card must render adjustment entries with Text.rich',
            );

            final renderedRichTexts = tester.widgetList<RichText>(
              find.descendant(of: cardFinder, matching: find.byType(RichText)),
            );
            for (final rt in renderedRichTexts) {
              expect(
                rt.textScaler,
                TextScaler.linear(scale),
                reason:
                    'Disclosure card text must respect TextScaler.linear($scale)',
              );
            }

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
          }
        }
      },
    );
  });
}
