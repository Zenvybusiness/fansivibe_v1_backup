import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_repository.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_generation_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _Wardrobe implements WardrobeRepository {
  _Wardrobe(this.items);
  final List<WardrobeItemData> items;
  Completer<WardrobeItemData?>? pending;

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async => items;

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async {
    if (pending != null) return pending!.future;
    return items.where((item) => item.id == itemId).firstOrNull;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _Composer extends OutfitBuilderRepositoryImpl {
  Completer<OutfitCompositionResult>? pending;
  List<String>? ids;
  String? occasionSent;
  String? weatherSent;
  String? querySent;

  @override
  Future<OutfitCompositionResult> composeAnchored({
    required List<String> requiredItemIds,
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    String? seed,
    String? weatherContext,
  }) async {
    ids = requiredItemIds;
    occasionSent = occasion;
    weatherSent = weatherContext;
    querySent = query;
    return pending?.future ?? const OutfitCompositionResult.noneAvailable();
  }
}

const _one = WardrobeItemData(
  id: 'one',
  name: 'Jumpsuit',
  category: 'one_piece',
  color: 'brown',
);
const _shoe = WardrobeItemData(
  id: 'shoe',
  name: 'Boots',
  category: 'footwear',
  color: 'black',
);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUp(() async {
    SharedPreferences.setMockInitialValues({
      'fansivibe_auth_token': 'account-a',
    });
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    SecureTokenStorage.resetForTest();
    await SecureTokenStorage.init();
    await AuthSession.saveSession('account-a');
  });
  tearDown(AuthSession.resetForTest);

  test('Legacy and repeated IDs retain typed context and provenance', () {
    final context = WardrobeStylingContext.fromRouteExtra({
      'requiredItemIds': 'one, shoe,one',
      'preferredItemId': 'one',
      'occasion': 'wedding',
      'eventId': 'event',
      'eventTitle': 'Wedding',
      'weatherContext': 'rain',
      'stylingGoal': 'Layer lightly',
      'referenceId': 'saved-id',
      'referenceSource': 'saved',
      'returnDestination': 'wardrobe',
    });
    expect(context.requiredItemIds, ['one', 'shoe']);
    final request = OutfitGenerateRequest.fromJson({
      'occasion': 'wedding',
      'mood': 'classic',
      'fit': 'regular',
      'colorPalette': 'neutral',
      'stylingContext': context.toRouteExtra(),
    });
    final restored = OutfitGenerateRequest.fromJson(request.toJson());
    expect(restored.stylingContext.toRouteExtra(), context.toRouteExtra());
    expect(
      WardrobeStylingContext.fromRouteExtra({
        'preferredItemId': 'one',
      }).requiredItemIds,
      ['one'],
    );
  });

  testWidgets(
    'Wardrobe handoff preserves context and all anchors into generation',
    (tester) async {
      Map<String, String>? received;
      final router = GoRouter(
        initialLocation: '/build',
        routes: [
          GoRoute(
            path: '/build',
            builder: (_, _) => BuildOutfitScreen(
              initialOccasion: 'wedding',
              stylingContext: const WardrobeStylingContext(
                requiredItemIds: ['one', 'shoe', 'one'],
                occasion: 'wedding',
                eventId: 'event',
                eventTitle: 'Wedding',
                weatherContext: 'rain',
                stylingGoal: 'Layer lightly',
                referenceId: 'look-id',
                referenceSource: 'discovery',
                returnDestination: RouteNames.wardrobe,
              ),
              wardrobeRepository: _Wardrobe([_one, _shoe]),
            ),
          ),
          GoRoute(
            path: '/generation',
            name: RouteNames.outfitGeneration,
            builder: (_, state) {
              received = state.extra as Map<String, String>;
              return const Text('Generation');
            },
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();
      final input = find.byKey(const Key('input_outfit_natural_language'));
      await tester.ensureVisible(input);
      await tester.enterText(input, 'For the ceremony');
      tester.testTextInput.hide();
      await tester.pumpAndSettle();
      final button = find.byKey(const Key('btn_find_outfits'));
      await tester.ensureVisible(button);
      await tester.pumpAndSettle();
      expect(tester.widget<FilledButton>(button).onPressed, isNotNull);
      await tester.tap(button);
      await tester.pumpAndSettle();
      expect(received?['requiredItemIds'], 'one,shoe');
      expect(received?['occasion'], 'wedding');
      expect(received?['weatherContext'], 'rain');
      expect(received?['eventId'], 'event');
      expect(received?['referenceSource'], 'discovery');
      expect(received?['referenceId'], 'look-id');
      expect(received?['returnDestination'], RouteNames.wardrobe);
      expect(received?['query'], contains('Layer lightly'));
    },
  );

  testWidgets('One-piece and footwear anchors reach composition with context', (
    tester,
  ) async {
    final composer = _Composer();
    await tester.pumpWidget(
      MaterialApp(
        home: OutfitGenerationScreen(
          occasion: 'wedding',
          mood: 'classic',
          fit: 'regular',
          colorPalette: 'neutral',
          query: 'Layer lightly',
          weatherContext: 'rain',
          stylingContext: const WardrobeStylingContext(
            requiredItemIds: ['one', 'shoe', 'one'],
          ),
          wardrobeRepository: _Wardrobe([_one, _shoe]),
          outfitRepository: composer,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(composer.ids, ['one', 'shoe']);
    expect(composer.occasionSent, 'wedding');
    expect(composer.weatherSent, 'rain');
    expect(composer.querySent, 'Layer lightly');
  });

  testWidgets('Missing or foreign IDs never reach composition', (tester) async {
    final composer = _Composer();
    await tester.pumpWidget(
      MaterialApp(
        home: OutfitGenerationScreen(
          occasion: 'casual',
          mood: 'classic',
          fit: 'regular',
          colorPalette: 'neutral',
          stylingContext: const WardrobeStylingContext(
            requiredItemIds: ['one', 'foreign'],
          ),
          wardrobeRepository: _Wardrobe([_one]),
          outfitRepository: composer,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(composer.ids, isNull);
    expect(find.textContaining('unavailable'), findsWidgets);
  });

  testWidgets('Account change during composition discards the result', (
    tester,
  ) async {
    final composer = _Composer()
      ..pending = Completer<OutfitCompositionResult>();
    await tester.pumpWidget(
      MaterialApp(
        home: OutfitGenerationScreen(
          occasion: 'casual',
          mood: 'classic',
          fit: 'regular',
          colorPalette: 'neutral',
          stylingContext: const WardrobeStylingContext(
            requiredItemIds: ['one', 'shoe'],
          ),
          wardrobeRepository: _Wardrobe([_one, _shoe]),
          outfitRepository: composer,
        ),
      ),
    );
    await tester.pump();
    expect(composer.ids, ['one', 'shoe']);
    AuthSession.authVersion.value++;
    composer.pending!.complete(const OutfitCompositionResult.noneAvailable());
    await tester.pumpAndSettle();
    expect(find.textContaining('Session changed'), findsOneWidget);
  });

  testWidgets('Regeneration retains all mandatory IDs', (tester) async {
    final composer = _Composer();
    const components = [
      OutfitComponent(
        id: 'one',
        name: 'Jumpsuit',
        category: 'one_piece',
        color: 'brown',
        reason: 'Selected',
      ),
      OutfitComponent(
        id: 'shoe',
        name: 'Boots',
        category: 'footwear',
        color: 'black',
        reason: 'Selected',
      ),
    ];
    const recommendation = OutfitRecommendation(
      title: 'Selected look',
      matchScore: null,
      components: components,
      reasons: [],
      colorHarmony: '',
      bodyFit: '',
      occasionMatch: '',
      styleScoreImpact: '',
      improvementSuggestion: '',
      selectedOccasion: 'casual',
      selectedMood: 'classic',
      selectedColorPalette: 'neutral',
      snapshot: {},
    );
    await tester.pumpWidget(
      MaterialApp(
        home: OutfitRecommendationScreen(
          recommendation: recommendation,
          outfitRepository: composer,
          request: const OutfitGenerateRequest(
            occasion: 'casual',
            mood: 'classic',
            fit: 'regular',
            colorPalette: 'neutral',
            requiredItemIds: ['one', 'shoe'],
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final more = find.byKey(const Key('btn_more_options'));
    await tester.ensureVisible(more);
    await tester.tap(more);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('btn_regenerate_outfit')));
    await tester.pumpAndSettle();
    expect(composer.ids, ['one', 'shoe']);
    expect(find.textContaining('No matching outfit available'), findsOneWidget);
  });

  testWidgets('Account changes during anchor resolution discard the result', (
    tester,
  ) async {
    final wardrobe = _Wardrobe([])..pending = Completer<WardrobeItemData?>();
    final composer = _Composer();
    await tester.pumpWidget(
      MaterialApp(
        home: OutfitGenerationScreen(
          occasion: 'casual',
          mood: 'classic',
          fit: 'regular',
          colorPalette: 'neutral',
          stylingContext: const WardrobeStylingContext(
            requiredItemIds: ['one'],
          ),
          wardrobeRepository: wardrobe,
          outfitRepository: composer,
        ),
      ),
    );
    await tester.pump();
    AuthSession.authVersion.value++;
    wardrobe.pending!.complete(_one);
    await tester.pumpAndSettle();
    expect(composer.ids, isNull);
    expect(find.textContaining('Session changed'), findsOneWidget);
  });
}
