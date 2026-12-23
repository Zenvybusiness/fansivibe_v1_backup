import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/complete_looks/adaptive_complete_looks_view.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _FakeDiscoverRepository implements DiscoverRepository {
  _FakeDiscoverRepository({
    required this.looksResponse,
    this.personalizationContext,
  });

  CompleteLooksDiscoveryResponse looksResponse;
  UserPersonalizationContextSummary? personalizationContext;
  final List<ProductRecommendationItem> catalogItems = const [];
  final Map<String, ProductOffersResponse> offersByProductId = const {};

  String? lastOccasionRequested;
  String? lastAestheticRequested;
  bool? lastAllowWardrobeRequested;
  int completeLooksCalls = 0;
  final List<DiscoveryEventItem> recordedEvents = [];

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
    completeLooksCalls++;
    lastOccasionRequested = targetOccasion;
    lastAestheticRequested = targetAesthetic;
    lastAllowWardrobeRequested = allowWardrobe;
    return CompleteLooksDiscoveryResult.success(looksResponse);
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
    return ForYouDiscoveryResult.success(
      ForYouDiscoveryResponse(
        items: catalogItems,
        page: 1,
        pageSize: pageSize,
        totalCount: catalogItems.length,
        totalPages: 1,
        hasNext: false,
        hasPrev: false,
        isPersonalized: !isGuest && personalizationContext != null,
        appliedContext:
            (isGuest ? null : personalizationContext) ??
            const UserPersonalizationContextSummary(isGuest: true),
      ),
    );
  }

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
  Future<ProductOffersResult> getProductOffers(String productId) async {
    final res = offersByProductId[productId];
    if (res != null) return ProductOffersResult.success(res);
    return const ProductOffersResult.failure(DiscoverFailure.unknown);
  }

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) => Uri.parse('https://example.com/v1/discovery/offers/$offerId/redirect');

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

  @override
  Future<DiscoveryTrendingResult> getTrending({
    DateTime? windowStart,
    DateTime? windowEnd,
    int limit = 20,
    String? category,
  }) async => const DiscoveryTrendingResult.failure(DiscoverFailure.unknown);
}

CompleteLook _makeLook({
  required String id,
  required Map<String, LookSlotItem> slots,
  double? totalCatalogPrice,
  double compatibilityScore = 82,
  bool isWardrobeAware = false,
  int wardrobeItemCount = 0,
  int catalogItemCount = 3,
  String summary = 'Balanced neutrals for everyday wear.',
}) {
  return CompleteLook(
    lookId: id,
    slots: slots,
    totalCatalogPrice: totalCatalogPrice,
    currency: 'INR',
    compatibilityScore: compatibilityScore,
    compatibilityBreakdown: CompleteLookScoreBreakdown(
      categoryCompleteness: 22,
      colorHarmony: 21,
      materialConsistency: 16,
      styleConceptMatch: 12,
      silhouetteFormality: 11,
      totalScore: compatibilityScore,
      reasons: const ['Balanced palette'],
    ),
    explanation: CompleteLookExplanation(
      summary: summary,
      reasons: const ['Balanced palette'],
      positiveEvidence: const ['Neutral tones pair cleanly'],
      isSyntheticFixture: false,
      isWardrobeAware: isWardrobeAware,
    ),
    isWardrobeAware: isWardrobeAware,
    wardrobeItemCount: wardrobeItemCount,
    catalogItemCount: catalogItemCount,
  );
}

LookSlotItem _item({
  required String id,
  required String title,
  required String category,
  String source = 'catalog',
  String? brand = 'Studio',
  double? price = 1499,
  String currency = 'INR',
  String? color = 'Navy',
}) => LookSlotItem(
  itemId: id,
  source: source,
  title: title,
  category: category,
  brand: brand,
  price: price,
  currency: currency,
  color: color,
);

Widget _wrap(Widget child, {double width = 390}) {
  return MaterialApp(
    home: Scaffold(
      body: MediaQuery(
        data: MediaQueryData(size: Size(width, 844)),
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          child: child,
        ),
      ),
    ),
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
  });

  tearDown(() async {
    await AuthSession.clearSession();
  });

  testWidgets('Complete Looks is a dedicated Discover switcher tab', (
    tester,
  ) async {
    final repo = _FakeDiscoverRepository(
      looksResponse: CompleteLooksDiscoveryResponse(
        looks: [
          _makeLook(
            id: 'look_1',
            totalCatalogPrice: 4497,
            slots: {
              'top': _item(id: 't1', title: 'Knit Polo', category: 'tops'),
              'bottom': _item(
                id: 'b1',
                title: 'Pleated Trousers',
                category: 'bottoms',
              ),
              'footwear': _item(
                id: 'f1',
                title: 'Brown Loafers',
                category: 'footwear',
              ),
            },
          ),
        ],
        totalLooks: 1,
        isWardrobeAware: false,
        containsSyntheticFixtures: false,
      ),
    );

    await tester.pumpWidget(
      MaterialApp(home: DiscoverScreen(repository: repo)),
    );
    await tester.pumpAndSettle();

    expect(find.text('Trending'), findsOneWidget);
    expect(find.text('For You'), findsOneWidget);
    expect(find.text('Complete Looks'), findsOneWidget);

    await tester.tap(find.text('Complete Looks'));
    await tester.pumpAndSettle();

    expect(find.text('Start with a look you love'), findsOneWidget);
    expect(find.text('Knit Polo'), findsOneWidget);
  });

  testWidgets(
    'Guest can browse, inspect, Change One Piece, sees no match % or wardrobe claims, and Recreate prompts sign-in',
    (tester) async {
      var signInPrompted = false;
      final repo = _FakeDiscoverRepository(
        looksResponse: CompleteLooksDiscoveryResponse(
          looks: [
            _makeLook(
              id: 'look_1',
              totalCatalogPrice: 4497,
              slots: {
                'top': _item(id: 't1', title: 'Knit Polo', category: 'tops'),
                'bottom': _item(
                  id: 'b1',
                  title: 'Pleated Trousers',
                  category: 'bottoms',
                ),
                'footwear': _item(
                  id: 'f1',
                  title: 'Brown Loafers',
                  category: 'footwear',
                ),
              },
            ),
            _makeLook(
              id: 'look_2',
              totalCatalogPrice: 4997,
              slots: {
                'top': _item(id: 't2', title: 'Oxford Shirt', category: 'tops'),
                'bottom': _item(
                  id: 'b2',
                  title: 'Black Chinos',
                  category: 'bottoms',
                ),
                'footwear': _item(
                  id: 'f2',
                  title: 'White Sneakers',
                  category: 'footwear',
                ),
              },
            ),
          ],
          totalLooks: 2,
          isWardrobeAware: false,
          containsSyntheticFixtures: false,
        ),
      );

      await tester.pumpWidget(
        _wrap(
          AdaptiveCompleteLooksView(
            repository: repo,
            onSignInTap: () => signInPrompted = true,
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Start with a look you love'), findsOneWidget);
      expect(find.textContaining('% match'), findsNothing);
      expect(find.textContaining('You already own'), findsNothing);
      expect(find.text('Owned'), findsNothing);
      expect(repo.lastAllowWardrobeRequested, isFalse);

      // Change One Piece: swap ONLY footwear, keep top & bottom unchanged.
      final shoesChip = find.text('Shoes').last;
      await tester.ensureVisible(shoesChip);
      await tester.pumpAndSettle();
      await tester.tap(shoesChip);
      await tester.pumpAndSettle();
      expect(find.text('White Sneakers'), findsOneWidget);
      await tester.tap(find.text('White Sneakers'));
      await tester.pumpAndSettle();

      expect(find.text('White Sneakers'), findsOneWidget);
      expect(find.text('Knit Polo'), findsOneWidget);
      expect(find.text('Pleated Trousers'), findsOneWidget);
      expect(find.text('Customized combination'), findsOneWidget);
      expect(find.text('Restore original'), findsOneWidget);

      // Restore original works.
      final restoreBtn = find.text('Restore original');
      await tester.ensureVisible(restoreBtn);
      await tester.pumpAndSettle();
      await tester.tap(restoreBtn);
      await tester.pumpAndSettle();
      expect(find.text('Brown Loafers'), findsOneWidget);
      expect(find.text('Customized combination'), findsNothing);

      // Recreate with My Wardrobe prompts sign-in for guest.
      final recreateBtn = find.text('Recreate with My Wardrobe');
      await tester.ensureVisible(recreateBtn);
      await tester.pumpAndSettle();
      await tester.tap(recreateBtn);
      await tester.pumpAndSettle();
      expect(signInPrompted, isTrue);
    },
  );

  testWidgets('Sparse user sees real traits and session-only occasion question', (
    tester,
  ) async {
    await AuthSession.saveSession('tok_sparse');
    final repo = _FakeDiscoverRepository(
      personalizationContext: const UserPersonalizationContextSummary(
        isGuest: false,
        preferredColors: ['Neutral'],
        hasWardrobe: false,
      ),
      looksResponse: CompleteLooksDiscoveryResponse(
        looks: [
          _makeLook(
            id: 'look_s1',
            totalCatalogPrice: 2998,
            slots: {
              'top': _item(id: 't1', title: 'Linen Shirt', category: 'tops'),
              'bottom': _item(
                id: 'b1',
                title: 'Sand Trousers',
                category: 'bottoms',
              ),
            },
          ),
        ],
        totalLooks: 1,
        isWardrobeAware: false,
        containsSyntheticFixtures: false,
      ),
    );

    await tester.pumpWidget(_wrap(AdaptiveCompleteLooksView(repository: repo)));
    await tester.pumpAndSettle();

    expect(find.text('Starting with what you like'), findsOneWidget);
    expect(find.text('What are you dressing for?'), findsOneWidget);
    expect(find.textContaining('% match'), findsNothing);
    expect(
      find.text(
        'Add clothes to your wardrobe to see which parts of a look you already own.',
      ),
      findsOneWidget,
    );

    // Tapping an occasion refines the session query.
    await tester.tap(find.text('Work').first);
    await tester.pumpAndSettle();
    expect(repo.lastOccasionRequested, 'business-casual');
  });

  testWidgets(
    'Partial user sees adaptive heading and real owner-scoped wardrobe coverage',
    (tester) async {
      await AuthSession.saveSession('tok_partial');
      final repo = _FakeDiscoverRepository(
        personalizationContext: const UserPersonalizationContextSummary(
          isGuest: false,
          preferredColors: ['Neutral'],
          hasWardrobe: true,
        ),
        looksResponse: CompleteLooksDiscoveryResponse(
          looks: [
            _makeLook(
              id: 'look_p1',
              isWardrobeAware: true,
              wardrobeItemCount: 1,
              catalogItemCount: 1,
              slots: {
                'top': _item(
                  id: 'w1',
                  title: 'White T-shirt',
                  category: 'tops',
                  source: 'wardrobe',
                  price: null,
                ),
                'bottom': _item(
                  id: 'c1',
                  title: 'Black Trousers',
                  category: 'bottoms',
                  source: 'catalog',
                  price: 2299,
                ),
              },
            ),
          ],
          totalLooks: 1,
          isWardrobeAware: true,
          containsSyntheticFixtures: false,
        ),
      );

      await tester.pumpWidget(
        _wrap(AdaptiveCompleteLooksView(repository: repo)),
      );
      await tester.pumpAndSettle();

      expect(find.text('Looks built around your style'), findsOneWidget);
      expect(find.text('You already own 1 of 2 pieces'), findsOneWidget);
      expect(find.text('Owned'), findsOneWidget);
      expect(find.text('Suggested'), findsWidgets);
      expect(find.textContaining('% match'), findsNothing);
    },
  );

  testWidgets(
    'Established user sees Complete Look Edit and prioritizes owned wardrobe looks',
    (tester) async {
      await AuthSession.saveSession('tok_est');
      final repo = _FakeDiscoverRepository(
        personalizationContext: const UserPersonalizationContextSummary(
          isGuest: false,
          styleType: 'Minimal',
          preferredColors: ['Neutral'],
          preferredFits: ['Relaxed'],
          preferredOccasions: ['Work'],
          hasWardrobe: true,
        ),
        looksResponse: CompleteLooksDiscoveryResponse(
          looks: [
            _makeLook(
              id: 'look_catalog_only',
              compatibilityScore: 95,
              isWardrobeAware: false,
              wardrobeItemCount: 0,
              catalogItemCount: 2,
              slots: {
                'top': _item(id: 'c_t1', title: 'Catalog Tee', category: 'tops'),
                'bottom': _item(
                  id: 'c_b1',
                  title: 'Catalog Chinos',
                  category: 'bottoms',
                ),
              },
            ),
            _makeLook(
              id: 'look_wardrobe_first',
              compatibilityScore: 80,
              isWardrobeAware: true,
              wardrobeItemCount: 2,
              catalogItemCount: 1,
              slots: {
                'top': _item(
                  id: 'w_t1',
                  title: 'Owned Knit Polo',
                  category: 'tops',
                  source: 'wardrobe',
                ),
                'bottom': _item(
                  id: 'w_b1',
                  title: 'Owned Trousers',
                  category: 'bottoms',
                  source: 'wardrobe',
                ),
                'footwear': _item(
                  id: 'c_f1',
                  title: 'Brown Loafers',
                  category: 'footwear',
                  source: 'catalog',
                  price: 3499,
                ),
              },
            ),
          ],
          totalLooks: 2,
          isWardrobeAware: true,
          containsSyntheticFixtures: false,
        ),
      );

      await tester.pumpWidget(
        _wrap(AdaptiveCompleteLooksView(repository: repo)),
      );
      await tester.pumpAndSettle();

      expect(find.text('Your Complete Look Edit'), findsOneWidget);
      expect(find.text('You already own 2 of 3 pieces'), findsOneWidget);
      expect(find.text('Owned Knit Polo'), findsOneWidget);
    },
  );

  testWidgets('Missing price shows Price unavailable without fabricating subtotal', (
    tester,
  ) async {
    final repo = _FakeDiscoverRepository(
      looksResponse: CompleteLooksDiscoveryResponse(
        looks: [
          _makeLook(
            id: 'look_no_price',
            slots: {
              'top': _item(
                id: 't1',
                title: 'Knit Polo',
                category: 'tops',
                price: 1999,
              ),
              'bottom': _item(
                id: 'b1',
                title: 'Linen Trousers',
                category: 'bottoms',
                price: null,
              ),
            },
          ),
        ],
        totalLooks: 1,
        isWardrobeAware: false,
        containsSyntheticFixtures: false,
      ),
    );

    await tester.pumpWidget(_wrap(AdaptiveCompleteLooksView(repository: repo)));
    await tester.pumpAndSettle();

    expect(find.text('Price unavailable'), findsWidgets);
    expect(
      AdaptiveCompleteLooksView.computeCatalogSubtotal(
        repo.looksResponse.looks.first.slots.values,
        isGuest: true,
      ),
      isNull,
    );
  });

  testWidgets('Account switch clears prior user-specific look state', (
    tester,
  ) async {
    await AuthSession.saveSession('tok_user_a');
    final repo = _FakeDiscoverRepository(
      personalizationContext: const UserPersonalizationContextSummary(
        isGuest: false,
        preferredColors: ['Neutral'],
        preferredFits: ['Relaxed'],
        hasWardrobe: true,
      ),
      looksResponse: CompleteLooksDiscoveryResponse(
        looks: [
          _makeLook(
            id: 'look_a',
            isWardrobeAware: true,
            wardrobeItemCount: 1,
            slots: {
              'top': _item(
                id: 'w1',
                title: 'User A Owned Shirt',
                category: 'tops',
                source: 'wardrobe',
              ),
              'bottom': _item(
                id: 'b1',
                title: 'Chinos',
                category: 'bottoms',
                price: 1999,
              ),
            },
          ),
        ],
        totalLooks: 1,
        isWardrobeAware: true,
        containsSyntheticFixtures: false,
      ),
    );

    await tester.pumpWidget(_wrap(AdaptiveCompleteLooksView(repository: repo)));
    await tester.pumpAndSettle();
    expect(find.text('User A Owned Shirt'), findsOneWidget);

    // Switch to guest / clear session.
    repo.personalizationContext = null;
    repo.looksResponse = CompleteLooksDiscoveryResponse(
      looks: [
        _makeLook(
          id: 'look_guest',
          slots: {
            'top': _item(
              id: 'g1',
              title: 'Guest Catalog Shirt',
              category: 'tops',
            ),
          },
        ),
      ],
      totalLooks: 1,
      isWardrobeAware: false,
      containsSyntheticFixtures: false,
    );
    await AuthSession.clearSession();
    await tester.pumpAndSettle();

    expect(find.text('User A Owned Shirt'), findsNothing);
    expect(find.text('Guest Catalog Shirt'), findsOneWidget);
    expect(find.text('Start with a look you love'), findsOneWidget);
  });

  testWidgets('Change One Piece swaps each of the 5 slots independently and restores', (
    tester,
  ) async {
    await AuthSession.saveSession('tok_swap_all');
    final repo = _FakeDiscoverRepository(
      personalizationContext: const UserPersonalizationContextSummary(
        isGuest: false,
        preferredColors: ['Neutral'],
        hasWardrobe: true,
      ),
      looksResponse: CompleteLooksDiscoveryResponse(
        looks: [
          _makeLook(
            id: 'look_base',
            isWardrobeAware: true,
            wardrobeItemCount: 1,
            catalogItemCount: 4,
            slots: {
              'top': _item(
                id: 't1',
                title: 'Base Top',
                category: 'tops',
                source: 'wardrobe',
                price: null,
              ),
              'bottom': _item(id: 'b1', title: 'Base Bottom', category: 'bottoms', price: 1000),
              'footwear': _item(id: 'f1', title: 'Base Shoes', category: 'footwear', price: 2000),
              'outerwear': _item(id: 'o1', title: 'Base Layer', category: 'outerwear', price: 3000),
              'accessories': _item(id: 'a1', title: 'Base Watch', category: 'accessories', price: 1500),
            },
          ),
          _makeLook(
            id: 'look_alt',
            isWardrobeAware: false,
            wardrobeItemCount: 0,
            catalogItemCount: 5,
            slots: {
              'top': _item(id: 't2', title: 'Alt Top', category: 'tops', price: 1200),
              'bottom': _item(id: 'b2', title: 'Alt Bottom', category: 'bottoms', price: 1400),
              'footwear': _item(id: 'f2', title: 'Alt Shoes', category: 'footwear', price: 2500),
              'outerwear': _item(id: 'o2', title: 'Alt Layer', category: 'outerwear', price: 3500),
              'accessories': _item(id: 'a2', title: 'Alt Watch', category: 'accessories', price: 1800),
            },
          ),
        ],
        totalLooks: 2,
        isWardrobeAware: true,
        containsSyntheticFixtures: false,
      ),
    );

    await tester.pumpWidget(_wrap(AdaptiveCompleteLooksView(repository: repo)));
    await tester.pumpAndSettle();

    final slotsToTest = [
      ('Top', 'Alt Top', 'Base Top'),
      ('Bottom', 'Alt Bottom', 'Base Bottom'),
      ('Shoes', 'Alt Shoes', 'Base Shoes'),
      ('Layer', 'Alt Layer', 'Base Layer'),
      ('Accessory', 'Alt Watch', 'Base Watch'),
    ];

    for (final (label, altTitle, baseTitle) in slotsToTest) {
      final chip = find.text(label).last;
      await tester.ensureVisible(chip);
      await tester.pumpAndSettle();
      await tester.tap(chip);
      await tester.pumpAndSettle();

      await tester.tap(find.text(altTitle));
      await tester.pumpAndSettle();

      expect(find.text(altTitle), findsOneWidget);
      // Verify restoring original brings back base item and removes override.
      final restoreBtn = find.text('Restore original');
      await tester.ensureVisible(restoreBtn);
      await tester.pumpAndSettle();
      await tester.tap(restoreBtn);
      await tester.pumpAndSettle();
      expect(find.text(baseTitle), findsOneWidget);
    }
  });

  for (final width in [320.0, 360.0, 390.0, 430.0]) {
    testWidgets('No horizontal overflow at ${width.toInt()}px', (tester) async {
      tester.view.physicalSize = Size(width, 844);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      final repo = _FakeDiscoverRepository(
        looksResponse: CompleteLooksDiscoveryResponse(
          looks: [
            _makeLook(
              id: 'look_r',
              totalCatalogPrice: 5497,
              slots: {
                'top': _item(
                  id: 't1',
                  title: 'Relaxed Knit Cotton Polo Shirt',
                  category: 'tops',
                ),
                'bottom': _item(
                  id: 'b1',
                  title: 'Pleated Wide Leg Trousers',
                  category: 'bottoms',
                ),
                'footwear': _item(
                  id: 'f1',
                  title: 'Suede Penny Loafers',
                  category: 'footwear',
                ),
              },
            ),
          ],
          totalLooks: 1,
          isWardrobeAware: false,
          containsSyntheticFixtures: false,
        ),
      );

      await tester.pumpWidget(
        _wrap(AdaptiveCompleteLooksView(repository: repo), width: width),
      );
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
    });
  }
}
