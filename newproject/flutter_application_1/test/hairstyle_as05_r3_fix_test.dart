import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/hairstyle/data/hairstyle_client.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_engine.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _ConfigurableProfileRepository implements UserProfileRepository {
  _ConfigurableProfileRepository({this.initialProfile});

  UserProfile? initialProfile;
  bool failStyle = false;
  bool failPref = false;
  bool failSettings = false;
  int nextVersion = 2;

  final List<Map<String, dynamic>> stylePatches = [];
  final List<Map<String, dynamic>> prefPatches = [];
  final List<Map<String, dynamic>> settingsPatches = [];

  @override
  UserProfile? get cachedProfile => initialProfile;

  @override
  void clearCache() {}

  @override
  void clearPendingEdits() {}

  @override
  Future<bool> deleteAccount() async => false;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async =>
      initialProfile;

  @override
  Map<String, dynamic> get pendingEdits => const {};

  @override
  void recordPendingEdit({required String field, required dynamic value}) {}

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    stylePatches.add(Map<String, dynamic>.from(patch));
    if (failStyle) return null;
    final current = initialProfile ?? UserProfile.empty;
    initialProfile = current.copyWith(version: nextVersion++);
    return initialProfile;
  }

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async {
    prefPatches.add(Map<String, dynamic>.from(patch));
    if (failPref) return null;
    final current = initialProfile ?? UserProfile.empty;
    initialProfile = current.copyWith(version: nextVersion++);
    return initialProfile;
  }

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    settingsPatches.add(Map<String, dynamic>.from(settingsPatch));
    if (failSettings) return null;
    final current = initialProfile ?? UserProfile.empty;
    initialProfile = current.copyWith(
      settings: {...current.settings, ...settingsPatch},
      version: nextVersion++,
    );
    return initialProfile;
  }

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      initialProfile;

  @override
  Future<UserProfile?> updateStyleType(String styleType) async =>
      initialProfile;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    await AuthSession.clearSession();
  });

  group('FIX-01: Feature-specific hairStylingEffort settings contract', () {
    test(
      'persists minimal/moderate/high under settings.hairstyleAdvisor.hairStylingEffort without touching maintenancePreference',
      () async {
        final sentBodies = <Map<String, dynamic>>[];
        final mockHttp = MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          sentBodies.add(body);
          final settings = body['settings'] as Map<String, dynamic>?;
          return http.Response(
            jsonEncode({
              'displayName': 'Tester',
              'version': sentBodies.length + 1,
              'styleProfile': {'hairType': 'wavy'},
              'preferences': const <String, dynamic>{},
              'settings': settings ?? const <String, dynamic>{},
            }),
            200,
          );
        });

        await AuthSession.saveSession('user-fix01');
        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(client: mockHttp),
        );
        final ctrl = HairstyleAdvisorController(
          profileRepository: repo,
          hairstyleService: HairstyleService(
            client: HairstyleClient(
              client: MockClient((_) async => http.Response('{}', 200)),
            ),
          ),
        );

        for (final entry in {
          StylingPreferenceOption.minimal: 'minimal',
          StylingPreferenceOption.moderate: 'moderate',
          StylingPreferenceOption.high: 'high',
        }.entries) {
          sentBodies.clear();
          ctrl.selectTexture(HairTextureOption.wavy);
          ctrl.selectLength(HairLengthOption.medium);
          ctrl.selectStylingPreference(entry.key);
          await ctrl.generateDirection();

          final prefCall = sentBodies.where(
            (b) => b.containsKey('maintenancePreference'),
          );
          expect(prefCall, isEmpty);

          final settingsCall = sentBodies.where(
            (b) => b.containsKey('settings'),
          );
          expect(settingsCall, isNotEmpty);
          final advisor =
              (settingsCall.first['settings']
                      as Map<String, dynamic>)['hairstyleAdvisor']
                  as Map<String, dynamic>;
          expect(advisor['hairStylingEffort'], entry.value);
          expect(ctrl.knownFromProfile.contains('styling'), isTrue);
        }
        ctrl.dispose();
      },
    );
  });

  group('FIX-02: Honest profile persistence', () {
    test(
      'style succeeds, settings fails -> partial state & no false badge',
      () async {
        await AuthSession.saveSession('user-fix02-a');
        final repo = _ConfigurableProfileRepository(
          initialProfile: const UserProfile(
            displayName: 'Test',
            styleProfile: UserStyleProfile(),
            version: 1,
          ),
        )..failSettings = true;

        final ctrl = HairstyleAdvisorController(profileRepository: repo);
        ctrl.selectTexture(HairTextureOption.wavy);
        ctrl.selectLength(HairLengthOption.medium);
        ctrl.selectStylingPreference(StylingPreferenceOption.minimal);
        await ctrl.generateDirection();

        expect(ctrl.knownFromProfile.contains('texture'), isTrue);
        expect(ctrl.knownFromProfile.contains('length'), isTrue);
        expect(ctrl.knownFromProfile.contains('styling'), isFalse);
        expect(ctrl.profileSyncStatus, ProfileSyncStatus.partial);
        expect(
          ctrl.profileSyncMessage,
          isNot('Hair details saved to your profile.'),
        );
        ctrl.dispose();
      },
    );

    test(
      'settings failure -> partial state & keeps _hadSavedHairPreferences',
      () async {
        await AuthSession.saveSession('user-fix02-b');
        final repo = _ConfigurableProfileRepository(
          initialProfile: const UserProfile(
            displayName: 'Test',
            styleProfile: UserStyleProfile(hairType: 'wavy'),
            settings: {
              'hairPreferences': [HairPreservationOptions.keepTopLength],
            },
            version: 1,
          ),
        )..failSettings = true;

        final ctrl = HairstyleAdvisorController(profileRepository: repo);
        await ctrl.loadExistingProfileIfNeeded();
        // User clears chip, but settings update fails
        ctrl.togglePreservedPreference(HairPreservationOptions.keepTopLength);
        ctrl.selectStylingPreference(StylingPreferenceOption.moderate);
        await ctrl.generateDirection();

        expect(ctrl.knownFromProfile.contains('texture'), isTrue);
        expect(ctrl.knownFromProfile.contains('styling'), isFalse);
        expect(ctrl.knownFromProfile.contains('preferences'), isFalse);
        expect(ctrl.profileSyncStatus, ProfileSyncStatus.partial);
        expect(
          ctrl.profileSyncMessage,
          isNot('Hair details saved to your profile.'),
        );
        ctrl.dispose();
      },
    );

    test('all updates fail -> none added to knownFromProfile', () async {
      await AuthSession.saveSession('user-fix02-c');
      final repo =
          _ConfigurableProfileRepository(
              initialProfile: const UserProfile(
                displayName: 'Test',
                styleProfile: UserStyleProfile(),
                version: 1,
              ),
            )
            ..failStyle = true
            ..failPref = true
            ..failSettings = true;

      final ctrl = HairstyleAdvisorController(profileRepository: repo);
      ctrl.selectTexture(HairTextureOption.curly);
      ctrl.selectLength(HairLengthOption.short);
      ctrl.selectStylingPreference(StylingPreferenceOption.minimal);
      ctrl.togglePreservedPreference(HairPreservationOptions.avoidDailyStyling);
      await ctrl.generateDirection();

      expect(ctrl.knownFromProfile, isEmpty);
      expect(
        ctrl.profileSyncMessage,
        'Saved for this session only (remote profile sync unavailable).',
      );
      ctrl.dispose();
    });
  });

  group('FIX-03: Hard exclusions on every recommendation path', () {
    test('insufficient-evidence fallback respects hard exclusions', () {
      final result = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.notSure,
        currentLength: HairLengthOption.notSure,
        stylingPreference: null,
        preservedOrAvoided: {
          HairPreservationOptions.keepTopLength,
          HairPreservationOptions.avoidDailyStyling,
          HairPreservationOptions.avoidHighMaintenance,
          HairPreservationOptions.avoidVeryShortSides,
        },
      );

      final returned = [
        if (result.currentDirection != null) result.currentDirection!,
        ...result.alternatives,
      ];
      for (final opt in returned) {
        expect(opt.entry.defaultTopLength, isNot(TopLengthChoice.shorter));
        expect(opt.entry.requiresDailyStyling, isFalse);
        expect(opt.entry.isHighMaintenance, isFalse);
        expect(opt.entry.hasVeryShortSides, isFalse);
      }
    });

    test('negated note "no undercut" does not boost brushed_up_undercut', () {
      // Compare with empty notes vs "no undercut"
      final baseline = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.straight,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.high,
        preservedOrAvoided: const {},
        intention: HairstyleIntention.trySomethingNew,
      );
      final negated = HairstyleAdvisorEngine.recommend(
        texture: HairTextureOption.straight,
        currentLength: HairLengthOption.medium,
        stylingPreference: StylingPreferenceOption.high,
        preservedOrAvoided: const {},
        intention: HairstyleIntention.trySomethingNew,
        customNotes: 'no undercut',
      );

      final baseOrder = [
        baseline.currentDirection!.entry.id,
        ...baseline.alternatives.map((a) => a.entry.id),
      ];
      final negatedOrder = [
        negated.currentDirection!.entry.id,
        ...negated.alternatives.map((a) => a.entry.id),
      ];
      expect(negatedOrder, baseOrder);
    });
  });

  group('FIX-04: Duplicate-save prevention', () {
    test(
      'rapid repeated calls do not send duplicate requests and retries reuse key',
      () async {
        await AuthSession.saveSession('user-fix04');
        final keys = <String>[];
        var shouldFail = true;
        final completer = Completer<void>();

        final mockHttp = MockClient((request) async {
          keys.add(request.headers['Idempotency-Key'] ?? '');
          if (!completer.isCompleted) {
            await completer.future;
          }
          if (shouldFail) {
            return http.Response('{"detail":"server error"}', 500);
          }
          return http.Response('{"id":"saved-1"}', 201);
        });

        final service = HairstyleService(
          client: HairstyleClient(client: mockHttp),
        );
        const rec = HairstyleRecommendation(
          id: 'soft_taper',
          name: 'Soft Taper',
          description: 'Desc',
          matchScore: 0,
          reasons: ['Reason'],
          stylingTips: 'Tips',
          maintenance: 'Low',
          bestFor: 'All',
        );

        // Concurrent calls while in-flight
        final f1 = service.saveLook(recommendation: rec, title: 'Soft Taper');
        final f2 = service.saveLook(recommendation: rec, title: 'Soft Taper');
        completer.complete();
        final r1 = await f1;
        final r2 = await f2;

        expect(r1, isFalse);
        expect(r2, isFalse);
        expect(keys.length, 1);

        // Retry after failure must reuse the same key
        shouldFail = false;
        final r3 = await service.saveLook(
          recommendation: rec,
          title: 'Soft Taper',
        );
        expect(r3, isTrue);
        expect(keys.length, 2);
        expect(keys[1], keys[0]);

        // Genuinely new save after success must generate a new key
        final r4 = await service.saveLook(
          recommendation: rec,
          title: 'Soft Taper',
        );
        expect(r4, isTrue);
        expect(keys.length, 3);
        expect(keys[2], isNot(keys[0]));

        service.dispose();
      },
    );

    test(
      'controller guards concurrent saveCurrentDirection calls and does not mark saved on failure',
      () async {
        await AuthSession.saveSession('user-fix04-ctrl');
        final completer = Completer<void>();
        var postCount = 0;
        var shouldFail = true;

        final mockHttp = MockClient((request) async {
          postCount++;
          if (!completer.isCompleted) {
            await completer.future;
          }
          return shouldFail
              ? http.Response('{"detail":"fail"}', 500)
              : http.Response('{"id":"saved-ctrl"}', 201);
        });

        final ctrl = HairstyleAdvisorController(
          profileRepository: _ConfigurableProfileRepository(),
          hairstyleService: HairstyleService(
            client: HairstyleClient(client: mockHttp),
          ),
        );
        ctrl.selectTexture(HairTextureOption.wavy);
        ctrl.selectLength(HairLengthOption.medium);
        ctrl.selectStylingPreference(StylingPreferenceOption.minimal);
        await ctrl.generateDirection();

        final f1 = ctrl.saveCurrentDirection();
        final f2 = ctrl.saveCurrentDirection();
        completer.complete();
        final ok1 = await f1;
        final ok2 = await f2;

        expect(ok1, isFalse);
        expect(ok2, isFalse);
        expect(postCount, 1);
        expect(ctrl.directionSaved, isFalse);

        shouldFail = false;
        final ok3 = await ctrl.saveCurrentDirection();
        expect(ok3, isTrue);
        expect(postCount, 2);
        expect(ctrl.directionSaved, isTrue);

        ctrl.dispose();
      },
    );
  });

  group(
    'FIX-02 additional cases: all-succeed, explicit clear, session-only, notSure, retry',
    () {
      test(
        'all updates succeed -> synced status & all confirmed in knownFromProfile',
        () async {
          await AuthSession.saveSession('user-fix02-all-ok');
          final repo = _ConfigurableProfileRepository(
            initialProfile: const UserProfile(
              displayName: 'Test',
              styleProfile: UserStyleProfile(),
              version: 1,
            ),
          );
          final ctrl = HairstyleAdvisorController(profileRepository: repo);
          ctrl.selectTexture(HairTextureOption.wavy);
          ctrl.selectLength(HairLengthOption.medium);
          ctrl.selectStylingPreference(StylingPreferenceOption.moderate);
          ctrl.togglePreservedPreference(
            HairPreservationOptions.avoidDailyStyling,
          );
          await ctrl.generateDirection();

          expect(ctrl.profileSyncStatus, ProfileSyncStatus.synced);
          expect(ctrl.knownFromProfile, {
            'texture',
            'length',
            'styling',
            'preferences',
          });
          expect(
            ctrl.profileSyncMessage,
            'Hair details saved to your profile.',
          );
          ctrl.dispose();
        },
      );

      test(
        'explicit clearing succeeds and removes preferences from knownFromProfile',
        () async {
          await AuthSession.saveSession('user-fix02-clear');
          final repo = _ConfigurableProfileRepository(
            initialProfile: const UserProfile(
              displayName: 'Test',
              styleProfile: UserStyleProfile(hairType: 'wavy'),
              settings: {
                'hairPreferences': [HairPreservationOptions.keepTopLength],
              },
              version: 1,
            ),
          );
          final ctrl = HairstyleAdvisorController(profileRepository: repo);
          await ctrl.loadExistingProfileIfNeeded();
          expect(ctrl.knownFromProfile.contains('preferences'), isTrue);

          ctrl.togglePreservedPreference(HairPreservationOptions.keepTopLength);
          await ctrl.generateDirection();

          expect(ctrl.profileSyncStatus, ProfileSyncStatus.synced);
          expect(repo.settingsPatches.last['hairPreferences'], isEmpty);
          expect(ctrl.knownFromProfile.contains('preferences'), isFalse);
          ctrl.dispose();
        },
      );

      test(
        'guest and rememberDetails=false remain session-only with zero remote calls',
        () async {
          final repo = _ConfigurableProfileRepository(
            initialProfile: UserProfile.empty,
          );
          final guestCtrl = HairstyleAdvisorController(profileRepository: repo);
          guestCtrl.selectTexture(HairTextureOption.straight);
          guestCtrl.selectLength(HairLengthOption.short);
          guestCtrl.selectStylingPreference(StylingPreferenceOption.minimal);
          await guestCtrl.generateDirection();

          expect(guestCtrl.profileSyncStatus, ProfileSyncStatus.sessionOnly);
          expect(repo.stylePatches, isEmpty);
          expect(repo.prefPatches, isEmpty);
          expect(repo.settingsPatches, isEmpty);
          guestCtrl.dispose();

          await AuthSession.saveSession('user-fix02-no-remember');
          final authCtrl = HairstyleAdvisorController(profileRepository: repo);
          authCtrl.setRememberDetails(false);
          authCtrl.selectTexture(HairTextureOption.straight);
          authCtrl.selectLength(HairLengthOption.short);
          authCtrl.selectStylingPreference(StylingPreferenceOption.minimal);
          await authCtrl.generateDirection();

          expect(authCtrl.profileSyncStatus, ProfileSyncStatus.sessionOnly);
          expect(repo.stylePatches, isEmpty);
          expect(repo.prefPatches, isEmpty);
          expect(repo.settingsPatches, isEmpty);
          authCtrl.dispose();
        },
      );

      test(
        'notSure does not overwrite confirmed profile data and retry after partial failure succeeds cleanly',
        () async {
          await AuthSession.saveSession('user-fix02-retry');
          final repo = _ConfigurableProfileRepository(
            initialProfile: const UserProfile(
              displayName: 'Test',
              styleProfile: UserStyleProfile(hairType: 'curly'),
              version: 1,
            ),
          )..failSettings = true;

          final ctrl = HairstyleAdvisorController(profileRepository: repo);
          ctrl.selectTexture(HairTextureOption.notSure);
          ctrl.selectLength(HairLengthOption.medium);
          ctrl.selectStylingPreference(StylingPreferenceOption.minimal);
          await ctrl.generateDirection();

          expect(repo.stylePatches.last.containsKey('hairType'), isFalse);
          expect(ctrl.knownFromProfile.contains('texture'), isFalse);
          expect(ctrl.knownFromProfile.contains('length'), isTrue);
          expect(ctrl.knownFromProfile.contains('styling'), isFalse);
          expect(ctrl.profileSyncStatus, ProfileSyncStatus.partial);

          // Retry after settings failure resolves
          repo.failSettings = false;
          await ctrl.generateDirection();
          expect(ctrl.profileSyncStatus, ProfileSyncStatus.synced);
          expect(ctrl.knownFromProfile.contains('styling'), isTrue);
          ctrl.dispose();
        },
      );
    },
  );

  group(
    'FIX-03 additional cases: all exclusions, all-excluded state, custom notes',
    () {
      test(
        'all-excluded returns explicit no-eligible-recommendation state',
        () {
          final result = HairstyleAdvisorEngine.recommend(
            texture: HairTextureOption.coily,
            currentLength: HairLengthOption.veryShort,
            stylingPreference: StylingPreferenceOption.minimal,
            preservedOrAvoided: {HairPreservationOptions.keepTopLength},
          );

          expect(result.hasEligibleRecommendation, isFalse);
          expect(result.hasReliableRecommendation, isFalse);
          expect(result.currentDirection, isNull);
          expect(result.alternatives, isEmpty);
          expect(result.limitationNote, isNotNull);
        },
      );

      test('custom notes never override hard exclusions', () {
        final result = HairstyleAdvisorEngine.recommend(
          texture: HairTextureOption.straight,
          currentLength: HairLengthOption.medium,
          stylingPreference: StylingPreferenceOption.high,
          preservedOrAvoided: {HairPreservationOptions.avoidVeryShortSides},
          customNotes: 'I want an undercut',
        );

        final returned = [
          if (result.currentDirection != null) result.currentDirection!,
          ...result.alternatives,
        ];
        expect(returned, isNotEmpty);
        expect(
          returned.any((o) => o.entry.id == 'brushed_up_undercut'),
          isFalse,
        );
        expect(returned.every((o) => !o.entry.hasVeryShortSides), isTrue);
      });
    },
  );

  group('FIX-05: Profile concurrency expectedVersion contract', () {
    test(
      'updateStyleAttributes, updatePreferenceFields, and updateSettings forward expectedVersion and reject 409',
      () async {
        await AuthSession.saveSession('user-fix05');
        final sentBodies = <Map<String, dynamic>>[];
        var returnConflict = false;

        final mockHttp = MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          sentBodies.add(body);
          if (returnConflict) {
            return http.Response(
              jsonEncode({'code': 'CONFLICT', 'message': 'stale_profile'}),
              409,
            );
          }
          return http.Response(
            jsonEncode({
              'displayName': 'Tester',
              'version': (body['expectedVersion'] as int? ?? 1) + 1,
              'styleProfile': {'hairType': 'wavy'},
              'preferences': {'maintenancePreference': 'low'},
              'settings': const <String, dynamic>{},
            }),
            200,
          );
        });

        final repo = UserProfileRepositoryImpl(
          client: UserProfileClient(client: mockHttp),
        );

        final sRes = await repo.updateStyleAttributes({
          'hairType': 'wavy',
          'expectedVersion': 3,
        });
        expect(sRes, isNotNull);
        expect(sentBodies.last['expectedVersion'], 3);

        final pRes = await repo.updatePreferenceFields({
          'maintenancePreference': 'low',
          'expectedVersion': 4,
        });
        expect(pRes, isNotNull);
        expect(sentBodies.last['expectedVersion'], 4);

        final stRes = await repo.updateSettings({
          'hairPreferences': <String>[],
          'expectedVersion': 5,
        });
        expect(stRes, isNotNull);
        expect(sentBodies.last['expectedVersion'], 5);
        expect(
          (sentBodies.last['settings'] as Map<String, dynamic>).containsKey(
            'expectedVersion',
          ),
          isFalse,
        );

        returnConflict = true;
        final conflictRes = await repo.updatePreferenceFields({
          'maintenancePreference': 'high',
          'expectedVersion': 5,
        });
        expect(conflictRes, isNull);
      },
    );
  });
}
