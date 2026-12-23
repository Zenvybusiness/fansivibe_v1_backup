import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Captures the existing session generation and credential for one operation.
/// A later login, including a login to the same account, invalidates it.
class WardrobeAccountScope {
  WardrobeAccountScope.capture()
    : _version = AuthSession.authVersion.value,
      _token = AuthSession.token;

  final int _version;
  final String? _token;

  bool get isCurrent =>
      _version == AuthSession.authVersion.value && _token == AuthSession.token;
}

/// Guards media requests used by Wardrobe without changing the shared client.
/// Buffer the response so a stale 401 cannot expire a newer session.
class WardrobeSessionHttpClient extends http.BaseClient {
  WardrobeSessionHttpClient([http.Client? client])
    : _inner = client ?? http.Client();
  final http.Client _inner;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final account = WardrobeAccountScope.capture();
    final response = await http.Response.fromStream(await _inner.send(request));
    if (!account.isCurrent) {
      return http.StreamedResponse(
        const Stream<List<int>>.empty(),
        499,
        request: request,
      );
    }
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      request: request,
      reasonPhrase: response.reasonPhrase,
    );
  }

  @override
  void close() => _inner.close();
}

/// HTTP client for the wardrobe API.
///
/// Override the endpoint with `--dart-define=ASSISTANT_BASE_URL=...`.
/// On failure it returns null so the caller can fall back to the offline
/// result — the flow never breaks when the server is unreachable.
class WardrobeClient {
  WardrobeClient({http.Client? client, String? baseUrl})
    : _client = client ?? http.Client(),
      _baseUrl = baseUrl ?? AppConfig.apiBaseUrl;

  /// Canonical base URL — single source of truth is [AppConfig.apiBaseUrl].
  static const String baseUrl = AppConfig.apiBaseUrl;

  final String _baseUrl;

  static const String _devTokenDefault = String.fromEnvironment(
    'FANSIVIBE_DEV_TOKEN',
    defaultValue: 'dev',
  );

  /// Session-first Bearer token (D-AUTH-1): the persisted session wins;
  /// the dart-define default covers logged-out/test behavior.
  static String get _devToken => AuthSession.effectiveToken(_devTokenDefault);

  final http.Client _client;
  static const Duration _timeout = Duration(seconds: 12);

  /// Fetches the list of wardrobe items for the current user.
  ///
  /// Returns the [ListEnvelope] on 200, or null when the backend is unreachable.
  Future<ListEnvelope?> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async {
    final account = WardrobeAccountScope.capture();
    try {
      final queryParams = <String, String>{};
      if (category != null) queryParams['category'] = category;
      if (color != null) queryParams['color'] = color;
      if (sortBy != null) queryParams['sort'] = sortBy;
      if (order != null) queryParams['order'] = order;
      if (page > 1) queryParams['page'] = page.toString();
      if (pageSize > 20) queryParams['page_size'] = pageSize.toString();

      final uri = Uri.parse(
        '$_baseUrl/v1/wardrobe/items',
      ).resolveUri(Uri(queryParameters: queryParams));

      final response = await _client
          .get(uri, headers: {'Authorization': 'Bearer $_devToken'})
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        if (decoded['items'] is! List) return null;
        return ListEnvelope.fromJson(decoded);
      }
      debugPrint('Wardrobe list responded ${response.statusCode}');
    } catch (_) {
      debugPrint('Wardrobe list could not be read.');
    }
    return null;
  }

  /// Fetches a single wardrobe item by ID.
  ///
  /// Returns the [WardrobeItem] on 200, or null when unreachable / not owned.
  Future<WardrobeItem?> getItem({required String itemId}) async {
    final account = WardrobeAccountScope.capture();
    try {
      final response = await _client
          .get(
            Uri.parse('$_baseUrl/v1/wardrobe/items/$itemId'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return WardrobeItem.fromJson(decoded);
      }
      if (response.statusCode == 404) {
        debugPrint('Wardrobe item not found (404): [redacted]');
      } else {
        debugPrint(
          'Wardrobe fetch responded ${response.statusCode}: [redacted]',
        );
      }
    } catch (error) {
      debugPrint('Wardrobe backend unreachable during fetch: [redacted]');
    }
    return null;
  }

  /// Creates a new wardrobe item.
  ///
  /// Returns the created [WardrobeItem] on 201, or null when unreachable.
  Future<WardrobeItem?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
    Map<String, dynamic>? attributes,
    List<String>? secondaryCategories,
  }) async {
    final account = WardrobeAccountScope.capture();
    try {
      final payload = {
        'name': name,
        'category': category,
        'color': color,
        if (material != null) 'material': material,
        if (imageRef != null) 'imageRef': imageRef.toJson(),
        // C-02-F: vision-observed fit evidence; omitted (null) unless analyzed.
        if (fit != null) 'fit': fit,
        if (fitConfidence != null) 'fitConfidence': fitConfidence,
        if (attributes != null) 'attributes': attributes,
        if (secondaryCategories != null)
          'secondaryCategories': secondaryCategories,
      };
      final response = await _client
          .post(
            Uri.parse('$_baseUrl/v1/wardrobe/items'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Authorization': 'Bearer $_devToken',
            },
            body: jsonEncode(payload),
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 201) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return WardrobeItem.fromJson(decoded);
      }
      debugPrint(
        'Wardrobe create responded ${response.statusCode}: [redacted]',
      );
    } catch (error) {
      debugPrint('Wardrobe backend unreachable during create: [redacted]');
    }
    return null;
  }

  /// Partially updates a wardrobe item.
  ///
  /// Returns the updated [WardrobeItem] on 200, or null when unreachable.
  Future<WardrobeItem?> updateItem({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool clearMaterial = false,
    bool? isFavorite,
    String? fit,
    bool clearFit = false,
    double? fitConfidence,
    MediaRef? imageRef,
    bool clearImageRef = false,
    Map<String, dynamic>? attributes,
    List<String>? secondaryCategories,
    bool clearAttributes = false,
    bool clearSecondaryCategories = false,
  }) async {
    final account = WardrobeAccountScope.capture();
    try {
      final payload = <String, dynamic>{};
      if (name != null) payload['name'] = name;
      if (category != null) payload['category'] = category;
      if (color != null) payload['color'] = color;
      if (clearMaterial) {
        payload['material'] = null;
      } else if (material != null) {
        payload['material'] = material;
      }
      if (isFavorite != null) payload['isFavorite'] = isFavorite;
      if (clearFit) {
        payload['fit'] = null;
      } else if (fit != null) {
        payload['fit'] = fit;
      }
      if (fitConfidence != null) payload['fitConfidence'] = fitConfidence;
      if (clearImageRef) {
        payload['imageRef'] = null;
      } else if (imageRef != null) {
        payload['imageRef'] = imageRef.toJson();
      }
      if (clearAttributes) {
        payload['attributes'] = null;
      } else if (attributes != null) {
        payload['attributes'] = attributes;
      }
      if (clearSecondaryCategories) {
        payload['secondaryCategories'] = null;
      } else if (secondaryCategories != null) {
        payload['secondaryCategories'] = secondaryCategories;
      }

      final response = await _client
          .patch(
            Uri.parse('$_baseUrl/v1/wardrobe/items/$itemId'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Authorization': 'Bearer $_devToken',
            },
            body: jsonEncode(payload),
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return WardrobeItem.fromJson(decoded);
      }
      debugPrint(
        'Wardrobe update responded ${response.statusCode}: [redacted]',
      );
    } catch (error) {
      debugPrint('Wardrobe backend unreachable during update: [redacted]');
    }
    return null;
  }

  /// Deletes a wardrobe item.
  ///
  /// Returns `true` on 204, or null when unreachable.
  Future<bool?> deleteItem({required String itemId}) async {
    final account = WardrobeAccountScope.capture();
    try {
      final response = await _client
          .delete(
            Uri.parse('$_baseUrl/v1/wardrobe/items/$itemId'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 204) {
        return true;
      }
      debugPrint(
        'Wardrobe delete responded ${response.statusCode}: [redacted]',
      );
    } catch (error) {
      debugPrint('Wardrobe backend unreachable during delete: [redacted]');
    }
    return null;
  }

  /// Fetches the owner-scoped impact preview before deleting a garment.
  ///
  /// Returns the decoded payload on 200, or null when the impact could not
  /// be established (unreachable backend, 404 or any other non-200 status).
  /// A null result is "unavailable", never "zero affected records".
  Future<Map<String, dynamic>?> getDeletionImpact({required String itemId}) async {
    final account = WardrobeAccountScope.capture();
    try {
      final response = await _client
          .get(
            Uri.parse('$_baseUrl/v1/wardrobe/items/$itemId/deletion-impact'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body);
        if (decoded is Map<String, dynamic>) return decoded;
      }
      debugPrint(
        'Wardrobe deletion impact responded ${response.statusCode}: [redacted]',
      );
    } catch (_) {
      debugPrint('Wardrobe backend unreachable during deletion impact.');
    }
    return null;
  }

  /// Fetches the derived wardrobe insight for the current user.
  ///
  /// Returns the [WardrobeInsight] on 200, or null when there is no insight
  /// to show: 204 (empty wardrobe — not an error), any other non-200
  /// status, or an unreachable backend. The backend-provided title/insight
  /// are rendered verbatim by the caller.
  Future<WardrobeInsight?> getInsight() async {
    final account = WardrobeAccountScope.capture();
    try {
      final response = await _client
          .get(
            Uri.parse('$_baseUrl/v1/wardrobe/insight'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return WardrobeInsight.fromJson(decoded);
      }
      if (response.statusCode == 204) {
        debugPrint('Wardrobe insight: empty wardrobe (204), no insight.');
      } else {
        debugPrint(
          'Wardrobe insight responded ${response.statusCode}: [redacted]',
        );
      }
    } catch (error) {
      debugPrint('Wardrobe backend unreachable during insight: [redacted]');
    }
    return null;
  }

  /// Fetches the read-only wear summary for the current user.
  ///
  /// Returns the [WearSummary] on 200 with a valid body, or null on any
  /// other status, a malformed body, or an unreachable backend. W-9 never
  /// returns 204 for an empty wardrobe (empty is a 200 zero object), so —
  /// unlike [getInsight] — there is no 204 branch: anything but a valid
  /// 200 hides the summary. UUID strings pass through verbatim. There is
  /// deliberately NO mock fallback, NO LearningService substitution, and
  /// NO automatic retry.
  Future<WearSummary?> getWearSummary() async {
    final account = WardrobeAccountScope.capture();
    try {
      final response = await _client
          .get(
            Uri.parse('$_baseUrl/v1/wardrobe/wear-summary'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return WearSummary.fromJson(decoded);
      }
      debugPrint('Wear summary responded ${response.statusCode}: [redacted]');
    } catch (error) {
      debugPrint(
        'Wardrobe backend unreachable during wear summary: [redacted]',
      );
    }
    return null;
  }

  /// Logs a wear event for backend wardrobe items.
  ///
  /// POSTs `{itemIds, wornAt?}` to `/v1/wardrobe/wears` with a fresh
  /// `Idempotency-Key` per logical action (pass [idempotencyKey] to keep
  /// the key stable across retries of the SAME action).
  ///
  /// [itemIds] are backend wardrobe UUIDs sent verbatim — this method
  /// never translates local mock IDs ("1"–"24") into backend UUIDs, so
  /// callers must pass real backend IDs. [wornAt] is omitted when null
  /// and the server defaults it to now.
  ///
  /// Returns the [WearEventLogResponse] on 201 (`created` distinguishes a
  /// fresh log from an idempotent replay), or null on 404/409/422/401,
  /// 5xx, malformed bodies, or network failure — an error is never turned
  /// into a fake success, and there is deliberately NO mock fallback.
  Future<WearEventLogResponse?> logWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
    String? savedLookId,
  }) async {
    final account = WardrobeAccountScope.capture();
    try {
      final request = WearEventLogRequest(
        itemIds: itemIds,
        wornAt: wornAt,
        savedLookId: savedLookId,
      );
      final response = await _client
          .post(
            Uri.parse('$_baseUrl/v1/wardrobe/wears'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Authorization': 'Bearer $_devToken',
              'Idempotency-Key': idempotencyKey ?? newWearIdempotencyKey(),
            },
            body: jsonEncode(request.toJson()),
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode == 201) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        return WearEventLogResponse.fromJson(decoded);
      }
      debugPrint('Wear log responded ${response.statusCode}: [redacted]');
    } catch (error) {
      debugPrint('Wardrobe backend unreachable during wear log: [redacted]');
    }
    return null;
  }

  /// Logs an ensemble wear event for multiple genuine backend wardrobe items.
  ///
  /// Conforms to `POST /v1/wardrobe/wears` (STEP 15.4B).
  Future<WearEventLogResponse?> logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
    String? savedLookId,
  }) =>
      logWear(
        itemIds: itemIds,
        wornAt: wornAt,
        idempotencyKey: idempotencyKey,
        savedLookId: savedLookId,
      );

  /// Most recent confirmed wear rows for the signed-in owner.
  Future<({List<WearEvent> items, int total})?> recentWears() async {
    if (!AuthSession.isAuthenticated) return null;
    final account = WardrobeAccountScope.capture();
    try {
      final response = await _client
          .get(
            Uri.parse('$_baseUrl/v1/wardrobe/wears?page_size=100'),
            headers: {'Authorization': 'Bearer $_devToken'},
          )
          .timeout(_timeout);
      if (!account.isCurrent) return null;
      AuthSession.noteStatus(response.statusCode);
      if (response.statusCode != 200) return null;
      final payload = jsonDecode(response.body) as Map<String, dynamic>;
      return (
        items: (payload['items'] as List<dynamic>)
            .map((row) => WearEvent.fromJson(row as Map<String, dynamic>))
            .toList(),
        total: payload['total'] as int,
      );
    } catch (_) {
      return null;
    }
  }

  void dispose() => _client.close();
}

/// Generates a fresh v4-style client idempotency key for one wear-logging
/// action.
///
/// Mirrors `newOutfitIdempotencyKey()` in the assistant feature without
/// importing across features (feature-first boundary): 122 random bits
/// formatted as UUID text, no new dependency. The backend remains
/// authoritative for idempotency; Flutter only guarantees a fresh key per
/// new action — pass [idempotencyKey] explicitly to keep the key stable
/// across retries of the SAME action. Production callers (wardrobe item
/// details capture, STEP 17.5) mint one key per logical action through
/// this function; no second implementation exists.
String newWearIdempotencyKey() {
  final random = Random.secure();
  final bytes = List<int>.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 0x0F) | 0x40;
  bytes[8] = (bytes[8] & 0x3F) | 0x80;
  String hex(int v) => v.toRadixString(16).padLeft(2, '0');
  final h = bytes.map(hex).join();
  return '${h.substring(0, 8)}-${h.substring(8, 12)}-'
      '${h.substring(12, 16)}-${h.substring(16, 20)}-${h.substring(20)}';
}
