import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/for_you/adaptive_for_you_view.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const bool _capture = bool.fromEnvironment('D05_C_CAPTURE');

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
    final dir = Directory('../../docs/validation/D05_C');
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

class _IntegratedDiscoverRepository implements DiscoverRepository {
  bool failForYou = false;
  final List<List<DiscoveryEventItem>> recordedEvents = [];
  final List<String?> categoryRequests = [];

  @override
  Future<DiscoverFeedResult> getLookFeed({
    String? occasion,
    String? style,
    String? fit,
    String? cursor,
    int? limit,
  }) async => const DiscoverFeedResult.page(
    LookFeedPage(
      items: [
        LookSummary(
          id: 'effortless',
          title: 'Effortless Refinement',
          description: 'Quiet tailoring',
          matchScore: 92,
          reasons: ['Clean lines'],
          imageUrl: 'assets/images/discover_hero_quiet_luxury.jpg',
        ),
      ],
      nextCursor: null,
      hasMore: false,
    ),
  );

  @override
  Future<LookDetailResult> getLookDetail({required String lookId}) async =>
      LookDetailResult.available(
        LookDetail(
          id: lookId,
          title: 'Textured Quiff',
          description: 'Backend catalog detail.',
          matchScore: 97,
          reasons: const ['Saved-look relevance'],
          stylingTips: 'Matte clay finish.',
          maintenance: 'Trim every 4 weeks.',
          bestFor: 'Oval face shapes',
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
    if (AuthSession.token == 'token-account-b') {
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
    categoryRequests.add(categories?.firstOrNull);
    if (failForYou) {
      return const ForYouDiscoveryResult.failure(DiscoverFailure.networkError);
    }

    final guest = isGuest || !AuthSession.isAuthenticated;
    if (AuthSession.token == 'token-account-b' && !guest) {
      return const ForYouDiscoveryResult.success(
        ForYouDiscoveryResponse(
          items: [],
          totalCount: 0,
          page: 1,
          pageSize: 20,
          totalPages: 1,
          hasNext: false,
          hasPrev: false,
          isPersonalized: false,
          appliedContext: UserPersonalizationContextSummary(
            isGuest: false,
            userId: 'user-b',
            displayName: 'Account B',
            hasWardrobe: false,
          ),
        ),
      );
    }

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
          summary: 'Matches your preferred tops category.',
          reasons: ['Category match: tops', 'Natural breathable linen'],
          provenance: 'user_preferences',
          isSyntheticFixture: false,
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
          summary: 'Matches your preferred outerwear category.',
          reasons: ['Category match: outerwear'],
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
      if (q != null &&
          q.isNotEmpty &&
          !item.title.toLowerCase().contains(q.toLowerCase())) {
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
          userId: guest ? null : 'user-a',
          displayName: guest ? null : 'Account A',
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
    if (!AuthSession.isAuthenticated ||
        AuthSession.token == 'token-account-b') {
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
            wardrobeItemCount: 1,
            catalogItemCount: 1,
            isWardrobeAware: true,
            containsSyntheticFixtures: false,
            slots: {
              'tops': LookSlotItem(
                itemId: 'w1',
                source: 'wardrobe',
                title: 'Navy Merino Crew Neck',
                category: 'tops',
              ),
              'outerwear': LookSlotItem(
                itemId: 'prod_wool_coat',
                source: 'catalog',
                title: 'Tailored Camel Overcoat',
                category: 'outerwear',
                price: 11999,
                currency: 'INR',
              ),
            },
            explanation: CompleteLookExplanation(
              summary: 'Pairs your Navy Merino Crew Neck with Camel Overcoat',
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
  }) async {
    recordedEvents.add(events);
    return DiscoveryEventsResult.success(
      DiscoveryEventsBatchResponse(
        acceptedCount: events.length,
        events: const [],
      ),
    );
  }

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
    builder: (context, inner) => boundaryKey == null
        ? inner!
        : RepaintBoundary(key: boundaryKey, child: inner!),
    home: child,
  );
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  testWidgets(
    'D05-C: Integrated For You tab preserves default off, activates AdaptiveForYouView when flagged, handles interactions, account switch, error retry & captures light/dark',
    (tester) async {
      _usePhone(tester, width: 390, height: 844);
      final boundaryKey = GlobalKey();
      final repo = _IntegratedDiscoverRepository();
      await AuthSession.saveSession('token-account-a');
      addTearDown(AuthSession.clearSession);

      // 1. Default flag OFF preserves legacy For You tab
      await tester.pumpWidget(
        _wrapDiscover(
          DiscoverScreen(
            key: const ValueKey('d05c-flag-off'),
            repository: repo,
            isEstablishedUser: false,
            enableCategoryExperience: false,
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('For You'));
      await tester.pumpAndSettle();
      expect(find.byType(AdaptiveForYouView), findsNothing);

      // 2. Flagged candidate activates AdaptiveForYouView with real data & light capture
      await tester.pumpWidget(
        _wrapDiscover(
          DiscoverScreen(
            key: const ValueKey('d05c-flag-on-light'),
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
      expect(find.byType(AdaptiveForYouView), findsOneWidget);
      expect(find.text('Selected for Account A'), findsOneWidget);
      expect(find.text('Relaxed Linen Oxford'), findsOneWidget);
      expect(find.text('Inspired by Your Saves'), findsOneWidget);
      expect(find.text('Style With Your Wardrobe'), findsOneWidget);
      expect(find.text('PROTOTYPE FIXTURE'), findsNothing);
      await _captureBoundary(
        tester,
        boundaryKey,
        'integrated-for-you-light.png',
      );

      // Preference refinement filters recommendations
      await tester.tap(find.widgetWithText(ChoiceChip, 'Tops'));
      await tester.pumpAndSettle();
      expect(find.text('Relaxed Linen Oxford'), findsOneWidget);
      expect(find.text('STUDIO ATELIER'), findsNothing);

      // Product tap opens ProductOfferComparisonSheet
      await tester.ensureVisible(find.text('Relaxed Linen Oxford'));
      await tester.tap(find.text('Relaxed Linen Oxford'));
      await tester.pumpAndSettle();
      expect(find.byType(ProductOfferComparisonSheet), findsOneWidget);
      await tester.tapAt(const Offset(10, 10));
      await tester.pumpAndSettle();

      // Saved look tap opens LookDetailsScreen and Back restores Discover
      await tester.ensureVisible(find.text('Textured Quiff'));
      await tester.tap(find.text('Textured Quiff'));
      await tester.pumpAndSettle();
      expect(find.byType(LookDetailsScreen), findsOneWidget);
      await tester.tap(find.byIcon(Icons.arrow_back_rounded));
      await tester.pumpAndSettle();
      expect(find.byType(LookDetailsScreen), findsNothing);

      // Save records product_save telemetry event + honest session disclosure
      final saveBtn = find.text('Save').first;
      await tester.ensureVisible(saveBtn);
      await tester.tap(saveBtn);
      await tester.pumpAndSettle();
      expect(repo.recordedEvents, isNotEmpty);
      expect(repo.recordedEvents.last.single.eventType, 'product_save');

      // Not Interested hides item in-session with honest disclosure
      final hideBtn = find.text('Not interested').first;
      await tester.ensureVisible(hideBtn);
      await tester.tap(hideBtn);
      await tester.pumpAndSettle();
      expect(find.text('Relaxed Linen Oxford'), findsNothing);

      // Account switch to Account B clears Account A's state immediately
      await AuthSession.saveSession('token-account-b');
      await tester.pumpAndSettle();
      expect(find.text('Selected for Account A'), findsNothing);
      expect(find.text('Inspired by Your Saves'), findsNothing);
      expect(find.text('Style With Your Wardrobe'), findsNothing);
      expect(find.text('Welcome, Account B'), findsOneWidget);

      // Error + Try Again recovery
      repo.failForYou = true;
      await AuthSession.saveSession('token-account-a');
      await tester.pumpAndSettle();
      expect(find.text('Recommendations unavailable'), findsOneWidget);
      repo.failForYou = false;
      await tester.tap(find.text('Try Again'));
      await tester.pumpAndSettle();
      expect(find.text('Selected for Account A'), findsOneWidget);

      // Dark theme capture
      await tester.pumpWidget(
        _wrapDiscover(
          DiscoverScreen(
            key: const ValueKey('d05c-flag-on-dark'),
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
        'integrated-for-you-dark.png',
      );
    },
  );
}
