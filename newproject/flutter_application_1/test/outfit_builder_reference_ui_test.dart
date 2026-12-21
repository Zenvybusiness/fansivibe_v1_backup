import 'dart:async';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/outfit_builder.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_generation_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeWardrobeRepo implements WardrobeRepository {
  _FakeWardrobeRepo({this.items = const [], this.throwOnList = false});

  List<WardrobeItemData> items;
  bool throwOnList;
  int listCalls = 0;

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async {
    listCalls++;
    if (throwOnList) {
      throw Exception('wardrobe unavailable');
    }
    return items;
  }

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async {
    for (final item in items) {
      if (item.id == itemId) return item;
    }
    return null;
  }

  @override
  Future<WardrobeItemData?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
  }) async => null;

  @override
  Future<WardrobeItemData?> updateItem({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool? isFavorite,
    String? fit,
    double? fitConfidence,
  }) async => null;

  @override
  Future<bool?> deleteItem({required String itemId}) async => true;

  @override
  Future<WardrobeInsightData?> getInsight() async => null;

  @override
  Future<WearSummary?> getWearSummary() async => null;

  @override
  Future<WearEventLogResponse?> logWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) async => null;

  @override
  Future<WearEventLogResponse?> logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) async => WearEventLogResponse(
    created: true,
    wears: const [],
    wearGroupId: 'grp-1',
    wornAt: DateTime(2026, 12, 20),
  );
}

class _FakeOutfitRepo implements OutfitBuilderRepository {
  @override
  Future<OutfitCompositionResult> composeOutfits({
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    int limit = 3,
    String? seed,
    String? weatherContext,
  }) async => const OutfitCompositionResult.noneAvailable();

  @override
  Future<OutfitResult> generateOutfit({
    required String occasion,
    required String mood,
    required String fit,
    required String colorPalette,
    String? seed,
    List<String>? preferredItemIds,
  }) async => const OutfitResult.noneAvailable();

  @override
  Future<SavedOutfit?> saveOutfit({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async => null;

  @override
  Future<List<OutfitCandidateItem>> getCandidates({
    required String slot,
    List<String>? currentGarmentIds,
    int limit = 20,
  }) async => const [];

  @override
  Future<OutfitSlotSwapResponse?> swapSlot({
    required OutfitSlotSwapRequest request,
  }) async => null;
}

OutfitCandidate _candidate({
  required String id,
  required String title,
  required String topName,
  required List<String> reasons,
}) {
  return OutfitCandidate.fromJson({
    'id': id,
    'title': title,
    'occasion': 'casual',
    'styleDescription': 'Casual look',
    'matchScore': 0.89,
    'components': [
      {
        'id': '11111111-1111-4111-8111-111111111111',
        'name': topName,
        'category': 'tops',
        'color': 'forest_green',
        'role': 'top',
        'reason': 'Grounded top for casual occasion',
      },
      {
        'id': '22222222-2222-4222-8222-222222222222',
        'name': 'Chinos',
        'category': 'bottoms',
        'color': 'sand',
        'role': 'bottom',
        'reason': 'Neutral base',
      },
      {
        'id': '33333333-3333-4333-8333-333333333333',
        'name': 'Denim Jacket',
        'category': 'outerwear',
        'color': 'blue',
        'role': 'outerwear',
        'reason': 'Season-ready layer',
      },
      {
        'id': '44444444-4444-4444-8444-444444444444',
        'name': 'White Sneakers',
        'category': 'footwear',
        'color': 'white',
        'role': 'footwear',
        'reason': 'Clean casual footwear',
      },
    ],
    'reasons': reasons,
    'stylingRationale': reasons.join('. '),
    'colorHarmony': 'Forest green, sand, and denim',
    'stylingTips': const <String>[],
    'missingPieces': const <Map<String, dynamic>>[],
    'selectedOccasion': 'casual',
    'selectedMood': 'classic',
    'selectedColorPalette': 'warm',
    'occasionExplanation': {
      'occasion': 'casual',
      'summary': 'Selected for a Casual occasion.',
      'status': 'grounded',
    },
  });
}

Future<void> _loadFonts() async {
  final noto = FontLoader('Noto Serif')
    ..addFont(
      File('assets/fonts/NotoSerif-Variable.ttf')
          .readAsBytes()
          .then((b) => ByteData.sublistView(b)),
    );
  final inter = FontLoader('Inter')
    ..addFont(
      File('assets/fonts/Inter-Variable.ttf')
          .readAsBytes()
          .then((b) => ByteData.sublistView(b)),
    );
  final materialIconsFile = File(
    '/home/tony/development/flutter/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
  );
  if (materialIconsFile.existsSync()) {
    final icons = FontLoader('MaterialIcons')
      ..addFont(
        materialIconsFile.readAsBytes().then((b) => ByteData.sublistView(b)),
      );
    await icons.load();
  }
  await noto.load();
  await inter.load();
}

Future<void> _captureScreen(
  WidgetTester tester,
  GlobalKey boundaryKey,
  String filename,
) async {
  await tester.runAsync(() async {
    final boundary =
        boundaryKey.currentContext!.findRenderObject()!
            as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 2.0);
    final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
    final outDir = Directory(
      '../../docs/validation/outfit_builder_ui_rebuild',
    );
    if (!outDir.existsSync()) {
      outDir.createSync(recursive: true);
    }
    File('${outDir.path}/$filename').writeAsBytesSync(
      byteData!.buffer.asUint8List(),
    );
  });
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    SecureTokenStorage.resetForTest();
    await SecureTokenStorage.init();
    AuthSession.resetForTest();
    await AuthSession.saveSession('valid-token');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  testWidgets('Preference state preserved across picker selections', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      MaterialApp(
        home: BuildOutfitScreen(wardrobeRepository: _FakeWardrobeRepo()),
      ),
    );
    await tester.pumpAndSettle();

    // Select Occasion
    await tester.tap(find.byKey(const Key('pref_card_occasion')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('picker_option_casual')));
    await tester.pumpAndSettle();

    // Select Mood
    await tester.tap(find.byKey(const Key('pref_card_mood')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('picker_option_classic')));
    await tester.pumpAndSettle();

    // Select Fit
    await tester.tap(find.byKey(const Key('pref_card_fit')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('picker_option_relaxed')));
    await tester.pumpAndSettle();

    // Select Colour palette
    await tester.tap(find.byKey(const Key('pref_card_color_palette')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('picker_option_warm')));
    await tester.pumpAndSettle();

    expect(find.text('Casual'), findsOneWidget);
    expect(find.text('Classic'), findsOneWidget);
    expect(find.text('Relaxed'), findsOneWidget);
    expect(find.text('Warm'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Wardrobe anchoring picker selects, displays, and removes item', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final wardrobeRepo = _FakeWardrobeRepo(
      items: const [
        WardrobeItemData(
          id: 'item-shirt-1',
          name: 'Casual Shirt',
          category: 'tops',
          color: 'forest_green',
        ),
      ],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: BuildOutfitScreen(wardrobeRepository: wardrobeRepo),
      ),
    );
    await tester.pumpAndSettle();

    final anchorBtn = find.byKey(const Key('btn_select_anchor_item'));
    await tester.ensureVisible(anchorBtn);
    await tester.pumpAndSettle();
    await tester.tap(anchorBtn);
    await tester.pumpAndSettle();

    expect(find.text('Casual Shirt'), findsOneWidget);
    await tester.tap(find.byKey(const Key('anchor_wardrobe_item_item-shirt-1')));
    await tester.pumpAndSettle();

    expect(find.text('Casual Shirt'), findsOneWidget);
    expect(find.byKey(const Key('btn_remove_anchor_item')), findsOneWidget);

    await tester.tap(find.byKey(const Key('btn_remove_anchor_item')));
    await tester.pumpAndSettle();

    expect(find.text('Select a wardrobe item'), findsOneWidget);
  });

  testWidgets('Empty and error wardrobe anchor states are honest', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final emptyRepo = _FakeWardrobeRepo(items: const []);
    await tester.pumpWidget(
      MaterialApp(home: BuildOutfitScreen(wardrobeRepository: emptyRepo)),
    );
    await tester.pumpAndSettle();

    final anchorBtn = find.byKey(const Key('btn_select_anchor_item'));
    await tester.ensureVisible(anchorBtn);
    await tester.pumpAndSettle();
    await tester.tap(anchorBtn);
    await tester.pumpAndSettle();
    expect(
      find.textContaining('Your wardrobe has no saved garments yet'),
      findsOneWidget,
    );
    await tester.tapAt(const Offset(10, 10));
    await tester.pumpAndSettle();

    final errorRepo = _FakeWardrobeRepo(throwOnList: true);
    await tester.pumpWidget(
      MaterialApp(
        key: UniqueKey(),
        home: BuildOutfitScreen(wardrobeRepository: errorRepo),
      ),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(anchorBtn);
    await tester.pumpAndSettle();
    await tester.tap(anchorBtn);
    await tester.pumpAndSettle();
    expect(find.text('Retry'), findsOneWidget);
  });

  testWidgets('Look switching updates garments & reasons; Try on hands off IDs', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    Map<String, dynamic>? tryOnExtra;
    final cand1 = _candidate(
      id: 'c1',
      title: 'Casual Look 1',
      topName: 'Casual Shirt',
      reasons: ['Neutral base — easy to wear and versatile.'],
    );
    final cand2 = _candidate(
      id: 'c2',
      title: 'Casual Look 2',
      topName: 'Linen Polo',
      reasons: ['Breathable layers for warm weather.'],
    );

    final router = GoRouter(
      initialLocation: '/rec',
      routes: [
        GoRoute(
          path: '/rec',
          builder: (context, state) => OutfitRecommendationScreen(
            recommendation: cand1.toRecommendation(),
            candidates: [cand1, cand2],
            request: const OutfitGenerateRequest(
              occasion: 'casual',
              mood: 'classic',
              fit: 'relaxed',
              colorPalette: 'warm',
            ),
            outfitRepository: _FakeOutfitRepo(),
            wardrobeRepository: _FakeWardrobeRepo(),
          ),
        ),
        GoRoute(
          path: '/try-on',
          name: RouteNames.tryOn,
          builder: (context, state) {
            tryOnExtra = state.extra as Map<String, dynamic>?;
            return const Scaffold(body: Text('Try On Target'));
          },
        ),
      ],
    );

    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pumpAndSettle();

    // Only 2 tabs rendered because 2 candidates were returned (never fabricated 3rd)
    expect(find.text('Look 1'), findsOneWidget);
    expect(find.text('Look 2'), findsOneWidget);
    expect(find.text('Look 3'), findsNothing);
    expect(find.text('Casual Shirt'), findsWidgets);
    expect(
      find.text('Neutral base — easy to wear and versatile.'),
      findsOneWidget,
    );

    await tester.tap(find.byKey(const Key('candidate_tab_1')));
    await tester.pumpAndSettle();

    expect(find.text('Linen Polo'), findsWidgets);
    expect(find.text('Breathable layers for warm weather.'), findsOneWidget);

    await tester.tap(find.byKey(const Key('btn_try_on_outfit')));
    await tester.pumpAndSettle();

    expect(find.text('Try On Target'), findsOneWidget);
    expect(tryOnExtra?['outfitSource'], 'outfit');
    expect(
      tryOnExtra?['garmentIds'],
      [
        '11111111-1111-4111-8111-111111111111',
        '22222222-2222-4222-8222-222222222222',
        '33333333-3333-4333-8333-333333333333',
        '44444444-4444-4444-8444-444444444444',
      ],
    );
  });

  testWidgets('Render 390x844 visual screenshots for all 3 screens', (
    WidgetTester tester,
  ) async {
    await tester.runAsync(_loadFonts);
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final boundary1 = GlobalKey();
    final wardrobeRepo = _FakeWardrobeRepo(
      items: const [
        WardrobeItemData(
          id: 'item-shirt-1',
          name: 'Casual Shirt',
          category: 'tops',
          color: 'forest_green',
        ),
      ],
    );
    await tester.pumpWidget(
      RepaintBoundary(
        key: boundary1,
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          home: BuildOutfitScreen(
            preferredItemId: 'item-shirt-1',
            wardrobeRepository: wardrobeRepo,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    await _captureScreen(tester, boundary1, 'screen1_build_outfit_390x844.png');

    final boundary2 = GlobalKey();
    final pendingRepo = _PendingOutfitRepo();
    await tester.pumpWidget(
      RepaintBoundary(
        key: boundary2,
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          home: OutfitGenerationScreen(
            occasion: 'casual',
            mood: 'classic',
            fit: 'relaxed',
            colorPalette: 'warm',
            outfitRepository: pendingRepo,
          ),
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 200));
    expect(tester.takeException(), isNull);
    await _captureScreen(
      tester,
      boundary2,
      'screen2_finding_combinations_390x844.png',
    );

    final boundary3 = GlobalKey();
    final cand1 = _candidate(
      id: 'c1',
      title: 'Casual Look 1',
      topName: 'Casual Shirt',
      reasons: [
        'Casual occasion — comfortable and well-styled.',
        'Neutral base — easy to wear and versatile.',
        'Season-ready layers — denim adds structure and style.',
      ],
    );
    final cand2 = _candidate(
      id: 'c2',
      title: 'Casual Look 2',
      topName: 'Oxford Shirt',
      reasons: ['Balanced contrast.'],
    );
    final cand3 = _candidate(
      id: 'c3',
      title: 'Casual Look 3',
      topName: 'Linen Shirt',
      reasons: ['Relaxed silhouette.'],
    );
    await tester.pumpWidget(
      RepaintBoundary(
        key: boundary3,
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          home: OutfitRecommendationScreen(
            recommendation: cand1.toRecommendation(),
            candidates: [cand1, cand2, cand3],
            request: const OutfitGenerateRequest(
              occasion: 'casual',
              mood: 'classic',
              fit: 'relaxed',
              colorPalette: 'warm',
            ),
            outfitRepository: _FakeOutfitRepo(),
            wardrobeRepository: wardrobeRepo,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    await _captureScreen(tester, boundary3, 'screen3_your_outfit_390x844.png');
  });
}

class _PendingOutfitRepo extends _FakeOutfitRepo {
  @override
  Future<OutfitCompositionResult> composeOutfits({
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    int limit = 3,
    String? seed,
    String? weatherContext,
  }) => Completer<OutfitCompositionResult>().future;
}
