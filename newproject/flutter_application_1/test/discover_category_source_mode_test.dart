import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('Source-sensitive category candidate & ranking rules', () {
    const partialCtx = UserPersonalizationContextSummary(
      isGuest: false,
      preferredColors: ['Warm neutrals'],
      preferredFits: ['Relaxed'],
      preferredOccasions: ['Interview'],
      styleType: 'Minimal',
      hasWardrobe: true,
      ownedCategories: ['Clothing'],
    );

    const sparseCtx = UserPersonalizationContextSummary(
      isGuest: false,
      preferredOccasions: ['Interview'],
      hasWardrobe: false,
    );

    for (final (label, category) in [
      ('Hair', Category.hair),
      ('Clothing', Category.clothing),
      ('Sneakers', Category.footwear),
      ('Beards', Category.beard),
    ]) {
      test(
        '$label: Trending ignores personalization; For You ranks strictly within trending $label pool',
        () {
          final trendingPool = discover(
            category: category,
            mode: DiscoveryMode.trending,
            personalizationContext: partialCtx,
            isGuest: false,
          );
          final trendingUnpersonalized = discover(
            category: category,
            mode: DiscoveryMode.trending,
          );

          // Trending must ignore personalization context completely.
          expect(
            trendingPool.map((e) => e.id).toList(),
            trendingUnpersonalized.map((e) => e.id).toList(),
          );
          expect(trendingPool.every((e) => e.category == category), isTrue);

          final personalized = discover(
            category: category,
            mode: DiscoveryMode.forYou,
            personalizationContext: partialCtx,
            isGuest: false,
          );

          // For You cannot introduce non-trending or cross-category items.
          final trendingIds = trendingPool.map((e) => e.id).toSet();
          expect(personalized.map((e) => e.id).toSet(), trendingIds);
          expect(personalized.every((e) => e.category == category), isTrue);
        },
      );
    }

    test('Guest For You does not fabricate suitability or reorder results', () {
      final trending = discover(
        category: Category.hair,
        mode: DiscoveryMode.trending,
      );
      final guestForYou = discover(
        category: Category.hair,
        mode: DiscoveryMode.forYou,
        personalizationContext: const UserPersonalizationContextSummary(
          isGuest: true,
          preferredColors: ['Warm neutrals'],
        ),
        isGuest: true,
      );

      expect(
        guestForYou.map((e) => e.id).toList(),
        trending.map((e) => e.id).toList(),
      );
      for (final entry in guestForYou) {
        expect(
          realRelevanceReasons(
            entry,
            const UserPersonalizationContextSummary(isGuest: true),
          ),
          isEmpty,
        );
      }
    });

    test('Sparse user ranks using only real known signals', () {
      final sparseResults = discover(
        category: Category.clothing,
        mode: DiscoveryMode.forYou,
        personalizationContext: sparseCtx,
        isGuest: false,
      );
      expect(sparseResults, isNotEmpty);
      expect(sparseResults.every((e) => e.category == Category.clothing), isTrue);
      for (final entry in sparseResults) {
        final reasons = realRelevanceReasons(entry, sparseCtx);
        expect(
          reasons.every((r) => r.contains('occasion')),
          isTrue,
        );
      }
    });

    test('Search and filters stay scoped to the active category and mode', () {
      final session = DiscoverySession()
        ..openEntryPoint(
          DiscoverCategoryEntryPoint.hairstyles,
          sourceMode: DiscoveryMode.forYou,
          personalizationContext: partialCtx,
          isGuest: false,
        );

      session.search('fade');
      final searched = session.results;
      expect(searched.every((e) => e.category == Category.hair), isTrue);
      expect(session.mode, DiscoveryMode.forYou);
    });
  });

  group('DiscoverCategoryScreen UI has no inner Trending | For You toggle', () {
    testWidgets('Trending -> Hair renders trending mode with no switcher chips', (
      tester,
    ) async {
      final session = DiscoverySession();
      await tester.pumpWidget(
        MaterialApp(
          home: DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.hairstyles,
            session: session,
            sourceMode: DiscoveryMode.trending,
            isGuest: true,
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(session.mode, DiscoveryMode.trending);
      expect(find.widgetWithText(ChoiceChip, 'Trending'), findsNothing);
      expect(find.widgetWithText(ChoiceChip, 'For You'), findsNothing);
      expect(find.textContaining('Sample profile'), findsNothing);
    });

    testWidgets(
      'For You -> Hair renders real context traits and no inner switcher',
      (tester) async {
        final session = DiscoverySession();
        const ctx = UserPersonalizationContextSummary(
          isGuest: false,
          preferredColors: ['Warm neutrals'],
          preferredOccasions: ['Interview'],
        );

        await tester.pumpWidget(
          MaterialApp(
            home: DiscoverCategoryScreen(
              entryPoint: DiscoverCategoryEntryPoint.hairstyles,
              session: session,
              sourceMode: DiscoveryMode.forYou,
              personalizationContext: ctx,
              isGuest: false,
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(session.mode, DiscoveryMode.forYou);
        expect(find.widgetWithText(ChoiceChip, 'Trending'), findsNothing);
        expect(find.widgetWithText(ChoiceChip, 'For You'), findsNothing);
        expect(find.textContaining('Sample profile'), findsNothing);
        expect(
          find.textContaining('selected for your style'),
          findsOneWidget,
        );
      },
    );

    testWidgets(
      'For You -> Hair as guest shows neutral trending wording and no traits',
      (tester) async {
        final session = DiscoverySession();
        await tester.pumpWidget(
          MaterialApp(
            home: DiscoverCategoryScreen(
              entryPoint: DiscoverCategoryEntryPoint.hairstyles,
              session: session,
              sourceMode: DiscoveryMode.forYou,
              isGuest: true,
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.textContaining('selected for your style'), findsNothing);
        expect(find.textContaining('Sample profile'), findsNothing);
      },
    );

    for (final width in [320.0, 360.0, 390.0, 430.0]) {
      testWidgets('No horizontal overflow at ${width.toInt()}px', (tester) async {
        tester.view.physicalSize = Size(width, 844);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        final session = DiscoverySession();
        await tester.pumpWidget(
          MaterialApp(
            home: DiscoverCategoryScreen(
              entryPoint: DiscoverCategoryEntryPoint.hairstyles,
              session: session,
              sourceMode: DiscoveryMode.forYou,
              personalizationContext: const UserPersonalizationContextSummary(
                isGuest: false,
                preferredColors: ['Warm neutrals'],
                preferredFits: ['Relaxed'],
              ),
              isGuest: false,
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
      });
    }
  });
}
