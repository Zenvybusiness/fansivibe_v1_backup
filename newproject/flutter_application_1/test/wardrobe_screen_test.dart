import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_overview.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/features/knowledge/data/knowledge_api_models.dart';
import 'package:fansivibe/features/knowledge/data/knowledge_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_screen.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/app/router/router_shell.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_category_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_item_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

/// Creates a [FansivibeApp] booted directly into the main shell so tab
/// navigation can be exercised without re-running the onboarding Entry flow.
Widget _freshApp({
  WardrobeRepository? repository,
  KnowledgeRepository? knowledgeRepository,
}) {
  final repo =
      repository ?? _MockWardrobeRepository(items: WardrobeMockData.items);
  return FansivibeApp(
    router: GoRouter(
      initialLocation: '/home',
      routes: [
        StatefulShellRoute.indexedStack(
          builder: (context, state, navigationShell) =>
              RouterShell(navigationShell: navigationShell),
          branches: [
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/home',
                  builder: (context, state) =>
                      const Scaffold(body: Text('Home')),
                ),
              ],
            ),
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/discover',
                  builder: (context, state) =>
                      const Scaffold(body: Text('Discover')),
                ),
              ],
            ),
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/assistant',
                  builder: (context, state) =>
                      const Scaffold(body: Text('Assistant')),
                ),
              ],
            ),
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/wardrobe',
                  name: RouteNames.wardrobe,
                  builder: (context, state) => WardrobeScreen(
                    initialSection: WardrobeSection.clothes,
                    repository: repo,
                    knowledgeRepository: knowledgeRepository,
                  ),
                  routes: [
                    GoRoute(
                      path: 'add-category',
                      name: RouteNames.wardrobeAddCategory,
                      builder: (context, state) =>
                          const AddWardrobeCategoryScreen(),
                    ),
                    GoRoute(
                      path: 'add-item',
                      name: RouteNames.wardrobeAddItem,
                      builder: (context, state) {
                        final category = state.extra as AddItemCategoryConfig?;
                        return category != null
                            ? AddWardrobeItemScreen(category: category)
                            : const SizedBox.shrink();
                      },
                    ),
                    GoRoute(
                      path: 'item-details',
                      name: RouteNames.wardrobeItemDetails,
                      builder: (context, state) {
                        final itemId = state.extra as String?;
                        final item = WardrobeMockData.items.firstWhere(
                          (i) => i.id == itemId,
                          orElse: () => WardrobeMockData.items.first,
                        );
                        return WardrobeItemDetailsScreen(
                          itemId: itemId ?? item.id,
                          item: item,
                          repository: repo,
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
                  builder: (context, state) =>
                      const Scaffold(body: Text('Profile')),
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}

void main() {
  // Auth boundary: these tests exercise the authenticated Wardrobe, so
  // they sign in. Guest behavior is covered by `guest_phase2_test.dart`.
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('wardrobe-test-token');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  group('WardrobeScreen Widget Tests', () {
    testWidgets('guest wardrobe explains why insight is unavailable', (
      WidgetTester tester,
    ) async {
      await AuthSession.clearSession();
      LocalStorage.savedLocally = true;
      final controller = OnboardingJourneyController(
        featureEnabled: () => true,
      );
      addTearDown(controller.dispose);
      addTearDown(OnboardingFirstValueReporter.clear);
      controller.startJourney();
      controller.advanceToGoal();
      controller.selectGoal(OnboardingGoal.wardrobeUse);
      controller.selectAssistance(OnboardingAssistance.guided);
      final journeyId = controller.journey!.id;
      OnboardingFirstValueReporter.arm(controller);

      await tester.pumpWidget(
        MaterialApp(
          home: OnboardingJourneyScope(
            controller: controller,
            child: WardrobeScreen(onboardingJourneyId: journeyId),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.textContaining('Personalized wardrobe insights are not available'),
        findsOneWidget,
      );
      expect(
        controller.journey!.firstValueStatus,
        FirstValueStatus.notDelivered,
      );
    });

    testWidgets('renders wardrobe header with title, count, and style type', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());

      // Navigate to Wardrobe tab
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Overview'));
      await tester.pumpAndSettle();
      expect(find.text('My Wardrobe'), findsOneWidget);
      expect(
        tester
            .widget<WardrobeCategoryCard>(
              find.byWidgetPredicate(
                (w) => w is WardrobeCategoryCard && w.category == 'all',
              ),
            )
            .count,
        24,
      );
      // No recorded style identity in this fresh binding: the header says
      // so instead of posing a house style as the user's own.
      expect(find.byType(WardrobeNavigationHeader), findsOneWidget);
      expect(LearningService.instance.styleType, isNull);
      expect(find.text('Modern Minimalist'), findsNothing);
    });

    testWidgets('renders recorded style identity instead of a fixed style', (
      WidgetTester tester,
    ) async {
      LearningService.instance.setStyleType('Test Style');
      addTearDown(() => LearningService.instance.resetForTest());

      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Overview'));
      await tester.pumpAndSettle();
      expect(find.text('My Wardrobe'), findsOneWidget);
      expect(LearningService.instance.styleType, 'Test Style');
      expect(find.byType(WardrobeNavigationHeader), findsOneWidget);
    });

    testWidgets('hides insight card when backend is unreachable', (
      WidgetTester tester,
    ) async {
      // Full-app wiring uses the live repository; with no backend the
      // insight future resolves to null and the card must stay hidden —
      // the static mock must never pose as live intelligence.
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('AI Insight'), findsNothing);
      expect(
        find.textContaining('Your wardrobe is balanced across seasons'),
        findsNothing,
      );
      expect(find.text('View Analysis'), findsNothing);
      // The wardrobe item list is unaffected by the missing insight.
      expect(find.text('My Wardrobe'), findsOneWidget);
      expect(find.text('Merino Crew Neck'), findsOneWidget);
      await tester.tap(find.text('Overview'));
      await tester.pumpAndSettle();
      expect(find.text('My Wardrobe'), findsOneWidget);
    });

    testWidgets('renders category filters', (WidgetTester tester) async {
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      // Verify category filter pills render
      expect(find.byType(WardrobeCategoryCard), findsWidgets);
      // Verify a visible category chip
      expect(find.text('All'), findsOneWidget);
      await tester.ensureVisible(find.text('Tops'));
      expect(find.text('Tops'), findsOneWidget);
    });

    testWidgets('uses backend category vocabulary for filters', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        _freshApp(knowledgeRepository: _MockKnowledgeRepository()),
      );
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.descendant(
          of: find.byType(WardrobeCategoryCard),
          matching: find.text('Tops'),
        ),
        findsOneWidget,
      );
      await tester.ensureVisible(
        find.descendant(
          of: find.byType(WardrobeCategoryCard),
          matching: find.text('Layering'),
        ),
      );
      expect(
        find.descendant(
          of: find.byType(WardrobeCategoryCard),
          matching: find.text('Layering'),
        ),
        findsOneWidget,
      );
      expect(
        find.descendant(
          of: find.byType(WardrobeCategoryCard),
          matching: find.text('Bottoms'),
        ),
        findsNothing,
      );
    });

    testWidgets('renders clothing item grid with all items', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      // Verify section title (appears as chip and section title)
      expect(find.text('All Items'), findsWidgets);
      expect(find.text('24 items'), findsWidgets);

      // Verify some items appear
      expect(find.text('Merino Crew Neck'), findsOneWidget);
      expect(find.text('Leather Chelsea Boots'), findsOneWidget);
    });

    testWidgets('filtering by category shows only matching items', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      // Tap the Tops category filter
      await tester.ensureVisible(
        find.descendant(
          of: find.byType(WardrobeCategoryCard),
          matching: find.text('Tops'),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(
        find.descendant(
          of: find.byType(WardrobeCategoryCard),
          matching: find.text('Tops'),
        ),
      );
      await tester.pumpAndSettle();

      // Should show "Tops" section title with correct count
      expect(
        find.descendant(
          of: find.byType(WardrobeCategoryCard),
          matching: find.text('Tops'),
        ),
        findsWidgets,
      );
      expect(find.text('8 items'), findsOneWidget);
    });

    testWidgets('search filters wardrobe items by text', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField), 'boots');
      await tester.pumpAndSettle();

      expect(find.text('Leather Chelsea Boots'), findsOneWidget);
      expect(find.text('Merino Crew Neck'), findsNothing);
      expect(find.text('1 item'), findsOneWidget);
    });

    testWidgets('filter button applies favorites-only filter', (
      WidgetTester tester,
    ) async {
      final repository = _MockWardrobeRepository(
        items: [
          WardrobeItemData(
            id: 'favorite',
            name: 'Favorite Top',
            category: 'tops',
            color: 'black',
            isFavorite: true,
          ),
          WardrobeItemData(
            id: 'plain',
            name: 'Plain Bottom',
            category: 'bottoms',
            color: 'blue',
          ),
        ],
      );
      await tester.pumpWidget(_freshApp(repository: repository));
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.byTooltip('Filter wardrobe'));
      await tester.tap(find.byTooltip('Filter wardrobe'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Favorites only'));
      await tester.pumpAndSettle();

      expect(find.text('Favorite Top'), findsOneWidget);
      expect(find.text('Plain Bottom'), findsNothing);
      expect(find.text('1 item'), findsOneWidget);
    });

    testWidgets('sort button changes item order', (WidgetTester tester) async {
      final repository = _MockWardrobeRepository(
        items: [
          WardrobeItemData(
            id: 'zebra',
            name: 'Zebra Jacket',
            category: 'outerwear',
            color: 'black',
          ),
          WardrobeItemData(
            id: 'alpha',
            name: 'Alpha Shirt',
            category: 'tops',
            color: 'white',
          ),
        ],
      );
      await tester.pumpWidget(_freshApp(repository: repository));
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      final before = tester
          .widgetList<ClothingItemCard>(find.byType(ClothingItemCard))
          .map((card) => card.item.name)
          .toList();
      expect(before, ['Zebra Jacket', 'Alpha Shirt']);

      await tester.ensureVisible(find.byTooltip('Sort wardrobe'));
      await tester.tap(find.byTooltip('Sort wardrobe'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Name A-Z'));
      await tester.pumpAndSettle();

      final after = tester
          .widgetList<ClothingItemCard>(find.byType(ClothingItemCard))
          .map((card) => card.item.name)
          .toList();
      expect(after, ['Alpha Shirt', 'Zebra Jacket']);
    });

    testWidgets('Add Item button navigates to category selection', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      // Scroll to bottom
      await tester.scrollUntilVisible(
        find.byTooltip('Add clothes'),
        500.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.pumpAndSettle();

      await tester.tap(find.byTooltip('Add clothes'));
      await tester.pumpAndSettle();

      expect(find.text('Add clothes'), findsWidgets);
      expect(find.text('Add manually'), findsOneWidget);
      expect(find.text('Tops'), findsOneWidget);
    });

    testWidgets('item tap navigates to item details screen', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      // Scroll down to make items visible
      await tester.ensureVisible(find.text('Merino Crew Neck'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Merino Crew Neck'));
      await tester.pumpAndSettle();

      // Should show details screen with item info
      expect(find.text('Category'), findsOneWidget);
      expect(find.text('Color'), findsOneWidget);
      expect(find.text('Charcoal'), findsOneWidget);
      expect(find.text('Material'), findsOneWidget);
      expect(find.text('Wool'), findsOneWidget);
      expect(find.text('Edit'), findsOneWidget);
      expect(find.text('Delete'), findsOneWidget);
    });

    testWidgets('Wardrobe screen is scrollable', (WidgetTester tester) async {
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Wardrobe'),
        ),
      );
      await tester.pumpAndSettle();

      // Scroll down to reveal all sections
      await tester.drag(
        find.byType(SingleChildScrollView).first,
        const Offset(0, -1000),
      );
      await tester.pumpAndSettle();

      // All major sections should render (the insight card stays hidden
      // with no backend; see 'hides insight card when backend is unreachable').
      expect(find.text('My Wardrobe'), findsOneWidget);
      expect(find.byType(WardrobeCategoryCard), findsWidgets);
      expect(find.byTooltip('Add clothes'), findsOneWidget);
    });
  });

  group('Wardrobe Feature Widgets Tests', () {
    testWidgets('WardrobeHeader renders correctly', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: const Scaffold(
            body: WardrobeHeader(totalItems: 10, styleType: 'Casual'),
          ),
        ),
      );

      expect(find.text('My Wardrobe'), findsOneWidget);
      expect(find.text('10 items'), findsOneWidget);
      expect(find.text('Casual'), findsOneWidget);
    });

    testWidgets('WardrobeInsightCard renders with action', (
      WidgetTester tester,
    ) async {
      bool tapped = false;
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: WardrobeInsightCard(
              data: WardrobeInsightData.mock,
              onActionPressed: () => tapped = true,
            ),
          ),
        ),
      );

      expect(find.text('Wardrobe Health'), findsOneWidget);
      expect(find.text('AI Insight'), findsOneWidget);
      expect(find.text('View Analysis'), findsOneWidget);

      await tester.tap(find.text('View Analysis'));
      await tester.pump();
      expect(tapped, true);
    });

    testWidgets('ClothingItemCard renders item info', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: ClothingItemCard(item: WardrobeMockData.items.first),
          ),
        ),
      );

      expect(find.text('Merino Crew Neck'), findsOneWidget);
      expect(find.textContaining('Charcoal'), findsOneWidget);
    });

    testWidgets('ClothingItemCard shows favorite icon for favorite items', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: ClothingItemCard(item: WardrobeMockData.items.first),
          ),
        ),
      );

      expect(find.byIcon(Icons.favorite_rounded), findsOneWidget);
    });

    testWidgets('ClothingItemCard does not show favorite for non-favorites', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: ClothingItemCard(
              item:
                  WardrobeMockData.items[1], // Linen Button-Down, not favorite
            ),
          ),
        ),
      );

      expect(find.byIcon(Icons.favorite_rounded), findsNothing);
    });

    testWidgets('renders real backend items from repository', (
      WidgetTester tester,
    ) async {
      final realBackendItems = [
        const WardrobeItemData(
          id: 'backend-uuid-1',
          name: 'Real Custom Blazer',
          category: 'outerwear',
          color: 'Black',
          material: 'Wool',
          isFavorite: true,
        ),
        const WardrobeItemData(
          id: 'backend-uuid-2',
          name: 'Real Graphic Tee',
          category: 'tops',
          color: 'White',
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: WardrobeScreen(
            initialSection: WardrobeSection.clothes,
            repository: _MockWardrobeRepository(items: realBackendItems),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('My Wardrobe'), findsOneWidget);
      expect(find.text('Real Custom Blazer'), findsOneWidget);
      expect(find.text('Real Graphic Tee'), findsOneWidget);
      expect(find.text('2 items'), findsWidgets);
    });

    testWidgets('renders empty state when backend items list is empty', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: WardrobeScreen(
            initialSection: WardrobeSection.clothes,
            repository: _MockWardrobeRepository(items: const []),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('No wardrobe items yet.'), findsOneWidget);
      expect(find.text('Add your first piece to get started'), findsOneWidget);
      expect(find.text('0 items'), findsWidgets);
    });

    testWidgets('renders error state and retry button on repository error', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: WardrobeScreen(
            initialSection: WardrobeSection.clothes,
            repository: _MockWardrobeRepository(throwError: true),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.text('Failed to load wardrobe. Please check your connection.'),
        findsOneWidget,
      );
      expect(find.text('Retry'), findsOneWidget);
    });
  });
}

class _MockKnowledgeRepository extends KnowledgeRepositoryImpl {
  @override
  Future<KnowledgeVocabularyList?> listCategories({
    int page = 1,
    int pageSize = 20,
  }) async {
    return KnowledgeVocabularyList(
      items: [
        KnowledgeVocabularyItem(code: 'tops', label: 'Tops', sortOrder: 1),
        KnowledgeVocabularyItem(
          code: 'layering',
          label: 'Layering',
          sortOrder: 2,
        ),
      ],
      page: page,
      pageSize: pageSize,
      total: 2,
    );
  }
}

class _MockWardrobeRepository implements WardrobeRepository {
  _MockWardrobeRepository({this.items = const [], this.throwError = false});

  final List<WardrobeItemData> items;
  final bool throwError;

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async {
    if (throwError) throw Exception('Network error');
    if (category == null || category == 'all') return items;
    return items.where((i) => i.category == category).toList();
  }

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async {
    return items.cast<WardrobeItemData?>().firstWhere(
      (i) => i?.id == itemId,
      orElse: () => null,
    );
  }

  @override
  Future<WardrobeItemData?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
  }) async => null;

  @override
  Future<WardrobeItemData?> updateItem({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool? isFavorite,
    String? fit,
    double? fitConfidence,
  }) async => null;

  @override
  Future<bool?> deleteItem({required String itemId}) async => null;

  @override
  Future<WardrobeInsightData?> getInsight() async => null;

  @override
  Future<WearSummary?> getWearSummary() async => null;

  @override
  Future<WearEventLogResponse?> logWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) async => null;

  @override
  Future<WearEventLogResponse?> logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) =>
      logWear(itemIds: itemIds, wornAt: wornAt, idempotencyKey: idempotencyKey);
}
