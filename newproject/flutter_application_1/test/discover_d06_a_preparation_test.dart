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

const bool _capture = bool.fromEnvironment('D06_A_CAPTURE');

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
    final dir = Directory('../../docs/validation/D06_A');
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
  double textScale = 1.0,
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
    builder: (context, inner) => MediaQuery(
      data: MediaQuery.of(
        context,
      ).copyWith(textScaler: TextScaler.linear(textScale)),
      child: inner!,
    ),
    home: body,
  );
}

class _FakeD06ARepository implements DiscoverRepository {
  _FakeD06ARepository({required this.looks, required this.detailsById});

  final List<LookSummary> looks;
  final Map<String, LookDetail> detailsById;

  @override
  Future<DiscoverFeedResult> getLookFeed({
    String? occasion,
    String? style,
    String? fit,
    String? cursor,
    int? limit,
  }) async {
    return DiscoverFeedResult.page(
      LookFeedPage(items: looks, nextCursor: null, hasMore: false),
    );
  }

  @override
  Future<LookDetailResult> getLookDetail({required String lookId}) async {
    final detail = detailsById[lookId];
    if (detail == null) {
      return const LookDetailResult.notFound();
    }
    return LookDetailResult.available(detail);
  }

  @override
  Future<ForYouFeedResult> getForYouFeed({String? cursor, int? limit}) async {
    return ForYouFeedResult.page(
      ForYouFeedPage(
        items: looks,
        nextCursor: null,
        hasMore: false,
        personalized: AuthSession.isAuthenticated,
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
    // Honest empty live commercial catalogue (external providers deferred).
    return ForYouDiscoveryResult.success(
      ForYouDiscoveryResponse(
        items: const <ProductRecommendationItem>[],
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
    return const CompleteLooksDiscoveryResult.success(
      CompleteLooksDiscoveryResponse(
        looks: <CompleteLook>[],
        totalLooks: 0,
        isWardrobeAware: false,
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
  }) async {
    return const DiscoveryTrendingResult.failure(DiscoverFailure.networkError);
  }

  @override
  Future<DiscoveryEventsResult> recordEvents(
    List<DiscoveryEventItem> events, {
    String? guestSessionId,
  }) async {
    return DiscoveryEventsResult.success(
      DiscoveryEventsBatchResponse(
        acceptedCount: events.length,
        events: const [],
      ),
    );
  }

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async {
    return const ProductOffersResult.failure(DiscoverFailure.networkError);
  }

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

  test('LookSummary & LookDetail support backwards-compatible imageUrl', () {
    final legacySummary = LookSummary.fromJson({
      'id': 'textured_quiff',
      'title': 'Textured Quiff',
      'description': 'Balanced volume with tapered sides.',
      'matchScore': 94,
      'reasons': ['Structured crown'],
    });
    expect(legacySummary.imageUrl, isNull);

    final imagedSummary = LookSummary.fromJson({
      'id': 'textured_quiff',
      'title': 'Textured Quiff',
      'description': 'Balanced volume with tapered sides.',
      'matchScore': 94,
      'reasons': ['Structured crown'],
      'imageUrl': 'assets/images/discover_cat_hairstyles.jpg',
    });
    expect(imagedSummary.imageUrl, 'assets/images/discover_cat_hairstyles.jpg');
    expect(
      imagedSummary.toJson()['imageUrl'],
      'assets/images/discover_cat_hairstyles.jpg',
    );

    final legacyDetail = LookDetail.fromJson({
      'id': 'textured_quiff',
      'title': 'Textured Quiff',
      'description': 'Balanced volume with tapered sides.',
      'matchScore': 94,
      'reasons': ['Structured crown'],
      'stylingTips': 'Blow-dry upward.',
      'maintenance': 'Trim every 3 weeks.',
      'bestFor': 'Oval and square faces.',
    });
    expect(legacyDetail.imageUrl, isNull);
    expect(legacyDetail.toJson().containsKey('imageUrl'), isFalse);

    final imagedDetail = LookDetail.fromJson({
      'id': 'textured_quiff',
      'title': 'Textured Quiff',
      'description': 'Balanced volume with tapered sides.',
      'matchScore': 94,
      'reasons': ['Structured crown'],
      'stylingTips': 'Blow-dry upward.',
      'maintenance': 'Trim every 3 weeks.',
      'bestFor': 'Oval and square faces.',
      'image_url': 'assets/images/discover_cat_hairstyles.jpg',
    });
    expect(imagedDetail.imageUrl, 'assets/images/discover_cat_hairstyles.jpg');
    expect(
      imagedDetail.toJson()['imageUrl'],
      'assets/images/discover_cat_hairstyles.jpg',
    );
  });

  testWidgets(
    'LookDetailsScreen renders AtelierImage when imageUrl present, falls back cleanly on missing asset, and preserves placeholder when null',
    (tester) async {
      _usePhone(tester);
      await AuthSession.saveSession('tok-d06a');
      addTearDown(AuthSession.clearSession);

      final repo = _FakeD06ARepository(
        looks: const [],
        detailsById: const {
          'textured_quiff': LookDetail(
            id: 'textured_quiff',
            title: 'Textured Quiff',
            description: 'Balanced volume with tapered sides.',
            matchScore: 94,
            reasons: ['Structured crown'],
            stylingTips: 'Blow-dry upward.',
            maintenance: 'Trim every 3 weeks.',
            bestFor: 'Oval and square faces.',
            imageUrl: 'assets/images/discover_cat_hairstyles.jpg',
          ),
          'classic_stubble': LookDetail(
            id: 'classic_stubble',
            title: 'Classic Stubble',
            description: 'Uniform short stubble with clean cheek line.',
            matchScore: 92,
            reasons: ['Low maintenance'],
            stylingTips: 'Trim at 3mm.',
            maintenance: 'Every 2-3 days.',
            bestFor: 'Most jawlines.',
            imageUrl: 'assets/images/nonexistent_missing_asset.jpg',
          ),
          'legacy_no_image': LookDetail(
            id: 'legacy_no_image',
            title: 'Side Part',
            description: 'Clean classic side part.',
            matchScore: 89,
            reasons: ['Timeless silhouette'],
            stylingTips: 'Comb while damp.',
            maintenance: 'Trim every 4 weeks.',
            bestFor: 'Office and formal.',
          ),
        },
      );

      final captureKey = GlobalKey();
      await tester.pumpWidget(
        _wrapApp(
          LookDetailsScreen(
            key: const ValueKey('look-imaged'),
            lookId: 'textured_quiff',
            repository: repo,
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: captureKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(AtelierImage), findsOneWidget);
      expect(find.text('Look Image'), findsNothing);
      await _captureBoundary(tester, captureKey, 'look-detail-imaged-dark.png');

      await tester.pumpWidget(
        _wrapApp(
          LookDetailsScreen(
            key: const ValueKey('look-missing'),
            lookId: 'classic_stubble',
            repository: repo,
          ),
          themeMode: ThemeMode.light,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(AtelierImage), findsOneWidget);
      expect(find.byIcon(Icons.checkroom_rounded), findsOneWidget);

      await tester.pumpWidget(
        _wrapApp(
          LookDetailsScreen(
            key: const ValueKey('look-no-image'),
            lookId: 'legacy_no_image',
            repository: repo,
          ),
          themeMode: ThemeMode.light,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(AtelierImage), findsNothing);
      expect(find.text('Look Image'), findsOneWidget);
    },
  );

  testWidgets(
    'Hairstyles, Beards, and Outfits preserve category isolation, 320px/165% layout, and account boundary without fake commercial claims',
    (tester) async {
      _usePhone(tester, width: 320, height: 760);
      await AuthSession.saveSession('tok-user-a');
      addTearDown(AuthSession.clearSession);

      final repo = _FakeD06ARepository(
        looks: const [
          LookSummary(
            id: 'textured_quiff',
            title: 'Textured Quiff',
            description: 'Balanced volume with tapered sides.',
            matchScore: 94,
            reasons: ['Structured crown'],
            imageUrl: 'assets/images/discover_cat_hairstyles.jpg',
          ),
          LookSummary(
            id: 'classic_stubble',
            title: 'Classic Stubble',
            description: 'Clean cheek line with short stubble.',
            matchScore: 91,
            reasons: ['Easy upkeep'],
            imageUrl: 'assets/images/discover_cat_beards.jpg',
          ),
        ],
        detailsById: const {
          'textured_quiff': LookDetail(
            id: 'textured_quiff',
            title: 'Textured Quiff',
            description: 'Balanced volume with tapered sides.',
            matchScore: 94,
            reasons: ['Structured crown'],
            stylingTips: 'Blow-dry upward.',
            maintenance: 'Trim every 3 weeks.',
            bestFor: 'Oval and square faces.',
            imageUrl: 'assets/images/discover_cat_hairstyles.jpg',
          ),
        },
      );

      final captureKey = GlobalKey();
      await tester.pumpWidget(
        _wrapApp(
          DiscoverScreen(repository: repo, enableCategoryExperience: true),
          themeMode: ThemeMode.light,
          boundaryKey: captureKey,
          textScale: 1.65,
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await _captureBoundary(tester, captureKey, 'discover-320-165-light.png');

      // Open Hairstyles category experience -> verify strict isolation (no Beards/Outfits)
      final session = DiscoverySession();
      await tester.pumpWidget(
        _wrapApp(
          DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.hairstyles,
            session: session,
          ),
          themeMode: ThemeMode.dark,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Hair'), findsWidgets);
      expect(find.text('Short Boxed Beard'), findsNothing);
      expect(find.text('City Layers'), findsNothing);

      // Account boundary switch -> Guest mode blocks LookDetailsScreen cleanly
      await AuthSession.clearSession();
      LocalStorage.savedLocally = true;
      await tester.pumpWidget(
        _wrapApp(
          LookDetailsScreen(
            key: const ValueKey('look-guest-blocked'),
            lookId: 'textured_quiff',
            repository: repo,
          ),
          themeMode: ThemeMode.dark,
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.text(
          'Look details live in your account. Sign in to open them — browsing stays free.',
        ),
        findsOneWidget,
      );
    },
  );
}
