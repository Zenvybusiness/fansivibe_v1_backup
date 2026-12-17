import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_editorial_widgets.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const bool _capture = bool.fromEnvironment('D06_B_CAPTURE');

Future<void> _captureBoundary(
  WidgetTester tester,
  GlobalKey key,
  String filename,
) async {
  if (!_capture) return;
  await tester.pump(const Duration(milliseconds: 100));
  await tester.pump();
  final boundary =
      key.currentContext?.findRenderObject() as RenderRepaintBoundary?;
  if (boundary == null) return;
  await tester.runAsync(() async {
    final image = await boundary.toImage(pixelRatio: 2.0);
    final data = await image.toByteData(format: ui.ImageByteFormat.png);
    if (data == null) return;
    final dir = Directory('../../docs/validation/D06_B');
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

Widget _wrapApp(
  Widget child, {
  ThemeMode themeMode = ThemeMode.light,
  GlobalKey? boundaryKey,
}) {
  final darkTheme = ThemeData.from(
    colorScheme: const ColorScheme.dark(
      primary: Color(0xFFD4AF37),
      surface: Color(0xFF141414),
    ),
    useMaterial3: true,
  );
  Widget body = child;
  if (boundaryKey != null) {
    body = RepaintBoundary(key: boundaryKey, child: body);
  }
  return MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: FansivibeTheme.lightTheme,
    darkTheme: darkTheme,
    themeMode: themeMode,
    home: body,
  );
}

class _BackendShapeFakeRepository implements DiscoverRepository {
  @override
  Future<DiscoverFeedResult> getLookFeed({
    String? occasion,
    String? style,
    String? fit,
    String? cursor,
    int? limit,
  }) async {
    // Mirrors exact backend JSON payloads from GET /v1/looks (imaged + null-image)
    final pageJson = {
      'items': [
        {
          'id': 'textured_quiff',
          'title': 'Textured Quiff',
          'description': 'Balanced volume with tapered sides.',
          'matchScore': 94,
          'reasons': ['Structured crown'],
          'imageUrl': 'assets/images/discover_cat_hairstyles.jpg',
        },
        {
          'id': 'classic_stubble',
          'title': 'Classic Stubble',
          'description': 'Clean cheek line with short stubble.',
          'matchScore': 91,
          'reasons': ['Easy upkeep'],
          'imageUrl': 'assets/images/discover_cat_beards.jpg',
        },
        {
          'id': 'side_part',
          'title': 'Side Part',
          'description': 'Timeless classic side part.',
          'matchScore': 82,
          'reasons': ['Clean parting'],
          // imageUrl omitted (backend NULL image_ref)
        },
      ],
      'next_cursor': null,
      'has_more': false,
    };
    return DiscoverFeedResult.page(
      LookFeedPage(
        items: (pageJson['items'] as List)
            .map((e) => LookSummary.fromJson(e as Map<String, dynamic>))
            .toList(),
        nextCursor: null,
        hasMore: false,
      ),
    );
  }

  @override
  Future<LookDetailResult> getLookDetail({required String lookId}) async {
    if (lookId == 'textured_quiff') {
      return LookDetailResult.available(
        LookDetail.fromJson({
          'id': 'textured_quiff',
          'title': 'Textured Quiff',
          'description': 'Balanced volume with tapered sides.',
          'matchScore': 94,
          'reasons': ['Structured crown'],
          'stylingTips': 'Blow-dry upward.',
          'maintenance': 'Trim every 3 weeks.',
          'bestFor': 'Oval and square faces.',
          'imageUrl': 'assets/images/discover_cat_hairstyles.jpg',
        }),
      );
    }
    if (lookId == 'missing_asset') {
      return LookDetailResult.available(
        LookDetail.fromJson({
          'id': 'missing_asset',
          'title': 'Broken Image Fallback',
          'description': 'Demonstrates safe fallback when asset fails.',
          'matchScore': 80,
          'reasons': ['Fallback test'],
          'stylingTips': 'N/A',
          'maintenance': 'N/A',
          'bestFor': 'N/A',
          'imageUrl': 'assets/images/does_not_exist.jpg',
        }),
      );
    }
    return const LookDetailResult.notFound();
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
  }) async => ForYouDiscoveryResult.success(
    ForYouDiscoveryResponse(
      items: const [],
      totalCount: 0,
      page: page,
      pageSize: pageSize,
      totalPages: 0,
      hasNext: false,
      hasPrev: false,
      isPersonalized: false,
      appliedContext: UserPersonalizationContextSummary(
        isGuest: isGuest || !AuthSession.isAuthenticated,
        hasWardrobe: false,
      ),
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
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
  });

  testWidgets(
    'D06-B: Imaged Hairstyle/Beard cards, Outfit category, detail nav, missing-image fallback & captures',
    (tester) async {
      _usePhone(tester);
      await AuthSession.saveSession('tok-d06b');
      addTearDown(AuthSession.clearSession);

      final repo = _BackendShapeFakeRepository();
      final feedKey = GlobalKey();
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(repository: repo, enableCategoryExperience: true),
          themeMode: ThemeMode.light,
          boundaryKey: feedKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Textured Quiff'), findsOneWidget);
      expect(find.text('Classic Stubble'), findsOneWidget);
      expect(find.text('Side Part'), findsOneWidget);
      await _captureBoundary(
        tester,
        feedKey,
        'discover-feed-hair-beard-light.png',
      );

      // Tap Textured Quiff -> navigates to LookDetailsScreen with matching imageUrl
      await tester.ensureVisible(find.text('Textured Quiff'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Textured Quiff'));
      await tester.pumpAndSettle();
      expect(find.byType(LookDetailsScreen), findsOneWidget);
      expect(find.byType(AtelierImage), findsOneWidget);

      // Capture dark Hairstyle LookDetailsScreen
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      final detailKey = GlobalKey();
      await tester.pumpWidget(
        _wrapApp(
          LookDetailsScreen(
            key: const ValueKey('d06b-hair-detail'),
            lookId: 'textured_quiff',
            repository: repo,
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: detailKey,
        ),
      );
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        detailKey,
        'look-detail-hairstyle-dark.png',
      );

      // Capture missing-image fallback
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      final missingKey = GlobalKey();
      await tester.pumpWidget(
        _wrapApp(
          LookDetailsScreen(
            key: const ValueKey('d06b-missing'),
            lookId: 'missing_asset',
            repository: repo,
          ),
          themeMode: ThemeMode.light,
          boundaryKey: missingKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byIcon(Icons.checkroom_rounded), findsOneWidget);
      await _captureBoundary(
        tester,
        missingKey,
        'look-detail-missing-image-light.png',
      );

      // Capture Outfit category isolation
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      final outfitKey = GlobalKey();
      await tester.pumpWidget(
        _wrapApp(
          DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.outfits,
            session: DiscoverySession(),
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: outfitKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('City Layers'), findsOneWidget);
      expect(find.text('Textured French Crop'), findsNothing);
      await _captureBoundary(tester, outfitKey, 'outfit-category-dark.png');
    },
  );
}
