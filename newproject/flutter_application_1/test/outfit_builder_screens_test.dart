import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/outfit_builder.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_generation_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/widgets/outfit_builder_widgets.dart';

/// Creates a [FansivibeApp] booted directly into the main shell (Stylist tab)
/// to avoid re-running the onboarding Entry flow in navigation tests.
Widget _freshApp() {
  return FansivibeApp(
    router: GoRouter(initialLocation: '/stylist', routes: appRoutes),
  );
}

const String _uuid1 = '78ff3686-c950-4cd6-84c3-7e18d6634dfa';
const String _uuid2 = '4412f646-56a9-4afa-8717-b330da03b3d0';

class _OwnedAnchorWardrobe implements WardrobeRepository {
  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async =>
      itemId == _uuid1
      ? const WardrobeItemData(
          id: _uuid1,
          name: 'Blazer',
          category: 'outerwear',
          color: 'navy',
        )
      : null;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _RecordingAnchoredOutfitRepository extends OutfitBuilderRepositoryImpl {
  List<String>? requiredIds;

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
  }) {
    requiredIds = requiredItemIds;
    return Completer<OutfitCompositionResult>().future;
  }
}

const String _uuid3 = '9d8f2c1a-3b4e-4f5a-8c6d-7e8f9a0b1c2d';

Map<String, dynamic> _wire({String title = 'Office Outfit'}) => {
  'title': title,
  'matchScore': 0.87,
  'components': [
    {
      'id': _uuid1,
      'name': 'Navy Blazer',
      'category': 'outerwear',
      'color': 'navy',
      'material': 'wool',
      'reason': 'Chosen outerwear piece for your Office outfit',
    },
    {
      'id': _uuid2,
      'name': 'White Tee',
      'category': 'tops',
      'color': 'white',
      'reason': 'Chosen tops piece for your Office outfit',
    },
    {
      'id': _uuid3,
      'name': 'Dark Jeans',
      'category': 'bottoms',
      'color': 'indigo',
      'material': 'denim',
      'reason': 'Chosen bottoms piece for your Office outfit',
    },
  ],
  'reasons': [
    'Picked for a Office occasion',
    'Covers 3 categories: tops, bottoms, outerwear',
  ],
  'colorHarmony': 'warm palette across 3 pieces: navy, white, indigo.',
  'bodyFit': 'Assembled for a tailored fit across 3 pieces.',
  'occasionMatch': 'Matched for Office across 3 categories.',
  'styleScoreImpact': '87% ensemble match from 3 owned pieces.',
  'improvementSuggestion': 'Consider adding footwear to complete the coverage.',
  'selectedOccasion': 'office',
  'selectedMood': 'classic',
  'selectedColorPalette': 'warm',
};

Map<String, dynamic> _savedWire(Map<String, dynamic> snapshot) => {
  'id': 'b3e1a2c4-5d6f-47a8-b9c0-d1e2f3a4b5c6',
  'lookId': null,
  'title': 'Office Outfit',
  'sourceContext': 'outfit',
  'snapshot': snapshot,
  'sourceRunId': null,
  'createdAt': '2030-08-15T10:00:00.000Z',
};

OutfitRecommendation _rec(Map<String, dynamic> wire) =>
    OutfitRecommendation.fromJson(wire);

const OutfitGenerateRequest _request = OutfitGenerateRequest(
  occasion: 'office',
  mood: 'classic',
  fit: 'tailored',
  colorPalette: 'warm',
);

/// Scriptable fake: scripted results, full call accounting, no network.
class ScriptedOutfitRepository implements OutfitBuilderRepository {
  ScriptedOutfitRepository();

  Future<OutfitResult> Function()? genHandler;
  Future<SavedOutfit?> Function()? saveHandler;
  Future<OutfitCompositionResult> Function()? composeHandler;

  int genCalls = 0;
  int saveCalls = 0;
  final List<String?> genSeeds = [];
  final List<List<String>?> genPreferredIds = [];
  final List<String> saveTitles = [];
  final List<Map<String, dynamic>> saveSnapshots = [];
  final List<String> saveKeys = [];

  @override
  Future<OutfitCompositionResult> composeOutfits({
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    int limit = 3,
    String? seed,
    String? weatherContext,
  }) async {
    if (composeHandler != null) {
      return composeHandler!();
    }
    if (genHandler != null) {
      genCalls += 1;
      genSeeds.add(seed);
      genPreferredIds.add(preferredItemIds);
      final r = await genHandler!();
      if (r.available && r.outfit != null) {
        return OutfitCompositionResult.available(
          OutfitCompositionResponse(
            occasion: occasion ?? '',
            mood: mood ?? '',
            fit: fit ?? '',
            colorPalette: colorPalette ?? '',
            totalCandidates: 1,
            candidates: [r.outfit!.toCandidate()],
          ),
        );
      } else if (r.noneAvailable) {
        return OutfitCompositionResult.noneAvailable(
          emptyReason: r.emptyReason,
        );
      } else {
        return OutfitCompositionResult.failure(
          r.failure ?? OutfitFailure.serviceUnavailable,
        );
      }
    }
    return const OutfitCompositionResult.noneAvailable();
  }

  @override
  Future<OutfitResult> generateOutfit({
    required String occasion,
    required String mood,
    required String fit,
    required String colorPalette,
    String? seed,
    List<String>? preferredItemIds,
  }) {
    genCalls += 1;
    genSeeds.add(seed);
    genPreferredIds.add(preferredItemIds);
    return genHandler!();
  }

  @override
  Future<SavedOutfit?> saveOutfit({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) {
    saveCalls += 1;
    saveTitles.add(title);
    saveSnapshots.add(snapshot);
    saveKeys.add(idempotencyKey);
    return saveHandler!();
  }

  Future<List<OutfitCandidateItem>> Function({
    required String slot,
    List<String>? currentGarmentIds,
    int limit,
  })?
  getCandidatesHandler;

  Future<OutfitSlotSwapResponse?> Function({
    required OutfitSlotSwapRequest request,
  })?
  swapSlotHandler;

  @override
  Future<List<OutfitCandidateItem>> getCandidates({
    required String slot,
    List<String>? currentGarmentIds,
    int limit = 20,
  }) async {
    if (getCandidatesHandler != null) {
      return getCandidatesHandler!(
        slot: slot,
        currentGarmentIds: currentGarmentIds,
        limit: limit,
      );
    }
    return const [];
  }

  @override
  Future<OutfitSlotSwapResponse?> swapSlot({
    required OutfitSlotSwapRequest request,
  }) async {
    if (swapSlotHandler != null) {
      return swapSlotHandler!(request: request);
    }
    return null;
  }
}

Widget _generationWith(ScriptedOutfitRepository repo) {
  return MaterialApp(
    home: OutfitGenerationScreen(
      occasion: 'office',
      mood: 'classic',
      fit: 'tailored',
      colorPalette: 'warm',
      outfitRepository: repo,
    ),
  );
}

/// Full generation → recommendation flow through a test router using one
/// shared fake repository.
Widget _flowApp(ScriptedOutfitRepository repo) {
  return MaterialApp.router(
    routerConfig: GoRouter(
      initialLocation: '/gen',
      routes: [
        GoRoute(
          path: '/gen',
          builder: (context, state) => OutfitGenerationScreen(
            occasion: 'office',
            mood: 'classic',
            fit: 'tailored',
            colorPalette: 'warm',
            outfitRepository: repo,
          ),
          routes: [
            GoRoute(
              path: 'rec',
              name: RouteNames.outfitRecommendation,
              builder: (context, state) {
                final data = state.extra as Map<String, dynamic>;
                return OutfitRecommendationScreen(
                  recommendation: OutfitRecommendation.fromJson(
                    Map<String, dynamic>.from(data['recommendation'] as Map),
                  ),
                  request: OutfitGenerateRequest.fromJson(
                    Map<String, dynamic>.from(data['request'] as Map),
                  ),
                  outfitRepository: repo,
                );
              },
            ),
          ],
        ),
      ],
    ),
  );
}

Widget _recommendationWith(
  ScriptedOutfitRepository repo,
  OutfitRecommendation rec,
) {
  return MaterialApp(
    home: OutfitRecommendationScreen(
      recommendation: rec,
      request: _request,
      outfitRepository: repo,
    ),
  );
}

Future<void> _authenticateForSave(WidgetTester tester) async {
  await tester.runAsync(() async {
    SharedPreferences.setMockInitialValues({
      'fansivibe_auth_token': 'test-token',
    });
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    SecureTokenStorage.resetForTest();
    await SecureTokenStorage.init();
    await AuthSession.saveSession('test-token');
  });
  addTearDown(AuthSession.resetForTest);
  addTearDown(LocalStorage.resetForTest);
}

Future<void> _selectPref(
  WidgetTester tester,
  String cardKey,
  String optionId,
) async {
  final card = find.byKey(Key(cardKey));
  await tester.ensureVisible(card);
  await tester.pumpAndSettle();
  await tester.tap(card);
  await tester.pumpAndSettle();
  final option = find.byKey(Key('picker_option_$optionId'));
  await tester.ensureVisible(option);
  await tester.pumpAndSettle();
  await tester.tap(option);
  await tester.pumpAndSettle();
}

Future<void> _openMoreOptions(WidgetTester tester) async {
  final btn = find.byKey(const Key('btn_more_options'));
  await tester.ensureVisible(btn);
  await tester.pumpAndSettle();
  await tester.tap(btn);
  await tester.pumpAndSettle();
}

void main() {
  group('BuildOutfitScreen Widget Tests', () {
    testWidgets('renders app bar and header', (WidgetTester tester) async {
      await tester.pumpWidget(MaterialApp(home: const BuildOutfitScreen()));

      expect(find.text('Fansivibe'), findsOneWidget);
      expect(find.text('Build an Outfit'), findsOneWidget);
      expect(find.text('Find outfits'), findsOneWidget);
      expect(find.byIcon(Icons.arrow_back), findsOneWidget);
    });

    testWidgets('renders all four option sections', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const BuildOutfitScreen()));

      expect(find.text('Occasion'), findsOneWidget);
      expect(find.text('Mood'), findsOneWidget);
      expect(find.text('Fit'), findsOneWidget);
      expect(find.text('Colour palette'), findsOneWidget);
    });

    testWidgets('render all option chips in pickers', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const BuildOutfitScreen()));

      await tester.tap(find.byKey(const Key('pref_card_occasion')));
      await tester.pumpAndSettle();
      expect(find.text('Casual'), findsOneWidget);
      expect(find.text('Office'), findsOneWidget);
      expect(find.text('Date'), findsOneWidget);
      expect(find.text('Party'), findsOneWidget);
      expect(find.text('Travel'), findsOneWidget);
      await tester.tap(find.byKey(const Key('picker_option_casual')));
      await tester.pumpAndSettle();

      await tester.tap(find.byKey(const Key('pref_card_mood')));
      await tester.pumpAndSettle();
      expect(find.text('Minimal'), findsOneWidget);
      expect(find.text('Bold'), findsOneWidget);
      expect(find.text('Classic'), findsOneWidget);
      expect(find.text('Eclectic'), findsOneWidget);
      await tester.tap(find.byKey(const Key('picker_option_classic')));
      await tester.pumpAndSettle();

      await tester.tap(find.byKey(const Key('pref_card_fit')));
      await tester.pumpAndSettle();
      expect(find.text('Slim'), findsOneWidget);
      expect(find.text('Relaxed'), findsOneWidget);
      expect(find.text('Tailored'), findsOneWidget);
      await tester.tap(find.byKey(const Key('picker_option_tailored')));
      await tester.pumpAndSettle();

      await tester.tap(find.byKey(const Key('pref_card_color_palette')));
      await tester.pumpAndSettle();
      expect(find.text('Monochrome'), findsOneWidget);
      expect(find.text('Warm'), findsOneWidget);
      expect(find.text('Cool'), findsOneWidget);
    });

    testWidgets('build button is disabled when no selections made', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const BuildOutfitScreen()));

      final buildButton = find.byKey(const Key('btn_find_outfits'));
      expect(buildButton, findsOneWidget);
      expect(tester.widget<FilledButton>(buildButton).onPressed, isNull);
    });

    testWidgets('build button enables after all selections', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const BuildOutfitScreen()));

      await _selectPref(tester, 'pref_card_occasion', 'casual');
      await _selectPref(tester, 'pref_card_mood', 'classic');
      await _selectPref(tester, 'pref_card_fit', 'tailored');
      await _selectPref(tester, 'pref_card_color_palette', 'warm');

      final buildButton = find.byKey(const Key('btn_find_outfits'));
      expect(buildButton, findsOneWidget);
      expect(tester.widget<FilledButton>(buildButton).onPressed, isNotNull);
    });

    testWidgets('selecting an option displays selected label on card', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(MaterialApp(home: const BuildOutfitScreen()));

      await _selectPref(tester, 'pref_card_occasion', 'casual');
      expect(find.text('Casual'), findsOneWidget);
    });

    testWidgets('back button pops', (WidgetTester tester) async {
      await tester.pumpWidget(MaterialApp(home: const BuildOutfitScreen()));

      await tester.tap(find.byIcon(Icons.arrow_back));
      await tester.pumpAndSettle();
    });
  });

  group('BuildOutfitScreen Navigation', () {
    testWidgets('build button navigates to generation screen via go_router', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());
      await tester.pumpAndSettle();

      await tester.scrollUntilVisible(
        find.text('Build Outfit\nFrom My Wardrobe'),
        200,
      );
      await tester.tap(find.text('Build Outfit\nFrom My Wardrobe'));
      await tester.pumpAndSettle();

      await _selectPref(tester, 'pref_card_occasion', 'casual');
      await _selectPref(tester, 'pref_card_mood', 'classic');
      await _selectPref(tester, 'pref_card_fit', 'tailored');
      await _selectPref(tester, 'pref_card_color_palette', 'warm');

      await tester.tap(find.byKey(const Key('btn_find_outfits')));
      await tester.pump();
      await tester.pump();

      expect(find.byType(OutfitGenerationScreen), findsOneWidget);
    });

    testWidgets('real app router forwards natural language query', (
      WidgetTester tester,
    ) async {
      const query = 'Dinner date at a cozy bistro';
      final router = GoRouter(initialLocation: '/stylist', routes: appRoutes);
      await tester.pumpWidget(FansivibeApp(router: router));
      await tester.pumpAndSettle();

      router.goNamed(
        RouteNames.outfitGeneration,
        extra: <String, String>{
          'occasion': 'casual',
          'mood': 'confident',
          'fit': 'regular',
          'colorPalette': 'monochrome',
          'query': query,
        },
      );
      await tester.pumpAndSettle();

      final generation = tester.widget<OutfitGenerationScreen>(
        find.byType(OutfitGenerationScreen),
      );
      expect(generation.query, query);
    });
  });

  group('C-04 Scan → Save → Build with this item', () {
    Future<void> selectAllPrefs(WidgetTester tester) async {
      await _selectPref(tester, 'pref_card_occasion', 'casual');
      await _selectPref(tester, 'pref_card_mood', 'classic');
      await _selectPref(tester, 'pref_card_fit', 'tailored');
      await _selectPref(tester, 'pref_card_color_palette', 'warm');
    }

    testWidgets('builder carries the saved UUID into generation extra', (
      WidgetTester tester,
    ) async {
      await tester.runAsync(() async {
        SharedPreferences.setMockInitialValues({
          'fansivibe_auth_token': 'test-token',
        });
        LocalStorage.init(prefs: await SharedPreferences.getInstance());
        SecureTokenStorage.resetForTest();
        await SecureTokenStorage.init();
        await AuthSession.saveSession('test-token');
      });
      addTearDown(AuthSession.resetForTest);
      Map<String, String>? seenExtra;
      final router = GoRouter(
        initialLocation: '/build',
        routes: [
          GoRoute(
            path: '/build',
            builder: (context, state) => BuildOutfitScreen(
              preferredItemId: _uuid1,
              wardrobeRepository: _OwnedAnchorWardrobe(),
            ),
          ),
          GoRoute(
            path: '/gen',
            name: RouteNames.outfitGeneration,
            builder: (context, state) {
              seenExtra = state.extra as Map<String, String>?;
              return const Text('generation reached');
            },
          ),
        ],
      );
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();

      await selectAllPrefs(tester);
      await tester.tap(find.byKey(const Key('btn_find_outfits')));
      await tester.pumpAndSettle();

      // Existing prefs intact plus exactly the saved UUID.
      expect(seenExtra, {
        'occasion': 'casual',
        'mood': 'classic',
        'fit': 'tailored',
        'colorPalette': 'warm',
        'preferredItemId': _uuid1,
      });
      expect(find.text('generation reached'), findsOneWidget);
    });

    testWidgets('generation requires the saved UUID in anchored composition', (
      WidgetTester tester,
    ) async {
      final repo = _RecordingAnchoredOutfitRepository();
      await tester.pumpWidget(
        MaterialApp(
          home: OutfitGenerationScreen(
            occasion: 'office',
            mood: 'classic',
            fit: 'tailored',
            colorPalette: 'warm',
            preferredItemId: _uuid1,
            outfitRepository: repo,
          ),
        ),
      );
      await tester.pump();

      expect(repo.requiredIds, [_uuid1]);
    });

    testWidgets('generation without a saved UUID keeps baseline (null)', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () => Completer<OutfitResult>().future;
      await tester.pumpWidget(_generationWith(repo));
      await tester.pump();

      expect(repo.genCalls, 1);
      expect(repo.genPreferredIds, [isNull]);
    });

    testWidgets('regenerate preserves the saved UUID', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async => OutfitResult.available(_rec(_wire()));
      await tester.pumpWidget(
        MaterialApp(
          home: OutfitRecommendationScreen(
            recommendation: _rec(_wire()),
            request: const OutfitGenerateRequest(
              occasion: 'office',
              mood: 'classic',
              fit: 'tailored',
              colorPalette: 'warm',
              preferredItemIds: [_uuid1],
            ),
            outfitRepository: repo,
          ),
        ),
      );
      await tester.pumpAndSettle();

      await _openMoreOptions(tester);
      await tester.tap(find.byKey(const Key('btn_regenerate_outfit')));
      await tester.pumpAndSettle();

      expect(repo.genCalls, 1);
      expect(repo.genPreferredIds, [
        [_uuid1],
      ]);
    });
  });

  group('OutfitGenerationScreen Widget Tests', () {
    testWidgets('renders app bar with building title while loading', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () => Completer<OutfitResult>().future;
      await tester.pumpWidget(_generationWith(repo));
      await tester.pump();

      expect(find.text('Fansivibe'), findsOneWidget);
      expect(find.byType(OutfitGenerationScreen), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsWidgets);
    });

    testWidgets('renders wardrobe info card while loading', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () => Completer<OutfitResult>().future;
      await tester.pumpWidget(_generationWith(repo));
      await tester.pump();

      expect(find.text('Using your wardrobe'), findsOneWidget);
      expect(
        find.text('Only your saved clothes are considered.'),
        findsOneWidget,
      );
    });

    testWidgets('renders generation stages without fake progress', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () => Completer<OutfitResult>().future;
      await tester.pumpWidget(_generationWith(repo));
      await tester.pump();

      expect(find.text('Generating outfit combinations'), findsOneWidget);
      expect(find.text('Analyzing\nwardrobe'), findsNothing);
      expect(find.text('Matching &\ncombining'), findsNothing);
      expect(find.text('Preparing\nlooks'), findsNothing);
      // No fake completion state while the request is pending.
      expect(find.byIcon(Icons.check_rounded), findsNothing);
      expect(find.text('Looks ready'), findsNothing);
    });

    testWidgets('empty wardrobe renders honest empty state with retry', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async => const OutfitResult.noneAvailable();
      await tester.pumpWidget(_generationWith(repo));
      await tester.pumpAndSettle();

      expect(find.text('No matching outfit'), findsOneWidget);
      expect(find.text('Try Again'), findsOneWidget);
      expect(find.text('OUTFIT RECOMMENDATION'), findsNothing);
    });

    testWidgets('typed empty reasons map to truthful copy', (
      WidgetTester tester,
    ) async {
      final cases = {
        'empty_wardrobe': 'Add some wardrobe items to build an outfit.',
        'missing_required_category':
            'Add the missing clothing category to build an outfit.',
        'no_legal_candidate':
            'No compatible outfit is available from your wardrobe right now.',
      };
      for (final entry in cases.entries) {
        final repo = ScriptedOutfitRepository()
          ..genHandler = () async =>
              OutfitResult.noneAvailable(emptyReason: entry.key);
        // Fresh key per case: the screen fetches in initState, so the
        // state tree must reset to observe each reason.
        await tester.pumpWidget(
          KeyedSubtree(key: ValueKey(entry.key), child: _generationWith(repo)),
        );
        await tester.pumpAndSettle();

        expect(find.text('No matching outfit'), findsOneWidget);
        expect(find.text(entry.value), findsOneWidget);
      }
    });

    testWidgets('unknown empty reason falls back to generic copy', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async =>
            const OutfitResult.noneAvailable(emptyReason: 'future_code');
      await tester.pumpWidget(_generationWith(repo));
      await tester.pumpAndSettle();

      expect(find.text('No matching outfit'), findsOneWidget);
      expect(
        find.textContaining(
          'doesn\'t have the pieces for this combination yet',
        ),
        findsOneWidget,
      );
    });

    testWidgets('error state is truthful with retry', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async =>
            const OutfitResult.failure(OutfitFailure.networkError);
      await tester.pumpWidget(_generationWith(repo));
      await tester.pumpAndSettle();

      expect(find.text('Couldn\'t build your outfit'), findsOneWidget);
      expect(
        find.textContaining('Please check your connection'),
        findsOneWidget,
      );
      expect(find.text('Try Again'), findsOneWidget);
      expect(find.text('OUTFIT RECOMMENDATION'), findsNothing);
    });

    testWidgets('success forwards the backend outfit to recommendation', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async => OutfitResult.available(_rec(_wire()));
      await tester.pumpWidget(_flowApp(repo));
      await tester.pumpAndSettle();

      expect(repo.genCalls, 1);
      expect(repo.genSeeds, [isNull]);
      expect(find.text('Your outfit'), findsOneWidget);
      expect(find.text('Navy Blazer'), findsWidgets);
      await _openMoreOptions(tester);
      expect(find.text('87/100'), findsOneWidget);
    });

    testWidgets('retry refetches and forwards after failure', (
      WidgetTester tester,
    ) async {
      var calls = 0;
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async {
          calls += 1;
          if (calls == 1) {
            return const OutfitResult.failure(OutfitFailure.networkError);
          }
          return OutfitResult.available(_rec(_wire()));
        };
      await tester.pumpWidget(_flowApp(repo));
      await tester.pumpAndSettle();
      expect(find.text('Couldn\'t build your outfit'), findsOneWidget);

      await tester.tap(find.text('Try Again'));
      await tester.pumpAndSettle();

      expect(calls, 2);
      expect(find.text('Your outfit'), findsOneWidget);
      expect(find.text('Navy Blazer'), findsWidgets);
    });

    testWidgets('back button pops', (WidgetTester tester) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () => Completer<OutfitResult>().future;
      await tester.pumpWidget(_generationWith(repo));
      await tester.pump();

      await tester.tap(find.byIcon(Icons.arrow_back));
      await tester.pumpAndSettle();
    });
  });

  group('OutfitRecommendationScreen Widget Tests', () {
    testWidgets('renders app bar and backend header', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      expect(find.text('Fansivibe'), findsOneWidget);
      expect(find.text('Your outfit'), findsOneWidget);
      expect(find.text('A balanced look from your wardrobe.'), findsOneWidget);
      expect(find.byIcon(Icons.arrow_back), findsOneWidget);
      // No mock leftovers posing as data.
      expect(find.text('Refined Office Ensemble'), findsNothing);
    });

    testWidgets('renders match score in details sheet', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();
      await _openMoreOptions(tester);

      expect(find.text('87/100'), findsOneWidget);
      expect(find.text('Compatibility'), findsOneWidget);
    });

    testWidgets('renders outfit components', (WidgetTester tester) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      expect(find.byType(OutfitGarmentSlotCard), findsNWidgets(3));
      expect(find.text('Navy Blazer'), findsWidgets);
      expect(find.text('White Tee'), findsWidgets);
      expect(find.text('Dark Jeans'), findsWidgets);
    });

    testWidgets('renders recommendation reasons', (WidgetTester tester) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      expect(find.text('Why this works'), findsOneWidget);
      expect(find.text('Picked for a Office occasion'), findsNothing);
      await _openMoreOptions(tester);
      expect(
        find.textContaining('Occasion suitability was not recorded.'),
        findsOneWidget,
      );
    });

    testWidgets('renders metric cards in details sheet', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();
      await _openMoreOptions(tester);

      expect(find.text('Color Harmony'), findsOneWidget);
      expect(find.text('Body Fit'), findsOneWidget);
      expect(find.text('Occasion'), findsOneWidget);
    });

    testWidgets('renders improvement suggestion in details sheet', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();
      await _openMoreOptions(tester);

      expect(find.text('Improvement Suggestion'), findsOneWidget);
      expect(find.textContaining('Consider adding'), findsOneWidget);
    });

    testWidgets('renders action buttons without wear confusion', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      expect(find.text('Save outfit'), findsOneWidget);
      expect(find.text('Try on'), findsOneWidget);
      expect(find.text('Log wear'), findsOneWidget);
      expect(find.text('More options'), findsOneWidget);
      expect(find.text('Wearing this look!'), findsNothing);
    });

    testWidgets('renders Replace buttons for components', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      expect(find.text('Replace'), findsNWidgets(3));
    });

    testWidgets('regenerate swaps in the backend outfit with a seed', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async =>
            OutfitResult.available(_rec(_wire(title: 'Evening Rotation')));
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      await _openMoreOptions(tester);
      await tester.tap(find.byKey(const Key('btn_regenerate_outfit')));
      await tester.pumpAndSettle();

      expect(repo.genCalls, 1);
      expect(repo.genSeeds, ['outfit-1']);
    });

    testWidgets('regenerate pending guard ignores repeated taps', (
      WidgetTester tester,
    ) async {
      final gate = Completer<OutfitResult>();
      final repo = ScriptedOutfitRepository()..genHandler = () => gate.future;
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      await _openMoreOptions(tester);
      await tester.tap(find.byKey(const Key('btn_regenerate_outfit')));
      await tester.pump();
      expect(repo.genCalls, 1);

      gate.complete(OutfitResult.available(_rec(_wire(title: 'Fresh'))));
      await tester.pumpAndSettle();
    });

    testWidgets('failed regenerate keeps the outfit with feedback', (
      WidgetTester tester,
    ) async {
      final repo = ScriptedOutfitRepository()
        ..genHandler = () async =>
            const OutfitResult.failure(OutfitFailure.serviceUnavailable);
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      await _openMoreOptions(tester);
      await tester.tap(find.byKey(const Key('btn_regenerate_outfit')));
      await tester.pumpAndSettle();

      expect(find.text('Navy Blazer'), findsWidgets);
      expect(
        find.text('Style service unavailable. Please try again.'),
        findsOneWidget,
      );
    });

    testWidgets('save calls backend then shows success feedback', (
      WidgetTester tester,
    ) async {
      await _authenticateForSave(tester);
      final wire = _wire();
      final repo = ScriptedOutfitRepository()
        ..saveHandler = () async => SavedOutfit.fromJson(_savedWire(wire));
      await tester.pumpWidget(_recommendationWith(repo, _rec(wire)));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.byKey(const Key('btn_save_outfit')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('btn_save_outfit')));
      await tester.pumpAndSettle();

      expect(repo.saveCalls, 1);
      expect(repo.saveTitles.single, 'Office Outfit');
      expect(repo.saveKeys.single, isNotEmpty);
      expect(find.text('Outfit saved'), findsOneWidget);
      expect(find.text('Saved'), findsOneWidget);
      expect(find.text('Wearing this look!'), findsNothing);
    });

    testWidgets('guest save returns to sign in without calling save API', (
      WidgetTester tester,
    ) async {
      AuthSession.resetForTest();
      LocalStorage.resetForTest();
      await tester.runAsync(() async {
        SharedPreferences.setMockInitialValues({'saved_locally': true});
        LocalStorage.init(prefs: await SharedPreferences.getInstance());
      });
      addTearDown(LocalStorage.resetForTest);
      final repo = ScriptedOutfitRepository()
        ..saveHandler = () async => SavedOutfit.fromJson(_savedWire(_wire()));
      final router = GoRouter(
        initialLocation: '/result',
        routes: [
          GoRoute(
            path: '/result',
            builder: (_, _) => OutfitRecommendationScreen(
              recommendation: _rec(_wire()),
              request: _request,
              outfitRepository: repo,
            ),
          ),
          GoRoute(
            path: '/sign-in',
            name: RouteNames.signIn,
            builder: (_, _) => const Scaffold(body: Text('Sign in required')),
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.byKey(const Key('btn_save_outfit')));
      await tester.tap(find.byKey(const Key('btn_save_outfit')));
      await tester.pumpAndSettle();

      expect(repo.saveCalls, 0);
      expect(find.text('Sign in required'), findsOneWidget);
    });

    testWidgets('save pending guard ignores repeated taps', (
      WidgetTester tester,
    ) async {
      await _authenticateForSave(tester);
      final gate = Completer<SavedOutfit?>();
      final repo = ScriptedOutfitRepository()..saveHandler = () => gate.future;
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.byKey(const Key('btn_save_outfit')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('btn_save_outfit')));
      await tester.pump();
      expect(find.text('Saving…'), findsOneWidget);
      await tester.tap(find.text('Saving…'));
      await tester.pump();
      expect(repo.saveCalls, 1);

      gate.complete(null);
      await tester.pumpAndSettle();
      expect(repo.saveCalls, 1);
    });

    testWidgets('failed save keeps the outfit visible with retry feedback', (
      WidgetTester tester,
    ) async {
      await _authenticateForSave(tester);
      final repo = ScriptedOutfitRepository()..saveHandler = () async => null;
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.byKey(const Key('btn_save_outfit')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('btn_save_outfit')));
      await tester.pumpAndSettle();

      expect(find.text('Navy Blazer'), findsWidgets);
      expect(
        find.text('Couldn\'t save this outfit. Please try again.'),
        findsOneWidget,
      );
      expect(find.text('Save outfit'), findsOneWidget);
      expect(find.text('Saved'), findsNothing);
    });

    testWidgets('stale component IDs render safely without invented names', (
      WidgetTester tester,
    ) async {
      final stale = Map<String, dynamic>.from(_wire());
      stale['components'] = [
        {
          'id': 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',
          'name': 'Mystery Top',
          'category': 'tops',
          'color': 'grey',
          'reason': 'Chosen tops piece for your Office outfit',
        },
      ];
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(stale)));
      await tester.pumpAndSettle();

      expect(find.text('Mystery Top'), findsWidgets);
      expect(find.text('Unknown Item'), findsNothing);
    });

    testWidgets('back button pops', (WidgetTester tester) async {
      final repo = ScriptedOutfitRepository();
      await tester.pumpWidget(_recommendationWith(repo, _rec(_wire())));
      await tester.pumpAndSettle();

      await tester.tap(find.byIcon(Icons.arrow_back));
      await tester.pumpAndSettle();
    });
  });
}
