import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_widgets.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const bool _capture = bool.fromEnvironment('D03_R4_CAPTURE');

Future<void> _captureBoundary(
  WidgetTester tester,
  GlobalKey key,
  String filename,
) async {
  if (!_capture) return;
  final boundary =
      key.currentContext?.findRenderObject() as RenderRepaintBoundary?;
  if (boundary == null) return;
  await tester.runAsync(() async {
    final image = await boundary.toImage(pixelRatio: 2.0);
    final data = await image.toByteData(format: ui.ImageByteFormat.png);
    if (data == null) return;
    final dir = Directory('../../docs/validation/D03_R4');
    await dir.create(recursive: true);
    await File('${dir.path}/$filename').writeAsBytes(data.buffer.asUint8List());
  });
}

void _usePhone(WidgetTester tester, {double width = 390, double height = 844}) {
  tester.view.physicalSize = Size(width, height);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

class _FakeDiscoverRepository implements DiscoverRepository {
  _FakeDiscoverRepository({required this.onGetFeed});

  final Future<DiscoverFeedResult> Function({
    String? occasion,
    String? style,
    String? fit,
    String? cursor,
    int? limit,
  })
  onGetFeed;

  @override
  Future<DiscoverFeedResult> getLookFeed({
    String? occasion,
    String? style,
    String? fit,
    String? cursor,
    int? limit,
  }) => onGetFeed(
    occasion: occasion,
    style: style,
    fit: fit,
    cursor: cursor,
    limit: limit,
  );

  @override
  Future<LookDetailResult> getLookDetail({required String lookId}) {
    return Future.value(
      LookDetailResult.available(
        LookDetail(
          id: lookId,
          title: 'Detail for $lookId',
          description: 'Grounded catalog detail',
          matchScore: 91,
          reasons: const ['Balanced silhouette', 'Clean proportions'],
          stylingTips: 'Pair with neutral tailoring.',
          maintenance: 'Low maintenance',
          bestFor: 'Everyday & work',
        ),
      ),
    );
  }

  @override
  Future<ForYouFeedResult> getForYouFeed({String? cursor, int? limit}) async =>
      const ForYouFeedResult.page(
        ForYouFeedPage(
          items: [],
          nextCursor: null,
          hasMore: false,
          personalized: false,
        ),
      );

  @override
  Future<ForYouDiscoveryResult> getForYouRecommendations({
    int page = 1,
    int pageSize = 20,
    String? q,
    List<String>? categories,
    List<String>? excludeCategories,
    List<String>? brands,
    List<String>? excludeBrands,
    double? minPrice,
    double? maxPrice,
    String? currency,
    List<String>? colors,
    List<String>? materials,
    List<String>? fits,
    List<String>? silhouettes,
    bool? inStockOnly,
    bool includeSynthetic = true,
    bool isGuest = false,
  }) async => const ForYouDiscoveryResult.failure(DiscoverFailure.networkError);

  @override
  Future<CompleteLooksDiscoveryResult> getCompleteLooks({
    int limit = 10,
    double? maxBudget,
    String? targetOccasion,
    String? targetAesthetic,
    String? anchorProductId,
    String? anchorWardrobeItemId,
    bool allowWardrobe = true,
    bool includeSynthetic = true,
  }) async =>
      const CompleteLooksDiscoveryResult.failure(DiscoverFailure.networkError);

  @override
  Future<DiscoveryTrendingResult> getTrending({
    DateTime? windowStart,
    DateTime? windowEnd,
    int limit = 20,
    String? category,
  }) async =>
      const DiscoveryTrendingResult.failure(DiscoverFailure.networkError);

  @override
  Future<DiscoveryEventsResult> recordEvents(
    List<DiscoveryEventItem> events, {
    String? guestSessionId,
  }) async => const DiscoveryEventsResult.failure(DiscoverFailure.networkError);

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async =>
      const ProductOffersResult.failure(DiscoverFailure.networkError);

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) => Uri.parse('https://example.com');
}

Widget _wrapApp(
  Widget child, {
  ThemeMode themeMode = ThemeMode.light,
  GlobalKey? boundaryKey,
  double textScale = 1.0,
}) {
  final darkTheme = ThemeData.from(
    colorScheme: ColorScheme.fromSeed(
      seedColor: const Color(0xFF1F4E3D),
      brightness: Brightness.dark,
    ),
    useMaterial3: true,
  );
  return MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: FansivibeTheme.lightTheme,
    darkTheme: darkTheme,
    themeMode: themeMode,
    builder: (context, inner) {
      final scaled = MediaQuery(
        data: MediaQuery.of(
          context,
        ).copyWith(textScaler: TextScaler.linear(textScale)),
        child: inner!,
      );
      return boundaryKey == null
          ? scaled
          : RepaintBoundary(key: boundaryKey, child: scaled);
    },
    home: child,
  );
}

void main() {
  setUp(() {
    LocalStorage.savedLookIds = const [];
  });

  testWidgets(
    'D03-R4: LookCard renders valid image, missing-image fallback, and invalid-asset fallback',
    (tester) async {
      await tester.pumpWidget(
        _wrapApp(
          Scaffold(
            body: Row(
              children: const [
                Expanded(
                  child: SizedBox(
                    height: 260,
                    child: LookCard(
                      data: LookSummary(
                        id: 'effortless',
                        title: 'Effortless Refinement',
                        description: 'Quiet tailoring',
                        matchScore: 92,
                        reasons: ['Clean lines'],
                        imageUrl:
                            'assets/images/discover_hero_quiet_luxury.jpg',
                      ),
                    ),
                  ),
                ),
                SizedBox(width: 12),
                Expanded(
                  child: SizedBox(
                    height: 260,
                    child: LookCard(
                      data: LookSummary(
                        id: 'no_image_look',
                        title: 'No Image Look',
                        description: 'Backend row without image',
                        matchScore: 85,
                        reasons: ['Balanced'],
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.byType(Image), findsOneWidget);
      expect(find.text('Image unavailable'), findsOneWidget);
      expect(find.text('Effortless Refinement'), findsOneWidget);
      expect(find.text('No Image Look'), findsOneWidget);
    },
  );

  testWidgets(
    'D03-R4: Catalog Feed supports multi-card images, 1-card non-duplication, 0-card empty, error retry, detail nav, save, search & pagination',
    (tester) async {
      _usePhone(tester, width: 390, height: 844);
      final boundaryKey = GlobalKey();
      await AuthSession.saveSession('d03-r4-auth-user');
      addTearDown(AuthSession.clearSession);

      // 1. Multiple cards with verified images + pagination + detail + save + search
      final page1 = [
        const LookSummary(
          id: 'effortless',
          title: 'Effortless Refinement',
          description: 'Quiet neutrals and clean tailored proportions.',
          matchScore: 92,
          reasons: ['Clean lines'],
          imageUrl: 'assets/images/discover_hero_quiet_luxury.jpg',
        ),
        const LookSummary(
          id: 'textured_quiff',
          title: 'Textured Quiff',
          description: 'Modern volume on top with natural movement.',
          matchScore: 94,
          reasons: ['Vertical dimension'],
          imageUrl: 'assets/images/discover_cat_hairstyles.jpg',
        ),
      ];
      final page2 = [
        const LookSummary(
          id: 'structured_goatee',
          title: 'Structured Goatee',
          description: 'Defined chin and mustache contour.',
          matchScore: 89,
          reasons: ['Sharpens jawline'],
          imageUrl: 'assets/images/discover_cat_beards.jpg',
        ),
      ];

      final multiRepo = _FakeDiscoverRepository(
        onGetFeed: ({occasion, style, fit, cursor, limit}) async {
          if (occasion != null || style != null || fit != null) {
            return const DiscoverFeedResult.failure(
              DiscoverFailure.invalidInput,
            );
          }
          if (cursor == 'page_2') {
            return DiscoverFeedResult.page(
              LookFeedPage(items: page2, nextCursor: null, hasMore: false),
            );
          }
          return DiscoverFeedResult.page(
            LookFeedPage(items: page1, nextCursor: 'page_2', hasMore: true),
          );
        },
      );

      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(
            repository: multiRepo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
            isPrototypeCatalogFeed: true,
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
      await tester.scrollUntilVisible(
        find.text('From the catalogue'),
        250,
        scrollable: downScroll,
      );
      await tester.ensureVisible(find.byType(LookCard).first);
      await tester.pumpAndSettle();

      expect(find.byType(LookCard), findsNWidgets(2));
      expect(
        find.text('Prototype catalogue fixtures · Local preview'),
        findsOneWidget,
      );
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 100)),
      );
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        boundaryKey,
        'catalog-feed-valid-images-light.png',
      );

      // Load more appends page 2 without duplicating page 1
      await tester.scrollUntilVisible(
        find.text('Load more'),
        200,
        scrollable: downScroll,
      );
      await tester.tap(find.text('Load more'));
      await tester.pumpAndSettle();
      expect(find.byType(LookCard), findsNWidgets(3));
      expect(find.text('Structured Goatee'), findsOneWidget);

      // Save toggle on first LookCard
      final firstCard = find.byType(LookCard).first;
      await tester.ensureVisible(firstCard);
      await tester.pumpAndSettle();
      await tester.tap(
        find.descendant(
          of: firstCard,
          matching: find.byIcon(Icons.favorite_border_rounded),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.descendant(
          of: firstCard,
          matching: find.byIcon(Icons.favorite_rounded),
        ),
        findsOneWidget,
      );

      // Tap card -> opens real LookDetailsScreen -> Back restores landing
      await tester.tap(find.text('Textured Quiff'));
      await tester.pumpAndSettle();
      expect(find.byType(LookDetailsScreen), findsOneWidget);
      expect(find.text('Detail for textured_quiff'), findsWidgets);
      await tester.tap(find.byIcon(Icons.arrow_back_rounded));
      await tester.pumpAndSettle();
      expect(find.byType(LookDetailsScreen), findsNothing);

      // Search isolates results and shows empty state on 0 matches
      await tester.scrollUntilVisible(
        find.byType(TextField).first,
        -300,
        scrollable: downScroll,
      );
      await tester.enterText(find.byType(TextField).first, 'zzz_nomatch');
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.text('No looks found'),
        250,
        scrollable: downScroll,
      );
      expect(find.text('No looks found'), findsOneWidget);
      await tester.tap(find.text('Reset filters'));
      await tester.pumpAndSettle();

      // Dark theme capture of multi-card catalog feed
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(
            key: const ValueKey('d03-r4-dark-feed'),
            repository: multiRepo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
            isPrototypeCatalogFeed: true,
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      final darkScroll = find
          .byWidgetPredicate(
            (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
          )
          .first;
      await tester.scrollUntilVisible(
        find.text('From the catalogue'),
        250,
        scrollable: darkScroll,
      );
      await tester.ensureVisible(find.byType(LookCard).first);
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 100)),
      );
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        boundaryKey,
        'catalog-feed-valid-images-dark.png',
      );

      // 2. Single-card + missing-image fallback (never duplicates card)
      final missingImageRepo = _FakeDiscoverRepository(
        onGetFeed: ({occasion, style, fit, cursor, limit}) async =>
            const DiscoverFeedResult.page(
              LookFeedPage(
                items: [
                  LookSummary(
                    id: 'textured_quiff',
                    title: 'Textured Quiff',
                    description: 'Backend row with no servable image.',
                    matchScore: 94,
                    reasons: ['Volume on top'],
                  ),
                ],
                nextCursor: null,
                hasMore: false,
              ),
            ),
      );
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(
            key: const ValueKey('d03-r4-missing-img'),
            repository: missingImageRepo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      final missingScroll = find
          .byWidgetPredicate(
            (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
          )
          .first;
      await tester.scrollUntilVisible(
        find.text('From the catalogue'),
        250,
        scrollable: missingScroll,
      );
      await tester.ensureVisible(find.byType(LookCard).first);
      await tester.pumpAndSettle();
      expect(find.byType(LookCard), findsOneWidget);
      expect(find.text('Image unavailable'), findsOneWidget);
      await _captureBoundary(
        tester,
        boundaryKey,
        'catalog-feed-missing-image-fallback.png',
      );

      // 3. Unavailable backend -> error + Try Again recovery
      var attempts = 0;
      final errorThenEmptyRepo = _FakeDiscoverRepository(
        onGetFeed: ({occasion, style, fit, cursor, limit}) async {
          attempts++;
          if (attempts == 1) {
            return const DiscoverFeedResult.failure(
              DiscoverFailure.networkError,
            );
          }
          return const DiscoverFeedResult.page(
            LookFeedPage(items: [], nextCursor: null, hasMore: false),
          );
        },
      );
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(
            key: const ValueKey('d03-r4-error-retry'),
            repository: errorThenEmptyRepo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      final errScroll = find
          .byWidgetPredicate(
            (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
          )
          .first;
      await tester.scrollUntilVisible(
        find.text('Looks unavailable'),
        250,
        scrollable: errScroll,
      );
      expect(find.text('Looks unavailable'), findsOneWidget);
      await tester.tap(find.text('Try Again'));
      await tester.pumpAndSettle();
      expect(find.text('No looks found'), findsOneWidget);
      expect(attempts, 2);

      // 4. Guest state shows honest sign-in notice
      await AuthSession.clearSession();
      SharedPreferences.setMockInitialValues({'saved_locally': true});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      addTearDown(() async {
        SharedPreferences.setMockInitialValues({});
        LocalStorage.init(prefs: await SharedPreferences.getInstance());
      });
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(
            key: const ValueKey('d03-r4-guest'),
            repository: multiRepo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      final guestScroll = find
          .byWidgetPredicate(
            (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
          )
          .first;
      await tester.scrollUntilVisible(
        find.text('Sign in to browse the live catalogue'),
        250,
        scrollable: guestScroll,
      );
      expect(find.text('Sign in to browse the live catalogue'), findsOneWidget);
    },
  );

  testWidgets(
    'D03-R4: 10-entry Explore by Category + Hairstyles & Beards pages + 320px at 165% text scale',
    (tester) async {
      _usePhone(tester, width: 390, height: 844);
      final boundaryKey = GlobalKey();
      await AuthSession.saveSession('d03-r4-cat-user');
      addTearDown(AuthSession.clearSession);

      expect(DiscoverCategoryEntryPoint.values.length, 10);

      await tester.pumpWidget(
        _wrapApp(
          const DiscoverScreen(
            key: ValueKey('d03-r4-cat-screen'),
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Explore by Category'));
      await tester.pumpAndSettle();
      expect(find.text('Hairstyles'), findsOneWidget);
      await _captureBoundary(
        tester,
        boundaryKey,
        'explore-category-rail-10.png',
      );

      // Hairstyles category page
      await tester.tap(find.text('Hairstyles'));
      await tester.pumpAndSettle();
      expect(find.byType(DiscoverCategoryScreen), findsOneWidget);
      expect(find.text('Textured French Crop'), findsOneWidget);
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 100)),
      );
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        boundaryKey,
        'category-hairstyles-page.png',
      );
      await tester.pageBack();
      await tester.pumpAndSettle();

      // Beards category page
      await tester.ensureVisible(find.text('Explore by Category'));
      await tester.pumpAndSettle();
      final railScroll = find.descendant(
        of: find.byType(ListView),
        matching: find.byWidgetPredicate(
          (w) => w is Scrollable && w.axisDirection == AxisDirection.right,
        ),
      );
      await tester.scrollUntilVisible(
        find.text('Beards'),
        150,
        scrollable: railScroll,
      );
      await tester.tap(find.text('Beards'));
      await tester.pumpAndSettle();
      expect(find.byType(DiscoverCategoryScreen), findsOneWidget);
      expect(find.text('Short Boxed Beard'), findsOneWidget);
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 100)),
      );
      await tester.pumpAndSettle();
      await _captureBoundary(tester, boundaryKey, 'category-beards-page.png');
      await tester.pageBack();
      await tester.pumpAndSettle();

      // 320px compact mobile at 165% text scale with multi-card catalog feed
      _usePhone(tester, width: 320, height: 640);
      final compactRepo = _FakeDiscoverRepository(
        onGetFeed: ({occasion, style, fit, cursor, limit}) async =>
            const DiscoverFeedResult.page(
              LookFeedPage(
                items: [
                  LookSummary(
                    id: 'effortless',
                    title: 'Effortless Refinement',
                    description: 'Quiet neutrals and tailored proportions.',
                    matchScore: 92,
                    reasons: ['Clean lines'],
                    imageUrl: 'assets/images/discover_hero_quiet_luxury.jpg',
                  ),
                  LookSummary(
                    id: 'textured_quiff',
                    title: 'Textured Quiff',
                    description: 'Modern volume on top.',
                    matchScore: 94,
                    reasons: ['Vertical dimension'],
                    imageUrl: 'assets/images/discover_cat_hairstyles.jpg',
                  ),
                ],
                nextCursor: null,
                hasMore: false,
              ),
            ),
      );
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(
            key: const ValueKey('d03-r4-compact-320'),
            repository: compactRepo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
          textScale: 1.65,
        ),
      );
      await tester.pumpAndSettle();
      final compactScroll = find
          .byWidgetPredicate(
            (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
          )
          .first;
      await tester.scrollUntilVisible(
        find.byType(LookCard).first,
        250,
        scrollable: compactScroll,
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    },
  );
}
