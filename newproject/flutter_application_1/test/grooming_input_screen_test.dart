import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_input_screen.dart';
import 'package:fansivibe/features/grooming/presentation/widgets/grooming_widgets.dart';

void main() {
  group('GroomingInputScreen Widget Tests', () {
    testWidgets('renders app bar with title', (WidgetTester tester) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      expect(find.text('Beard / Glasses'), findsOneWidget);
      expect(find.byIcon(Icons.arrow_back_rounded), findsOneWidget);
    });

    testWidgets('renders header', (WidgetTester tester) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      expect(find.text('Grooming Profile'), findsOneWidget);
    });

    testWidgets('renders journey and grooming option sections', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      expect(find.text('Journey'), findsOneWidget);
      expect(find.text('Face Shape'), findsOneWidget);
      expect(find.text('Beard Style'), findsOneWidget);
      expect(find.text('Beard Density'), findsOneWidget);
      expect(find.text('Beard Color'), findsOneWidget);
    });

    testWidgets('renders analyze button', (WidgetTester tester) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      expect(find.text('Analyze Style'), findsOneWidget);
    });

    testWidgets('analyze button exists', (WidgetTester tester) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      expect(find.text('Analyze Style'), findsOneWidget);
    });

    testWidgets('back button pops', (WidgetTester tester) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      await tester.tap(find.byIcon(Icons.arrow_back_rounded));
      await tester.pumpAndSettle();
    });

    testWidgets('renders option chips for all sections', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      expect(find.byType(GroomingOptionChip), findsNWidgets(23));
    });

    testWidgets('analyze without selections asks to choose, never defaults', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const GroomingInputScreen()));

      await tester.ensureVisible(find.text('Analyze Style'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Analyze Style'));
      await tester.pump();

      expect(
        find.text(
          'Select your face shape, beard style, density and color to continue.',
        ),
        findsOneWidget,
      );
      // Still on the input screen — no silent 'oval' navigation happened.
      expect(find.text('Grooming Profile'), findsOneWidget);
    });

    testWidgets('beard journey still requires beard inputs', (
      WidgetTester tester,
    ) async {
      final router = GoRouter(
        initialLocation: '/input',
        routes: [
          GoRoute(
            path: '/input',
            name: RouteNames.grooming,
            builder: (context, state) => const GroomingInputScreen(),
          ),
          GoRoute(
            path: '/processing',
            name: RouteNames.groomingProcessing,
            builder: (context, state) =>
                const Scaffold(body: Text('Processing Screen')),
          ),
        ],
      );

      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();

      final ovalChip = find.widgetWithText(GroomingOptionChip, 'Oval');
      await tester.ensureVisible(ovalChip);
      await tester.tap(ovalChip);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Analyze Style'));
      await tester.tap(find.text('Analyze Style'));
      await tester.pump();

      expect(
        find.text(
          'Select your face shape, beard style, density and color to continue.',
        ),
        findsOneWidget,
      );
      expect(find.text('Processing Screen'), findsNothing);
    });

    testWidgets('grooming journey needs only face shape', (
      WidgetTester tester,
    ) async {
      Map<String, String>? capturedArgs;
      final router = GoRouter(
        initialLocation: '/input',
        routes: [
          GoRoute(
            path: '/input',
            name: RouteNames.grooming,
            builder: (context, state) => const GroomingInputScreen(),
          ),
          GoRoute(
            path: '/processing',
            name: RouteNames.groomingProcessing,
            builder: (context, state) {
              final extra = state.extra;
              if (extra is Map) {
                capturedArgs = extra.map(
                  (k, v) => MapEntry(k.toString(), v?.toString() ?? ''),
                );
              }
              return const Scaffold(body: Text('Processing Screen'));
            },
          ),
        ],
      );

      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();

      final goatee = find.widgetWithText(GroomingOptionChip, 'Goatee');
      await tester.ensureVisible(goatee);
      await tester.tap(goatee);
      await tester.pumpAndSettle();

      final groomingChip = find.widgetWithText(GroomingOptionChip, 'Grooming');
      await tester.ensureVisible(groomingChip);
      await tester.tap(groomingChip);
      await tester.pumpAndSettle();
      final ovalChip = find.widgetWithText(GroomingOptionChip, 'Oval');
      await tester.ensureVisible(ovalChip);
      await tester.tap(ovalChip);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Analyze Style'));
      await tester.tap(find.text('Analyze Style'));
      await tester.pumpAndSettle();

      expect(find.text('Processing Screen'), findsOneWidget);
      expect(capturedArgs?['journey'], 'grooming');
      expect(capturedArgs?['faceShape'], 'oval');
      expect(capturedArgs?['beardStyle'], '');
    });
  });
}
