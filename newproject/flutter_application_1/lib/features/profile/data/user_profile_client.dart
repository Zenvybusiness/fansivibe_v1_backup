import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/profile/data/preference_suggestion.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// HTTP client for the user profile surface (endpoint #06 `GET /v1/users/me`).
///
/// Follows the same pattern as [SavedLooksClient] and other repository clients:
/// connects to the canonical backend, checks session authentication, and
/// safely handles network timeouts or errors without fabricating fake profiles.
class UserProfileClient {
  UserProfileClient({http.Client? client}) : _client = client ?? http.Client();

  /// Canonical base URL from [AppConfig.apiBaseUrl].
  static const String baseUrl = AppConfig.apiBaseUrl;

  static const String _devTokenDefault = String.fromEnvironment(
    'FANSIVIBE_DEV_TOKEN',
    defaultValue: 'dev',
  );

  /// Session-first Bearer token: persisted session wins; default covers
  /// tests or unconfigured environments.
  static String get _devToken => AuthSession.effectiveToken(_devTokenDefault);

  final http.Client _client;
  static const Duration _timeout = Duration(seconds: 10);

  Future<List<Map<String, dynamic>>> assessmentRecords() async {
    final token = AuthSession.token;
    final account = AuthSession.authVersion.value;
    if (!AuthSession.isAuthenticated || token == null) throw StateError('Sign in required');
    final items = <Map<String, dynamic>>[];
    for (var page = 1; ; page++) {
      final response = await _client.get(
        Uri.parse('$baseUrl/v1/analysis/runs').replace(queryParameters: {'page': '$page'}),
        headers: {'Authorization': 'Bearer $token'},
      ).timeout(_timeout);
      if (account != AuthSession.authVersion.value || token != AuthSession.token || response.statusCode != 200) {
        throw StateError('Assessment records unavailable');
      }
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final rows = (data['items'] as List).whereType<Map<String, dynamic>>().toList();
      items.addAll(rows.where((row) => row['status'] == 'completed' && row['input_media'] is Map &&
          (row['input_media'] as Map)['assessmentRemoved'] != true &&
          ['hairstyle', 'grooming', 'outfit'].contains(row['run_type'])));
      if (rows.isEmpty || page * (data['page_size'] as int) >= (data['total'] as int)) break;
    }
    return items;
  }

  Future<bool> removeAssessment(String id, int version) async {
    final token = AuthSession.token;
    final account = AuthSession.authVersion.value;
    if (!AuthSession.isAuthenticated || token == null) return false;
    final response = await _client.delete(
      Uri.parse('$baseUrl/v1/analysis/runs/${Uri.encodeComponent(id)}/assessment')
          .replace(queryParameters: {'expected_version': '$version'}),
      headers: {'Authorization': 'Bearer $token'},
    ).timeout(_timeout);
    return account == AuthSession.authVersion.value && token == AuthSession.token && response.statusCode == 200;
  }

  Future<Map<String, dynamic>> exportPersonalData() async {
    final version = AuthSession.authVersion.value;
    final token = AuthSession.token;
    if (!AuthSession.isAuthenticated || token == null || token.isEmpty) {
      throw StateError('Sign in to export personal data.');
    }
    final response = await _client.get(
      Uri.parse('$baseUrl/v1/users/me/export'),
      headers: {'Authorization': 'Bearer $token', 'Accept': 'application/json'},
    ).timeout(const Duration(seconds: 60));
    if (version != AuthSession.authVersion.value || token != AuthSession.token) {
      throw StateError('Account changed during export.');
    }
    AuthSession.noteStatus(response.statusCode);
    if (response.statusCode != 200) {
      throw StateError('Personal data export unavailable.');
    }
    final data = jsonDecode(response.body);
    if (data is! Map<String, dynamic> || data['schemaVersion'] != 1 ||
        data['scope'] is! Map || data['records'] is! Map) {
      throw const FormatException('Invalid personal data export.');
    }
    return data;
  }

  Future<UserProfile?> applyAttributeAction({
    required ProfileAttribute attribute,
    required UserProfile reviewed,
    String? replacement,
  }) async {
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final value = reviewed.styleProfile.scalarValue(attribute.name);
    if (token == null || token.isEmpty) return null;
    if (!reviewed.hasServerVersion || value == null || value.trim().isEmpty) {
      throw ArgumentError(
        'An accepted value and profile version are required.',
      );
    }
    final response = await _client
        .post(
          Uri.parse('$baseUrl/v1/users/me/attribute-actions'),
          headers: {
            'Authorization': 'Bearer $token',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
          },
          body: jsonEncode({
            'attribute': attribute.name,
            'action': replacement == null ? 'confirm' : 'correct',
            'expectedValue': value,
            'expectedVersion': reviewed.version,
            if (replacement != null) 'replacementValue': replacement,
          }),
        )
        .timeout(_timeout);
    if (authVersion != AuthSession.authVersion.value ||
        token != AuthSession.token) {
      return null;
    }
    AuthSession.noteStatus(response.statusCode);
    if (response.statusCode != 200) {
      throw ProfileAttributeActionException(response.statusCode);
    }
    final decoded = jsonDecode(response.body);
    if (decoded is! Map<String, dynamic> ||
        decoded['styleProfile'] is! Map<String, dynamic> ||
        decoded['displayName'] is! String) {
      throw const FormatException('Invalid attribute action profile');
    }
    final profile = UserProfile.fromJson(decoded);
    final accepted = profile.styleProfile.scalarValue(attribute.name);
    final evidence = profile.attributeEvidence[attribute.name];
    if (!profile.hasServerVersion ||
        profile.version < reviewed.version ||
        accepted != (replacement ?? value) ||
        evidence == null ||
        (replacement == null
            ? !evidence.hasExplicitConfirmation
            : evidence.source != 'user' ||
                  evidence.confirmedByUser ||
                  evidence.confidence != null)) {
      throw const FormatException('Invalid attribute action result');
    }
    return profile;
  }

  /// Fetches the authenticated user's authoritative profile from `GET /v1/users/me`.
  ///
  /// Returns [UserProfile] on 200, or `null` when the backend is unreachable,
  /// token is expired/invalid (401), or profile does not exist (404).
  Future<UserProfile?> getProfile() async {
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    try {
      final uri = Uri.parse('$baseUrl/v1/users/me');
      final response = await _client
          .get(
            uri,
            headers: {
              'Authorization': 'Bearer $_devToken',
              'Accept': 'application/json',
            },
          )
          .timeout(_timeout);

      if (authVersion != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(response.statusCode);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return UserProfile.fromJson(decoded);
      }
      debugPrint(
        'User profile API GET /v1/users/me responded ${response.statusCode}',
      );
      return null;
    } catch (error) {
      debugPrint('User profile backend unreachable during getProfile: $error');
      return null;
    }
  }

  /// Updates the authenticated user's preferences, style archetype, or settings
  /// via `PATCH /v1/users/me`.
  ///
  /// Returns the fresh [UserProfile] on 200, or `null` on failure.
  Future<UserProfile?> updateProfile({
    List<String>? preferredOccasions,
    String? styleType,
    Map<String, dynamic>? styleProfile,
    Map<String, dynamic>? preferences,
    Map<String, dynamic>? settings,
    int? expectedVersion,
  }) async {
    final body = <String, dynamic>{
      if (expectedVersion != null) 'expectedVersion': expectedVersion,
      if (preferredOccasions != null) 'preferredOccasions': preferredOccasions,
      if (styleType != null && styleType.trim().isNotEmpty)
        'styleType': styleType.trim(),
      if (styleProfile != null && styleProfile.isNotEmpty)
        'styleProfile': styleProfile,
      ...?preferences,
      if (settings != null && settings.isNotEmpty) 'settings': settings,
    };
    return (await _patchProfile(body)).profile;
  }

  Future<({int status, UserProfile? profile})> updateStructuredGoal({
    required int expectedVersion,
    required Map<String, Object?> edit,
  }) => _patchProfile({
    'expectedVersion': expectedVersion,
    'structuredGoalEdit': edit,
  }, requireGoals: true);

  Future<({int status, UserProfile? profile})> updateStylePreferences({
    required int expectedVersion,
    required Map<String, List<String>> preferences,
  }) => _patchProfile({
    'expectedVersion': expectedVersion,
    'stylePreferences': preferences,
  });

  Future<PreferenceSuggestionBatch?> getPreferenceSuggestions() async {
    final response = await _suggestionRequest();
    try {
      if (response?.statusCode != 200) return null;
      return PreferenceSuggestionBatch.fromJson(
        jsonDecode(response!.body) as Map<String, dynamic>,
      );
    } catch (_) {
      return null;
    }
  }

  Future<({int status, UserProfile? profile})> reviewPreferenceSuggestion({
    required PreferenceSuggestion suggestion,
    required PreferenceSuggestionAction action,
    required int expectedVersion,
  }) async {
    final response = await _suggestionRequest(
      id: suggestion.id,
      body: {'action': action.name, 'expectedVersion': expectedVersion},
    );
    return _decodeReviewedProfile(response);
  }

  Future<({int status, UserProfile? profile})> updateLearningControls({
    required LearningControlAction action,
    required int expectedVersion,
  }) async {
    final response = await _suggestionRequest(
      learningControl: true,
      body: {'action': action.name, 'expectedVersion': expectedVersion},
    );
    final result = _decodeReviewedProfile(response);
    return result.profile?.learningControls == null && result.status == 200
        ? (status: 0, profile: null)
        : result;
  }

  Future<({int status, UserProfile? profile})> updatePrivacyControls({
    required int expectedVersion,
    required bool persistent,
    required bool crossTab,
  }) async => _decodeReviewedProfile(await _suggestionRequest(
    privacyControl: true,
    body: {
      'expectedVersion': expectedVersion,
      'persistentPersonalization': persistent,
      'crossTabPersonalization': crossTab,
    },
  ));

  ({int status, UserProfile? profile}) _decodeReviewedProfile(
    http.Response? response,
  ) {
    if (response?.statusCode != 200) {
      return (status: response?.statusCode ?? 0, profile: null);
    }
    try {
      final data = jsonDecode(response!.body) as Map<String, dynamic>;
      if (data['styleProfile'] is! Map<String, dynamic> ||
          data['preferences'] is! Map<String, dynamic>) {
        return (status: 0, profile: null);
      }
      final profile = UserProfile.fromJson(data);
      return (status: 200, profile: profile);
    } catch (_) {
      return (status: 0, profile: null);
    }
  }

  Future<http.Response?> _suggestionRequest({
    String? id,
    bool learningControl = false,
    bool privacyControl = false,
    Map<String, Object>? body,
  }) async {
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    if (token == null || token.isEmpty) return null;
    const path = '$baseUrl/v1/users/me/preference-suggestions';
    final headers = {
      'Authorization': 'Bearer $token',
      'Accept': 'application/json',
      if (body != null) 'Content-Type': 'application/json',
    };
    try {
      final response =
          await (body == null
                  ? _client.get(Uri.parse(path), headers: headers)
                  : _client.post(
                      Uri.parse(
                        privacyControl
                            ? '$baseUrl/v1/users/me/privacy-controls'
                            : learningControl
                            ? '$baseUrl/v1/users/me/learning-controls'
                            : '$path/${Uri.encodeComponent(id!)}/review',
                      ),
                      headers: headers,
                      body: jsonEncode(body),
                    ))
              .timeout(_timeout);
      if (account != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(response.statusCode);
      return response;
    } catch (_) {
      return null;
    }
  }

  Future<({int status, UserProfile? profile})> updatePracticalConstraints({
    required int expectedVersion,
    required Map<String, dynamic> constraints,
  }) => _patchProfile({
    'expectedVersion': expectedVersion,
    'practicalConstraints': constraints,
  });

  Future<({int status, UserProfile? profile})> updateLifestyle({
    required int expectedVersion,
    required Map<String, dynamic> lifestyle,
  }) => _patchProfile({
    'expectedVersion': expectedVersion,
    'lifestyle': lifestyle,
  });

  Future<({int status, UserProfile? profile})> updateStyleDnaDetails({
    required int expectedVersion,
    required Map<String, Object?> details,
  }) => _patchProfile({
    'expectedVersion': expectedVersion,
    'styleDnaDetails': details,
  });

  Future<({int status, UserProfile? profile})> updateMyPlan({
    required int expectedVersion,
    required String action,
    String? planId,
    Map<String, Object?>? fields,
  }) => _patchProfile({
    'expectedVersion': expectedVersion,
    'myPlanEdit': {
      'action': action,
      if (planId != null) 'planId': planId,
      if (fields != null) 'fields': fields,
    },
  });

  Future<({int status, UserProfile? profile})> _patchProfile(
    Map<String, dynamic> body, {
    bool requireGoals = false,
  }) async {
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    try {
      final uri = Uri.parse('$baseUrl/v1/users/me');

      final response = await _client
          .patch(
            uri,
            headers: {
              'Authorization': 'Bearer $_devToken',
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: jsonEncode(body),
          )
          .timeout(_timeout);

      if (authVersion != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return (status: 0, profile: null);
      }
      AuthSession.noteStatus(response.statusCode);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return (
          status: 200,
          profile: requireGoals && decoded['structuredGoals'] is! List
              ? null
              : UserProfile.fromJson(decoded),
        );
      }
      debugPrint(
        'User profile API PATCH /v1/users/me responded ${response.statusCode}',
      );
      return (status: response.statusCode, profile: null);
    } catch (error) {
      debugPrint(
        'User profile backend unreachable during updateProfile: $error',
      );
      return (status: 0, profile: null);
    }
  }

  /// Erases the authenticated account via `DELETE /v1/users/me`.
  ///
  /// Returns true only on 204. 404 is reported as failure so the caller
  /// never claims an account deletion it did not confirm.
  Future<bool> deleteAccount() async {
    try {
      final response = await _client
          .delete(
            Uri.parse('$baseUrl/v1/users/me'),
            headers: {
              'Authorization': 'Bearer $_devToken',
              'Accept': 'application/json',
            },
          )
          .timeout(_timeout);
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 204) return true;
      debugPrint(
        'User profile API DELETE /v1/users/me responded ${response.statusCode}',
      );
      return false;
    } catch (error) {
      debugPrint(
        'User profile backend unreachable during deleteAccount: $error',
      );
      return false;
    }
  }

  /// Fetches the shared facial profile and journey reuse assessment from
  /// `GET /v1/users/me/facial-profile?journey=<journey>`.
  Future<FacialProfileState?> getFacialProfile({
    String journey = 'initial',
  }) async {
    final authVersion = AuthSession.authVersion.value;
    final token = AuthSession.token;
    try {
      final uri = Uri.parse(
        '$baseUrl/v1/users/me/facial-profile',
      ).replace(queryParameters: {'journey': journey});
      final response = await _client
          .get(
            uri,
            headers: {
              'Authorization': 'Bearer $_devToken',
              'Accept': 'application/json',
            },
          )
          .timeout(_timeout);
      if (authVersion != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return FacialProfileState.fromJson(decoded);
      }
      return null;
    } catch (error) {
      debugPrint(
        'User profile backend unreachable during getFacialProfile: $error',
      );
      return null;
    }
  }
}

class ProfileAttributeActionException implements Exception {
  const ProfileAttributeActionException(this.statusCode);

  final int statusCode;
}
