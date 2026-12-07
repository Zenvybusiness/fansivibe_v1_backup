import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// HTTP client for the grooming recommendation API.
///
/// Override the endpoint with dart-define ASSISTANT_BASE_URL=... .
/// On failure it returns null so the caller can fall back to the offline
/// result — the flow never breaks when the server is unreachable.
class GroomingClient {
  GroomingClient({http.Client? client, Duration? pollInterval})
    : _client = client ?? http.Client(),
      _pollInterval = pollInterval ?? const Duration(milliseconds: 600);

  /// Canonical base URL — single source of truth is [AppConfig.apiBaseUrl].
  static const String baseUrl = AppConfig.apiBaseUrl;

  static const String _devTokenDefault = String.fromEnvironment(
    'FANSIVIBE_DEV_TOKEN',
    defaultValue: 'dev',
  );

  /// Session-first Bearer token (D-AUTH-1): the persisted session wins;
  /// the dart-define default covers logged-out/test behavior.
  static String get _devToken => AuthSession.effectiveToken(_devTokenDefault);

  final http.Client _client;
  static const Duration _timeout = Duration(seconds: 12);
  final Duration _pollInterval;

  String? _activeIdempotencyKey;
  String? get activeIdempotencyKey => _activeIdempotencyKey;
  void resetIdempotencyKey() => _activeIdempotencyKey = null;

  String? _lastSubmitError;
  String? get lastSubmitError => _lastSubmitError;

  /// Submits a grooming analysis for the authenticated user's stored style
  /// profile or manual grooming inputs (profile-only pass).
  ///
  /// Wire contract (endpoint #38): JSON transport is preserved — POST JSON
  /// with manual inputs when provided, or `{}` when relying solely on stored
  /// profile. Grooming has no image part, unlike the hairstyle/outfit
  /// multipart endpoints.
  ///
  /// Returns the submitted run id, or null when the backend is unreachable.
  Future<String?> submitGroomingAnalysis({
    String? faceShape,
    String? beardStyle,
    String? beardDensity,
    String? beardColor,
    String? idempotencyKey,
    String? journey,
  }) async {
    _lastSubmitError = null;
    final effectiveKey =
        idempotencyKey ??
        (_activeIdempotencyKey ??= newGroomingIdempotencyKey());
    final bodyMap = <String, dynamic>{};
    if (faceShape != null && faceShape.isNotEmpty) {
      bodyMap['face_shape'] = faceShape;
    }
    if (beardStyle != null && beardStyle.isNotEmpty) {
      bodyMap['beard_style'] = beardStyle;
    }
    if (beardDensity != null && beardDensity.isNotEmpty) {
      bodyMap['beard_density'] = beardDensity;
    }
    if (beardColor != null && beardColor.isNotEmpty) {
      bodyMap['beard_color'] = beardColor;
    }
    if (journey != null && journey.isNotEmpty) {
      bodyMap['journey'] = journey;
    }

    try {
      final response = await _client
          .post(
            Uri.parse('$baseUrl/v1/analysis/grooming'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Authorization': 'Bearer $_devToken',
              'Idempotency-Key': effectiveKey,
            },
            body: jsonEncode(bodyMap),
          )
          .timeout(_timeout);

      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 202) {
        _activeIdempotencyKey = null;
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return decoded['run_id'] as String?;
      }
      if (response.statusCode == 422) {
        try {
          final decoded = jsonDecode(response.body) as Map<String, dynamic>?;
          final error = decoded?['error'] as Map<String, dynamic>?;
          final message = error?['message'] as String?;
          if (message != null && message.isNotEmpty) {
            _lastSubmitError = message;
          }
        } catch (_) {}
      }
      debugPrint(
        'Grooming submit responded ${response.statusCode}: ${response.body}',
      );
    } catch (error) {
      debugPrint('Grooming backend unreachable during submit: $error');
      _lastSubmitError = 'Grooming service unreachable. Please try again.';
    }
    return null;
  }

  /// Fetches an analysis run and polls until it is completed, failed, or times out.
  ///
  /// A terminal `failed` run is returned promptly (never polled to exhaustion)
  /// so the caller can surface the error instead of waiting. Returns the
  /// completed/failed run, or null when unreachable.
  Future<GroomingRun?> pollGroomingRun({required String runId}) async {
    try {
      for (var attempt = 0; attempt < 30; attempt++) {
        final run = await getGroomingRun(runId: runId);
        if (run == null) {
          return null;
        }
        if (run.isCompleted || run.isFailed) {
          return run;
        }
        await Future<void>.delayed(_pollInterval);
      }
    } catch (error) {
      debugPrint('Grooming polling failed: $error');
    }
    return null;
  }

  /// Submits a guest grooming analysis with a request-supplied face profile
  /// (`POST /v1/analysis/grooming/ephemeral`, D-01).
  ///
  /// Guests own no stored `style_profile`, so the grounding profile travels
  /// in the request: [faceShape] is required (a user-chosen option id —
  /// never invented here), the rest default to empty (sparse grounding the
  /// engine reports honestly). Guest-only transport: NO `Authorization`
  /// header (unauthenticated endpoint), NO `Idempotency-Key` (no run row),
  /// NO `user_id` field. Returns the engine snapshot verbatim on 200 —
  /// never a run id.
  Future<({Map<String, dynamic>? snapshot, String? failureReason})>
  submitGroomingEphemeral({
    required String faceShape,
    String? beardStyle,
    String skinTone = '',
    String bodyType = '',
    String styleType = '',
  }) async {
    try {
      final response = await _client
          .post(
            Uri.parse('$baseUrl/v1/analysis/grooming/ephemeral'),
            headers: {'Content-Type': 'application/json; charset=UTF-8'},
            body: jsonEncode({
              'face_shape': faceShape,
              if (beardStyle != null && beardStyle.trim().isNotEmpty)
                'beard_style': beardStyle.trim(),
              'skin_tone': skinTone,
              'body_type': bodyType,
              'style_type': styleType,
            }),
          )
          .timeout(_timeout);

      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return (snapshot: decoded, failureReason: null);
      }
      debugPrint(
        'Grooming ephemeral responded ${response.statusCode}: ${response.body}',
      );
      return (snapshot: null, failureReason: _ephemeralFailureReason(response));
    } catch (error) {
      debugPrint('Grooming ephemeral unreachable: $error');
      return (snapshot: null, failureReason: 'unreachable');
    }
  }

  /// Maps an ephemeral failure response to a stable reason string.
  ///
  /// 429/503 keep their transport meaning; a 422 surfaces the backend's
  /// typed field reason verbatim. Unknown shapes degrade to
  /// `request_failed` — never a crash, never a fake result.
  static String _ephemeralFailureReason(http.Response response) {
    if (response.statusCode == 429) return 'rate_limited';
    if (response.statusCode == 503) return 'service_unavailable';
    try {
      final decoded = jsonDecode(response.body) as Map<String, dynamic>?;
      final error = decoded?['error'];
      if (error is Map<String, dynamic>) {
        final details = error['details'];
        if (details is Map<String, dynamic>) {
          final fieldErrors = details['field_errors'];
          if (fieldErrors is List && fieldErrors.isNotEmpty) {
            final first = fieldErrors.first;
            if (first is Map<String, dynamic>) {
              final reason = first['error'];
              if (reason is String && reason.isNotEmpty) return reason;
            }
          }
        }
        final message = error['message'];
        if (message is String && message.isNotEmpty) return message;
      }
    } catch (_) {}
    return 'request_failed';
  }

  Future<GroomingRun?> getGroomingRun({required String runId}) async {
    try {
      final response = await _client
          .get(
            Uri.parse('$baseUrl/v1/analysis/runs/$runId'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return GroomingRun(
          runId: decoded['run_id'] as String? ?? '',
          runType: decoded['run_type'] as String? ?? '',
          status: decoded['status'] as String? ?? 'pending',
          // String-safe dates (hairstyle-model convention): non-string
          // values degrade to null dates inside the honest null-run path,
          // never a crash (`as String?` alone still throws on int/list).
          createdAt: decoded['created_at'] is String
              ? DateTime.tryParse(decoded['created_at'] as String)
              : null,
          completedAt: decoded['completed_at'] is String
              ? DateTime.tryParse(decoded['completed_at'] as String)
              : null,
          result: decoded['result'] as Map<String, dynamic>?,
          error: decoded['error'] as Map<String, dynamic>?,
        );
      }
      debugPrint(
        'Grooming fetch responded ${response.statusCode}: ${response.body}',
      );
    } catch (error) {
      debugPrint('Grooming backend unreachable during fetch: $error');
    }
    return null;
  }

  /// Lists completed analysis runs (summary rows — no `result`).
  ///
  /// Returns null when the backend is unreachable.
  Future<List<dynamic>?> listRuns() async {
    try {
      final response = await _client
          .get(
            Uri.parse('$baseUrl/v1/analysis/runs'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return decoded['items'] as List<dynamic>?;
      }
      debugPrint(
        'Grooming list responded ${response.statusCode}: ${response.body}',
      );
    } catch (error) {
      debugPrint('Grooming backend unreachable during list: $error');
    }
    return null;
  }

  /// Saves a grooming recommendation to the user's saved looks.
  ///
  /// Returns true when the save succeeded.
  Future<bool> saveGroomingLook({
    required String lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async {
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    try {
      final payload = {
        'lookId': lookId,
        'title': title,
        'sourceContext': 'grooming',
        'snapshot': snapshot,
      };
      final response = await _client
          .post(
            Uri.parse('$baseUrl/v1/looks/saved'),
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
      if (response.statusCode == 201) {
        return true;
      }
      debugPrint('Grooming save responded ${response.statusCode}');
    } catch (error) {
      debugPrint('Grooming backend unreachable during save: $error');
    }
    return false;
  }

  /// Lists the user's saved looks (endpoint #24 `GET /v1/looks/saved`).
  ///
  /// Returns null when the backend is unreachable, matching the graceful
  /// null-on-failure pattern used elsewhere in this client.
  Future<List<dynamic>?> listSavedLooks({
    int page = 1,
    int pageSize = 50,
  }) async {
    try {
      final response = await _client
          .get(
            Uri.parse('$baseUrl/v1/looks/saved?page=$page&page_size=$pageSize'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return decoded['items'] as List<dynamic>?;
      }
      debugPrint(
        'Grooming list saved looks responded ${response.statusCode}: ${response.body}',
      );
    } catch (error) {
      debugPrint(
        'Grooming backend unreachable during saved-looks list: $error',
      );
    }
    return null;
  }

  /// Used only by the explicitly injected fixture-backed guidance flow.
  Future<({GroomingGuidanceResult result, String? continuation})> postGuidance(
    Map<String, Object?> request,
  ) async {
    final token = AuthSession.token;
    final authenticated = token != null && token.isNotEmpty;
    final endpoint =
        '/v1/analysis/grooming/guidance/v1'
        '${authenticated ? '' : '/ephemeral'}';
    late final http.Response response;
    try {
      response = await _client
          .post(
            Uri.parse('$baseUrl$endpoint'),
            headers: {
              'Content-Type': 'application/json',
              if (authenticated) 'Authorization': 'Bearer $token',
            },
            body: jsonEncode(request),
          )
          .timeout(_timeout);
    } on Exception {
      throw GuidanceFailure.network;
    }
    if (AuthSession.token != token) throw GuidanceFailure.sessionChanged;
    switch (response.statusCode) {
      case 401:
        if (authenticated) AuthSession.notifyUnauthorized();
        throw GuidanceFailure.sessionChanged;
      case 409:
        throw GuidanceFailure.expired;
      case 422:
        throw GuidanceFailure.invalidAnswer;
      case 200:
      case 503:
        try {
          final result = GroomingGuidanceResult.fromJson(
            jsonDecode(response.body) as Map<String, dynamic>,
          );
          if (response.statusCode == 503 &&
              result.status != GuidanceStatus.unavailable &&
              result.status != GuidanceStatus.failure) {
            throw const FormatException('Invalid unavailable response');
          }
          final receipt = response.headers.entries
              .where(
                (entry) => entry.key.toLowerCase() == 'grooming-continuation',
              )
              .firstOrNull
              ?.value;
          return (
            result: result,
            continuation:
                response.statusCode == 200 &&
                    receipt != null &&
                    receipt.isNotEmpty
                ? receipt
                : null,
          );
        } on FormatException {
          throw GuidanceFailure.invalidResponse;
        } on TypeError {
          throw GuidanceFailure.invalidResponse;
        }
      default:
        throw GuidanceFailure.network;
    }
  }

  void dispose() => _client.close();
}

/// Generates a fresh v4-style client idempotency key for one grooming analysis attempt.
String newGroomingIdempotencyKey() {
  final random = Random.secure();
  final bytes = List<int>.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 0x0F) | 0x40;
  bytes[8] = (bytes[8] & 0x3F) | 0x80;
  String hex(int v) => v.toRadixString(16).padLeft(2, '0');
  final h = bytes.map(hex).join();
  return '${h.substring(0, 8)}-${h.substring(8, 12)}-'
      '${h.substring(12, 16)}-${h.substring(16, 20)}-${h.substring(20)}';
}
