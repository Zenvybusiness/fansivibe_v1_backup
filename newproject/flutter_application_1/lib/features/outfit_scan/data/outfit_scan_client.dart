import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import 'package:image_picker/image_picker.dart';

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Response payload from an analysis run query.
class OutfitAnalysisRunResult {
  const OutfitAnalysisRunResult({required this.statusCode, this.data});

  final int statusCode;
  final Map<String, dynamic>? data;

  bool get isCompleted => data?['status'] == 'completed';
  bool get isFailed => data?['status'] == 'failed';

  /// Human-readable failure detail, or null.
  ///
  /// Map-safe: backend `failed` runs carry a structured error
  /// (`{code, message, details: {reason}}`), mirroring
  /// `GarmentAnalysisRun.failureReason` — the typed `details.reason`
  /// wins, then `message`. A legacy plain-string error passes through.
  /// Non-string/non-map values yield null (never a crash, never a fake).
  String? get error {
    final raw = data?['error'];
    if (raw is String) return raw;
    if (raw is Map<String, dynamic>) {
      final details = raw['details'];
      if (details is Map<String, dynamic>) {
        final reason = details['reason'];
        if (reason is String) return reason;
      }
      final message = raw['message'];
      if (message is String) return message;
    }
    return null;
  }
}

/// Canonical API client for Outfit Scan operations.
class OutfitScanClient {
  OutfitScanClient({http.Client? client}) : _client = client ?? http.Client();

  /// Canonical base URL — single source of truth is [AppConfig.apiBaseUrl].
  static const String baseUrl = AppConfig.apiBaseUrl;

  /// Platform-resolved endpoint for [path] (Android emulator loopback
  /// `localhost`/`127.0.0.1` → `10.0.2.2`; see
  /// [AppConfig.resolveApiBaseUrl]). Desktop/web/LAN-IP builds resolve to
  /// [baseUrl] unchanged, so the canonical configuration stays intact.
  static Uri _endpoint(String path) =>
      Uri.parse('${AppConfig.resolveApiBaseUrl(baseUrl: baseUrl)}$path');

  static const String _devTokenDefault = String.fromEnvironment(
    'FANSIVIBE_DEV_TOKEN',
    defaultValue: 'dev',
  );

  /// Session-first Bearer token (D-AUTH-1): the persisted session wins;
  /// the dart-define default covers logged-out/test behavior.
  static String get devToken => AuthSession.effectiveToken(_devTokenDefault);

  final http.Client _client;

  Future<String?> submitGuestOutfitBytes(
    Uint8List bytes, {
    required String filename,
    required String guestToken,
    required String idempotencyKey,
  }) async {
    try {
      final request = http.MultipartRequest(
        'POST',
        _endpoint('/v1/analysis/outfit/guest-jobs'),
      );
      request.headers['X-Guest-Scan-Token'] = guestToken;
      request.headers['Idempotency-Key'] = idempotencyKey;
      request.files.add(
        http.MultipartFile.fromBytes(
          'image',
          bytes,
          filename: filename,
          contentType: MediaType.parse(_contentTypeForBytes(bytes, filename)),
        ),
      );
      final response = await http.Response.fromStream(
        await _client.send(request).timeout(_timeout),
      );
      if (response.statusCode != 202) return null;
      return (jsonDecode(response.body) as Map<String, dynamic>)['run_id']
          as String?;
    } catch (_) {
      return null;
    }
  }

  Future<OutfitAnalysisRunResult> getGuestAnalysisRun(
    String runId,
    String guestToken,
  ) async {
    try {
      final response = await _client
          .get(
            _endpoint('/v1/analysis/outfit/guest-jobs/$runId'),
            headers: {'X-Guest-Scan-Token': guestToken},
          )
          .timeout(_timeout);
      return OutfitAnalysisRunResult(
        statusCode: response.statusCode,
        data: response.statusCode == 200
            ? jsonDecode(response.body) as Map<String, dynamic>
            : null,
      );
    } catch (_) {
      return const OutfitAnalysisRunResult(statusCode: 0);
    }
  }

  // Phase 4A: 30s exceeds the backend 20s vision budget + overhead, so a
  // legitimate synchronous analysis never surfaces as a client timeout.
  static const Duration _timeout = Duration(seconds: 30);

  String? _activeIdempotencyKey;
  String? get activeIdempotencyKey => _activeIdempotencyKey;
  void resetIdempotencyKey() => _activeIdempotencyKey = null;

  /// Submits an outfit image for analysis (`POST /v1/analysis/outfit`).
  ///
  /// Web-safe: takes a cross-platform [XFile] (camera, gallery, or picked
  /// file) and uploads its bytes via multipart `fromBytes` — no `dart:io`
  /// `File` or `Platform` usage, so Chrome Web works from localhost
  /// (browser camera permission via `camera_web` / file input). Mobile
  /// behavior is preserved (`XFile` works on Android/iOS).
  ///
  /// Returns the accepted [run_id] on 202, or null when the backend rejects
  /// or is unreachable.
  Future<String?> submitOutfitAnalysis(
    XFile imageFile, {
    String? idempotencyKey,
  }) async {
    try {
      final bytes = await imageFile.readAsBytes();
      final filename = imageFile.name.isNotEmpty
          ? imageFile.name
          : 'outfit_scan.jpg';
      return await submitOutfitAnalysisBytes(
        bytes,
        filename: filename,
        idempotencyKey: idempotencyKey,
      );
    } catch (error) {
      debugPrint('Outfit scan backend unreachable during submit: $error');
      return null;
    }
  }

  /// Web-safe bytes upload (used by [submitOutfitAnalysis] and directly
  /// by callers holding in-memory bytes, e.g. camera capture on Web).
  Future<String?> submitOutfitAnalysisBytes(
    Uint8List bytes, {
    String filename = 'outfit_scan.jpg',
    String? idempotencyKey,
  }) async {
    if (bytes.isEmpty) {
      debugPrint('Outfit scan submit refused empty image bytes.');
      return null;
    }
    final effectiveKey =
        idempotencyKey ??
        (_activeIdempotencyKey ??= newOutfitScanIdempotencyKey());
    try {
      final response = await _sendImage(
        path: '/v1/analysis/outfit',
        token: devToken,
        key: effectiveKey,
        bytes: bytes,
        filename: filename,
        timeout: _timeout,
      );

      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 202) {
        _activeIdempotencyKey = null;
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return decoded['run_id'] as String?;
      }
      debugPrint(
        'Outfit scan submit responded ${response.statusCode}: ${response.body}',
      );
    } catch (error) {
      debugPrint('Outfit scan backend unreachable during submit: $error');
    }
    return null;
  }

  Future<String?> submitBodyAppearanceBytes(
    Uint8List bytes, {
    required String filename,
    required String idempotencyKey,
  }) async {
    final token = AuthSession.token;
    final account = AuthSession.authVersion.value;
    if (token == null || token.isEmpty || bytes.isEmpty) return null;
    try {
      final response = await _sendImage(
        path: '/v1/analysis/body-appearance',
        token: token,
        key: idempotencyKey,
        bytes: bytes,
        filename: filename,
        timeout: const Duration(seconds: 75),
      );
      if (account != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 202) {
        final result = jsonDecode(response.body);
        if (result is Map<String, dynamic>) return result['run_id'] as String?;
      }
    } catch (_) {
      // The caller can retry the same upload key after transport failure.
    }
    return null;
  }

  Future<http.Response> _sendImage({
    required String path,
    required String token,
    required String key,
    required Uint8List bytes,
    required String filename,
    required Duration timeout,
  }) async {
    final request = http.MultipartRequest('POST', _endpoint(path))
      ..headers['Authorization'] = 'Bearer $token'
      ..headers['Idempotency-Key'] = key
      ..files.add(
        http.MultipartFile.fromBytes(
          'image',
          bytes,
          filename: filename,
          contentType: MediaType.parse(_contentTypeForBytes(bytes, filename)),
        ),
      );
    final streamed = await _client.send(request).timeout(timeout);
    return http.Response.fromStream(streamed).timeout(timeout);
  }

  Future<Uint8List?> getScanImage(String runId) async {
    final token = AuthSession.token;
    final epoch = AuthSession.authVersion.value;
    if (token == null) return null;
    try {
      final response = await _client
          .get(
            _endpoint('/v1/analysis/runs/$runId/scan-image'),
            headers: {'Authorization': 'Bearer $token'},
          )
          .timeout(_timeout);
      if (epoch != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      return response.statusCode == 200 ? response.bodyBytes : null;
    } catch (_) {
      return null;
    }
  }

  Future<bool> deleteScan(String runId) async {
    final token = AuthSession.token;
    final epoch = AuthSession.authVersion.value;
    if (token == null) return false;
    try {
      final response = await _client
          .delete(
            _endpoint('/v1/analysis/runs/$runId/scan'),
            headers: {'Authorization': 'Bearer $token'},
          )
          .timeout(_timeout);
      return epoch == AuthSession.authVersion.value &&
          token == AuthSession.token &&
          response.statusCode == 204;
    } catch (_) {
      return false;
    }
  }

  /// Polls the analysis run status (`GET /v1/analysis/runs/{run_id}`).
  ///
  /// Returns an [OutfitAnalysisRunResult] with the status code and decoded data.
  Future<OutfitAnalysisRunResult> getAnalysisRun(String runId) async {
    final account = AuthSession.authVersion.value;
    final token = devToken;
    try {
      final uri = _endpoint('/v1/analysis/runs/$runId');
      final response = await _client
          .get(uri, headers: {'Authorization': 'Bearer $token'})
          .timeout(_timeout);

      if (account != AuthSession.authVersion.value) {
        return const OutfitAnalysisRunResult(statusCode: 0);
      }
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>?;
        return OutfitAnalysisRunResult(statusCode: 200, data: decoded);
      }
      return OutfitAnalysisRunResult(statusCode: response.statusCode);
    } catch (error) {
      debugPrint('Outfit scan backend unreachable during poll: $error');
      return const OutfitAnalysisRunResult(statusCode: 0);
    }
  }

  static String _contentTypeForBytes(Uint8List bytes, String filename) {
    if (bytes.length >= 3 &&
        bytes[0] == 0xff &&
        bytes[1] == 0xd8 &&
        bytes[2] == 0xff) {
      return 'image/jpeg';
    }
    if (bytes.length >= 8 &&
        bytes[0] == 0x89 &&
        bytes[1] == 0x50 &&
        bytes[2] == 0x4e &&
        bytes[3] == 0x47 &&
        bytes[4] == 0x0d &&
        bytes[5] == 0x0a &&
        bytes[6] == 0x1a &&
        bytes[7] == 0x0a) {
      return 'image/png';
    }
    if (bytes.length >= 12 &&
        bytes[0] == 0x52 &&
        bytes[1] == 0x49 &&
        bytes[2] == 0x46 &&
        bytes[3] == 0x46 &&
        bytes[8] == 0x57 &&
        bytes[9] == 0x45 &&
        bytes[10] == 0x42 &&
        bytes[11] == 0x50) {
      return 'image/webp';
    }
    return _contentTypeForFilename(filename);
  }

  static String _contentTypeForFilename(String filename) {
    final lower = filename.toLowerCase();
    if (lower.endsWith('.png')) return 'image/png';
    if (lower.endsWith('.webp')) return 'image/webp';
    return 'image/jpeg';
  }

  /// Submits a guest image for synchronous ephemeral analysis
  /// (`POST /v1/analysis/outfit/ephemeral`, D-01).
  ///
  /// Guest-only transport: NO `Authorization` header (the endpoint is
  /// unauthenticated), NO `Idempotency-Key` (no run row exists to
  /// deduplicate), NO `user_id` field. Returns the engine snapshot
  /// verbatim on 200 — the same map shape the analysis screen already
  /// renders — never a run id. The snapshot's `sourceRunId` is a
  /// transient correlation id (callers must strip it before any
  /// authenticated save).
  Future<({Map<String, dynamic>? snapshot, String? failureReason})>
  submitOutfitEphemeralBytes(
    Uint8List bytes, {
    String filename = 'outfit_scan.jpg',
  }) async {
    if (bytes.isEmpty) {
      debugPrint('Outfit ephemeral refused empty image bytes.');
      return (snapshot: null, failureReason: 'empty_image');
    }
    try {
      final uri = _endpoint('/v1/analysis/outfit/ephemeral');
      final request = http.MultipartRequest('POST', uri);

      final contentType = _contentTypeForBytes(bytes, filename);

      request.files.add(
        http.MultipartFile.fromBytes(
          'image',
          bytes,
          filename: filename,
          contentType: MediaType.parse(contentType),
        ),
      );

      final streamed = await _client.send(request).timeout(_timeout);
      final response = await http.Response.fromStream(
        streamed,
      ).timeout(_timeout);

      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return (snapshot: decoded, failureReason: null);
      }
      debugPrint(
        'Outfit ephemeral responded ${response.statusCode}: ${response.body}',
      );
      return (snapshot: null, failureReason: _ephemeralFailureReason(response));
    } catch (error) {
      debugPrint('Outfit ephemeral unreachable: $error');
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
}

/// Generates a fresh v4-style client idempotency key for one outfit analysis attempt.
String newOutfitScanIdempotencyKey() {
  final random = Random.secure();
  final bytes = List<int>.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 0x0F) | 0x40;
  bytes[8] = (bytes[8] & 0x3F) | 0x80;
  String hex(int v) => v.toRadixString(16).padLeft(2, '0');
  final h = bytes.map(hex).join();
  return '${h.substring(0, 8)}-${h.substring(8, 12)}-'
      '${h.substring(12, 16)}-${h.substring(16, 20)}-${h.substring(20)}';
}
