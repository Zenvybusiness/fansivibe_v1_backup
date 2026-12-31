import 'dart:convert';
import 'dart:typed_data';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_engine.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_service.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_camera_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_details_form_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_direction_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_photos_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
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
  final List<Map<String, dynamic>> settingsPatches = [];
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
    prefPatches.add(Map<String, dynamic>.from(patch));
    if (failUpdates) return null;
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      profileToReturn;

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    settingsPatches.add(Map<String, dynamic>.from(settingsPatch));
    if (failUpdates) return null;
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(Map<String, dynamic>.from(patch));
    if (failUpdates) return null;
    return profileToReturn;
  }

  @override
  Future<UserProfile?> updateStyleType(String styleType) async =>
      profileToReturn;
}

class _CapturingHairstyleService extends HairstyleService {
  _CapturingHairstyleService({this.saveResult = true});

  bool saveResult;
  final List<HairstyleRecommendation> savedRecommendations = [];
  final List<String> savedTitles = [];

  @override
  Future<bool> saveLook({
    required HairstyleRecommendation recommendation,
    required String title,
    bool resolveLookIdFromRecommendation = true,
  }) async {
    savedRecommendations.add(recommendation);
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

  group('AS05-R3 Recommendation Engine', () {
    test('hard exclusions are never overridden by ranking', () {
      // Avoid very short sides must exclude brushed_up_undercut everywhere
      final noShortSides = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.high,
        preservedOrAvoided: {HairPreservationOptions.avoidVeryShortSides},
        intention: HairstyleIntention.trySomethingNew,
      );
      expect(noShortSides.currentDirection!.entry.hasVeryShortSides, isFalse);
      expect(
        noShortSides.alternatives.every((a) => !a.entry.hasVeryShortSides),
        isTrue,
      );

      // Avoid daily styling must exclude requiresDailyStyling styles
      final noDaily = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.straight,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.high,
        preservedOrAvoided: {HairPreservationOptions.avoidDailyStyling},
        intention: HairstyleIntention.prepareForOccasion,
      );
      expect(noDaily.currentDirection!.entry.requiresDailyStyling, isFalse);
      expect(
        noDaily.alternatives.every((a) => !a.entry.requiresDailyStyling),
        isTrue,
      );

      // Avoid high maintenance must exclude isHighMaintenance styles
      final noHighMaint = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.long,
        stylingPreference: StylingPreferenceOption.high,
        preservedOrAvoided: {HairPreservationOptions.avoidHighMaintenance},
        intention: HairstyleIntention.trySomethingNew,
      );
      expect(noHighMaint.currentDirection!.entry.isHighMaintenance, isFalse);
      expect(
        noHighMaint.alternatives.every((a) => !a.entry.isHighMaintenance),
        isTrue,
      );

      // Keep top length must exclude shorter-top styles like textured_crop
      final keepTop = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.straight,
        currentLength: HairLengthOption.short,
        stylingPreference: StylingPreferenceOption.minimal,
        preservedOrAvoided: {HairPreservationOptions.keepTopLength},
        intention: HairstyleIntention.checkReference,
      );
      expect(
        keepTop.currentDirection!.refinement.topLength,
        isNot(TopLengthChoice.shorter),
      );
      expect(keepTop.currentDirection!.entry.id, isNot('textured_crop'));
    });

    test('each recommendation input independently changes the result', () {
      // Texture change: straight vs curly
      final straight = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.straight,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.minimal,
        preservedOrAvoided: const {},
      );
      final curly = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.curly,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.minimal,
        preservedOrAvoided: const {},
      );
      expect(
        curly.currentDirection!.entry.id,
        isNot(straight.currentDirection!.entry.id),
      );
      expect(curly.currentDirection!.entry.id, 'curly_fringe');

      // Length change: veryShort vs long
      final veryShort = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.veryShort,
        stylingPreference: StylingPreferenceOption.moderate,
        preservedOrAvoided: const {},
      );
      final longHair = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.long,
        stylingPreference: StylingPreferenceOption.moderate,
        preservedOrAvoided: const {},
      );
      expect(
        veryShort.currentDirection!.entry.id,
        isNot(longHair.currentDirection!.entry.id),
      );

      // Styling preference change: minimal vs high
      final minimal = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.minimal,
        preservedOrAvoided: const {},
      );
      final high = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.high,
        preservedOrAvoided: const {},
      );
      expect(
        minimal.currentDirection!.entry.id,
        isNot(high.currentDirection!.entry.id),
      );

      // Intention change: makeSmallChange vs trySomethingNew
      final smallChange = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.moderate,
        preservedOrAvoided: const {},
        intention: HairstyleIntention.makeSmallChange,
      );
      final tryNew = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.moderate,
        preservedOrAvoided: const {},
        intention: HairstyleIntention.trySomethingNew,
      );
      expect(
        smallChange.currentDirection!.entry.id,
        isNot(tryNew.currentDirection!.entry.id),
      );

      // Custom notes influence recommendation & reasoning
      final withNote = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.wavy,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.moderate,
        preservedOrAvoided: const {},
        customNotes: 'Looking for a classic side part',
      );
      expect(withNote.currentDirection!.entry.id, 'side_part');
      expect(
        withNote.currentDirection!.whyThisDirection.any(
          (line) => line.contains('classic side part'),
        ),
        isTrue,
      );
    });

    test(
      'handles insufficient evidence and all-excluded conflicts honestly',
      () {
        // All notSure and null styling -> insufficient evidence
        final uncertain = HairstyleAdvisorEngine.recommend(
          texture: HairTextureOption.notSure,
          currentLength: HairLengthOption.notSure,
          stylingPreference: null,
          preservedOrAvoided: const {},
        );
        expect(uncertain.hasReliableRecommendation, isFalse);
        expect(uncertain.limitationNote, isNotNull);
        expect(
          uncertain.unknownInfo.any((u) => u.contains('Face shape')),
          isTrue,
        );

        // Conflicting hard constraints: coily + veryShort + keepTopLength
        final conflicted = HairstyleAdvisorEngine.recommend(
          texture: HairTextureOption.coily,
          currentLength: HairLengthOption.veryShort,
          stylingPreference: StylingPreferenceOption.minimal,
          preservedOrAvoided: {HairPreservationOptions.keepTopLength},
        );
        expect(conflicted.hasReliableRecommendation, isFalse);
        expect(conflicted.limitationNote, isNotNull);
      },
    );
  });

  group('AS05-R3 Profile Lifecycle & Persistence', () {
    test(
      'new user, partial profile, complete profile, and cleared values',
      () async {
        await AuthSession.saveSession('user-a');

        // 1. New user with empty profile
        final newRepo = _FakeProfileRepository(
          profileToReturn: UserProfile.empty,
        );
        final newCtrl = HairstyleAdvisorController(
          profileRepository: newRepo,
          hairstyleService: _CapturingHairstyleService(),
        );
        await newCtrl.loadExistingProfileIfNeeded();
        expect(newCtrl.texture, isNull);
        expect(newCtrl.currentLength, isNull);
        expect(newCtrl.stylingPreference, isNull);
        expect(newCtrl.knownFromProfile, isEmpty);
        newCtrl.dispose();

        // 2. Partial profile: only hairType known
        final partialRepo = _FakeProfileRepository(
          profileToReturn: const UserProfile(
            displayName: 'Partial',
            styleProfile: UserStyleProfile(hairType: 'wavy'),
            version: 3,
          ),
        );
        final partialCtrl = HairstyleAdvisorController(
          profileRepository: partialRepo,
          hairstyleService: _CapturingHairstyleService(),
        );
        await partialCtrl.loadExistingProfileIfNeeded();
        expect(partialCtrl.texture, HairTextureOption.wavy);
        expect(partialCtrl.currentLength, isNull);
        expect(partialCtrl.stylingPreference, isNull);
        expect(partialCtrl.knownFromProfile, {'texture'});
        partialCtrl.dispose();

        // 3. Complete profile with settings['hairPreferences'] & expectedVersion
        final fullRepo = _FakeProfileRepository(
          profileToReturn: const UserProfile(
            displayName: 'Complete',
            styleProfile: UserStyleProfile(
              hairType: 'curly',
              faceShape: 'oval',
              extra: {'hairLengthCategory': 'medium'},
            ),
            preferences: {'maintenancePreference': 'moderate'},
            settings: {
              'hairPreferences': [HairPreservationOptions.keepTopLength],
            },
            version: 7,
          ),
        );
        final fullCtrl = HairstyleAdvisorController(
          profileRepository: fullRepo,
          hairstyleService: _CapturingHairstyleService(),
        );
        await fullCtrl.loadExistingProfileIfNeeded();
        expect(fullCtrl.texture, HairTextureOption.curly);
        expect(fullCtrl.currentLength, HairLengthOption.medium);
        expect(fullCtrl.stylingPreference, StylingPreferenceOption.moderate);
        expect(fullCtrl.preservedOrAvoided, {
          HairPreservationOptions.keepTopLength,
        });

        // Clear preferences and switch texture to notSure (must not overwrite hairType with not_sure)
        fullCtrl.togglePreservedPreference(
          HairPreservationOptions.keepTopLength,
        );
        fullCtrl.selectTexture(HairTextureOption.notSure);
        await fullCtrl.generateDirection();

        expect(fullRepo.stylePatches.last['expectedVersion'], 7);
        expect(fullRepo.stylePatches.last.containsKey('hairType'), isFalse);
        expect(fullRepo.stylePatches.last['hairLengthCategory'], 'medium');
        expect(fullRepo.settingsPatches.last['hairPreferences'], isEmpty);
        fullCtrl.dispose();
      },
    );

    test('rememberDetails=false keeps updates session-only', () async {
      await AuthSession.saveSession('user-b');
      final repo = _FakeProfileRepository(profileToReturn: UserProfile.empty);
      final ctrl = HairstyleAdvisorController(
        profileRepository: repo,
        hairstyleService: _CapturingHairstyleService(),
      );
      ctrl.selectTexture(HairTextureOption.straight);
      ctrl.selectLength(HairLengthOption.short);
      ctrl.selectStylingPreference(StylingPreferenceOption.minimal);
      ctrl.setRememberDetails(false);

      await ctrl.generateDirection();
      expect(repo.stylePatches, isEmpty);
      expect(repo.prefPatches, isEmpty);
      expect(repo.settingsPatches, isEmpty);
      expect(ctrl.profileSyncMessage, contains('session only'));
      ctrl.dispose();
    });

    test('account switch clears all private state and photos', () async {
      await AuthSession.saveSession('acc-1');
      final repo = _FakeProfileRepository(profileToReturn: UserProfile.empty);
      final ctrl = HairstyleAdvisorController(
        profileRepository: repo,
        hairstyleService: _CapturingHairstyleService(),
      );
      ctrl.setPhoto(HairPhotoAngle.front, _testPng(), 'front.png');
      ctrl.selectTexture(HairTextureOption.wavy);
      ctrl.selectLength(HairLengthOption.medium);
      ctrl.selectStylingPreference(StylingPreferenceOption.moderate);
      ctrl.setCustomNotes('My private note');
      await ctrl.generateDirection();

      await AuthSession.saveSession('acc-2');
      expect(ctrl.photos, isEmpty);
      expect(ctrl.texture, isNull);
      expect(ctrl.currentLength, isNull);
      expect(ctrl.stylingPreference, isNull);
      expect(ctrl.customNotes, isEmpty);
      expect(ctrl.result, isNull);
      expect(repo.cacheCleared, isTrue);
      ctrl.dispose();
    });
  });

  group('AS05-R3 Refinement, Comparison, Save & Reopen', () {
    test(
      'refinement updates reasons/tradeOffs and comparison preserves previous direction',
      () async {
        await AuthSession.saveSession('user-c');
        final service = _CapturingHairstyleService(saveResult: true);
        final ctrl = HairstyleAdvisorController(
          profileRepository: _FakeProfileRepository(
            profileToReturn: UserProfile.empty,
          ),
          hairstyleService: service,
        );

        ctrl.selectTexture(HairTextureOption.wavy);
        ctrl.selectLength(HairLengthOption.medium);
        ctrl.selectStylingPreference(StylingPreferenceOption.moderate);
        await ctrl.generateDirection();

        final initialId = ctrl.result!.currentDirection!.entry.id;
        final applied = ctrl.applyRefinement(
          const HairstyleRefinement(
            topLength: TopLengthChoice.slightlyLonger,
            sideTransition: SideTransitionChoice.highTaper,
            neckline: NecklineChoice.clean,
            finish: FinishChoice.defined,
          ),
        );
        expect(applied, isTrue);
        expect(
          ctrl.result!.currentDirection!.tradeOffs.any(
            (t) => t.contains('High taper grows out visibly faster'),
          ),
          isTrue,
        );

        // Promote an alternative -> previous currentDirection stays in alternatives
        final alt = ctrl.result!.alternatives.first;
        ctrl.useDirection(alt);
        expect(ctrl.result!.currentDirection!.entry.id, alt.entry.id);
        expect(
          ctrl.result!.alternatives.any((a) => a.entry.id == initialId),
          isTrue,
        );

        // Save from barber guide preserves rich snapshot without matchScore
        final saved = await ctrl.saveCurrentDirection(fromBarberGuide: true);
        expect(saved, isTrue);
        expect(ctrl.barberGuideSaved, isTrue);
        final json = service.savedRecommendations.single.toJson();
        expect(json.containsKey('matchScore'), isFalse);
        expect(json['haircutCompleted'], isFalse);
        expect(json['barberGuide'], isA<Map<String, dynamic>>());
        expect(json['refinement'], isA<Map<String, dynamic>>());

        // Failure on authenticated save does not falsely mark saved
        service.saveResult = false;
        ctrl.selectTexture(HairTextureOption.straight);
        await ctrl.generateDirection();
        final failedSave = await ctrl.saveCurrentDirection(
          fromBarberGuide: true,
        );
        expect(failedSave, isFalse);
        expect(ctrl.barberGuideSaved, isFalse);
        expect(ctrl.saveStatusMessage, contains('remote save unavailable'));
        ctrl.dispose();
      },
    );

    testWidgets(
      'SavedLookDetailsScreen reopens saved hairstyle and barber guide',
      (tester) async {
        final look = SavedLookItem(
          id: 'look-hair-1',
          lookId: 'soft_taper',
          title: 'Soft Taper',
          sourceContext: 'hairstyle',
          snapshot: {
            'id': 'soft_taper',
            'name': 'Soft Taper',
            'description': 'Keep the top. Refine the sides.',
            'overallAppearance': 'Natural length on top with a gradual taper.',
            'refinement': {
              'topLengthLabel': 'Keep Current',
              'sideTransitionLabel': 'Low Taper',
              'necklineLabel': 'Natural',
              'finishLabel': 'Natural',
            },
            'barberGuide': {
              'instructions': ['Keep the requested top length.'],
              'hairCharacteristics': ['Texture: Wavy'],
              'preservedPreferences': ['Keep my top length'],
              'maintenanceGuidance': 'Low-Medium • Trim every 4–5 weeks',
              'stylingRoutine': 'Towel-dry and apply a light cream.',
              'confirmWithBarber': ['Crown growth direction.'],
            },
          },
          createdAt: DateTime(2026, 12, 19),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: look),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('HAIRSTYLE LOOK'), findsOneWidget);
        expect(find.text('Instructions for Your Barber'), findsOneWidget);
        expect(find.text('• Keep the requested top length.'), findsOneWidget);
        expect(find.text('Top: Keep Current'), findsOneWidget);
        expect(find.text('Confirm With Your Barber'), findsOneWidget);
        expect(
          find.text('No garment items recorded in this saved look.'),
          findsNothing,
        );
      },
    );
  });

  group('AS05-R3 Camera, Gallery & Responsive Light/Dark', () {
    testWidgets('camera front/back switch and gallery photo workflow', (
      tester,
    ) async {
      final ctrl = HairstyleAdvisorController(
        profileRepository: _FakeProfileRepository(
          profileToReturn: UserProfile.empty,
        ),
        hairstyleService: _CapturingHairstyleService(),
      );

      final router = GoRouter(
        initialLocation: '/photos',
        routes: [
          GoRoute(
            path: '/photos',
            name: RouteNames.hairstylePhotos,
            builder: (_, __) => HairstylePhotosScreen(
              controller: ctrl,
              pickImage: (_) async =>
                  XFile.fromData(_testPng(), name: 'gal.png'),
              cameraBackend: _FakeCameraBackend(),
            ),
          ),
          GoRoute(
            path: '/details',
            name: RouteNames.hairstyleDetailsForm,
            builder: (_, __) => HairstyleDetailsFormScreen(controller: ctrl),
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

      // Open camera on Front View, switch to Back camera, capture & confirm
      await tester.ensureVisible(find.byKey(const Key('camera_photo_front')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('camera_photo_front')));
      await tester.pumpAndSettle();
      expect(find.text('Preview:front'), findsOneWidget);

      await tester.tap(find.byKey(const Key('camera_select_back')));
      await tester.pumpAndSettle();
      expect(find.text('Preview:back'), findsOneWidget);

      await tester.tap(find.byKey(const Key('camera_capture_button')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('camera_confirm_button')));
      await tester.pumpAndSettle();
      expect(ctrl.hasRequiredFrontPhoto, isTrue);

      // Add optional Left Side via gallery
      await tester.ensureVisible(find.byKey(const Key('gallery_photo_left')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('gallery_photo_left')));
      await tester.pumpAndSettle();
      expect(ctrl.photos.length, 2);

      // Remove Left Side
      await tester.ensureVisible(find.byKey(const Key('remove_photo_left')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('remove_photo_left')));
      await tester.pumpAndSettle();
      expect(ctrl.photos.length, 1);

      ctrl.dispose();
    });

    testWidgets('responsive 320px/390px/430px at 165% scale in light & dark', (
      tester,
    ) async {
      for (final width in [320.0, 390.0, 430.0]) {
        for (final brightness in [Brightness.light, Brightness.dark]) {
          final ctrl = HairstyleAdvisorController(
            profileRepository: _FakeProfileRepository(
              profileToReturn: UserProfile.empty,
            ),
            hairstyleService: _CapturingHairstyleService(),
          );
          ctrl.selectTexture(HairTextureOption.wavy);
          ctrl.selectLength(HairLengthOption.medium);
          ctrl.selectStylingPreference(StylingPreferenceOption.moderate);
          await ctrl.generateDirection();

          await tester.binding.setSurfaceSize(Size(width, 844));
          await tester.pumpWidget(
            MediaQuery(
              data: MediaQueryData(
                size: Size(width, 844),
                textScaler: const TextScaler.linear(1.65),
              ),
              child: MaterialApp(
                theme: brightness == Brightness.light
                    ? FansivibeTheme.lightTheme
                    : FansivibeTheme.darkTheme,
                home: HairstyleDirectionScreen(controller: ctrl),
              ),
            ),
          );
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
          ctrl.dispose();
        }
      }
      await tester.binding.setSurfaceSize(null);
    });
  });
}
