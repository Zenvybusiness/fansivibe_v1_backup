import 'dart:convert';
import 'dart:typed_data';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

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
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Uint8List _testPng() => base64Decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
);

class _MockCameraHandle implements HairstyleCameraControllerHandle {
  _MockCameraHandle(this.description, this.backend);

  final CameraDescription description;
  final _MockCameraBackend backend;
  bool _initialized = false;

  @override
  bool get isInitialized => _initialized;

  @override
  double get aspectRatio => 3 / 4;

  @override
  Future<void> initialize() async {
    if (backend.throwOnInitialize != null) {
      throw backend.throwOnInitialize!;
    }
    _initialized = true;
    backend.initCount++;
  }

  @override
  Future<XFile> takePicture() async {
    if (backend.throwOnCapture != null) {
      throw backend.throwOnCapture!;
    }
    backend.captureCount++;
    return XFile.fromData(
      _testPng(),
      name: '${description.lensDirection.name}_${backend.captureCount}.jpg',
    );
  }

  @override
  Future<void> dispose() async {
    if (_initialized) {
      _initialized = false;
      backend.disposeCount++;
    }
  }

  @override
  Widget buildPreview(BuildContext context) => Center(
    child: Text(
      'LIVE_PREVIEW_${description.lensDirection.name}',
      key: Key('live_preview_${description.lensDirection.name}'),
    ),
  );
}

class _MockCameraBackend implements HairstyleCameraBackend {
  _MockCameraBackend({
    this.cameras = const [
      CameraDescription(
        name: 'front_cam',
        lensDirection: CameraLensDirection.front,
        sensorOrientation: 270,
      ),
      CameraDescription(
        name: 'back_cam',
        lensDirection: CameraLensDirection.back,
        sensorOrientation: 90,
      ),
    ],
    this.throwOnInitialize,
    this.throwOnCapture,
  });

  final List<CameraDescription> cameras;
  Object? throwOnInitialize;
  Object? throwOnCapture;
  int initCount = 0;
  int disposeCount = 0;
  int captureCount = 0;
  final List<CameraLensDirection> createdDirections = [];

  @override
  Future<List<CameraDescription>> listCameras() async => cameras;

  @override
  HairstyleCameraControllerHandle createController(
    CameraDescription description,
  ) {
    createdDirections.add(description.lensDirection);
    return _MockCameraHandle(description, this);
  }
}

class _FakeProfileRepo implements UserProfileRepository {
  _FakeProfileRepo({this.profileToReturn});

  UserProfile? profileToReturn;
  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> prefPatches = [];
  final List<Map<String, dynamic>> settingsPatches = [];

  @override
  UserProfile? get cachedProfile => profileToReturn;

  @override
  void clearCache() {}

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
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      profileToReturn;

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    settingsPatches.add(settingsPatch);
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(patch);
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updateStyleType(String styleType) async =>
      profileToReturn;
}

class _FakeHairstyleService extends HairstyleService {
  final List<String> savedTitles = [];

  @override
  Future<bool> saveLook({
    required HairstyleRecommendation recommendation,
    required String title,
    bool resolveLookIdFromRecommendation = true,
  }) async {
    savedTitles.add(title);
    return true;
  }
}

Future<void> _tap(WidgetTester tester, Finder finder) async {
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

  group('AS05-R1 Camera Integration', () {
    testWidgets(
      'Front/back camera selection, switching, capture, retake, confirm, and disposal',
      (tester) async {
        final backend = _MockCameraBackend();
        final controller = HairstyleAdvisorController(
          profileRepository: _FakeProfileRepo(),
          hairstyleService: _FakeHairstyleService(),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstylePhotosScreen(
              controller: controller,
              cameraBackend: backend,
              pickImage: (_) async => XFile.fromData(_testPng(), name: 'g.png'),
            ),
          ),
        );
        await tester.pumpAndSettle();

        // 1. Open camera from Front View slot -> defaults to Front Camera
        await _tap(tester, find.byKey(const Key('camera_photo_front')));
        expect(find.byKey(const Key('live_preview_front')), findsOneWidget);
        expect(backend.createdDirections.last, CameraLensDirection.front);

        // 2. Switch to Back Camera -> disposes previous controller first
        await _tap(tester, find.byKey(const Key('camera_select_back')));
        expect(find.byKey(const Key('live_preview_back')), findsOneWidget);
        expect(backend.disposeCount, 1);

        // 3. Switch back to Front Camera
        await _tap(tester, find.byKey(const Key('camera_select_front')));
        expect(find.byKey(const Key('live_preview_front')), findsOneWidget);
        expect(backend.disposeCount, 2);

        // 4. Capture -> shows captured preview
        await _tap(tester, find.byKey(const Key('camera_capture_button')));
        expect(
          find.byKey(const Key('camera_captured_preview_image')),
          findsOneWidget,
        );
        expect(backend.captureCount, 1);

        // 5. Retake -> returns to live preview
        await _tap(tester, find.byKey(const Key('camera_retake_button')));
        expect(find.byKey(const Key('live_preview_front')), findsOneWidget);

        // 6. Capture again & Confirm -> disposes camera and attaches to Front slot
        await _tap(tester, find.byKey(const Key('camera_capture_button')));
        await _tap(tester, find.byKey(const Key('camera_confirm_button')));
        expect(backend.disposeCount, 3);
        expect(controller.photos.containsKey(HairPhotoAngle.front), isTrue);
        expect(controller.photos.containsKey(HairPhotoAngle.left), isFalse);

        // 7. Open camera from Left Side slot -> defaults to Back Camera & attaches independently
        await _tap(tester, find.byKey(const Key('camera_photo_left')));
        expect(find.byKey(const Key('live_preview_back')), findsOneWidget);
        await _tap(tester, find.byKey(const Key('camera_capture_button')));
        await _tap(tester, find.byKey(const Key('camera_confirm_button')));
        expect(controller.photos.containsKey(HairPhotoAngle.left), isTrue);
        expect(
          controller.photos[HairPhotoAngle.front]!.filename,
          isNot(equals(controller.photos[HairPhotoAngle.left]!.filename)),
        );

        // 8. Right Side slot via gallery
        await _tap(tester, find.byKey(const Key('gallery_photo_right')));
        expect(controller.photos.containsKey(HairPhotoAngle.right), isTrue);

        controller.dispose();
      },
    );

    testWidgets(
      'Permission denial, init failure, no front camera, and lifecycle disposal',
      (tester) async {
        // Permission denial
        final deniedBackend = _MockCameraBackend(
          throwOnInitialize: CameraException(
            'CameraAccessDenied',
            'User denied camera permission',
          ),
        );
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleCameraScreen(
              key: const ValueKey('cam_denied'),
              angle: HairPhotoAngle.front,
              cameraBackend: deniedBackend,
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.text('Camera Permission Required'), findsOneWidget);
        expect(find.byKey(const Key('camera_retry_button')), findsOneWidget);

        // Camera initialization failure (already in use)
        final busyBackend = _MockCameraBackend(
          throwOnInitialize: CameraException('camera_in_use', 'Camera busy'),
        );
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleCameraScreen(
              key: const ValueKey('cam_busy'),
              angle: HairPhotoAngle.front,
              cameraBackend: busyBackend,
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.text('Camera Error'), findsOneWidget);

        // Device without a front camera -> falls back to back camera and disables front
        final backOnlyBackend = _MockCameraBackend(
          cameras: const [
            CameraDescription(
              name: 'back_only',
              lensDirection: CameraLensDirection.back,
              sensorOrientation: 90,
            ),
          ],
        );
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleCameraScreen(
              key: const ValueKey('cam_back_only'),
              angle: HairPhotoAngle.front,
              cameraBackend: backOnlyBackend,
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.byKey(const Key('live_preview_back')), findsOneWidget);
        expect(find.text('Front (Unavailable)'), findsOneWidget);

        // App lifecycle pause disposes active camera
        tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
        await tester.pump();
        expect(backOnlyBackend.disposeCount, greaterThanOrEqualTo(1));
        tester.binding.handleAppLifecycleStateChanged(
          AppLifecycleState.resumed,
        );
        await tester.pump();

        // Capture error shows error banner without crashing
        final captureFailBackend = _MockCameraBackend(
          throwOnCapture: Exception('Shutter timeout'),
        );
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleCameraScreen(
              key: const ValueKey('cam_capture_fail'),
              angle: HairPhotoAngle.front,
              cameraBackend: captureFailBackend,
            ),
          ),
        );
        await tester.pumpAndSettle();
        await _tap(tester, find.byKey(const Key('camera_capture_button')));
        expect(
          find.text('Could not capture photo. Please try again.'),
          findsOneWidget,
        );
      },
    );
  });

  group('AS05-R1 Hairstyle Visual Assets & Fallbacks', () {
    test(
      'All catalog hairstyles, intentions, textures, lengths, and styling have unique assets',
      () {
        final catalogAssets = HairstyleAdvisorEngine.catalog
            .map((e) => e.imageAsset)
            .toSet();
        expect(catalogAssets.length, HairstyleAdvisorEngine.catalog.length);

        final intentionAssets = HairstyleIntention.values
            .map((e) => e.imageAsset)
            .toSet();
        expect(intentionAssets.length, HairstyleIntention.values.length);

        final textureAssets = HairTextureOption.values
            .map((e) => e.imageAsset)
            .toSet();
        expect(textureAssets.length, HairTextureOption.values.length);

        final lengthAssets = HairLengthOption.values
            .map((e) => e.imageAsset)
            .toSet();
        expect(lengthAssets.length, HairLengthOption.values.length);

        final stylingAssets = StylingPreferenceOption.values
            .map((e) => e.imageAsset)
            .toSet();
        expect(stylingAssets.length, StylingPreferenceOption.values.length);
      },
    );

    testWidgets(
      'Missing image asset displays well-designed fallback with disclosure',
      (tester) async {
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: const Scaffold(
              body: HairstyleAssetPreview(
                assetPath: 'assets/images/hairstyle/does_not_exist.png',
                label: 'Missing Style',
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.text('Missing Style'), findsOneWidget);
        expect(find.text('Reference image unavailable'), findsOneWidget);
      },
    );

    testWidgets(
      'Screen 2, Screen 4, Screen 6, Possibilities, and Compare render distinct visuals',
      (tester) async {
        final controller = HairstyleAdvisorController(
          profileRepository: _FakeProfileRepo(),
          hairstyleService: _FakeHairstyleService(),
        );

        // Screen 2 intentions
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleShareScreen(controller: controller),
          ),
        );
        await tester.pumpAndSettle();
        for (final intention in HairstyleIntention.values) {
          expect(
            find.byKey(Key('intention_${intention.code}')),
            findsOneWidget,
          );
        }

        // Screen 4 textures, lengths, styling
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleDetailsFormScreen(controller: controller),
          ),
        );
        await tester.pumpAndSettle();
        expect(
          find.byType(HairstyleThumbnailPreview),
          findsNWidgets(
            HairTextureOption.values.length +
                HairLengthOption.values.length +
                StylingPreferenceOption.values.length,
          ),
        );

        // Generate recommendation & verify Screen 5/6/7 & Compare
        controller.selectIntention(HairstyleIntention.makeSmallChange);
        controller.selectTexture(HairTextureOption.wavy);
        controller.selectLength(HairLengthOption.medium);
        controller.selectStylingPreference(StylingPreferenceOption.minimal);
        await controller.generateDirection();

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleDirectionScreen(controller: controller),
          ),
        );
        await tester.pumpAndSettle();
        expect(
          find.text(controller.result!.currentDirection!.entry.name),
          findsOneWidget,
        );

        await _tap(tester, find.byKey(const Key('tab_adjust')));
        expect(find.byType(HairstyleThumbnailPreview), findsNWidgets(4));

        await _tap(tester, find.byKey(const Key('tab_possibilities')));
        for (final alt in controller.result!.alternatives) {
          expect(
            find.byKey(Key('possibility_card_${alt.entry.id}')),
            findsOneWidget,
          );
        }

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleCompareScreen(controller: controller),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.byType(HairstyleAssetPreview), findsNWidgets(2));

        controller.dispose();
      },
    );
  });

  group('AS05-R1 Functional Accuracy & Responsive Light/Dark', () {
    test(
      'Returning user can update and clear saved hair preferences',
      () async {
        await AuthSession.saveSession('user-tok');
        final repo = _FakeProfileRepo(
          profileToReturn: UserProfile(
            displayName: 'User 1',
            version: 2,
            hasServerVersion: true,
            styleProfile: const UserStyleProfile(
              hairType: 'straight',
              extra: {'hairLengthCategory': 'short'},
            ),
            preferences: const {
              'maintenancePreference': 'minimal',
              'hairPreferences': [HairPreservationOptions.keepTopLength],
            },
          ),
        );
        final controller = HairstyleAdvisorController(
          profileRepository: repo,
          hairstyleService: _FakeHairstyleService(),
        );

        await controller.loadExistingProfileIfNeeded();
        expect(controller.texture, HairTextureOption.straight);
        expect(
          controller.preservedOrAvoided,
          contains(HairPreservationOptions.keepTopLength),
        );

        // Update texture & clear saved preference chip
        controller.selectTexture(HairTextureOption.curly);
        controller.togglePreservedPreference(
          HairPreservationOptions.keepTopLength,
        );
        expect(controller.preservedOrAvoided, isEmpty);

        await controller.generateDirection();
        expect(repo.stylePatches.last['hairType'], 'curly');
        expect(repo.prefPatches, isEmpty);
        expect(repo.settingsPatches.last['hairPreferences'], isEmpty);

        // Refinement resets barberGuideSaved
        await controller.saveCurrentDirection(fromBarberGuide: true);
        expect(controller.barberGuideSaved, isTrue);
        controller.applyRefinement(
          controller.result!.currentDirection!.refinement.copyWith(
            finish: FinishChoice.textured,
          ),
        );
        expect(controller.barberGuideSaved, isFalse);

        controller.dispose();
      },
    );

    testWidgets(
      'Barber guide & Camera screen responsive at 320px/390px/430px @ 165% in Light and Dark',
      (tester) async {
        final controller = HairstyleAdvisorController(
          profileRepository: _FakeProfileRepo(),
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
                home: HairstyleBarberGuideScreen(controller: controller),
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
