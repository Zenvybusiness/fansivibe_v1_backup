import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/stylist/presentation/stylist_restored_candidate_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

const bool _capture = bool.fromEnvironment('AS02_UI_CAPTURE');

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
    final dir = Directory('../../docs/validation/AS02_UI_R1');
    await dir.create(recursive: true);
    await File('${dir.path}/$filename').writeAsBytes(data.buffer.asUint8List());
  });
}

void _usePhone(
  WidgetTester tester, {
  required double width,
  required double height,
}) {
  tester.view.physicalSize = Size(width, height);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

class _FakeWardrobeRepo implements WardrobeRepository {
  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 50,
  }) async => const [];

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeEventsRepo implements EventsRepository {
  @override
  Future<EventListPage> listEvents({
    String? fromDate,
    String sort = 'event_date',
    String order = 'asc',
    int page = 1,
    int pageSize = 20,
  }) async => const EventListPage(items: [], total: 0, page: 1, pageSize: 20);

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Widget _buildRouterApp({
  required List<String> visitedRoutes,
  required List<Object?> visitedExtras,
  ScrollController? scrollController,
  GlobalKey? boundaryKey,
  ThemeMode themeMode = ThemeMode.light,
  double textScale = 1.0,
}) {
  final darkTheme = ThemeData.from(
    colorScheme: const ColorScheme.dark(
      primary: Color(0xFFD4AF37),
      surface: Color(0xFF141414),
    ),
    useMaterial3: true,
  );

  Widget destinationStub(String name) => Scaffold(
    appBar: AppBar(title: Text(name)),
    body: Center(child: Text('DEST:$name')),
  );

  GoRoute stubRoute(String path, String name) => GoRoute(
    path: path,
    name: name,
    builder: (context, state) {
      visitedRoutes.add(name);
      visitedExtras.add(state.extra);
      return destinationStub(name);
    },
  );

  final router = GoRouter(
    initialLocation: '/stylist',
    routes: [
      GoRoute(
        path: '/stylist',
        name: RouteNames.stylist,
        builder: (context, state) {
          Widget screen = Scaffold(
            body: StylistRestoredCandidateScreen(
              wardrobeRepository: _FakeWardrobeRepo(),
              eventsRepository: _FakeEventsRepo(),
              scrollController: scrollController,
            ),
            bottomNavigationBar: NavigationBar(
              selectedIndex: 2,
              backgroundColor: themeMode == ThemeMode.light
                  ? FansivibeColors.surface
                  : const Color(0xFF141414),
              indicatorColor: themeMode == ThemeMode.light
                  ? FansivibeColors.primaryContainer
                  : const Color(0xFF2B2B2E),
              onDestinationSelected: (_) {},
              destinations: const [
                NavigationDestination(
                  icon: Icon(Icons.home_outlined),
                  label: 'Home',
                ),
                NavigationDestination(
                  icon: Icon(Icons.explore_outlined),
                  label: 'Discover',
                ),
                NavigationDestination(
                  icon: Icon(Icons.auto_awesome),
                  label: 'Stylist',
                ),
                NavigationDestination(
                  icon: Icon(Icons.checkroom_outlined),
                  label: 'Wardrobe',
                ),
                NavigationDestination(
                  icon: Icon(Icons.person_outline),
                  label: 'Profile',
                ),
              ],
            ),
          );
          if (boundaryKey != null) {
            screen = RepaintBoundary(key: boundaryKey, child: screen);
          }
          return screen;
        },
      ),
      stubRoute('/assistant', RouteNames.assistant),
      stubRoute('/scan-outfit', RouteNames.scanOutfit),
      stubRoute('/build-outfit', RouteNames.buildOutfit),
      stubRoute('/try-on', RouteNames.tryOn),
      stubRoute('/hairstyle', RouteNames.hairstyle),
      stubRoute('/beard-advisor', RouteNames.beardAdvisor),
      stubRoute('/grooming-advisor', RouteNames.groomingAdvisor),
      stubRoute('/grooming', RouteNames.grooming),
      stubRoute('/profile', RouteNames.profile),
      stubRoute('/wardrobe-extraction', RouteNames.wardrobeExtraction),
      stubRoute('/events', RouteNames.events),
      stubRoute('/analysis-history', RouteNames.analysisHistory),
    ],
  );

  return MaterialApp.router(
    debugShowCheckedModeBanner: false,
    theme: FansivibeTheme.lightTheme,
    darkTheme: darkTheme,
    themeMode: themeMode,
    builder: (context, child) => MediaQuery(
      data: MediaQuery.of(
        context,
      ).copyWith(textScaler: TextScaler.linear(textScale)),
      child: child!,
    ),
    routerConfig: router,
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
    'AS02-UI: Captures at 390px, 320px (165% scale), 430px, scrolled tools & dark mode',
    (tester) async {
      final visitedRoutes = <String>[];
      final visitedExtras = <Object?>[];

      // 1. 390px main + scrolled tools
      _usePhone(tester, width: 390, height: 844);
      final scrollController = ScrollController();
      addTearDown(scrollController.dispose);
      final key390 = GlobalKey();
      await tester.pumpWidget(
        _buildRouterApp(
          visitedRoutes: visitedRoutes,
          visitedExtras: visitedExtras,
          scrollController: scrollController,
          boundaryKey: key390,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('F A N S I V I B E'), findsOneWidget);
      expect(find.text('AI Stylist'), findsOneWidget);
      expect(find.text('Ask AI Stylist'), findsOneWidget);
      expect(find.text('Scan My Outfit'), findsOneWidget);
      expect(find.textContaining('under 2 seconds'), findsNothing);
      expect(tester.takeException(), isNull);
      await _captureBoundary(tester, key390, 'as02-ui-390-main.png');

      scrollController.jumpTo(scrollController.position.maxScrollExtent);
      await tester.pumpAndSettle();
      expect(find.text('Hairstyle Advisor'), findsOneWidget);
      expect(find.text('Beard Advisor'), findsOneWidget);
      expect(find.text('Grooming Advisor'), findsOneWidget);
      expect(find.text('Analysis History'), findsOneWidget);
      await _captureBoundary(tester, key390, 'as02-ui-390-scrolled-tools.png');

      // 2. 320px @ 165% text scale
      _usePhone(tester, width: 320, height: 760);
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      final key320 = GlobalKey();
      await tester.pumpWidget(
        _buildRouterApp(
          visitedRoutes: visitedRoutes,
          visitedExtras: visitedExtras,
          boundaryKey: key320,
          textScale: 1.65,
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await _captureBoundary(tester, key320, 'as02-ui-320-main.png');

      // 3. 430px
      _usePhone(tester, width: 430, height: 932);
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      final key430 = GlobalKey();
      await tester.pumpWidget(
        _buildRouterApp(
          visitedRoutes: visitedRoutes,
          visitedExtras: visitedExtras,
          boundaryKey: key430,
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await _captureBoundary(tester, key430, 'as02-ui-430-main.png');

      // 4. 390px dark theme
      _usePhone(tester, width: 390, height: 844);
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      final keyDark = GlobalKey();
      await tester.pumpWidget(
        _buildRouterApp(
          visitedRoutes: visitedRoutes,
          visitedExtras: visitedExtras,
          boundaryKey: keyDark,
          themeMode: ThemeMode.dark,
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await _captureBoundary(tester, keyDark, 'as02-ui-390-dark.png');
    },
  );

  testWidgets(
    'AS02-UI: Quick prompts & all tool cards navigate to working destinations',
    (tester) async {
      _usePhone(tester, width: 390, height: 844);
      final visitedRoutes = <String>[];
      final visitedExtras = <Object?>[];

      Future<void> pumpRoot() async {
        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
        await tester.pumpWidget(
          _buildRouterApp(
            visitedRoutes: visitedRoutes,
            visitedExtras: visitedExtras,
          ),
        );
        await tester.pumpAndSettle();
      }

      // Quick prompt chip -> AssistantScreen with initialQuery
      await pumpRoot();
      await tester.tap(find.text('Wedding outfit'));
      await tester.pumpAndSettle();
      expect(visitedRoutes.last, RouteNames.assistant);
      expect(visitedExtras.last, {'initialQuery': 'Wedding outfit'});

      // Scan My Outfit
      await pumpRoot();
      await tester.tap(find.text('Scan My Outfit'));
      await tester.pumpAndSettle();
      expect(visitedRoutes.last, RouteNames.scanOutfit);

      // Build Outfit From My Wardrobe
      await pumpRoot();
      await tester.tap(find.text('Build Outfit\nFrom My Wardrobe'));
      await tester.pumpAndSettle();
      expect(visitedRoutes.last, RouteNames.buildOutfit);

      // Virtual Try-On
      await pumpRoot();
      await tester.ensureVisible(find.text('Virtual Try-On'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Virtual Try-On'));
      await tester.pumpAndSettle();
      expect(visitedRoutes.last, RouteNames.tryOn);

      // Appearance Assessment is no longer a landing-page entry.
      expect(find.text('Appearance Assessment'), findsNothing);

      // Below-the-fold tools
      for (final (label, expectedRoute) in [
        ('Hairstyle Advisor', RouteNames.hairstyle),
        ('Beard Advisor', RouteNames.beardAdvisor),
        ('Grooming Advisor', RouteNames.groomingAdvisor),
        ('Extract Garments', RouteNames.wardrobeExtraction),
        ('Event Styling', RouteNames.events),
        ('Analysis History', RouteNames.analysisHistory),
      ]) {
        await pumpRoot();
        await tester.ensureVisible(find.text(label));
        await tester.pumpAndSettle();
        await tester.tap(find.text(label));
        await tester.pumpAndSettle();
        expect(visitedRoutes.last, expectedRoute);
      }
    },
  );
}
