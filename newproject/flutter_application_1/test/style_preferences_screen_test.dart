import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/preferences_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class FakeStylePreferenceRepo
    implements UserProfileRepository, StylePreferenceRepository {
  FakeStylePreferenceRepo({UserProfile? initialProfile})
    : _profile = initialProfile;

  UserProfile? _profile;
  bool failStylePreferences = false;
  int stylePreferenceStatus = 200;
  int stylePreferenceUpdateCount = 0;
  int? lastExpectedVersion;
  Map<String, List<String>>? lastStylePreferences;
  final List<Map<String, dynamic>> preferenceFieldUpdates = [];

  @override
  UserProfile? get cachedProfile => _profile;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    return _profile;
  }

  @override
  void recordPendingEdit({required String field, required dynamic value}) {}

  @override
  void clearPendingEdits() {}

  @override
  Map<String, dynamic> get pendingEdits => const {};

  @override
  void clearCache() {
    _profile = null;
  }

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
  ) async {
    preferenceFieldUpdates.add(Map.from(patch));
    final prefs = Map<String, dynamic>.from(_profile?.preferences ?? {})
      ..addAll(patch);
    _profile = _profile!.copyWith(
      preferences: prefs,
      version: _profile!.version + 1,
    );
    return _profile;
  }

  @override
  Future<({int status, UserProfile? profile})> updateStylePreferences({
    required int expectedVersion,
    required Map<String, List<String>> preferences,
  }) async {
    stylePreferenceUpdateCount++;
    lastExpectedVersion = expectedVersion;
    lastStylePreferences = {
      for (final entry in preferences.entries)
        entry.key: List<String>.from(entry.value),
    };
    if (stylePreferenceStatus != 200) {
      return (status: stylePreferenceStatus, profile: null);
    }
    if (failStylePreferences) return (status: 0, profile: null);
    final current = Map<String, dynamic>.from(
      (_profile?.preferences['stylePreferences'] as Map?) ?? const {},
    );
    for (final entry in preferences.entries) {
      current[entry.key] = entry.value;
    }
    final prefs = Map<String, dynamic>.from(_profile!.preferences)
      ..['stylePreferences'] = current;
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
  Map<String, List<String>> stylePreferences = const {},
  Map<String, dynamic> extraPreferences = const {},
}) => UserProfile(
  displayName: 'Test User',
  styleProfile: const UserStyleProfile(styleType: 'Classic'),
  preferences: {
    ...extraPreferences,
    if (stylePreferences.isNotEmpty) 'stylePreferences': stylePreferences,
  },
  stylePreferenceOptions: const {
    'preferredAesthetics': {'minimalist': 'Minimalist', 'classic': 'Classic'},
    'dislikedAesthetics': {'minimalist': 'Minimalist', 'classic': 'Classic'},
    'preferredColors': {'black': 'Black', 'navy': 'Midnight Blue'},
    'dislikedColors': {'black': 'Black', 'navy': 'Midnight Blue'},
    'preferredMaterials': {'suede': 'Suede', 'wool': 'Wool'},
    'excludedMaterials': {'suede': 'Suede', 'wool': 'Wool'},
    'preferredPatterns': {'polka-dot': 'Polka Dot'},
    'dislikedPatterns': {'polka-dot': 'Polka Dot'},
    'preferredGarmentCategories': {'tops': 'Tops'},
    'excludedGarmentCategories': {'tops': 'Tops'},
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
    find.byKey(ValueKey('stylePreference_${field}_$value'));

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

  testWidgets('hydrates server labels and selected values', (tester) async {
    final repo = FakeStylePreferenceRepo(
      initialProfile: _profile(
        stylePreferences: {
          'preferredColors': ['navy'],
        },
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    expect(find.text('Style identity'), findsOneWidget);
    expect(find.text('Preferred colors'), findsOneWidget);
    expect(find.text('Excluded materials'), findsOneWidget);
    expect(find.text('Midnight Blue'), findsWidgets);
    expect(
      tester.widget<FilterChip>(_chip('preferredColors', 'navy')).selected,
      isTrue,
    );
    expect(
      tester.widget<FilterChip>(_chip('preferredColors', 'black')).selected,
      isFalse,
    );
  });

  testWidgets('moves a canonical pattern and saves a garment exclusion', (
    tester,
  ) async {
    final repo = FakeStylePreferenceRepo(
      initialProfile: _profile(
        stylePreferences: {
          'preferredPatterns': ['polka-dot'],
        },
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();
    for (final chip in [
      _chip('dislikedPatterns', 'polka-dot'),
      _chip('excludedGarmentCategories', 'tops'),
    ]) {
      await tester.ensureVisible(chip);
      await tester.tap(chip);
      await tester.pumpAndSettle();
    }
    await _save(tester);
    expect(repo.lastExpectedVersion, 1);
    expect(repo.lastStylePreferences, {
      'preferredPatterns': <String>[],
      'dislikedPatterns': ['polka-dot'],
      'excludedGarmentCategories': ['tops'],
    });
  });

  testWidgets('adds one canonical selection with a sparse versioned save', (
    tester,
  ) async {
    final repo = FakeStylePreferenceRepo(initialProfile: _profile());
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('preferredColors', 'black'));
    await tester.tap(_chip('preferredColors', 'black'));
    await tester.pumpAndSettle();
    expect(
      tester.widget<FilterChip>(_chip('preferredColors', 'black')).selected,
      isTrue,
    );
    await _save(tester);

    expect(repo.stylePreferenceUpdateCount, 1);
    expect(repo.lastExpectedVersion, 1);
    expect(repo.lastStylePreferences, {
      'preferredColors': ['black'],
    });
    expect(repo.preferenceFieldUpdates, isEmpty);
    expect(find.text('Synced: profile details'), findsOneWidget);
  });

  testWidgets('removes a selection and preserves unrelated preferences', (
    tester,
  ) async {
    final repo = FakeStylePreferenceRepo(
      initialProfile: _profile(
        stylePreferences: {
          'preferredColors': ['black', 'navy'],
        },
        extraPreferences: {'dislikes': 'loud prints'},
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('preferredColors', 'black'));
    await tester.tap(_chip('preferredColors', 'black'));
    await tester.pumpAndSettle();
    await _save(tester);

    expect(repo.lastStylePreferences, {
      'preferredColors': ['navy'],
    });
    expect(repo.preferenceFieldUpdates, isEmpty);
    expect(repo.cachedProfile!.preferences['dislikes'], 'loud prints');
  });

  testWidgets('clears one collection explicitly', (tester) async {
    final repo = FakeStylePreferenceRepo(
      initialProfile: _profile(
        stylePreferences: {
          'preferredMaterials': ['suede', 'wool'],
          'preferredColors': ['black'],
        },
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    final clear = find.byKey(
      const ValueKey('stylePreferenceClear_preferredMaterials'),
    );
    await tester.ensureVisible(clear);
    await tester.tap(clear);
    await tester.pumpAndSettle();
    await _save(tester);

    expect(repo.lastStylePreferences, {'preferredMaterials': <String>[]});
  });

  testWidgets('moving a value between groups sends both changes', (
    tester,
  ) async {
    final repo = FakeStylePreferenceRepo(
      initialProfile: _profile(
        stylePreferences: {
          'dislikedColors': ['black'],
        },
      ),
    );
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('preferredColors', 'black'));
    await tester.tap(_chip('preferredColors', 'black'));
    await tester.pumpAndSettle();

    expect(
      find.textContaining('Moved black to preferred colors'),
      findsOneWidget,
    );
    await _save(tester);

    expect(repo.lastStylePreferences, {
      'preferredColors': ['black'],
      'dislikedColors': <String>[],
    });
  });

  testWidgets('failed save preserves the draft', (tester) async {
    final repo = FakeStylePreferenceRepo(initialProfile: _profile())
      ..failStylePreferences = true;
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('preferredAesthetics', 'minimalist'));
    await tester.tap(_chip('preferredAesthetics', 'minimalist'));
    await tester.pumpAndSettle();
    await _save(tester);

    expect(
      tester
          .widget<FilterChip>(_chip('preferredAesthetics', 'minimalist'))
          .selected,
      isTrue,
    );
    expect(find.textContaining('Sync failed'), findsOneWidget);
  });

  testWidgets('stale version shows a conflict and does not retry', (
    tester,
  ) async {
    final repo = FakeStylePreferenceRepo(initialProfile: _profile())
      ..stylePreferenceStatus = 409;
    await tester.pumpWidget(
      _wrap(PreferencesScreen(userProfileRepository: repo)),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(_chip('preferredColors', 'black'));
    await tester.tap(_chip('preferredColors', 'black'));
    await tester.pumpAndSettle();
    await _save(tester);

    expect(repo.stylePreferenceUpdateCount, 1);
    expect(
      find.textContaining('Preferences changed elsewhere'),
      findsOneWidget,
    );
    expect(find.text('Refresh profile'), findsOneWidget);
    expect(
      tester.widget<FilterChip>(_chip('preferredColors', 'black')).selected,
      isTrue,
    );
  });
}
