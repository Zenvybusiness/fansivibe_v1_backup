import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/features/outfit_scan/presentation/scan_stylist_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

void main() {
  for (final size in const [Size(1440, 900), Size(768, 1024), Size(390, 844)]) {
    testWidgets('stylist renders at ${size.width} x ${size.height}', (
      tester,
    ) async {
      tester.view.physicalSize = size;
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final image = File(
        'assets/images/discover_look_modern_classics.jpg',
      ).readAsBytesSync();
      final dartRoot = File(Platform.resolvedExecutable).parent.parent.parent;
      final materialIconsPath =
          '${dartRoot.path}/artifacts/material_fonts/MaterialIcons-Regular.otf';
      await tester.runAsync(() async {
        for (final entry in {
          if (File(materialIconsPath).existsSync())
            'MaterialIcons': materialIconsPath,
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
      final key = GlobalKey();
      await tester.pumpWidget(
        RepaintBoundary(
          key: key,
          child: MaterialApp(
            theme: FansivibeTheme.lightTheme,
            debugShowCheckedModeBanner: false,
            home: ScanStylistScreen(
              snapshot: const {
                'garment': {
                  'description': 'A white shirt with a relaxed shape.',
                },
              },
              image: image,
            ),
          ),
        ),
      );
      await tester.pump();
      expect(tester.takeException(), isNull);
      expect(find.text('Your AI Stylist'), findsOneWidget);
      await tester.ensureVisible(find.text('Just right'));
      await tester.tap(find.text('Just right'));
      await tester.pump();
      expect(
        tester
            .widget<ChoiceChip>(find.widgetWithText(ChoiceChip, 'Just right'))
            .selected,
        isTrue,
      );
      await tester.ensureVisible(find.text('Daily'));
      await tester.tap(find.text('Daily'));
      await tester.pump();
      await tester.ensureVisible(find.text('Casual'));
      await tester.tap(find.text('Casual'));
      await tester.pump();
      expect(
        tester
            .widget<ChoiceChip>(find.widgetWithText(ChoiceChip, 'Casual'))
            .selected,
        isTrue,
      );

      final output = Platform.environment['FANSIVIBE_STYLIST_SCREENSHOTS'];
      if (output != null) {
        await tester.runAsync(() async {
          await precacheImage(MemoryImage(image), key.currentContext!);
        });
        await tester.pump();
        await tester.runAsync(() async {
          final boundary =
              key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
          final picture = await boundary.toImage(pixelRatio: 1);
          final data = await picture.toByteData(format: ui.ImageByteFormat.png);
          await File(
            '$output/stylist-${size.width.toInt()}x${size.height.toInt()}.png',
          ).writeAsBytes(data!.buffer.asUint8List());
          picture.dispose();
        });
      }
      await tester.ensureVisible(find.text('Smart'));
      await tester.tap(find.text('Smart'));
      await tester.pump();
      expect(
        tester
            .widget<ChoiceChip>(find.widgetWithText(ChoiceChip, 'Smart'))
            .selected,
        isTrue,
      );
    });
  }
}
