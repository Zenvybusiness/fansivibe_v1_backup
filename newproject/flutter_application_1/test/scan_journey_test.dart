import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker/image_picker.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_scan_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_processing_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/scan_stylist_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_result_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

const snapshot = <String, dynamic>{
  'garment': {
    'category': 'tops',
    'color': 'white',
    'fit': 'relaxed',
    'description': 'A white shirt with a relaxed shape.',
    'candidates': [
      {'category': 'tops', 'color': 'white', 'fit': 'relaxed'},
      {'category': 'bottoms', 'color': 'navy'},
    ],
  },
  'outfitSummary': {
    'status': 'rule_based',
    'source': 'complete_look_rules',
    'points': 76,
    'reasons': [
      'Complete top and bottom foundation',
      'Balanced, neutral-anchored color coordination',
    ],
    'improvements': <String>[],
    'dimensions': {'colour': 20},
  },
};

class _CompletedClient extends OutfitScanClient {
  @override
  Future<OutfitAnalysisRunResult> getAnalysisRun(String runId) async =>
      const OutfitAnalysisRunResult(
        statusCode: 200,
        data: {'status': 'completed', 'result': snapshot},
      );
}

void main() {
  testWidgets(
    'four screens render and optional answers can be skipped or corrected',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final image = File(
        'assets/images/discover_look_modern_classics.jpg',
      ).readAsBytesSync();
      final output = Platform.environment['FANSIVIBE_JOURNEY_SCREENSHOTS'];
      if (output != null) {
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
      }
      final boundary = GlobalKey();
      Future<void> show(Widget screen, String name) async {
        await tester.pumpWidget(
          RepaintBoundary(
            key: boundary,
            child: MaterialApp(
              theme: FansivibeTheme.lightTheme,
              debugShowCheckedModeBanner: false,
              home: screen,
            ),
          ),
        );
        await tester.pump();
        await tester.runAsync(() async {
          await precacheImage(MemoryImage(image), boundary.currentContext!);
        });
        await tester.pump(const Duration(milliseconds: 300));
        if (name == '01-scan') {
          await tester.ensureVisible(find.text('Choose from Gallery'));
          await tester.pump();
          await tester.tap(find.text('Choose from Gallery'));
          await tester.pump(const Duration(milliseconds: 500));
        }
        if (output != null) {
          await tester.runAsync(() async {
            final render =
                boundary.currentContext!.findRenderObject()!
                    as RenderRepaintBoundary;
            final picture = await render.toImage(pixelRatio: 2);
            final bytes = await picture.toByteData(
              format: ui.ImageByteFormat.png,
            );
            await File(
              '$output/$name.png',
            ).writeAsBytes(bytes!.buffer.asUint8List());
            picture.dispose();
          });
        }
      }

      await show(
        OutfitScanScreen(
          pickImage: (_) async => XFile.fromData(image, name: 'look.jpg'),
        ),
        '01-scan',
      );
      expect(find.text('Analyze Photo'), findsOneWidget);

      await show(
        OutfitProcessingScreen(
          runId: 'fixture',
          imageBytes: image,
          client: _CompletedClient(),
        ),
        '02-analysis',
      );
      expect(find.text('Scan observations ready'), findsOneWidget);
      expect(find.textContaining('tops'), findsWidgets);
      expect(find.text('Continue to AI Stylist'), findsOneWidget);

      await show(
        ScanStylistScreen(snapshot: snapshot, image: image),
        '03-stylist',
      );
      await tester.ensureVisible(find.text('Too tight'));
      await tester.pump();
      await tester.tap(find.text('Too tight'));
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.text('Where are you planning to wear it?'), findsOneWidget);
      await tester.ensureVisible(find.text('Skip').at(1));
      await tester.pump();
      await tester.tap(find.text('Skip').at(1));
      await tester.pump(const Duration(milliseconds: 500));
      await tester.ensureVisible(find.text('Edit').first);
      await tester.pump();
      await tester.tap(find.text('Edit').first);
      await tester.pump(const Duration(milliseconds: 500));
      await tester.ensureVisible(find.text('Just right'));
      await tester.pump();
      await tester.tap(find.text('Just right'));
      await tester.pump(const Duration(milliseconds: 500));

      await show(
        OutfitResultScreen(
          analysisResult: snapshot,
          imageBytes: image,
          answers: const {
            'comfort': 'Too tight',
            'occasion': 'Work',
            'style': 'Classic',
          },
        ),
        '04-result',
      );
      expect(find.text('Your Outfit Analysis'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('Your comfort: Too tight'),
        400,
      );
      expect(find.text('Your comfort: Too tight'), findsOneWidget);
    },
  );
}
