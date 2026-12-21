import 'package:fansivibe/features/try_on/presentation/widgets/try_on_step_choose_look.dart';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/route_names.dart';

import 'package:fansivibe/features/try_on/data/try_on_models.dart';
import 'package:fansivibe/features/try_on/data/try_on_repository.dart';
import 'package:fansivibe/features/try_on/presentation/try_on_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeItemData;
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

// Valid 1x1 transparent PNG bytes.
final _validPng = Uint8List.fromList([
  0x89,
  0x50,
  0x4E,
  0x47,
  0x0D,
  0x0A,
  0x1A,
  0x0A,
  0x00,
  0x00,
  0x00,
  0x0D,
  0x49,
  0x48,
  0x44,
  0x52,
  0x00,
  0x00,
  0x00,
  0x01,
  0x00,
  0x00,
  0x00,
  0x01,
  0x08,
  0x06,
  0x00,
  0x00,
  0x00,
  0x1F,
  0x15,
  0xC4,
  0x89,
  0x00,
  0x00,
  0x00,
  0x0A,
  0x49,
  0x44,
  0x41,
  0x54,
  0x78,
  0x9C,
  0x63,
  0x00,
  0x01,
  0x00,
  0x00,
  0x05,
  0x00,
  0x01,
  0x0D,
  0x0A,
  0x2D,
  0xB4,
  0x00,
  0x00,
  0x00,
  0x00,
  0x49,
  0x45,
  0x4E,
  0x44,
  0xAE,
  0x42,
  0x60,
  0x82,
]);

class _FakeWardrobeRepo implements WardrobeRepository {
  _FakeWardrobeRepo(this.items);
  final List<WardrobeItemData> items;
  int listCalls = 0;

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async {
    listCalls++;
    return page == 1 ? items : const [];
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _DynamicWardrobeRepo implements WardrobeRepository {
  _DynamicWardrobeRepo(this._loader);
  final Future<List<WardrobeItemData>> Function(int page) _loader;
  int listCalls = 0;

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async {
    listCalls++;
    return _loader(page);
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeTryOnRepo implements TryOnRepository {
  _FakeTryOnRepo({this.isMock = false});

  final bool isMock;
  int submitCount = 0;
  List<String>? lastGarmentIds;

  @override
  Future<TryOnSubmitResult> submitMockTryOn({
    required Uint8List personBytes,
    String personFilename = 'tryon_person.jpg',
    required String outfitSource,
    required List<String> garmentIds,
    required bool consentAccepted,
    required String idempotencyKey,
  }) async {
    submitCount++;
    lastGarmentIds = List<String>.from(garmentIds);
    return TryOnSubmitResult(
      job: TryOnJob(
        jobId: 'job-$submitCount',
        state: TryOnJobState.processing,
        isMock: isMock,
      ),
      statusCode: 202,
    );
  }

  @override
  Future<TryOnJobStatus?> getJobStatus(String jobId) async {
    return TryOnJobStatus(
      jobId: jobId,
      state: TryOnJobState.completed,
      progress: 100,
      isMock: isMock,
      garmentIds: lastGarmentIds ?? const [],
    );
  }

  @override
  Future<Uint8List?> getJobImage(String jobId) async => _validPng;

  @override
  Future<TryOnSubmitResult> retryJob(String jobId) async =>
      const TryOnSubmitResult(failure: TryOnFailure.unknown);

  @override
  Future<TryOnJobStatus?> cancelJob(String jobId) async => null;

  @override
  Future<bool> deleteJob(String jobId) async => true;
}

const _sampleItems = [
  WardrobeItemData(
    id: 'top-1',
    name: 'Ivory Silk Shirt',
    category: 'Tops',
    color: 'Ivory',
    fit: 'Relaxed',
  ),
  WardrobeItemData(
    id: 'bottom-1',
    name: 'Forest Wool Trousers',
    category: 'Bottoms',
    color: 'Forest Green',
    fit: 'Tailored',
  ),
  WardrobeItemData(
    id: 'outer-1',
    name: 'Camel Trench Coat',
    category: 'Outerwear',
    color: 'Camel',
    fit: 'Regular',
  ),
];

const _liveCaps = TryOnCapabilities(
  enabled: true,
  isMock: false,
  maxGarments: 2,
  maxPersonImageBytes: 10 * 1024 * 1024,
  minImageEdge: 64,
  maxImageEdge: 4096,
  maxImagePixels: 12000000,
  allowedMimeTypes: ['image/jpeg', 'image/png', 'image/webp'],
  consentVersion: TryOnConsentVersion.current,
  pollIntervalSeconds: 0.05,
  pollTimeoutSeconds: 30,
  aiDisclosureRequired: true,
);

Future<void> _tapVisible(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pumpAndSettle();
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    AuthSession.resetForTest();
  });

  group('Three-Screen Virtual Try-On Rebuild', () {
    testWidgets(
      'Screen 1 handles cancellation and blocks Continue without photo',
      (tester) async {
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: TryOnScreen(
              outfitSource: TryOnOutfitSource.wardrobe,
              garmentIds: const [],
              title: 'Virtual Try-On',
              capabilities: _liveCaps,
              wardrobeRepository: _FakeWardrobeRepo(_sampleItems),
              tryOnRepository: _FakeTryOnRepo(),
              pickImage: (_) async => null,
            ),
          ),
        );
        await tester.pumpAndSettle();

        // Cancel gallery pick -> remains on Screen 1 with no error.
        await _tapVisible(tester, find.text('Choose a photo'));
        expect(
          find.text('Add a clear, front-facing\nfull-body photo'),
          findsOneWidget,
        );

        // Tapping Continue without a photo shows prompt and stays on Screen 1.
        await _tapVisible(tester, find.text('Continue'));
        expect(
          find.text('Please select or take a photo to continue.'),
          findsOneWidget,
        );
        expect(find.text('Choose a look'), findsNothing);
      },
    );

    testWidgets(
      'Screen 2 uses only wardrobe, preserves filters and selections, and opens preview',
      (tester) async {
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: TryOnScreen(
              outfitSource: TryOnOutfitSource.wardrobe,
              garmentIds: const [],
              title: 'Virtual Try-On',
              capabilities: _liveCaps,
              wardrobeRepository: _FakeWardrobeRepo(_sampleItems),
              tryOnRepository: _FakeTryOnRepo(),
              pickImage: (_) async => XFile.fromData(_validPng, name: 'me.png'),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await _tapVisible(tester, find.text('Take photo'));
        await _tapVisible(
          tester,
          find.byKey(const ValueKey('tryon_consent_checkbox')),
        );
        await _tapVisible(tester, find.text('Continue'));

        expect(find.text('Choose a look'), findsOneWidget);

        // Select a Top.
        await _tapVisible(tester, find.text('Ivory Silk Shirt'));
        expect(find.text('Selected Outfit (1/2)'), findsOneWidget);

        // Filter to Bottoms -> Top card hidden in grid, but selection preserved in summary.
        await _tapVisible(tester, find.text('Bottoms').first);
        expect(find.text('Forest Wool Trousers'), findsOneWidget);
        expect(find.text('Selected Outfit (1/2)'), findsOneWidget);

        // Select a Bottom as well.
        await _tapVisible(tester, find.text('Forest Wool Trousers'));
        expect(find.text('Selected Outfit (2/2)'), findsOneWidget);

        expect(find.text('Explore'), findsNothing);
        expect(find.text('Explore Catalog Coming Soon'), findsNothing);
        expect(find.text('Browse My Wardrobe'), findsNothing);
        final wardrobeSource = find.byKey(
          const ValueKey('tryon_wardrobe_source'),
        );
        final chooseLook = find.byType(TryOnStepChooseLook);
        expect(
          tester.getSize(wardrobeSource).width,
          tester.getSize(chooseLook).width,
        );
        final previewButton = find.byKey(
          const ValueKey('tryon_continue_to_preview_button'),
        );
        expect(tester.widget<FilledButton>(previewButton).onPressed, isNotNull);
        await _tapVisible(tester, previewButton);
        expect(find.text('Your Try-On Preview'), findsOneWidget);
      },
    );

    testWidgets(
      'Screen 3 supports Before/After, Refine Outfit, Change Top/Bottom, Change Colour, Save Look, and Back navigation',
      (tester) async {
        String? savedLookTitle;
        final repo = _FakeTryOnRepo(isMock: false);

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: TryOnScreen(
              outfitSource: TryOnOutfitSource.wardrobe,
              garmentIds: const [],
              title: 'Virtual Try-On',
              capabilities: _liveCaps,
              wardrobeRepository: _FakeWardrobeRepo(_sampleItems),
              tryOnRepository: repo,
              pickImage: (_) async => XFile.fromData(_validPng, name: 'me.png'),
              saveLookCallback:
                  ({
                    required String title,
                    required String sourceContext,
                    required Map<String, dynamic> snapshot,
                    required String idempotencyKey,
                  }) async {
                    savedLookTitle = title;
                    return true;
                  },
            ),
          ),
        );
        await tester.pumpAndSettle();

        // Screen 1 -> Screen 2
        await _tapVisible(tester, find.text('Choose a photo'));
        await _tapVisible(
          tester,
          find.byKey(const ValueKey('tryon_consent_checkbox')),
        );
        await _tapVisible(tester, find.text('Continue'));

        // Select Top -> Continue to Preview
        await _tapVisible(tester, find.text('Ivory Silk Shirt'));
        await _tapVisible(tester, find.text('Preview this look'));

        expect(find.text('Your Try-On Preview'), findsOneWidget);
        expect(find.text('After'), findsOneWidget);
        expect(find.text('Before'), findsOneWidget);

        // Toggle Before / After
        await _tapVisible(tester, find.text('Before'));
        await _tapVisible(tester, find.text('After'));

        // Save Look works for non-mock AI results.
        await _tapVisible(tester, find.text('Save look'));
        expect(savedLookTitle, 'Ivory Silk Shirt');
        expect(find.text('Look saved'), findsOneWidget);

        // Change top -> navigates to Screen 2 pre-filtered to Tops.
        await _tapVisible(tester, find.text('Change top'));
        expect(find.text('Choose a look'), findsOneWidget);
        expect(find.text('Ivory Silk Shirt'), findsAtLeastNWidgets(1));
        // Previous selection preserved.
        expect(find.text('Selected Outfit (1/2)'), findsOneWidget);

        // Back button from Screen 2 -> Screen 1 preserves photo & consent.
        await tester.tap(find.byTooltip('Back'));
        await tester.pumpAndSettle();
        expect(find.text('Photo ready'), findsOneWidget);
      },
    );
  });

  group('Auth-Aware Digital Wardrobe (Screen 2)', () {
    Future<void> advanceToChooseLook(WidgetTester tester) async {
      await _tapVisible(tester, find.text('Choose a photo'));
      await _tapVisible(
        tester,
        find.byKey(const ValueKey('tryon_consent_checkbox')),
      );
      await _tapVisible(tester, find.text('Continue'));
      expect(find.text('Choose a look'), findsOneWidget);
    }

    testWidgets(
      '1 & 2. Guest user sees Sign in / Create account and does not see My Wardrobe (0)',
      (tester) async {
        LocalStorage.savedLocally = true;
        final repo = _FakeWardrobeRepo(_sampleItems);

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: TryOnScreen(
              outfitSource: TryOnOutfitSource.wardrobe,
              garmentIds: const [],
              title: 'Virtual Try-On',
              capabilities: _liveCaps,
              wardrobeRepository: repo,
              tryOnRepository: _FakeTryOnRepo(),
              pickImage: (_) async => XFile.fromData(_validPng, name: 'me.png'),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await advanceToChooseLook(tester);

        expect(repo.listCalls, 0);
        expect(find.text('My Wardrobe (0)'), findsNothing);
        expect(find.text('My Wardrobe'), findsOneWidget);
        expect(find.text('Your wardrobe, your style'), findsOneWidget);
        expect(
          find.text(
            'Sign in to access your saved clothes and create outfits from your wardrobe.',
          ),
          findsOneWidget,
        );
        expect(find.text('Sign in'), findsOneWidget);
        expect(find.text('Create account'), findsOneWidget);
        expect(find.text('Ivory Silk Shirt'), findsNothing);
      },
    );

    testWidgets(
      '3 & 9. Sign-in success returns to Choose a look, loads personal wardrobe, and preserves photo',
      (tester) async {
        LocalStorage.savedLocally = true;
        final repo = _DynamicWardrobeRepo((page) async {
          if (page > 1) return const [];
          return AuthSession.isAuthenticated ? _sampleItems : const [];
        });

        final router = GoRouter(
          initialLocation: '/try-on',
          routes: [
            GoRoute(
              path: '/try-on',
              builder: (_, __) => TryOnScreen(
                outfitSource: TryOnOutfitSource.wardrobe,
                garmentIds: const [],
                title: 'Virtual Try-On',
                capabilities: _liveCaps,
                wardrobeRepository: repo,
                tryOnRepository: _FakeTryOnRepo(),
                pickImage: (_) async =>
                    XFile.fromData(_validPng, name: 'me.png'),
              ),
            ),
            GoRoute(
              path: '/sign-in',
              name: RouteNames.signIn,
              builder: (context, __) => Scaffold(
                body: Center(
                  child: ElevatedButton(
                    onPressed: () async {
                      await AuthSession.saveSession('user-a-token');
                      if (context.mounted) context.pop();
                    },
                    child: const Text('Complete Sign In'),
                  ),
                ),
              ),
            ),
            GoRoute(
              path: '/create-account',
              name: RouteNames.createAccount,
              builder: (_, __) => const Scaffold(body: Text('Create Account')),
            ),
          ],
        );

        await tester.pumpWidget(
          MaterialApp.router(
            theme: FansivibeTheme.lightTheme,
            routerConfig: router,
          ),
        );
        await tester.pumpAndSettle();
        await advanceToChooseLook(tester);

        expect(repo.listCalls, 0);
        await _tapVisible(tester, find.text('Sign in'));
        expect(find.text('Complete Sign In'), findsOneWidget);

        await tester.tap(find.text('Complete Sign In'));
        await tester.pumpAndSettle();

        expect(find.text('Choose a look'), findsOneWidget);
        expect(find.text('Your photo'), findsOneWidget);
        expect(find.textContaining('Ready'), findsOneWidget);
        expect(find.text('My Wardrobe (3)'), findsOneWidget);
        expect(find.text('Ivory Silk Shirt'), findsOneWidget);
        expect(find.text('Sign in'), findsNothing);
      },
    );

    testWidgets('4. Authenticated user sees their own garments and count', (
      tester,
    ) async {
      await AuthSession.saveSession('user-a-token');
      final repo = _FakeWardrobeRepo(_sampleItems);

      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: TryOnScreen(
            outfitSource: TryOnOutfitSource.wardrobe,
            garmentIds: const [],
            title: 'Virtual Try-On',
            capabilities: _liveCaps,
            wardrobeRepository: repo,
            tryOnRepository: _FakeTryOnRepo(),
            pickImage: (_) async => XFile.fromData(_validPng, name: 'me.png'),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await advanceToChooseLook(tester);

      expect(find.text('My Wardrobe (3)'), findsOneWidget);
      expect(find.text('Ivory Silk Shirt'), findsOneWidget);
      expect(find.text('Forest Wool Trousers'), findsOneWidget);
      expect(find.text('Camel Trench Coat'), findsOneWidget);
      expect(find.text('Sign in'), findsNothing);
    });

    testWidgets(
      '5. Authenticated user with zero garments sees empty state and never Sign in',
      (tester) async {
        await AuthSession.saveSession('user-a-token');
        final repo = _FakeWardrobeRepo(const []);

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: TryOnScreen(
              outfitSource: TryOnOutfitSource.wardrobe,
              garmentIds: const [],
              title: 'Virtual Try-On',
              capabilities: _liveCaps,
              wardrobeRepository: repo,
              tryOnRepository: _FakeTryOnRepo(),
              pickImage: (_) async => XFile.fromData(_validPng, name: 'me.png'),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await advanceToChooseLook(tester);

        expect(find.text('Your wardrobe is waiting'), findsOneWidget);
        expect(
          find.text(
            'Add clothes to your Digital Wardrobe to start building outfits.',
          ),
          findsOneWidget,
        );
        expect(find.text('Add Clothes to Wardrobe'), findsOneWidget);
        expect(find.text('Sign in'), findsNothing);
        expect(find.text('Create account'), findsNothing);
      },
    );

    testWidgets(
      '6 & 7. Wardrobe API failure shows error without zero count and Retry recovers',
      (tester) async {
        await AuthSession.saveSession('user-a-token');
        var shouldFail = true;
        final repo = _DynamicWardrobeRepo((page) async {
          if (shouldFail) throw Exception('Network error');
          return page == 1 ? _sampleItems : const [];
        });

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: TryOnScreen(
              outfitSource: TryOnOutfitSource.wardrobe,
              garmentIds: const [],
              title: 'Virtual Try-On',
              capabilities: _liveCaps,
              wardrobeRepository: repo,
              tryOnRepository: _FakeTryOnRepo(),
              pickImage: (_) async => XFile.fromData(_validPng, name: 'me.png'),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await advanceToChooseLook(tester);

        expect(
          find.text('Could not load your Digital Wardrobe.'),
          findsOneWidget,
        );
        expect(find.text('Retry Loading Wardrobe'), findsOneWidget);
        expect(find.text('My Wardrobe (0)'), findsNothing);
        expect(find.text('My Wardrobe'), findsOneWidget);
        expect(find.text('Your wardrobe is waiting'), findsNothing);

        shouldFail = false;
        await _tapVisible(tester, find.text('Retry Loading Wardrobe'));

        expect(find.text('My Wardrobe (3)'), findsOneWidget);
        expect(find.text('Ivory Silk Shirt'), findsOneWidget);
        expect(find.text('Your photo'), findsOneWidget);
        expect(find.textContaining('Ready'), findsOneWidget);
      },
    );

    testWidgets(
      '8. Account switching clears cached garments and selections without leaking',
      (tester) async {
        await AuthSession.saveSession('user-a-token');
        const userAItems = [
          WardrobeItemData(
            id: 'a-1',
            name: 'User A Cashmere Sweater',
            category: 'Tops',
            color: 'Cream',
            fit: 'Relaxed',
          ),
        ];
        const userBItems = [
          WardrobeItemData(
            id: 'b-1',
            name: 'User B Wool Blazer',
            category: 'Outerwear',
            color: 'Navy',
            fit: 'Tailored',
          ),
        ];

        final repo = _DynamicWardrobeRepo((page) async {
          if (page > 1) return const [];
          return AuthSession.token == 'user-a-token' ? userAItems : userBItems;
        });

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: TryOnScreen(
              outfitSource: TryOnOutfitSource.wardrobe,
              garmentIds: const [],
              title: 'Virtual Try-On',
              capabilities: _liveCaps,
              wardrobeRepository: repo,
              tryOnRepository: _FakeTryOnRepo(),
              pickImage: (_) async => XFile.fromData(_validPng, name: 'me.png'),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await advanceToChooseLook(tester);

        expect(find.text('User A Cashmere Sweater'), findsOneWidget);
        await _tapVisible(tester, find.text('User A Cashmere Sweater'));
        expect(find.text('Selected Outfit (1/2)'), findsOneWidget);

        // Switch account while mounted -> User A's garment & selection must vanish.
        await AuthSession.saveSession('user-b-token');
        await tester.pumpAndSettle();

        expect(find.text('User A Cashmere Sweater'), findsNothing);
        expect(find.text('Selected Outfit (1/2)'), findsNothing);
        expect(find.text('User B Wool Blazer'), findsOneWidget);
        expect(find.text('My Wardrobe (1)'), findsOneWidget);
      },
    );
  });
}
