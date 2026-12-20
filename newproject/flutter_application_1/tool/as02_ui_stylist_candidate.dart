import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/stylist/presentation/stylist_restored_candidate_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// Runnable standalone candidate for AS02-UI (Screenshot-Matched AI Stylist).
/// Run with:
/// flutter run -t tool/as02_ui_stylist_candidate.dart
void main() {
  runApp(const _As02UiStylistCandidateApp());
}

class _CandidateWardrobeRepo implements WardrobeRepository {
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

class _CandidateEventsRepo implements EventsRepository {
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

class _As02UiStylistCandidateApp extends StatelessWidget {
  const _As02UiStylistCandidateApp();

  @override
  Widget build(BuildContext context) {
    final router = GoRouter(
      initialLocation: '/stylist',
      routes: [
        GoRoute(
          path: '/stylist',
          builder: (context, state) => Scaffold(
            body: StylistRestoredCandidateScreen(
              wardrobeRepository: _CandidateWardrobeRepo(),
              eventsRepository: _CandidateEventsRepo(),
            ),
            bottomNavigationBar: NavigationBar(
              selectedIndex: 2,
              backgroundColor: FansivibeColors.surface,
              indicatorColor: FansivibeColors.primaryContainer,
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
          ),
        ),
      ],
    );

    return MaterialApp.router(
      debugShowCheckedModeBanner: false,
      title: 'AS02-UI AI Stylist Candidate',
      theme: FansivibeTheme.lightTheme,
      routerConfig: router,
    );
  }
}
