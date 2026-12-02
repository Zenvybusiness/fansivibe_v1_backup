import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/preferences_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class FakeLifestyleRepo
    implements UserProfileRepository, LifestyleRepository {
  FakeLifestyleRepo({UserProfile? initialProfile}) : _profile = initialProfile;

  UserProfile? _profile;
  bool fail = false;
  int status = 200;
  int updateCount = 0;
  int? lastExpectedVersion;
  Map<String, dynamic>? lastLifestyle;

  @override
  UserProfile? get cachedProfile => _profile;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async =>
      _profile;

  @override
  void recordPendingEdit({required String field, required dynamic value}) {}

  @override
  void clearPendingEdits() {}

  @override
  Map<String, dynamic> get pendingEdits => const {};

  @override
  void clearCache() => _profile = null;

  @override
  Future<UserProfile?> updateStyleType(String styleType) async => _profile;

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async => _profile;

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async =>
      _profile;

  @override
  Future<UserProfile?> updateStyleAttributes(
    Map<String, dynamic> patch,
  ) async => _profile;

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async => _profile;

  @override
  Future<({int status, UserProfile? profile})> updateLifestyle({
    required int expectedVersion,
    required Map<String, dynamic> lifestyle,
  }) async {
    updateCount++;
    lastExpectedVersion = expectedVersion;
    lastLifestyle = Map<String, dynamic>.from(lifestyle);
    if (status != 200) return (status: status, profile: null);
    if (fail) return (status: 0, profile: null);
    final current = Map<String, dynamic>.from(
      (_profile?.preferences['lifestyle'] as Map?) ?? const {},
    );
    for (final entry in lifestyle.entries) {
      if (entry.value == null) {
        current.remove(entry.key);
      } else {
        current[entry.key] = entry.value;
      }
    }
    final prefs = Map<String, dynamic>.from(_profile!.preferences)
      ..['lifestyle'] = current;
    _profile = _profile!.copyWith(
      preferences: prefs,
      version: expectedVersion + 1,
    );
    return (status: 200, profile: _profile);
  }

  @override
  Future<bool> deleteAccount() async => false;
}

UserProfile _profile({
  int version = 1,
  Map<String, dynamic> lifestyle = const {},
  Map<String, dynamic> extraPreferences = const {},
}) => UserProfile(
  displayName: 'Test User',
  styleProfile: const UserStyleProfile(styleType: 'Classic'),
  preferences: {...extraPreferences, if (lifestyle.isNotEmpty) 'lifestyle': lifestyle},
  lifestyleOptions: const {
    'dailyRoutine': {
      'mostly_seated': 'Mostly seated',
      'mixed': 'Mixed',
      'physically_active': 'Physically active',
    },
    'workEnvironment': {'office': 'Office', 'remote': 'Remote'},
    'regularActivities': {'walking': 'Walking', 'commuting': 'Commuting'},
    'comfortRequirements': {'warmth': 'Warmth', 'breathable_clothing': 'Breathable clothing'},
    'dressRequirements': {'casual': 'Casual', 'smart_casual': 'Smart casual'},
  },
  version: version,
  hasServerVersion: true,
);

Widget _wrap(Widget child) => MaterialApp(theme: ThemeData.dark(), home: child);

Future<void> _save(WidgetTester tester) async {
  final save = find.text('Save profile details');
  await tester.ensureVisible(save);
  await tester.tap(save);
  await tester.pumpAndSettle();
}

Finder _chip(String field, String value) =>
    find.byKey(ValueKey('lifestyle_${field}_$value'));

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('token-a');
    LearningService.instance.resetForTest();
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  testWidgets('hydrates lifestyle labels, selections and note', (tester) async {
    final repo = FakeLifestyleRepo(
      initialProfile: _profile(
        lifestyle: {
          'dailyRoutine': 'mixed',
          'workEnvironment': ['office'],
          'lifestyleNote': 'Commutes by bike',
        },
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    expect(find.text('Lifestyle & everyday requirements'), findsOneWidget);
    expect(find.text('Work environment'), findsOneWidget);
    expect(
      tester.widget<FilterChip>(_chip('workEnvironment', 'office')).selected,
      isTrue,
    );
    expect(
      tester.widget<FilterChip>(_chip('workEnvironment', 'remote')).selected,
      isFalse,
    );
    expect(find.text('Commutes by bike'), findsOneWidget);
    expect(find.text('Mixed'), findsWidgets);
  });

  testWidgets('adds one selection and saves a sparse versioned patch', (
    tester,
  ) async {
    final repo = FakeLifestyleRepo(initialProfile: _profile());
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('workEnvironment', 'remote'));
    await tester.tap(_chip('workEnvironment', 'remote'));
    await tester.pumpAndSettle();
    await _save(tester);

    expect(repo.updateCount, 1);
    expect(repo.lastExpectedVersion, 1);
    expect(repo.lastLifestyle, {
      'workEnvironment': ['remote'],
    });
    expect(find.text('Synced: profile details'), findsOneWidget);
  });

  testWidgets('clears a collection explicitly and removes a routine', (
    tester,
  ) async {
    final repo = FakeLifestyleRepo(
      initialProfile: _profile(
        lifestyle: {
          'dailyRoutine': 'mixed',
          'workEnvironment': ['office'],
        },
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    final clear = find.byKey(const ValueKey('lifestyleClear_workEnvironment'));
    await tester.ensureVisible(clear);
    await tester.tap(clear);
    await tester.pumpAndSettle();

    final routine = find.byKey(const ValueKey('lifestyle_Dailyroutine'));
    await tester.ensureVisible(routine);
    await tester.tap(routine);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Not set').last);
    await tester.pumpAndSettle();
    await _save(tester);

    expect(repo.lastLifestyle, {
      'dailyRoutine': null,
      'workEnvironment': <String>[],
    });
  });

  testWidgets('edits the optional note and clears it', (tester) async {
    final repo = FakeLifestyleRepo(initialProfile: _profile());
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    final note = find.byKey(const ValueKey('lifestyleNote'));
    await tester.ensureVisible(note);
    await tester.enterText(note, '  Long days on my feet  ');
    await tester.pumpAndSettle();
    await _save(tester);
    expect(repo.lastLifestyle, {'lifestyleNote': 'Long days on my feet'});

    await tester.enterText(note, '   ');
    await tester.pumpAndSettle();
    await _save(tester);
    expect(repo.lastLifestyle, {'lifestyleNote': null});
  });

  testWidgets('failed save keeps the draft and reports the error', (
    tester,
  ) async {
    final repo = FakeLifestyleRepo(initialProfile: _profile());
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('dressRequirements', 'casual'));
    await tester.tap(_chip('dressRequirements', 'casual'));
    await tester.pumpAndSettle();
    repo.fail = true;
    await _save(tester);

    expect(
      tester.widget<FilterChip>(_chip('dressRequirements', 'casual')).selected,
      isTrue,
    );
    expect(find.textContaining('Sync failed'), findsOneWidget);
  });

  testWidgets('stale version shows a conflict and does not retry', (
    tester,
  ) async {
    final repo = FakeLifestyleRepo(initialProfile: _profile());
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('regularActivities', 'walking'));
    await tester.tap(_chip('regularActivities', 'walking'));
    await tester.pumpAndSettle();
    repo.status = 409;
    await _save(tester);

    expect(repo.updateCount, 1);
    expect(find.textContaining('changed elsewhere'), findsOneWidget);
  });

  testWidgets('accepted response hydrates the server-normalized values', (
    tester,
  ) async {
    final repo = FakeLifestyleRepo(initialProfile: _profile());
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('comfortRequirements', 'warmth'));
    await tester.tap(_chip('comfortRequirements', 'warmth'));
    await tester.pumpAndSettle();
    await _save(tester);

    expect(
      tester.widget<FilterChip>(_chip('comfortRequirements', 'warmth')).selected,
      isTrue,
    );
    expect(repo.cachedProfile!.preferences['lifestyle'], {
      'comfortRequirements': ['warmth'],
    });
  });

  testWidgets('an account without lifestyle hydrates empty fields', (
    tester,
  ) async {
    final repo = FakeLifestyleRepo(initialProfile: _profile());
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    expect(
      tester.widget<FilterChip>(_chip('workEnvironment', 'office')).selected,
      isFalse,
    );
    expect(find.text('None selected'), findsWidgets);
  });

  testWidgets('saving lifestyle preserves unrelated style preferences', (
    tester,
  ) async {
    final repo = FakeLifestyleRepo(
      initialProfile: _profile(
        extraPreferences: {
          'stylePreferences': {
            'preferredColors': ['black'],
          },
        },
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('workEnvironment', 'office'));
    await tester.tap(_chip('workEnvironment', 'office'));
    await tester.pumpAndSettle();
    await _save(tester);

    expect(repo.cachedProfile!.preferences['stylePreferences'], {
      'preferredColors': ['black'],
    });
  });
}
