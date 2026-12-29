import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_widgets.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';

LookSummary summary({
  String id = 'textured_quiff',
  String title = 'Textured Quiff',
  int matchScore = 94,
}) {
  return LookSummary(
    id: id,
    title: title,
    description: 'A modern take on the classic quiff.',
    matchScore: matchScore,
    reasons: const ['Volume on top suits oval faces'],
  );
}

LookDetail detail({String id = 'textured_quiff'}) {
  return LookDetail(
    id: id,
    title: 'Textured Quiff',
    description: 'A modern take on the classic quiff.',
    matchScore: 94,
    reasons: const ['Volume on top suits oval faces'],
    stylingTips: 'Apply mousse to damp hair.',
    maintenance: 'Medium. Trim every 4-5 weeks',
    bestFor: 'Oval, Heart, and Rectangle face shapes',
  );
}

LookFeedPage page({
  List<LookSummary>? items,
  String? nextCursor,
  bool hasMore = false,
}) {
  return LookFeedPage(
    items:
        items ??
        [
          summary(),
          summary(
            id: 'classic_pompadour',
            title: 'Classic Pompadour',
            matchScore: 87,
          ),
        ],
    nextCursor: nextCursor,
    hasMore: hasMore,
  );
}

/// Scriptable fake: queued feed results, full call accounting, no network.
class ScriptedDiscoverRepository implements DiscoverRepository {
  ScriptedDiscoverRepository();

  final List<DiscoverFeedResult> feedQueue = [];
  DiscoverFeedResult feedFallback = const DiscoverFeedResult.failure(
    DiscoverFailure.networkError,
  );
  final List<Map<String, Object?>> feedRequests = [];

  Future<LookDetailResult> Function(String lookId)? detailHandler;
  final List<String> detailRequests = [];

  @override
  Future<DiscoverFeedResult> getLookFeed({
    String? occasion,
    String? style,
    String? fit,
    String? cursor,
    int? limit,
  }) async {
    feedRequests.add({
      'occasion': occasion,
      'style': style,
      'fit': fit,
      'cursor': cursor,
      'limit': limit,
    });
    if (feedQueue.isNotEmpty) return feedQueue.removeAt(0);
    return feedFallback;
  }

  @override
  Future<LookDetailResult> getLookDetail({required String lookId}) {
    detailRequests.add(lookId);
    return detailHandler!(lookId);
  }

  final List<ForYouFeedResult> forYouQueue = [];
  ForYouFeedResult forYouFallback = const ForYouFeedResult.failure(
    DiscoverFailure.networkError,
  );
  final List<Map<String, Object?>> forYouRequests = [];

  @override
  Future<ForYouFeedResult> getForYouFeed({String? cursor, int? limit}) async {
    forYouRequests.add({'cursor': cursor, 'limit': limit});
    if (forYouQueue.isNotEmpty) return forYouQueue.removeAt(0);
    return forYouFallback;
  }

  ForYouDiscoveryResult forYouRecommendationsFallback =
      const ForYouDiscoveryResult.failure(DiscoverFailure.networkError);
  final List<ForYouDiscoveryResult> forYouRecommendationsQueue = [];
  final List<Map<String, Object?>> forYouRecommendationsRequests = [];

  @override
  Future<ForYouDiscoveryResult> getForYouRecommendations({
    int page = 1,
    int pageSize = 20,
    String? q,
    List<String>? categories,
    List<String>? excludeCategories,
    List<String>? brands,
    List<String>? excludeBrands,
    double? minPrice,
    double? maxPrice,
    String? currency,
    List<String>? colors,
    List<String>? materials,
    List<String>? fits,
    List<String>? silhouettes,
    bool? inStockOnly,
    bool includeSynthetic = true,
    bool isGuest = false,
  }) async {
    forYouRecommendationsRequests.add({
      'page': page,
      'pageSize': pageSize,
      'q': q,
      'categories': categories,
      'isGuest': isGuest,
    });
    if (forYouRecommendationsQueue.isNotEmpty) {
      return forYouRecommendationsQueue.removeAt(0);
    }
    return forYouRecommendationsFallback;
  }

  CompleteLooksDiscoveryResult completeLooksFallback =
      const CompleteLooksDiscoveryResult.failure(DiscoverFailure.networkError);
  final List<CompleteLooksDiscoveryResult> completeLooksQueue = [];
  final List<Map<String, Object?>> completeLooksRequests = [];

  @override
  Future<CompleteLooksDiscoveryResult> getCompleteLooks({
    int limit = 10,
    double? maxBudget,
    String? targetOccasion,
    String? targetAesthetic,
    String? anchorProductId,
    String? anchorWardrobeItemId,
    bool allowWardrobe = true,
    bool includeSynthetic = true,
  }) async {
    completeLooksRequests.add({
      'limit': limit,
      'maxBudget': maxBudget,
      'targetOccasion': targetOccasion,
      'targetAesthetic': targetAesthetic,
    });
    if (completeLooksQueue.isNotEmpty) {
      return completeLooksQueue.removeAt(0);
    }
    return completeLooksFallback;
  }

  DiscoveryTrendingResult trendingFallback =
      const DiscoveryTrendingResult.failure(DiscoverFailure.networkError);
  final List<DiscoveryTrendingResult> trendingQueue = [];
  final List<Map<String, Object?>> trendingRequests = [];

  @override
  Future<DiscoveryTrendingResult> getTrending({
    DateTime? windowStart,
    DateTime? windowEnd,
    int limit = 20,
    String? category,
  }) async {
    trendingRequests.add({
      'limit': limit,
      'category': category,
      'windowStart': windowStart,
      'windowEnd': windowEnd,
    });
    if (trendingQueue.isNotEmpty) {
      return trendingQueue.removeAt(0);
    }
    return trendingFallback;
  }

  final List<List<DiscoveryEventItem>> recordedEvents = [];
  DiscoveryEventsResult recordEventsFallback =
      const DiscoveryEventsResult.success(
        DiscoveryEventsBatchResponse(acceptedCount: 1, events: []),
      );

  @override
  Future<DiscoveryEventsResult> recordEvents(
    List<DiscoveryEventItem> events, {
    String? guestSessionId,
  }) async {
    recordedEvents.add(events);
    return recordEventsFallback;
  }

  @override
  Future<ProductOffersResult> getProductOffers(String productId) async {
    return ProductOffersResult.success(
      ProductOffersResponse(
        productId: productId,
        title: 'Scripted Product',
        isSyntheticFixture: false,
        offersCount: 0,
        offers: const [],
      ),
    );
  }

  @override
  Uri getOfferRedirectUri({
    required String offerId,
    String? guestSessionId,
    String surface = 'product_offers',
    int? position,
  }) {
    return Uri.parse(
      'http://localhost:8000/v1/discovery/offers/$offerId/redirect',
    );
  }
}

Widget discoverHarness(ScriptedDiscoverRepository repo) {
  return MaterialApp(home: DiscoverScreen(repository: repo));
}

Widget detailsHarness(
  ScriptedDiscoverRepository repo, {
  String id = 'textured_quiff',
}) {
  return MaterialApp(
    home: LookDetailsScreen(lookId: id, repository: repo),
  );
}

void main() {
  group('DiscoverScreen backend states', () {
    testWidgets(
      'relevant Explore categories render only matching catalogue entries',
      (WidgetTester tester) async {
        final cases = [
          (OnboardingGoal.hairGrooming, Category.hair, 'hairstyle'),
          (OnboardingGoal.hairGrooming, Category.beard, 'beard'),
          (OnboardingGoal.hairGrooming, Category.grooming, 'grooming'),
          (OnboardingGoal.dressBetter, Category.outfits, null),
          (OnboardingGoal.prepareOccasion, Category.fullLooks, null),
          (OnboardingGoal.personalStyle, Category.outfits, null),
        ];
        for (final (goal, category, hairSubgoal) in cases) {
          final authChanges = ValueNotifier<int>(0);
          final controller = OnboardingJourneyController(
            featureEnabled: () => true,
            isGuest: () => false,
            sessionToken: () => null,
            authChanges: authChanges,
          );
          controller.startJourney();
          controller.advanceToGoal();
          controller.selectGoal(goal);
          controller.selectAssistance(OnboardingAssistance.explore);
          if (hairSubgoal != null) {
            controller.updateAnswer('hair_subgoal', hairSubgoal);
          }
          OnboardingFirstValueReporter.arm(controller);

          await tester.pumpWidget(
            MaterialApp(
              home: OnboardingJourneyScope(
                controller: controller,
                child: DiscoverScreen(
                  key: ValueKey('${goal.id}-${category.name}'),
                  repository: ScriptedDiscoverRepository(),
                  initialCategoryLabel: category.label,
                  onboardingJourneyId: controller.journey!.id,
                ),
              ),
            ),
          );
          await tester.pumpAndSettle();

          expect(
            find.text('Prototype fixture'),
            findsOneWidget,
            reason: '${goal.id}-${category.name}',
          );
          final grid = tester.widget<CategoryCardGrid>(
            find.byType(CategoryCardGrid),
          );
          expect(
            grid.entries,
            isNotEmpty,
            reason: '${goal.id}-${category.name}',
          );
          expect(
            grid.entries.every((entry) => entry.category == category),
            isTrue,
            reason: '${goal.id}-${category.name}',
          );
          expect(
            controller.journey!.firstValueClassification,
            FirstValueClassification.exploration,
            reason: '${goal.id}-${category.name}',
          );
          expect(
            controller.journey!.firstValueStatus,
            FirstValueStatus.delivered,
            reason: '${goal.id}-${category.name}',
          );
          OnboardingFirstValueReporter.clear();
          controller.dispose();
          authChanges.dispose();
        }
      },
    );

    testWidgets(
      'disabled category experience does not claim onboarding value',
      (WidgetTester tester) async {
        final authChanges = ValueNotifier<int>(0);
        final controller = OnboardingJourneyController(
          featureEnabled: () => true,
          isGuest: () => false,
          sessionToken: () => null,
          authChanges: authChanges,
        );
        addTearDown(controller.dispose);
        addTearDown(authChanges.dispose);
        addTearDown(OnboardingFirstValueReporter.clear);
        controller.startJourney();
        controller.advanceToGoal();
        controller.selectGoal(OnboardingGoal.hairGrooming);
        controller.selectAssistance(OnboardingAssistance.explore);
        OnboardingFirstValueReporter.arm(controller);

        final repo = ScriptedDiscoverRepository()
          ..feedQueue.add(
            const DiscoverFeedResult.page(
              LookFeedPage(items: [], nextCursor: null, hasMore: false),
            ),
          );
        await tester.pumpWidget(
          MaterialApp(
            home: OnboardingJourneyScope(
              controller: controller,
              child: DiscoverScreen(
                repository: repo,
                initialCategoryLabel: Category.hair.label,
                onboardingJourneyId: controller.journey!.id,
                enableCategoryExperience: false,
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(
          controller.journey!.firstValueStatus,
          FirstValueStatus.notDelivered,
        );
        expect(find.byType(DiscoverCategoryScreen), findsNothing);
      },
    );

    testWidgets('shows loading then renders backend rows verbatim', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..feedQueue.add(
          DiscoverFeedResult.page(
            page(
              items: [
                summary(),
                summary(id: 'full_beard', title: 'Full Beard', matchScore: 75),
              ],
            ),
          ),
        );
      await tester.pumpWidget(discoverHarness(repo));
      expect(find.byType(CircularProgressIndicator), findsAtLeastNWidgets(1));

      await tester.pumpAndSettle();
      expect(find.text('Textured Quiff'), findsOneWidget);
      expect(find.text('Full Beard'), findsOneWidget);
      // Card sequence follows server order (never re-sorted locally).
      final cards = tester.widgetList<LookCard>(find.byType(LookCard)).toList();
      expect(cards.map((card) => card.data.id), [
        'textured_quiff',
        'full_beard',
      ]);
      expect(repo.feedRequests.single['occasion'], isNull);
    });

    testWidgets('error state with Try Again refetches', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..feedQueue.add(
          const DiscoverFeedResult.failure(DiscoverFailure.networkError),
        )
        ..feedQueue.add(DiscoverFeedResult.page(page()));
      await tester.pumpWidget(discoverHarness(repo));
      await tester.pumpAndSettle();
      expect(find.text('Looks unavailable'), findsOneWidget);

      await tester.ensureVisible(find.text('Try Again'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Try Again'));
      await tester.pumpAndSettle();
      expect(find.text('Textured Quiff'), findsOneWidget);
      expect(repo.feedRequests, hasLength(2));
    });

    testWidgets('empty page renders the truthful empty state', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..feedQueue.add(
          DiscoverFeedResult.page(page(items: [], hasMore: false)),
        );
      await tester.pumpWidget(discoverHarness(repo));
      await tester.pumpAndSettle();
      expect(find.text('No looks found'), findsOneWidget);
    });

    testWidgets('unsupported filter surfaces a truthful reset state', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..feedFallback = const DiscoverFeedResult.failure(
          DiscoverFailure.invalidInput,
        );
      await tester.pumpWidget(discoverHarness(repo));
      await tester.pumpAndSettle();
      expect(find.text('Filters not supported yet'), findsOneWidget);

      // Reset clears the (unsupported) selections and refetches unfiltered.
      repo.feedQueue.add(DiscoverFeedResult.page(page()));
      await tester.ensureVisible(find.text('Reset filters'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Reset filters'));
      await tester.pumpAndSettle();
      expect(find.text('Textured Quiff'), findsOneWidget);
      expect(repo.feedRequests.last['occasion'], isNull);
      expect(repo.feedRequests.last['style'], isNull);
      expect(repo.feedRequests.last['fit'], isNull);
    });

    testWidgets('load more appends the next cursor page', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..feedQueue.add(
          DiscoverFeedResult.page(
            page(items: [summary()], nextCursor: 'CUR-1', hasMore: true),
          ),
        )
        ..feedQueue.add(
          DiscoverFeedResult.page(
            page(
              items: [
                summary(id: 'full_beard', title: 'Full Beard', matchScore: 75),
              ],
            ),
          ),
        );
      await tester.pumpWidget(discoverHarness(repo));
      await tester.pumpAndSettle();
      expect(find.text('Load more'), findsOneWidget);

      await tester.ensureVisible(find.text('Load more'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Load more'));
      await tester.pumpAndSettle();
      expect(find.text('Textured Quiff'), findsOneWidget);
      expect(find.text('Full Beard'), findsOneWidget);
      expect(repo.feedRequests[1]['cursor'], 'CUR-1');
      expect(find.text('Load more'), findsNothing);
    });

    testWidgets('search narrows loaded rows without new requests', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..feedQueue.add(
          DiscoverFeedResult.page(
            page(
              items: [
                summary(),
                summary(id: 'full_beard', title: 'Full Beard', matchScore: 75),
              ],
            ),
          ),
        );
      await tester.pumpWidget(discoverHarness(repo));
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField).first, 'beard');
      await tester.pumpAndSettle();
      expect(find.text('Full Beard'), findsOneWidget);
      expect(find.text('Textured Quiff'), findsNothing);
      expect(repo.feedRequests, hasLength(1));
    });

    testWidgets('no mock content is rendered', (WidgetTester tester) async {
      final repo = ScriptedDiscoverRepository()
        ..feedQueue.add(DiscoverFeedResult.page(page()));
      await tester.pumpWidget(discoverHarness(repo));
      await tester.pumpAndSettle();
      expect(find.text('Modern Minimalist'), findsNothing);
      expect(find.text('Trending'), findsOneWidget);
      // The For You tab is real UI backed by GET /v1/looks/for-you
      // (M12 P1) — not the dead forYouMock list: the tab exists while
      // mock titles do not.
      expect(find.text('For You'), findsOneWidget);
    });

    testWidgets('tapping a card routes with the backend code', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..feedQueue.add(DiscoverFeedResult.page(page(items: [summary()])));
      Object? pushedExtra;
      final router = GoRouter(
        initialLocation: '/',
        routes: [
          GoRoute(
            path: '/',
            builder: (_, _) => DiscoverScreen(repository: repo),
          ),
          GoRoute(
            path: '/details',
            // Same name the production router registers for look details.
            name: 'look-details',
            builder: (_, state) {
              pushedExtra = state.extra;
              return const Scaffold(body: Text('details stub'));
            },
          ),
        ],
      );
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.byType(LookCard));
      await tester.pumpAndSettle();
      await tester.tap(find.byType(LookCard));
      await tester.pumpAndSettle();
      // The backend catalog code travels verbatim — never a local id.
      expect(pushedExtra, 'textured_quiff');
      expect(find.text('details stub'), findsOneWidget);
    });
  });

  group('LookDetailsScreen backend states', () {
    testWidgets('renders the backend detail verbatim', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..detailHandler = (_) async => LookDetailResult.available(detail());
      await tester.pumpWidget(detailsHarness(repo));
      expect(find.byType(CircularProgressIndicator), findsAtLeastNWidgets(1));

      await tester.pumpAndSettle();
      expect(find.text('Textured Quiff'), findsWidgets);
      expect(find.text('A modern take on the classic quiff.'), findsOneWidget);
      expect(find.text('Volume on top suits oval faces'), findsOneWidget);
      expect(find.text('Apply mousse to damp hair.'), findsOneWidget);
      expect(find.text('Medium. Trim every 4-5 weeks'), findsOneWidget);
      expect(
        find.text('Oval, Heart, and Rectangle face shapes'),
        findsOneWidget,
      );
      expect(repo.detailRequests, ['textured_quiff']);
    });

    testWidgets('unknown code renders the truthful gone state', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..detailHandler = (_) async => const LookDetailResult.notFound();
      await tester.pumpWidget(detailsHarness(repo, id: 'fy_1'));
      await tester.pumpAndSettle();
      expect(find.text('Look not available'), findsOneWidget);
      expect(repo.detailRequests, ['fy_1']);
    });

    testWidgets('failure keeps retry with the same code', (
      WidgetTester tester,
    ) async {
      var calls = 0;
      final repo = ScriptedDiscoverRepository()
        ..detailHandler = (_) async {
          calls += 1;
          if (calls == 1) {
            return const LookDetailResult.failure(DiscoverFailure.networkError);
          }
          return LookDetailResult.available(detail());
        };
      await tester.pumpWidget(detailsHarness(repo));
      await tester.pumpAndSettle();
      expect(find.text('Look unavailable'), findsOneWidget);

      await tester.tap(find.text('Try Again'));
      await tester.pumpAndSettle();
      expect(find.text('Textured Quiff'), findsWidgets);
      expect(repo.detailRequests, ['textured_quiff', 'textured_quiff']);
    });

    testWidgets('no fake save and no sourceless sections', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..detailHandler = (_) async => LookDetailResult.available(detail());
      await tester.pumpWidget(detailsHarness(repo));
      await tester.pumpAndSettle();
      expect(find.text('Save Look'), findsNothing);
      expect(find.byIcon(Icons.favorite_rounded), findsNothing);
      expect(find.byIcon(Icons.favorite_border_rounded), findsNothing);
      expect(find.text('STYLE & FIT'), findsNothing);
      expect(find.text('Complete The Look'), findsNothing);
      expect(find.text('Wardrobe Alternatives'), findsNothing);
      expect(find.text('Share'), findsOneWidget);
    });

    testWidgets('recreation sends the catalog reference to Wardrobe', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedDiscoverRepository()
        ..detailHandler = (_) async => LookDetailResult.available(detail());
      Object? pushedExtra;
      final router = GoRouter(
        initialLocation: '/look-details',
        routes: [
          GoRoute(
            path: '/look-details',
            name: RouteNames.lookDetails,
            builder: (_, _) =>
                LookDetailsScreen(lookId: 'textured_quiff', repository: repo),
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
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Recreate in Wardrobe'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Recreate in Wardrobe'));
      await tester.pumpAndSettle();
      expect(find.text('Wardrobe destination'), findsOneWidget);
      expect(pushedExtra, <String, String>{
        'referenceId': 'textured_quiff',
        'referenceSource': 'discovery',
        'returnDestination': RouteNames.discover,
      });
    });
  });
}
