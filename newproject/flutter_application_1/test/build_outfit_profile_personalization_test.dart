import 'dart:async';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_builder_mock_data.dart';
import 'package:fansivibe/features/outfit_builder/domain/outfit_profile_personalization.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/widgets/outfit_builder_widgets.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _FakeUserProfileRepository implements UserProfileRepository {
  _FakeUserProfileRepository({Future<UserProfile?> Function()? onFetch})
    : _onFetch = onFetch;

  final Future<UserProfile?> Function()? _onFetch;
  int fetchCount = 0;

  @override
  UserProfile? cachedProfile;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    fetchCount++;
    if (_onFetch != null) {
      return _onFetch();
    }
    return cachedProfile;
  }

  @override
  void clearCache() => cachedProfile = null;

  @override
  void clearPendingEdits() {}

  @override
  Future<bool> deleteAccount() async => false;

  @override
  Map<String, dynamic> get pendingEdits => const {};

  @override
  void recordPendingEdit({required String field, required dynamic value}) {}

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async => cachedProfile;

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      cachedProfile;

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async => cachedProfile;

  @override
  Future<UserProfile?> updateStyleAttributes(
    Map<String, dynamic> patch,
  ) async => cachedProfile;

  @override
  Future<UserProfile?> updateStyleType(String styleType) async => cachedProfile;
}

UserProfile _profile({
  String? styleType,
  String? bodyType,
  List<String>? preferredOccasions,
  List<String>? preferredFits,
  Map<String, dynamic> extraStyle = const {},
}) {
  return UserProfile(
    displayName: 'Test User',
    version: 3,
    hasServerVersion: true,
    styleProfile: UserStyleProfile(
      styleType: styleType,
      bodyType: bodyType,
      extra: extraStyle,
    ),
    preferences: {
      if (preferredOccasions != null) 'preferredOccasions': preferredOccasions,
      if (preferredFits != null) 'preferredFits': preferredFits,
    },
  );
}

String? _selectedIdForSection(WidgetTester tester, String sectionTitle) {
  final section = tester.widget<OptionSection>(
    find.widgetWithText(OptionSection, sectionTitle),
  );
  return section.selectedId;
}

GoRouter _buildRouter({
  required UserProfileRepository repo,
  required List<Map<String, String>> capturedExtras,
  String? eventId,
  String? eventTitle,
  String? initialOccasion,
  String? preferredItemId,
}) {
  return GoRouter(
    initialLocation: '/build',
    routes: [
      GoRoute(
        path: '/build',
        builder: (context, state) => BuildOutfitScreen(
          eventId: eventId,
          eventTitle: eventTitle,
          initialOccasion: initialOccasion,
          preferredItemId: preferredItemId,
          userProfileRepository: repo,
        ),
      ),
      GoRoute(
        path: '/generation',
        name: RouteNames.outfitGeneration,
        builder: (context, state) {
          final extra = state.extra as Map<String, String>;
          capturedExtras.add(extra);
          return const Scaffold(body: Text('Generation Stub'));
        },
      ),
    ],
  );
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    AuthSession.resetForTest();
    await AuthSession.saveSession('token-user-1');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  group('BuildOutfitScreen Profile Personalization (AS07-R4 Batch 4)', () {
    testWidgets(
      '1. Authenticated user with a preferred occasion preselects it',
      (tester) async {
        final repo = _FakeUserProfileRepository(
          onFetch: () async =>
              _profile(preferredOccasions: ['office', 'casual']),
        );

        await tester.pumpWidget(
          MaterialApp(home: BuildOutfitScreen(userProfileRepository: repo)),
        );
        await tester.pumpAndSettle();

        expect(repo.fetchCount, 1);
        expect(_selectedIdForSection(tester, 'Occasion'), 'office');
      },
    );

    testWidgets(
      '2. Event initialOccasion takes priority over profile occasion',
      (tester) async {
        final repo = _FakeUserProfileRepository(
          onFetch: () async => _profile(preferredOccasions: ['casual']),
        );

        await tester.pumpWidget(
          MaterialApp(
            home: BuildOutfitScreen(
              eventId: 'evt-1',
              eventTitle: 'Client Dinner',
              initialOccasion: 'date',
              userProfileRepository: repo,
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(_selectedIdForSection(tester, 'Occasion'), 'date');
      },
    );

    testWidgets('3. Unsupported occasion from profile is ignored safely', (
      tester,
    ) async {
      final repo = _FakeUserProfileRepository(
        onFetch: () async =>
            _profile(preferredOccasions: ['business', 'casual']),
      );

      await tester.pumpWidget(
        MaterialApp(home: BuildOutfitScreen(userProfileRepository: repo)),
      );
      await tester.pumpAndSettle();

      expect(_selectedIdForSection(tester, 'Occasion'), isNull);
    });

    testWidgets('4. Supported styleType maps conservatively to a valid mood', (
      tester,
    ) async {
      final repo = _FakeUserProfileRepository(
        onFetch: () async => _profile(styleType: 'Minimalist'),
      );

      await tester.pumpWidget(
        MaterialApp(home: BuildOutfitScreen(userProfileRepository: repo)),
      );
      await tester.pumpAndSettle();

      expect(_selectedIdForSection(tester, 'Mood'), 'minimal');

      final repoClassic = _FakeUserProfileRepository(
        onFetch: () async => _profile(styleType: 'Classic'),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: BuildOutfitScreen(
            key: UniqueKey(),
            userProfileRepository: repoClassic,
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(_selectedIdForSection(tester, 'Mood'), 'classic');
    });

    testWidgets(
      '5. Unsupported or ambiguous styleType leaves mood unselected',
      (tester) async {
        for (final ambiguous in ['Street Style', 'Trendy', 'Natural', 'Edgy']) {
          final repo = _FakeUserProfileRepository(
            onFetch: () async => _profile(styleType: ambiguous),
          );

          await tester.pumpWidget(
            MaterialApp(
              home: BuildOutfitScreen(
                key: UniqueKey(),
                userProfileRepository: repo,
              ),
            ),
          );
          await tester.pumpAndSettle();

          expect(
            _selectedIdForSection(tester, 'Mood'),
            isNull,
            reason: 'styleType "$ambiguous" must not force a mood selection',
          );
        }
      },
    );

    testWidgets('6. Exact supported preferredFits is preselected', (
      tester,
    ) async {
      final repo = _FakeUserProfileRepository(
        onFetch: () async => _profile(preferredFits: ['tailored']),
      );

      await tester.pumpWidget(
        MaterialApp(home: BuildOutfitScreen(userProfileRepository: repo)),
      );
      await tester.pumpAndSettle();

      expect(_selectedIdForSection(tester, 'Preferred Fit'), 'tailored');
    });

    testWidgets(
      '7. Unsupported fit is ignored and bodyType/measurements are not confused with fit',
      (tester) async {
        final repo = _FakeUserProfileRepository(
          onFetch: () async => _profile(
            preferredFits: ['regular', 'oversized'],
            bodyType: 'slim',
            extraStyle: {'heightCm': 178, 'bodyShape': 'rectangle'},
          ),
        );

        await tester.pumpWidget(
          MaterialApp(home: BuildOutfitScreen(userProfileRepository: repo)),
        );
        await tester.pumpAndSettle();

        expect(_selectedIdForSection(tester, 'Preferred Fit'), isNull);
      },
    );

    testWidgets('8. User can override all preselected values', (tester) async {
      final capturedExtras = <Map<String, String>>[];
      final repo = _FakeUserProfileRepository(
        onFetch: () async => _profile(
          preferredOccasions: ['office'],
          styleType: 'Minimalist',
          preferredFits: ['slim'],
        ),
      );
      final router = _buildRouter(repo: repo, capturedExtras: capturedExtras);

      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();

      expect(_selectedIdForSection(tester, 'Occasion'), 'office');
      expect(_selectedIdForSection(tester, 'Mood'), 'minimal');
      expect(_selectedIdForSection(tester, 'Preferred Fit'), 'slim');

      await tester.scrollUntilVisible(
        find.text('Party'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(find.text('Party'));
      await tester.pump();
      await tester.scrollUntilVisible(
        find.text('Bold'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(find.text('Bold'));
      await tester.pump();
      await tester.scrollUntilVisible(
        find.text('Relaxed'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(find.text('Relaxed'));
      await tester.pump();
      await tester.scrollUntilVisible(
        find.text('Warm'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(find.text('Warm'));
      await tester.pump();

      expect(_selectedIdForSection(tester, 'Occasion'), 'party');
      expect(_selectedIdForSection(tester, 'Mood'), 'bold');
      expect(_selectedIdForSection(tester, 'Preferred Fit'), 'relaxed');
      expect(_selectedIdForSection(tester, 'Color Palette'), 'warm');

      final buildButton = find.ancestor(
        of: find.text('Build Outfit'),
        matching: find.byWidgetPredicate((w) => w is ButtonStyleButton),
      );
      await tester.scrollUntilVisible(buildButton, 200);
      await tester.tap(buildButton);
      await tester.pumpAndSettle();

      expect(capturedExtras, hasLength(1));
      expect(capturedExtras.single['occasion'], 'party');
      expect(capturedExtras.single['mood'], 'bold');
      expect(capturedExtras.single['fit'], 'relaxed');
      expect(capturedExtras.single['colorPalette'], 'warm');
    });

    testWidgets('9. Late hydration does not overwrite user selections', (
      tester,
    ) async {
      final completer = Completer<UserProfile?>();
      final repo = _FakeUserProfileRepository(onFetch: () => completer.future);

      await tester.pumpWidget(
        MaterialApp(home: BuildOutfitScreen(userProfileRepository: repo)),
      );
      await tester.pump();

      // User taps selections before profile fetch resolves.
      await tester.scrollUntilVisible(
        find.text('Travel'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(find.text('Travel'));
      await tester.pump();
      await tester.scrollUntilVisible(
        find.text('Classic'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(find.text('Classic'));
      await tester.pump();

      completer.complete(
        _profile(
          preferredOccasions: ['casual'],
          styleType: 'Minimalist',
          preferredFits: ['slim'],
        ),
      );
      await tester.pumpAndSettle();

      // User selections preserved; untouched fit still hydrates safely.
      expect(_selectedIdForSection(tester, 'Occasion'), 'travel');
      expect(_selectedIdForSection(tester, 'Mood'), 'classic');
      expect(_selectedIdForSection(tester, 'Preferred Fit'), 'slim');
    });

    testWidgets(
      '10. Guest user and unauthenticated user perform no authenticated profile fetch',
      (tester) async {
        // Explicit guest mode.
        await AuthSession.clearSession();
        LocalStorage.savedLocally = true;
        final guestRepo = _FakeUserProfileRepository(
          onFetch: () async => _profile(preferredOccasions: ['office']),
        );

        await tester.pumpWidget(
          MaterialApp(
            home: BuildOutfitScreen(userProfileRepository: guestRepo),
          ),
        );
        await tester.pumpAndSettle();

        expect(guestRepo.fetchCount, 0);
        expect(_selectedIdForSection(tester, 'Occasion'), isNull);

        // Unauthenticated non-guest.
        LocalStorage.savedLocally = false;
        final unauthRepo = _FakeUserProfileRepository(
          onFetch: () async => _profile(preferredOccasions: ['office']),
        );
        await tester.pumpWidget(
          MaterialApp(
            home: BuildOutfitScreen(userProfileRepository: unauthRepo),
          ),
        );
        await tester.pumpAndSettle();

        expect(unauthRepo.fetchCount, 0);
        expect(_selectedIdForSection(tester, 'Occasion'), isNull);
      },
    );

    testWidgets(
      '11. Account switching invalidates previous profile and ignores stale responses',
      (tester) async {
        final userACompleter = Completer<UserProfile?>();
        var currentCall = 0;
        final repo = _FakeUserProfileRepository(
          onFetch: () {
            currentCall++;
            if (currentCall == 1) {
              return userACompleter.future;
            }
            return Future.value(
              _profile(
                preferredOccasions: ['date'],
                styleType: 'Classic',
                preferredFits: ['relaxed'],
              ),
            );
          },
        );

        await tester.pumpWidget(
          MaterialApp(home: BuildOutfitScreen(userProfileRepository: repo)),
        );
        await tester.pump();

        // Switch account while User A fetch is still in flight.
        await AuthSession.saveSession('token-user-2');
        await tester.pumpAndSettle();

        expect(_selectedIdForSection(tester, 'Occasion'), 'date');
        expect(_selectedIdForSection(tester, 'Mood'), 'classic');
        expect(_selectedIdForSection(tester, 'Preferred Fit'), 'relaxed');

        // Late User A response arrives after switch — must be ignored.
        userACompleter.complete(
          _profile(
            preferredOccasions: ['office'],
            styleType: 'Minimalist',
            preferredFits: ['slim'],
          ),
        );
        await tester.pumpAndSettle();

        expect(_selectedIdForSection(tester, 'Occasion'), 'date');
        expect(_selectedIdForSection(tester, 'Mood'), 'classic');
        expect(_selectedIdForSection(tester, 'Preferred Fit'), 'relaxed');

        // Switching to a third account with empty profile clears old profile defaults.
        await AuthSession.clearSession();
        await tester.pumpAndSettle();

        expect(_selectedIdForSection(tester, 'Occasion'), isNull);
        expect(_selectedIdForSection(tester, 'Mood'), isNull);
        expect(_selectedIdForSection(tester, 'Preferred Fit'), isNull);
      },
    );

    testWidgets('12. Profile fetch failure does not block Build Outfit', (
      tester,
    ) async {
      final capturedExtras = <Map<String, String>>[];
      final repo = _FakeUserProfileRepository(
        onFetch: () async => throw Exception('network timeout'),
      );
      final router = _buildRouter(repo: repo, capturedExtras: capturedExtras);

      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Casual'));
      await tester.pump();
      await tester.scrollUntilVisible(find.text('Classic'), 200);
      await tester.tap(find.text('Classic'));
      await tester.pump();
      await tester.scrollUntilVisible(find.text('Slim'), 200);
      await tester.tap(find.text('Slim'));
      await tester.pump();
      await tester.scrollUntilVisible(find.text('Cool'), 200);
      await tester.tap(find.text('Cool'));
      await tester.pump();

      final buildButton = find.ancestor(
        of: find.text('Build Outfit'),
        matching: find.byWidgetPredicate((w) => w is ButtonStyleButton),
      );
      await tester.scrollUntilVisible(buildButton, 200);
      await tester.tap(buildButton);
      await tester.pumpAndSettle();

      expect(capturedExtras, hasLength(1));
      expect(capturedExtras.single['occasion'], 'casual');
      expect(capturedExtras.single['mood'], 'classic');
      expect(capturedExtras.single['fit'], 'slim');
      expect(capturedExtras.single['colorPalette'], 'cool');
    });

    testWidgets(
      '13 & 14. Natural-language fallback uses valid supported option IDs and preserves request contract',
      (tester) async {
        final capturedExtras = <Map<String, String>>[];
        final repo = _FakeUserProfileRepository(onFetch: () async => null);
        final router = _buildRouter(
          repo: repo,
          capturedExtras: capturedExtras,
          eventId: 'evt-99',
          eventTitle: 'Rooftop Mixer',
          preferredItemId: 'item-uuid-123',
        );

        await tester.pumpWidget(MaterialApp.router(routerConfig: router));
        await tester.pumpAndSettle();

        await tester.tap(find.byKey(const Key('btn_toggle_natural_language')));
        await tester.pump();
        await tester.enterText(
          find.byKey(const Key('input_outfit_natural_language')),
          'Smart casual evening outfit',
        );
        await tester.pump();

        final buildButton = find.ancestor(
          of: find.text('Build Outfit'),
          matching: find.byWidgetPredicate((w) => w is ButtonStyleButton),
        );
        await tester.scrollUntilVisible(
          buildButton,
          200,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(buildButton);
        await tester.pumpAndSettle();

        expect(capturedExtras, hasLength(1));
        final extra = capturedExtras.single;

        expect(
          BuilderOption.occasionOptions.any((o) => o.id == extra['occasion']),
          isTrue,
        );
        expect(
          BuilderOption.moodOptions.any((o) => o.id == extra['mood']),
          isTrue,
        );
        expect(
          BuilderOption.fitOptions.any((o) => o.id == extra['fit']),
          isTrue,
        );
        expect(
          BuilderOption.colorPaletteOptions.any(
            (o) => o.id == extra['colorPalette'],
          ),
          isTrue,
        );
        expect(
          extra['occasion'],
          OutfitProfilePersonalizer.defaultNaturalLanguageOccasion,
        );
        expect(
          extra['mood'],
          OutfitProfilePersonalizer.defaultNaturalLanguageMood,
        );
        expect(
          extra['fit'],
          OutfitProfilePersonalizer.defaultNaturalLanguageFit,
        );
        expect(
          extra['colorPalette'],
          OutfitProfilePersonalizer.defaultNaturalLanguageColorPalette,
        );
        expect(extra['query'], 'Smart casual evening outfit');
        expect(extra['eventId'], 'evt-99');
        expect(extra['eventTitle'], 'Rooftop Mixer');
        expect(extra['preferredItemId'], 'item-uuid-123');
      },
    );
  });
}
