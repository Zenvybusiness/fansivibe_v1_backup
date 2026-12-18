import 'dart:async';
import 'dart:io';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'dart:ui' as ui;

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/events/presentation/add_event_screen.dart';
import 'package:fansivibe/features/home/data/home_experience_repository.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_daily_controller.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/features/home/today_look.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

final now = DateTime(2026, 12, 16);
const event = HomeOccasionSummary(
  id: 'exact-event',
  title: 'Studio interview',
  eventType: 'business',
  eventDate: '2026-12-17',
  displayDate: '17 December',
);
final look = TodayLook.fromJson({
  'title': 'Winter neutrals',
  'description': 'A wool layer over a simple base.',
  'matchScore': 80,
  'styleScore': 70,
  'sourceType': 'wardrobe_derived',
  'components': [
    {
      'id': 'coat',
      'name': 'Wool coat',
      'category': 'outerwear',
      'color': 'camel',
      'imageUrl': 'assets/images/discover_item_wool_coat.jpg',
    },
  ],
  'selectedItemIds': ['coat'],
  'wardrobeContext': {'totalItems': 3, 'matchingItems': 1},
  'reasons': ['Uses your recorded coat.'],
});

class Fixture extends TodayLookRepositoryImpl implements HomeContextPort {
  List<HomeOccasionSummary> events = [];
  TodayLookResult result = TodayLookResult.available(look);
  int saves = 0;
  Completer<TodayLookResult>? delayed;
  Completer<SavedTodayLook?>? pending;
  String? saved;
  HomePreview? preview;
  bool unavailable = false;
  bool wardrobeReady = true;
  AssistantService? service;
  HomeCustomerContext Function(HomeCustomerContext)? adapt;
  @override
  Future<TodayLookResult> getTodayLook({
    String? city,
    double? latitude,
    double? longitude,
  }) async => delayed == null ? result : await delayed!.future;
  @override
  Future<SavedTodayLook?> saveTodayLook({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async {
    expect(snapshot, same(look.snapshot));
    saves++;
    if (pending != null) return pending!.future;
    saved = 'exact-save';
    return SavedTodayLook(
      id: saved!,
      title: title,
      snapshot: snapshot,
      createdAt: now,
    );
  }

  @override
  Future<HomeCustomerContext> readContext(HomeCustomer customer) async =>
      (adapt ?? (value) => value)(
        HomeCustomerContext(
          customer: customer,
          profileAvailability: unavailable
              ? HomeDependencyAvailability.unavailable
              : HomeDependencyAvailability.ready,
          eventsAvailability: events.isEmpty
              ? HomeDependencyAvailability.empty
              : HomeDependencyAvailability.ready,
          upcomingOccasions: events,
          checkedAt: now,
        ),
      );
  @override
  Future<HomeCustomerContext?> persistQuestionAnswer({
    required HomeCustomer customer,
    required HomeContextualQuestion question,
    required String value,
  }) async => null;
  HomeDailySources get sources => HomeDailySources(
    today: this,
    savedId: (_, _) async => saved,
    remove: (id) async {
      expect(id, 'exact-save');
      saved = null;
      return true;
    },
    changed: () {},
    insight: () async => 'Three recorded pieces, one favorite.',
    curated: () async => preview,
    trend: () async => null,
    weeks: () async => [(period: '7–13 December', days: 2, signals: 3)],
    streak: () async => 4,
  );
}

const capture = bool.fromEnvironment('HOME_CAPTURE');
final boundary = GlobalKey();
Future<void> shot(WidgetTester tester, String name) async {
  if (!capture) return;
  await tester.runAsync(() async {
    for (final widget in tester.widgetList<Image>(find.byType(Image))) {
      await precacheImage(widget.image, boundary.currentContext!);
    }
  });
  await tester.pumpAndSettle();
  final surface =
      boundary.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  await tester.runAsync(() async {
    final image = await surface.toImage(pixelRatio: 2);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    await File(
      'build/home-$name.png',
    ).writeAsBytes(bytes!.buffer.asUint8List());
    image.dispose();
  });
}

Future<void> mount(
  WidgetTester t,
  Fixture f, {
  double width = 390,
  double scale = 1,
  bool guest = false,
  bool longName = false,
}) async {
  t.view.devicePixelRatio = 1;
  t.view.physicalSize = Size(width, 844);
  t.platformDispatcher.textScaleFactorTestValue = scale;
  addTearDown(() {
    t.view.resetPhysicalSize();
    t.view.resetDevicePixelRatio();
    t.platformDispatcher.clearTextScaleFactorTestValue();
  });
  if (!guest) await AuthSession.saveSession('fixture');
  HomeCustomer owner() => (
    epoch: AuthSession.authVersion.value,
    authenticated: AuthSession.isAuthenticated,
    name: longName ? 'Avery Alexandra Montgomery Fernández' : 'Avery',
  );
  final router = GoRouter(
    initialLocation: '/home',
    routes: buildAppRoutes(
      adaptiveHomeEnabled: true,
      isolatedAssistantService: f.service,
      isolatedHomeFoundation: () => HomeFoundationScreen(
        repository: ReadOnlyHomeRepository(
          currentCustomer: owner,
          savedLooksTotal: () async => 2,
          hasWardrobeItems: () async => f.wardrobeReady,
        ),
        currentCustomer: owner,
        sessionChanges: AuthSession.authVersion,
        contextPort: f,
        dailySources: f.sources,
        now: () => now,
        navigate: navigateFromHome,
      ),
    ),
  );
  addTearDown(router.dispose);
  await t.pumpWidget(
    RepaintBoundary(
      key: boundary,
      child: MaterialApp.router(
        debugShowCheckedModeBanner: false,
        theme: FansivibeTheme.lightTheme,
        routerConfig: router,
      ),
    ),
  );
  await t.pumpAndSettle();
}

Future<void> reveal(WidgetTester t, String label) async {
  await t.scrollUntilVisible(
    find.text(label).hitTestable(),
    180,
    scrollable: find
        .descendant(
          of: find.byType(ListView),
          matching: find.byType(Scrollable),
        )
        .first,
  );
  await t.pumpAndSettle();
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(() async {
    for (final pair in [
      ('Inter', 'assets/fonts/Inter-Variable.ttf'),
      ('Noto Serif', 'assets/fonts/NotoSerif-Variable.ttf'),
      ('MaterialIcons', 'fonts/MaterialIcons-Regular.otf'),
    ]) {
      await (FontLoader(pair.$1)..addFont(rootBundle.load(pair.$2))).load();
    }
  });
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });
  tearDown(AuthSession.resetForTest);
  for (final width in [320.0, 360.0, 390.0, 430.0]) {
    for (final scale in [1.0, 1.65]) {
      testWidgets('S05 daily at $width / $scale and history', (t) async {
        await mount(
          t,
          Fixture(),
          width: width,
          scale: scale,
          longName: scale > 1,
        );
        if (width == 390 && scale == 1) await shot(t, 'wardrobe');
        expect(find.text('Winter neutrals'), findsOneWidget);
        await reveal(t, 'Activity history');
        await t.tap(find.text('Activity history'));
        await t.pumpAndSettle();
        await reveal(t, '2 styled days · 3 activity signals');
        expect(find.text('Styled-day streak · 4 days'), findsOneWidget);
        expect(t.takeException(), isNull);
      });
    }
  }
  testWidgets('Explicit action sends exact text once, retries and renders', (
    t,
  ) async {
    const text = '  Hair for a wedding?  ';
    final calls = <Map<String, dynamic>>[];
    final service = AssistantService(
      client: AssistantClient(
        client: MockClient((request) async {
          expect(request.url.path, '/v1/assistant/chat');
          expect(request.headers['Authorization'], 'Bearer fixture');
          calls.add(jsonDecode(request.body) as Map<String, dynamic>);
          return calls.length == 1
              ? http.Response('', 503)
              : http.Response(
                  '{"intent":"hairstyle","text":"Test response"}',
                  200,
                );
        }),
      ),
    );
    addTearDown(service.dispose);
    await mount(t, Fixture()..service = service);
    await t.enterText(find.byKey(const ValueKey('home-intention')), text);
    await t.pump();
    final send = find.byTooltip('Send to AI Stylist');
    await t.tap(send);
    await t.tap(send);
    await t.pumpAndSettle();
    expect(find.byType(AssistantScreen), findsOneWidget);
    expect(calls.single, {
      'messages': [
        {'role': 'user', 'content': text},
      ],
      'homeTask': 'ask',
    });
    expect(find.text('Retry request'), findsOneWidget);
    await t.tap(find.text('Retry request'));
    await t.pumpAndSettle();
    expect(calls.length, 2);
    expect(calls.first, calls.last);
    expect(find.text('Test response'), findsOneWidget);
    expect(service.messages.length, 2);
    expect(
      t
          .widget<AssistantScreen>(find.byType(AssistantScreen))
          .request!
          .claim(AuthSession.authVersion.value),
      isFalse,
    );
  });
  testWidgets('Small safe area and scaled Quick Assistance stay accessible', (
    t,
  ) async {
    t.view.padding = const FakeViewPadding(top: 34, bottom: 24);
    addTearDown(t.view.resetPadding);
    await mount(t, Fixture(), width: 320, scale: 1.65);
    expect(
      t.getTopLeft(find.byKey(const ValueKey('home-intention'))).dy,
      greaterThan(34),
    );
    await reveal(t, 'Build with Your Wardrobe');
    expect(find.text('Build with Your Wardrobe').hitTestable(), findsOneWidget);
    expect(t.takeException(), isNull);
  });
  testWidgets('Hard exclusions block unsupported catalogue assistance', (
    t,
  ) async {
    await mount(
      t,
      Fixture()
        ..adapt = (c) => c.copyWith(
          hardConstraints: const HomeHardConstraints(avoidMaterials: ['wool']),
        ),
    );
    await reveal(t, 'Build an Outfit');
    await t.tap(find.text('Build an Outfit'));
    await t.pumpAndSettle();
    expect(find.textContaining('cannot verify all'), findsOneWidget);
    expect(find.byType(AssistantScreen), findsNothing);
  });
  testWidgets('Empty Home opens without sending', (t) async {
    await mount(t, Fixture());
    await t.tap(find.byTooltip('Open AI Stylist'));
    await t.pumpAndSettle();
    final screen = t.widget<AssistantScreen>(find.byType(AssistantScreen));
    expect(screen.request, isNull);
    expect(screen.initialQuery, isNull);
  });
  testWidgets('Quick panel and empty wardrobe add route', (t) async {
    await mount(t, Fixture()..wardrobeReady = false);
    await reveal(t, 'Build with Your Wardrobe');
    await t.tap(find.text('Build with Your Wardrobe'));
    await t.pumpAndSettle();
    expect(find.byType(AssistantScreen), findsNothing);
    expect(
      GoRouter.of(
        t.element(find.byType(Scaffold).last),
      ).routerDelegate.currentConfiguration.last.matchedLocation,
      contains('add'),
    );
  });
  testWidgets('Wardrobe action sends owned-only task', (t) async {
    await mount(t, Fixture());
    await reveal(t, 'Quick Assistance');
    await Scrollable.ensureVisible(t.element(find.text('Quick Assistance')));
    await t.pumpAndSettle();
    await shot(t, 'assistance');
    await t.tap(find.text('Build with Your Wardrobe'));
    await t.pumpAndSettle();
    final request = t
        .widget<AssistantScreen>(find.byType(AssistantScreen))
        .request!;
    expect(request.task, StylistTask.wardrobe);
    expect(request.occasion, 'today');
  });
  const face = HomeContextFact<Object>(
    key: 'faceShape',
    value: 'oval',
    authority: HomeInformationAuthority.confirmedObservation,
    freshness: HomeFreshness.current,
  );
  const style = HomeContextFact<String>(
    key: 'styleType',
    value: 'classic',
    authority: HomeInformationAuthority.confirmedPreference,
    freshness: HomeFreshness.current,
  );
  testWidgets('Partial hair offers only limited scope', (t) async {
    await mount(
      t,
      Fixture()..adapt = (c) => c.copyWith(confirmedFacts: {'faceShape': face}),
    );
    await reveal(t, 'Find Hairstyle');
    await t.tap(find.text('Find Hairstyle'));
    await t.pumpAndSettle();
    expect(find.text('Use face shape for ideas?'), findsOneWidget);
    expect(find.byType(AssistantScreen), findsNothing);
  });
  testWidgets('Partial general outfit asks occasion only', (t) async {
    await mount(t, Fixture()..adapt = (c) => c.copyWith(styleType: style));
    await reveal(t, 'Build an Outfit');
    await t.tap(find.text('Build an Outfit'));
    await t.pumpAndSettle();
    await t.tap(find.text('Office'));
    await t.pumpAndSettle();
    final request = t
        .widget<AssistantScreen>(find.byType(AssistantScreen))
        .request!;
    expect(request.task, StylistTask.outfit);
    expect(request.occasion, 'office');
    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
    await reveal(t, 'Build an Outfit');
    await t.tap(find.text('Build an Outfit'));
    await t.pumpAndSettle();
    expect(find.byType(AssistantScreen), findsOneWidget);
    expect(
      t.widget<AssistantScreen>(find.byType(AssistantScreen)).request!.occasion,
      'office',
    );
  });
  for (final pair in [
    ('Find Hairstyle', StylistTask.hair),
    ('Build an Outfit', StylistTask.outfit),
  ]) {
    testWidgets('Direct ${pair.$1} independent of learning', (t) async {
      await mount(
        t,
        Fixture()
          ..adapt = (c) => c.copyWith(
            styleType: style,
            maintenancePreference: const HomeContextFact<String>(
              key: 'maintenancePreference',
              value: 'low',
              authority: HomeInformationAuthority.confirmedPreference,
              freshness: HomeFreshness.current,
            ),
            confirmedFacts: {
              'faceShape': face,
              'hairType': const HomeContextFact<Object>(
                key: 'hairType',
                value: 'curly',
                authority: HomeInformationAuthority.confirmedObservation,
                freshness: HomeFreshness.current,
              ),
            },
          ),
      );
      if (pair.$2 == StylistTask.outfit) {
        await reveal(t, 'Everyday casual');
        await t.tap(find.text('Everyday casual'));
        await t.pumpAndSettle();
        await t.scrollUntilVisible(
          find.text('Build an Outfit').hitTestable(),
          -170,
          scrollable: find.byType(Scrollable).first,
        );
      }
      await reveal(t, pair.$1);
      await t.tap(find.text(pair.$1));
      await t.pumpAndSettle();
      expect(
        t.widget<AssistantScreen>(find.byType(AssistantScreen)).request!.task,
        pair.$2,
      );
    });
  }
  test('Late requested response cannot cross sessions', () async {
    await AuthSession.saveSession('first');
    final delayed = Completer<http.Response>();
    final service = AssistantService(
      client: AssistantClient(client: MockClient((_) => delayed.future)),
    );
    addTearDown(service.dispose);
    final pending = service.sendRequested(
      StylistRequest(StylistTask.ask, 'private', AuthSession.authVersion.value),
    );
    await AuthSession.saveSession('second');
    delayed.complete(http.Response('{"text":"private"}', 200));
    await pending;
    expect(service.messages, isEmpty);
    expect(service.failedRequest, isNull);
  });
  testWidgets('S01 public guest, keyboard and no private resources', (t) async {
    final f = Fixture();
    await mount(t, f, guest: true);
    await shot(t, 'guest');
    expect(find.text('Winter neutrals'), findsNothing);
    await t.enterText(find.byType(TextField), 'Hair for a wedding');
    t.view.viewInsets = const FakeViewPadding(bottom: 310);
    addTearDown(t.view.resetViewInsets);
    await t.pumpAndSettle();
    expect(find.text('CURRENT INTENTION'), findsNothing);
    expect(
      find.text('Hair for a wedding'),
      findsOneWidget,
    ); // only in draft input
    expect(t.takeException(), isNull);
  });
  testWidgets('S05 exact sheet save and remove', (t) async {
    final f = Fixture();
    await mount(t, f);
    await t.tap(find.text('View Look'));
    await t.pumpAndSettle();
    expect(find.text('Wool coat'), findsOneWidget);
    await shot(t, 'details');
    await t.tap(find.text('Save Look'));
    await t.pumpAndSettle();
    expect(f.saves, 1);
    await t.tap(find.text('Remove from Saved Looks'));
    await t.pumpAndSettle();
    expect(f.saved, isNull);
    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
    expect(find.text('View Look'), findsOneWidget);
  });
  testWidgets('S06 exact upcoming event with secondary look', (t) async {
    await mount(t, Fixture()..events = [event]);
    await shot(t, 'event');
    expect(find.textContaining('View Look ·'), findsOneWidget);
    await reveal(t, 'Plan my look');
    await t.tap(find.text('Plan my look'));
    await t.pumpAndSettle();
    final builder = t.widget<BuildOutfitScreen>(find.byType(BuildOutfitScreen));
    expect(
      (builder.eventId, builder.eventTitle, builder.initialOccasion),
      (event.id, event.title, event.eventType),
    );
  });
  testWidgets('S02 empty daily and tomorrow opens dated creation', (t) async {
    await mount(t, Fixture()..result = const TodayLookResult.noneAvailable());
    await reveal(t, 'Create an Event');
    expect(find.text('From your wardrobe'), findsNothing);
    await reveal(t, 'Plan tomorrow');
    await t.tap(find.text('Plan tomorrow'));
    await t.pumpAndSettle();
    await t.scrollUntilVisible(
      find.text('Add a dated event').hitTestable(),
      160,
      scrollable: find.byType(Scrollable).last,
    );
    await t.pumpAndSettle();
    await t.tap(find.text('Add a dated event'));
    await t.pumpAndSettle();
    final date = DateTime.now();
    expect(
      t.widget<AddEventScreen>(find.byType(AddEventScreen)).initialDay,
      DateTime(date.year, date.month, date.day + 1),
    );
  });
  testWidgets('S13 profile unavailable keeps assistance accessible', (t) async {
    await mount(t, Fixture()..unavailable = true);
    expect(find.text('From your wardrobe'), findsNothing);
    await reveal(t, 'Scan My Outfit');
    expect(find.text('Build an Outfit'), findsOneWidget);
  });
  test(
    'S15 delayed reads and duplicate mutations cannot cross accounts',
    () async {
      HomeCustomer owner = (epoch: 1, authenticated: true, name: 'A');
      final f = Fixture()..delayed = Completer();
      final d = HomeDailyController(f.sources, () => owner);
      addTearDown(d.dispose);
      final read = d.refresh();
      owner = (epoch: 2, authenticated: true, name: 'B');
      d.clear();
      f.delayed!.complete(f.result);
      await read;
      expect(d.result, isNull);
      f.delayed = null;
      await d.refresh();
      await d.check(look);
      f.pending = Completer();
      final save = d.toggle(look);
      await d.toggle(look);
      expect(f.saves, 1);
      owner = (epoch: 3, authenticated: false, name: null);
      d.clear();
      f.pending!.complete(
        SavedTodayLook(
          id: 'old',
          title: look.title,
          snapshot: look.snapshot,
          createdAt: now,
        ),
      );
      await save;
      expect(d.savedId, isNull);
      expect(d.result, isNull);
    },
  );

  for (final pair in [
    ('Build an Outfit', '/stylist/build-outfit'),
    ('Scan My Outfit', '/stylist/scan-outfit'),
    ('Find Hairstyle', '/stylist/hairstyle'),
    ('Grooming', '/stylist/grooming'),
    ('Style an Event', '/stylist/events'),
    ('Explore Style', '/discover'),
    ('Create an Event', '/stylist/events/add'),
    ('Analysis history', '/stylist/analysis-history'),
    ('Build with Your Wardrobe', '/assistant'),
    ('Saved Looks', '/profile/saved-looks'),
  ]) {
    testWidgets('Mounted quick action ${pair.$1}', (t) async {
      await mount(t, Fixture());
      final router = GoRouter.of(t.element(find.byType(HomeFoundationScreen)));
      await reveal(t, pair.$1);
      await t.tap(find.text(pair.$1).hitTestable().first);
      await t.pump();
      await t.pump(const Duration(milliseconds: 500));
      expect(
        router.routerDelegate.currentConfiguration.last.matchedLocation,
        pair.$2,
      );
      expect(t.takeException(), isNull);
    });
  }
  testWidgets('S04 catalogue identity survives the Discover handoff', (
    t,
  ) async {
    await mount(
      t,
      Fixture()
        ..preview = (
          title: 'Textured quiff',
          image: null,
          label: 'Curated Looks',
          lookId: 'textured_quiff',
        ),
    );
    final router = GoRouter.of(t.element(find.byType(HomeFoundationScreen)));
    await reveal(t, 'Textured quiff');
    expect(find.text('Save Look'), findsNothing);
    await t.tap(find.text('Textured quiff'));
    await t.pumpAndSettle();
    expect(
      router.routerDelegate.currentConfiguration.last.matchedLocation,
      '/discover/look-details',
    );
    expect(
      find.byWidgetPredicate(
        (w) => w is LookDetailsScreen && w.lookId == 'textured_quiff',
      ),
      findsOneWidget,
    );
  });
  testWidgets('S16 transient daily failure retains seasonal and recovers', (
    t,
  ) async {
    final f = Fixture()
      ..result = const TodayLookResult.failure(
        TodayLookFailure.serviceUnavailable,
      );
    await mount(t, f);
    await reveal(t, 'Retry daily look');
    f.result = TodayLookResult.available(look);
    await t.tap(find.text('Retry daily look'));
    await t.pumpAndSettle();
    await t.drag(find.byType(ListView).first, const Offset(0, 850));
    await t.pumpAndSettle();
    expect(find.text('View Look'), findsOneWidget);
    await reveal(t, 'Seasonal curation');
    expect(find.text('Save Look'), findsNothing);
  });

  testWidgets(
    'Try This Look retains the exact object and authoritative save ID',
    (t) async {
      await mount(t, Fixture()..saved = 'saved-id');
      await t.tap(find.text('View Look'));
      await t.pumpAndSettle();
      await t.tap(find.text('Try This Look'));
      await t.pumpAndSettle();
      final handoff = t
          .widget<DailyOutfitScreen>(find.byType(DailyOutfitScreen))
          .initialLook!;
      expect(handoff.look, same(look));
      expect(handoff.savedId, 'saved-id');
      expect(find.text('Winter neutrals'), findsWidgets);
    },
  );

  testWidgets(
    'H06-R2 removes duplicate wardrobe entry across new, partial, and returning states',
    (t) async {
      Future<void> verifyNoDuplicate({
        required Fixture fixture,
        bool guest = false,
      }) async {
        await mount(t, fixture, guest: guest);
        await reveal(t, 'Build with Your Wardrobe');
        expect(find.text('Build with Your Wardrobe'), findsOneWidget);
        await reveal(t, 'Personal Style Space');
        expect(find.text('Personal Style Space'), findsOneWidget);
        expect(
          find.descendant(
            of: find.byType(Card),
            matching: find.text('Wardrobe'),
          ),
          findsOneWidget,
        );
        expect(find.text('Build with your wardrobe'), findsNothing);
        expect(find.text('Three recorded pieces, one favorite.'), findsNothing);
        expect(find.text('Choose pieces you already own'), findsNothing);
        expect(t.takeException(), isNull);
      }

      // 1. New-user (guest) state
      await verifyNoDuplicate(
        fixture: Fixture()..wardrobeReady = false,
        guest: true,
      );

      // 2. Partial-profile state
      await verifyNoDuplicate(
        fixture: Fixture()
          ..adapt = (c) => c.copyWith(confirmedFacts: {'faceShape': face}),
      );

      // 3. Returning-user state + visual capture + Personal Style Space Wardrobe nav
      await verifyNoDuplicate(fixture: Fixture());
      await Scrollable.ensureVisible(
        t.element(find.text('Personal Style Space')),
        alignment: 0.2,
      );
      await t.pumpAndSettle();
      await shot(t, 'personal-style-space');

      final router = GoRouter.of(t.element(find.byType(HomeFoundationScreen)));
      await t.tap(
        find.descendant(of: find.byType(Card), matching: find.text('Wardrobe')),
      );
      await t.pumpAndSettle();
      expect(
        router.routerDelegate.currentConfiguration.last.matchedLocation,
        '/wardrobe',
      );
    },
  );
}
