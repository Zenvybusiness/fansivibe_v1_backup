import 'dart:async';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/preference_suggestion.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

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

/// Versioned structured style-preference writes with an authoritative profile read.
abstract interface class StylePreferenceRepository {
  Future<({int status, UserProfile? profile})> updateStylePreferences({
    required int expectedVersion,
    required Map<String, List<String>> preferences,
  });
}

abstract interface class PreferenceSuggestionRepository {
  Future<PreferenceSuggestionBatch?> fetchPreferenceSuggestions();
  Future<({int status, UserProfile? profile})> reviewPreferenceSuggestion({
    required PreferenceSuggestion suggestion,
    required PreferenceSuggestionAction action,
    required int expectedVersion,
  });
}

abstract interface class LearningControlRepository {
  Future<UserProfile?> fetchLearningControls();
  Future<({int status, UserProfile? profile})> updateLearningControls({
    required LearningControlAction action,
    required int expectedVersion,
  });
}

/// Versioned goal operations with an authoritative profile read.
abstract interface class StructuredGoalRepository {
  Future<UserProfile?> fetchStructuredGoalProfile();
  Future<({int status, UserProfile? profile})> updateStructuredGoal({
    required int expectedVersion,
    required Map<String, Object?> edit,
  });
}

/// Versioned lifestyle writes with an authoritative profile read.
abstract interface class LifestyleRepository {
  Future<({int status, UserProfile? profile})> updateLifestyle({
    required int expectedVersion,
    required Map<String, dynamic> lifestyle,
  });
}

/// Backend-authoritative implementation of [UserProfileRepository].
class UserProfileRepositoryImpl
    implements
        UserProfileRepository,
        StructuredGoalRepository,
        StylePreferenceRepository,
        PreferenceSuggestionRepository,
        LearningControlRepository,
        LifestyleRepository {
  UserProfileRepositoryImpl({UserProfileClient? client})
    : _client = client ?? UserProfileClient();

  final UserProfileClient _client;

  Future<List<Map<String, dynamic>>> assessmentRecords() {
    if (isGuestUser) throw StateError('Sign in required');
    return _client.assessmentRecords();
  }

  Future<bool> removeAssessment(String id, int version) async {
    if (isGuestUser) return false;
    final success = await _client.removeAssessment(id, version);
    if (success) {
      clearCache();
      UserSession.notifyProfileChanged();
    }
    return success;
  }

  Future<Map<String, dynamic>> exportPersonalData() async {
    if (isGuestUser || !AuthSession.isAuthenticated) {
      throw StateError('Sign in to export personal data.');
    }
    return _client.exportPersonalData();
  }
  static const _preferenceFields = {
    'appearanceGoals': 'appearance_goals',
    'dislikes': 'dislikes',
    'maintenancePreference': 'maintenance_preference',
    'maxBudget': 'max_budget',
    'recommendationExclusions': 'recommendation_exclusions',
  };
  static UserProfile? _sharedSessionProfile;
  static int? _sharedProfileAuthVersion;
  static String? _sharedProfileToken;
  static int _sharedCacheEpoch = 0;

  UserProfile? _sessionProfile;
  int? _profileAuthVersion;
  String? _profileToken;
  int _instanceSharedEpoch = -1;

  UserProfile? get _cachedProfile {
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    if (_sharedProfileAuthVersion != authVersion ||
        _sharedProfileToken != token) {
      _sharedSessionProfile = null;
      _sharedProfileAuthVersion = authVersion;
      _sharedProfileToken = token;
      _sharedCacheEpoch++;
    }
    if (_profileAuthVersion != authVersion || _profileToken != token) {
      _sessionProfile = null;
      _requiresActionRefresh = false;
      _profileAuthVersion = authVersion;
      _profileToken = token;
    }
    if (_instanceSharedEpoch != _sharedCacheEpoch) {
      _sessionProfile = AuthSession.isAuthenticated && !isGuestUser
          ? _sharedSessionProfile
          : null;
      _instanceSharedEpoch = _sharedCacheEpoch;
    }
    return _sessionProfile;
  }

  set _cachedProfile(UserProfile? profile) {
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    _sessionProfile = profile;
    _profileAuthVersion = authVersion;
    _profileToken = token;
    if (AuthSession.isAuthenticated && !isGuestUser) {
      _sharedSessionProfile = profile;
      _sharedProfileAuthVersion = authVersion;
      _sharedProfileToken = token;
      _sharedCacheEpoch++;
      _instanceSharedEpoch = _sharedCacheEpoch;
    }
    final learning = profile?.learningControls;
    final privacy = profile?.preferences['privacy_controls'];
    final allowShared = privacy == null || (privacy is Map &&
        privacy['persistentPersonalization'] == true &&
        privacy['crossTabPersonalization'] == true);
    if (AuthSession.isAuthenticated &&
        !isGuestUser &&
        learning != null &&
        profile!.hasServerVersion &&
        !profile.isLocalFallback) {
      LearningService.instance.syncBehavioralMirrors(
        allowLocalSignals:
            allowShared && learning.enabled && learning.evidenceCutoffAt == null,
      );
    }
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
  int? _actionAuthVersion;
  int _cacheEpoch = 0;
  bool _requiresActionRefresh = false;

  bool wasExplicitlyConfirmed(UserAttributeProvenance evidence) =>
      evidence.hasExplicitConfirmation;

  bool canReviewAttributes(UserProfile reviewed) =>
      reviewed.hasServerVersion &&
      identical(reviewed, cachedProfile) &&
      _pendingEdits.isEmpty &&
      !_requiresActionRefresh &&
      _actionAuthVersion != AuthSession.authVersion.value;

  Future<ProfileAttributeActionResult> applyAttributeAction({
    required ProfileAttribute attribute,
    required UserProfile reviewed,
    String? replacement,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) {
      return ProfileAttributeActionResult.sessionEnded;
    }
    if (!canReviewAttributes(reviewed)) {
      return ProfileAttributeActionResult.changed;
    }
    final current = reviewed.styleProfile.scalarValue(attribute.name);
    if (current == null || current.trim().isEmpty) {
      return ProfileAttributeActionResult.missing;
    }
    final normalized = replacement == null
        ? null
        : attribute.normalize(replacement);
    if (normalized != null &&
        (normalized.isEmpty || normalized == attribute.normalize(current))) {
      return ProfileAttributeActionResult.invalid;
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final cacheEpoch = _cacheEpoch;
    bool sameSession() =>
        authVersion == AuthSession.authVersion.value &&
        token == AuthSession.token &&
        !isGuestUser &&
        cacheEpoch == _cacheEpoch;

    _actionAuthVersion = authVersion;
    try {
      ProfileAttributeActionResult result;
      try {
        final updated = await _client.applyAttributeAction(
          attribute: attribute,
          reviewed: reviewed,
          replacement: normalized,
        );
        if (!sameSession() || updated == null) {
          return ProfileAttributeActionResult.sessionEnded;
        }
        _acceptUpdate(updated, authVersion);
        if (!identical(updated, _cachedProfile)) {
          return ProfileAttributeActionResult.changed;
        }
        return ProfileAttributeActionResult.saved;
      } on ProfileAttributeActionException catch (error) {
        result = switch (error.statusCode) {
          401 => ProfileAttributeActionResult.sessionEnded,
          404 => ProfileAttributeActionResult.missing,
          409 => ProfileAttributeActionResult.changed,
          422 => ProfileAttributeActionResult.invalid,
          _ => ProfileAttributeActionResult.failed,
        };
      } on TimeoutException {
        result = ProfileAttributeActionResult.timedOut;
      } on Exception {
        result = ProfileAttributeActionResult.failed;
      } on TypeError {
        result = ProfileAttributeActionResult.failed;
      }
      if (!sameSession()) return ProfileAttributeActionResult.sessionEnded;
      if (result != ProfileAttributeActionResult.invalid) {
        _requiresActionRefresh = true;
        await fetchProfile(forceRefresh: true);
      }
      return sameSession() ? result : ProfileAttributeActionResult.sessionEnded;
    } finally {
      if (_actionAuthVersion == authVersion) _actionAuthVersion = null;
    }
  }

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
    _cacheEpoch++;
    _requiresActionRefresh = false;
  }

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) =>
      _fetchProfile(forceRefresh: forceRefresh);

  @override
  Future<UserProfile?> fetchStructuredGoalProfile() async {
    final profile = await _fetchProfile(
      forceRefresh: true,
      authoritativeOnly: true,
    );
    return profile?.structuredGoalSubjects.isNotEmpty == true ? profile : null;
  }

  Future<UserProfile?> _fetchProfile({
    required bool forceRefresh,
    bool authoritativeOnly = false,
  }) async {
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
    final token = AuthSession.token;

    try {
      final remoteProfile = await _client.getProfile();
      if (authVersion != AuthSession.authVersion.value ||
          token != AuthSession.token ||
          isGuestUser) {
        return null;
      }

      // Stale response protection: if another request was initiated, discard this response.
      if (generation != _requestGeneration) {
        debugPrint(
          'UserProfileRepository: Discarding stale response (gen $generation < $_requestGeneration)',
        );
        return !authoritativeOnly && _cachedProfile != null
            ? _applyPendingEdits(_cachedProfile!)
            : null;
      }

      if (remoteProfile != null) {
        if (authoritativeOnly && !remoteProfile.hasServerVersion) {
          return null;
        }
        // Version protection: do not let an older profile version overwrite a newer one.
        final cached = _cachedProfile;
        if (cached != null &&
            !cached.isLocalFallback &&
            remoteProfile.version < cached.version) {
          debugPrint(
            'UserProfileRepository: Discarding older version (${remoteProfile.version} < ${cached.version})',
          );
          return authoritativeOnly ? null : _applyPendingEdits(cached);
        }

        _cachedProfile = remoteProfile;
        _requiresActionRefresh = !remoteProfile.hasServerVersion;
        _syncToLocalStorage(remoteProfile);
        return _applyPendingEdits(remoteProfile);
      }
    } catch (e) {
      debugPrint('UserProfileRepository: fetchProfile error: $e');
    }

    if (authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        isGuestUser) {
      return null;
    }

    if (authoritativeOnly) return null;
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
  Future<({int status, UserProfile? profile})> updateStructuredGoal({
    required int expectedVersion,
    required Map<String, Object?> edit,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) {
      return (status: 0, profile: null);
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final response = await _client.updateStructuredGoal(
      expectedVersion: expectedVersion,
      edit: edit,
    );
    final updated = response.profile;
    if (updated == null ||
        authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return (status: response.status, profile: null);
    }
    final minimumVersion = _cachedProfile?.version ?? expectedVersion;
    if (!updated.hasServerVersion ||
        updated.version < minimumVersion ||
        updated.version < expectedVersion) {
      return (status: 409, profile: null);
    }
    if (edit['action'] != 'edit' && updated.version <= expectedVersion) {
      return (status: 0, profile: null);
    }
    return (
      status: response.status,
      profile: _acceptUpdate(updated, authVersion, expectedToken: token),
    );
  }

  @override
  Future<({int status, UserProfile? profile})> updateStylePreferences({
    required int expectedVersion,
    required Map<String, List<String>> preferences,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser || preferences.isEmpty) {
      return (status: 0, profile: null);
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final response = await _client.updateStylePreferences(
      expectedVersion: expectedVersion,
      preferences: preferences,
    );
    final updated = response.profile;
    if (updated == null ||
        authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return (status: response.status, profile: null);
    }
    final minimumVersion = _cachedProfile?.version ?? expectedVersion;
    if (!updated.hasServerVersion ||
        updated.version < minimumVersion ||
        updated.version < expectedVersion) {
      return (status: 409, profile: null);
    }
    return (
      status: response.status,
      profile: _acceptUpdate(updated, authVersion, expectedToken: token),
    );
  }

  @override
  Future<PreferenceSuggestionBatch?> fetchPreferenceSuggestions() async {
    if (!AuthSession.isAuthenticated || isGuestUser) return null;
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final batch = await _client.getPreferenceSuggestions();
    return account == AuthSession.authVersion.value &&
            token == AuthSession.token &&
            AuthSession.isAuthenticated &&
            !isGuestUser
        ? batch
        : null;
  }

  @override
  Future<({int status, UserProfile? profile})> reviewPreferenceSuggestion({
    required PreferenceSuggestion suggestion,
    required PreferenceSuggestionAction action,
    required int expectedVersion,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) {
      return (status: 0, profile: null);
    }
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final result = await _client.reviewPreferenceSuggestion(
      suggestion: suggestion,
      action: action,
      expectedVersion: expectedVersion,
    );
    if (account != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return (status: 0, profile: null);
    }
    final profile = result.profile;
    if (profile == null) return result;
    final groups = profile.preferences['stylePreferences'];
    final values = groups is Map ? groups[suggestion.group] : null;
    if (!profile.hasServerVersion ||
        profile.version < expectedVersion ||
        profile.version < (_cachedProfile?.version ?? 0) ||
        (action == PreferenceSuggestionAction.accept &&
            (values is! List || !values.contains(suggestion.value)))) {
      return (status: 409, profile: null);
    }
    return (
      status: 200,
      profile: _acceptUpdate(profile, account, expectedToken: token),
    );
  }

  @override
  Future<UserProfile?> fetchLearningControls() =>
      _fetchProfile(forceRefresh: true, authoritativeOnly: true);

  @override
  Future<({int status, UserProfile? profile})> updateLearningControls({
    required LearningControlAction action,
    required int expectedVersion,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) {
      return (status: 0, profile: null);
    }
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final result = await _client.updateLearningControls(
      action: action,
      expectedVersion: expectedVersion,
    );
    if (account != AuthSession.authVersion.value ||
        token != AuthSession.token) {
      return (status: 0, profile: null);
    }
    final profile = result.profile;
    if (profile == null) return result;
    if (!profile.hasServerVersion ||
        profile.version < expectedVersion ||
        profile.version < (_cachedProfile?.version ?? 0)) {
      return (status: 409, profile: null);
    }
    return (status: 200, profile: _acceptUpdate(profile, account));
  }

  Future<UserProfile?> fetchPracticalConstraints() =>
      _fetchProfile(forceRefresh: true, authoritativeOnly: true);

  Future<({int status, UserProfile? profile})> updatePrivacyControls({
    required int expectedVersion,
    required bool persistent,
    required bool crossTab,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) return (status: 0, profile: null);
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final result = await _client.updatePrivacyControls(
      expectedVersion: expectedVersion, persistent: persistent, crossTab: crossTab,
    );
    if (account != AuthSession.authVersion.value || token != AuthSession.token) {
      return (status: 0, profile: null);
    }
    final profile = result.profile;
    if (profile == null) return result;
    final privacy = profile.preferences['privacy_controls'];
    if (!profile.hasServerVersion || profile.version < expectedVersion ||
        profile.version < (_cachedProfile?.version ?? 0) || privacy is! Map ||
        privacy['persistentPersonalization'] != persistent ||
        privacy['crossTabPersonalization'] != crossTab) {
      return (status: 409, profile: null);
    }
    return (status: 200, profile: _acceptUpdate(profile, account, expectedToken: token));
  }

  Future<({int status, UserProfile? profile})> updatePracticalConstraints({
    required int expectedVersion,
    required Map<String, dynamic> constraints,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser || constraints.isEmpty) {
      return (status: 0, profile: null);
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final result = await _client.updatePracticalConstraints(
      expectedVersion: expectedVersion,
      constraints: constraints,
    );
    final accepted = result.profile;
    if (accepted == null ||
        authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return (status: result.status, profile: null);
    }
    if (!accepted.hasServerVersion ||
        accepted.budgetCurrencyOptions.isEmpty ||
        accepted.version < expectedVersion ||
        accepted.version < (_cachedProfile?.version ?? 0)) {
      return (status: 409, profile: null);
    }
    return (
      status: result.status,
      profile: _acceptUpdate(accepted, authVersion, expectedToken: token),
    );
  }

  @override
  Future<({int status, UserProfile? profile})> updateLifestyle({
    required int expectedVersion,
    required Map<String, dynamic> lifestyle,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser || lifestyle.isEmpty) {
      return (status: 0, profile: null);
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final response = await _client.updateLifestyle(
      expectedVersion: expectedVersion,
      lifestyle: lifestyle,
    );
    final updated = response.profile;
    if (updated == null ||
        authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return (status: response.status, profile: null);
    }
    final minimumVersion = _cachedProfile?.version ?? expectedVersion;
    if (!updated.hasServerVersion ||
        updated.version < minimumVersion ||
        updated.version < expectedVersion) {
      return (status: 409, profile: null);
    }
    return (
      status: response.status,
      profile: _acceptUpdate(updated, authVersion, expectedToken: token),
    );
  }

  /// Merges customer-authored Style DNA detail text.
  ///
  /// A `null` value is an explicit removal marker, not an omission.
  Future<({int status, UserProfile? profile})> updateStyleDnaDetails({
    required int expectedVersion,
    required Map<String, Object?> details,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser || details.isEmpty) {
      return (status: 0, profile: null);
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final response = await _client.updateStyleDnaDetails(
      expectedVersion: expectedVersion,
      details: details,
    );
    final updated = response.profile;
    if (updated == null ||
        authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return (status: response.status, profile: null);
    }
    final minimumVersion = _cachedProfile?.version ?? expectedVersion;
    if (!updated.hasServerVersion ||
        updated.version < minimumVersion ||
        updated.version < expectedVersion) {
      return (status: 409, profile: null);
    }
    return (
      status: response.status,
      profile: _acceptUpdate(updated, authVersion, expectedToken: token),
    );
  }

  /// Creates, edits or removes one independent personal styling plan.
  Future<({int status, UserProfile? profile})> updateMyPlan({
    required int expectedVersion,
    required String action,
    String? planId,
    Map<String, Object?>? fields,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) {
      return (status: 0, profile: null);
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final response = await _client.updateMyPlan(
      expectedVersion: expectedVersion,
      action: action,
      planId: planId,
      fields: fields,
    );
    final updated = response.profile;
    if (updated == null ||
        authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return (status: response.status, profile: null);
    }
    final minimumVersion = _cachedProfile?.version ?? expectedVersion;
    if (!updated.hasServerVersion ||
        updated.version < minimumVersion ||
        updated.version < expectedVersion) {
      return (status: 409, profile: null);
    }
    return (
      status: response.status,
      profile: _acceptUpdate(updated, authVersion, expectedToken: token),
    );
  }

  @override
  Future<bool> deleteAccount() async {
    if (!AuthSession.isAuthenticated || isGuestUser) return false;
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final deleted = await _client.deleteAccount();
    if (!deleted) return false;
    if (authVersion == AuthSession.authVersion.value &&
        token == AuthSession.token) {
      clearCache();
    }
    return true;
  }

  UserProfile _applyPendingEdits(UserProfile profile) {
    if (_pendingEdits.isEmpty) return profile;

    var style = profile.styleProfile;
    var name = profile.displayName;

    if (_pendingEdits.containsKey('displayName')) {
      name = _pendingEdits['displayName'] as String? ?? name;
    }
    style = style.applyPatch({
      for (final attribute in ProfileAttribute.values)
        if (_pendingEdits[attribute.name] case final String value)
          attribute.name: value,
    });

    return profile.copyWith(
      displayName: name,
      styleProfile: style,
      attributeEvidence: {
        for (final entry in profile.attributeEvidence.entries)
          if (!_pendingEdits.containsKey(entry.key)) entry.key: entry.value,
      },
    );
  }

  UserProfile? _acceptUpdate(
    UserProfile? updated,
    int authVersion, {
    String? expectedToken,
  }) {
    if (updated == null ||
        authVersion != AuthSession.authVersion.value ||
        (expectedToken != null && expectedToken != AuthSession.token) ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return null;
    }
    final cached = _cachedProfile;
    if (cached != null &&
        !cached.isLocalFallback &&
        updated.version < cached.version) {
      return _applyPendingEdits(cached);
    }
    _cachedProfile = updated;
    _syncToLocalStorage(updated);
    // Only a confirmed same-session authoritative update is announced.
    UserSession.notifyProfileChanged();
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
    final token = AuthSession.token;
    try {
      final updated = await _client.updateProfile(styleType: cleanStyle);
      return _acceptUpdate(updated, authVersion, expectedToken: token);
    } catch (e) {
      debugPrint('UserProfileRepositoryImpl: updateStyleType error: $e');
    }
    return null;
  }

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    final expectedVersion = settingsPatch['expectedVersion'];
    final cleanSettings = {
      for (final entry in settingsPatch.entries)
        if (entry.key != 'expectedVersion') entry.key: entry.value,
    };
    if (cleanSettings.isEmpty) return _cachedProfile;

    if (!AuthSession.isAuthenticated || isGuestUser) {
      final current = Map<String, dynamic>.from(LocalStorage.settings);
      current.addAll(cleanSettings);
      LocalStorage.settings = current;
      if (_cachedProfile != null) {
        final updatedSettings = Map<String, dynamic>.from(
          _cachedProfile!.settings,
        )..addAll(cleanSettings);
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
    final token = AuthSession.token;
    try {
      final updated = await _client.updateProfile(
        settings: cleanSettings,
        expectedVersion: expectedVersion is int ? expectedVersion : null,
      );
      final cached = _cachedProfile;
      if (expectedVersion is int &&
          updated != null &&
          (!updated.hasServerVersion ||
              updated.version < expectedVersion ||
              (cached != null &&
                  cached.hasServerVersion &&
                  updated.version < cached.version))) {
        return null;
      }
      return _acceptUpdate(updated, authVersion, expectedToken: token);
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
    final token = AuthSession.token;
    try {
      final updated = await _client.updateProfile(
        preferredOccasions: occasions,
      );
      return _acceptUpdate(updated, authVersion, expectedToken: token);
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
      ...UserStyleProfile.currentAppearanceFields,
    };
    final clean = {
      for (final entry in patch.entries)
        if (allowed.contains(entry.key)) entry.key: entry.value,
    };
    final contextual = {
      for (final key in ['clothingSizes', 'preferredFits'])
        if (patch.containsKey(key)) key: patch[key],
    };
    if (clean.isEmpty && contextual.isEmpty) return _cachedProfile;

    final writesCurrentAppearance =
        contextual.isNotEmpty ||
        clean.keys.any(UserStyleProfile.currentAppearanceFields.contains);
    if (!AuthSession.isAuthenticated || isGuestUser) {
      if (writesCurrentAppearance) return null;
      _applyLocalProfilePatch(stylePatch: clean);
      return _readFromLocalStorage() ?? UserProfile.empty;
    }

    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    try {
      final expectedVersion = patch['expectedVersion'];
      if (writesCurrentAppearance && expectedVersion is! int) return null;
      final updated = await _client.updateProfile(
        styleProfile: clean,
        preferences: writesCurrentAppearance
            ? {'expectedVersion': expectedVersion, ...contextual}
            : null,
        expectedVersion: expectedVersion is int ? expectedVersion : null,
      );
      final cached = _cachedProfile;
      if ((writesCurrentAppearance || expectedVersion is int) &&
          updated != null &&
          (!updated.hasServerVersion ||
              (expectedVersion is int && updated.version < expectedVersion) ||
              (cached != null &&
                  cached.hasServerVersion &&
                  updated.version < cached.version))) {
        return null;
      }
      return _acceptUpdate(updated, authVersion, expectedToken: token);
    } catch (e) {
      debugPrint('UserProfileRepositoryImpl: updateStyleAttributes error: $e');
    }
    return null;
  }

  Future<UserProfile?> reviewHairBeard({
    required String runId,
    required int expectedVersion,
    required Map<String, Object?> selections,
    required bool confirmBeardClear,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser || selections.isEmpty) {
      return null;
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final updated = await _client.updateProfile(
      preferences: {
        'expectedVersion': expectedVersion,
        'hairBeardReview': {
          'runId': runId,
          'selections': selections,
          'confirmBeardClear': confirmBeardClear,
        },
      },
    );
    final latestVersion = _cachedProfile?.version ?? expectedVersion;
    if (updated == null ||
        !updated.hasServerVersion ||
        updated.version < latestVersion ||
        updated.version < expectedVersion) {
      return null;
    }
    return _acceptUpdate(updated, authVersion, expectedToken: token);
  }

  Future<UserProfile?> reviewSkinBody({
    required String runId,
    required int expectedVersion,
    required Map<String, Object?> selections,
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser || selections.isEmpty) {
      return null;
    }
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final updated = await _client.updateProfile(
      preferences: {
        'expectedVersion': expectedVersion,
        'skinBodyReview': {'runId': runId, 'selections': selections},
      },
    );
    final latestVersion = _cachedProfile?.version ?? expectedVersion;
    if (updated == null ||
        !updated.hasServerVersion ||
        updated.version < latestVersion ||
        updated.version < expectedVersion) {
      return null;
    }
    return _acceptUpdate(updated, authVersion, expectedToken: token);
  }

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async {
    if (patch.isEmpty) return _cachedProfile;
    final clean = {
      for (final entry in patch.entries)
        if (_preferenceFields.containsKey(entry.key)) entry.key: entry.value,
    };
    if (clean.isEmpty) return _cachedProfile;

    final budget = clean['maxBudget'];
    if (budget != null &&
        (budget is! num ||
            !budget.isFinite ||
            budget < 0 ||
            budget > 1000000)) {
      return null;
    }
    if (!AuthSession.isAuthenticated || isGuestUser) {
      if (clean.containsKey('recommendationExclusions')) return null;
      _applyLocalProfilePatch(preferencePatch: clean);
      return _readFromLocalStorage() ?? UserProfile.empty;
    }

    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final expectedVersion = patch['expectedVersion'];
    try {
      final updated = await _client.updateProfile(
        preferences: clean,
        expectedVersion: expectedVersion is int ? expectedVersion : null,
      );
      final cached = _cachedProfile;
      if (expectedVersion is int &&
          updated != null &&
          (!updated.hasServerVersion ||
              updated.version < expectedVersion ||
              (cached != null &&
                  cached.hasServerVersion &&
                  updated.version < cached.version))) {
        return null;
      }
      return _acceptUpdate(updated, authVersion, expectedToken: token);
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
      preferences.remove(_preferenceFields[key]);
      if (value == null) {
        preferences.remove(key);
      } else {
        preferences[key] = value;
      }
    });
    if (preferences.isNotEmpty) {
      current['profilePreferences'] = preferences;
    } else {
      current.remove('profilePreferences');
    }
    LocalStorage.userProfile = current;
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
      LearningService.instance.syncStyleType(style.styleType);
    } else {
      final mirroredStyle = currentMap.remove('styleType');
      if (mirroredStyle != null) {
        if (LocalStorage.vibe == mirroredStyle) LocalStorage.vibe = null;
        final learning = LearningService.instance;
        if (learning.styleType == mirroredStyle) learning.syncStyleType(null);
      }
    }
    if (style.sourceRunId != null) {
      currentMap['sourceRunId'] = style.sourceRunId;
    } else {
      currentMap.remove('sourceRunId');
    }

    final storedPreferences = currentMap['profilePreferences'] is Map
        ? Map<String, dynamic>.from(currentMap['profilePreferences'] as Map)
        : <String, dynamic>{};
    for (final entry in _preferenceFields.entries) {
      final key = entry.key;
      final value =
          profile.preferences[key] ?? profile.preferences[entry.value];
      storedPreferences.remove(entry.value);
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
      isLocalFallback: true,
    );
  }

  Future<FacialProfileState?> fetchFacialProfile({
    String journey = 'initial',
  }) async {
    if (!AuthSession.isAuthenticated || isGuestUser) return null;
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final state = await _client.getFacialProfile(journey: journey);
    if (state == null ||
        authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser) {
      return null;
    }
    // A customer-protected M2 scalar outranks an older facial subject.
    final authoritative = _cachedProfile;
    final evidence = authoritative?.attributeEvidence['face_shape'];
    final scalar = authoritative?.styleProfile.faceShape?.trim();
    final protectedScalar =
        evidence?.isUserProtected == true &&
        scalar != null &&
        scalar.isNotEmpty;
    final faceShape = protectedScalar
        ? scalar
        : state.profile.canonicalFaceShape;
    if (faceShape != null && faceShape.isNotEmpty) {
      final current = LearningService.instance.face;
      LearningService.instance.syncFace(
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
    return protectedScalar
        ? FacialProfileState(
            profile: state.profile,
            assessment: state.assessment,
            authoritativeFaceShape: faceShape,
          )
        : state;
  }
}

enum ProfileAttributeActionResult {
  saved,
  changed,
  missing,
  invalid,
  timedOut,
  failed,
  sessionEnded,
}
