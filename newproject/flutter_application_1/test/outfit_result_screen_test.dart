import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_save_client.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_result_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _SaveClient extends OutfitScanSaveClient {
  int calls = 0;
  bool success = true;
  @override
  Future<bool> save({required String runId, required Uint8List image}) async {
    calls++;
    return success;
  }
}

const _fixture = {
  'garment': {
    'category': 'tops',
    'color': 'black',
    'fit': 'relaxed',
    'description': 'A relaxed dark top.',
  },
  'outfitSummary': {
    'status': 'rule_based',
    'source': 'complete_look_rules',
    'points': 76,
    'reasons': ['Complete top and bottom foundation'],
    'improvements': [
      'Try a neutral colour with one of the contrasting pieces.',
    ],
    'dimensions': {'colour': 20},
  },
};

void main() {
  void tallView(WidgetTester tester) {
    tester.view.physicalSize = const Size(390, 4000);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
  }

  testWidgets('renders evidence and opens existing detail view', (
    tester,
  ) async {
    tallView(tester);
    await tester.pumpWidget(
      const MaterialApp(home: OutfitResultScreen(analysisResult: _fixture)),
    );
    expect(find.text('Your Outfit Analysis'), findsOneWidget);
    expect(find.text('Good Match'), findsOneWidget);
    expect(find.text('Complete top and bottom foundation'), findsOneWidget);
    await tester.ensureVisible(find.text('View Details'));
    await tester.tap(find.text('View Details'));
    await tester.pumpAndSettle();
    expect(find.text('Outfit Analysis'), findsOneWidget);
    await tester.tap(find.byIcon(Icons.arrow_back_rounded));
    await tester.pumpAndSettle();
    expect(find.text('Your Outfit Analysis'), findsOneWidget);
  });

  testWidgets('improvements passes the scan to the existing stylist', (
    tester,
  ) async {
    tallView(tester);
    Object? handoff;
    final image = Uint8List.fromList([1, 2, 3]);
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (_, _) =>
              OutfitResultScreen(analysisResult: _fixture, imageBytes: image),
        ),
        GoRoute(
          path: '/assistant',
          name: RouteNames.assistant,
          builder: (_, state) {
            handoff = state.extra;
            return const Scaffold(body: Text('Stylist'));
          },
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.ensureVisible(find.text('Try Improvements'));
    await tester.tap(find.text('Try Improvements'));
    await tester.pumpAndSettle();
    expect(find.text('Stylist'), findsOneWidget);
    final data = handoff as ({String draft, Uint8List? image, int epoch});
    expect(data.image, same(image));
    expect(data.draft, contains('black'));
    router.pop();
    await tester.pumpAndSettle();
    expect(find.text('Your Outfit Analysis'), findsOneWidget);
  });

  testWidgets('improvements includes all candidates, summary and non-skipped answers', (
    tester,
  ) async {
    tallView(tester);
    Object? handoff;
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (_, _) => const OutfitResultScreen(
            analysisResult: {
              'garment': {
                'category': 'outerwear',
                'color': 'dark blue',
                'candidates': [
                  {'category': 'tops', 'subcategory': 't-shirt', 'color': 'white'},
                  {'category': 'bottoms', 'subcategory': 'pants', 'color': 'navy'},
                ],
              },
              'outfitSummary': {
                'status': 'rule_based',
                'source': 'complete_look_rules',
                'points': 72,
                'improvements': ['Add a structured layer.'],
              },
            },
            answers: {'comfort': 'Just right', 'occasion': 'Date', 'style': 'Skipped'},
          ),
        ),
        GoRoute(
          path: '/assistant',
          name: RouteNames.assistant,
          builder: (_, state) {
            handoff = state.extra;
            return const Scaffold(body: Text('Stylist'));
          },
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.ensureVisible(find.text('Try Improvements'));
    await tester.tap(find.text('Try Improvements'));
    await tester.pumpAndSettle();
    final data = handoff as ({String draft, Uint8List? image, int epoch});
    expect(data.draft, contains('white'));
    expect(data.draft, contains('navy'));
    expect(data.draft, contains('Add a structured layer.'));
    expect(data.draft, contains('occasion: Date'));
    expect(data.draft, isNot(contains('Skipped')));
  });

  testWidgets('missing evidence never becomes a score', (tester) async {
    tallView(tester);
    await tester.pumpWidget(
      const MaterialApp(
        home: OutfitResultScreen(
          analysisResult: {
            'confidence': 0.88,
            'garment': {'color': 'blue'},
          },
        ),
      ),
    );
    expect(find.text('Suitability unavailable'), findsOneWidget);
    expect(find.text('88%'), findsNothing);
    expect(find.text('Outfit image unavailable'), findsOneWidget);
  });

  testWidgets('save reports failure then success without duplicate calls', (
    tester,
  ) async {
    tallView(tester);
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('test-session');
    final client = _SaveClient()..success = false;
    await tester.pumpWidget(
      MaterialApp(
        home: OutfitResultScreen(
          analysisResult: _fixture,
          runId: 'run',
          imageBytes: Uint8List.fromList([1]),
          saveClient: client,
        ),
      ),
    );
    await tester.ensureVisible(find.text('Save Look'));
    await tester.tap(find.text('Save Look'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Could not save'), findsOneWidget);
    client.success = true;
    await tester.tap(find.text('Save Look'));
    await tester.pumpAndSettle();
    expect(find.text('Look Saved'), findsOneWidget);
    expect(client.calls, 2);
    await tester.pumpWidget(const SizedBox());
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  testWidgets('capture synthetic screen when requested', (tester) async {
    final output = Platform.environment['FANSIVIBE_SCREENSHOT_PATH'];
    if (output == null) return;
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final bytes = File(
      'assets/images/discover_look_modern_classics.jpg',
    ).readAsBytesSync();
    await tester.runAsync(() async {
      for (final entry in {
        if (Platform.environment['FLUTTER_ROOT'] case final String root)
          'MaterialIcons':
              '$root/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
        'Inter': 'assets/fonts/Inter-Variable.ttf',
        'Noto Serif': 'assets/fonts/NotoSerif-Variable.ttf',
      }.entries) {
        final loader = FontLoader(entry.key)
          ..addFont(
            Future.value(
              ByteData.sublistView(File(entry.value).readAsBytesSync()),
            ),
          );
        await loader.load();
      }
    });
    final boundary = GlobalKey();
    await tester.pumpWidget(
      RepaintBoundary(
        key: boundary,
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: FansivibeTheme.lightTheme,
          home: OutfitResultScreen(analysisResult: _fixture, imageBytes: bytes),
        ),
      ),
    );
    await tester.runAsync(() async {
      await precacheImage(MemoryImage(bytes), boundary.currentContext!);
    });
    await tester.pumpAndSettle();
    await tester.runAsync(() async {
      final render =
          boundary.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      final ui.Image image = await render.toImage(pixelRatio: 2);
      final data = await image.toByteData(format: ui.ImageByteFormat.png);
      await File(output).writeAsBytes(data!.buffer.asUint8List());
      image.dispose();
    });
    tester.view.physicalSize = const Size(390, 1250);
    await tester.pumpAndSettle();
    await tester.runAsync(() async {
      final render =
          boundary.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      final image = await render.toImage(pixelRatio: 2);
      final data = await image.toByteData(format: ui.ImageByteFormat.png);
      await File(
        output.replaceFirst('.png', '-full.png'),
      ).writeAsBytes(data!.buffer.asUint8List());
      image.dispose();
    });
  });
}
