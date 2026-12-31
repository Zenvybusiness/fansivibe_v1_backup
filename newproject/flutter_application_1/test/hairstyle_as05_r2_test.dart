import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_service.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_details_form_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeProfileRepo implements UserProfileRepository {
  _FakeProfileRepo({this.profileToReturn});

  UserProfile? profileToReturn;
  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> prefPatches = [];
  final List<Map<String, dynamic>> settingsPatches = [];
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
  @override
  Future<bool> saveLook({
    required HairstyleRecommendation recommendation,
    required String title,
    bool resolveLookIdFromRecommendation = true,
  }) async => true;
}

Future<void> _captureBoundary(
  WidgetTester tester,
  GlobalKey key,
  String path,
) async {
  final boundary =
      key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  await tester.runAsync(() async {
    final image = await boundary.toImage(pixelRatio: 2.0);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    final out = File(path);
    out.parent.createSync(recursive: true);
    out.writeAsBytesSync(bytes!.buffer.asUint8List());
  });
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  group('AS05-R2 Hair Profile Visual Assets & Functional Verification', () {
    test('All 13 Screen 4 assets exist on disk and are unique JPEGs', () {
      final paths = <String>[
        for (final o in HairTextureOption.values) o.imageAsset,
        for (final o in HairLengthOption.values) o.imageAsset,
        for (final o in StylingPreferenceOption.values) o.imageAsset,
      ];
      expect(paths.length, 13);
      expect(paths.toSet().length, 13);
      for (final p in paths) {
        expect(p, endsWith('.jpg'));
        final file = File(p);
        expect(file.existsSync(), isTrue, reason: 'Missing asset: $p');
        expect(file.lengthSync(), greaterThan(10000));
      }
    });

    testWidgets(
      'HairstyleThumbnailPreview falls back gracefully when asset is missing',
      (tester) async {
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: const Scaffold(
              body: HairstyleThumbnailPreview(
                assetPath: 'assets/images/hairstyle/does_not_exist.jpg',
                label: 'Missing test',
                fallbackIcon: Icons.content_cut_rounded,
                size: 64,
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.byIcon(Icons.content_cut_rounded), findsOneWidget);
        expect(tester.takeException(), isNull);
      },
    );

    test(
      'Hydration, attribute updates, cleared attributes, engine influence, and account isolation',
      () async {
        await AuthSession.saveSession('user-a-token');
        final repo = _FakeProfileRepo(
          profileToReturn: UserProfile(
            displayName: 'User A',
            version: 1,
            hasServerVersion: true,
            styleProfile: const UserStyleProfile(
              hairType: 'straight',
              extra: {'hairLengthCategory': 'short'},
            ),
            preferences: const {'maintenancePreference': 'minimal'},
          ),
        );
        final controller = HairstyleAdvisorController(
          profileRepository: repo,
          hairstyleService: _FakeHairstyleService(),
        );

        await controller.loadExistingProfileIfNeeded();
        expect(controller.texture, HairTextureOption.straight);
        expect(controller.currentLength, HairLengthOption.short);
        expect(controller.stylingPreference, StylingPreferenceOption.minimal);

        // Update values and verify profile patches + engine influence
        controller.selectTexture(HairTextureOption.curly);
        controller.selectLength(HairLengthOption.medium);
        controller.selectStylingPreference(StylingPreferenceOption.high);
        final dir = await controller.generateDirection();

        expect(repo.stylePatches.last['hairType'], 'curly');
        expect(repo.stylePatches.last['hairLengthCategory'], 'medium');
        expect(repo.prefPatches, isEmpty);
        expect(
          (repo.settingsPatches.last['hairstyleAdvisor']
              as Map<String, dynamic>)['hairStylingEffort'],
          'high',
        );
        expect(
          dir.currentDirection!.entry.supportedTextures,
          contains(HairTextureOption.curly),
        );

        // Cleared attributes on server do not silently restore stale values
        repo.profileToReturn = UserProfile(
          displayName: 'User B',
          version: 1,
          hasServerVersion: true,
          styleProfile: const UserStyleProfile(
            hairType: null,
            extra: {'hairLengthCategory': null},
          ),
          preferences: const {'maintenancePreference': null},
        );
        await AuthSession.saveSession('user-b-token');
        await controller.loadExistingProfileIfNeeded();
        expect(controller.texture, isNull);
        expect(controller.currentLength, isNull);
        expect(controller.stylingPreference, isNull);
        expect(controller.customNotes, isEmpty);

        controller.dispose();
      },
    );

    testWidgets(
      'Screen 4 renders 13 photo cards without overflow at 320px/390px/430px @ 165% in Light and Dark',
      (tester) async {
        final controller = HairstyleAdvisorController(
          profileRepository: _FakeProfileRepo(),
          hairstyleService: _FakeHairstyleService(),
        );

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
                home: HairstyleDetailsFormScreen(controller: controller),
              ),
            );
            await tester.pumpAndSettle();
            expect(find.byType(HairstyleThumbnailPreview), findsNWidgets(13));
            expect(tester.takeException(), isNull);
          }
        }

        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
        controller.dispose();
      },
    );

    testWidgets('Capture complete Screen 4 screenshots (Light & Dark)', (
      tester,
    ) async {
      final controller = HairstyleAdvisorController(
        profileRepository: _FakeProfileRepo(),
        hairstyleService: _FakeHairstyleService(),
      );
      controller.selectTexture(HairTextureOption.wavy);
      controller.selectLength(HairLengthOption.medium);
      controller.selectStylingPreference(StylingPreferenceOption.moderate);

      final lightKey = GlobalKey();
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;

      await tester.pumpWidget(
        RepaintBoundary(
          key: lightKey,
          child: MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HairstyleDetailsFormScreen(controller: controller),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Precache all 13 portraits so top-of-page captures are fully decoded.
      final ctx = lightKey.currentContext!;
      await tester.runAsync(() async {
        for (final o in HairTextureOption.values) {
          await precacheImage(AssetImage(o.imageAsset), ctx);
        }
        for (final o in HairLengthOption.values) {
          await precacheImage(AssetImage(o.imageAsset), ctx);
        }
        for (final o in StylingPreferenceOption.values) {
          await precacheImage(AssetImage(o.imageAsset), ctx);
        }
      });
      await tester.pumpAndSettle();

      await _captureBoundary(
        tester,
        lightKey,
        '../../docs/validation/AS05_R2/screen4_light_top.png',
      );

      final scrollable = find.byType(SingleChildScrollView).first;
      await tester.drag(scrollable, const Offset(0, -520));
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        lightKey,
        '../../docs/validation/AS05_R2/screen4_light_mid.png',
      );

      await tester.drag(scrollable, const Offset(0, -600));
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        lightKey,
        '../../docs/validation/AS05_R2/screen4_light_bottom.png',
      );

      // Dark mode top (fresh key & widget tree)
      final darkKey = GlobalKey();
      await tester.pumpWidget(
        RepaintBoundary(
          key: darkKey,
          child: MaterialApp(
            theme: FansivibeTheme.lightTheme,
            darkTheme: FansivibeTheme.darkTheme,
            themeMode: ThemeMode.dark,
            home: HairstyleDetailsFormScreen(controller: controller),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        darkKey,
        '../../docs/validation/AS05_R2/screen4_dark_top.png',
      );

      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
      controller.dispose();
    });
  });
}
