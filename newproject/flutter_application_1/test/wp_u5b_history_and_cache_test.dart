import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/attribute_history_section.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeProfileClient extends UserProfileClient {
  _FakeProfileClient({required this.initialProfile});

  UserProfile? initialProfile;
  UserProfile? nextGetProfile;
  final Map<String, dynamic> _styleJson = {
    'styleType': 'Classic',
    'faceShape': 'oval',
  };

  @override
  Future<UserProfile?> getProfile() async => nextGetProfile ?? initialProfile;

  @override
  Future<UserProfile?> updateProfile({
    int? expectedVersion,
    String? styleType,
    List<String>? preferredOccasions,
    Map<String, dynamic>? styleProfile,
    Map<String, dynamic>? preferences,
    Map<String, dynamic>? settings,
  }) async {
    final current = initialProfile!;
    final nextVersion = current.version + 1;
    if (styleType != null) {
      _styleJson['styleType'] = styleType;
    }
    if (styleProfile != null) {
      for (final entry in styleProfile.entries) {
        if (entry.value == null) {
          _styleJson.remove(entry.key);
        } else {
          _styleJson[entry.key] = entry.value;
        }
      }
    }
    final updated = UserProfile.fromJson({
      'userId': 'owner-a',
      'version': nextVersion,
      'styleProfile': Map<String, dynamic>.from(_styleJson),
      'preferences': {'preferredOccasions': <String>[]},
      'settings': <String, dynamic>{},
    });
    initialProfile = updated;
    return updated;
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    AuthSession.resetForTest();
  });

  tearDown(() {
    AuthSession.resetForTest();
  });

  group('UserProfileRepositoryImpl same-account cache consistency', () {
    test('updates and clears propagate across repository instances', () async {
      await AuthSession.saveSession('owner-a-token');
      final client = _FakeProfileClient(
        initialProfile: UserProfile.fromJson({
          'userId': 'owner-a',
          'version': 1,
          'styleProfile': {'styleType': 'Classic', 'faceShape': 'oval'},
          'preferences': {'preferredOccasions': <String>[]},
          'settings': <String, dynamic>{},
        }),
      );
      final repoA = UserProfileRepositoryImpl(client: client);
      final repoB = UserProfileRepositoryImpl(client: client);

      await repoA.fetchProfile();
      await repoB.fetchProfile();
      expect(repoB.cachedProfile?.styleProfile.styleType, 'Classic');

      await repoA.updateStyleType('Minimalist');
      expect(repoB.cachedProfile?.styleProfile.styleType, 'Minimalist');
      expect(repoB.cachedProfile?.version, 2);

      final fetchedB = await repoB.fetchProfile(forceRefresh: false);
      expect(fetchedB?.styleProfile.styleType, 'Minimalist');

      // Pending edits in repoB remain protected
      repoB.recordPendingEdit(field: 'skinTone', value: 'w03');
      await repoA.updateStyleAttributes({'faceShape': null});
      expect(repoB.cachedProfile?.styleProfile.faceShape, isNull);
      final withPending = await repoB.fetchProfile(forceRefresh: false);
      expect(withPending?.styleProfile.skinTone, 'w03');

      // Stale lower-version GET response in repoB is rejected
      client.nextGetProfile = UserProfile.fromJson({
        'userId': 'owner-a',
        'version': 1,
        'styleProfile': {'styleType': 'StaleStyle', 'faceShape': 'oval'},
        'preferences': {'preferredOccasions': <String>[]},
        'settings': <String, dynamic>{},
      });
      final freshB = await repoB.fetchProfile(forceRefresh: true);
      expect(freshB?.version, 3);
      expect(freshB?.styleProfile.styleType, 'Minimalist');

      // Account transition invalidates both instances
      await AuthSession.saveSession('owner-b-token');
      expect(repoA.cachedProfile, isNull);
      expect(repoB.cachedProfile, isNull);
    });
  });

  group('AttributeHistorySection presentation readiness', () {
    testWidgets('distinguishes corrections and scales cleanly', (tester) async {
      final entries = [
        AttributeHistoryEntry(
          id: '1',
          attributeKey: 'faceShape',
          classification: AttributeHistoryClassification.correction,
          outcome: 'accepted',
          previousValue: 'oval',
          acceptedValue: 'heart',
          recordedAt: DateTime.utc(2026, 12, 11),
        ),
        AttributeHistoryEntry(
          id: '2',
          attributeKey: 'hairType',
          classification: AttributeHistoryClassification.physicalChange,
          outcome: 'accepted',
          previousValue: 'straight',
          acceptedValue: 'wavy',
          recordedAt: DateTime.utc(2026, 12, 10),
        ),
        AttributeHistoryEntry(
          id: '3',
          attributeKey: 'faceShape',
          classification: AttributeHistoryClassification.physicalChange,
          outcome: 'rejected',
          previousValue: 'oval',
          acceptedValue: 'square',
          recordedAt: DateTime.utc(2026, 12, 9),
        ),
      ];

      for (final scale in [1.0, 1.75, 2.0]) {
        await tester.pumpWidget(
          MediaQuery(
            data: MediaQueryData(
              size: const Size(390, 844),
              textScaler: TextScaler.linear(scale),
            ),
            child: MaterialApp(
              home: Scaffold(
                body: SingleChildScrollView(
                  child: AttributeHistorySection(entries: entries),
                ),
              ),
            ),
          ),
        );
        expect(find.text('Correction of inaccurate value'), findsOneWidget);
        expect(find.text('Observed attribute change'), findsOneWidget);
        expect(find.textContaining('square'), findsNothing);
        expect(tester.takeException(), isNull);
      }
    });
  });
}
