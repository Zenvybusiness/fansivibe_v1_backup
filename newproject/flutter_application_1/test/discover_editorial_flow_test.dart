import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _StubGuestForYouRepo implements DiscoverRepository {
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
    return const ForYouDiscoveryResult.success(
      ForYouDiscoveryResponse(
        items: [
          ProductRecommendationItem(
            id: 'guest_p1',
            title: 'Linen Blend Shirt',
            brand: 'Kora Studio',
            category: 'tops',
            price: 1799,
            currency: 'INR',
            score: 80,
            rank: 1,
            scoreBreakdown: ProductScoreBreakdown(
              preferenceMatch: 0,
              styleProfileMatch: 0,
              wardrobeComplementarity: 0,
              budgetAvailability: 15,
              totalScore: 15,
            ),
            explanation: ProductExplanation(
              summary: 'Catalog recommendation in tops.',
              reasons: [],
              isSyntheticFixture: false,
              provenance: 'verified_catalog',
            ),
          ),
        ],
        totalCount: 1,
        page: 1,
        pageSize: 20,
        totalPages: 1,
        hasNext: false,
        hasPrev: false,
        isPersonalized: false,
        appliedContext: UserPersonalizationContextSummary(isGuest: true),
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
  }) async => const CompleteLooksDiscoveryResult.success(
    CompleteLooksDiscoveryResponse(
      looks: [],
      totalLooks: 0,
      isWardrobeAware: false,
      containsSyntheticFixtures: false,
    ),
  );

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
      const LookDetailResult.notFound();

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
  }) async => const DiscoveryEventsResult.success(
    DiscoveryEventsBatchResponse(acceptedCount: 0, events: []),
  );

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async =>
      const ProductOffersResult.failure(DiscoverFailure.networkError);

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) => Uri.parse('https://example.com/offers/$offerId/redirect');
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({'saved_locally': true});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
  });

  Widget createHarness() {
    return const MaterialApp(home: DiscoverScreen());
  }

  group('DiscoverScreen Final New-User Flow Tests', () {
    testWidgets(
      'TEST 1: New user default state is Trending (Trending active, For You inactive)',
      (WidgetTester tester) async {
        await tester.pumpWidget(createHarness());
        await tester.pumpAndSettle();

        // Top Header & Monograph
        expect(find.text('Fansivibe'), findsOneWidget);
        expect(find.text('Complete Looks'), findsOneWidget);
        expect(find.text('Discover'), findsOneWidget);
        expect(
          find.text('Explore styles, trends and new looks.'),
          findsOneWidget,
        );

        // Search Bar
        expect(find.text('Search outfits, styles, brands...'), findsOneWidget);

        // Tab bar: Trending is present and active, For You is present
        expect(find.text('Trending'), findsOneWidget);
        expect(find.text('For You'), findsOneWidget);

        // Trending section 1 is immediately visible
        expect(find.text('City layers'), findsOneWidget);
        expect(find.text('AI-generated outfit example'), findsOneWidget);
        expect(find.text('Style Battles'), findsOneWidget);

        // For You empty state sections must NOT be visible initially
        expect(
          find.text('Your personal style feed starts here.'),
          findsNothing,
        );
        expect(find.text('How to unlock your feed'), findsNothing);
        expect(find.text('CALIBRATION PATH'), findsNothing);
        expect(find.text('PREVIEW ARCHIVE'), findsNothing);
      },
    );

    testWidgets(
      'TEST 2: Trending guest tab keeps browsing and hides fixture prices',
      (WidgetTester tester) async {
        // Set larger viewport to avoid excessive scrolling during validation
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(() => tester.view.resetPhysicalSize());

        await tester.pumpWidget(createHarness());
        await tester.pumpAndSettle();

        // Section 1: Spotlight Edit
        expect(find.text('AI-generated outfit example'), findsOneWidget);
        expect(find.text('City layers'), findsOneWidget);
        expect(find.text('Style Battles'), findsOneWidget);

        // Section 2: Explore by Category
        expect(find.text('Explore by Category'), findsOneWidget);
        expect(find.text('ATELIER RAIL'), findsOneWidget);
        expect(find.text('Clothing'), findsOneWidget);
        expect(find.text('Sneakers'), findsOneWidget);
        expect(find.text('Accessories'), findsOneWidget);

        // Section 3: Stylist Ensembles
        expect(find.text('STYLIST ENSEMBLES'), findsOneWidget);
        expect(find.text('Trending Looks'), findsNothing);
        expect(find.text('Explore the collection'), findsOneWidget);
        expect(find.text('Urban Minimal'), findsOneWidget);
        expect(find.text('Modern Classics'), findsOneWidget);

        // Section 4: Acquisition Watch
        expect(find.text('ACQUISITION WATCH'), findsNothing);
        expect(find.text('Trending Items'), findsNothing);
        expect(find.text('Tailored Wool Coat'), findsNothing);
        expect(find.text('Samba OG Archive'), findsNothing);

        // Section 5: Style Inspiration
        expect(find.text('EDITORIAL MOODBOARD'), findsOneWidget);
        expect(find.text('Style Inspiration'), findsOneWidget);
        expect(find.text('Texture & Drape'), findsOneWidget);
      },
    );

    testWidgets(
      'TEST 3 & 4: Tap For You switches to dedicated For You experience',
      (WidgetTester tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(() => tester.view.resetPhysicalSize());

        await tester.pumpWidget(
          MaterialApp(home: DiscoverScreen(repository: _StubGuestForYouRepo())),
        );
        await tester.pumpAndSettle();

        // Explicitly tap For You tab
        await tester.tap(find.text('For You'));
        await tester.pumpAndSettle();

        // Trending sections must disappear
        expect(find.text('Trending Now'), findsNothing);
        expect(find.text('Trending Looks'), findsNothing);
        expect(find.text('Trending Items'), findsNothing);
        expect(find.text('Style Inspiration'), findsNothing);

        // Dedicated For You sections must appear with honest guest state
        expect(find.text('YOUR PERSONAL EDIT'), findsOneWidget);
        expect(find.text('Find your direction'), findsOneWidget);
        expect(find.text('Sign in to personalize'), findsOneWidget);
        expect(find.text('Explore by Category'), findsOneWidget);
        expect(find.text('Selected for You'), findsOneWidget);
        expect(find.text('Linen Blend Shirt'), findsOneWidget);
        expect(find.text('Works with Your Wardrobe'), findsOneWidget);
        expect(find.text('Sign in to unlock'), findsOneWidget);
      },
    );

    testWidgets(
      'TEST 5: For You shows honest error state when API fails and Trending tab recovers',
      (WidgetTester tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(() => tester.view.resetPhysicalSize());

        await tester.pumpWidget(createHarness());
        await tester.pumpAndSettle();

        // Tap For You without a reachable backend
        await tester.tap(find.text('For You'));
        await tester.pumpAndSettle();
        expect(find.text('Recommendations unavailable'), findsOneWidget);
        expect(find.text('Retry'), findsOneWidget);

        // Return to Trending via tab switcher
        await tester.tap(find.text('Trending'));
        await tester.pumpAndSettle();

        // Should return to Trending
        expect(find.text('City layers'), findsOneWidget);
        expect(find.text('Recommendations unavailable'), findsNothing);
      },
    );

    testWidgets('TEST 6: Tap Trending tab returns from For You to Trending', (
      WidgetTester tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      await tester.pumpWidget(
        MaterialApp(home: DiscoverScreen(repository: _StubGuestForYouRepo())),
      );
      await tester.pumpAndSettle();

      // Tap For You
      await tester.tap(find.text('For You'));
      await tester.pumpAndSettle();
      expect(find.text('YOUR PERSONAL EDIT'), findsOneWidget);

      // Tap Trending Tab
      await tester.tap(find.text('Trending'));
      await tester.pumpAndSettle();

      // Should return to Trending
      expect(find.text('City layers'), findsOneWidget);
      expect(find.text('YOUR PERSONAL EDIT'), findsNothing);
    });
  });
}
