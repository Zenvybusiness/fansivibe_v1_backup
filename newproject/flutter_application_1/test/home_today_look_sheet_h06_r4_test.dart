import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_daily_controller.dart';
import 'package:fansivibe/features/home/presentation/widgets/home_daily_value.dart';
import 'package:fansivibe/features/home/presentation/widgets/look_details.dart';
import 'package:fansivibe/features/home/today_look.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

const _capture = bool.fromEnvironment('H06_R4_CAPTURE');

class _FakeTodayRepo extends TodayLookRepositoryImpl {
  _FakeTodayRepo(this.result);
  final TodayLookResult result;

  @override
  Future<TodayLookResult> getTodayLook({
    String? city,
    double? latitude,
    double? longitude,
  }) async => result;
}

Future<void> _captureBoundary(
  WidgetTester tester,
  GlobalKey key,
  String filename,
) async {
  if (!_capture) return;
  await tester.runAsync(() async {
    for (final widget in tester.widgetList<Image>(find.byType(Image))) {
      await precacheImage(widget.image, key.currentContext!);
    }
  });
  await tester.pumpAndSettle();
  final boundary =
      key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  await tester.runAsync(() async {
    final image = await boundary.toImage(pixelRatio: 2);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    final dir = Directory('../../docs/validation/H06_R4');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    await File(
      '${dir.path}/$filename',
    ).writeAsBytes(bytes!.buffer.asUint8List());
    image.dispose();
  });
}

TodayLook _multiItemLook({
  String? imageUrl,
  Map<String, dynamic>? weather,
  bool includeItemImages = true,
}) => TodayLook.fromJson({
  'title': 'Tailored layers',
  'occasion': 'smart_casual',
  if (weather != null) 'weather': weather,
  'description': 'Balanced neutrals built from your recorded wardrobe.',
  'matchScore': 88,
  'styleScore': 82,
  'sourceType': 'wardrobe_derived',
  if (imageUrl != null) 'imageUrl': imageUrl,
  'components': [
    {
      'id': 'item-coat',
      'name': 'Wool overcoat',
      'category': 'outerwear',
      'color': 'camel',
      if (includeItemImages)
        'imageUrl': 'assets/images/discover_item_wool_coat.jpg',
    },
    {
      'id': 'item-shirt',
      'name': 'Oxford button-down',
      'category': 'tops',
      'color': 'white',
      if (includeItemImages)
        'imageUrl': 'assets/images/wp1_city_layers_v1_768.webp',
    },
    {
      'id': 'item-trouser',
      'name': 'Pleated wool trousers',
      'category': 'bottoms',
      'color': 'charcoal',
      if (includeItemImages)
        'imageUrl': 'assets/images/wp3_wardrobe_layers_v1_768.webp',
    },
  ],
  'selectedItemIds': ['item-coat', 'item-shirt', 'item-trouser'],
  'wardrobeContext': {'totalItems': 8, 'matchingItems': 3},
  'reasons': [
    'Matches your smart casual occasion.',
    'Pairs warm camel outerwear with crisp white shirting.',
  ],
});

Future<
  ({List<String> pushedRoutes, List<Object?> pushedExtras, int toggleCount})
>
_openSheet(
  WidgetTester tester, {
  required TodayLook look,
  ThemeData? theme,
  double width = 390,
  double textScale = 1.0,
  GlobalKey? boundaryKey,
}) async {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = Size(width, 844);
  tester.platformDispatcher.textScaleFactorTestValue = textScale;
  addTearDown(() {
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
    tester.platformDispatcher.clearTextScaleFactorTestValue();
  });

  final pushedRoutes = <String>[];
  final pushedExtras = <Object?>[];
  var toggleCount = 0;
  String? savedId;

  const HomeCustomer customer = (epoch: 1, authenticated: true, name: 'Avery');
  final result = TodayLookResult.available(look);
  final daily = HomeDailyController(
    HomeDailySources(
      today: _FakeTodayRepo(result),
      savedId: (_, _) async => savedId,
      remove: (_) async {
        savedId = null;
        toggleCount++;
        return true;
      },
      changed: () {},
      insight: () async => null,
      curated: () async => null,
      trend: () async => null,
      weeks: () async => null,
      streak: () async => null,
    ),
    () => customer,
  )..result = result;
  daily.checked = true;

  final model = HomeExperience(
    customer: customer,
    dailyPrimary: true,
    hero: HomeHero(
      label: 'DAILY',
      title: 'Today',
      description: 'Ready',
      ctaLabel: 'View',
      action: const HomeAction(HomeDestination.outfit, epoch: 1),
      imageAsset: 'assets/images/wp1_city_layers_v1_768.webp',
    ),
    assistance: const [],
    resources: const {},
    adaptive: const [],
    context: HomeCustomerContext(
      customer: customer,
      profileAvailability: HomeDependencyAvailability.ready,
      checkedAt: DateTime(2026, 12, 17),
    ),
  );

  final router = GoRouter(
    initialLocation: '/',
    routes: [
      GoRoute(
        path: '/',
        builder: (context, state) => Scaffold(
          body: SafeArea(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: DailyValue(
                daily: daily,
                model: model,
                onChanged: () => toggleCount++,
                retry: () {},
              ),
            ),
          ),
        ),
      ),
      GoRoute(
        name: RouteNames.dailyOutfit,
        path: '/daily-outfit',
        builder: (context, state) {
          pushedRoutes.add(RouteNames.dailyOutfit);
          pushedExtras.add(state.extra);
          return const Scaffold(body: Text('Daily Outfit Route'));
        },
      ),
      GoRoute(
        name: RouteNames.buildOutfit,
        path: '/build-outfit',
        builder: (context, state) {
          pushedRoutes.add(RouteNames.buildOutfit);
          pushedExtras.add(state.extra);
          return const Scaffold(body: Text('Build Outfit Route'));
        },
      ),
      GoRoute(
        name: RouteNames.wardrobe,
        path: '/wardrobe',
        builder: (context, state) {
          pushedRoutes.add(RouteNames.wardrobe);
          pushedExtras.add(state.extra);
          return const Scaffold(body: Text('Wardrobe Route'));
        },
      ),
    ],
  );

  Widget app = MaterialApp.router(
    theme: theme ?? FansivibeTheme.lightTheme,
    routerConfig: router,
  );
  if (boundaryKey != null) {
    app = RepaintBoundary(key: boundaryKey, child: app);
  }

  await tester.pumpWidget(app);
  await tester.pumpAndSettle();

  await tester.tap(find.text('View Look'));
  await tester.pumpAndSettle();

  return (
    pushedRoutes: pushedRoutes,
    pushedExtras: pushedExtras,
    toggleCount: toggleCount,
  );
}

void main() {
  setUpAll(() async {
    for (final pair in [
      ('Inter', 'assets/fonts/Inter-Variable.ttf'),
      ('Noto Serif', 'assets/fonts/NotoSerif-Variable.ttf'),
      ('MaterialIcons', 'fonts/MaterialIcons-Regular.otf'),
    ]) {
      await (FontLoader(pair.$1)..addFont(rootBundle.load(pair.$2))).load();
    }
  });

  testWidgets(
    'displays multi-item wardrobe composition, item images, names, categories, and customer weather',
    (tester) async {
      final key = GlobalKey();
      final look = _multiItemLook(
        weather: const {
          'applied': true,
          'city': 'Tokyo',
          'condition': 'Clear',
          'temperatureC': 14.0,
          'summary': '14°C · Clear in Tokyo',
        },
      );

      await _openSheet(tester, look: look, boundaryKey: key);

      expect(find.byType(LookDetails), findsOneWidget);
      expect(find.text('Tailored layers'), findsWidgets);
      expect(find.text('14°C · Clear in Tokyo'), findsOneWidget);
      expect(find.text('Smart casual'), findsOneWidget);
      expect(find.text('Wool overcoat'), findsOneWidget);
      expect(find.text('Oxford button-down'), findsOneWidget);
      expect(find.text('Pleated wool trousers'), findsOneWidget);
      expect(find.textContaining('Outerwear'), findsOneWidget);
      expect(find.textContaining('Tops'), findsOneWidget);
      expect(find.textContaining('Bottoms'), findsOneWidget);
      expect(find.text('Seattle'), findsNothing);
      expect(find.text('68°F • Partly Cloudy'), findsNothing);
      expect(tester.takeException(), isNull);

      await _captureBoundary(tester, key, 'today-look-sheet-light.png');
    },
  );

  testWidgets('reuses exact primary outfit image when available on TodayLook', (
    tester,
  ) async {
    final look = _multiItemLook(
      imageUrl: 'assets/images/ui04a-editorial-references.webp',
    );
    await _openSheet(tester, look: look);

    final images = tester
        .widgetList<Image>(
          find.descendant(
            of: find.byType(LookDetails),
            matching: find.byType(Image),
          ),
        )
        .map((img) => img.image)
        .whereType<AssetImage>()
        .map((asset) => asset.assetName)
        .toList();

    expect(images, contains('assets/images/ui04a-editorial-references.webp'));
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'handles missing images gracefully and omits unconfigured weather',
    (tester) async {
      final key = GlobalKey();
      final look = _multiItemLook(includeItemImages: false, weather: null);

      await _openSheet(tester, look: look, boundaryKey: key);

      expect(find.text('Wardrobe preview unavailable'), findsOneWidget);
      expect(find.byIcon(Icons.checkroom_outlined), findsWidgets);
      expect(find.text('Wool overcoat'), findsOneWidget);
      expect(find.text('Seattle'), findsNothing);
      expect(find.text('London'), findsNothing);
      expect(tester.takeException(), isNull);

      await _captureBoundary(
        tester,
        key,
        'today-look-sheet-missing-images.png',
      );
    },
  );

  testWidgets(
    'supports dark theme and narrow 320px width at 1.65x text scale without overflow',
    (tester) async {
      final key = GlobalKey();
      final darkTheme = ThemeData.dark(useMaterial3: true).copyWith(
        colorScheme: ColorScheme.dark(
          primary: const Color(0xFF8AB89E),
          onPrimary: const Color(0xFF10241A),
          surface: const Color(0xFF121612),
          surfaceContainerLowest: const Color(0xFF181D18),
          surfaceContainerLow: const Color(0xFF1E241E),
          surfaceContainer: const Color(0xFF252C25),
          onSurface: const Color(0xFFF2EFE8),
          onSurfaceVariant: const Color(0xFFC2C7BD),
          outlineVariant: const Color(0xFF394139),
        ),
        textTheme: FansivibeTheme.lightTheme.textTheme.apply(
          bodyColor: const Color(0xFFF2EFE8),
          displayColor: const Color(0xFFF2EFE8),
        ),
      );
      final look = _multiItemLook(
        weather: const {
          'applied': true,
          'city': 'Zurich',
          'summary': '9°C · Crisp in Zurich',
        },
      );

      await _openSheet(
        tester,
        look: look,
        theme: darkTheme,
        width: 390,
        boundaryKey: key,
      );
      expect(tester.takeException(), isNull);
      await _captureBoundary(tester, key, 'today-look-sheet-dark.png');

      await _openSheet(
        tester,
        look: look,
        theme: FansivibeTheme.lightTheme,
        width: 320,
        textScale: 1.65,
      );
      expect(tester.takeException(), isNull);
      await tester.scrollUntilVisible(
        find.text('Try This Look'),
        150,
        scrollable: find.byType(Scrollable).last,
      );
      expect(find.text('Try This Look'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('Open wardrobe'),
        150,
        scrollable: find.byType(Scrollable).last,
      );
      expect(find.text('Open wardrobe'), findsOneWidget);
    },
  );

  testWidgets(
    'preserves Try This Look, Build around one piece, and Open wardrobe actions',
    (tester) async {
      final look = _multiItemLook();

      // 1. Try This Look
      var nav = await _openSheet(tester, look: look);
      await tester.scrollUntilVisible(
        find.text('Try This Look'),
        150,
        scrollable: find.byType(Scrollable).last,
      );
      await tester.tap(find.text('Try This Look'));
      await tester.pumpAndSettle();
      expect(nav.pushedRoutes, [RouteNames.dailyOutfit]);
      expect(tester.takeException(), isNull);

      // 2. Build around one piece
      nav = await _openSheet(tester, look: look);
      await tester.scrollUntilVisible(
        find.text('Build around one piece'),
        150,
        scrollable: find.byType(Scrollable).last,
      );
      await tester.tap(find.text('Build around one piece'));
      await tester.pumpAndSettle();
      expect(nav.pushedRoutes, [RouteNames.buildOutfit]);
      expect(nav.pushedExtras.single, <String, String>{
        'preferredItemId': 'item-coat',
        'occasion': 'smart_casual',
      });

      // 3. Open wardrobe
      final contextualLook = _multiItemLook(
        weather: const {
          'applied': true,
          'condition': 'Rain',
          'conditionCode': 'rain',
          'summary': 'Rain in Tokyo',
        },
      );
      nav = await _openSheet(tester, look: contextualLook);
      await tester.scrollUntilVisible(
        find.text('Open wardrobe'),
        150,
        scrollable: find.byType(Scrollable).last,
      );
      await tester.tap(find.text('Open wardrobe'));
      await tester.pumpAndSettle();
      expect(nav.pushedRoutes, [RouteNames.wardrobe]);
      expect(nav.pushedExtras.single, <String, String>{
        'preferredItemId': 'item-coat',
        'requiredItemIds': 'item-coat,item-shirt,item-trouser',
        'occasion': 'smart_casual',
        'weatherContext': 'rain',
        'returnDestination': RouteNames.home,
      });
    },
  );
}
