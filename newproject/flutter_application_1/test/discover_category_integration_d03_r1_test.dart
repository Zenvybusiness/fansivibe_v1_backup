import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_detail_screen.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_editorial_widgets.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

const bool _capture = bool.fromEnvironment('D03_R1_CAPTURE');

Future<T> _withMockHttp<T>(Future<T> Function() body) => http.runWithClient(
  body,
  () => MockClient(
    (_) async => http.Response(
      '{"items":[{"id":"look_1","title":"Effortless Refinement","description":"Minimal tailoring","matchScore":92,"reasons":["Clean lines"]}],"has_more":false,"next_cursor":null,"looks":[]}',
      200,
    ),
  ),
);

void _usePhone(WidgetTester tester, {double width = 390, double height = 844}) {
  tester.view.devicePixelRatio = 1.0;
  tester.view.physicalSize = Size(width, height);
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

Future<void> _captureBoundary(
  WidgetTester tester,
  GlobalKey key,
  String filename,
) async {
  if (!_capture) return;
  await tester.pumpAndSettle();
  await tester.runAsync(() async {
    final boundary =
        key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 2.0);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    final dir = Directory('../../docs/validation/D03_R1');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    await File(
      '${dir.path}/$filename',
    ).writeAsBytes(bytes!.buffer.asUint8List());
  });
}

Widget _wrapApp(
  Widget child, {
  ThemeMode themeMode = ThemeMode.light,
  double textScale = 1.0,
  GlobalKey? boundaryKey,
}) {
  Widget body = child;
  if (boundaryKey != null) {
    body = RepaintBoundary(key: boundaryKey, child: body);
  }
  return MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: FansivibeTheme.lightTheme,
    darkTheme: FansivibeTheme.darkTheme,
    themeMode: themeMode,
    builder: (context, inner) => MediaQuery(
      data: MediaQuery.of(
        context,
      ).copyWith(textScaler: TextScaler.linear(textScale)),
      child: inner!,
    ),
    home: body,
  );
}

void main() {
  test('taxonomy maps all 10 visible categories with unique imagery', () {
    expect(AppConfig.discoverCategoryExperienceEnabled, isTrue);
    expect(DiscoverCategoryEntryPoint.values.length, 10);
    final labels = DiscoverCategoryEntryPoint.values
        .map((e) => e.label)
        .toList();
    expect(labels, [
      'Clothing',
      'Sneakers',
      'Hairstyles',
      'Beards',
      'Accessories',
      'Outfits',
      'Grooming',
      'Bags',
      'Watches',
      'Jewelry',
    ]);
    final assets = DiscoverCategoryEntryPoint.values
        .map((e) => e.assetPath)
        .toSet();
    expect(
      assets.length,
      10,
      reason: 'Every category must have its own distinct image asset',
    );
  });

  test('strict category isolation across search, filters, and modes', () {
    // Sneakers must only return sneaker entries, never loafers/boots/oxfords.
    final sneakers = discover(
      category: DiscoverCategoryEntryPoint.sneakers.canonicalCategory,
      scopedCollection: DiscoverCategoryEntryPoint.sneakers.scopedCollection,
    );
    expect(sneakers, isNotEmpty);
    expect(sneakers.every((e) => e.collections.contains('Sneakers')), isTrue);
    expect(
      discover(
        category: Category.footwear,
        scopedCollection: 'Sneakers',
        query: 'loafers',
      ),
      isEmpty,
    );

    // Bags, Watches, Jewelry must remain strictly isolated within accessories.
    for (final point in [
      DiscoverCategoryEntryPoint.bags,
      DiscoverCategoryEntryPoint.watches,
      DiscoverCategoryEntryPoint.jewelry,
    ]) {
      final items = discover(
        category: point.canonicalCategory,
        scopedCollection: point.scopedCollection,
      );
      expect(items.length, greaterThanOrEqualTo(3), reason: point.label);
      expect(
        items.every((e) => e.collections.contains(point.scopedCollection)),
        isTrue,
        reason: point.label,
      );
      final opts = filterOptions(
        point.canonicalCategory,
        scopedCollection: point.scopedCollection,
      );
      expect(opts.values.every((v) => v.isNotEmpty), isTrue);
    }

    // Clothing must only return clothing entries.
    final clothing = discover(category: Category.clothing);
    expect(clothing.every((e) => e.category == Category.clothing), isTrue);

    // Hairstyles and Beards must remain strictly isolated.
    final hairs = discover(
      category: DiscoverCategoryEntryPoint.hairstyles.canonicalCategory,
    );
    expect(hairs, isNotEmpty);
    expect(hairs.every((e) => e.category == Category.hair), isTrue);

    final beards = discover(
      category: DiscoverCategoryEntryPoint.beards.canonicalCategory,
    );
    expect(beards, isNotEmpty);
    expect(beards.every((e) => e.category == Category.beard), isTrue);
  });

  testWidgets('flag off preserves existing Explore by Category tap', (
    tester,
  ) async {
    _usePhone(tester, width: 430, height: 932);
    await _withMockHttp(() async {
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(
            repository: DiscoverRepositoryImpl(),
            isEstablishedUser: false,
            enableCategoryExperience: false,
          ),
        ),
      );
      await tester.pumpAndSettle();

      final sneakersTile = find.text('Sneakers');
      await tester.ensureVisible(sneakersTile);
      await tester.tap(sneakersTile);
      await tester.pumpAndSettle();

      expect(find.byType(DiscoverCategoryScreen), findsNothing);
      expect(find.text('Explore by Category'), findsOneWidget);
    });
  });

  testWidgets(
    'relocated Trending Looks hero leads landing, preserves See All & card nav, and restores scroll',
    (tester) async {
      _usePhone(tester, width: 430, height: 932);
      final boundaryKey = GlobalKey();
      await AuthSession.saveSession('d03-r1-test-user');
      addTearDown(AuthSession.clearSession);

      await _withMockHttp(() async {
        await tester.pumpWidget(
          _wrapApp(
            DiscoverScreen(
              repository: DiscoverRepositoryImpl(),
              isEstablishedUser: false,
              enableCategoryExperience: true,
            ),
            boundaryKey: boundaryKey,
          ),
        );
        await tester.pumpAndSettle();

        // 1. No Layering Edit, Trending Looks, or SPOTLIGHT EDIT; Trending Now is sole heading (once).
        expect(find.text('The Layering Edit'), findsNothing);
        expect(find.text('Trending Looks'), findsNothing);
        expect(find.text('SPOTLIGHT EDIT'), findsNothing);
        expect(find.text('Trending Now'), findsOneWidget);
        expect(find.byType(SpotlightHeroCard), findsOneWidget);
        expect(find.text('Quiet Luxury'), findsOneWidget);

        // 2. Verify vertical order: tabs -> Trending Now -> SpotlightHeroCard -> Quick Actions -> Explore by Category.
        final tabsY = tester.getTopLeft(find.text('Trending')).dy;
        final trendingNowY = tester.getTopLeft(find.text('Trending Now')).dy;
        final heroCardY = tester.getTopLeft(find.byType(SpotlightHeroCard)).dy;
        final quickActionY = tester.getTopLeft(find.text('Style Battles')).dy;
        final categoryY = tester
            .getTopLeft(find.text('Explore by Category'))
            .dy;
        expect(trendingNowY, greaterThan(tabsY));
        expect(heroCardY, greaterThan(trendingNowY));
        expect(quickActionY, greaterThan(heroCardY));
        expect(categoryY, greaterThan(quickActionY));

        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-landing-hero-light.png',
        );

        // Featured card opens its matching Quiet Luxury / Effortless Refinement detail.
        await tester.tap(find.byType(SpotlightHeroCard));
        await tester.pumpAndSettle();
        expect(find.byType(EntryDetail), findsOneWidget);
        expect(find.text('Effortless Refinement'), findsOneWidget);
        await tester.pageBack();
        await tester.pumpAndSettle();
        expect(find.byType(EntryDetail), findsNothing);

        // Scroll landing page so Explore by Category is in view.
        final rail = find.text('Explore by Category');
        await tester.ensureVisible(rail);
        await tester.pumpAndSettle();

        final landingScrollable = tester.state<ScrollableState>(
          find
              .byWidgetPredicate(
                (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
              )
              .first,
        );
        final savedOffset = landingScrollable.position.pixels;
        expect(savedOffset, greaterThan(0));
        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-landing-light.png',
        );

        for (final point in DiscoverCategoryEntryPoint.values) {
          final tileFinder = find.text(point.label);
          if (tileFinder.evaluate().isEmpty) {
            final railScroll = find.byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.right,
            );
            await tester.scrollUntilVisible(
              tileFinder,
              150,
              scrollable: railScroll.first,
            );
          }
          await tester.ensureVisible(tileFinder);
          await tester.pumpAndSettle();
          final beforeTapOffset = landingScrollable.position.pixels;
          await tester.tap(tileFinder);
          await tester.pumpAndSettle();

          expect(find.byType(DiscoverCategoryScreen), findsOneWidget);
          expect(
            find.text(
              point.scopedCollection != null
                  ? point.label
                  : point.canonicalCategory.label,
            ),
            findsWidgets,
          );
          expect(find.text('Prototype fixture'), findsOneWidget);

          if (point == DiscoverCategoryEntryPoint.sneakers) {
            expect(find.text('Low-Profile Trainers'), findsOneWidget);
            expect(find.text('Brown Penny Loafers'), findsNothing);
            await _captureBoundary(
              tester,
              boundaryKey,
              'discover-sneakers-light.png',
            );
          }

          await tester.pageBack();
          await tester.pumpAndSettle();

          expect(find.byType(DiscoverCategoryScreen), findsNothing);
          expect(landingScrollable.position.pixels, beforeTapOffset);
        }
      });
    },
  );

  testWidgets(
    'Grooming navigates to Hair & Beard, Outfits to Full Looks, and detail works',
    (tester) async {
      _usePhone(tester);
      final boundaryKey = GlobalKey();
      final session = DiscoverySession();

      // 1. Grooming -> Hair -> Textured French Crop detail
      await tester.pumpWidget(
        _wrapApp(
          DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.grooming,
            session: session,
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Simple Morning Skin Care'), findsOneWidget);

      await tester.tap(find.text('Hair'));
      await tester.pumpAndSettle();
      expect(find.text('Textured French Crop'), findsOneWidget);
      await _captureBoundary(
        tester,
        boundaryKey,
        'discover-grooming-hair-light.png',
      );

      await tester.tap(find.text('Beard'));
      await tester.pumpAndSettle();
      expect(find.text('Short Boxed Beard'), findsOneWidget);

      // 2. Clothing pagination + detail view
      await tester.pumpWidget(
        _wrapApp(
          DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.clothing,
            session: session,
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      final showMore = find.text('Show more (2 remaining)');
      await tester.scrollUntilVisible(
        showMore,
        250,
        scrollable: find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
            )
            .last,
      );
      expect(showMore, findsOneWidget);
      await tester.ensureVisible(showMore);
      await tester.pumpAndSettle();
      await tester.tap(showMore);
      await tester.pumpAndSettle();
      expect(find.text('Show more (2 remaining)'), findsNothing);

      await tester.scrollUntilVisible(
        find.text('Relaxed Oxford Shirt'),
        -200,
        scrollable: find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
            )
            .last,
      );
      await tester.ensureVisible(find.text('Relaxed Oxford Shirt'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Relaxed Oxford Shirt'));
      await tester.pumpAndSettle();
      expect(find.byType(EntryDetail), findsOneWidget);
      await _captureBoundary(
        tester,
        boundaryKey,
        'discover-detail-clothing-light.png',
      );
    },
  );

  testWidgets(
    'empty search, unavailable recovery, dark theme, and 320px at 165% scale',
    (tester) async {
      // Dark theme capture on Watches
      _usePhone(tester);
      final boundaryKey = GlobalKey();
      final session = DiscoverySession();
      await tester.pumpWidget(
        _wrapApp(
          DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.watches,
            session: session,
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Leather-Strap Watch'), findsOneWidget);
      await _captureBoundary(tester, boundaryKey, 'discover-watches-dark.png');

      // Empty search isolation (no fallback results)
      await tester.enterText(find.byType(TextField), 'sneakers');
      await tester.pumpAndSettle();
      expect(find.text('No matching Watches references'), findsOneWidget);
      expect(find.text('Low-Profile Trainers'), findsNothing);
      await tester.tap(find.text('Clear selections'));
      await tester.pumpAndSettle();
      expect(find.text('Leather-Strap Watch'), findsOneWidget);

      // Unavailable state recovery
      session.setLoadState(DiscoverCategoryLoadState.unavailable);
      await tester.pumpAndSettle();
      expect(
        find.text('Couldn\u2019t load Watches references'),
        findsOneWidget,
      );
      await tester.tap(find.text('Try again'));
      await tester.pumpAndSettle();
      expect(find.text('Leather-Strap Watch'), findsOneWidget);

      // Compact 320px width at 165% text scaling
      _usePhone(tester, width: 320, height: 640);
      await tester.pumpWidget(
        _wrapApp(
          DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.outfits,
            session: session,
          ),
          textScale: 1.65,
        ),
      );
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.text('Effortless Refinement'),
        200,
        scrollable: find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
            )
            .last,
      );
      expect(find.text('Effortless Refinement'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Trending Now See All opens F02 Trending feed with filtering, pagination, save, empty state, and dark mode',
    (tester) async {
      _usePhone(tester, width: 430, height: 932);
      final boundaryKey = GlobalKey();
      await AuthSession.saveSession('d03-r1-trending-feed-test');
      addTearDown(AuthSession.clearSession);

      final darkTheme = ThemeData.from(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF1F4E3D),
          brightness: Brightness.dark,
        ),
        useMaterial3: true,
      );

      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (context, state) => RepaintBoundary(
              key: boundaryKey,
              child: DiscoverScreen(
                repository: DiscoverRepositoryImpl(),
                isEstablishedUser: false,
                enableCategoryExperience: true,
              ),
            ),
          ),
          GoRoute(
            path: '/daily-outfit',
            name: RouteNames.dailyOutfit,
            builder: (context, state) =>
                const Scaffold(body: Center(child: Text('Daily Outfit Route'))),
          ),
        ],
      );

      await _withMockHttp(() async {
        await tester.pumpWidget(
          MaterialApp.router(
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            darkTheme: darkTheme,
            themeMode: ThemeMode.dark,
            routerConfig: router,
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Trending Looks'), findsNothing);
        expect(find.text('SPOTLIGHT EDIT'), findsNothing);
        expect(find.text('Trending Now'), findsOneWidget);
        expect(find.byType(SpotlightHeroCard), findsOneWidget);

        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-landing-hero-dark.png',
        );

        // Tap SEE ALL -> opens Trending Now feed (NOT Daily Outfit Route)
        await tester.tap(find.text('SEE ALL \u2192').first);
        await tester.pumpAndSettle();
        expect(find.text('Daily Outfit Route'), findsNothing);
        expect(find.byType(DiscoverCategoryScreen), findsOneWidget);
        expect(find.text('Curated fixture'), findsOneWidget);

        // Pagination: Show more reveals additional references
        final downScrollable = find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
            )
            .last;
        final loadMore = find.textContaining('Show more');
        await tester.scrollUntilVisible(
          loadMore,
          250,
          scrollable: downScrollable,
        );
        await tester.ensureVisible(loadMore);
        await tester.pumpAndSettle();
        await tester.tap(loadMore);
        await tester.pumpAndSettle();
        expect(find.text('Show more (60 remaining)'), findsNothing);

        // Scroll back to top and filter by Footwear
        tester.state<ScrollableState>(downScrollable).position.jumpTo(0);
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Footwear').first);
        await tester.tap(find.text('Footwear').first);
        await tester.pumpAndSettle();
        expect(find.text('Low-Profile Trainers'), findsOneWidget);

        // Empty search does not substitute unrelated items
        await tester.enterText(find.byType(TextField), 'nonexistentxyz');
        await tester.pumpAndSettle();
        expect(
          find.text('No matching Trending Now references'),
          findsOneWidget,
        );
        await tester.tap(find.text('Clear selections'));
        await tester.pumpAndSettle();

        // Open item, save it, and navigate back to landing
        final trainersFinder = find.text('Low-Profile Trainers');
        await tester.scrollUntilVisible(
          trainersFinder,
          200,
          scrollable: downScrollable,
        );
        await tester.ensureVisible(trainersFinder);
        await tester.pumpAndSettle();
        await tester.tap(trainersFinder);
        await tester.pumpAndSettle();
        expect(find.byType(EntryDetail), findsOneWidget);
        await tester.tap(find.byTooltip('Save Low-Profile Trainers'));
        await tester.pumpAndSettle();
        expect(find.byTooltip('Unsave Low-Profile Trainers'), findsOneWidget);

        await tester.pageBack();
        await tester.pumpAndSettle();
        await tester.pageBack();
        await tester.pumpAndSettle();
        expect(find.byType(DiscoverCategoryScreen), findsNothing);
        expect(find.byType(SpotlightHeroCard), findsOneWidget);
      });
    },
  );

  testWidgets(
    'D03-R2: STYLIST ENSEMBLES stays visible across 0/1/multi/error backend feeds, opens outfit details & Outfits See All, saves locally, and supports dark + 320px',
    (tester) async {
      _usePhone(tester, width: 430, height: 932);
      final boundaryKey = GlobalKey();
      await AuthSession.saveSession('d03-r2-stylist-ensembles-test');
      LocalStorage.savedLookIds = [];
      addTearDown(() async {
        LocalStorage.savedLookIds = [];
        await AuthSession.clearSession();
      });

      final darkTheme = ThemeData.from(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF1F4E3D),
          brightness: Brightness.dark,
        ),
        useMaterial3: true,
      );

      for (final (label, statusCode, body) in [
        (
          'zero',
          200,
          '{"items":[],"has_more":false,"next_cursor":null,"looks":[]}',
        ),
        (
          'one',
          200,
          '{"items":[{"id":"look_1","title":"Backend Look One","description":"Catalog item","matchScore":90,"reasons":["Clean lines"]}],"has_more":false,"next_cursor":null,"looks":[]}',
        ),
        (
          'multi',
          200,
          '{"items":[{"id":"look_1","title":"Backend Look One","description":"Catalog item","matchScore":90,"reasons":["Clean lines"]},{"id":"look_2","title":"Backend Look Two","description":"Catalog item 2","matchScore":88,"reasons":["Tailored"]}],"has_more":false,"next_cursor":null,"looks":[]}',
        ),
        ('error', 500, '{"detail":"unavailable"}'),
      ]) {
        await http.runWithClient(() async {
          await tester.pumpWidget(
            _wrapApp(
              DiscoverScreen(
                key: ValueKey('feed-$label'),
                repository: DiscoverRepositoryImpl(),
                isEstablishedUser: false,
                enableCategoryExperience: true,
              ),
              boundaryKey: boundaryKey,
            ),
          );
          await tester.pumpAndSettle();

          final downScroll = find
              .byWidgetPredicate(
                (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
              )
              .first;
          final collectionTitle = find.text('Explore the collection');
          await tester.scrollUntilVisible(
            collectionTitle,
            250,
            scrollable: downScroll,
          );
          await tester.pumpAndSettle();

          expect(
            find.text('STYLIST ENSEMBLES'),
            findsOneWidget,
            reason: '$label feed must keep STYLIST ENSEMBLES visible',
          );
          expect(
            find.widgetWithText(EditorialLookCard, 'Urban Minimal'),
            findsOneWidget,
            reason: '$label feed must keep Urban Minimal visible',
          );
          expect(
            find.widgetWithText(EditorialLookCard, 'Modern Classics'),
            findsOneWidget,
            reason: '$label feed must keep Modern Classics visible',
          );
          await tester.scrollUntilVisible(
            find.text('CATALOG FEED'),
            250,
            scrollable: downScroll,
          );
          expect(find.text('CATALOG FEED'), findsOneWidget);
          if (label == 'one') {
            await tester.scrollUntilVisible(
              find.text('Backend Look One'),
              250,
              scrollable: downScroll,
            );
            expect(find.text('Backend Look One'), findsOneWidget);
          } else if (label == 'multi') {
            await tester.scrollUntilVisible(
              find.text('Backend Look One'),
              250,
              scrollable: downScroll,
            );
            expect(find.text('Backend Look One'), findsOneWidget);
            expect(find.text('Backend Look Two'), findsOneWidget);
          } else if (label == 'error') {
            await tester.scrollUntilVisible(
              find.text('Looks unavailable'),
              250,
              scrollable: downScroll,
            );
            expect(find.text('Looks unavailable'), findsOneWidget);
          }
        }, () => MockClient((_) async => http.Response(body, statusCode)));
      }

      // Full interaction, route, save, dark mode & 320px verification
      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (context, state) => RepaintBoundary(
              key: boundaryKey,
              child: DiscoverScreen(
                repository: DiscoverRepositoryImpl(),
                isEstablishedUser: false,
                enableCategoryExperience: true,
              ),
            ),
          ),
          GoRoute(
            path: '/daily-outfit',
            name: RouteNames.dailyOutfit,
            builder: (context, state) =>
                const Scaffold(body: Center(child: Text('Daily Outfit Route'))),
          ),
        ],
      );

      await _withMockHttp(() async {
        await tester.pumpWidget(
          MaterialApp.router(
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            darkTheme: darkTheme,
            themeMode: ThemeMode.light,
            routerConfig: router,
          ),
        );
        await tester.pumpAndSettle();

        final categoryHeader = find.text('Explore by Category');
        final stylistTag = find.text('STYLIST ENSEMBLES');
        final collectionTitle = find.text('Explore the collection');
        await tester.scrollUntilVisible(
          collectionTitle,
          250,
          scrollable: find
              .byWidgetPredicate(
                (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
              )
              .first,
        );
        await tester.pumpAndSettle();

        expect(
          tester.getTopLeft(stylistTag).dy,
          greaterThan(tester.getTopLeft(categoryHeader).dy),
        );

        final urbanCard = find.widgetWithText(
          EditorialLookCard,
          'Urban Minimal',
        );
        final modernCard = find.widgetWithText(
          EditorialLookCard,
          'Modern Classics',
        );
        await tester.ensureVisible(urbanCard);
        await tester.pumpAndSettle();
        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-stylist-ensembles-light.png',
        );

        // Save interactions on both cards (local-only prototype state)
        await tester.tap(
          find.descendant(
            of: urbanCard,
            matching: find.byIcon(Icons.favorite_border_rounded),
          ),
        );
        await tester.pumpAndSettle();
        expect(
          find.descendant(
            of: urbanCard,
            matching: find.byIcon(Icons.favorite_rounded),
          ),
          findsOneWidget,
        );

        await tester.tap(
          find.descendant(
            of: modernCard,
            matching: find.byIcon(Icons.favorite_border_rounded),
          ),
        );
        await tester.pumpAndSettle();
        expect(
          find.descendant(
            of: modernCard,
            matching: find.byIcon(Icons.favorite_rounded),
          ),
          findsOneWidget,
        );

        // Urban Minimal opens City Layers outfit detail (not hairstyle)
        await tester.tap(find.text('Urban Minimal'));
        await tester.pumpAndSettle();
        expect(find.byType(EntryDetail), findsOneWidget);
        expect(find.text('City Layers'), findsOneWidget);
        await tester.pageBack();
        await tester.pumpAndSettle();

        // Modern Classics opens Quiet Classic outfit detail (not hairstyle)
        await tester.ensureVisible(modernCard);
        await tester.pumpAndSettle();
        await tester.tap(find.text('Modern Classics'));
        await tester.pumpAndSettle();
        expect(find.byType(EntryDetail), findsOneWidget);
        expect(find.text('Quiet Classic'), findsOneWidget);
        await tester.pageBack();
        await tester.pumpAndSettle();

        // SEE ALL -> opens Outfits collection browsing (NOT Daily Outfit Route)
        await tester.ensureVisible(stylistTag);
        await tester.pumpAndSettle();
        await tester.tap(find.text('SEE ALL \u2192').at(1));
        await tester.pumpAndSettle();
        expect(find.text('Daily Outfit Route'), findsNothing);
        expect(find.byType(DiscoverCategoryScreen), findsOneWidget);
        expect(find.text('Outfits'), findsWidgets);
        expect(find.text('Prototype fixture'), findsOneWidget);
        await tester.pageBack();
        await tester.pumpAndSettle();
        expect(find.byType(DiscoverCategoryScreen), findsNothing);

        // Dark theme + compact 320px width
        _usePhone(tester, width: 320, height: 640);
        await tester.pumpWidget(
          _wrapApp(
            const DiscoverScreen(
              key: ValueKey('d03-r2-320-dark'),
              isEstablishedUser: false,
              enableCategoryExperience: true,
            ),
            themeMode: ThemeMode.dark,
            boundaryKey: boundaryKey,
          ),
        );
        // Override theme with true darkTheme
        await tester.pumpWidget(
          MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            darkTheme: darkTheme,
            themeMode: ThemeMode.dark,
            home: RepaintBoundary(
              key: boundaryKey,
              child: const DiscoverScreen(
                key: ValueKey('d03-r2-320-dark-app'),
                isEstablishedUser: false,
                enableCategoryExperience: true,
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await tester.scrollUntilVisible(
          find.text('Explore the collection'),
          250,
          scrollable: find
              .byWidgetPredicate(
                (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
              )
              .first,
        );
        await tester.ensureVisible(
          find.widgetWithText(EditorialLookCard, 'Urban Minimal'),
        );
        await tester.pumpAndSettle();
        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-stylist-ensembles-dark.png',
        );
        expect(tester.takeException(), isNull);
      });
    },
  );

  testWidgets(
    'D03-R3: Hairstyles & Beards tiles open Hair & Beard experiences with barber/contour knowledge, 320px at 165% scale, and light/dark themes',
    (tester) async {
      _usePhone(tester, width: 430, height: 932);
      final boundaryKey = GlobalKey();
      await AuthSession.saveSession('d03-r3-hair-beard-test');
      addTearDown(AuthSession.clearSession);

      await _withMockHttp(() async {
        await tester.pumpWidget(
          _wrapApp(
            const DiscoverScreen(
              key: ValueKey('d03-r3-light'),
              isEstablishedUser: false,
              enableCategoryExperience: true,
            ),
            boundaryKey: boundaryKey,
          ),
        );
        await tester.pumpAndSettle();

        final rail = find.text('Explore by Category');
        await tester.ensureVisible(rail);
        await tester.pumpAndSettle();
        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-category-rail-light.png',
        );

        // 1. Hairstyles -> Hair category experience + barber instructions & suitability
        final hairstylesTile = find.text('Hairstyles');
        await tester.ensureVisible(hairstylesTile);
        await tester.tap(hairstylesTile);
        await tester.pumpAndSettle();
        expect(find.byType(DiscoverCategoryScreen), findsOneWidget);
        expect(find.text('Hair'), findsWidgets);
        expect(find.text('Textured French Crop'), findsOneWidget);
        expect(find.text('Short Boxed Beard'), findsNothing);
        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-hairstyles-light.png',
        );

        await tester.tap(find.text('Textured French Crop'));
        await tester.pumpAndSettle();
        expect(find.byType(EntryDetail), findsOneWidget);
        final detailScroll = find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
            )
            .last;
        await tester.scrollUntilVisible(
          find.text('Get this haircut'),
          200,
          scrollable: detailScroll,
        );
        expect(find.text('Get this haircut'), findsOneWidget);
        expect(find.text('Show to barber'), findsOneWidget);
        await tester.pageBack();
        await tester.pumpAndSettle();
        await tester.pageBack();
        await tester.pumpAndSettle();
        expect(find.byType(DiscoverCategoryScreen), findsNothing);

        // 2. Beards -> Beard category experience + contour & maintenance
        final beardsTile = find.text('Beards');
        final railScroll = find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.right,
            )
            .first;
        await tester.scrollUntilVisible(
          beardsTile,
          150,
          scrollable: railScroll,
        );
        await tester.tap(beardsTile);
        await tester.pumpAndSettle();
        expect(find.byType(DiscoverCategoryScreen), findsOneWidget);
        expect(find.text('Beard'), findsWidgets);
        expect(find.text('Short Boxed Beard'), findsOneWidget);
        expect(find.text('Textured French Crop'), findsNothing);

        await tester.tap(find.text('Short Boxed Beard'));
        await tester.pumpAndSettle();
        expect(find.byType(EntryDetail), findsOneWidget);
        final beardDetailScroll = find
            .byWidgetPredicate(
              (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
            )
            .last;
        await tester.scrollUntilVisible(
          find.text('Understanding the shape'),
          200,
          scrollable: beardDetailScroll,
        );
        expect(find.text('Understanding the shape'), findsOneWidget);
        await tester.pageBack();
        await tester.pumpAndSettle();
        await tester.pageBack();
        await tester.pumpAndSettle();

        // 3. Compact 320px width at 165% text scale in dark theme
        _usePhone(tester, width: 320, height: 640);
        final darkTheme = ThemeData.from(
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF1F4E3D),
            brightness: Brightness.dark,
          ),
          useMaterial3: true,
        );
        await tester.pumpWidget(
          MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            darkTheme: darkTheme,
            themeMode: ThemeMode.dark,
            builder: (context, inner) => MediaQuery(
              data: MediaQuery.of(
                context,
              ).copyWith(textScaler: const TextScaler.linear(1.65)),
              child: inner!,
            ),
            home: RepaintBoundary(
              key: boundaryKey,
              child: const DiscoverScreen(
                key: ValueKey('d03-r3-dark-320'),
                isEstablishedUser: false,
                enableCategoryExperience: true,
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Explore by Category'));
        await tester.pumpAndSettle();
        await _captureBoundary(
          tester,
          boundaryKey,
          'discover-category-rail-dark.png',
        );
        expect(tester.takeException(), isNull);
      });
    },
  );
}
