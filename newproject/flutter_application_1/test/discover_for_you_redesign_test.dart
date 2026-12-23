import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/for_you/adaptive_for_you_view.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

ProductRecommendationItem _item({
  required String id,
  required String title,
  String? brand = 'Kora Studio',
  String? category = 'tops',
  double? price = 1799,
  String currency = 'INR',
  Map<String, dynamic> attributes = const {},
  List<String> reasons = const [],
  String summary = 'Catalog recommendation in tops.',
}) {
  return ProductRecommendationItem(
    id: id,
    title: title,
    brand: brand,
    category: category,
    price: price,
    currency: currency,
    score: 80,
    rank: 1,
    attributes: attributes,
    scoreBreakdown: ProductScoreBreakdown(
      preferenceMatch: 20,
      styleProfileMatch: 15,
      wardrobeComplementarity: 10,
      budgetAvailability: 15,
      totalScore: 60,
      matchReasons: reasons,
    ),
    explanation: ProductExplanation(
      summary: summary,
      reasons: reasons,
      isSyntheticFixture: false,
      provenance: 'verified_catalog',
    ),
  );
}

class _FakeForYouRepo implements DiscoverRepository {
  _FakeForYouRepo({
    required this.responseBuilder,
  });

  ForYouDiscoveryResponse Function({
    String? q,
    List<String>? categories,
    double? minPrice,
    double? maxPrice,
    int page,
    bool isGuest,
  })
  responseBuilder;
  final CompleteLooksDiscoveryResponse completeLooks =
      const CompleteLooksDiscoveryResponse(
        looks: [],
        totalLooks: 0,
        isWardrobeAware: false,
        containsSyntheticFixtures: false,
      );
  bool shouldFail = false;

  final List<({String? q, List<String>? categories, double? minPrice, double? maxPrice, int page, bool isGuest})>
  calls = [];
  final List<DiscoveryEventItem> recordedEvents = [];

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
    calls.add((
      q: q,
      categories: categories,
      minPrice: minPrice,
      maxPrice: maxPrice,
      page: page,
      isGuest: isGuest,
    ));
    if (shouldFail) {
      return const ForYouDiscoveryResult.failure(DiscoverFailure.networkError);
    }
    return ForYouDiscoveryResult.success(
      responseBuilder(
        q: q,
        categories: categories,
        minPrice: minPrice,
        maxPrice: maxPrice,
        page: page,
        isGuest: isGuest,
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
  }) async => CompleteLooksDiscoveryResult.success(completeLooks);

  @override
  Future<ForYouFeedResult> getForYouFeed({String? cursor, int? limit}) async =>
      const ForYouFeedResult.page(
        ForYouFeedPage(items: [], nextCursor: null, hasMore: false, personalized: false),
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
  }) async => const DiscoveryTrendingResult.failure(DiscoverFailure.networkError);

  @override
  Future<DiscoveryEventsResult> recordEvents(
    List<DiscoveryEventItem> events, {
    String? guestSessionId,
  }) async {
    recordedEvents.addAll(events);
    return const DiscoveryEventsResult.success(
      DiscoveryEventsBatchResponse(acceptedCount: 1, events: []),
    );
  }

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async =>
      const ProductOffersResult.failure(DiscoverFailure.unknown);

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) => Uri.parse('https://example.com/offers/$offerId/redirect');
}

Widget _wrap(Widget child) => MaterialApp(
  theme: FansivibeTheme.lightTheme,
  home: Scaffold(
    body: SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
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

  testWidgets('DiscoverScreen exposes Trending | For You | Complete Looks and separates For You', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    final repo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = true}) =>
          ForYouDiscoveryResponse(
            items: [_item(id: 'p1', title: 'Linen Polo')],
            totalCount: 1,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: false,
            appliedContext: const UserPersonalizationContextSummary(isGuest: true),
          ),
    );

    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: DiscoverScreen(repository: repo, enableCategoryExperience: true),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Trending'), findsOneWidget);
    expect(find.text('For You'), findsOneWidget);
    expect(find.text('Complete Looks'), findsOneWidget);

    await tester.tap(find.text('For You'));
    await tester.pumpAndSettle();

    expect(find.text('YOUR PERSONAL EDIT'), findsOneWidget);
    expect(find.text('Find your direction'), findsOneWidget);
    expect(find.text('Trending Now'), findsNothing);
    expect(find.text('Selected for You'), findsOneWidget);
    expect(find.text('Works with Your Wardrobe'), findsOneWidget);
    expect(find.text('Shop by Budget'), findsNothing);
  });

  testWidgets('Guest state omits private profile claims and prompts sign-in on wardrobe/save', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    var signInTapped = 0;
    final repo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = true}) =>
          ForYouDiscoveryResponse(
            items: [_item(id: 'p1', title: 'Cotton Tee')],
            totalCount: 1,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: false,
            appliedContext: const UserPersonalizationContextSummary(
              isGuest: true,
              preferredAesthetics: ['minimal'],
            ),
          ),
    );

    await tester.pumpWidget(
      _wrap(
        AdaptiveForYouView(
          repository: repo,
          onSignInTap: () => signInTapped++,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Minimal'), findsNothing);
    expect(find.text('Sign in to personalize'), findsOneWidget);
    expect(find.text('Sign in to unlock'), findsOneWidget);

    await tester.ensureVisible(find.text('Sign in to unlock'));
    await tester.tap(find.text('Sign in to unlock'));
    expect(signInTapped, 1);
  });

  testWidgets('Authenticated state renders real traits, honest reasons, and real discounts only', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    await AuthSession.saveSession('tok-auth-1');
    final repo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = false}) =>
          ForYouDiscoveryResponse(
            items: [
              _item(
                id: 'p1',
                title: 'Textured Knit Polo',
                price: 1799,
                attributes: const {'mrp': 2499},
                reasons: const ["Matches preferred aesthetic 'minimal'"],
              ),
              _item(
                id: 'p2',
                title: 'Tailored Pleat Trousers',
                price: null,
                reasons: const [],
              ),
            ],
            totalCount: 2,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: true,
            appliedContext: const UserPersonalizationContextSummary(
              isGuest: false,
              userId: 'u1',
              styleType: 'minimal',
              preferredColors: ['olive'],
              preferredFits: ['relaxed'],
              hasWardrobe: true,
              ownedCategories: ['tops'],
            ),
          ),
    );

    await tester.pumpWidget(_wrap(AdaptiveForYouView(repository: repo)));
    await tester.pumpAndSettle();

    expect(find.text('Minimal'), findsOneWidget);
    expect(find.text('Olive'), findsOneWidget);
    expect(find.text('Relaxed'), findsOneWidget);
    expect(find.text("Matches preferred aesthetic 'minimal'"), findsOneWidget);
    expect(find.text('₹1,799'), findsOneWidget);
    expect(find.text('₹2,499'), findsOneWidget);
    expect(find.text('28% off'), findsOneWidget);
    expect(find.text('Price unavailable'), findsOneWidget);
    expect(find.text('Shop wardrobe matches'), findsOneWidget);
  });

  testWidgets('Category, search, filter sheet, view all, empty, and error retry work', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    await AuthSession.saveSession('tok-auth-2');
    final allItems = List.generate(
      6,
      (i) => _item(
        id: 'p$i',
        title: 'Item $i',
        attributes: i == 0 ? const {'occasion': 'work'} : const {},
      ),
    );
    final repo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = false}) =>
          ForYouDiscoveryResponse(
            items: allItems,
            totalCount: allItems.length,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: false,
            appliedContext: const UserPersonalizationContextSummary(
              isGuest: false,
              userId: 'u2',
              hasWardrobe: false,
            ),
          ),
    );

    await tester.pumpWidget(_wrap(AdaptiveForYouView(repository: repo)));
    await tester.pumpAndSettle();

    // Empty wardrobe state
    expect(find.text('Add clothes to wardrobe'), findsOneWidget);

    // View all toggle (initial 4, expanded 6)
    expect(find.text('Item 0'), findsOneWidget);
    expect(find.text('Item 5'), findsNothing);
    await tester.ensureVisible(find.text('View all (6)'));
    await tester.tap(find.text('View all (6)'));
    await tester.pumpAndSettle();
    expect(find.text('Item 5'), findsOneWidget);

    // Category rail navigates to DiscoverCategoryScreen(forYou) and pops back
    await tester.ensureVisible(find.text('Sneakers'));
    await tester.tap(find.text('Sneakers'));
    await tester.pumpAndSettle();
    final catScreen = tester.widget<DiscoverCategoryScreen>(
      find.byType(DiscoverCategoryScreen),
    );
    expect(catScreen.entryPoint, DiscoverCategoryEntryPoint.sneakers);
    expect(catScreen.sourceMode, DiscoveryMode.forYou);
    await tester.pageBack();
    await tester.pumpAndSettle();

    // Filter sheet opens and sets budget + goal
    await tester.ensureVisible(find.byIcon(Icons.tune_rounded));
    await tester.tap(find.byIcon(Icons.tune_rounded));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Under ₹1,999'));
    await tester.tap(find.text('Work'));
    await tester.tap(find.text('Show results'));
    await tester.pumpAndSettle();
    expect(repo.calls.last.maxPrice, 1999);
    expect(find.text('2'), findsOneWidget); // active filter badge count
    expect(find.text('Item 0'), findsOneWidget);
    expect(find.text('Item 1'), findsNothing);

    // API error state is distinct from empty state
    repo.shouldFail = true;
    await tester.tap(find.text('Clear all'));
    await tester.pumpAndSettle();
    expect(find.text('Recommendations unavailable'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
  });

  testWidgets('Account switch clears saved items state', (tester) async {
    _setPhone(tester, 390, 844);
    await AuthSession.saveSession('tok-a');
    var currentIsAccountA = true;
    final repo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = false}) =>
          ForYouDiscoveryResponse(
            items: [_item(id: 'p1', title: 'Item A')],
            totalCount: 1,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: false,
            appliedContext: UserPersonalizationContextSummary(
              isGuest: isGuest,
              userId: isGuest ? null : (currentIsAccountA ? 'uA' : 'uB'),
              hasWardrobe: !isGuest && currentIsAccountA,
              ownedCategories:
                  (!isGuest && currentIsAccountA) ? const ['outerwear'] : const [],
            ),
          ),
    );
    int? lastSavedCount;
    await tester.pumpWidget(
      _wrap(
        AdaptiveForYouView(
          repository: repo,
          onSavedCountChanged: (c) => lastSavedCount = c,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Outerwear'), findsOneWidget);

    await tester.tap(find.byIcon(Icons.favorite_border_rounded).first);
    await tester.pumpAndSettle();
    expect(lastSavedCount, 1);

    currentIsAccountA = false;
    await AuthSession.saveSession('tok-b');
    await tester.pumpAndSettle();
    expect(lastSavedCount, 0);
    expect(find.text('Outerwear'), findsNothing);
    expect(find.text('Add clothes to wardrobe'), findsOneWidget);
  });

  for (final width in [320.0, 360.0, 390.0, 430.0]) {
    testWidgets('No horizontal overflow at ${width.toInt()}px width', (tester) async {
      _setPhone(tester, width, 844);
      final repo = _FakeForYouRepo(
        responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = true}) =>
            ForYouDiscoveryResponse(
              items: [
                _item(
                  id: 'p1',
                  title: 'Textured Knit Polo Shirt',
                  reasons: const ['Matches your minimal style'],
                  attributes: const {'mrp': 2499},
                ),
                _item(id: 'p2', title: 'Classic Leather Sneakers'),
              ],
              totalCount: 2,
              page: 1,
              pageSize: 20,
              totalPages: 1,
              hasNext: false,
              hasPrev: false,
              isPersonalized: false,
              appliedContext: const UserPersonalizationContextSummary(isGuest: true),
            ),
      );
      await tester.pumpWidget(_wrap(AdaptiveForYouView(repository: repo)));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('Adaptive delta: guest and sparse users never show match percentage', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    final guestRepo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = true}) =>
          ForYouDiscoveryResponse(
            items: [_item(id: 'p1', title: 'Linen Shirt')],
            totalCount: 1,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: false,
            appliedContext: const UserPersonalizationContextSummary(isGuest: true),
          ),
    );
    await tester.pumpWidget(_wrap(AdaptiveForYouView(repository: guestRepo)));
    await tester.pumpAndSettle();
    expect(find.text('Find your direction'), findsOneWidget);
    expect(find.textContaining('% match'), findsNothing);
    expect(find.text('Why these were picked'), findsNothing);

    await AuthSession.saveSession('tok-sparse');
    final sparseRepo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = false}) =>
          ForYouDiscoveryResponse(
            items: [_item(id: 'p1', title: 'Linen Shirt')],
            totalCount: 1,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: false,
            appliedContext: const UserPersonalizationContextSummary(
              isGuest: false,
              userId: 'u-sparse',
              styleType: 'minimal',
            ),
          ),
    );
    await tester.pumpWidget(
      _wrap(AdaptiveForYouView(repository: sparseRepo)),
    );
    await tester.pumpAndSettle();
    expect(find.text('Starting with what you like'), findsOneWidget);
    expect(find.textContaining('% match'), findsNothing);
    expect(find.text('Why these were picked'), findsNothing);
  });

  testWidgets(
    'Adaptive delta: partial shows contextual question before Explore by Category and filters session only',
    (tester) async {
      _setPhone(tester, 390, 844);
      await AuthSession.saveSession('tok-partial');
      final repo = _FakeForYouRepo(
        responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = false}) =>
            ForYouDiscoveryResponse(
              items: [
                _item(
                  id: 'p1',
                  title: 'Work Oxford',
                  attributes: const {'occasion': 'work'},
                  reasons: const ["Matches preferred fit 'relaxed'"],
                ),
                const ProductRecommendationItem(
                  id: 'p2',
                  title: 'Zero Evidence Item',
                  score: 10,
                  rank: 2,
                  scoreBreakdown: ProductScoreBreakdown(
                    preferenceMatch: 0,
                    styleProfileMatch: 0,
                    wardrobeComplementarity: 0,
                    budgetAvailability: 10,
                    totalScore: 10,
                  ),
                  explanation: ProductExplanation(
                    summary: 'Catalog recommendation in tops.',
                    reasons: [],
                    isSyntheticFixture: false,
                    provenance: 'verified_catalog',
                  ),
                ),
              ],
              totalCount: 2,
              page: 1,
              pageSize: 20,
              totalPages: 1,
              hasNext: false,
              hasPrev: false,
              isPersonalized: true,
              appliedContext: const UserPersonalizationContextSummary(
                isGuest: false,
                userId: 'u-partial',
                styleType: 'minimal',
                preferredColors: ['olive'],
              ),
            ),
      );
      await tester.pumpWidget(_wrap(AdaptiveForYouView(repository: repo)));
      await tester.pumpAndSettle();

      expect(find.text('Picked for your current style'), findsOneWidget);
      expect(find.text('What are you dressing for today?'), findsOneWidget);

      // Explore by Category appears immediately below contextual question
      final qTop = tester.getTopLeft(find.text('What are you dressing for today?')).dy;
      final catTop = tester.getTopLeft(find.text('Explore by Category')).dy;
      expect(catTop, greaterThan(qTop));

      // Eligible item shows real personal-only score: (20 + 15 + 10) / 85 = 53%
      // Zero-personal-evidence item with strong availability hides it
      expect(find.text('53% match'), findsOneWidget);
      expect(find.text('10% match'), findsNothing);
      expect(find.text('15% match'), findsNothing);
      expect(find.text('Fits your relaxed-fit preference'), findsOneWidget);
      expect(find.text('Why these were picked'), findsOneWidget);

      // Tap match badge reveals personal-only evidence explanation (no budget/stock)
      await tester.ensureVisible(find.text('53% match'));
      await tester.tap(find.text('53% match'));
      await tester.pumpAndSettle();
      expect(
        find.text('Based on your Style, Preferences and Wardrobe signals'),
        findsOneWidget,
      );
      expect(find.textContaining('budget'), findsNothing);

      // Session-only occasion choice filters without persisting profile
      await tester.ensureVisible(find.text('Work'));
      await tester.tap(find.text('Work'));
      await tester.pumpAndSettle();
      expect(find.text('Work Oxford'), findsOneWidget);
      expect(find.text('Zero Evidence Item'), findsNothing);
    },
  );

  testWidgets('Adaptive delta: established copy and account switch clears match state', (
    tester,
  ) async {
    _setPhone(tester, 390, 844);
    await AuthSession.saveSession('tok-est-1');
    var isEst = true;
    final repo = _FakeForYouRepo(
      responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = false}) =>
          ForYouDiscoveryResponse(
            items: [
              _item(
                id: 'p1',
                title: 'Knit Polo',
                reasons: const ["Matches preferred color 'olive'"],
              ),
            ],
            totalCount: 1,
            page: 1,
            pageSize: 20,
            totalPages: 1,
            hasNext: false,
            hasPrev: false,
            isPersonalized: isEst,
            appliedContext: UserPersonalizationContextSummary(
              isGuest: false,
              userId: isEst ? 'u-est' : 'u-new',
              styleType: isEst ? 'minimal' : null,
              preferredColors: isEst ? const ['olive'] : const [],
              preferredFits: isEst ? const ['relaxed'] : const [],
              hasWardrobe: isEst,
              ownedCategories: isEst ? const ['tops'] : const [],
            ),
          ),
    );
    await tester.pumpWidget(_wrap(AdaptiveForYouView(repository: repo)));
    await tester.pumpAndSettle();

    expect(find.text('Your Edit Today'), findsOneWidget);
    expect(find.text('What are you dressing for today?'), findsNothing);
    expect(find.text('53% match'), findsOneWidget);
    expect(find.text('Matches your olive color preference'), findsOneWidget);

    await tester.tap(find.text('53% match'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Based on your'), findsOneWidget);

    // Switch to sparse account -> clears match badge & expanded note
    isEst = false;
    await AuthSession.saveSession('tok-est-2');
    await tester.pumpAndSettle();
    expect(find.text('Starting with what you like'), findsOneWidget);
    expect(find.text('53% match'), findsNothing);
    expect(find.textContaining('Based on your'), findsNothing);
  });

  testWidgets(
    'Adaptive delta: budget/availability changes never change personal-match %',
    (tester) async {
      _setPhone(tester, 390, 844);
      await AuthSession.saveSession('tok-budget-check');
      final repo = _FakeForYouRepo(
        responseBuilder: ({q, categories, minPrice, maxPrice, page = 1, isGuest = false}) =>
            ForYouDiscoveryResponse(
              items: const [
                // Same personal score (45/85 => 53%), budget 0
                ProductRecommendationItem(
                  id: 'p-budget-0',
                  title: 'Item Budget Zero',
                  score: 45,
                  rank: 1,
                  scoreBreakdown: ProductScoreBreakdown(
                    preferenceMatch: 20,
                    styleProfileMatch: 15,
                    wardrobeComplementarity: 10,
                    budgetAvailability: 0,
                    totalScore: 45,
                  ),
                  explanation: ProductExplanation(
                    summary: 'Catalog recommendation in tops.',
                    reasons: [],
                    isSyntheticFixture: false,
                    provenance: 'verified_catalog',
                  ),
                ),
                // Same personal score (45/85 => 53%), budget 15 (max)
                ProductRecommendationItem(
                  id: 'p-budget-15',
                  title: 'Item Budget Max',
                  score: 60,
                  rank: 2,
                  scoreBreakdown: ProductScoreBreakdown(
                    preferenceMatch: 20,
                    styleProfileMatch: 15,
                    wardrobeComplementarity: 10,
                    budgetAvailability: 15,
                    totalScore: 60,
                  ),
                  explanation: ProductExplanation(
                    summary: 'Catalog recommendation in tops.',
                    reasons: [],
                    isSyntheticFixture: false,
                    provenance: 'verified_catalog',
                  ),
                ),
                // Higher personal score (70/85 => 82%), budget 0
                ProductRecommendationItem(
                  id: 'p-high-personal',
                  title: 'Item High Personal',
                  score: 70,
                  rank: 3,
                  scoreBreakdown: ProductScoreBreakdown(
                    preferenceMatch: 35,
                    styleProfileMatch: 20,
                    wardrobeComplementarity: 15,
                    budgetAvailability: 0,
                    totalScore: 70,
                  ),
                  explanation: ProductExplanation(
                    summary: 'Catalog recommendation in tops.',
                    reasons: [],
                    isSyntheticFixture: false,
                    provenance: 'verified_catalog',
                  ),
                ),
                // Zero personal score, max budget/availability (15) -> NO badge
                ProductRecommendationItem(
                  id: 'p-zero-personal',
                  title: 'Item Zero Personal',
                  score: 15,
                  rank: 4,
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
              totalCount: 4,
              page: 1,
              pageSize: 20,
              totalPages: 1,
              hasNext: false,
              hasPrev: false,
              isPersonalized: true,
              appliedContext: const UserPersonalizationContextSummary(
                isGuest: false,
                userId: 'u-budget',
                styleType: 'minimal',
                preferredColors: ['olive'],
                hasWardrobe: true,
              ),
            ),
      );
      await tester.pumpWidget(_wrap(AdaptiveForYouView(repository: repo)));
      await tester.pumpAndSettle();

      // Both items with identical personal score (45/85) display 53% regardless of budget (0 vs 15)
      expect(find.text('53% match'), findsNWidgets(2));
      // Higher personal score (70/85) displays 82%
      expect(find.text('82% match'), findsOneWidget);
      // Zero personal score with max budget/availability (15) shows NO badge
      expect(find.text('15% match'), findsNothing);
      expect(find.text('18% match'), findsNothing);
    },
  );
}
