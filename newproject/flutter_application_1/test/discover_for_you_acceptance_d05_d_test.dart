import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const bool _capture = bool.fromEnvironment('D05_D_CAPTURE');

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
    await Future<void>.delayed(const Duration(milliseconds: 100));
    final image = await boundary.toImage(pixelRatio: 2.0);
    final data = await image.toByteData(format: ui.ImageByteFormat.png);
    if (data == null) return;
    final dir = Directory('../../docs/validation/D05_D');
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

class _AcceptanceDiscoverRepository implements DiscoverRepository {
  @override
  Future<DiscoverFeedResult> getLookFeed({
    String? occasion,
    String? style,
    String? fit,
    String? cursor,
    int? limit,
  }) async => const DiscoverFeedResult.page(
    LookFeedPage(items: [], nextCursor: null, hasMore: false),
  );

  @override
  Future<LookDetailResult> getLookDetail({required String lookId}) async =>
      LookDetailResult.available(
        LookDetail(
          id: lookId,
          title: 'Textured Quiff',
          description: 'Catalog detail reference.',
          matchScore: 97,
          reasons: const ['+0.03 boost from your saved look'],
          stylingTips: 'Blow-dry upward and finish with matte clay.',
          maintenance: 'Trim every 4-5 weeks.',
          bestFor: 'Oval and rectangle face shapes',
        ),
      );

  @override
  Future<ForYouFeedResult> getForYouFeed({String? cursor, int? limit}) async {
    if (!AuthSession.isAuthenticated) {
      return const ForYouFeedResult.page(
        ForYouFeedPage(
          items: [],
          nextCursor: null,
          hasMore: false,
          personalized: false,
        ),
      );
    }
    return const ForYouFeedResult.page(
      ForYouFeedPage(
        items: [
          LookSummary(
            id: 'textured_quiff',
            title: 'Textured Quiff',
            description: 'Modern volume on top with natural movement.',
            matchScore: 97,
            reasons: ['+0.03 boost from your saved look'],
            imageUrl: 'assets/images/discover_cat_hairstyles.jpg',
          ),
        ],
        nextCursor: null,
        hasMore: false,
        personalized: true,
      ),
    );
  }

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
  }) async {
    final guest = isGuest || !AuthSession.isAuthenticated;
    const allItems = [
      ProductRecommendationItem(
        id: 'prod_linen_shirt',
        title: 'Relaxed Linen Oxford',
        brand: 'Atelier Essential',
        category: 'tops',
        price: 3499,
        currency: 'INR',
        availability: true,
        imageUrls: ['assets/images/discover_cat_clothing.jpg'],
        score: 92,
        rank: 1,
        scoreBreakdown: ProductScoreBreakdown(
          preferenceMatch: 28,
          styleProfileMatch: 24,
          wardrobeComplementarity: 20,
          budgetAvailability: 20,
          totalScore: 92,
        ),
        explanation: ProductExplanation(
          summary: 'Matches your preferred tops category and natural fabrics.',
          reasons: ['Category match: tops', 'Natural breathable linen'],
          provenance: 'user_preferences',
          isSyntheticFixture: false,
        ),
      ),
    ];

    final filtered = allItems.where((item) {
      if (categories != null &&
          categories.isNotEmpty &&
          !categories.contains(item.category)) {
        return false;
      }
      if (maxPrice != null && (item.price ?? double.infinity) > maxPrice) {
        return false;
      }
      return true;
    }).toList();

    return ForYouDiscoveryResult.success(
      ForYouDiscoveryResponse(
        items: filtered,
        totalCount: filtered.length,
        page: 1,
        pageSize: pageSize,
        totalPages: 1,
        hasNext: false,
        hasPrev: false,
        isPersonalized: !guest,
        appliedContext: UserPersonalizationContextSummary(
          isGuest: guest,
          userId: guest ? null : 'verified-user-1',
          displayName: guest ? null : 'Verified Customer',
          hasWardrobe: !guest,
          styleType: guest ? null : 'Minimalist Tailoring',
        ),
      ),
    );
  }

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
  }) async {
    if (!AuthSession.isAuthenticated) {
      return const CompleteLooksDiscoveryResult.success(
        CompleteLooksDiscoveryResponse(
          looks: [],
          totalLooks: 0,
          isWardrobeAware: false,
          containsSyntheticFixtures: false,
        ),
      );
    }
    return const CompleteLooksDiscoveryResult.success(
      CompleteLooksDiscoveryResponse(
        looks: [
          CompleteLook(
            lookId: 'look_wardrobe_1',
            totalCatalogPrice: 3499,
            currency: 'INR',
            compatibilityScore: 91,
            compatibilityBreakdown: CompleteLookScoreBreakdown(
              categoryCompleteness: 30,
              colorHarmony: 22,
              materialConsistency: 20,
              styleConceptMatch: 10,
              silhouetteFormality: 9,
              totalScore: 91,
            ),
            wardrobeItemCount: 1,
            catalogItemCount: 1,
            isWardrobeAware: true,
            containsSyntheticFixtures: false,
            slots: {
              'bottoms': LookSlotItem(
                itemId: 'w1',
                source: 'wardrobe',
                title: 'Navy Merino Trousers',
                category: 'bottoms',
              ),
              'tops': LookSlotItem(
                itemId: 'prod_linen_shirt',
                source: 'catalog',
                title: 'Relaxed Linen Oxford',
                category: 'tops',
                price: 3499,
                currency: 'INR',
              ),
            },
            explanation: CompleteLookExplanation(
              summary: 'Pairs your Navy Merino Trousers with Linen Oxford',
              isSyntheticFixture: false,
              isWardrobeAware: true,
            ),
          ),
        ],
        totalLooks: 1,
        isWardrobeAware: true,
        containsSyntheticFixtures: false,
      ),
    );
  }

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
  }) async => DiscoveryEventsResult.success(
    DiscoveryEventsBatchResponse(
      acceptedCount: events.length,
      events: const [],
    ),
  );

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async =>
      ProductOffersResult.success(
        ProductOffersResponse(
          productId: productId,
          title: 'Relaxed Linen Oxford',
          offers: const [],
        ),
      );

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) => Uri.parse('https://example.com');
}

Widget _wrapDiscover(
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
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  testWidgets(
    'D05-D: Founder acceptance captures & journeys across guest, returning light/dark, and 320px at 165% text scale',
    (tester) async {
      _usePhone(tester, width: 390, height: 844);
      final boundaryKey = GlobalKey();
      final repo = _AcceptanceDiscoverRepository();
      addTearDown(AuthSession.clearSession);

      // 1. Guest state capture
      await AuthSession.clearSession();
      await tester.pumpWidget(
        _wrapDiscover(
          DiscoverScreen(
            key: const ValueKey('d05d-guest'),
            repository: repo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('For You'));
      await tester.pumpAndSettle();
      expect(find.text('Curated For You'), findsOneWidget);
      await _captureBoundary(
        tester,
        boundaryKey,
        'd05d-for-you-guest-light.png',
      );

      // 2. Returning multi-signal light capture + end-to-end journey
      await AuthSession.saveSession('verified-token');
      await tester.pumpWidget(
        _wrapDiscover(
          DiscoverScreen(
            key: const ValueKey('d05d-returning-light'),
            repository: repo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('For You'));
      await tester.pumpAndSettle();
      expect(find.text('Selected for Verified Customer'), findsOneWidget);
      await _captureBoundary(
        tester,
        boundaryKey,
        'd05d-for-you-returning-light.png',
      );

      // Journey: For You -> ProductOfferComparisonSheet -> Back
      await tester.ensureVisible(find.text('Relaxed Linen Oxford').first);
      await tester.tap(find.text('Relaxed Linen Oxford').first);
      await tester.pumpAndSettle();
      expect(find.byType(ProductOfferComparisonSheet), findsOneWidget);
      await tester.tapAt(const Offset(10, 10));
      await tester.pumpAndSettle();

      // Journey: Save -> honest session-only disclosure
      await tester.ensureVisible(find.text('Save').first);
      await tester.tap(find.text('Save').first);
      await tester.pumpAndSettle();
      expect(find.textContaining('session only'), findsOneWidget);

      // Journey: Saved look -> LookDetailsScreen -> Back
      await tester.ensureVisible(find.text('Textured Quiff'));
      await tester.tap(find.text('Textured Quiff'));
      await tester.pumpAndSettle();
      expect(find.byType(LookDetailsScreen), findsOneWidget);
      await tester.tap(find.byIcon(Icons.arrow_back_rounded));
      await tester.pumpAndSettle();
      expect(find.byType(LookDetailsScreen), findsNothing);

      // 3. Returning multi-signal dark capture
      await tester.pumpWidget(
        _wrapDiscover(
          DiscoverScreen(
            key: const ValueKey('d05d-returning-dark'),
            repository: repo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('For You'));
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        boundaryKey,
        'd05d-for-you-returning-dark.png',
      );

      // 4. Compact 320px at 165% text scale capture
      _usePhone(tester, width: 320, height: 640);
      await tester.pumpWidget(
        _wrapDiscover(
          DiscoverScreen(
            key: const ValueKey('d05d-compact-320'),
            repository: repo,
            isEstablishedUser: false,
            enableCategoryExperience: true,
          ),
          textScale: 1.65,
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('For You'));
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        boundaryKey,
        'd05d-for-you-compact-320.png',
      );
      expect(tester.takeException(), isNull);
    },
  );
}
