import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/for_you/adaptive_for_you_view.dart';
import 'package:fansivibe/features/discover/presentation/trending/adaptive_trending_view.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _NavTestRepo implements DiscoverRepository {
  int forYouCalls = 0;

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
    forYouCalls++;
    return ForYouDiscoveryResult.success(
      ForYouDiscoveryResponse(
        items: const [],
        totalCount: 0,
        page: 1,
        pageSize: pageSize,
        totalPages: 1,
        hasNext: false,
        hasPrev: false,
        isPersonalized: !isGuest,
        appliedContext: isGuest
            ? const UserPersonalizationContextSummary(isGuest: true)
            : const UserPersonalizationContextSummary(
                isGuest: false,
                preferredColors: ['Warm neutrals'],
                preferredOccasions: ['Interview'],
              ),
      ),
    );
  }

  @override
  Future<DiscoveryTrendingResult> getTrending({
    DateTime? windowStart,
    DateTime? windowEnd,
    int limit = 20,
    String? category,
  }) async => const DiscoveryTrendingResult.success(
    DiscoveryTrendingResponse(
      windowStart: '2026-12-01T00:00:00Z',
      windowEnd: '2026-12-23T00:00:00Z',
      generatedAt: '2026-12-23T00:00:00Z',
      demandTrendStatus: 'unavailable',
      catalogActivityStatus: 'rising',
      sourceCoverage: 1,
      observationCount: 0,
      confidenceInterpretation: 'low',
      items: [],
    ),
  );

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
  Future<DiscoveryEventsResult> recordEvents(
    List<DiscoveryEventItem> events, {
    String? guestSessionId,
  }) async => const DiscoveryEventsResult.success(
    DiscoveryEventsBatchResponse(acceptedCount: 0, events: []),
  );

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async =>
      const ProductOffersResult.failure(DiscoverFailure.unknown);

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) => Uri.parse('https://example.com/offers/$offerId');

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
      const LookDetailResult.failure(DiscoverFailure.unknown);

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
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.saveSession('tok-cat-nav');
  });

  tearDown(() async {
    await AuthSession.clearSession();
  });

  for (final entry in [
    DiscoverCategoryEntryPoint.hairstyles,
    DiscoverCategoryEntryPoint.clothing,
    DiscoverCategoryEntryPoint.sneakers,
  ]) {
    testWidgets(
      'For You -> ${entry.label} opens DiscoverCategoryScreen(forYou) without inline filtering and back returns',
      (tester) async {
        final repo = _NavTestRepo();
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: AdaptiveForYouView(repository: repo),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        final callsBeforeTap = repo.forYouCalls;

        final tile = find.text(entry.label).first;
        await tester.ensureVisible(tile);
        await tester.pumpAndSettle();
        await tester.tap(tile);
        await tester.pumpAndSettle();

        final screen = tester.widget<DiscoverCategoryScreen>(
          find.byType(DiscoverCategoryScreen),
        );
        expect(screen.entryPoint, entry);
        expect(screen.sourceMode, DiscoveryMode.forYou);
        expect(find.widgetWithText(ChoiceChip, 'Trending'), findsNothing);
        expect(find.widgetWithText(ChoiceChip, 'For You'), findsNothing);
        // Must not trigger an inline reload on the main For You feed.
        expect(repo.forYouCalls, callsBeforeTap);

        await tester.pageBack();
        await tester.pumpAndSettle();
        expect(find.byType(DiscoverCategoryScreen), findsNothing);
        expect(find.byType(AdaptiveForYouView), findsOneWidget);
      },
    );

    testWidgets(
      'Trending -> ${entry.label} opens DiscoverCategoryScreen(trending) without inline filtering and back returns',
      (tester) async {
        final repo = _NavTestRepo();
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: AdaptiveTrendingView(repository: repo),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final tile = find.text(entry.label).first;
        await tester.ensureVisible(tile);
        await tester.pumpAndSettle();
        await tester.tap(tile);
        await tester.pumpAndSettle();

        final screen = tester.widget<DiscoverCategoryScreen>(
          find.byType(DiscoverCategoryScreen),
        );
        expect(screen.entryPoint, entry);
        expect(screen.sourceMode, DiscoveryMode.trending);
        expect(find.widgetWithText(ChoiceChip, 'Trending'), findsNothing);
        expect(find.widgetWithText(ChoiceChip, 'For You'), findsNothing);

        await tester.pageBack();
        await tester.pumpAndSettle();
        expect(find.byType(DiscoverCategoryScreen), findsNothing);
        expect(find.byType(AdaptiveTrendingView), findsOneWidget);
      },
    );
  }
}
