// Development-only runnable candidate for D05-B Adaptive For You:
// Interactive prototype demonstrating all 7 customer states over F02/F12/F13
// contracts without modifying the default Discover landing or frozen Home.
//
// Launch:
//   flutter run -d chrome --target=tool/d05_b_for_you_candidate.dart
import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/presentation/for_you/adaptive_for_you_view.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';

enum DemoCustomerState {
  guest('1. Guest'),
  newAuth('2. New Auth'),
  partialPrefs('3. Partial Prefs'),
  returningPrefs('4. Returning Prefs'),
  savedLooks('5. Saved Looks'),
  wardrobeData('6. Wardrobe'),
  multiSignal('7. Multi-Signal');

  const DemoCustomerState(this.label);
  final String label;
}

class PrototypeForYouRepository implements DiscoverRepository {
  PrototypeForYouRepository(this.state);

  final DemoCustomerState state;

  static const _catalogProducts = [
    ProductRecommendationItem(
      id: 'prod_linen_shirt',
      title: 'Relaxed Linen Oxford',
      brand: 'Atelier Essential',
      category: 'tops',
      price: 3499,
      currency: 'INR',
      availability: true,
      imageUrls: ['assets/images/discover_cat_clothing.jpg'],
      isSynthetic: true,
      isFixture: true,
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
        provenance: 'synthetic_fixture',
        isSyntheticFixture: true,
      ),
    ),
    ProductRecommendationItem(
      id: 'prod_wool_coat',
      title: 'Tailored Camel Overcoat',
      brand: 'Studio Atelier',
      category: 'outerwear',
      price: 11999,
      currency: 'INR',
      availability: true,
      imageUrls: ['assets/images/discover_item_wool_coat.jpg'],
      isSynthetic: true,
      isFixture: true,
      score: 88,
      rank: 2,
      scoreBreakdown: ProductScoreBreakdown(
        preferenceMatch: 26,
        styleProfileMatch: 22,
        wardrobeComplementarity: 20,
        budgetAvailability: 20,
        totalScore: 88,
      ),
      explanation: ProductExplanation(
        summary: 'Structured outerwear suited for smart-casual layering.',
        reasons: ['Category match: outerwear', 'Neutral camel tone'],
        provenance: 'synthetic_fixture',
        isSyntheticFixture: true,
      ),
    ),
    ProductRecommendationItem(
      id: 'prod_court_sneakers',
      title: 'Suede Court Sneakers',
      brand: 'Heritage Archive',
      category: 'footwear',
      price: 4499,
      currency: 'INR',
      availability: true,
      imageUrls: ['assets/images/discover_cat_sneakers.jpg'],
      isSynthetic: true,
      isFixture: true,
      score: 84,
      rank: 3,
      scoreBreakdown: ProductScoreBreakdown(
        preferenceMatch: 24,
        styleProfileMatch: 20,
        wardrobeComplementarity: 20,
        budgetAvailability: 20,
        totalScore: 84,
      ),
      explanation: ProductExplanation(
        summary: 'Versatile everyday footwear under ₹5,000.',
        reasons: ['Neutral suede finish', 'Pairs with tailored trousers'],
        provenance: 'synthetic_fixture',
        isSyntheticFixture: true,
      ),
    ),
  ];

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
    final effectiveGuest = state == DemoCustomerState.guest || isGuest;
    final hasPrefs =
        state == DemoCustomerState.partialPrefs ||
        state == DemoCustomerState.returningPrefs ||
        state == DemoCustomerState.multiSignal;
    final hasWardrobe =
        state == DemoCustomerState.wardrobeData ||
        state == DemoCustomerState.multiSignal;

    var items = _catalogProducts.where((p) {
      if (state == DemoCustomerState.returningPrefs &&
          p.category == 'footwear') {
        return false; // Hard exclusion demo: excluded_categories=['footwear']
      }
      if (categories != null &&
          categories.isNotEmpty &&
          !categories.contains(p.category)) {
        return false;
      }
      if (maxPrice != null && (p.price ?? double.infinity) > maxPrice) {
        return false;
      }
      return true;
    }).toList();

    if (!hasPrefs || effectiveGuest) {
      items = items
          .map(
            (p) => ProductRecommendationItem(
              id: p.id,
              title: p.title,
              brand: p.brand,
              category: p.category,
              price: p.price,
              currency: p.currency,
              availability: p.availability,
              imageUrls: p.imageUrls,
              isSynthetic: true,
              isFixture: true,
              score: p.score,
              rank: p.rank,
              scoreBreakdown: p.scoreBreakdown,
              explanation: const ProductExplanation(
                summary: 'Curated studio prototype entry (not personalized).',
                reasons: ['Curated fixture item'],
                provenance: 'synthetic_fixture',
                isSyntheticFixture: true,
              ),
            ),
          )
          .toList();
    }

    return ForYouDiscoveryResult.success(
      ForYouDiscoveryResponse(
        items: items,
        totalCount: items.length,
        page: 1,
        pageSize: pageSize,
        totalPages: 1,
        hasNext: false,
        hasPrev: false,
        isPersonalized: hasPrefs && !effectiveGuest,
        appliedContext: UserPersonalizationContextSummary(
          isGuest: effectiveGuest,
          userId: effectiveGuest ? null : 'demo-user-${state.name}',
          displayName: effectiveGuest ? null : 'Aarav',
          hasWardrobe: hasWardrobe && !effectiveGuest,
          styleType:
              state == DemoCustomerState.returningPrefs ||
                  state == DemoCustomerState.multiSignal
              ? 'Minimalist Tailoring'
              : null,
        ),
      ),
    );
  }

  @override
  Future<ForYouFeedResult> getForYouFeed({String? cursor, int? limit}) async {
    final hasSaves =
        state == DemoCustomerState.savedLooks ||
        state == DemoCustomerState.multiSignal;
    if (!hasSaves) {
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
          LookSummary(
            id: 'structured_goatee',
            title: 'Structured Goatee',
            description: 'Defined chin contour with clean cheeks.',
            matchScore: 92,
            reasons: ['+0.03 boost from your saved look'],
            imageUrl: 'assets/images/discover_cat_beards.jpg',
          ),
        ],
        nextCursor: null,
        hasMore: false,
        personalized: true,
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
    final hasWardrobe =
        state == DemoCustomerState.wardrobeData ||
        state == DemoCustomerState.multiSignal;
    if (!hasWardrobe || !allowWardrobe) {
      return const CompleteLooksDiscoveryResult.success(
        CompleteLooksDiscoveryResponse(
          looks: <CompleteLook>[],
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
            totalCatalogPrice: 11999,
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
            wardrobeItemCount: 2,
            catalogItemCount: 1,
            isWardrobeAware: true,
            containsSyntheticFixtures: true,
            slots: {
              'tops': LookSlotItem(
                itemId: 'w1',
                title: 'Navy Merino Crew Neck',
                category: 'tops',
                source: 'wardrobe',
              ),
              'bottoms': LookSlotItem(
                itemId: 'w2',
                title: 'Charcoal Tapered Trousers',
                category: 'bottoms',
                source: 'wardrobe',
              ),
              'outerwear': LookSlotItem(
                itemId: 'prod_wool_coat',
                title: 'Tailored Camel Overcoat',
                category: 'outerwear',
                source: 'catalog',
                price: 11999,
                currency: 'INR',
              ),
            },
            explanation: CompleteLookExplanation(
              summary: 'Smart Casual Layering · 2 owned pieces',
              isSyntheticFixture: true,
              isWardrobeAware: true,
            ),
          ),
        ],
        totalLooks: 1,
        isWardrobeAware: true,
        containsSyntheticFixtures: true,
      ),
    );
  }

  @override
  Future<LookDetailResult> getLookDetail({required String lookId}) async =>
      LookDetailResult.available(
        LookDetail(
          id: lookId,
          title: lookId == 'textured_quiff'
              ? 'Textured Quiff'
              : 'Structured Goatee',
          description: 'Catalog detail reference.',
          matchScore: 92,
          reasons: const ['Saved-look relevance (+0.03 boost)'],
          stylingTips: 'Finish with matte clay or precision edge.',
          maintenance: 'Trim every 4 weeks',
          bestFor: 'Oval and rectangle proportions',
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

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const D05BForYouCandidateApp());
}

class D05BForYouCandidateApp extends StatefulWidget {
  const D05BForYouCandidateApp({super.key});

  @override
  State<D05BForYouCandidateApp> createState() => _D05BForYouCandidateAppState();
}

class _D05BForYouCandidateAppState extends State<D05BForYouCandidateApp> {
  DemoCustomerState _state = DemoCustomerState.multiSignal;
  bool _dark = false;

  @override
  void initState() {
    super.initState();
    _syncAuthForState(_state);
  }

  Future<void> _syncAuthForState(DemoCustomerState next) async {
    if (next == DemoCustomerState.guest) {
      await AuthSession.clearSession();
    } else {
      await AuthSession.saveSession('d05b-demo-${next.name}');
    }
    if (mounted) setState(() => _state = next);
  }

  @override
  Widget build(BuildContext context) {
    final darkTheme = ThemeData.from(
      colorScheme: ColorScheme.fromSeed(
        seedColor: const Color(0xFF1F4E3D),
        brightness: Brightness.dark,
      ),
      useMaterial3: true,
    );
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Fansivibe D05-B Adaptive For You Prototype',
      theme: FansivibeTheme.lightTheme,
      darkTheme: darkTheme,
      themeMode: _dark ? ThemeMode.dark : ThemeMode.light,
      home: Scaffold(
        appBar: AppBar(
          title: const Text('For You · D05-B Prototype'),
          actions: [
            IconButton(
              tooltip: _dark ? 'Light theme' : 'Dark theme',
              icon: Icon(_dark ? Icons.light_mode : Icons.dark_mode),
              onPressed: () => setState(() => _dark = !_dark),
            ),
          ],
        ),
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: [
                    for (final s in DemoCustomerState.values)
                      Padding(
                        padding: const EdgeInsets.only(right: 8),
                        child: ChoiceChip(
                          label: Text(s.label),
                          selected: _state == s,
                          onSelected: (_) => _syncAuthForState(s),
                        ),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
              AdaptiveForYouView(
                repository: PrototypeForYouRepository(_state),
                isPrototypeDemo: true,
                prototypeStateLabel: _state.label.toUpperCase(),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
