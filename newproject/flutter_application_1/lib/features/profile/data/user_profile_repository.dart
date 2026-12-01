import 'dart:async';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

/// Contract for backend-authoritative profile hydration.
///
/// PostgreSQL/backend is the canonical authority for persisted profile information.
/// Flutter [LocalStorage] is a cache and transient interaction layer, not an
/// independent canonical profile.
abstract class UserProfileRepository {
  /// Loads the profile from the authoritative backend endpoint `GET /v1/users/me`.
  /// If [forceRefresh] is true, bypasses the in-memory cache.
  Future<UserProfile?> fetchProfile({bool forceRefresh = false});

  /// The currently cached in-memory profile, if any.
  UserProfile? get cachedProfile;

  /// Records an unsynchronized local edit so that subsequent hydrations do
  /// not silently discard pending user input before backend sync.
  void recordPendingEdit({required String field, required dynamic value});

  /// Clears any pending edits.
  void clearPendingEdits();

  /// Gets the map of currently pending unsynchronized edits.
  Map<String, dynamic> get pendingEdits;

  /// Clears all cached profile data and resets request generation tracking.
  void clearCache();

  /// Updates the user's style archetype (e.g. Minimalist, Classic, Streetwear).
  ///
  /// Persists to the canonical backend via `PATCH /v1/users/me` when authenticated.
  /// Returns the updated [UserProfile] on confirmed backend persistence, or null on failure.
  Future<UserProfile?> updateStyleType(String styleType);

  /// Updates one or more application settings toggles.
  ///
  /// Merges into backend settings JSON via `PATCH /v1/users/me` when authenticated.
  /// Returns the updated [UserProfile] on confirmed backend persistence, or null on failure.
  Future<UserProfile?> updateSettings(Map<String, dynamic> settingsPatch);

  /// Updates preferred occasions list.
  ///
  /// Persists to the canonical backend via `PATCH /v1/users/me` when authenticated.
  /// Returns the updated [UserProfile] on confirmed backend persistence, or null on failure.
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions);

  /// Applies a sparse appearance-profile patch. Null values clear a field.
  Future<UserProfile?> updateStyleAttributes(
    Map<String, dynamic> patch,
  ) async => cachedProfile;

  /// Applies a sparse preference patch. Null values clear a field.
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async => cachedProfile;

  /// Erases the authenticated account. Returns true only on confirmed deletion.
  Future<bool> deleteAccount() async => false;
}

/// Backend-authoritative implementation of [UserProfileRepository].
class UserProfileRepositoryImpl implements UserProfileRepository {
  UserProfileRepositoryImpl({UserProfileClient? client})
    : _client = client ?? UserProfileClient();

  final UserProfileClient _client;
  UserProfile? _sessionProfile;
  int? _profileAuthVersion;

  UserProfile? get _cachedProfile {
    if (_profileAuthVersion != AuthSession.authVersion.value) {
      _sessionProfile = null;
    }
    return _sessionProfile;
  }

  set _cachedProfile(UserProfile? profile) {
    _sessionProfile = profile;
    _profileAuthVersion = AuthSession.authVersion.value;
  }

  final Map<String, dynamic> _sessionEdits = {};
  int? _editsAuthVersion;

  Map<String, dynamic> get _pendingEdits {
    final version = AuthSession.authVersion.value;
    if (_editsAuthVersion != version) {
      _sessionEdits.clear();
      _editsAuthVersion = version;
    }
    return _sessionEdits;
  }

  int _requestGeneration = 0;

  @override
  UserProfile? get cachedProfile {
    final profile = _cachedProfile;
    return AuthSession.isAuthenticated && !isGuestUser ? profile : null;
  }

  @override
  Map<String, dynamic> get pendingEdits => Map.unmodifiable(_pendingEdits);

  @override
  void recordPendingEdit({required String field, required dynamic value}) {
    _pendingEdits[field] = value;
  }

  @override
  void clearPendingEdits() {
    _pendingEdits.clear();
  }

  @override
  void clearCache() {
    _cachedProfile = null;
    _pendingEdits.clear();
    _requestGeneration++;
  }

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    // 1. Unauthenticated state or guest:
    // Guest appearance data must NOT become authenticated profile data (D10 / Batch 1B).
    if (!AuthSession.isAuthenticated || isGuestUser) {
      return null;
    }

    // 2. Return memory cache if available and not forced to refresh.
    if (!forceRefresh && _cachedProfile != null) {
      return _applyPendingEdits(_cachedProfile!);
    }

    // Increment generation ID to prevent stale asynchronous responses from
    // overwriting newer state.
    final generation = ++_requestGeneration;
    final authVersion = AuthSession.authVersion.value;

    try {
      final remoteProfile = await _client.getProfile();
      if (authVersion != AuthSession.authVersion.value || isGuestUser) {
        return null;
      }

      // Stale response protection: if another request was initiated, discard this response.
      if (generation != _requestGeneration) {
        debugPrint(
          'UserProfileRepository: Discarding stale response (gen $generation < $_requestGeneration)',
        );
        return _cachedProfile != null
            ? _applyPendingEdits(_cachedProfile!)
            : null;
      }

      if (remoteProfile != null) {
        // Version protection: do not let an older profile version overwrite a newer one.
        if (_cachedProfile != null &&
            remoteProfile.version < _cachedProfile!.version) {
          debugPrint(
            'UserProfileRepository: Discarding older version (${remoteProfile.version} < ${_cachedProfile!.version})',
          );
          return _applyPendingEdits(_cachedProfile!);
        }

        _cachedProfile = remoteProfile;
        _syncToLocalStorage(remoteProfile);
        return _applyPendingEdits(remoteProfile);
      }
    } catch (e) {
      debugPrint('UserProfileRepository: fetchProfile error: $e');
    }

    if (authVersion != AuthSession.authVersion.value || isGuestUser) {
      return null;
    }

    // 3. Fallback on network failure: return cached profile or LocalStorage cache.
    if (_cachedProfile != null) {
      return _applyPendingEdits(_cachedProfile!);
    }

    final fallback = _readFromLocalStorage();
    if (fallback != null) {
      _cachedProfile = fallback;
      return _applyPendingEdits(fallback);
    }

    return null;
  }

  @override
  Future<bool> deleteAccount() async {
    if (!AuthSession.isAuthenticated || isGuestUser) return false;
    final deleted = await _client.deleteAccount();
    if (!deleted) return false;
    clearCache();
    return true;
  }

  UserProfile _applyPendingEdits(UserProfile profile) {
    if (_pendingEdits.isEmpty) return profile;

    var style = profile.styleProfile;
    var name = profile.displayName;

    if (_pendingEdits.containsKey('displayName')) {
      name = _pendingEdits['displayName'] as String? ?? name;
    }
    if (_pendingEdits.containsKey('faceShape')) {
      style = style.copyWith(faceShape: _pendingEdits['faceShape'] as String?);
    }
    if (_pendingEdits.containsKey('skinTone')) {
      style = style.copyWith(skinTone: _pendingEdits['skinTone'] as String?);
    }
    if (_pendingEdits.containsKey('bodyType')) {
      style = style.copyWith(bodyType: _pendingEdits['bodyType'] as String?);
    }
    if (_pendingEdits.containsKey('styleType')) {
      style = style.copyWith(styleType: _pendingEdits['styleType'] as String?);
    }

    return profile.copyWith(displayName: name, styleProfile: style);
  }

  UserProfile? _acceptUpdate(UserProfile? updated, int authVersion) {
    if (updated == null ||
        authVersion != AuthSession.authVersion.value ||
        isGuestUser) {
      return null;
    }
    final cached = _cachedProfile;
    if (cached != null && updated.version < cached.version) {
      return _applyPendingEdits(cached);
    }
    _cachedProfile = updated;
    _syncToLocalStorage(updated);
    return _applyPendingEdits(updated);
  }

  @override
  Future<UserProfile?> updateStyleType(String styleType) async {
    final cleanStyle = styleType.trim();
    if (cleanStyle.isEmpty) return null;

    if (!AuthSession.isAuthenticated || isGuestUser) {
      LearningService.instance.setStyleType(cleanStyle);
      LocalStorage.vibe = cleanStyle;
      final currentMap = Map<String, dynamic>.from(LocalStorage.userProfile);
      currentMap['styleType'] = cleanStyle;
      LocalStorage.userProfile = currentMap;
      if (_cachedProfile != null) {
        final updatedStyle = _cachedProfile!.styleProfile.copyWith(
          styleType: cleanStyle,
        );
        _cachedProfile = _cachedProfile!.copyWith(styleProfile: updatedStyle);
        return _cachedProfile;
      }
      return UserProfile(
        displayName: LocalStorage.displayName ?? '',
        styleProfile: UserStyleProfile(styleType: cleanStyle),
        version: 1,
      );
    }

    final authVersion = AuthSession.authVersion.value;
    try {
      final updated = await _client.updateProfile(styleType: cleanStyle);
      return _acceptUpdate(updated, authVersion);
    } catch (e) {
      debugPrint('UserProfileRepositoryImpl: updateStyleType error: $e');
    }
    return null;
  }

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    if (settingsPatch.isEmpty) return _cachedProfile;

    if (!AuthSession.isAuthenticated || isGuestUser) {
      final current = Map<String, dynamic>.from(LocalStorage.settings);
      current.addAll(settingsPatch);
      LocalStorage.settings = current;
      if (_cachedProfile != null) {
        final updatedSettings = Map<String, dynamic>.from(
          _cachedProfile!.settings,
        )..addAll(settingsPatch);
        _cachedProfile = _cachedProfile!.copyWith(settings: updatedSettings);
        return _cachedProfile;
      }
      return UserProfile(
        displayName: LocalStorage.displayName ?? '',
        styleProfile: const UserStyleProfile(),
        settings: current,
        version: 1,
      );
    }

    final authVersion = AuthSession.authVersion.value;
    try {
      final updated = await _client.updateProfile(settings: settingsPatch);
      return _acceptUpdate(updated, authVersion);
    } catch (e) {
      debugPrint('UserProfileRepositoryImpl: updateSettings error: $e');
    }
    return null;
  }

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async {
    if (!AuthSession.isAuthenticated || isGuestUser) {
      LearningService.instance.replacePreferredOccasions(occasions);
      if (_cachedProfile != null) {
        final updatedPrefs = Map<String, dynamic>.from(
          _cachedProfile!.preferences,
        );
        updatedPrefs['preferredOccasions'] = occasions;
        _cachedProfile = _cachedProfile!.copyWith(preferences: updatedPrefs);
        return _cachedProfile;
      }
      return null;
    }

    final authVersion = AuthSession.authVersion.value;
    try {
      final updated = await _client.updateProfile(
        preferredOccasions: occasions,
      );
      final accepted = _acceptUpdate(updated, authVersion);
      if (accepted != null && identical(updated, _cachedProfile)) {
        LearningService.instance.replacePreferredOccasions(occasions);
      }
      return accepted;
    } catch (e) {
      debugPrint(
        'UserProfileRepositoryImpl: updatePreferredOccasions error: $e',
      );
    }
    return null;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(Map<String, dynamic> patch) async {
    if (patch.isEmpty) return _cachedProfile;
    final allowed = {
      'faceShape',
      'skinTone',
      'bodyType',
      'hairType',
      'hairDensity',
      'styleType',
    };
    final clean = {
      for (final entry in patch.entries)
        if (allowed.contains(entry.key)) entry.key: entry.value,
    };
    if (clean.isEmpty) return _cachedProfile;

    if (!AuthSession.isAuthenticated || isGuestUser) {
      _applyLocalProfilePatch(stylePatch: clean);
      if (_cachedProfile != null) {
        _cachedProfile = _cachedProfile!.copyWith(
          styleProfile: _cachedProfile!.styleProfile.applyPatch(clean),
        );
        return _cachedProfile;
      }
      return null;
    }

    final authVersion = AuthSession.authVersion.value;
    try {
      final updated = await _client.updateProfile(styleProfile: clean);
      return _acceptUpdate(updated, authVersion);
    } catch (e) {
      debugPrint('UserProfileRepositoryImpl: updateStyleAttributes error: $e');
    }
    return null;
  }

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async {
    if (patch.isEmpty) return _cachedProfile;
    final allowed = {
      'appearanceGoals',
      'dislikes',
      'maintenancePreference',
      'maxBudget',
    };
    final clean = {
      for (final entry in patch.entries)
        if (allowed.contains(entry.key)) entry.key: entry.value,
    };
    if (clean.isEmpty) return _cachedProfile;

    if (!AuthSession.isAuthenticated || isGuestUser) {
      _applyLocalProfilePatch(preferencePatch: clean);
      if (_cachedProfile != null) {
        _cachedProfile = _cachedProfile!.applyPreferencePatch(clean);
        return _cachedProfile;
      }
      return null;
    }

    final authVersion = AuthSession.authVersion.value;
    try {
      final updated = await _client.updateProfile(preferences: clean);
      return _acceptUpdate(updated, authVersion);
    } catch (e) {
      debugPrint('UserProfileRepositoryImpl: updatePreferenceFields error: $e');
    }
    return null;
  }

  void _applyLocalProfilePatch({
    Map<String, dynamic>? stylePatch,
    Map<String, dynamic>? preferencePatch,
  }) {
    final current = Map<String, dynamic>.from(LocalStorage.userProfile);
    final preferences = current['profilePreferences'] is Map
        ? Map<String, dynamic>.from(current['profilePreferences'] as Map)
        : <String, dynamic>{};

    stylePatch?.forEach((key, value) {
      if (value == null) {
        current.remove(key);
      } else {
        current[key] = value;
      }
    });
    preferencePatch?.forEach((key, value) {
      if (value == null) {
        preferences.remove(key);
      } else {
        preferences[key] = value;
      }
    });
    if (preferences.isNotEmpty) current['profilePreferences'] = preferences;
    if (current.isNotEmpty) LocalStorage.userProfile = current;
  }

  void _syncToLocalStorage(UserProfile profile) {
    if (profile.displayName.isNotEmpty) {
      LocalStorage.displayName = profile.displayName;
    }

    final currentMap = Map<String, dynamic>.from(LocalStorage.userProfile);

    final style = profile.styleProfile;
    for (final entry in {
      'faceShape': style.faceShape,
      'skinTone': style.skinTone,
      'bodyType': style.bodyType,
      'hairType': style.hairType,
      'hairDensity': style.hairDensity,
    }.entries) {
      if (entry.value != null) {
        currentMap[entry.key] = entry.value;
      } else {
        currentMap.remove(entry.key);
      }
    }
    if (style.styleType != null && style.styleType!.isNotEmpty) {
      currentMap['styleType'] = style.styleType;
      LocalStorage.vibe = style.styleType;
      LearningService.instance.setStyleType(style.styleType!);
    } else {
      currentMap.remove('styleType');
    }
    if (style.sourceRunId != null) {
      currentMap['sourceRunId'] = style.sourceRunId;
    } else {
      currentMap.remove('sourceRunId');
    }

    final storedPreferences = currentMap['profilePreferences'] is Map
        ? Map<String, dynamic>.from(currentMap['profilePreferences'] as Map)
        : <String, dynamic>{};
    for (final key in const [
      'appearanceGoals',
      'dislikes',
      'maintenancePreference',
      'maxBudget',
    ]) {
      final value = profile.preferences[key];
      if (value != null) {
        storedPreferences[key] = value;
      } else {
        storedPreferences.remove(key);
      }
    }
    if (storedPreferences.isNotEmpty) {
      currentMap['profilePreferences'] = storedPreferences;
    } else {
      currentMap.remove('profilePreferences');
    }

    // Preserve Batch 1A provenance keys.
    style.extra.forEach((k, v) {
      if (k.startsWith('_provenance_')) {
        currentMap[k] = v;
      }
    });

    LocalStorage.userProfile = currentMap;

    // Sync settings to LocalStorage as well
    if (profile.settings.isNotEmpty) {
      final currentSettings = Map<String, dynamic>.from(LocalStorage.settings);
      currentSettings.addAll(profile.settings);
      LocalStorage.settings = currentSettings;
    }

    // Sync preferredOccasions if present
    final occs =
        profile.preferences['preferredOccasions'] ??
        profile.preferences['preferred_occasions'];
    if (occs is List) {
      final parsed = occs.map((e) => e.toString()).toList();
      LearningService.instance.replacePreferredOccasions(parsed);
    }
  }

  UserProfile? _readFromLocalStorage() {
    final map = LocalStorage.userProfile;
    final name = LocalStorage.displayName ?? '';
    final localSettings = LocalStorage.settings;
    if (map.isEmpty && name.isEmpty && localSettings.isEmpty) return null;

    final style = UserStyleProfile.fromJson(map);
    final localPreferences = map['profilePreferences'] is Map
        ? Map<String, dynamic>.from(map['profilePreferences'] as Map)
        : <String, dynamic>{};
    return UserProfile(
      displayName: name,
      styleProfile: style,
      preferences: localPreferences,
      settings: localSettings,
      version: 1,
    );
  }

  Future<FacialProfileState?> fetchFacialProfile({
    String journey = 'initial',
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) return null;
    final state = await _client.getFacialProfile(journey: journey);
    if (state == null) return null;
    final faceShape = state.profile.canonicalFaceShape;
    if (faceShape != null && faceShape.isNotEmpty) {
      final current = LearningService.instance.face;
      LearningService.instance.setFace(
        current == null
            ? FaceProfile(faceShape: faceShape)
            : FaceProfile(
                faceShape: faceShape,
                skinTone: current.skinTone,
                bodyType: current.bodyType,
                hairType: current.hairType,
                hairDensity: current.hairDensity,
                styleType: current.styleType,
              ),
      );
    }
    return state;
  }
}
