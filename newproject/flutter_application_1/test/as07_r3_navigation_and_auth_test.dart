import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/auth_guard.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/profile/presentation/profile_screen.dart';
import 'package:fansivibe/features/profile/presentation/widgets/profile_landing_sections.dart';
import 'package:fansivibe/features/stylist/presentation/stylist_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _EmptyWardrobeRepo implements WardrobeRepository {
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

class _EmptyEventsRepo implements EventsRepository {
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

GoRouter _buildStylistAndProfileRouter({List<String>? pushedRoutes}) {
  return GoRouter(
    initialLocation: '/stylist',
    routes: [
      StatefulShellRoute.indexedStack(
        builder: (context, state, shell) => Scaffold(body: shell),
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/stylist',
                name: RouteNames.stylist,
                builder: (context, state) => StylistScreen(
                  wardrobeRepository: _EmptyWardrobeRepo(),
                  eventsRepository: _EmptyEventsRepo(),
                ),
                routes: [
                  GoRoute(
                    path: 'hairstyle',
                    name: RouteNames.hairstyle,
                    builder: (context, state) {
                      pushedRoutes?.add(RouteNames.hairstyle);
                      return Scaffold(
                        appBar: AppBar(title: const Text('Hairstyle Advisor')),
                        body: const Center(
                          child: Text('Hairstyle Destination'),
                        ),
                      );
                    },
                  ),
                  GoRoute(
                    path: 'beard-advisor',
                    name: RouteNames.beardAdvisor,
                    builder: (context, state) {
                      pushedRoutes?.add(RouteNames.beardAdvisor);
                      return Scaffold(
                        appBar: AppBar(title: const Text('Beard Advisor')),
                        body: const Center(child: Text('Beard Destination')),
                      );
                    },
                  ),
                  GoRoute(
                    path: 'grooming-advisor',
                    name: RouteNames.groomingAdvisor,
                    builder: (context, state) {
                      pushedRoutes?.add(RouteNames.groomingAdvisor);
                      return Scaffold(
                        appBar: AppBar(title: const Text('Grooming Advisor')),
                        body: const Center(child: Text('Grooming Destination')),
                      );
                    },
                  ),
                  GoRoute(
                    path: 'scan-outfit',
                    name: RouteNames.scanOutfit,
                    builder: (context, state) {
                      pushedRoutes?.add(RouteNames.scanOutfit);
                      return Scaffold(
                        appBar: AppBar(title: const Text('Scan Outfit')),
                        body: const Center(child: Text('Scan Destination')),
                      );
                    },
                  ),
                ],
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/profile',
                name: RouteNames.profile,
                builder: (context, state) => ProfileScreen(
                  wardrobeRepository: _EmptyWardrobeRepo(),
                  displayName: 'Test User',
                ),
              ),
            ],
          ),
        ],
      ),
    ],
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.savedLocally = false;
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.savedLocally = false;
  });

  group('AS07-R3 Navigation UX & Auth Guard Corrections', () {
    testWidgets(
      '1 & 2. Profile pushed from Appearance Assessment shows back control and pops back to StylistScreen',
      (WidgetTester tester) async {
        tester.view.physicalSize = const Size(390, 844);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        LocalStorage.savedLocally = true;
        final router = _buildStylistAndProfileRouter();

        await tester.pumpWidget(FansivibeApp(router: router));
        await tester.pumpAndSettle();

        expect(find.byType(StylistScreen), findsOneWidget);

        await tester.ensureVisible(find.text('Appearance Assessment'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Appearance Assessment'));
        await tester.pumpAndSettle();

        expect(find.byType(ProfileScreen), findsOneWidget);
        expect(find.byType(ProfileTopBar), findsOneWidget);
        expect(find.byKey(const Key('profile_back_button')), findsOneWidget);
        expect(find.byTooltip('Back'), findsOneWidget);

        await tester.tap(find.byKey(const Key('profile_back_button')));
        await tester.pumpAndSettle();

        expect(find.byType(StylistScreen), findsOneWidget);
        expect(find.byType(ProfileScreen), findsNothing);
      },
    );

    testWidgets(
      '3. Profile shell-tab entry does not show an inappropriate back control',
      (WidgetTester tester) async {
        tester.view.physicalSize = const Size(390, 844);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        LocalStorage.savedLocally = true;
        final router = _buildStylistAndProfileRouter();

        await tester.pumpWidget(FansivibeApp(router: router));
        await tester.pumpAndSettle();

        router.goNamed(RouteNames.profile);
        await tester.pumpAndSettle();

        expect(find.byType(ProfileScreen), findsOneWidget);
        expect(find.byType(ProfileTopBar), findsOneWidget);
        expect(find.byKey(const Key('profile_back_button')), findsNothing);
      },
    );

    testWidgets(
      '4 & 6. Fashion Reasoning AppBar button prevents rapid double-tap duplicate push and allows reopening after pop',
      (WidgetTester tester) async {
        await AuthSession.saveSession('tok-as07-r3');
        final pushedRoutes = <String>[];

        final service = AssistantService(
          client: AssistantClient(
            client: MockClient((_) async => http.Response('{}', 200)),
          ),
        );

        final router = GoRouter(
          initialLocation: '/assistant',
          routes: [
            GoRoute(
              path: '/assistant',
              name: RouteNames.assistant,
              builder: (context, state) => AssistantScreen(service: service),
            ),
            GoRoute(
              path: '/reasoning',
              name: RouteNames.fashionReasoning,
              builder: (context, state) {
                pushedRoutes.add(RouteNames.fashionReasoning);
                return Scaffold(
                  appBar: AppBar(title: const Text('Fashion Reasoning')),
                  body: const Center(child: Text('Fashion Reasoning Screen')),
                );
              },
            ),
          ],
        );

        await tester.pumpWidget(FansivibeApp(router: router));
        await tester.pumpAndSettle();

        final reasoningBtn = find.byTooltip('Fashion Reasoning');
        expect(reasoningBtn, findsOneWidget);

        // Rapid double-tap in the same frame before pumpAndSettle.
        await tester.tap(reasoningBtn);
        await tester.tap(reasoningBtn, warnIfMissed: false);
        await tester.pumpAndSettle();

        expect(pushedRoutes, [RouteNames.fashionReasoning]);
        expect(find.text('Fashion Reasoning Screen'), findsOneWidget);

        // Pop back to Assistant and verify legitimate reopening still works.
        router.pop();
        await tester.pumpAndSettle();

        expect(find.byType(AssistantScreen), findsOneWidget);
        await tester.tap(reasoningBtn);
        await tester.pumpAndSettle();

        expect(pushedRoutes, [
          RouteNames.fashionReasoning,
          RouteNames.fashionReasoning,
        ]);
      },
    );

    testWidgets(
      '5 & 6. Stylist advisor tiles prevent rapid duplicate pushes and allow reopening after pop',
      (WidgetTester tester) async {
        tester.view.physicalSize = const Size(390, 844);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        final pushedRoutes = <String>[];
        final router = _buildStylistAndProfileRouter(
          pushedRoutes: pushedRoutes,
        );

        await tester.pumpWidget(FansivibeApp(router: router));
        await tester.pumpAndSettle();

        // Hairstyle Advisor rapid double-tap
        await tester.ensureVisible(find.text('Hairstyle Advisor'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Hairstyle Advisor'));
        await tester.tap(find.text('Hairstyle Advisor'), warnIfMissed: false);
        await tester.pumpAndSettle();
        expect(pushedRoutes, [RouteNames.hairstyle]);

        router.pop();
        await tester.pumpAndSettle();

        // Reopen Hairstyle Advisor after popping
        await tester.tap(find.text('Hairstyle Advisor'));
        await tester.pumpAndSettle();
        expect(pushedRoutes, [RouteNames.hairstyle, RouteNames.hairstyle]);

        router.pop();
        await tester.pumpAndSettle();

        // Beard Advisor rapid double-tap
        await tester.tap(find.text('Beard Advisor'));
        await tester.tap(find.text('Beard Advisor'), warnIfMissed: false);
        await tester.pumpAndSettle();
        expect(pushedRoutes, [
          RouteNames.hairstyle,
          RouteNames.hairstyle,
          RouteNames.beardAdvisor,
        ]);

        router.pop();
        await tester.pumpAndSettle();

        // Grooming Advisor rapid double-tap
        await tester.ensureVisible(find.text('Grooming Advisor'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Grooming Advisor'));
        await tester.tap(find.text('Grooming Advisor'), warnIfMissed: false);
        await tester.pumpAndSettle();
        expect(pushedRoutes, [
          RouteNames.hairstyle,
          RouteNames.hairstyle,
          RouteNames.beardAdvisor,
          RouteNames.groomingAdvisor,
        ]);
      },
    );

    testWidgets(
      '7. Route-level /reasoning guard handles authenticated, guest, and unauthenticated non-guest states without loops',
      (WidgetTester tester) async {
        GoRouter buildGuardedRouter() {
          return GoRouter(
            initialLocation: '/reasoning',
            refreshListenable: AuthSession.authVersion,
            redirect: (context, state) {
              final isAuthenticated = AuthSession.isAuthenticated;
              final isGuest = !isAuthenticated && LocalStorage.savedLocally;
              return authRedirect(
                state.uri.path,
                isAuthenticated: isAuthenticated,
                isGuest: isGuest,
              );
            },
            routes: [
              GoRoute(
                path: '/entry',
                name: RouteNames.entry,
                builder: (context, state) =>
                    const Scaffold(body: Center(child: Text('Entry Screen'))),
              ),
              GoRoute(
                path: '/home',
                name: RouteNames.home,
                builder: (context, state) =>
                    const Scaffold(body: Center(child: Text('Home Screen'))),
              ),
              GoRoute(
                path: '/assistant',
                name: RouteNames.assistant,
                builder: (context, state) => const Scaffold(
                  body: Center(child: Text('Assistant Screen')),
                ),
              ),
              GoRoute(
                path: '/reasoning',
                name: RouteNames.fashionReasoning,
                builder: (context, state) => const Scaffold(
                  body: Center(child: Text('Reasoning Screen')),
                ),
              ),
            ],
          );
        }

        // State 1: Unauthenticated non-guest -> redirected to /entry (no loop)
        final unauthRouter = buildGuardedRouter();
        await tester.pumpWidget(FansivibeApp(router: unauthRouter));
        await tester.pumpAndSettle();
        expect(find.text('Entry Screen'), findsOneWidget);
        expect(find.text('Reasoning Screen'), findsNothing);

        // State 2: Explicit guest -> redirected to /entry (no loop)
        LocalStorage.savedLocally = true;
        final guestRouter = buildGuardedRouter();
        await tester.pumpWidget(FansivibeApp(router: guestRouter));
        await tester.pumpAndSettle();
        expect(find.text('Entry Screen'), findsOneWidget);
        expect(find.text('Reasoning Screen'), findsNothing);

        // State 3: Authenticated user -> reaches /reasoning
        LocalStorage.savedLocally = false;
        await AuthSession.saveSession('tok-auth-reasoning');
        final authedRouter = buildGuardedRouter();
        await tester.pumpWidget(FansivibeApp(router: authedRouter));
        await tester.pumpAndSettle();
        expect(find.text('Reasoning Screen'), findsOneWidget);
      },
    );
  });
}
