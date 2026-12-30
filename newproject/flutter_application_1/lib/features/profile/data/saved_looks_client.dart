import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// HTTP client for the saved-looks collection (DEC-013, STEP 18.4).
///
/// Override the endpoint with `--dart-define=ASSISTANT_BASE_URL=...`.
/// On failure it returns null so the caller keeps its rows and allows a
/// retry — the flow never fabricates success when the server is
/// unreachable. IDs pass through verbatim; local IDs are never submitted.
class SavedLooksClient {
  SavedLooksClient({http.Client? client}) : _client = client ?? http.Client();

  /// Canonical platform-resolved base URL.
  static String get baseUrl => AppConfig.resolvedApiBaseUrl;

  /// Platform-resolved base URL (rewrites loopback to `10.0.2.2` on Android emulator).
  static String get _resolvedBaseUrl => AppConfig.resolvedApiBaseUrl;

  static const String _devTokenDefault = String.fromEnvironment(
    'FANSIVIBE_DEV_TOKEN',
    defaultValue: 'dev',
  );

  /// Session-first Bearer token (D-AUTH-1): the persisted session wins;
  /// the dart-define default covers logged-out/test behavior.
  static String get _devToken => AuthSession.effectiveToken(_devTokenDefault);

  final http.Client _client;
  static const Duration _timeout = Duration(seconds: 12);

  /// Lists the owner's saved looks (endpoint #24 `GET /v1/looks/saved`).
  ///
  /// Returns the decoded page on 200 (including an empty page), or null
  /// when the backend is unreachable or rejects the request.
  Future<SavedLookListPage?> listSavedLooks({
    int page = 1,
    int pageSize = 20,
    bool includeItems = true,
  }) async {
    try {
      final uri = Uri.parse(
        '$_resolvedBaseUrl/v1/looks/saved?page=$page&page_size=$pageSize&include_items=$includeItems',
      );
      final epoch = AuthSession.authVersion.value;
      final sessionToken = AuthSession.token;
      final response = await _client
          .get(uri, headers: {'Authorization': 'Bearer $_devToken'})
          .timeout(_timeout);
      if (epoch != AuthSession.authVersion.value ||
          sessionToken != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        if (decoded['total'] is! int || decoded['items'] is! List) return null;
        return SavedLookListPage.fromJson(decoded);
      }
      debugPrint('Saved looks list responded ${response.statusCode}');
    } catch (_) {
      debugPrint('Saved looks list could not be read.');
    }
    return null;
  }

  /// Fetches one owned saved look (endpoint `GET /v1/looks/saved/{saved_look_id}`).
  ///
  /// Returns the decoded [SavedLookItem] on 200, or null when unreachable or 404.
  Future<SavedLookItem?> getSavedLook({
    required String id,
    bool includeItems = true,
  }) async {
    try {
      final uri = Uri.parse(
        '$_resolvedBaseUrl/v1/looks/saved/$id?include_items=$includeItems',
      );
      final response = await _client
          .get(uri, headers: {'Authorization': 'Bearer $_devToken'})
          .timeout(_timeout);
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return SavedLookItem.fromJson(decoded);
      }
      debugPrint('Saved look detail responded ${response.statusCode}');
    } catch (error) {
      debugPrint('Saved look detail backend unreachable: $error');
    }
    return null;
  }

  /// Deletes one owned saved look (endpoint #25
  /// `DELETE /v1/looks/saved/{saved_look_id}`).
  ///
  /// Returns [SavedLookDeleteOutcome.deleted] on 204 and
  /// [SavedLookDeleteOutcome.alreadyGone] on 404. Returns null on any
  /// other status or when unreachable, so the caller retains the row.
  /// [id] is the backend saved-look UUID, sent verbatim.
  Future<SavedLookDeleteOutcome?> deleteSavedLook({required String id}) async {
    try {
      final response = await _client
          .delete(
            Uri.parse('$_resolvedBaseUrl/v1/looks/saved/$id'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 204) {
        return SavedLookDeleteOutcome.deleted;
      }
      if (response.statusCode == 404) {
        return SavedLookDeleteOutcome.alreadyGone;
      }
      debugPrint('Saved looks delete responded ${response.statusCode}');
    } catch (error) {
      debugPrint('Saved looks backend unreachable during delete: $error');
    }
    return null;
  }

  /// Saves a personalized advisor look or routine (`POST /v1/looks/saved`).
  Future<bool> saveAdvisorLook({
    String? lookId,
    required String title,
    required String sourceContext,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async {
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    try {
      final payload = <String, dynamic>{
        if (lookId != null && lookId.isNotEmpty) 'lookId': lookId,
        'title': title,
        'sourceContext': sourceContext,
        'snapshot': snapshot,
      };
      final response = await _client
          .post(
            Uri.parse('$_resolvedBaseUrl/v1/looks/saved'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Authorization': 'Bearer $_devToken',
              'Idempotency-Key': idempotencyKey,
            },
            body: jsonEncode(payload),
          )
          .timeout(_timeout);
      if (account != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return false;
      }
      AuthSession.noteStatus(response.statusCode);
      return response.statusCode == 201;
    } catch (error) {
      debugPrint('Saved looks backend unreachable during advisor save: $error');
    }
    return false;
  }

  /// Persists a published visual-catalogue bookmark via `POST /v1/looks/saved`.
  ///
  /// Requires an authenticated user session; returns null without making a
  /// request when logged out so unauthenticated browsing never writes with a
  /// fallback token. Returns the created (or idempotent-replayed) [SavedLookItem]
  /// on 200/201, or null on any failure or account switch.
  Future<SavedLookItem?> saveVisualCatalogueItem({
    required String assetId,
    required String title,
    required String sourceContext,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async {
    if (!AuthSession.isAuthenticated) return null;
    final token = AuthSession.token;
    if (token == null || token.isEmpty) return null;
    final account = AuthSession.authVersion.value;
    try {
      final payload = <String, dynamic>{
        if (assetId.startsWith('catalogue:')) 'lookId': assetId,
        'title': title,
        'sourceContext': sourceContext,
        'snapshot': snapshot,
      };
      final response = await _client
          .post(
            Uri.parse('$_resolvedBaseUrl/v1/looks/saved'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Authorization': 'Bearer $token',
              'Idempotency-Key': idempotencyKey,
            },
            body: jsonEncode(payload),
          )
          .timeout(_timeout);
      if (account != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 201 || response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return SavedLookItem.fromJson(decoded);
      }
      debugPrint('Visual catalogue save responded ${response.statusCode}');
    } catch (error) {
      debugPrint('Saved looks backend unreachable during visual save: $error');
    }
    return null;
  }

  void dispose() => _client.close();
}
