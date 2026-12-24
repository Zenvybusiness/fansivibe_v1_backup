import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/app/router/router_shell.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_item_screen.dart';
import 'package:fansivibe/features/home/data/home_experience_repository.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

HomeCustomer owner(int epoch, [String name = 'Test account']) =>
    (epoch: epoch, authenticated: true, name: name);
HomeCustomer guest(int epoch) =>
    (epoch: epoch, authenticated: false, name: null);
final DateTime now = DateTime.utc(2026, 12, 14);

class FixtureRepository implements HomeExperienceRepository {
  FixtureRepository(this.fetch);
  final Future<HomeSummary> Function(HomeSource, HomeCustomer) fetch;
  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) =>
      fetch(source, customer);
}

StatefulShellRoute shell(List<RouteBase> routes) =>
    routes.whereType<StatefulShellRoute>().single;
GoRoute home(List<RouteBase> routes) =>
    shell(routes).branches.first.routes.whereType<GoRoute>().single;

Widget harness(
  ValueNotifier<HomeCustomer> session,
  HomeExperienceRepository repository, {
  HomeNavigate? navigate,
}) => MaterialApp(
  theme: FansivibeTheme.lightTheme,
  home: HomeFoundationScreen(
    repository: repository,
    currentCustomer: () => session.value,
    sessionChanges: session,
    navigate: navigate ?? (_, _) {},
  ),
);

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  testWidgets('default route builder is HomeFoundationScreen', (
    tester,
  ) async {
    late Widget built;
    final defaultHome = home(buildAppRoutes());
    final router = GoRouter(
      initialLocation: '/home',
      routes: [
        GoRoute(
          path: '/home',
          builder: (context, state) {
            built = defaultHome.builder!(context, state);
            return const SizedBox();
          },
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    expect(built, isA<HomeFoundationScreen>());
  });

  testWidgets('empty wardrobe CTA args resolve to AddWardrobeItemScreen', (
    tester,
  ) async {
    final router = GoRouter(
      initialLocation: '/splash',
      routes: buildAppRoutes(),
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      MaterialApp.router(
        theme: FansivibeTheme.lightTheme,
        routerConfig: router,
      ),
    );
    router.goNamed(
      RouteNames.wardrobeAddItem,
      extra: AddWardrobeItemArgs(
        category: AddItemConfig.categories.first,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byType(AddWardrobeItemScreen), findsOneWidget);
    expect(
      find.text('Could not load the requested content. Please go back and try again.'),
      findsNothing,
    );
  });

  testWidgets(
    'enabled route mounts real foundation in the existing shell for a guest',
    (tester) async {
      final router = GoRouter(
        initialLocation: '/home',
        routes: buildAppRoutes(adaptiveHomeEnabled: true),
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(
        MaterialApp.router(
          theme: FansivibeTheme.lightTheme,
          routerConfig: router,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(RouterShell), findsOneWidget);
      expect(find.byType(HomeFoundationScreen), findsOneWidget);
      expect(find.byType(HomeScreen), findsNothing);
      expect(find.text('Make it yours.'), findsOneWidget);
      expect(find.text('Avery'), findsNothing);
      expect(find.text('Your intention'), findsOneWidget);
      final progress = find.text('Open Style Progress');
      final scroll = find
          .descendant(
            of: find.byType(ListView),
            matching: find.byType(Scrollable),
          )
          .first;
      await tester.scrollUntilVisible(
        progress.hitTestable(),
        210,
        scrollable: scroll,
      );
      await tester.tap(progress);
      await tester.pumpAndSettle();
      expect(find.text('Progress records are unavailable.'), findsOneWidget);
    },
  );

  test(
    'actual read repositories preserve owner auth, total, empty and unavailable',
    () async {
      await AuthSession.saveSession('test-owner');
      final scope = owner(AuthSession.authVersion.value);
      var customer = scope;
      final saved = SavedLooksRepositoryImpl(
        client: SavedLooksClient(
          client: MockClient((request) async {
            expect(request.headers['Authorization'], 'Bearer test-owner');
            expect(request.url.queryParameters['page_size'], '1');
            return http.Response(
              jsonEncode({'items': <Object>[], 'total': 12}),
              200,
            );
          }),
        ),
      );
      final wardrobe = WardrobeRepositoryImpl(
        client: WardrobeClient(
          client: MockClient((request) async {
            expect(request.headers['Authorization'], 'Bearer test-owner');
            return http.Response('{"items":[],"total":0}', 200);
          }),
        ),
      );
      final adapter = ReadOnlyHomeRepository(
        currentCustomer: () => customer,
        savedLooksTotal: () async =>
            (await saved.listSavedLooks(pageSize: 1))?.total,
        hasWardrobeItems: () async => (await wardrobe.listItems()).isNotEmpty,
        now: () => now,
      );
      expect((await adapter.read(HomeSource.savedLooks, scope)).count, 12);
      expect(
        (await adapter.read(HomeSource.wardrobe, scope)).availability,
        HomeAvailability.empty,
      );
      expect((await adapter.read(HomeSource.progress, scope)).count, isNull);
      customer = guest(scope.epoch + 1);
      expect(
        (await adapter.read(HomeSource.savedLooks, scope)).availability,
        HomeAvailability.unavailable,
      );
      await AuthSession.clearSession();
    },
  );

  testWidgets(
    'actual Assistant route prefills an editable draft without sending',
    (tester) async {
      final router = GoRouter(
        initialLocation: '/home',
        routes: buildAppRoutes(adaptiveHomeEnabled: true),
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(
        MaterialApp.router(
          theme: FansivibeTheme.lightTheme,
          routerConfig: router,
        ),
      );
      router.pushNamed(
        'assistant',
        extra: HomeStylistHandoff(
          authEpoch: AuthSession.authVersion.value,
          intention: 'An interview draft',
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(AssistantScreen), findsOneWidget);
      final field = tester.widget<TextField>(find.byType(TextField));
      expect(field.controller!.text, 'An interview draft');
      expect(find.text('An interview draft'), findsOneWidget);
    },
  );

  test('old HTTP 401s do not invalidate the new owner', () async {
    await AuthSession.saveSession('old-owner');
    final delayed = Completer<http.Response>();
    final saved = SavedLooksClient(client: MockClient((_) => delayed.future));
    final wardrobe = WardrobeClient(client: MockClient((_) => delayed.future));
    final first = saved.listSavedLooks();
    final second = wardrobe.listItems();
    await AuthSession.saveSession('new-owner');
    delayed.complete(http.Response('{}', 401));
    expect(await first, isNull);
    expect(await second, isNull);
    expect(AuthSession.token, 'new-owner');
    await AuthSession.clearSession();
  });

  test(
    'partial failure, isolated retry and stale responses cannot cross owner or generation',
    () async {
      final session = ValueNotifier(owner(1));
      final oldRead = Completer<HomeSummary>();
      final oldRetry = Completer<HomeSummary>();
      var wardrobeCalls = 0;
      final controller = HomeExperienceController(
        currentCustomer: () => session.value,
        sessionChanges: session,
        repository: FixtureRepository((source, customer) async {
          if (customer.epoch == 1 && source == HomeSource.savedLooks) {
            return oldRead.future;
          }
          if (source == HomeSource.wardrobe) {
            wardrobeCalls++;
            if (wardrobeCalls == 1) throw StateError('offline');
            if (wardrobeCalls == 2) return oldRetry.future;
          }
          return HomeSummary.empty(now);
        }),
      );
      addTearDown(() {
        controller.dispose();
        session.dispose();
      });
      final initial = controller.refresh();
      await Future<void>.delayed(Duration.zero);
      expect(
        controller.experience.resources[HomeSource.savedLooks]!.availability,
        HomeAvailability.loading,
      );
      expect(
        controller.experience.resources[HomeSource.wardrobe]!.retryable,
        isTrue,
      );
      final retry = controller.retry(HomeSource.wardrobe);
      await controller.retry(HomeSource.wardrobe);
      oldRetry.complete(HomeSummary.ready(now, count: 77));
      await retry;
      expect(
        controller.experience.resources[HomeSource.wardrobe]!.availability,
        HomeAvailability.empty,
      );
      controller.intentionAction('Private draft');
      session.value = owner(2, 'Second account');
      oldRead.complete(HomeSummary.ready(now, count: 99));
      await initial;
      await Future<void>.delayed(Duration.zero);
      expect(controller.experience.customer.name, 'Second account');
      expect(controller.experience.intention, isNull);
      expect(controller.experience.resources[HomeSource.savedLooks]!.count, 0);
      session.value = guest(3);
      expect(
        controller.experience.resources[HomeSource.wardrobe]!.count,
        isNull,
      );
    },
  );

  for (final width in [320.0, 430.0]) {
    testWidgets('five zones, summaries and workspace at width $width', (
      tester,
    ) async {
      await tester.binding.setSurfaceSize(Size(width, 760));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      tester.platformDispatcher.textScaleFactorTestValue = 1.6;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      final session = ValueNotifier(owner(7));
      addTearDown(session.dispose);
      final actions = <HomeAction>[];
      await tester.pumpWidget(
        harness(
          session,
          FixtureRepository((source, _) async {
            if (source == HomeSource.history) {
              return const HomeSummary.unavailable();
            }
            if (source == HomeSource.savedLooks) {
              return HomeSummary.ready(now, count: 3);
            }
            return HomeSummary.empty(now);
          }),
          navigate: (_, action) => actions.add(action),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Welcome, Test account.'), findsOneWidget);
      expect(find.text('Quiet luxury'), findsOneWidget);
      final target = find.text('Find Hairstyle');
      final scroll = find
          .descendant(
            of: find.byType(ListView),
            matching: find.byType(Scrollable),
          )
          .first;
      await tester.scrollUntilVisible(
        target.hitTestable(),
        240,
        scrollable: scroll,
      );
      await tester.tap(target);
      expect(actions.single.destination, HomeDestination.hairstyle);
      final progress = find.text('Open Style Progress');
      await tester.scrollUntilVisible(
        progress.hitTestable(),
        240,
        scrollable: scroll,
      );
      await tester.tap(progress);
      await tester.pumpAndSettle();
      expect(find.text('No progress recorded yet.'), findsOneWidget);
      expect(find.widgetWithText(ChoiceChip, 'Overview'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets(
    'unsupported router actions stay put; supported actions use named routes',
    (tester) async {
      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (context, _) => Scaffold(
              body: Column(
                children: [
                  TextButton(
                    onPressed: () => navigateFromHome(
                      context,
                      const HomeAction(HomeDestination.notifications),
                    ),
                    child: const Text('Unavailable'),
                  ),
                  TextButton(
                    onPressed: () => navigateFromHome(
                      context,
                      const HomeAction(HomeDestination.savedLooks),
                    ),
                    child: const Text('Guest saves'),
                  ),
                  TextButton(
                    onPressed: () => navigateFromHome(
                      context,
                      const HomeAction(HomeDestination.outfit),
                    ),
                    child: const Text('Outfit'),
                  ),
                  TextButton(
                    onPressed: () => navigateFromHome(
                      context,
                      const HomeAction(
                        HomeDestination.stylist,
                        intention: 'An interview',
                      ),
                    ),
                    child: const Text('Intention'),
                  ),
                ],
              ),
            ),
          ),
          GoRoute(
            path: '/builder',
            name: 'build-outfit',
            builder: (_, _) => const Text('Correct destination'),
          ),
          GoRoute(
            path: '/assistant-test',
            name: 'assistant',
            builder: (_, state) =>
                Text((state.extra! as HomeStylistDraft).text),
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.tap(find.text('Unavailable'));
      await tester.tap(find.text('Guest saves'));
      expect(router.routeInformationProvider.value.uri.path, '/');
      await tester.tap(find.text('Outfit'));
      await tester.pumpAndSettle();
      expect(find.text('Correct destination'), findsOneWidget);
      router.pop();
      await tester.pumpAndSettle();
      await tester.tap(find.text('Intention'));
      await tester.pumpAndSettle();
      expect(find.text('An interview'), findsOneWidget);
    },
  );

  testWidgets('event wardrobe guidance pushes context to Wardrobe', (
    tester,
  ) async {
    await AuthSession.saveSession('wardrobe-event-token');
    addTearDown(AuthSession.resetForTest);
    Object? pushedExtra;
    const event = HomeOccasionSummary(
      id: 'event-1',
      title: 'Gallery Opening',
      eventType: 'cocktail',
      eventDate: '2030-05-15',
    );
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (context, _) => Scaffold(
            body: TextButton(
              onPressed: () => navigateFromHome(
                context,
                HomeAction(
                  HomeDestination.wardrobe,
                  event: event,
                  epoch: AuthSession.authVersion.value,
                ),
              ),
              child: const Text('Event wardrobe'),
            ),
          ),
        ),
        GoRoute(
          path: '/wardrobe',
          name: RouteNames.wardrobe,
          builder: (_, state) {
            pushedExtra = state.extra;
            return const Scaffold(body: Text('Wardrobe destination'));
          },
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.tap(find.text('Event wardrobe'));
    await tester.pumpAndSettle();
    expect(find.text('Wardrobe destination'), findsOneWidget);
    expect(pushedExtra, <String, String>{
      'eventId': 'event-1',
      'eventTitle': 'Gallery Opening',
      'occasion': 'cocktail',
      'returnDestination': RouteNames.home,
    });
  });
}
