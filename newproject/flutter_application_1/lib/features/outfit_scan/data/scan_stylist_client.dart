import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

class ScanStylistClient {
  ScanStylistClient({http.Client? client, this.guestToken})
    : _client = client ?? http.Client();
  final http.Client _client;
  final String? guestToken;

  Future<Map<String, dynamic>?> load(String runId) => _request(runId);
  Future<Map<String, dynamic>?> save(
    String runId,
    Map<String, String> answers,
    int version,
  ) => _request(runId, body: {'answers': answers, 'version': version});

  Future<Map<String, dynamic>?> _request(
    String runId, {
    Map<String, dynamic>? body,
  }) async {
    final token = AuthSession.token;
    final epoch = AuthSession.authVersion.value;
    if (guestToken == null && (token == null || token.isEmpty)) return null;
    final uri = Uri.parse(
      guestToken == null
          ? '${AppConfig.resolvedApiBaseUrl}/v1/analysis/runs/${Uri.encodeComponent(runId)}/scan-stylist'
          : '${AppConfig.resolvedApiBaseUrl}/v1/analysis/outfit/guest-jobs/${Uri.encodeComponent(runId)}/stylist',
    );
    final headers = <String, String>{
      if (guestToken == null) 'Authorization': 'Bearer $token',
      if (guestToken != null) 'X-Guest-Scan-Token': guestToken!,
      'Content-Type': 'application/json',
    };
    try {
      final response =
          await (body == null
                  ? _client.get(uri, headers: headers)
                  : _client.put(uri, headers: headers, body: jsonEncode(body)))
              .timeout(AppConfig.defaultApiTimeout);
      if (guestToken == null &&
          (epoch != AuthSession.authVersion.value ||
              token != AuthSession.token)) {
        return null;
      }
      if (response.statusCode != 200) return null;
      final data = jsonDecode(response.body);
      return data is Map<String, dynamic> ? data : null;
    } catch (_) {
      return null;
    }
  }
}
