import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:fansivibe/features/wardrobe/data/garment_client.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_extraction_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart'
    show ClothingItemCard;
import 'dart:async';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_screen.dart';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/describe_clothes_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_overview.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_category_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _Repository implements WardrobeRepository {
  final saved = <WardrobeItemData>[];
  List<WardrobeItemData> collection = const [];
  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async => collection;
  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async =>
      collection.where((item) => item.id == itemId).firstOrNull;
  @override
  Future<WardrobeInsightData?> getInsight() async => null;
  @override
  Future<WearSummary?> getWearSummary() async => null;
  bool failNext = false;

  @override
  Future<WardrobeItemData?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
  }) async {
    if (failNext) {
      failNext = false;
      return null;
    }
    final item = WardrobeItemData(
      id: saved.length.toString(),
      name: name,
      category: category,
      color: color,
      material: material,
    );
    saved.add(item);
    return item;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _PendingRepository extends _Repository {
  final pending = Completer<WardrobeItemData?>();
  @override
  Future<WardrobeItemData?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
  }) => pending.future;
}

const _top = WardrobeItemData(
  id: '1',
  name: 'A very long navy cotton shirt',
  category: 'tops',
  color: 'Navy',
);
const _bottom = WardrobeItemData(
  id: '2',
  name: 'Chinos',
  category: 'bottoms',
  color: 'Beige',
);
const _shoe = WardrobeItemData(
  id: '3',
  name: 'Sneakers',
  category: 'footwear',
  color: 'White',
);

void main() {
  setUpAll(() async {
    for (final font in [
      ('Inter', 'assets/fonts/Inter-Variable.ttf'),
      ('Noto Serif', 'assets/fonts/NotoSerif-Variable.ttf'),
    ]) {
      final loader = FontLoader(font.$1)..addFont(rootBundle.load(font.$2));
      await loader.load();
    }
    final icons = FontLoader('MaterialIcons')
      ..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'));
    await icons.load();
  });
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('d2-test');
  });
  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  test(
    'description identifies explicit attributes and leaves unknowns unknown',
    () {
      final candidates = interpretClothes(
        'A navy cotton shirt and beige chinos, something unusual',
      );
      expect(candidates, hasLength(3));
      expect(candidates[0].category, 'tops');
      expect(candidates[0].color, 'Navy');
      expect(candidates[0].material, 'Cotton');
      expect(candidates[1].category, 'bottoms');
      expect(candidates[2].category, isNull);
      expect(candidates[2].color, isNull);
      expect(AddItemConfig.supportedColor('brown'), 'Brown');
      expect(AddItemConfig.supportedColor('tan'), 'Tan');
      expect(AddItemConfig.supportedColor('red'), isNull);
      expect(interpretClothes('navy white shirt').single.color, isNull);
      expect(
        interpretClothes('denim jacket').single.subcategory,
        'Denim Jacket',
      );
    },
  );

  testWidgets('wardrobe opens overview and switches collection sections', (
    tester,
  ) async {
    final repo = _Repository()..collection = const [_top, _bottom, _shoe];
    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: WardrobeScreen(repository: repo),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('FROM YOUR COLLECTION'), findsOneWidget);
    await tester.tap(find.text('My clothes'));
    await tester.pumpAndSettle();
    expect(find.text('Search your clothes'), findsOneWidget);
    await tester.tap(find.text('Outfits'));
    await tester.pumpAndSettle();
    expect(find.text('Saved outfits'), findsOneWidget);
    await tester.tap(find.text('Overview'));
    await tester.pumpAndSettle();
    expect(find.text('FROM YOUR COLLECTION'), findsOneWidget);
  });

  testWidgets('overview uses actual core availability and labels examples', (
    tester,
  ) async {
    Future<void> render(List<WardrobeItemData> items) => tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: Scaffold(
          body: SingleChildScrollView(
            child: WardrobeOverview(
              items: items,
              onAdd: () {},
              onScan: () {},
              onClothes: () {},
              onCategory: (_) {},
              onItem: (_) {},
              onAction: (_) {},
            ),
          ),
        ),
      ),
    );
    await render([]);
    expect(find.text('YOUR SMART WARDROBE'), findsOneWidget);
    expect(find.text('Example top'), findsOneWidget);
    expect(find.text('Example bottom'), findsOneWidget);
    expect(find.text('Example footwear'), findsOneWidget);
    expect(
      tester
          .widget<WardrobeCategoryCard>(
            find.byWidgetPredicate(
              (w) => w is WardrobeCategoryCard && w.category == 'all',
            ),
          )
          .count,
      0,
    );
    await render([_top, _top, _top]);
    expect(find.text('Build your next look.'), findsOneWidget);
    expect(find.text('Style this outfit'), findsNothing);
    await render([_top, _bottom, _shoe]);
    expect(find.text('FROM YOUR COLLECTION'), findsOneWidget);
    expect(find.text('Style this outfit'), findsOneWidget);
  });

  testWidgets(
    'text review requires confirmation and preserves failed candidates',
    (tester) async {
      final repo = _Repository()..failNext = true;
      await tester.pumpWidget(
        MaterialApp(home: DescribeClothesScreen(repository: repo)),
      );
      await tester.enterText(
        find.byType(TextField),
        'navy cotton shirt and beige chinos',
      );
      await tester.ensureVisible(find.text('Review description'));
      await tester.tap(find.text('Review description'));
      await tester.pumpAndSettle();
      expect(repo.saved, isEmpty);
      await tester.scrollUntilVisible(
        find.text('Confirm and add'),
        250,
        scrollable: find
            .descendant(
              of: find.byType(ListView),
              matching: find.byType(Scrollable),
            )
            .first,
      );
      await tester.ensureVisible(find.text('Confirm and add'));
      await tester.tap(find.text('Confirm and add'));
      await tester.pumpAndSettle();
      expect(repo.saved, hasLength(1));
      expect(
        find.textContaining('Remaining items could not be saved'),
        findsOneWidget,
      );
      await tester.tap(find.text('Confirm and add'));
      await tester.pumpAndSettle();
      expect(repo.saved, hasLength(2));
    },
  );

  testWidgets('description clears on account switch during a save', (
    tester,
  ) async {
    final repo = _PendingRepository();
    await tester.pumpWidget(
      MaterialApp(home: DescribeClothesScreen(repository: repo)),
    );
    await tester.enterText(find.byType(TextField), 'navy cotton shirt');
    await tester.ensureVisible(find.text('Review description'));
    await tester.tap(find.text('Review description'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Confirm and add'));
    await tester.tap(find.text('Confirm and add'));
    await tester.pump();
    await AuthSession.saveSession('another-account');
    repo.pending.complete(_top);
    await tester.pumpAndSettle();
    expect(find.text('Unclassified garment'), findsNothing);
    expect(find.text('Confirm and add'), findsNothing);
    expect(find.text('Describe my clothes'), findsOneWidget);
    expect(
      tester.widget<TextField>(find.byType(TextField)).controller!.text,
      isEmpty,
    );
  });

  testWidgets(
    'add clothes provides real entry choices and category selection',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: const AddWardrobeCategoryScreen(),
        ),
      );
      expect(find.text('Scan clothes'), findsOneWidget);
      expect(find.text('Describe my clothes'), findsOneWidget);
      await tester.ensureVisible(find.text('Accessories'));
      await tester.tap(find.text('Accessories'));
      await tester.pump();
      await tester.ensureVisible(find.text('Clothing type'));
      await tester.tap(find.text('Clothing type'));
      await tester.pumpAndSettle();
      expect(find.text('Belt'), findsOneWidget);
    },
  );

  testWidgets('capture full resolution Wardrobe screens for review', (
    tester,
  ) async {
    if (!const bool.fromEnvironment('CAPTURE_WARDROBE')) return;
    final boundary = GlobalKey();
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 1800);
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    Future<void> show(String name, Widget screen, {bool route = false}) async {
      final navigator = GlobalKey<NavigatorState>();
      await tester.pumpWidget(
        RepaintBoundary(
          key: boundary,
          child: MaterialApp(
            key: ValueKey(name),
            navigatorKey: navigator,
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            home: route ? const Scaffold() : screen,
          ),
        ),
      );
      if (route) {
        navigator.currentState!.push(
          MaterialPageRoute<void>(builder: (_) => screen),
        );
      }
      await tester.pumpAndSettle();
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 350)),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    }

    Future<void> capture(String name, {double height = 1800}) async {
      await tester.runAsync(() async {
        final render =
            boundary.currentContext!.findRenderObject()!
                as RenderRepaintBoundary;
        final image = await render.toImage(pixelRatio: 2);
        final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
        await File(
          '.dart_tool/wardrobe-d2-full-$name.png',
        ).writeAsBytes(bytes!.buffer.asUint8List());
        image.dispose();
      });
    }

    final imageData = await rootBundle.load(
      'assets/images/discover_item_samba.jpg',
    );
    final shoe = _shoe.copyWith(
      color: 'Black',
      imageBytes: imageData.buffer.asUint8List(),
    );
    final coatData = await rootBundle.load(
      'assets/images/discover_item_wool_coat.jpg',
    );
    final coat = WardrobeItemData(
      id: 'coat',
      name: 'Wool coat',
      category: 'outerwear',
      color: 'Beige',
      material: 'Wool',
      imageBytes: coatData.buffer.asUint8List(),
    );
    for (final state in [
      ('zero', <WardrobeItemData>[]),
      ('partial', <WardrobeItemData>[_top, coat]),
      ('returning', <WardrobeItemData>[_top, _bottom, shoe, coat]),
    ]) {
      await show(
        state.$1,
        WardrobeScreen(repository: _Repository()..collection = state.$2),
      );
      await capture('overview-${state.$1}');
    }
    tester.view.physicalSize = const Size(390, 1250);
    await show(
      'clothes',
      WardrobeScreen(
        initialSection: WardrobeSection.clothes,
        repository: _Repository()..collection = [_top, _bottom, shoe, coat],
      ),
    );
    await capture('my-clothes');
    tester.view.physicalSize = const Size(390, 1800);
    await show('add', const AddWardrobeCategoryScreen(), route: true);
    await capture('add-clothes');
    tester.view.physicalSize = const Size(390, 844);
    await show(
      'describe',
      DescribeClothesScreen(repository: _Repository()),
      route: true,
    );
    await tester.enterText(
      find.byType(TextField),
      'A navy cotton shirt and beige chinos',
    );
    await tester.ensureVisible(find.text('Review description'));
    await tester.tap(find.text('Review description'));
    await tester.pumpAndSettle();
    await capture('describe-clothes');
    final client = GarmentClient(
      pollInterval: Duration.zero,
      client: MockClient((request) async {
        if (request.method == 'POST' &&
            request.url.path == '/v1/analysis/garment') {
          return http.Response(jsonEncode({'run_id': 'visual-run'}), 202);
        }
        if (request.url.path == '/v1/analysis/runs/visual-run') {
          return http.Response(
            jsonEncode({
              'run_id': 'visual-run',
              'status': 'completed',
              'result': {
                'candidates': [
                  {
                    'id': 'shoe',
                    'category': 'footwear',
                    'subcategory': 'Sneakers',
                    'color': 'white',
                    'material': 'leather',
                    'confidence': 0.92,
                    'needs_review': true,
                    'has_crop': false,
                  },
                ],
              },
            }),
            200,
          );
        }
        return http.Response('{}', 404);
      }),
    );
    await show(
      'extraction',
      WardrobeExtractionScreen(
        initialImageBytes: imageData.buffer.asUint8List(),
        garmentClient: client,
        repository: _Repository(),
      ),
      route: true,
    );
    expect(find.textContaining('Extracted Garments'), findsOneWidget);
    await capture('extraction-review');
    await tester.tap(find.byTooltip('Inspect garment'));
    await tester.pumpAndSettle();
    await capture('extraction-inspect');
    await show(
      'detail',
      WardrobeItemDetailsScreen(
        itemId: 'coat',
        repository: _Repository()..collection = [coat],
      ),
      route: true,
    );
    await capture('garment-details');
    await tester.pumpWidget(const SizedBox());
    client.dispose();
  });

  testWidgets('render overview and add at mobile widths', (tester) async {
    const capture = bool.fromEnvironment('CAPTURE_WARDROBE');
    final boundary = GlobalKey();
    for (final width in [360.0, 390.0]) {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = Size(width, 800);
      await tester.pumpWidget(
        RepaintBoundary(
          key: boundary,
          child: MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            home: WardrobeScreen(
              repository: _Repository()
                ..collection = const [_top, _bottom, _shoe],
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      if (capture) {
        await tester.runAsync(() async {
          final render =
              boundary.currentContext!.findRenderObject()!
                  as RenderRepaintBoundary;
          final image = await render.toImage();
          final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
          await File(
            '.dart_tool/wardrobe-d2-overview-' +
                width.toInt().toString() +
                '.png',
          ).writeAsBytes(bytes!.buffer.asUint8List());
          image.dispose();
        });
      }
      if (capture) {
        await tester.pumpWidget(
          RepaintBoundary(
            key: boundary,
            child: MaterialApp(
              debugShowCheckedModeBanner: false,
              theme: FansivibeTheme.lightTheme,
              home: WardrobeScreen(
                key: const ValueKey('collection-capture'),
                initialSection: WardrobeSection.clothes,
                repository: _Repository()
                  ..collection = const [_top, _bottom, _shoe],
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        await tester.runAsync(() async {
          final render =
              boundary.currentContext!.findRenderObject()!
                  as RenderRepaintBoundary;
          final image = await render.toImage();
          final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
          await File(
            '.dart_tool/wardrobe-d2-collection-${width.toInt()}.png',
          ).writeAsBytes(bytes!.buffer.asUint8List());
          image.dispose();
        });
        await tester.ensureVisible(find.byType(ClothingItemCard).first);
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        await tester.runAsync(() async {
          final render =
              boundary.currentContext!.findRenderObject()!
                  as RenderRepaintBoundary;
          final image = await render.toImage();
          final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
          await File(
            '.dart_tool/wardrobe-d2-collection-grid-${width.toInt()}.png',
          ).writeAsBytes(bytes!.buffer.asUint8List());
          image.dispose();
        });
      }
      await tester.pumpWidget(
        RepaintBoundary(
          key: boundary,
          child: MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            home: const AddWardrobeCategoryScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      if (capture) {
        await tester.runAsync(() async {
          final render =
              boundary.currentContext!.findRenderObject()!
                  as RenderRepaintBoundary;
          final image = await render.toImage();
          final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
          await File(
            '.dart_tool/wardrobe-d2-add-' + width.toInt().toString() + '.png',
          ).writeAsBytes(bytes!.buffer.asUint8List());
          image.dispose();
        });
      }
    }
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
  });
}
