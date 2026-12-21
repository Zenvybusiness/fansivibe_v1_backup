import 'dart:convert';
import 'dart:async';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/wardrobe/data/garment_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_composition_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_category_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/describe_clothes_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_experience_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_extraction_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_overview.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const fixtureItems = [
  WardrobeItemData(
    id: '11111111-1111-4111-8111-111111111111',
    name: 'Navy cotton shirt',
    category: 'tops',
    color: 'navy',
    material: 'cotton',
    isFavorite: true,
  ),
  WardrobeItemData(
    id: '22222222-2222-4222-8222-222222222222',
    name: 'Charcoal trousers',
    category: 'bottoms',
    color: 'charcoal',
    material: 'wool',
  ),
  WardrobeItemData(
    id: '33333333-3333-4333-8333-333333333333',
    name: 'White sneakers',
    category: 'footwear',
    color: 'white',
  ),
  WardrobeItemData(
    id: '44444444-4444-4444-8444-444444444444',
    name: 'Olive jacket',
    category: 'outerwear',
    color: 'khaki',
  ),
];

class RenderRepository implements WardrobeRepository {
  RenderRepository(this.items);
  final List<WardrobeItemData> items;
  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async => page == 1 ? items : [];
  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async =>
      items.where((i) => i.id == itemId).firstOrNull;
  @override
  Future<WardrobeInsightData?> getInsight() async => null;
  @override
  Future<WearSummary?> getWearSummary() async => items.length < 2
      ? null
      : WearSummary(
          totalWears: 6,
          wearCounts: {fixtureItems[0].id: 4, fixtureItems[1].id: 2},
          lastWorn: {},
          mostWornItemIds: [fixtureItems[0].id],
          leastWornItemIds: [fixtureItems[1].id],
          unwornItemIds: [fixtureItems[2].id, fixtureItems[3].id],
          recentlyWornItemIds: [fixtureItems[0].id],
          wearsByCategory: {'tops': 4, 'bottoms': 2},
        );
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class RenderComposition extends WardrobeCompositionClient {
  @override
  Future<Map<String, dynamic>?> matches(String id) async => {
    'id': id,
    'title': 'Workday layers',
    'source': 'saved_outfit',
    'requirements': [
      for (final item in fixtureItems.take(3))
        {
          'reference': {
            'name': item.name,
            'category': item.category,
            'color': item.color,
          },
          'matches': [
            {'id': item.id, 'kind': 'recorded_match'},
          ],
        },
    ],
  };
  @override
  Future<Map<String, dynamic>?> references(int page) async => {
    'items': [
      {
        'id': 'fixture',
        'title': 'Workday layers',
        'snapshot': {
          'selectedOccasion': 'office',
          'components': [
            for (final i in fixtureItems.take(3))
              {
                'id': i.id,
                'name': i.name,
                'category': i.category,
                'color': i.color,
              },
          ],
        },
      },
    ],
    'hasMore': false,
  };
  @override
  Future<Map<String, dynamic>?> outfitUsage() async => {
    'outfitWearGroups': 2,
    'complete': true,
  };
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(() async {
    final icons = FontLoader('MaterialIcons')
      ..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'));
    await icons.load();
    for (final entry in {
      'Inter': 'Inter-Variable.ttf',
      'Noto Serif': 'NotoSerif-Variable.ttf',
    }.entries) {
      final loader = FontLoader(entry.key)
        ..addFont(rootBundle.load('assets/fonts/${entry.value}'));
      await loader.load();
    }
  });
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('visual-fixture-session');
  });
  testWidgets('Render approved Wardrobe screens with synthetic fixtures', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final output = Directory('../../docs/validation/wardrobe_ui_03');
    const saveScreenshots = bool.fromEnvironment('CAPTURE_WARDROBE_UI');
    if (saveScreenshots) output.createSync(recursive: true);
    final boundary = GlobalKey();
    Future<void> mount(Widget screen) async {
      await tester.pumpWidget(
        RepaintBoundary(
          key: boundary,
          child: MaterialApp(
            key: UniqueKey(),
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            home: screen,
          ),
        ),
      );
      await tester.pumpAndSettle();
    }

    Future<void> capture(String name) async {
      await tester.pumpAndSettle();
      if (!saveScreenshots) return;
      final render =
          boundary.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      await tester.runAsync(() async {
        final image = await render.toImage(pixelRatio: 2);
        final data = await image.toByteData(format: ui.ImageByteFormat.png);
        File(
          '${output.path}/$name.png',
        ).writeAsBytesSync(data!.buffer.asUint8List());
        image.dispose();
      });
    }

    Future<void> mountRoute(Widget screen) async {
      await mount(const Scaffold());
      tester
          .state<NavigatorState>(find.byType(Navigator).first)
          .push<void>(MaterialPageRoute(builder: (_) => screen));
      await tester.pumpAndSettle();
    }

    Future<void> captureExpanded(String name) async {
      tester.view.physicalSize = const Size(390, 1500);
      await capture('$name-full');
      tester.view.physicalSize = const Size(390, 844);
      await tester.pumpAndSettle();
    }

    Future<void> tap(Finder finder) async {
      await Scrollable.ensureVisible(tester.element(finder), alignment: .5);
      await tester.pumpAndSettle();
      await tester.tap(finder);
      await tester.pumpAndSettle();
    }

    for (final fixture in [
      ('01-overview-new', <WardrobeItemData>[]),
      ('02-overview-partial', fixtureItems.take(1).toList()),
      ('03-overview-returning', fixtureItems),
    ]) {
      await mount(
        WardrobeScreen(
          key: ValueKey(fixture.$1),
          repository: RenderRepository(fixture.$2),
        ),
      );
      await capture(fixture.$1);
      tester.view.physicalSize = const Size(390, 1500);
      await tester.pumpAndSettle();
      await capture('${fixture.$1}-full');
      tester.view.physicalSize = const Size(390, 844);
      await tester.pumpAndSettle();
    }
    await mount(
      WardrobeScreen(
        key: const ValueKey('clothes'),
        repository: RenderRepository(fixtureItems),
        initialSection: WardrobeSection.clothes,
      ),
    );
    await capture('04-my-clothes');
    await captureExpanded('04-my-clothes');
    await tap(find.text('Filter'));
    await capture('17-filter-sheet');
    tester.state<NavigatorState>(find.byType(Navigator).first).pop();
    await tester.pumpAndSettle();
    await tap(find.text('Sort'));
    await capture('18-sort-sheet');
    await mount(const AddWardrobeCategoryScreen());
    await capture('05-add-clothes');
    await captureExpanded('05-add-clothes');
    await mountRoute(const DescribeClothesScreen());
    await tester.enterText(
      find.byType(TextField),
      'Navy cotton shirt and black trousers',
    );
    await tap(find.text('Review description'));
    await capture('06-describe-clothes');
    await tap(find.text('Correct').first);
    await capture('19-description-correction');
    // Capture a representative drawing as the fixture's original image.
    final photoBoundary = GlobalKey();
    await mount(
      Scaffold(
        body: Center(
          child: RepaintBoundary(
            key: photoBoundary,
            child: const ColoredBox(
              color: Color(0xfff4f1e9),
              child: SizedBox(
                width: 260,
                height: 300,
                child: WardrobeIllustration(
                  category: 'tops',
                  color: Color(0xff263e65),
                ),
              ),
            ),
          ),
        ),
      ),
    );
    final illustration =
        photoBoundary.currentContext!.findRenderObject()!
            as RenderRepaintBoundary;
    late Uint8List photo;
    await tester.runAsync(() async {
      final image = await illustration.toImage();
      final data = await image.toByteData(format: ui.ImageByteFormat.png);
      photo = data!.buffer.asUint8List();
      image.dispose();
    });
    // Decode the synthetic image before capturing the thumbnail in fake time.
    await tester.runAsync(() async {
      final ready = Completer<void>();
      final stream = MemoryImage(photo).resolve(ImageConfiguration.empty);
      late ImageStreamListener listener;
      listener = ImageStreamListener((info, _) {
        info.dispose();
        stream.removeListener(listener);
        ready.complete();
      }, onError: (error, _) => ready.completeError(error));
      stream.addListener(listener);
      await ready.future;
    });
    const run = 'fixture-run';
    final httpClient = MockClient((request) async {
      if (request.method == 'POST' &&
          request.url.path == '/v1/analysis/garment') {
        return http.Response(jsonEncode({'run_id': run}), 202);
      }
      if (request.method == 'GET' &&
          request.url.path == '/v1/analysis/runs/$run') {
        return http.Response(
          jsonEncode({
            'run_id': run,
            'status': 'completed',
            'result': {
              'sourceRunId': run,
              'extraction_method': 'vlm_bounding_box_crop',
              'has_segmentation_mask': false,
              'candidates': [
                {
                  'id': 'fixture-top',
                  'category': 'tops',
                  'subcategory': 'Navy shirt',
                  'color': 'navy',
                  'material': 'cotton',
                  'needs_review': true,
                  'has_crop': false,
                  'has_segmentation_mask': false,
                },
              ],
            },
          }),
          200,
        );
      }
      if (request.method == 'DELETE') return http.Response('{}', 200);
      return http.Response('{}', 404);
    });
    await mountRoute(
      WardrobeExtractionScreen(
        initialImageBytes: photo,
        garmentClient: GarmentClient(
          client: httpClient,
          pollInterval: Duration.zero,
          baseUrl: 'http://fixture.invalid',
        ),
      ),
    );
    await capture('07-extraction-review');
    await tap(find.byTooltip('Edit garment'));
    await capture('20-extraction-correction');
    tester.state<NavigatorState>(find.byType(Navigator).first).pop();
    await tester.pumpAndSettle();
    expect(find.byTooltip('Inspect garment'), findsOneWidget);
    await tap(find.byTooltip('Inspect garment'));
    await capture('08-extraction-inspection');
    await tap(find.text('How this preview was detected'));
    await capture('21-extraction-detection-details');
    await mountRoute(
      WardrobeItemDetailsScreen(
        itemId: fixtureItems.first.id,
        item: fixtureItems.first,
        repository: RenderRepository(fixtureItems),
      ),
    );
    await capture('09-garment-details');
    await tap(find.text('Delete'));
    await capture('22-garment-delete-confirmation');
    await mount(
      WardrobeScreen(
        key: const ValueKey('match'),
        repository: RenderRepository(fixtureItems),
      ),
    );
    await tap(find.byType(WardrobeActionCard).first);
    expect(find.text('Select a garment to match'), findsOneWidget);
    await capture('10-match-my-clothes');
    for (final fixture in [
      ('11-studio-empty', WardrobeExperience.studio, <String>[]),
      (
        '12-studio-populated',
        WardrobeExperience.studio,
        fixtureItems.take(3).map((i) => i.id).toList(),
      ),
      ('13-recreate', WardrobeExperience.recreate, <String>[]),
      ('14-occasion', WardrobeExperience.occasion, <String>[]),
      ('15-saved-outfits', WardrobeExperience.saved, <String>[]),
      ('16-insights', WardrobeExperience.insights, <String>[]),
    ]) {
      await mountRoute(
        WardrobeExperienceScreen(
          key: ValueKey(fixture.$1),
          mode: fixture.$2,
          items: fixtureItems,
          initialIds: fixture.$3,
          client: RenderComposition(),
          repository: RenderRepository(fixtureItems),
        ),
      );
      if (fixture.$2 == WardrobeExperience.recreate) {
        await tap(find.text('Workday layers'));
        await tap(find.text('Navy cotton shirt'));
      }
      await capture(fixture.$1);
      if (fixture.$1 == '11-studio-empty') {
        expect(find.text('0 selected pieces'), findsOneWidget);
        await tap(find.text('Add').first);
        await capture('23-studio-garment-picker');
      }
      if (fixture.$1 == '12-studio-populated') {
        expect(find.text('3 selected pieces'), findsOneWidget);
        await tap(find.text('Event, weather and styling goal'));
        await capture('24-studio-context');
      }
      if (fixture.$1 == '15-saved-outfits') {
        await tap(find.text('Workday layers'));
        await capture('25-saved-outfit-details');
        await tap(find.text('Record wear'));
        await capture('26-saved-outfit-wear-confirmation');
        tester.state<NavigatorState>(find.byType(Navigator).first).pop();
        await tester.pumpAndSettle();
        await tap(find.text('Remove saved outfit'));
        await capture('27-saved-outfit-remove-confirmation');
      }
      if (fixture.$1 == '16-insights') {
        expect(find.text('Collection by category'), findsOneWidget);
      }
    }
    await tester.pumpWidget(const SizedBox());
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  testWidgets('Wardrobe layouts fit phone widths with larger text', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(() async {
      await AuthSession.clearSession();
      AuthSession.resetForTest();
    });
    for (final width in [320.0, 360.0, 390.0, 430.0, 480.0]) {
      tester.view.physicalSize = Size(width, 844);
      for (final screen in [
        WardrobeScreen(repository: RenderRepository(fixtureItems)),
        WardrobeScreen(
          repository: RenderRepository(fixtureItems),
          initialSection: WardrobeSection.clothes,
        ),
        const AddWardrobeCategoryScreen(),
        const DescribeClothesScreen(),
        const WardrobeExperienceScreen(
          mode: WardrobeExperience.studio,
          items: fixtureItems,
        ),
        const WardrobeExperienceScreen(
          mode: WardrobeExperience.occasion,
          items: fixtureItems,
        ),
      ]) {
        await tester.pumpWidget(
          MaterialApp(
            key: UniqueKey(),
            debugShowCheckedModeBanner: false,
            theme: FansivibeTheme.lightTheme,
            builder: (context, child) => MediaQuery(
              data: MediaQuery.of(
                context,
              ).copyWith(textScaler: const TextScaler.linear(1.3)),
              child: child!,
            ),
            home: screen,
          ),
        );
        await tester.pumpAndSettle();
        expect(
          tester.takeException(),
          isNull,
          reason: 'Width $width, ${screen.runtimeType}',
        );
      }
    }
    await tester.pumpWidget(const SizedBox());
  });
}
