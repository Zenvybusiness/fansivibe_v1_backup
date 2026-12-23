import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/trending/adaptive_trending_view.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

DiscoveryTrendItem _trend({
  required String concept,
  required String name,
  String category = 'outerwear',
  String status = 'rising',
  double confidence = 0.8,
  String? lastObservedAt,
  int observations = 12,
  int products = 5,
  int sources = 2,
  List<String> reasons = const ['Catalogue observations increased in window'],
}) {
  final ts = lastObservedAt ?? DateTime.now().toUtc().toIso8601String();
  return DiscoveryTrendItem(
    concept: concept,
    canonicalName: name,
    category: category,
    catalogActivityStatus: status,
    observationCount: observations,
    distinctProducts: products,
    distinctSources: sources,
    firstObservedAt: ts,
    lastObservedAt: ts,
    confidence: confidence,
    fixtureDerived: false,
    publishable: true,
    reasons: reasons,
    signals: const [
      DiscoveryTrendSignal(
        metric: 'observation_count',
        kind: 'catalog',
        available: true,
        value: 12,
        unit: 'obs',
        detail: '12 observations in current window',
      ),
    ],
    explanation: DiscoveryTrendItemExplanation(
      summary: 'Observed catalogue momentum in $category.',
      evidenceType: 'catalog_activity',
      demandSignalAvailable: false,
      reasons: reasons,
    ),
  );
}

class _FakeTrendingRepo implements DiscoverRepository {
  _FakeTrendingRepo({
    this.items = const [],
    this.products = const [],
  });

  List<DiscoveryTrendItem> items;
  List<ProductRecommendationItem> products;
  final List<CompleteLook> looks = const [];
  bool shouldFail = false;
  final List<DiscoveryEventItem> events = [];

  @override
  Future<DiscoveryTrendingResult> getTrending({
    DateTime? windowStart,
    DateTime? windowEnd,
    int limit = 20,
    String? category,
  }) async {
    if (shouldFail) {
      return const DiscoveryTrendingResult.failure(DiscoverFailure.networkError);
    }
    return DiscoveryTrendingResult.success(
      DiscoveryTrendingResponse(
        windowStart: '2026-12-01T00:00:00Z',
        windowEnd: '2026-12-23T00:00:00Z',
        generatedAt: '2026-12-23T12:00:00Z',
        demandTrendStatus: 'insufficient_evidence',
        catalogActivityStatus: items.isEmpty ? 'no_observations' : 'observed',
        directDemandAvailable: false,
        sourceCoverage: items.isEmpty ? 0 : 2,
        observationCount: items.fold(0, (a, b) => a + b.observationCount),
        confidenceInterpretation: 'Data quality confidence only.',
        items: items,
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
  }) async => ForYouDiscoveryResult.success(
    ForYouDiscoveryResponse(
      items: products,
      totalCount: products.length,
      page: 1,
      pageSize: 20,
      totalPages: 1,
      hasNext: false,
      hasPrev: false,
      isPersonalized: false,
      appliedContext: UserPersonalizationContextSummary(isGuest: isGuest),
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
  }) async => CompleteLooksDiscoveryResult.success(
    CompleteLooksDiscoveryResponse(
      looks: looks,
      totalLooks: looks.length,
      isWardrobeAware: looks.any((l) => l.wardrobeItemCount > 0),
      containsSyntheticFixtures: false,
    ),
  );

  @override
  Future<DiscoveryEventsResult> recordEvents(
    List<DiscoveryEventItem> batch, {
    String? guestSessionId,
  }) async {
    events.addAll(batch);
    return DiscoveryEventsResult.success(
      DiscoveryEventsBatchResponse(acceptedCount: batch.length, events: const []),
    );
  }

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async =>
      const ProductOffersResult.success(
        ProductOffersResponse(
          productId: 'p1',
          title: 'Wool Trench',
          isSyntheticFixture: false,
          offersCount: 0,
          offers: [],
        ),
      );

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) => Uri.parse('https://example.com/offers/$offerId/redirect');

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
}

Widget _wrap(Widget child) => MaterialApp(
  theme: FansivibeTheme.lightTheme,
  home: Scaffold(
    body: SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: child,
      ),
    ),
  ),
);

void _setPhone(WidgetTester tester, double width, double height) {
  tester.view.physicalSize = Size(width, height);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
  });

  tearDown(() async {
    await AuthSession.clearSession();
  });

  test('trendSignalStrengthLabel maps conservatively and hides invalid values', () {
    expect(trendSignalStrengthLabel(null), isNull);
    expect(trendSignalStrengthLabel(0), isNull);
    expect(trendSignalStrengthLabel(double.nan), isNull);
    expect(trendSignalStrengthLabel(0.25), 'Early signal');
    expect(trendSignalStrengthLabel(0.55), 'Moderate signal');
    expect(trendSignalStrengthLabel(0.82), 'Strong signal');
  });

  testWidgets('Guest browses public Trending freely and personal actions prompt sign-in', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    var signInTapped = 0;
    final repo = _FakeTrendingRepo(
      items: [_trend(concept: 'oversized_trench', name: 'Oversized Trench')],
    );

    await tester.pumpWidget(
      _wrap(
        AdaptiveTrendingView(
          repository: repo,
          onSignInTap: () => signInTapped++,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('TREND INTELLIGENCE'), findsOneWidget);
    expect(find.text('Trending Now'), findsOneWidget);
    expect(find.textContaining('not connected'), findsOneWidget);
    expect(find.text('Bengaluru'), findsNothing);
    expect(find.text('Mumbai'), findsNothing);
    expect(find.text('Pinterest'), findsNothing);
    expect(find.text('TikTok'), findsNothing);
    // Guest sees real public trend hero (no blocking sign-in card!)
    expect(find.text('Oversized Trench'), findsOneWidget);
    expect(find.text('Rising'), findsOneWidget);
    expect(find.text("Why it's trending"), findsOneWidget);

    // Personal action (Style with My Wardrobe) prompts sign-in
    await tester.ensureVisible(find.text('Style with My Wardrobe'));
    await tester.tap(find.text('Style with My Wardrobe'));
    expect(signInTapped, 1);

    // Save/bookmark prompts sign-in for guests
    await tester.ensureVisible(find.bySemanticsLabel('Save trend: Oversized Trench'));
    await tester.tap(find.bySemanticsLabel('Save trend: Oversized Trench'));
    expect(signInTapped, 2);
  });

  testWidgets('Authenticated Trending renders hero, evidence, groups, search, filter, and detail', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    await AuthSession.saveSession('tok-trend-1');
    final repo = _FakeTrendingRepo(
      items: [
        _trend(
          concept: 'relaxed_tailoring',
          name: 'Relaxed Tailoring',
          category: 'outerwear',
          status: 'rising',
          confidence: 0.82,
        ),
        _trend(
          concept: 'court_sneakers',
          name: 'Court Sneakers',
          category: 'footwear',
          status: 'plateau',
          confidence: 0.55,
        ),
      ],
      products: const [
        ProductRecommendationItem(
          id: 'p1',
          title: 'Wool Trench Coat',
          brand: 'Atelier Co',
          category: 'outerwear',
          price: null,
          currency: 'INR',
          score: 50,
          rank: 1,
          scoreBreakdown: ProductScoreBreakdown(
            preferenceMatch: 0,
            styleProfileMatch: 0,
            wardrobeComplementarity: 0,
            budgetAvailability: 5,
            totalScore: 5,
          ),
          explanation: ProductExplanation(
            summary: 'Catalog outerwear piece.',
            reasons: [],
            isSyntheticFixture: false,
            provenance: 'verified_catalog',
          ),
        ),
      ],
    );

    await tester.pumpWidget(_wrap(AdaptiveTrendingView(repository: repo)));
    await tester.pumpAndSettle();

    expect(find.text('Relaxed Tailoring'), findsOneWidget);
    expect(find.text('Rising'), findsOneWidget);
    expect(find.text('Strong signal'), findsOneWidget);
    expect(find.textContaining('82%'), findsNothing); // no fake % confidence
    expect(find.text("Why it's trending"), findsOneWidget);
    expect(find.text('Sustained'), findsNWidgets(2));
    expect(find.text('Court Sneakers'), findsOneWidget);

    // Search filters real records
    await tester.enterText(find.byType(TextField), 'Sneakers');
    await tester.pumpAndSettle();
    expect(find.text('Court Sneakers'), findsOneWidget);
    expect(find.text('Relaxed Tailoring'), findsNothing);

    // Clear search
    await tester.tap(find.bySemanticsLabel('Clear trend search'));
    await tester.pumpAndSettle();
    expect(find.text('Relaxed Tailoring'), findsOneWidget);

    // Open Filter sheet
    await tester.tap(find.bySemanticsLabel('Open trend filters'));
    await tester.pumpAndSettle();
    expect(find.text('Filter trends'), findsOneWidget);
    await tester.tap(find.text('Show trends'));
    await tester.pumpAndSettle();

    // Open Trend Detail sheet
    await tester.ensureVisible(find.text('Explore Trend'));
    await tester.tap(find.text('Explore Trend'));
    await tester.pumpAndSettle();
    expect(find.text('Why it is trending'), findsOneWidget);
    expect(find.text('Signal sources'), findsOneWidget);
    expect(find.text('External demand: not connected'), findsOneWidget);
    expect(find.text('Shop the Trend'), findsWidgets);
    expect(find.text('Wool Trench Coat'), findsOneWidget);
    expect(find.text('Price unavailable'), findsOneWidget);
    expect(find.text('Style with My Wardrobe'), findsWidgets);
    expect(find.text('Add clothes to wardrobe'), findsOneWidget);
  });

  testWidgets('Error state differs from empty observations and account switch clears saved trends', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    await AuthSession.saveSession('tok-a');
    int? savedCount;
    final repo = _FakeTrendingRepo(
      items: [_trend(concept: 'c1', name: 'Denim Layers')],
    );

    await tester.pumpWidget(
      _wrap(
        AdaptiveTrendingView(
          repository: repo,
          onSavedCountChanged: (c) => savedCount = c,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.bySemanticsLabel('Save trend: Denim Layers'));
    await tester.pumpAndSettle();
    expect(savedCount, 1);
    expect(repo.events.last.eventType, 'trend_save');

    // Account switch resets saved state
    await AuthSession.saveSession('tok-b');
    await tester.pumpAndSettle();
    expect(savedCount, 0);

    // API error vs no observations
    repo.shouldFail = true;
    await AuthSession.saveSession('tok-c');
    await tester.pumpAndSettle();
    expect(find.text('Trends unavailable'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);

    repo.shouldFail = false;
    repo.items = const [];
    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();
    expect(find.text('No trend observations yet'), findsOneWidget);
  });

  testWidgets('DiscoverScreen integrates Trending while keeping For You switcher intact', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    await AuthSession.saveSession('tok-shell');
    final repo = _FakeTrendingRepo(
      items: [_trend(concept: 'linen_edit', name: 'Linen Edit')],
    );
    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: DiscoverScreen(repository: repo),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Trending'), findsOneWidget);
    expect(find.text('For You'), findsOneWidget);
    expect(find.text('Complete Looks'), findsOneWidget);
    expect(find.text('TREND INTELLIGENCE'), findsOneWidget);
  });

  for (final width in [320.0, 360.0, 390.0, 430.0]) {
    testWidgets('No overflow on Trending at ${width.toInt()}px width', (
      tester,
    ) async {
      _setPhone(tester, width, 844);
      await AuthSession.saveSession('tok-width');
      final repo = _FakeTrendingRepo(
        items: [
          _trend(concept: 't1', name: 'Structured Utility Jacket'),
          _trend(
            concept: 't2',
            name: 'Minimalist Leather Loafers',
            category: 'footwear',
            status: 'plateau',
          ),
        ],
      );
      await tester.pumpWidget(_wrap(AdaptiveTrendingView(repository: repo)));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });
  }
}
