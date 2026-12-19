import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _TrackingProfileRepo extends UserProfileRepositoryImpl {
  _TrackingProfileRepo({
    this.refreshedProfile,
    this.failSettings = false,
    this.alwaysFailStyle = false,
  });

  UserProfile? refreshedProfile;
  UserProfile? cached;
  bool failSettings;
  bool alwaysFailStyle;

  int fetchCalls = 0;
  final List<bool> forceRefreshFlags = [];
  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> settingsPatches = [];

  Completer<UserProfile?>? pendingStyleUpdate;
  Completer<UserProfile?>? pendingFetch;

  @override
  UserProfile? get cachedProfile => cached;

  @override
  void clearCache() {
    cached = null;
  }

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    fetchCalls++;
    forceRefreshFlags.add(forceRefresh);
    if (pendingFetch != null) {
      final result = await pendingFetch!.future;
      pendingFetch = null;
      return result;
    }
    if (refreshedProfile != null && !refreshedProfile!.isLocalFallback) {
      cached = refreshedProfile;
    }
    return refreshedProfile;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(Map<String, dynamic>.from(patch));
    if (pendingStyleUpdate != null) {
      final result = await pendingStyleUpdate!.future;
      pendingStyleUpdate = null;
      return result;
    }
    if (alwaysFailStyle) return null;

    final expectedVersion = patch['expectedVersion'];
    if (expectedVersion is! int) {
      return null;
    }

    final current = refreshedProfile ?? cached;
    if (current != null &&
        current.version > 0 &&
        expectedVersion != current.version) {
      return null;
    }

    final base =
        current ??
        UserProfile(
          displayName: 'Alex',
          styleProfile: const UserStyleProfile(),
          version: expectedVersion,
          hasServerVersion: true,
        );
    final mergedStyle = Map<String, dynamic>.from(base.styleProfile.toJson());
    for (final key in UserStyleProfile.currentAppearanceFields) {
      if (patch.containsKey(key)) {
        mergedStyle[key] = patch[key];
      }
    }
    final next = base.copyWith(
      styleProfile: UserStyleProfile.fromJson(mergedStyle),
      version: base.version + 1,
    );
    refreshedProfile = next;
    cached = next;
    return next;
  }

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    settingsPatches.add(Map<String, dynamic>.from(settingsPatch));
    if (failSettings) return null;

    final current = refreshedProfile ?? cached;
    final expectedVersion = settingsPatch['expectedVersion'];
    if (current != null &&
        expectedVersion is int &&
        current.version > 0 &&
        expectedVersion != current.version) {
      return null;
    }

    final base =
        current ??
        const UserProfile(
          displayName: 'Alex',
          styleProfile: UserStyleProfile(),
          version: 1,
          hasServerVersion: true,
        );
    final mergedSettings = Map<String, dynamic>.from(base.settings)
      ..addAll(
        Map<String, dynamic>.from(settingsPatch)..remove('expectedVersion'),
      );
    final next = base.copyWith(
      settings: mergedSettings,
      version: base.version + 1,
    );
    refreshedProfile = next;
    cached = next;
    return next;
  }
}

BeardAdvisorController _buildReadyController(_TrackingProfileRepo repo) {
  final controller = BeardAdvisorController(profileRepository: repo);
  controller.selectCurrentLength(BeardCurrentLength.short);
  controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
  controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
  return controller;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('token-user-1');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  group('AS07-R4 Batch 2: BeardAdvisorController profile-version recovery', () {
    test(
      '1. Null initial _profileVersion recovers via forced refresh and persists once',
      () async {
        final repo = _TrackingProfileRepo(
          refreshedProfile: const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: 4,
            hasServerVersion: true,
          ),
        );
        final controller = _buildReadyController(repo);

        await controller.generateRecommendation();

        expect(repo.stylePatches, hasLength(2));
        expect(repo.stylePatches.first.containsKey('expectedVersion'), isFalse);
        expect(repo.stylePatches.last['expectedVersion'], 4);
        expect(repo.fetchCalls, 1);
        expect(repo.forceRefreshFlags, [true]);
        expect(repo.settingsPatches, hasLength(1));
        expect(repo.settingsPatches.single['expectedVersion'], 5);
        expect(controller.profileSyncStatus, BeardProfileSyncStatus.synced);
        expect(controller.knownFromProfile, contains('length'));

        controller.dispose();
      },
    );

    test(
      '2. Null initial version with failed refresh reports failure',
      () async {
        final repo = _TrackingProfileRepo(
          refreshedProfile: null,
          failSettings: true,
        );
        final controller = _buildReadyController(repo);

        await controller.generateRecommendation();

        expect(repo.fetchCalls, 1);
        expect(repo.forceRefreshFlags, [true]);
        expect(repo.stylePatches, hasLength(1));
        expect(controller.profileSyncStatus, BeardProfileSyncStatus.failed);
        expect(controller.knownFromProfile, isNot(contains('length')));

        controller.dispose();
      },
    );

    test(
      '3. Null initial version with refresh returning no valid version reports failure without retry',
      () async {
        for (final invalidProfile in [
          const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: 0,
          ),
          const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: -1,
          ),
          const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: 3,
            isLocalFallback: true,
          ),
        ]) {
          final repo = _TrackingProfileRepo(
            refreshedProfile: invalidProfile,
            failSettings: true,
          );
          final controller = _buildReadyController(repo);

          await controller.generateRecommendation();

          expect(repo.fetchCalls, 1);
          expect(repo.forceRefreshFlags, [true]);
          expect(repo.stylePatches, hasLength(1));
          expect(controller.profileSyncStatus, BeardProfileSyncStatus.failed);
          expect(controller.knownFromProfile, isNot(contains('length')));

          controller.dispose();
        }
      },
    );

    test(
      '4. Existing non-null version conflict recovery and same-version no-retry remain unchanged',
      () async {
        // 4a: Hydrated at v3, server advances to v5 -> refresh -> retry succeeds.
        final conflictRepo = _TrackingProfileRepo(
          refreshedProfile: const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: 3,
            hasServerVersion: true,
          ),
        );
        final controller = BeardAdvisorController(
          profileRepository: conflictRepo,
        );
        await controller.loadExistingProfileIfNeeded();

        // Advance server version externally to simulate a stale version conflict.
        conflictRepo.refreshedProfile = const UserProfile(
          displayName: 'Alex',
          styleProfile: UserStyleProfile(),
          version: 5,
          hasServerVersion: true,
        );
        controller.selectCurrentLength(BeardCurrentLength.short);
        controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
        controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
        await controller.generateRecommendation();

        expect(conflictRepo.stylePatches, hasLength(2));
        expect(conflictRepo.stylePatches.first['expectedVersion'], 3);
        expect(conflictRepo.stylePatches.last['expectedVersion'], 5);
        expect(controller.profileSyncStatus, BeardProfileSyncStatus.synced);
        controller.dispose();

        // 4b: Hydrated at v3, refresh returns same v3 -> no duplicate retry.
        final sameVersionRepo = _TrackingProfileRepo(
          refreshedProfile: const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: 3,
            hasServerVersion: true,
          ),
          alwaysFailStyle: true,
          failSettings: true,
        );
        final sameCtrl = BeardAdvisorController(
          profileRepository: sameVersionRepo,
        );
        await sameCtrl.loadExistingProfileIfNeeded();
        sameCtrl.selectCurrentLength(BeardCurrentLength.short);
        sameCtrl.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
        sameCtrl.selectMaintenanceTime(BeardMaintenanceTime.moderate);
        await sameCtrl.generateRecommendation();

        expect(sameVersionRepo.fetchCalls, 3); // 1 load + 1 style + 1 settings
        expect(sameVersionRepo.stylePatches, hasLength(1));
        expect(sameVersionRepo.settingsPatches, hasLength(1));
        expect(sameCtrl.profileSyncStatus, BeardProfileSyncStatus.failed);
        sameCtrl.dispose();
      },
    );

    test('5. Retry occurs at most once when retry also fails', () async {
      final repo = _TrackingProfileRepo(
        refreshedProfile: const UserProfile(
          displayName: 'Alex',
          styleProfile: UserStyleProfile(),
          version: 4,
          hasServerVersion: true,
        ),
        alwaysFailStyle: true,
        failSettings: true,
      );
      final controller = _buildReadyController(repo);

      await controller.generateRecommendation();

      expect(repo.fetchCalls, 2); // 1 style recovery + 1 settings recovery
      expect(repo.stylePatches, hasLength(2));
      expect(repo.settingsPatches, hasLength(1));
      expect(repo.stylePatches.first.containsKey('expectedVersion'), isFalse);
      expect(repo.stylePatches.last['expectedVersion'], 4);
      expect(controller.profileSyncStatus, BeardProfileSyncStatus.failed);

      controller.dispose();
    });

    test(
      '6. rememberDetails == false performs no profile reads or writes',
      () async {
        final repo = _TrackingProfileRepo(
          refreshedProfile: const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: 4,
            hasServerVersion: true,
          ),
        );
        final controller = _buildReadyController(repo);
        controller.setRememberDetails(false);

        await controller.generateRecommendation();

        expect(repo.fetchCalls, 0);
        expect(repo.stylePatches, isEmpty);
        expect(repo.settingsPatches, isEmpty);
        expect(controller.profileSyncStatus, BeardProfileSyncStatus.idle);

        controller.dispose();
      },
    );

    test(
      '7. Guest users perform no authenticated profile reads or writes',
      () async {
        await AuthSession.clearSession();
        LocalStorage.savedLocally = true;

        final repo = _TrackingProfileRepo(
          refreshedProfile: const UserProfile(
            displayName: 'Guest',
            styleProfile: UserStyleProfile(),
            version: 2,
            hasServerVersion: true,
          ),
        );
        final controller = _buildReadyController(repo);

        await controller.loadExistingProfileIfNeeded();
        await controller.generateRecommendation();

        expect(repo.fetchCalls, 0);
        expect(repo.stylePatches, isEmpty);
        expect(repo.settingsPatches, isEmpty);
        expect(
          controller.profileSyncStatus,
          BeardProfileSyncStatus.sessionOnly,
        );

        controller.dispose();
      },
    );

    test(
      '8. Disposal and account switching prevent stale profile writes',
      () async {
        // 8a: Disposal during in-flight style update prevents refresh/retry/settings.
        final disposeRepo = _TrackingProfileRepo(
          refreshedProfile: const UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile(),
            version: 4,
            hasServerVersion: true,
          ),
        );
        disposeRepo.pendingStyleUpdate = Completer<UserProfile?>();
        final disposeCtrl = _buildReadyController(disposeRepo);

        final disposeFuture = disposeCtrl.generateRecommendation();
        await Future<void>.delayed(Duration.zero);
        disposeCtrl.dispose();
        disposeRepo.pendingStyleUpdate!.complete(null);
        await disposeFuture;

        expect(disposeRepo.fetchCalls, 0);
        expect(disposeRepo.stylePatches, hasLength(1));
        expect(disposeRepo.settingsPatches, isEmpty);

        // 8b: Account switch during in-flight fetchProfile prevents retry/settings.
        final switchRepo = _TrackingProfileRepo();
        switchRepo.pendingFetch = Completer<UserProfile?>();
        final switchCtrl = _buildReadyController(switchRepo);

        final switchFuture = switchCtrl.generateRecommendation();
        await Future<void>.delayed(Duration.zero);
        await AuthSession.saveSession('token-user-2');
        switchRepo.pendingFetch!.complete(
          const UserProfile(
            displayName: 'User 1',
            styleProfile: UserStyleProfile(),
            version: 9,
            hasServerVersion: true,
          ),
        );
        await switchFuture;

        expect(switchRepo.fetchCalls, 1);
        expect(switchRepo.stylePatches, hasLength(1));
        expect(switchRepo.settingsPatches, isEmpty);
        expect(switchCtrl.currentLength, isNull);
        switchCtrl.dispose();
      },
    );

    test(
      '9. Unrelated profile fields remain preserved across recovery',
      () async {
        final repo = _TrackingProfileRepo(
          refreshedProfile: UserProfile(
            displayName: 'Alex',
            styleProfile: UserStyleProfile.fromJson(const {
              'faceShape': 'oval',
              'hairType': 'wavy',
              'hairLengthCategory': 'medium',
            }),
            preferences: const {'maintenancePreference': 'high'},
            settings: const {
              'groomingAdvisor': {'skinType': 'sensitive'},
              'hairstyleAdvisor': {'hairStylingEffort': 'moderate'},
            },
            version: 7,
            hasServerVersion: true,
          ),
        );
        final controller = _buildReadyController(repo);

        await controller.generateRecommendation();

        expect(controller.profileSyncStatus, BeardProfileSyncStatus.synced);
        expect(
          repo.stylePatches.last.containsKey('hairLengthCategory'),
          isFalse,
        );
        expect(repo.stylePatches.last.containsKey('hairType'), isFalse);
        expect(
          repo.settingsPatches.last.containsKey('groomingAdvisor'),
          isFalse,
        );
        expect(
          repo.settingsPatches.last.containsKey('hairstyleAdvisor'),
          isFalse,
        );

        final saved = repo.refreshedProfile!;
        expect(saved.styleProfile.faceShape, 'oval');
        expect(saved.styleProfile.hairType, 'wavy');
        expect(
          saved.styleProfile.appearanceValue('hairLengthCategory'),
          'medium',
        );
        expect(
          saved.styleProfile.appearanceValue('beardLengthCategory'),
          'short',
        );
        expect(saved.preferences, {'maintenancePreference': 'high'});
        expect(saved.settings['groomingAdvisor'], {'skinType': 'sensitive'});
        expect(saved.settings['hairstyleAdvisor'], {
          'hairStylingEffort': 'moderate',
        });
        expect(saved.settings['beardAdvisor'], isA<Map<String, dynamic>>());

        controller.dispose();
      },
    );
  });
}
