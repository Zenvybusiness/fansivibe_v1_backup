import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_routes.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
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

List<String> _collectRouteNames(List<RouteBase> routes) {
  final names = <String>[];
  for (final route in routes) {
    if (route is GoRoute) {
      if (route.name != null) names.add(route.name!);
      names.addAll(_collectRouteNames(route.routes));
    } else if (route is StatefulShellRoute) {
      for (final branch in route.branches) {
        names.addAll(_collectRouteNames(branch.routes));
      }
    }
  }
  return names;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.savedLocally = false;
  });

  group('AS07-R1 Navigation & Journey Continuity', () {
    test(
      '1 & 2. Assistant grooming routes to Grooming Advisor while legacy grooming routes stay registered',
      () {
        expect(
          AssistantRoutes.routeFor('open_grooming'),
          RouteNames.groomingAdvisor,
        );
        expect(
          AssistantRoutes.routeFor('grooming'),
          RouteNames.groomingAdvisor,
        );

        final registeredNames = _collectRouteNames(appRoutes);
        expect(registeredNames, contains(RouteNames.groomingAdvisor));
        expect(registeredNames, contains(RouteNames.groomingAdvisorDetails));
        expect(registeredNames, contains(RouteNames.groomingAdvisorRoutine));
        // Legacy grooming routes remain compatible
        expect(registeredNames, contains(RouteNames.grooming));
        expect(registeredNames, contains(RouteNames.groomingProcessing));
        expect(registeredNames, contains(RouteNames.groomingResult));
        expect(registeredNames, contains(RouteNames.groomingDetails));
      },
    );

    test(
      '3 & 4. Assistant supports open_beard, try-on, events, and scan routes',
      () {
        expect(AssistantRoutes.routeFor('open_beard'), RouteNames.beardAdvisor);
        expect(AssistantRoutes.routeFor('beard'), RouteNames.beardAdvisor);
        expect(AssistantRoutes.routeFor('open_try_on'), RouteNames.tryOn);
        expect(AssistantRoutes.routeFor('try-on'), RouteNames.tryOn);
        expect(AssistantRoutes.routeFor('open_events'), RouteNames.events);
        expect(AssistantRoutes.routeFor('events'), RouteNames.events);
        expect(AssistantRoutes.routeFor('open_scan'), RouteNames.scanOutfit);
        expect(AssistantRoutes.routeFor('scan'), RouteNames.scanOutfit);

        final registeredNames = _collectRouteNames(appRoutes);
        expect(registeredNames, contains(RouteNames.beardAdvisor));
        expect(registeredNames, contains(RouteNames.tryOn));
        expect(registeredNames, contains(RouteNames.events));
        expect(registeredNames, contains(RouteNames.scanOutfit));
      },
    );

    testWidgets(
      '5 & 6. Opening an advisor from Assistant preserves conversation and back navigation restores it',
      (WidgetTester tester) async {
        await AuthSession.saveSession('tok-as07');
        final pushedRoutes = <String>[];

        final mockClient = MockClient((request) async {
          return http.Response(
            jsonEncode({
              'intent': 'grooming',
              'text': 'Here is your personalized grooming plan.',
              'cards': [
                {
                  'title': 'Start Grooming Routine',
                  'subtitle': 'Build a daily skin and beard routine',
                  'action': 'open_grooming',
                },
              ],
              'clarifications': <dynamic>[],
              'navigation': {'route': 'open_beard', 'label': 'Beard Advisor'},
            }),
            200,
            headers: {'content-type': 'application/json; charset=UTF-8'},
          );
        });

        final service = AssistantService(
          client: AssistantClient(client: mockClient),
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
              path: '/stylist/grooming-advisor',
              name: RouteNames.groomingAdvisor,
              builder: (context, state) {
                pushedRoutes.add(RouteNames.groomingAdvisor);
                return Scaffold(
                  appBar: AppBar(title: const Text('Grooming Advisor')),
                  body: const Center(child: Text('Grooming Advisor Screen')),
                );
              },
            ),
            GoRoute(
              path: '/stylist/beard-advisor',
              name: RouteNames.beardAdvisor,
              builder: (context, state) {
                pushedRoutes.add(RouteNames.beardAdvisor);
                return Scaffold(
                  appBar: AppBar(title: const Text('Beard Advisor')),
                  body: const Center(child: Text('Beard Advisor Screen')),
                );
              },
            ),
          ],
        );

        await tester.pumpWidget(FansivibeApp(router: router));
        await tester.pumpAndSettle();

        await tester.enterText(
          find.byType(TextField),
          'Help me with grooming and beard',
        );
        await tester.tap(find.byIcon(Icons.send_rounded));
        await tester.pumpAndSettle();

        expect(
          find.text('Here is your personalized grooming plan.'),
          findsOneWidget,
        );

        // Tap card 'Open' button -> pushes Grooming Advisor (not legacy grooming)
        await tester.ensureVisible(find.text('Open'));
        await tester.tap(find.text('Open'));
        await tester.pumpAndSettle();

        expect(find.text('Grooming Advisor Screen'), findsOneWidget);
        expect(pushedRoutes, [RouteNames.groomingAdvisor]);
        expect(router.canPop(), isTrue);

        // Back navigation restores the exact Assistant conversation
        router.pop();
        await tester.pumpAndSettle();

        expect(find.byType(AssistantScreen), findsOneWidget);
        expect(
          find.text('Here is your personalized grooming plan.'),
          findsOneWidget,
        );
        expect(find.text('Help me with grooming and beard'), findsOneWidget);

        // Tap NavigationRequest chip -> pushes Beard Advisor & back restores conversation
        await tester.tap(find.text('Open Beard Advisor'));
        await tester.pumpAndSettle();

        expect(find.text('Beard Advisor Screen'), findsOneWidget);
        expect(pushedRoutes, [
          RouteNames.groomingAdvisor,
          RouteNames.beardAdvisor,
        ]);

        router.pop();
        await tester.pumpAndSettle();
        expect(
          find.text('Here is your personalized grooming plan.'),
          findsOneWidget,
        );
      },
    );

    testWidgets(
      '7. Appearance Assessment pushes Profile and back returns to Stylist without losing journey',
      (WidgetTester tester) async {
        tester.view.physicalSize = const Size(390, 844);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        final visitedProfileExtras = <Object?>[];

        final router = GoRouter(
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
                    ),
                  ],
                ),
                StatefulShellBranch(
                  routes: [
                    GoRoute(
                      path: '/profile',
                      name: RouteNames.profile,
                      builder: (context, state) {
                        visitedProfileExtras.add(state.extra);
                        return Scaffold(
                          appBar: AppBar(title: const Text('Profile')),
                          body: const Center(
                            child: Text('Profile Destination'),
                          ),
                        );
                      },
                    ),
                  ],
                ),
              ],
            ),
          ],
        );

        await tester.pumpWidget(FansivibeApp(router: router));
        await tester.pumpAndSettle();

        await tester.ensureVisible(find.text('Appearance Assessment'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Appearance Assessment'));
        await tester.pumpAndSettle();

        expect(find.text('Profile Destination'), findsOneWidget);
        expect(visitedProfileExtras, [null]);
        expect(router.canPop(), isTrue);

        router.pop();
        await tester.pumpAndSettle();

        expect(find.text('Appearance Assessment'), findsOneWidget);
      },
    );

    testWidgets(
      '8. Rapid double-tap on Assistant card does not stack duplicate routes and guest guard stays intact',
      (WidgetTester tester) async {
        LocalStorage.savedLocally = true;
        int advisorBuildCount = 0;

        final mockClient = MockClient((request) async {
          return http.Response(
            jsonEncode({
              'intent': 'events',
              'text': 'Check your upcoming events or try reasoning.',
              'cards': [
                {
                  'title': 'View Events',
                  'subtitle': 'Upcoming occasions',
                  'action': 'open_events',
                },
                {
                  'title': 'Why This Works',
                  'subtitle': 'Style reasoning',
                  'action': 'open_reasoning',
                },
              ],
              'clarifications': <dynamic>[],
            }),
            200,
            headers: {'content-type': 'application/json; charset=UTF-8'},
          );
        });

        final service = AssistantService(
          client: AssistantClient(client: mockClient),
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
              path: '/stylist/events',
              name: RouteNames.events,
              builder: (context, state) {
                advisorBuildCount++;
                return const Scaffold(body: Text('Events Screen'));
              },
            ),
            GoRoute(
              path: '/reasoning',
              name: RouteNames.fashionReasoning,
              builder: (context, state) =>
                  const Scaffold(body: Text('Reasoning Screen')),
            ),
            GoRoute(
              path: '/sign-in',
              name: RouteNames.signIn,
              builder: (context, state) =>
                  const Scaffold(body: Text('Sign In Screen')),
            ),
          ],
        );

        await tester.pumpWidget(FansivibeApp(router: router));
        await tester.pumpAndSettle();

        await tester.enterText(find.byType(TextField), 'events');
        await tester.tap(find.byIcon(Icons.send_rounded));
        await tester.pumpAndSettle();

        // Rapid double-tap on View Events should only push once
        await tester.ensureVisible(find.text('View Events'));
        await tester.tap(find.text('Open').at(0));
        await tester.tap(find.text('Open').at(0));
        await tester.pumpAndSettle();

        expect(find.text('Events Screen'), findsOneWidget);
        expect(advisorBuildCount, 1);

        router.pop();
        await tester.pumpAndSettle();
        expect(find.byType(AssistantScreen), findsOneWidget);

        // Guest guard on fashionReasoning remains intact
        await tester.ensureVisible(find.text('Why This Works'));
        await tester.tap(find.text('Open').at(1));
        await tester.pumpAndSettle();
        expect(find.text('Reasoning Screen'), findsNothing);
        expect(find.text('Sign in to use Fashion Reasoning.'), findsOneWidget);
      },
    );
  });
}
