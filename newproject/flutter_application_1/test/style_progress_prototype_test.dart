import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import '../tool/style_progress_prototype/prototype_models.dart';
import '../tool/style_progress_prototype/style_progress_prototype_app.dart';

const bool _capture = bool.fromEnvironment('STYLE_PROGRESS_CAPTURE');

Future<void> _savePng(WidgetTester tester, String name) async {
  if (!_capture) return;
  await tester.runAsync(() async {
    final boundary =
        tester.renderObject(find.byType(RepaintBoundary).first)
            as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 2.0);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    if (bytes == null) return;
    final dir = Directory('../../docs/validation/H06_R3');
    if (!dir.existsSync()) {
      dir.createSync(recursive: true);
    }
    File('$name.png');
    File('${dir.path}/$name.png').writeAsBytesSync(bytes.buffer.asUint8List());
  });
}

void main() {
  testWidgets('all four sections render and support interactive mutations', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(390, 844));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      const RepaintBoundary(child: StyleProgressPrototypeApp()),
    );
    await tester.pumpAndSettle();

    // Overview
    expect(
      find.text('Dial in a tailored evening look for Friday dinner'),
      findsWidgets,
    );
    expect(find.text('5 of 6 steps'), findsOneWidget);
    await _savePng(tester, 'overview-light');

    // Quick check-in from Overview updates state immediately
    await tester.drag(find.byType(ListView), const Offset(0, -750));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Check in').first);
    await tester.pumpAndSettle();
    expect(find.text('Undo'), findsWidgets);

    // Switch to Goals
    await tester.tap(find.widgetWithText(ChoiceChip, 'Goals'));
    await tester.pumpAndSettle();
    expect(find.text('Goals & Preparation'), findsOneWidget);
    await _savePng(tester, 'goals-light');

    // Toggle a preparation task and verify progress updates immediately
    await tester.ensureVisible(
      find.text('Confirm sleeve cuff proportion in natural light'),
    );
    await tester.pumpAndSettle();
    await tester.tap(
      find.text('Confirm sleeve cuff proportion in natural light'),
    );
    await tester.pumpAndSettle();
    expect(find.text('3/3 prep'), findsOneWidget);

    // Switch to Habits
    await tester.tap(find.widgetWithText(ChoiceChip, 'Habits'));
    await tester.pumpAndSettle();
    expect(find.text('Habits & Routines'), findsOneWidget);
    await _savePng(tester, 'habits-light');

    // Switch to Journey
    await tester.tap(find.widgetWithText(ChoiceChip, 'Journey'));
    await tester.pumpAndSettle();
    expect(find.text('Weekly review'.toUpperCase()), findsOneWidget);
    expect(find.text('Chronological timeline'.toUpperCase()), findsOneWidget);
    await _savePng(tester, 'journey-light');

    // Switch Weekly Review to Last week
    await tester.tap(find.widgetWithText(ChoiceChip, 'Last week'));
    await tester.pumpAndSettle();
    expect(find.text('Dec 7 – Dec 13, 2026'), findsOneWidget);
  });

  testWidgets(
    'supports dark theme and empty/partial/loading/unavailable states',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      await tester.pumpWidget(
        const RepaintBoundary(
          child: StyleProgressPrototypeApp(initialDarkMode: true),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.text('Dial in a tailored evening look for Friday dinner'),
        findsWidgets,
      );
      await _savePng(tester, 'overview-dark');

      // Switch to New / Empty state
      final emptyChip = find.widgetWithText(ChoiceChip, 'New / Empty');
      await tester.ensureVisible(emptyChip);
      await tester.tap(emptyChip);
      await tester.pumpAndSettle();
      expect(find.text('Your style workspace is ready'), findsOneWidget);
      await _savePng(tester, 'overview-empty');

      // Switch to Loading state
      final loadingChip = find.widgetWithText(ChoiceChip, 'Loading');
      await tester.ensureVisible(loadingChip);
      await tester.tap(loadingChip);
      await tester.pump(const Duration(milliseconds: 200));
      expect(find.text('Loading your style progress…'), findsOneWidget);

      // Switch to Unavailable state and test Retry
      final unavailableChip = find.widgetWithText(ChoiceChip, 'Unavailable');
      await tester.ensureVisible(unavailableChip);
      await tester.tap(unavailableChip);
      await tester.pumpAndSettle();
      expect(
        find.text('Style progress is temporarily unavailable'),
        findsOneWidget,
      );
      await tester.tap(find.text('Retry'));
      await tester.pumpAndSettle();
      expect(
        find.text('Dial in a tailored evening look for Friday dinner'),
        findsWidgets,
      );
    },
  );

  testWidgets(
    'responsive across 320, 360, 390, 430, and 900 widths at 165% text scale',
    (tester) async {
      addTearDown(() => tester.binding.setSurfaceSize(null));
      for (final width in [320.0, 360.0, 390.0, 430.0, 900.0]) {
        await tester.binding.setSurfaceSize(Size(width, 844));
        for (final section in [0, 1, 2, 3]) {
          await tester.pumpWidget(
            MediaQuery(
              data: const MediaQueryData(textScaler: TextScaler.linear(1.65)),
              child: StyleProgressPrototypeApp(
                initialSection: section,
                initialPreset: PrototypeUserPreset.returningUser,
              ),
            ),
          );
          await tester.pumpAndSettle();
          expect(
            tester.takeException(),
            isNull,
            reason: 'No overflow at width=$width section=$section',
          );
        }
      }
    },
  );
}
