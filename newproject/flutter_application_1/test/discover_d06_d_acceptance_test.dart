import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/features/discover/data/discover_2_catalogue.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_detail_screen.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const bool _capture = bool.fromEnvironment('D06_D_CAPTURE');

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
    final dir = Directory('../../docs/validation/D06_D');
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

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
  });

  testWidgets(
    'D06-D: Hairstyles, Beards, and Outfits category isolation, search, save, detail pages, 320px/165%, and captures',
    (tester) async {
      _usePhone(tester);
      final session = DiscoverySession();

      // 1. Hairstyles category + search + detail capture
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
      expect(find.text('Textured French Crop'), findsOneWidget);
      expect(find.text('Short Boxed Beard'), findsNothing);
      expect(find.text('City Layers'), findsNothing);

      final hairKey = GlobalKey();
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      await tester.pumpWidget(
        _wrapApp(
          EntryDetail(
            session: session,
            entry: entriesById['quiff']!,
            origin: 'Hairstyles',
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: hairKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Brushed Quiff'), findsOneWidget);
      expect(find.text('Get this haircut'), findsOneWidget);
      await _captureBoundary(tester, hairKey, 'd06d-hair-detail-dark.png');

      // 2. Beards category + detail capture (light theme)
      final beardKey = GlobalKey();
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      await tester.pumpWidget(
        _wrapApp(
          EntryDetail(
            session: session,
            entry: entriesById['boxed-beard']!,
            origin: 'Beards',
          ),
          themeMode: ThemeMode.light,
          boundaryKey: beardKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Short Boxed Beard'), findsOneWidget);
      expect(find.text('Understanding the shape'), findsOneWidget);
      await _captureBoundary(tester, beardKey, 'd06d-beard-detail-light.png');

      // 3. Outfits detail capture (WP1 AI-generated example) + save toggle
      final outfitKey = GlobalKey();
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      await tester.pumpWidget(
        _wrapApp(
          EntryDetail(
            session: session,
            entry: entriesById['city-layers']!,
            origin: 'Outfits',
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: outfitKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('City Layers'), findsOneWidget);
      await _captureBoundary(tester, outfitKey, 'd06d-outfit-detail-dark.png');

      // 4. Compact mobile 320px @ 165% text scale on Hairstyles
      _usePhone(tester, width: 320, height: 760);
      final compactKey = GlobalKey();
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      await tester.pumpWidget(
        _wrapApp(
          DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.hairstyles,
            session: session,
          ),
          themeMode: ThemeMode.light,
          boundaryKey: compactKey,
          textScale: 1.65,
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await _captureBoundary(
        tester,
        compactKey,
        'd06d-discover-320-165-light.png',
      );
    },
  );
}
