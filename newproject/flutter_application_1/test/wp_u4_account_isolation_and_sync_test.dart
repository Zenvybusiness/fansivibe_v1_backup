import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _DelayedProfileClient extends UserProfileClient {
  _DelayedProfileClient({
    this.profileCompleter,
    this.updateCompleter,
    this.facialCompleter,
    this.deleteCompleter,
  });

  final Completer<UserProfile?>? profileCompleter;
  final Completer<UserProfile?>? updateCompleter;
  final Completer<FacialProfileState?>? facialCompleter;
  final Completer<bool>? deleteCompleter;

  @override
  Future<UserProfile?> getProfile() async {
    if (profileCompleter != null) return profileCompleter!.future;
    return null;
  }

  @override
  Future<UserProfile?> updateProfile({
    int? expectedVersion,
    String? styleType,
    List<String>? preferredOccasions,
    Map<String, dynamic>? styleProfile,
    Map<String, dynamic>? preferences,
    Map<String, dynamic>? settings,
  }) async {
    if (updateCompleter != null) return updateCompleter!.future;
    return null;
  }

  @override
  Future<FacialProfileState?> getFacialProfile({
    String journey = 'initial',
  }) async {
    if (facialCompleter != null) return facialCompleter!.future;
    return null;
  }

  @override
  Future<bool> deleteAccount() async {
    if (deleteCompleter != null) return deleteCompleter!.future;
    return false;
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    AuthSession.resetForTest();
    LearningService.instance.resetForTest();
  });

  tearDown(() {
    AuthSession.resetForTest();
    LearningService.instance.resetForTest();
  });

  test(
    'Guest -> Auth sign-in clears guest profile/settings mirrors but preserves local wardrobe and preferredOccasions for merge',
    () async {
      LearningService.instance.setFace(const FaceProfile(faceShape: 'Oval'));
      LearningService.instance.setStyleType('Streetwear');
      LearningService.instance.addSavedLook('Guest Look');
      LearningService.instance.addPreferredOccasion('casual');
      LearningService.instance.addItem(
        const WardrobeEntry(
          id: 'local-guest-1',
          name: 'Guest Tee',
          category: 'tops',
          color: 'White',
          material: 'Cotton',
        ),
      );
      LocalStorage.userProfile = {
        'styleType': 'Streetwear',
        'faceShape': 'Oval',
        'profilePreferences': {'dislikes': 'Neon'},
      };
      LocalStorage.settings = {'notifications': false};
      LocalStorage.displayName = 'Guest Name';
      LocalStorage.vibe = 'Streetwear';

      await AuthSession.saveSession('token-owner-a');

      // Guest profile/settings/behavioral mirrors must NOT leak to Owner A offline fallback.
      expect(LocalStorage.userProfile, isEmpty);
      expect(LocalStorage.settings, isEmpty);
      expect(LocalStorage.displayName, isNull);
      expect(LocalStorage.vibe, isNull);
      expect(LearningService.instance.face, isNull);
      expect(LearningService.instance.styleType, isNull);
      expect(LearningService.instance.savedLooks, isEmpty);
      expect(LearningService.instance.signals, isEmpty);

      // Genuine guest-local merge candidates remain available for handlePostAuthConversion.
      expect(LearningService.instance.preferredOccasions, ['casual']);
      expect(
        LearningService.instance.wardrobe.any((e) => e.id == 'local-guest-1'),
        isTrue,
      );

      // If Owner A's initial fetch fails offline, Guest data must NOT be returned.
      final repo = UserProfileRepositoryImpl(client: _DelayedProfileClient());
      final offlineFallback = await repo.fetchProfile(forceRefresh: true);
      expect(offlineFallback, isNull);
    },
  );

  test(
    'Delayed fetchProfile and updateStyleType responses are discarded after sign-out or account switch',
    () async {
      await AuthSession.saveSession('token-owner-a');
      final profileCompleter = Completer<UserProfile?>();
      final updateCompleter = Completer<UserProfile?>();
      final repo = UserProfileRepositoryImpl(
        client: _DelayedProfileClient(
          profileCompleter: profileCompleter,
          updateCompleter: updateCompleter,
        ),
      );

      final pendingFetch = repo.fetchProfile(forceRefresh: true);
      final pendingUpdate = repo.updateStyleType('Minimalist');

      // Switch to Owner B while Owner A's requests are still in flight.
      await AuthSession.saveSession('token-owner-b');

      profileCompleter.complete(
        const UserProfile(
          displayName: 'Owner A',
          styleProfile: UserStyleProfile(styleType: 'Classic'),
          version: 4,
        ),
      );
      updateCompleter.complete(
        const UserProfile(
          displayName: 'Owner A',
          styleProfile: UserStyleProfile(styleType: 'Minimalist'),
          version: 5,
        ),
      );

      expect(await pendingFetch, isNull);
      expect(await pendingUpdate, isNull);
      expect(repo.cachedProfile, isNull);
      expect(LocalStorage.userProfile, isEmpty);

      // Sign out also discards any late response.
      final signOutCompleter = Completer<UserProfile?>();
      final repo2 = UserProfileRepositoryImpl(
        client: _DelayedProfileClient(profileCompleter: signOutCompleter),
      );
      final pending2 = repo2.fetchProfile(forceRefresh: true);
      await AuthSession.clearSession();
      signOutCompleter.complete(
        const UserProfile(
          displayName: 'Owner B',
          styleProfile: UserStyleProfile(styleType: 'Preppy'),
          version: 2,
        ),
      );
      expect(await pending2, isNull);
      expect(repo2.cachedProfile, isNull);
    },
  );

  test(
    'fetchFacialProfile mirrors face shape without recording a LearningSignal and discards stale account responses',
    () async {
      await AuthSession.saveSession('token-owner-a');
      final facialCompleter = Completer<FacialProfileState?>();
      final repo = UserProfileRepositoryImpl(
        client: _DelayedProfileClient(facialCompleter: facialCompleter),
      );

      final pending = repo.fetchFacialProfile(journey: 'hairstyle');
      facialCompleter.complete(
        FacialProfileState.fromJson({
          'facialProfile': {
            'subjects': {
              'face_shape': {
                'value': 'Heart',
                'status': 'confirmed',
                'confirmedByUser': true,
              },
            },
          },
          'assessment': {'journey': 'hairstyle'},
        }),
      );

      final state = await pending;
      expect(state?.profile.canonicalFaceShape, 'heart');
      expect(LearningService.instance.face?.faceShape, 'heart');
      expect(LearningService.instance.signals, isEmpty);

      // Stale facial profile across account switch is discarded.
      final staleCompleter = Completer<FacialProfileState?>();
      final repo2 = UserProfileRepositoryImpl(
        client: _DelayedProfileClient(facialCompleter: staleCompleter),
      );
      final pendingStale = repo2.fetchFacialProfile(journey: 'hairstyle');
      await AuthSession.saveSession('token-owner-b');
      staleCompleter.complete(
        FacialProfileState.fromJson({
          'facialProfile': {
            'subjects': {
              'face_shape': {
                'value': 'Square',
                'status': 'confirmed',
                'confirmedByUser': true,
              },
            },
          },
          'assessment': {'journey': 'hairstyle'},
        }),
      );
      expect(await pendingStale, isNull);
      expect(LearningService.instance.face, isNull);
    },
  );

  test(
    'Account switch clears LocalStorage.settings and offline write failures fail closed',
    () async {
      await AuthSession.saveSession('token-owner-a');
      LocalStorage.settings = {'notifications': false, 'weatherCity': 'London'};

      await AuthSession.saveSession('token-owner-b');
      expect(LocalStorage.settings, isEmpty);

      final repo = UserProfileRepositoryImpl(client: _DelayedProfileClient());
      expect(await repo.updatePreferredOccasions(['work']), isNull);
      expect(await repo.updateStyleType('Classic'), isNull);
      expect(await repo.updateSettings({'notifications': true}), isNull);

      // Delayed deleteAccount across account switch must not clear the new account's cache.
      final deleteCompleter = Completer<bool>();
      final repoDelete = UserProfileRepositoryImpl(
        client: _DelayedProfileClient(deleteCompleter: deleteCompleter),
      );
      final pendingDelete = repoDelete.deleteAccount();
      await AuthSession.saveSession('token-owner-c');
      deleteCompleter.complete(true);
      expect(await pendingDelete, isTrue);
    },
  );

  test(
    'Separate UserProfileRepositoryImpl instances invalidate cache on auth transitions',
    () async {
      await AuthSession.saveSession('token-owner-a');
      final profileCompleter1 = Completer<UserProfile?>();
      final profileCompleter2 = Completer<UserProfile?>();
      final repoA = UserProfileRepositoryImpl(
        client: _DelayedProfileClient(profileCompleter: profileCompleter1),
      );
      final repoB = UserProfileRepositoryImpl(
        client: _DelayedProfileClient(profileCompleter: profileCompleter2),
      );

      final f1 = repoA.fetchProfile();
      final f2 = repoB.fetchProfile();
      const ownerAProfile = UserProfile(
        displayName: 'Owner A',
        styleProfile: UserStyleProfile(faceShape: 'Oval'),
        version: 1,
      );
      profileCompleter1.complete(ownerAProfile);
      profileCompleter2.complete(ownerAProfile);
      expect((await f1)?.styleProfile.faceShape, 'Oval');
      expect((await f2)?.styleProfile.faceShape, 'Oval');
      expect(repoA.cachedProfile?.displayName, 'Owner A');
      expect(repoB.cachedProfile?.displayName, 'Owner A');

      // Account switch invalidates both independent instances via authVersion + token check.
      await AuthSession.saveSession('token-owner-b');
      expect(repoA.cachedProfile, isNull);
      expect(repoB.cachedProfile, isNull);
    },
  );
}
