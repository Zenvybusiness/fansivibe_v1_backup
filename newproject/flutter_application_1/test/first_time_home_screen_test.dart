import 'package:fansivibe/features/home/presentation/widgets/home_quick_actions.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/home/presentation/first_time_home_screen.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/vibe_select_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_share_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

GoRouter _testRouter(Widget home) {
  return GoRouter(
    initialLocation: '/test',
    routes: [
      GoRoute(path: '/test', builder: (context, state) => home),
      ...appRoutes,
    ],
  );
}

Widget _wrap(Widget home, {double textScale = 1}) {
  return MaterialApp.router(
    theme: FansivibeTheme.darkTheme,
    routerConfig: _testRouter(home),
    builder: (context, child) => MediaQuery(
      data: MediaQuery.of(
        context,
      ).copyWith(textScaler: TextScaler.linear(textScale)),
      child: child!,
    ),
  );
}

/// Pumps the single canonical New User Home. The curated look follows the
/// persisted vibe ([LocalStorage.vibe]); the greeting follows [displayName].
Widget _wrapNewHome({String? vibe, String? displayName}) {
  LocalStorage.vibe = vibe;
  return _wrap(FirstTimeHomeScreen(displayName: displayName));
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  group('FirstTimeHomeScreen — New User Home (Homes.pdf architecture)', () {
    testWidgets('renders a useful first-time Home without simulated progress', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(vibe: 'minimalist'));
      await tester.pumpAndSettle();

      // 1. Branding & Greeting
      expect(find.text('Fansivibe'), findsOneWidget);
      expect(find.text("Ready to style something today?"), findsOneWidget);

      // 2. Today's Look card
      expect(find.text("TODAY'S LOOK"), findsOneWidget);
      expect(find.text('INITIAL LOOK'), findsOneWidget);
      expect(find.text('CURATED RECOMMENDATION'), findsOneWidget);
      expect(find.text('Modern Minimalist'), findsOneWidget);
      expect(find.text('TRY THIS LOOK'), findsOneWidget);
      expect(find.text('CHANGE STYLE'), findsOneWidget);

      for (final text in [
        'Build an Outfit',
        'Style an Event',
        'Ask Stylist',
        'Add a garment',
        'Find outfit inspiration',
        'Find My Hairstyle',
        'Build My Wardrobe',
      ]) {
        expect(find.text(text), findsOneWidget);
      }
      expect(
        find.descendant(
          of: find.byType(HomeQuickActions),
          matching: find.text('Scan My Outfit'),
        ),
        findsOneWidget,
      );
      expect(find.text('STYLE SCORE'), findsNothing);
      expect(find.text('0 days (First scan activates streak)'), findsNothing);
    });

    testWidgets('reflects the selected style direction (classic)', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(vibe: 'classic'));
      await tester.pumpAndSettle();

      expect(find.text('Timeless Tailored'), findsOneWidget);
      expect(find.text('Navy Wool Overcoat'), findsOneWidget);
    });

    testWidgets('shows default streetwear look when no vibe was chosen', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome());
      await tester.pumpAndSettle();

      // Defaults to Relaxed Streetwear look from Homes.pdf
      expect(find.text('Relaxed Streetwear'), findsOneWidget);
      expect(find.text('Oversized Denim Jacket'), findsOneWidget);
    });

    testWidgets('Scan My Outfit navigates to scan outfit flow', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(vibe: 'trendy'));
      await tester.pumpAndSettle();

      final scanBanner = find.descendant(
        of: find.byType(HomeQuickActions),
        matching: find.text('Scan My Outfit'),
      );
      final scrollable = find.byType(SingleChildScrollView).first;
      await tester.dragUntilVisible(
        scanBanner,
        scrollable,
        const Offset(0, -200),
        maxIteration: 20,
      );

      await tester.tap(scanBanner);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 300));

      expect(find.text('Camera Preview'), findsOneWidget);
    });

    testWidgets('TRY THIS LOOK navigates to daily outfit', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(vibe: 'minimalist'));
      await tester.pumpAndSettle();

      final tryButton = find.text('TRY THIS LOOK');
      final scrollable = find.byType(SingleChildScrollView).first;
      await tester.dragUntilVisible(
        tryButton,
        scrollable,
        const Offset(0, -200),
        maxIteration: 20,
      );

      await tester.tap(tryButton);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 300));

      expect(find.byType(DailyOutfitScreen), findsOneWidget);
    });

    testWidgets('CHANGE STYLE navigates to vibe selection', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(vibe: 'minimalist'));
      await tester.pumpAndSettle();

      final changeButton = find.text('CHANGE STYLE');
      final scrollable = find.byType(SingleChildScrollView).first;
      await tester.dragUntilVisible(
        changeButton,
        scrollable,
        const Offset(0, -200),
        maxIteration: 20,
      );

      await tester.tap(changeButton);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 300));

      expect(find.byType(VibeSelectScreen), findsOneWidget);
    });

    testWidgets('Find My Hairstyle navigates to hairstyle scan', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(vibe: 'minimalist'));
      await tester.pumpAndSettle();

      final hairstyleTile = find.text('Find My Hairstyle');
      final scrollable = find.byType(SingleChildScrollView).first;
      await tester.dragUntilVisible(
        hairstyleTile,
        scrollable,
        const Offset(0, -200),
        maxIteration: 20,
      );

      await tester.tap(hairstyleTile);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 300));

      expect(find.byType(HairstyleShareScreen), findsOneWidget);
    });

    testWidgets('Build My Wardrobe navigates to wardrobe flow', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(vibe: 'minimalist'));
      await tester.pumpAndSettle();

      final wardrobeTile = find.text('Build My Wardrobe');
      final scrollable = find.byType(SingleChildScrollView).first;
      await tester.dragUntilVisible(
        wardrobeTile,
        scrollable,
        const Offset(0, -200),
        maxIteration: 20,
      );

      await tester.tap(wardrobeTile);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 300));

      expect(find.byType(WardrobeScreen), findsOneWidget);
    });

    testWidgets('renders cleanly on phone-sized viewport without overflow', (
      WidgetTester tester,
    ) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(_wrapNewHome(vibe: 'bold'));
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
    });
  });

  group('FirstTimeHomeScreen greeting (Homes.pdf architecture)', () {
    // Display names are account identity: the named greeting renders
    // while signed in; signed-out Homes show the generic greeting.
    setUp(() async {
      AuthSession.resetForTest();
      await AuthSession.saveSession('new-user-greeting-token');
    });
    tearDown(() async {
      AuthSession.resetForTest();
      await AuthSession.clearSession();
    });

    testWidgets('renders the account name and honest initial look', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_wrapNewHome(displayName: 'Alex'));
      await tester.pumpAndSettle();

      // Greeting with name
      expect(find.textContaining('Alex'), findsOneWidget);
      expect(find.text("TODAY'S LOOK"), findsOneWidget);
      expect(find.text('INITIAL LOOK'), findsOneWidget);

      expect(find.text('Uncalibrated'), findsNothing);
      expect(find.text('Relaxed Streetwear'), findsOneWidget);
    });

    testWidgets('fits supported phone widths with 130% text size', (
      WidgetTester tester,
    ) async {
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        _wrap(const FirstTimeHomeScreen(displayName: 'Alex'), textScale: 1.3),
      );
      for (final width in [320.0, 360.0, 390.0, 412.0, 430.0]) {
        tester.view.physicalSize = Size(width, 760);
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Ask Stylist').first);
        await tester.pumpAndSettle();
        expect(find.text('Ask Stylist'), findsWidgets);
        expect(tester.takeException(), isNull, reason: 'Width: $width');
      }
    });

    testWidgets('signed out with stale local name shows generic greeting', (
      WidgetTester tester,
    ) async {
      await AuthSession.clearSession();
      LocalStorage.displayName = 'StaleName';

      await tester.pumpWidget(
        _wrap(const FirstTimeHomeScreen(displayName: null)),
      );
      await tester.pumpAndSettle();

      expect(find.textContaining('StaleName'), findsNothing);
    });
  });
}
