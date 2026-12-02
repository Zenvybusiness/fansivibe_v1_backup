import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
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
  }) async {
    final body = <String, dynamic>{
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

  Future<({int status, UserProfile? profile})> updateLifestyle({
    required int expectedVersion,
    required Map<String, dynamic> lifestyle,
  }) => _patchProfile({
    'expectedVersion': expectedVersion,
    'lifestyle': lifestyle,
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
