import 'package:fansivibe/app/router/router_shell.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

double contrast(Color foreground, Color background) {
  final a = foreground.computeLuminance();
  final b = background.computeLuminance();
  return a > b ? (a + .05) / (b + .05) : (b + .05) / (a + .05);
}

void main() {
  test('approved light colors provide readable contrast', () {
    final scheme = FansivibeTheme.lightTheme.colorScheme;
    expect(scheme.brightness, Brightness.light);
    for (final (text, background) in [
      (scheme.onPrimary, scheme.primary),
      (scheme.onPrimaryContainer, scheme.primaryContainer),
      (scheme.onSurface, scheme.surface),
      (scheme.onSurfaceVariant, scheme.surface),
      (FansivibeColors.error, scheme.surface),
    ]) {
      expect(contrast(text, background), greaterThanOrEqualTo(4.5));
    }
  });

  testWidgets('shared actions have a 48px target and support keyboard focus', (
    tester,
  ) async {
    var calls = 0;
    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: Scaffold(
          body: Column(
            children: [
              FansiButton.primary(
                label: 'Build',
                onPressed: () {
                  calls++;
                },
              ),
              const FansiButton.secondary(label: 'Unavailable'),
            ],
          ),
        ),
      ),
    );
    expect(
      tester.getSize(find.byType(FilledButton)).height,
      greaterThanOrEqualTo(48),
    );
    expect(
      tester.getSize(find.byType(OutlinedButton)).height,
      greaterThanOrEqualTo(48),
    );
    await tester.sendKeyEvent(LogicalKeyboardKey.tab);
    await tester.sendKeyEvent(LogicalKeyboardKey.enter);
    await tester.pump();
    await tester.tap(find.text('Unavailable'));
    expect(calls, 1);
  });

  testWidgets(
    'five destinations adapt and retain a nested branch through resize',
    (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = const Size(390, 844);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetPadding);
      addTearDown(tester.view.resetViewPadding);
      addTearDown(tester.view.resetViewInsets);
      final router = GoRouter(
        initialLocation: '/home',
        routes: [
          StatefulShellRoute.indexedStack(
            builder: (context, state, shell) =>
                RouterShell(navigationShell: shell),
            branches: [
              for (final path in [
                'home',
                'discover',
                'stylist',
                'wardrobe',
                'profile',
              ])
                StatefulShellBranch(
                  routes: [
                    GoRoute(
                      path: '/$path',
                      builder: (_, _) => Center(child: Text('$path page')),
                      routes: [
                        GoRoute(
                          path: 'detail',
                          builder: (_, _) =>
                              const Center(child: Text('Nested detail')),
                        ),
                      ],
                    ),
                  ],
                ),
            ],
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(
        MaterialApp.router(
          theme: FansivibeTheme.lightTheme,
          routerConfig: router,
          builder: (context, child) => MediaQuery(
            data: MediaQuery.of(
              context,
            ).copyWith(textScaler: TextScaler.linear(2)),
            child: child!,
          ),
        ),
      );
      await tester.pumpAndSettle();
      router.go('/wardrobe/detail');
      await tester.pumpAndSettle();
      for (final width in [
        320.0,
        360.0,
        390.0,
        412.0,
        430.0,
        600.0,
        900.0,
        1280.0,
      ]) {
        tester.view.physicalSize = Size(width, 844);
        await tester.pumpAndSettle();
        expect(find.text('Nested detail'), findsOneWidget);
        expect(
          find.byType(width < 900 ? NavigationBar : NavigationRail),
          findsOneWidget,
        );
        for (final name in [
          'Home',
          'Discover',
          'Stylist',
          'Wardrobe',
          'Profile',
        ]) {
          expect(find.text(name), findsOneWidget);
        }
        expect(tester.takeException(), isNull);
      }
      tester.view.physicalSize = const Size(320, 700);
      tester.view.padding = const FakeViewPadding(top: 32, bottom: 24);
      tester.view.viewPadding = const FakeViewPadding(top: 32, bottom: 24);
      await tester.pumpAndSettle();
      final nav = find.byType(NavigationBar);
      expect(tester.getSize(nav).height, greaterThanOrEqualTo(48 + 24));
      for (final destination in tester.widgetList<NavigationDestination>(
        find.byType(NavigationDestination),
      )) {
        expect(destination.label, isNotEmpty);
      }

      tester.view.padding = const FakeViewPadding(top: 32);
      tester.view.viewInsets = const FakeViewPadding(bottom: 300);
      await tester.pumpAndSettle();
      expect(nav, findsNothing);
      expect(find.text('Nested detail'), findsOneWidget);
      expect(tester.takeException(), isNull);

      tester.view.resetViewInsets();
      tester.view.padding = const FakeViewPadding(top: 32, bottom: 24);
      await tester.pumpAndSettle();
      expect(nav, findsOneWidget);
      await tester.tap(find.text('Home'));
      await tester.pumpAndSettle();
      expect(find.text('home page'), findsOneWidget);
      await tester.tap(find.text('Wardrobe'));
      await tester.pumpAndSettle();
      expect(find.text('Nested detail'), findsOneWidget);
    },
  );
}
