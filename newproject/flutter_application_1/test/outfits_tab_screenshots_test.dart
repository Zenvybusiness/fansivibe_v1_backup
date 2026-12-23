import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/outfits_tab.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _CaptureRepo implements SavedLooksRepository {
  _CaptureRepo(this.rows);

  final List<SavedLookItem> rows;

  @override
  Future<SavedLookListPage?> listSavedLooks({
    int page = 1,
    int pageSize = 20,
    bool includeItems = true,
  }) async => SavedLookListPage(
    items: page == 1 ? rows : const [],
    page: page,
    pageSize: pageSize,
    total: rows.length,
  );

  @override
  Future<SavedLookItem?> getSavedLook({
    required String id,
    bool includeItems = true,
  }) async => rows.where((r) => r.id == id).firstOrNull;

  @override
  Future<SavedLookDeleteOutcome?> deleteSavedLook({
    required String id,
  }) async => SavedLookDeleteOutcome.deleted;
}

SavedLookItem _look(
  String id,
  String title,
  DateTime createdAt, {
  required String occasion,
  bool archived = false,
  SavedLookWearStats? wear,
}) {
  return SavedLookItem(
    id: id,
    title: title,
    createdAt: createdAt,
    sourceContext: 'outfit',
    wear: wear,
    snapshot: {'occasion': occasion},
    items: [
      HydratedGarmentItem(
        id: 'g-$id-1',
        name: 'Linen Shirt',
        category: 'tops',
        color: 'cream',
        material: 'linen',
        isArchived: archived,
      ),
      HydratedGarmentItem(
        id: 'g-$id-2',
        name: 'Tailored Trousers',
        category: 'bottoms',
        color: 'olive',
        material: 'cotton',
        isArchived: false,
      ),
      HydratedGarmentItem(
        id: 'g-$id-3',
        name: 'Leather Loafers',
        category: 'footwear',
        color: 'brown',
        material: 'leather',
        isArchived: false,
      ),
    ],
  );
}

Future<void> _capture(
  WidgetTester tester,
  GlobalKey key,
  String filename, {
  String folder = 'OUT02',
}) async {
  await tester.runAsync(() async {
    final boundary =
        key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 2.0);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    image.dispose();
    final dir = Directory('../../docs/validation/$folder');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    await File('${dir.path}/$filename')
        .writeAsBytes(bytes!.buffer.asUint8List());
  });
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() async {
    for (final pair in [
      ('Inter', 'assets/fonts/Inter-Variable.ttf'),
      ('Noto Serif', 'assets/fonts/NotoSerif-Variable.ttf'),
      ('MaterialIcons', 'fonts/MaterialIcons-Regular.otf'),
    ]) {
      await (FontLoader(pair.$1)..addFont(rootBundle.load(pair.$2))).load();
    }
  });

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('outfits-screenshot-token');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  for (final width in [320.0, 390.0, 430.0]) {
    testWidgets('capture OUT02 lookbook at ${width.toInt()} logical px', (
      tester,
    ) async {
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      tester.view.physicalSize = Size(width, 900);
      tester.view.devicePixelRatio = 1;

      final key = GlobalKey();
      final refresh = ValueNotifier<int>(0);
      addTearDown(refresh.dispose);
      final repo = _CaptureRepo([
        _look('2', 'Weekend Brunch', DateTime(2026, 12, 20),
            occasion: 'Brunch'),
        _look('1', 'Evening Dinner', DateTime(2026, 12, 10),
            occasion: 'Dinner', archived: true),
      ]);

      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: Scaffold(
            body: RefreshIndicator(
              onRefresh: () async {},
              child: SingleChildScrollView(
                child: RepaintBoundary(
                  key: key,
                  child: OutfitsTab(
                    onCreateOutfit: () {},
                    onAddClothes: () {},
                    hasGarments: true,
                    refreshNotifier: refresh,
                    repository: repo,
                  ),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await _capture(tester, key, 'outfits_${width.toInt()}.png');
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('capture OUT02 lookbook at 390 logical px with 1.3x text scale', (
    tester,
  ) async {
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    tester.view.physicalSize = const Size(390, 900);
    tester.view.devicePixelRatio = 1;

    final key = GlobalKey();
    final refresh = ValueNotifier<int>(0);
    addTearDown(refresh.dispose);
    final repo = _CaptureRepo([
      _look('2', 'Weekend Brunch', DateTime(2026, 12, 20),
          occasion: 'Brunch'),
      _look('1', 'Evening Dinner', DateTime(2026, 12, 10),
          occasion: 'Dinner', archived: true),
    ]);

    await tester.pumpWidget(
      MediaQuery(
        data: const MediaQueryData(textScaler: TextScaler.linear(1.3)),
        child: MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: Scaffold(
            body: RefreshIndicator(
              onRefresh: () async {},
              child: SingleChildScrollView(
                child: RepaintBoundary(
                  key: key,
                  child: OutfitsTab(
                    onCreateOutfit: () {},
                    onAddClothes: () {},
                    hasGarments: true,
                    refreshNotifier: refresh,
                    repository: repo,
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await _capture(tester, key, 'outfits_390_textscale_130.png');
    expect(tester.takeException(), isNull);
  });

  testWidgets('capture OUT03R rediscovery presentation', (tester) async {
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    tester.view.physicalSize = const Size(390, 900);
    tester.view.devicePixelRatio = 1;

    final key = GlobalKey();
    final refresh = ValueNotifier<int>(0);
    addTearDown(refresh.dispose);
    final repo = _CaptureRepo([
      _look('3', 'Museum Saturday', DateTime(2026, 12, 21),
          occasion: 'Weekend',
          wear: SavedLookWearStats(
            wearCount: 4,
            lastWornAt: DateTime.utc(2026, 12, 18),
            hasRecordedWear: true,
          )),
      _look('2', 'Weekend Brunch', DateTime(2026, 12, 20),
          occasion: 'Brunch',
          wear: const SavedLookWearStats(
            wearCount: 0,
            hasRecordedWear: false,
          )),
      _look('1', 'Evening Dinner', DateTime(2026, 12, 10),
          occasion: 'Dinner', archived: true),
    ]);

    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: Scaffold(
          body: RefreshIndicator(
            onRefresh: () async {},
            child: SingleChildScrollView(
              child: RepaintBoundary(
                key: key,
                child: OutfitsTab(
                  onCreateOutfit: () {},
                  onAddClothes: () {},
                  hasGarments: true,
                  refreshNotifier: refresh,
                  repository: repo,
                ),
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await _capture(tester, key, 'outfits_rediscovery_390.png',
        folder: 'OUT03R');
    expect(tester.takeException(), isNull);
  });
}
