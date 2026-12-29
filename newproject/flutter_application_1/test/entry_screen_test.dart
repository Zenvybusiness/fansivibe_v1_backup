import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/auth_guard.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/entry_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/vibe_select_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/curated_outfit_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/pending_auth_intent.dart';

class _MissingOutfitImageBundle extends PlatformAssetBundle {
  @override
  Future<ui.ImmutableBuffer> loadBuffer(String key) async {
    throw FlutterError('Test artwork is unavailable');
  }
}

late GoRouter _entryRouter;

Future<void> openEntry(WidgetTester tester) async {
  _entryRouter = GoRouter(
    initialLocation: '/entry',
    refreshListenable: AuthSession.authVersion,
    redirect: (context, state) => appRouteRedirect(
      location: state.uri.path,
      isAuthenticated: AuthSession.isAuthenticated,
      isGuest: !AuthSession.isAuthenticated && LocalStorage.savedLocally,
      sessionExpired: AuthSession.sessionExpired,
      onboardingComplete: LocalStorage.onboardingComplete,
      localStateValid: LocalStorage.onboardingEntryStateIsValid,
      onboarding2Enabled: AppConfig.onboarding2EnabledForBuild,
    ),
    routes: buildAppRoutes(adaptiveHomeEnabled: false),
  );
  await tester.pumpWidget(
    MaterialApp.router(
      theme: FansivibeTheme.darkTheme,
      routerConfig: _entryRouter,
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> tapLabel(WidgetTester tester, String label) async {
  final target = find.text(label);
  await tester.ensureVisible(target);
  await tester.tap(target);
  await tester.pumpAndSettle();
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    LearningService.instance.resetForTest();
  });

  testWidgets('first frame has a complete outfit independent of auth', (
    tester,
  ) async {
    appRouter.go('/entry');
    await tester.pumpWidget(MaterialApp.router(routerConfig: appRouter));
    expect(find.text('City layers'), findsOneWidget);
    expect(find.textContaining('Cream tee'), findsOneWidget);
    expect(find.textContaining('trainers echo'), findsOneWidget);
    expect(find.text('AI-generated outfit example'), findsOneWidget);
    expect(LocalStorage.vibe, isNull);
    expect(AuthSession.isAuthenticated, isFalse);
  });

  testWidgets('new user explores directly and returns to curated Home', (
    tester,
  ) async {
    await openEntry(tester);
    await tapLabel(tester, 'See another outfit');
    expect(find.text('Soft contrast'), findsOneWidget);
    await tapLabel(tester, 'Explore looks');
    expect(find.byType(DiscoverScreen), findsOneWidget);
    expect(find.text('Style Battles'), findsOneWidget);
    expect(find.text('Trending Items'), findsNothing);
    expect(find.byType(VibeSelectScreen), findsNothing);
    expect(LocalStorage.savedLocally, isTrue);
    expect(LocalStorage.onboardingComplete, isFalse);
    expect(LocalStorage.vibe, isNull);
    expect(LearningService.instance.signals, isEmpty);
    expect(AuthSession.isAuthenticated, isFalse);

    _entryRouter.go('/entry');
    await tester.pumpAndSettle();
    expect(find.byType(EntryScreen), findsNothing);
    expect(find.byType(HomeScreen), findsOneWidget);
    expect(find.text("Today's Look"), findsWidgets);
  });

  testWidgets(
    'optional style choice can be skipped without a learning signal',
    (tester) async {
      await openEntry(tester);
      await tapLabel(tester, 'Choose a style');
      expect(find.byType(VibeSelectScreen), findsOneWidget);
      await tapLabel(tester, 'Minimalist');
      await tapLabel(tester, 'Skip style choice');
      expect(find.byType(DiscoverScreen), findsOneWidget);
      expect(LocalStorage.vibe, isNull);
      expect(LearningService.instance.signals, isEmpty);
    },
  );

  testWidgets('photo preview opens directly and can be skipped', (
    tester,
  ) async {
    await openEntry(tester);
    await tapLabel(tester, 'Analyze My Style');
    expect(find.text('Choose from Gallery'), findsOneWidget);
    expect(find.byType(VibeSelectScreen), findsNothing);
    expect(LocalStorage.vibe, isNull);
    expect(LocalStorage.savedLocally, isFalse);
    await tapLabel(tester, 'Skip for now');
    expect(find.byType(HomeScreen), findsOneWidget);
    expect(LocalStorage.vibe, isNull);
    expect(LearningService.instance.signals, isEmpty);
  });

  testWidgets('unavailable artwork leaves the outfit recipe usable', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DefaultAssetBundle(
            bundle: _MissingOutfitImageBundle(),
            child: const SingleChildScrollView(child: CuratedOutfitCard()),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byType(RawImage), findsNothing);
    expect(find.text('City layers'), findsOneWidget);
    expect(find.textContaining('Charcoal trousers'), findsOneWidget);
    expect(find.textContaining('Wear the overshirt open'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('guest daily look sign-in preserves an allow-listed return', (
    tester,
  ) async {
    LocalStorage.savedLocally = true;
    await openEntry(tester);
    await tapLabel(tester, 'Personal daily look · Sign in');
    expect(find.byType(CuratedOutfitCard), findsOneWidget);
    expect(find.textContaining('to save or log outfits'), findsOneWidget);
    await tapLabel(tester, 'Sign In');
    expect(find.text('Welcome back'), findsOneWidget);
    final intent = takePendingAuthIntent();
    expect(intent?.route, '/home/daily-outfit');
    expect(resolvePostAuthDestination(intent), '/home/daily-outfit');
    expect(takePendingAuthIntent(), isNull);
    expect(AuthSession.isAuthenticated, isFalse);
  });

  for (final width in [320.0, 360.0, 390.0, 412.0, 430.0, 1280.0]) {
    testWidgets('renders artwork and actions at width $width', (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = Size(width, 800);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.view.resetPhysicalSize);
      await openEntry(tester);
      expect(tester.takeException(), isNull);
      final image = tester.widget<Image>(
        find.byKey(const ValueKey('wp1_city_layers_v2')),
      );
      expect(image.semanticLabel, contains('Navy overshirt'));
      final imageFinder = find.byKey(const ValueKey('wp1_city_layers_v2'));
      await tester.runAsync(
        () => precacheImage(image.image, tester.element(imageFinder)),
      );
      await tester.pumpAndSettle();
      final renderImage = tester.widget<RawImage>(
        find.descendant(
          of: find.byKey(const ValueKey('wp1_city_layers_v2')),
          matching: find.byType(RawImage),
        ),
      );
      expect(renderImage.image?.width, width < 640 ? 480 : 768);
      await tapLabel(tester, 'See another outfit');
      expect(find.text('Soft contrast'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}
