import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _TrackingProfileRepository implements UserProfileRepository {
  _TrackingProfileRepository({UserProfile? initialProfile})
    : _cachedProfile = initialProfile;

  UserProfile? _cachedProfile;

  int fetchCount = 0;
  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> prefPatches = [];
  final List<Map<String, dynamic>> settingsPatches = [];

  @override
  UserProfile? get cachedProfile => _cachedProfile;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    fetchCount++;
    return _cachedProfile;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(Map<String, dynamic>.from(patch));
    final current = _cachedProfile ?? UserProfile.empty;
    final nextVersion = current.version + 1;
    _cachedProfile = current.copyWith(
      styleProfile: current.styleProfile.copyWith(
        hairType: patch['hairType'] as String? ?? current.styleProfile.hairType,
        extra: {
          ...current.styleProfile.extra,
          if (patch.containsKey('hairLengthCategory'))
            'hairLengthCategory': patch['hairLengthCategory'],
        },
      ),
      version: nextVersion,
    );
    return _cachedProfile;
  }

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async {
    prefPatches.add(Map<String, dynamic>.from(patch));
    return _cachedProfile;
  }

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    settingsPatches.add(Map<String, dynamic>.from(settingsPatch));
    final current = _cachedProfile ?? UserProfile.empty;
    final clean = Map<String, dynamic>.from(settingsPatch)
      ..remove('expectedVersion');
    final nextSettings = Map<String, dynamic>.from(current.settings)
      ..addAll(clean);
    final nextVersion = current.version + 1;
    _cachedProfile = current.copyWith(
      settings: nextSettings,
      version: nextVersion,
    );
    return _cachedProfile;
  }

  @override
  void clearCache() {}

  @override
  void clearPendingEdits() {}

  @override
  Map<String, dynamic> get pendingEdits => const {};

  @override
  void recordPendingEdit({required String field, required value}) {}

  @override
  Future<bool> deleteAccount() async => false;

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      _cachedProfile;

  @override
  Future<UserProfile?> updateStyleType(String styleType) async =>
      _cachedProfile;
}

HairstyleAdvisorController _makeController(UserProfileRepository repo) {
  return HairstyleAdvisorController(
    profileRepository: repo,
    hairstyleService: HairstyleService(),
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    await AuthSession.clearSession();
  });

  group('AS07-R4 Batch 1: hairStylingEffort separation & legacy fallback', () {
    test('1. Existing hairStylingEffort is hydrated and confirmed', () async {
      await AuthSession.saveSession('user-effort-1');
      final repo = _TrackingProfileRepository(
        initialProfile: const UserProfile(
          displayName: 'User',
          version: 2,
          hasServerVersion: true,
          styleProfile: UserStyleProfile(hairType: 'wavy'),
          settings: {
            'hairstyleAdvisor': {'hairStylingEffort': 'moderate'},
          },
        ),
      );
      final ctrl = _makeController(repo);
      await ctrl.loadExistingProfileIfNeeded();

      expect(ctrl.stylingPreference, StylingPreferenceOption.moderate);
      expect(ctrl.knownFromProfile.contains('styling'), isTrue);
      ctrl.dispose();
    });

    test(
      '2. Legacy global maintenancePreference is used only as read-only fallback hint when feature-specific data is absent',
      () async {
        await AuthSession.saveSession('user-legacy-2');
        final repo = _TrackingProfileRepository(
          initialProfile: const UserProfile(
            displayName: 'Legacy User',
            version: 2,
            hasServerVersion: true,
            styleProfile: UserStyleProfile(hairType: 'straight'),
            preferences: {'maintenancePreference': 'low'},
          ),
        );
        final ctrl = _makeController(repo);
        await ctrl.loadExistingProfileIfNeeded();

        expect(ctrl.stylingPreference, StylingPreferenceOption.minimal);
        expect(
          ctrl.knownFromProfile.contains('styling'),
          isFalse,
          reason: 'Fallback hint must not be marked as newly confirmed',
        );
        ctrl.dispose();
      },
    );

    test(
      '3. Feature-specific hairStylingEffort wins when both fields exist',
      () async {
        await AuthSession.saveSession('user-both-3');
        final repo = _TrackingProfileRepository(
          initialProfile: const UserProfile(
            displayName: 'Both User',
            version: 3,
            hasServerVersion: true,
            styleProfile: UserStyleProfile(hairType: 'curly'),
            preferences: {'maintenancePreference': 'low'},
            settings: {
              'hairstyleAdvisor': {'hairStylingEffort': 'high'},
            },
          ),
        );
        final ctrl = _makeController(repo);
        await ctrl.loadExistingProfileIfNeeded();

        expect(ctrl.stylingPreference, StylingPreferenceOption.high);
        expect(ctrl.knownFromProfile.contains('styling'), isTrue);
        ctrl.dispose();
      },
    );

    test(
      '4 & 5. Saving writes settings.hairstyleAdvisor.hairStylingEffort and leaves global maintenancePreference unchanged',
      () async {
        await AuthSession.saveSession('user-save-45');
        final repo = _TrackingProfileRepository(
          initialProfile: const UserProfile(
            displayName: 'Save User',
            version: 4,
            hasServerVersion: true,
            styleProfile: UserStyleProfile(),
            preferences: {'maintenancePreference': 'low'},
          ),
        );
        final ctrl = _makeController(repo);
        await ctrl.loadExistingProfileIfNeeded();

        expect(ctrl.stylingPreference, StylingPreferenceOption.minimal);
        expect(ctrl.knownFromProfile.contains('styling'), isFalse);

        ctrl.selectTexture(HairTextureOption.wavy);
        ctrl.selectLength(HairLengthOption.medium);
        ctrl.selectStylingPreference(StylingPreferenceOption.high);
        await ctrl.generateDirection();

        expect(repo.prefPatches, isEmpty);
        expect(repo.settingsPatches, hasLength(1));
        expect(
          (repo.settingsPatches.last['hairstyleAdvisor']
              as Map<String, dynamic>)['hairStylingEffort'],
          'high',
        );
        expect(repo.cachedProfile!.preferences['maintenancePreference'], 'low');
        expect(ctrl.knownFromProfile.contains('styling'), isTrue);
        expect(ctrl.profileSyncStatus, ProfileSyncStatus.synced);
        ctrl.dispose();
      },
    );

    test(
      '6 & 7. hairPreferences persists only through settings and ProfileSyncStatus counts only supported operations',
      () async {
        await AuthSession.saveSession('user-sync-67');
        final sentBodies = <Map<String, dynamic>>[];
        final mockHttp = MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          sentBodies.add(body);
          return http.Response(
            jsonEncode({
              'displayName': 'Sync Tester',
              'version': sentBodies.length + 1,
              'styleProfile': const <String, dynamic>{},
              'preferences': {'maintenancePreference': 'low'},
              'settings': body['settings'] ?? const <String, dynamic>{},
            }),
            200,
          );
        });

        final realRepo = UserProfileRepositoryImpl(
          client: UserProfileClient(client: mockHttp),
        );
        final ctrl = _makeController(realRepo);

        // User only toggles hairPreferences and selects styling effort.
        // Style attributes are notSure -> stylePatch is empty.
        ctrl.selectTexture(HairTextureOption.notSure);
        ctrl.selectLength(HairLengthOption.notSure);
        ctrl.selectStylingPreference(StylingPreferenceOption.moderate);
        ctrl.togglePreservedPreference(HairPreservationOptions.keepTopLength);
        await ctrl.generateDirection();

        expect(sentBodies, hasLength(1));
        expect(sentBodies.single.containsKey('preferences'), isFalse);
        expect(sentBodies.single.containsKey('maintenancePreference'), isFalse);
        final settings = sentBodies.single['settings'] as Map<String, dynamic>;
        expect(settings['hairPreferences'], [
          HairPreservationOptions.keepTopLength,
        ]);
        expect(
          (settings['hairstyleAdvisor']
              as Map<String, dynamic>)['hairStylingEffort'],
          'moderate',
        );
        expect(ctrl.profileSyncStatus, ProfileSyncStatus.synced);
        expect(ctrl.knownFromProfile, {'styling', 'preferences'});
        ctrl.dispose();
      },
    );

    test('8. rememberDetails == false causes no profile PATCH', () async {
      await AuthSession.saveSession('user-no-remember-8');
      final repo = _TrackingProfileRepository(
        initialProfile: const UserProfile(
          displayName: 'No Remember',
          version: 1,
          hasServerVersion: true,
          styleProfile: UserStyleProfile(),
        ),
      );
      final ctrl = _makeController(repo);
      ctrl.setRememberDetails(false);
      ctrl.selectTexture(HairTextureOption.straight);
      ctrl.selectLength(HairLengthOption.short);
      ctrl.selectStylingPreference(StylingPreferenceOption.high);
      ctrl.togglePreservedPreference(HairPreservationOptions.avoidDailyStyling);

      await ctrl.generateDirection();

      expect(repo.stylePatches, isEmpty);
      expect(repo.prefPatches, isEmpty);
      expect(repo.settingsPatches, isEmpty);
      expect(ctrl.profileSyncStatus, ProfileSyncStatus.sessionOnly);
      ctrl.dispose();
    });

    test(
      '9. Guest users do not read or write authenticated profile data',
      () async {
        // Explicit guest mode (no token)
        final repo = _TrackingProfileRepository(
          initialProfile: const UserProfile(
            displayName: 'Auth User',
            version: 5,
            hasServerVersion: true,
            styleProfile: UserStyleProfile(),
            preferences: {'maintenancePreference': 'high'},
            settings: {
              'hairstyleAdvisor': {'hairStylingEffort': 'high'},
            },
          ),
        );
        final ctrl = _makeController(repo);
        await ctrl.loadExistingProfileIfNeeded();

        expect(repo.fetchCount, 0);
        expect(ctrl.stylingPreference, isNull);

        ctrl.selectTexture(HairTextureOption.wavy);
        ctrl.selectLength(HairLengthOption.medium);
        ctrl.selectStylingPreference(StylingPreferenceOption.minimal);
        await ctrl.generateDirection();

        expect(repo.stylePatches, isEmpty);
        expect(repo.prefPatches, isEmpty);
        expect(repo.settingsPatches, isEmpty);
        expect(ctrl.profileSyncStatus, ProfileSyncStatus.sessionOnly);
        ctrl.dispose();
      },
    );

    test('10. Unrelated preferences and settings survive the update', () async {
      await AuthSession.saveSession('user-preserve-10');
      final repo = _TrackingProfileRepository(
        initialProfile: const UserProfile(
          displayName: 'Preserve User',
          version: 6,
          hasServerVersion: true,
          styleProfile: UserStyleProfile(),
          preferences: {'maintenancePreference': 'low', 'maxBudget': 250},
          settings: {
            'groomingAdvisor': {'timeBudget': 'quick'},
            'beardAdvisor': {'beardGoal': 'clean'},
            'hairstyleAdvisor': {
              'hairStylingEffort': 'minimal',
              'customFlag': 'keep-me',
            },
          },
        ),
      );
      final ctrl = _makeController(repo);
      await ctrl.loadExistingProfileIfNeeded();

      ctrl.selectTexture(HairTextureOption.curly);
      ctrl.selectLength(HairLengthOption.medium);
      ctrl.selectStylingPreference(StylingPreferenceOption.high);
      await ctrl.generateDirection();

      expect(repo.prefPatches, isEmpty);
      expect(repo.cachedProfile!.preferences, {
        'maintenancePreference': 'low',
        'maxBudget': 250,
      });
      expect(repo.cachedProfile!.settings['groomingAdvisor'], {
        'timeBudget': 'quick',
      });
      expect(repo.cachedProfile!.settings['beardAdvisor'], {
        'beardGoal': 'clean',
      });
      expect(repo.cachedProfile!.settings['hairstyleAdvisor'], {
        'hairStylingEffort': 'high',
        'customFlag': 'keep-me',
      });
      expect(repo.settingsPatches.last['expectedVersion'], 7);
      ctrl.dispose();
    });
  });
}
