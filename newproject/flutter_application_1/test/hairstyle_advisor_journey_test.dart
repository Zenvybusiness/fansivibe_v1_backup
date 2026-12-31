import 'dart:convert';
import 'dart:typed_data';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_engine.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_service.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_barber_guide_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_camera_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_compare_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_details_form_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_direction_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_photos_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_share_screen.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Uint8List _testPng() => base64Decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
);

class _FakeProfileRepository implements UserProfileRepository {
  _FakeProfileRepository({this.profileToReturn});

  UserProfile? profileToReturn;
  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> prefPatches = [];
  bool failUpdates = false;
  bool cacheCleared = false;

  @override
  UserProfile? get cachedProfile => profileToReturn;

  @override
  void clearCache() {
    cacheCleared = true;
  }

  @override
  void clearPendingEdits() {}

  @override
  Future<bool> deleteAccount() async => false;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async =>
      profileToReturn;

  @override
  Map<String, dynamic> get pendingEdits => const {};

  @override
  void recordPendingEdit({required String field, required value}) {}

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async {
    prefPatches.add(patch);
    if (failUpdates) return null;
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      profileToReturn;

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async => profileToReturn;

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(patch);
    if (failUpdates) return null;
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updateStyleType(String styleType) async =>
      profileToReturn;
}

class _FakeHairstyleService extends HairstyleService {
  _FakeHairstyleService({this.saveResult = true});

  bool saveResult;
  final List<String> savedTitles = [];

  @override
  Future<bool> saveLook({
    required HairstyleRecommendation recommendation,
    required String title,
    bool resolveLookIdFromRecommendation = true,
  }) async {
    savedTitles.add(title);
    return saveResult;
  }
}

class _FakeCameraHandle implements HairstyleCameraControllerHandle {
  _FakeCameraHandle(this.description);

  final CameraDescription description;
  bool _initialized = false;

  @override
  bool get isInitialized => _initialized;

  @override
  double get aspectRatio => 3 / 4;

  @override
  Future<void> initialize() async {
    _initialized = true;
  }

  @override
  Future<XFile> takePicture() async =>
      XFile.fromData(_testPng(), name: 'captured_${description.name}.jpg');

  @override
  Future<void> dispose() async {
    _initialized = false;
  }

  @override
  Widget buildPreview(BuildContext context) =>
      Center(child: Text('Preview:${description.lensDirection.name}'));
}

class _FakeCameraBackend implements HairstyleCameraBackend {
  @override
  Future<List<CameraDescription>> listCameras() async => const [
    CameraDescription(
      name: 'front',
      lensDirection: CameraLensDirection.front,
      sensorOrientation: 270,
    ),
    CameraDescription(
      name: 'back',
      lensDirection: CameraLensDirection.back,
      sensorOrientation: 90,
    ),
  ];

  @override
  HairstyleCameraControllerHandle createController(
    CameraDescription description,
  ) => _FakeCameraHandle(description);
}

GoRouter _buildJourneyRouter({
  required HairstyleAdvisorController controller,
  Future<XFile?> Function(ImageSource source)? pickImage,
  HairstyleCameraBackend? cameraBackend,
  String initialLocation = '/stylist/hairstyle',
}) {
  return GoRouter(
    initialLocation: initialLocation,
    routes: [
      GoRoute(
        path: '/stylist',
        name: RouteNames.stylist,
        builder: (_, __) =>
            const Scaffold(body: Center(child: Text('Stylist'))),
        routes: [
          GoRoute(
            path: 'hairstyle',
            name: RouteNames.hairstyle,
            builder: (_, __) => HairstyleShareScreen(controller: controller),
            routes: [
              GoRoute(
                path: 'photos',
                name: RouteNames.hairstylePhotos,
                builder: (_, __) => HairstylePhotosScreen(
                  controller: controller,
                  pickImage:
                      pickImage ??
                      (_) async => XFile.fromData(_testPng(), name: 'hair.png'),
                  cameraBackend: cameraBackend ?? _FakeCameraBackend(),
                ),
              ),
              GoRoute(
                path: 'details-form',
                name: RouteNames.hairstyleDetailsForm,
                builder: (_, __) =>
                    HairstyleDetailsFormScreen(controller: controller),
              ),
              GoRoute(
                path: 'direction',
                name: RouteNames.hairstyleDirection,
                builder: (_, __) =>
                    HairstyleDirectionScreen(controller: controller),
              ),
              GoRoute(
                path: 'compare',
                name: RouteNames.hairstyleCompare,
                builder: (_, __) =>
                    HairstyleCompareScreen(controller: controller),
              ),
              GoRoute(
                path: 'barber-guide',
                name: RouteNames.hairstyleBarberGuide,
                builder: (_, __) =>
                    HairstyleBarberGuideScreen(controller: controller),
              ),
            ],
          ),
        ],
      ),
    ],
  );
}

Future<void> _tapVisible(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pumpAndSettle();
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  group('HairstyleAdvisorEngine', () {
    test('preserves protected preferences and detects conflicts', () {
      final result = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.minimal,
        preservedOrAvoided: const {
          HairPreservationOptions.keepTopLength,
          HairPreservationOptions.avoidVeryShortSides,
        },
      );

      expect(
        result.currentDirection!.refinement.topLength,
        isNot(TopLengthChoice.shorter),
      );
      expect(
        result.currentDirection!.refinement.sideTransition,
        isNot(SideTransitionChoice.highTaper),
      );

      final conflict = HairstyleAdvisorEngine.detectConflict(
        requested: const HairstyleRefinement(
          topLength: TopLengthChoice.shorter,
        ),
        preservedOrAvoided: const {HairPreservationOptions.keepTopLength},
      );
      expect(conflict, isNotNull);
      expect(
        conflict!.protectedPreference,
        HairPreservationOptions.keepTopLength,
      );
    });

    test('returns limitation note when all inputs are missing', () {
      final result = HairstyleAdvisorEngine.recommend(
        texture: null,
        currentLength: null,
        stylingPreference: null,
        preservedOrAvoided: const {},
      );
      expect(result.hasReliableRecommendation, isFalse);
      expect(result.limitationNote, isNotNull);
    });
  });

  group('Personalization & Account Isolation', () {
    test(
      'reuses returning user profile and updates preferences on confirm',
      () async {
        await AuthSession.saveSession('tok-user-a');
        final repo = _FakeProfileRepository(
          profileToReturn: UserProfile(
            displayName: 'User A',
            version: 3,
            hasServerVersion: true,
            styleProfile: const UserStyleProfile(
              faceShape: 'oval',
              hairType: 'wavy',
              extra: {'hairLengthCategory': 'medium'},
            ),
            preferences: const {
              'maintenancePreference': 'minimal',
              'hairPreferences': [HairPreservationOptions.keepTopLength],
            },
            settings: const {
              'hairstyleAdvisor': {'hairStylingEffort': 'minimal'},
            },
          ),
        );
        final controller = HairstyleAdvisorController(
          profileRepository: repo,
          hairstyleService: _FakeHairstyleService(),
        );

        await controller.loadExistingProfileIfNeeded();
        expect(controller.texture, HairTextureOption.wavy);
        expect(controller.currentLength, HairLengthOption.medium);
        expect(controller.stylingPreference, StylingPreferenceOption.minimal);
        expect(
          controller.preservedOrAvoided,
          contains(HairPreservationOptions.keepTopLength),
        );
        expect(
          controller.knownFromProfile,
          containsAll(['texture', 'length', 'styling']),
        );

        // Update length and generate direction
        controller.selectLength(HairLengthOption.long);
        await controller.generateDirection();

        expect(repo.stylePatches, isNotEmpty);
        expect(repo.stylePatches.last['hairLengthCategory'], 'long');
        expect(
          controller.profileSyncMessage,
          contains('saved to your profile'),
        );

        controller.dispose();
      },
    );

    test(
      'guest user never writes to remote profile and discloses session-only',
      () async {
        final repo = _FakeProfileRepository();
        final service = _FakeHairstyleService();
        final controller = HairstyleAdvisorController(
          profileRepository: repo,
          hairstyleService: service,
        );

        controller.selectTexture(HairTextureOption.straight);
        controller.selectLength(HairLengthOption.short);
        controller.selectStylingPreference(StylingPreferenceOption.minimal);
        await controller.generateDirection();

        expect(repo.stylePatches, isEmpty);
        expect(repo.prefPatches, isEmpty);
        expect(controller.profileSyncMessage, contains('Session-only'));

        final savedRemotely = await controller.saveCurrentDirection();
        expect(savedRemotely, isFalse);
        expect(service.savedTitles, isEmpty);
        expect(
          controller.saveStatusMessage,
          contains('Saved for this session'),
        );

        controller.dispose();
      },
    );

    test(
      'account switching clears private state and attached photos',
      () async {
        await AuthSession.saveSession('tok-user-1');
        final repo = _FakeProfileRepository();
        final controller = HairstyleAdvisorController(
          profileRepository: repo,
          hairstyleService: _FakeHairstyleService(),
        );

        controller.setPhoto(HairPhotoAngle.front, _testPng(), 'front.png');
        controller.selectTexture(HairTextureOption.curly);
        expect(controller.photos.length, 1);

        await AuthSession.saveSession('tok-user-2');

        expect(controller.photos, isEmpty);
        expect(controller.texture, isNull);
        expect(repo.cacheCleared, isTrue);

        controller.dispose();
      },
    );
  });

  group('Complete Customer Journey Widget Tests', () {
    testWidgets(
      'Share -> Upload Photos -> Hair Details -> Direction -> Adjust Conflict -> Possibilities -> Compare -> Barber Guide -> Done',
      (tester) async {
        await AuthSession.saveSession('tok-journey');
        final repo = _FakeProfileRepository();
        final service = _FakeHairstyleService(saveResult: true);
        final controller = HairstyleAdvisorController(
          profileRepository: repo,
          hairstyleService: service,
        );

        final router = _buildJourneyRouter(
          controller: controller,
          pickImage: (source) async => XFile.fromData(
            _testPng(),
            name: source == ImageSource.camera ? 'cam.png' : 'gal.png',
          ),
        );

        await tester.pumpWidget(
          MaterialApp.router(
            theme: FansivibeTheme.lightTheme,
            routerConfig: router,
          ),
        );
        await tester.pumpAndSettle();

        // Screen 2: Share Current Hair (no skip / explore-without-details)
        expect(
          find.text('How would you like to share your current hair?'),
          findsOneWidget,
        );
        expect(find.textContaining('Explore without'), findsNothing);
        expect(find.textContaining('Skip personal'), findsNothing);

        await _tapVisible(
          tester,
          find.byKey(const Key('share_add_photos_card')),
        );

        // Screen 3: Upload Current Hair Photos
        expect(find.text('Add your current hair photos'), findsOneWidget);
        expect(find.textContaining('Skip'), findsNothing);

        // Continue disabled until front photo provided
        final continueBtn = tester.widget<FilledButton>(
          find.descendant(
            of: find.byKey(const Key('photos_continue_button')),
            matching: find.byType(FilledButton),
          ),
        );
        expect(continueBtn.onPressed, isNull);

        // Capture Front via live Camera screen & Left via Gallery
        await _tapVisible(tester, find.byKey(const Key('camera_photo_front')));
        expect(find.byKey(const Key('camera_capture_button')), findsOneWidget);
        await _tapVisible(
          tester,
          find.byKey(const Key('camera_capture_button')),
        );
        await _tapVisible(
          tester,
          find.byKey(const Key('camera_confirm_button')),
        );
        expect(find.byKey(const Key('replace_photo_front')), findsOneWidget);

        await _tapVisible(tester, find.byKey(const Key('gallery_photo_left')));
        expect(find.byKey(const Key('remove_photo_left')), findsOneWidget);

        // Remove left photo
        await _tapVisible(tester, find.byKey(const Key('remove_photo_left')));
        expect(find.byKey(const Key('gallery_photo_left')), findsOneWidget);

        // Continue -> Screen 4
        await _tapVisible(
          tester,
          find.byKey(const Key('photos_continue_button')),
        );

        // Screen 4: Tell Us About Your Hair
        expect(find.text('Tell us about your hair'), findsOneWidget);
        expect(find.text('1 current hair photo attached'), findsOneWidget);

        await _tapVisible(tester, find.byKey(const Key('texture_Wavy')));
        await _tapVisible(tester, find.byKey(const Key('length_Medium')));
        await _tapVisible(tester, find.byKey(const Key('styling_minimal')));
        await _tapVisible(
          tester,
          find.byKey(
            const Key('preserve_chip_${HairPreservationOptions.keepTopLength}'),
          ),
        );

        await _tapVisible(
          tester,
          find.byKey(const Key('show_my_direction_button')),
        );

        // Screen 5: Your Hairstyle Direction
        expect(find.text('Your Hairstyle Direction'), findsOneWidget);
        expect(find.text('Why this direction'), findsOneWidget);

        // Switch to Adjust tab (Screen 6) & trigger protected preference conflict
        await _tapVisible(tester, find.byKey(const Key('tab_adjust')));
        expect(find.text('Adjust Your Hairstyle'), findsOneWidget);

        await _tapVisible(tester, find.byKey(const Key('adjust_top_Shorter')));
        expect(
          find.byKey(const Key('refinement_conflict_banner')),
          findsOneWidget,
        );

        // Keep top current instead of relaxing constraint
        await _tapVisible(
          tester,
          find.byKey(const Key('adjust_top_Keep Current')),
        );
        expect(
          find.byKey(const Key('refinement_conflict_banner')),
          findsNothing,
        );
        await _tapVisible(
          tester,
          find.byKey(const Key('update_direction_button')),
        );

        // Back on Direction tab -> go to Possibilities tab (Screen 7)
        await _tapVisible(tester, find.byKey(const Key('tab_possibilities')));
        expect(find.text('Explore Other Directions'), findsOneWidget);

        await _tapVisible(
          tester,
          find.byKey(const Key('compare_styles_button')),
        );

        // Screen 9: Compare Hairstyles
        expect(find.text('Compare Hairstyles'), findsOneWidget);
        await _tapVisible(
          tester,
          find.byKey(const Key('compare_option_alternative')),
        );
        await _tapVisible(
          tester,
          find.byKey(const Key('use_this_direction_button')),
        );

        // Back on Screen 5 -> Get Barber Guide (Screen 8)
        expect(find.text('Your Hairstyle Direction'), findsOneWidget);
        await _tapVisible(
          tester,
          find.byKey(const Key('get_barber_guide_button')),
        );

        // Screen 8: Your Barber Guide
        expect(find.text('Instructions for Your Barber'), findsOneWidget);
        await _tapVisible(
          tester,
          find.byKey(const Key('barber_guide_save_button')),
        );
        expect(service.savedTitles, isNotEmpty);
        expect(
          find.textContaining('haircut not yet marked completed'),
          findsOneWidget,
        );

        await _tapVisible(
          tester,
          find.byKey(const Key('barber_guide_done_button')),
        );
        expect(find.text('Stylist'), findsOneWidget);

        controller.dispose();
      },
    );

    testWidgets('Photo picker failure shows error without crashing', (
      tester,
    ) async {
      final controller = HairstyleAdvisorController(
        profileRepository: _FakeProfileRepository(),
        hairstyleService: _FakeHairstyleService(),
      );
      final router = _buildJourneyRouter(
        controller: controller,
        initialLocation: '/stylist/hairstyle/photos',
        pickImage: (_) async => throw Exception('Camera permission error'),
      );

      await tester.pumpWidget(
        MaterialApp.router(
          theme: FansivibeTheme.lightTheme,
          routerConfig: router,
        ),
      );
      await tester.pumpAndSettle();

      await _tapVisible(tester, find.byKey(const Key('gallery_photo_front')));
      expect(
        find.text('Could not load the selected photo. Please try again.'),
        findsOneWidget,
      );
      controller.dispose();
    });

    testWidgets(
      'Responsive layouts at 320px, 390px, 430px with 165% text scale in Light and Dark themes',
      (tester) async {
        final controller = HairstyleAdvisorController(
          profileRepository: _FakeProfileRepository(),
          hairstyleService: _FakeHairstyleService(),
        );
        controller.selectTexture(HairTextureOption.wavy);
        controller.selectLength(HairLengthOption.medium);
        controller.selectStylingPreference(StylingPreferenceOption.minimal);
        await controller.generateDirection();

        for (final width in [320.0, 390.0, 430.0]) {
          for (final theme in [
            FansivibeTheme.lightTheme,
            FansivibeTheme.darkTheme,
          ]) {
            tester.view.physicalSize = Size(width, 844);
            tester.view.devicePixelRatio = 1.0;

            await tester.pumpWidget(
              MaterialApp(
                theme: theme,
                builder: (context, child) => MediaQuery(
                  data: MediaQuery.of(
                    context,
                  ).copyWith(textScaler: const TextScaler.linear(1.65)),
                  child: child!,
                ),
                home: HairstyleDirectionScreen(controller: controller),
              ),
            );
            await tester.pumpAndSettle();
            expect(tester.takeException(), isNull);
          }
        }

        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
        controller.dispose();
      },
    );
  });
}
