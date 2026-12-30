import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';

/// Owner-scoped access to the existing outfit and saved-look contracts.
class WardrobeCompositionClient {
  Future<Map<String, dynamic>?> _request(
    String path, {
    Map<String, dynamic>? body,
    bool delete = false,
  }) async {
    final token = AuthSession.token;
    final version = AuthSession.authVersion.value;
    if (token == null || token.isEmpty) return null;
    final client = http.Client();
    try {
      final uri = Uri.parse('${AppConfig.resolvedApiBaseUrl}/v1/$path');
      final headers = {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      };
      final response =
          await (delete
                  ? client.delete(uri, headers: headers)
                  : body != null
                  ? client.post(uri, headers: headers, body: jsonEncode(body))
                  : client.get(uri, headers: headers))
              .timeout(const Duration(seconds: 15));
      if (version != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(response.statusCode);
      if (delete &&
          (response.statusCode == 200 || response.statusCode == 204)) {
        return {};
      }
      if (response.statusCode != 200) return null;
      return jsonDecode(response.body) as Map<String, dynamic>;
    } catch (_) {
      return null;
    } finally {
      client.close();
    }
  }

  Future<Map<String, dynamic>?> evaluate(
    List<String> ids,
    String occasion,
    String? weather, {
    String? eventId,
    String? discoveryLookId,
    String? stylingGoal,
  }) => _request(
    'outfits/wardrobe-draft/evaluate',
    body: {
      'itemIds': ids,
      'occasion': occasion,
      if (eventId != null) 'eventId': eventId,
      if (discoveryLookId != null) 'discoveryLookId': discoveryLookId,
      if (stylingGoal != null && stylingGoal.isNotEmpty)
        'stylingGoal': stylingGoal,
      if (weather != null) 'weatherContext': weather,
    },
  );
  Future<Map<String, dynamic>?> references(int page) =>
      _request('outfits/wardrobe-references?page=$page');
  Future<Map<String, dynamic>?> matches(String id) =>
      _request('outfits/wardrobe-references/$id/matches');
  Future<Map<String, dynamic>?> discoveryMatches(String id) =>
      _request('outfits/wardrobe-references/discovery/$id/matches');
  Future<Map<String, dynamic>?> outfitUsage() =>
      _request('outfits/wardrobe-insights/outfit-usage');
  Future<bool> deleteSaved(String id) async =>
      await _request('looks/saved/$id', delete: true) != null;
  Future<bool> save(Map<String, dynamic> snapshot, String key) async {
    final version = AuthSession.authVersion.value;
    if (!AuthSession.isAuthenticated) return false;
    final result = await OutfitBuilderClient().saveOutfit(
      title: 'My outfit',
      snapshot: snapshot,
      idempotencyKey: key,
    );
    return version == AuthSession.authVersion.value && result != null;
  }
}
