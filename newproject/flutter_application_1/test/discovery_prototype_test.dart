import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../tool/discovery_prototype/browse.dart';
import '../tool/discovery_prototype/catalogue.dart';
import '../tool/discovery_prototype/detail.dart';
import '../tool/discovery_prototype/session.dart';
import '../tool/ui04a_discovery.dart';

Widget harness(Widget child) => MaterialApp(home: child);

Future<void> tapLabel(WidgetTester tester, String label) async {
  final labels = find.text(label);
  if (labels.evaluate().isEmpty) {
    final scroll = find
        .byWidgetPredicate(
          (widget) =>
              widget is Scrollable &&
              widget.axisDirection == AxisDirection.down,
        )
        .last;
    await tester.scrollUntilVisible(
      labels,
      220,
      scrollable: scroll,
      maxScrolls: 15,
    );
  }
  final target = labels.last;
  await tester.ensureVisible(target);
  await tester.pumpAndSettle();
  await tester.tap(target);
  await tester.pumpAndSettle();
}

void usePhone(WidgetTester tester) {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = const Size(390, 844);
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

void main() {
  test(
    'catalogue has 57 distinct entities with valid relationships and groups',
    () {
      expect(catalogue.length, 57);
      expect(entriesById.length, catalogue.length);
      expect(
        Category.values.map(
          (category) => catalogue.where((e) => e.category == category).length,
        ),
        [12, 8, 6, 6, 5, 8, 6, 6],
      );
      for (final entry in catalogue) {
        expect(
          entry.attributes.length,
          greaterThanOrEqualTo(2),
          reason: entry.id,
        );
        expect(
          entry.collections.every(entry.category.collections.contains),
          isTrue,
          reason: entry.id,
        );
        for (final link in [
          ...entry.related,
          ...entry.variations,
          ...entry.pieces.map((piece) => piece.id),
          ...entry.pieces.map((piece) => piece.alternative).whereType<String>(),
        ]) {
          expect(entriesById[link], isNotNull, reason: '${entry.id} → $link');
          expect(link, isNot(entry.id), reason: entry.id);
        }
        for (final variation in entry.variations) {
          expect(entriesById[variation]!.category, entry.category);
        }
      }
      expect(entriesById['interview-ready']!.pieces.map((p) => p.id), [
        'french-crop',
        'boxed-beard',
        'morning-care',
        'effortless',
        'brown-loafers',
        'leather-watch',
      ]);
      expect(entriesById['morning-care']!.kind, ReferenceKind.routine);
      expect(entriesById['gentle-cleanser']!.kind, ReferenceKind.productType);
    },
  );

  test('everyday search and OR within dimensions and AND between them', () {
    for (final (query, expected) in [
      ('low-maintenance haircut', 'french-crop'),
      ('short sides and long top', 'undercut'),
      ('haircut without gel', 'buzz'),
      ('interview outfit', 'effortless'),
      ('neutral colour outfit', 'effortless'),
      ('relaxed-fit shirt', 'oxford-shirt'),
      ('shoes for smart casual', 'brown-loafers'),
      ('short beard', 'boxed-beard'),
    ]) {
      expect(
        discover(query: query).map((e) => e.id),
        contains(expected),
        reason: query,
      );
    }
    final filtered = discover(
      category: Category.hair,
      filters: {
        'Top length': {'Short', 'Medium'},
        'Maintenance': {'Low'},
      },
    );
    expect(filtered.map((item) => item.id), [
      'french-crop',
      'tapered-crop',
      'caesar',
      'crew-cut',
    ]);
    expect(
      discover(
        category: Category.hair,
        collection: 'Fades & Tapers',
      ).every((entry) => entry.collections.contains('Fades & Tapers')),
      isTrue,
    );
    expect(discover(query: 'xyz invalid'), isEmpty);
    expect(filterOptions(Category.footwear)['Verified price'], isEmpty);
  });

  test(
    'sample ranking is deterministic and cannot override explicit choices',
    () {
      final trending = discover();
      final ranked = discover(mode: DiscoveryMode.forYou);
      expect(ranked.first.id, isNot(trending.first.id));
      expect(relevance(ranked.first), isNotEmpty);
      expect(discover(mode: DiscoveryMode.forYou, sample: false), trending);
      expect(
        discover(
          mode: DiscoveryMode.forYou,
          category: Category.beard,
          filters: {
            'Length': {'Long'},
          },
        ).map((e) => e.id),
        ['full-beard'],
      );
      expect(
        discover(
          mode: DiscoveryMode.forYou,
          query: 'interview outfit',
        ).map((e) => e.id),
        contains('effortless'),
      );
    },
  );

  test('saved entities and barber references are isolated per session', () {
    final first = DiscoverySession();
    final second = DiscoverySession();
    addTearDown(first.dispose);
    addTearDown(second.dispose);
    first.toggleSave('french-crop');
    first.toggleSave('effortless');
    first.toggleReference('boxed-beard');
    expect(first.saved.map((entry) => entry.id), ['french-crop', 'effortless']);
    expect(first.references.single.id, 'boxed-beard');
    expect(second.saved, isEmpty);
    first.toggleSave('french-crop');
    expect(first.isSaved('french-crop'), isFalse);
    expect(first.hasReference('boxed-beard'), isTrue);
    expect(entriesById['effortless']!.pieces.map(wardrobeStatus), [
      Requirement.owned,
      Requirement.missing,
      Requirement.similar,
      Requirement.owned,
    ]);
  });

  testWidgets(
    'Hair collection, detail, variations and back preserve browse state',
    (tester) async {
      usePhone(tester);
      final session = DiscoverySession()..selectCategory(Category.hair);
      await tester.pumpWidget(harness(DiscoveryBrowse(session: session)));
      await tapLabel(tester, 'Crops & Fringes');
      await tester.scrollUntilVisible(
        find.byType(TextField),
        -240,
        scrollable: find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
            )
            .first,
      );
      await tester.enterText(find.byType(TextField), 'low-maintenance haircut');
      await tester.pumpAndSettle();
      await tapLabel(tester, 'Textured French Crop');
      expect(find.byType(EntryDetail), findsOneWidget);
      await tester.tap(find.byTooltip('Next reference image'));
      await tester.pumpAndSettle();
      expect(
        find.text('Separate French crop reference example'),
        findsOneWidget,
      );
      await tapLabel(tester, 'Things to consider');
      expect(find.textContaining('Cowlicks, curl shrinkage'), findsOneWidget);
      await tapLabel(tester, 'Soft Caesar');
      expect(
        find.text(
          'A short, even fringe paired with a less exposed side profile.',
        ),
        findsOneWidget,
      );
      await tester.pageBack();
      await tester.pumpAndSettle();
      await tester.pageBack();
      await tester.pumpAndSettle();
      expect(session.category, Category.hair);
      expect(session.collection, 'Crops & Fringes');
      expect(session.query, 'low-maintenance haircut');
      expect(find.text('Textured French Crop'), findsOneWidget);
    },
  );

  testWidgets('filter sheet changes the count and clearing restores results', (
    tester,
  ) async {
    final session = DiscoverySession()..selectCategory(Category.hair);
    await tester.pumpWidget(harness(DiscoveryBrowse(session: session)));
    await tester.tap(find.byTooltip('Filters'));
    await tester.pumpAndSettle();
    await tapLabel(tester, 'Short');
    await tapLabel(tester, 'Show 3 results');
    expect(session.filters['Top length'], {'Short'});
    expect(find.text('3 results'), findsOneWidget);
    expect(find.text('Soft Layered Flow'), findsNothing);
    await tester.tap(find.byTooltip('Filters applied'));
    await tester.pumpAndSettle();
    await tapLabel(tester, 'Clear filters');
    await tapLabel(tester, 'Show 12 results');
    expect(session.filters, isEmpty);
  });

  testWidgets('barber reference copies practical text and saves locally', (
    tester,
  ) async {
    final session = DiscoverySession();
    String? copied;
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      (call) async {
        if (call.method == 'Clipboard.setData') {
          copied = (call.arguments as Map)['text'] as String;
        }
        return null;
      },
    );
    addTearDown(
      () => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
        SystemChannels.platform,
        null,
      ),
    );
    await tester.pumpWidget(
      harness(
        EntryDetail(
          session: session,
          entry: entriesById['french-crop']!,
          origin: 'Discovery',
        ),
      ),
    );
    await tapLabel(tester, 'Barber reference');
    await tapLabel(tester, 'Copy instructions');
    expect(
      copied,
      allOf(contains('Textured French Crop'), contains('before cutting')),
    );
    await tapLabel(tester, 'Save reference');
    expect(session.hasReference('french-crop'), isTrue);
  });

  testWidgets(
    'outfit exact component and recreation distinguish owned pieces',
    (tester) async {
      usePhone(tester);
      final session = DiscoverySession();
      await tester.pumpWidget(
        harness(
          EntryDetail(
            session: session,
            entry: entriesById['effortless']!,
            origin: 'Discovery',
          ),
        ),
      );
      await tapLabel(tester, 'Relaxed Oxford Shirt');
      expect(
        find.text('A stable weave gives a relaxed shirt a clean outline.'),
        findsOneWidget,
      );
      await tester.pageBack();
      await tester.pumpAndSettle();
      await tapLabel(tester, 'Recreate this outfit');
      expect(find.textContaining('Missing essential'), findsOneWidget);
      expect(find.textContaining('Similar owned item'), findsOneWidget);
      await tapLabel(tester, 'Relaxed Oxford Shirt');
      await tapLabel(tester, 'Review selections');
      expect(find.text('Your recreation plan'), findsOneWidget);
    },
  );

  testWidgets('Full Look hands the selected entity and occasion to Stylist', (
    tester,
  ) async {
    usePhone(tester);
    final session = DiscoverySession();
    await tester.pumpWidget(
      harness(
        EntryDetail(
          session: session,
          entry: entriesById['interview-ready']!,
          origin: 'Discovery',
        ),
      ),
    );
    await tapLabel(tester, 'Personalize this look');
    expect(find.text('Interview Ready'), findsWidgets);
    expect(find.text('Occasion · Interview'), findsWidgets);
    expect(find.text('From Discovery'), findsOneWidget);
    expect(find.textContaining('planning for an interview'), findsOneWidget);
    await tapLabel(tester, 'Back to reference');
    await tapLabel(tester, 'Simple Morning Skin Care');
    expect(find.text('Grooming routine'), findsOneWidget);
    await tapLabel(tester, 'Gentle Cleanser Reference');
    expect(find.text('Generic product reference'), findsOneWidget);
  });

  testWidgets(
    'detail actions copy an outfit and open an exact similar garment',
    (tester) async {
      usePhone(tester);
      final session = DiscoverySession();
      String? copied;
      final messenger = tester.binding.defaultBinaryMessenger;
      messenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
        if (call.method == 'Clipboard.setData') {
          copied = (call.arguments as Map)['text'] as String;
        }
        return null;
      });
      addTearDown(
        () => messenger.setMockMethodCallHandler(SystemChannels.platform, null),
      );

      await tester.pumpWidget(
        harness(
          EntryDetail(
            session: session,
            entry: entriesById['effortless']!,
            origin: 'Discovery',
          ),
        ),
      );
      await tapLabel(tester, 'Copy outfit checklist');
      expect(
        copied,
        allOf(
          contains('Effortless Refinement'),
          contains('Watch: Leather-Strap Watch (optional)'),
        ),
      );
      await tapLabel(tester, 'Save outfit');
      expect(session.isSaved('effortless'), isTrue);
      expect(find.byTooltip('Unsave Effortless Refinement'), findsOneWidget);

      await tester.pumpWidget(
        harness(
          EntryDetail(
            key: const ValueKey('oxford-shirt'),
            session: session,
            entry: entriesById['oxford-shirt']!,
            origin: 'Discovery',
          ),
        ),
      );
      await tapLabel(tester, 'Find similar products');
      final target = find.descendant(
        of: find.byType(BottomSheet),
        matching: find.text('Cream Crewneck Tee'),
      );
      await tester.tap(target);
      await tester.pumpAndSettle();
      expect(
        find.text('A plain crew neckline makes a quiet base layer.'),
        findsOneWidget,
      );
    },
  );

  testWidgets('Saved reopens and removes different categories', (tester) async {
    final session = DiscoverySession()
      ..toggleSave('effortless')
      ..toggleSave('boxed-beard');
    await tester.pumpWidget(harness(SavedInspiration(session: session)));
    await tapLabel(tester, 'Short Boxed Beard');
    await tester.tap(find.byTooltip('Unsave Short Boxed Beard').last);
    await tester.pumpAndSettle();
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('Short Boxed Beard'), findsNothing);
    expect(find.text('Effortless Refinement'), findsOneWidget);
  });

  testWidgets(
    'primary and secondary references use ordered category sections at 320 px',
    (tester) async {
      usePhone(tester);
      tester.view.physicalSize = const Size(320, 740);
      tester.platformDispatcher.textScaleFactorTestValue = 1.25;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      final session = DiscoverySession();
      const templates = [
        (
          ['french-crop', 'tapered-crop'],
          'Top length',
          'Know your hairstyle',
          'Similar hairstyles',
        ),
        (
          ['effortless', 'city-layers'],
          'Silhouette',
          'Outfit breakdown',
          'Similar outfits',
        ),
        (
          ['boxed-beard', 'stubble'],
          'Coverage',
          'Understanding the shape',
          'Related beard styles',
        ),
        (
          ['morning-care', 'wash-day'],
          'Steps',
          'Routine breakdown',
          'Personalize your routine',
        ),
        (
          ['gentle-cleanser', 'body-wash'],
          'Product type',
          'Product knowledge',
          'Related routines',
        ),
        (
          ['interview-ready', 'work-ready'],
          'Climate',
          'Appearance components',
          'Preparation checklist',
        ),
        (
          ['oxford-shirt', 'wool-coat'],
          'Garment type',
          'How to style it',
          'Similar garments',
        ),
        (
          ['brown-loafers', 'plain-oxfords'],
          'Closure',
          'Style it with',
          'Similar footwear',
        ),
        (
          ['leather-watch', 'round-frames'],
          'Material',
          'How it complements your look',
          'Related accessories',
        ),
      ];
      for (final (ids, attribute, firstSection, laterSection) in templates) {
        for (final id in ids) {
          await tester.pumpWidget(
            harness(
              EntryDetail(
                key: ValueKey(id),
                session: session,
                entry: entriesById[id]!,
                origin: 'Discovery',
              ),
            ),
          );
          await tester.pumpAndSettle();
          final label = id == 'leather-watch'
              ? 'Strap'
              : id == 'round-frames'
              ? 'Frame material'
              : attribute;
          final details = find.text(label);
          final scroll = find
              .byWidgetPredicate(
                (widget) =>
                    widget is Scrollable &&
                    widget.axisDirection == AxisDirection.down,
              )
              .first;
          await tester.scrollUntilVisible(details, 250, scrollable: scroll);
          final first = find.text(firstSection);
          final later = find.text(laterSection);
          await tester.scrollUntilVisible(first, 250, scrollable: scroll);
          await tester.pumpAndSettle();
          expect(
            tester.getTopLeft(first).dy,
            lessThan(tester.getTopLeft(later).dy),
            reason: id,
          );
          await tester.ensureVisible(later);
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull, reason: id);
        }
      }
    },
  );

  testWidgets(
    'See all opens the category and For You can use limited information',
    (tester) async {
      usePhone(tester);
      final semantics = tester.ensureSemantics();
      try {
        final session = DiscoverySession();
        await tester.pumpWidget(harness(DiscoveryBrowse(session: session)));
        await tapLabel(tester, 'For You');
        expect(find.text('Avery is planning for an interview.'), findsWidgets);
        await tapLabel(tester, 'Trending');
        final seeAll = find.bySemanticsLabel('See all Hair');
        await tester.ensureVisible(seeAll);
        await tester.pumpAndSettle();
        await tester.tap(seeAll);
        await tester.pumpAndSettle();
        expect(session.category, Category.hair);
        await tapLabel(tester, 'For You');
        expect(session.mode, DiscoveryMode.forYou);
        expect(find.textContaining('Sample profile'), findsOneWidget);
        await tester.tap(find.byTooltip('Change sample profile'));
        await tester.pumpAndSettle();
        await tapLabel(tester, 'Explore with limited information');
        expect(session.sample, isFalse);
        expect(find.textContaining('Limited information'), findsOneWidget);
      } finally {
        semantics.dispose();
      }
    },
  );

  testWidgets('error retry and empty search recover', (tester) async {
    final session = DiscoverySession();
    await tester.pumpWidget(
      harness(DiscoveryBrowse(session: session, initial: DemoState.error)),
    );
    await tapLabel(tester, 'Try again');
    expect(find.text('Effortless Refinement'), findsWidgets);
    await tester.enterText(find.byType(TextField), 'xyz nonsense');
    await tester.pumpAndSettle();
    expect(find.text('No matching references'), findsOneWidget);
    await tapLabel(tester, 'Clear selections');
    expect(session.results.length, 57);
  });

  testWidgets(
    'five-tab shell and category/detail remain usable at five widths',
    (tester) async {
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final session = DiscoverySession()..selectCategory(Category.hair);
      await tester.pumpWidget(DiscoveryPrototype(session: session));
      tester.platformDispatcher.textScaleFactorTestValue = 1.25;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      for (final width in [320.0, 360.0, 390.0, 412.0, 430.0]) {
        tester.view.physicalSize = Size(width, 844);
        await tester.pumpAndSettle();
        expect(find.byType(NavigationBar), findsOneWidget);
        expect(find.text('Textured French Crop'), findsOneWidget);
        expect(tester.takeException(), isNull, reason: 'width $width');
      }
    },
  );
}
