import 'dart:typed_data';

import 'package:http/http.dart' as http;
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Saves the owned scan and its matching original image together.
class OutfitScanSaveClient {
  OutfitScanSaveClient({http.Client? client})
    : _client = client ?? http.Client();

  final http.Client _client;

  Future<bool> save({required String runId, required Uint8List image}) async {
    final token = AuthSession.token;
    final epoch = AuthSession.authVersion.value;
    if (token == null || token.isEmpty || image.isEmpty) return false;
    try {
      final request =
          http.MultipartRequest(
              'POST',
              Uri.parse('${AppConfig.resolvedApiBaseUrl}/v1/looks/saved/scan'),
            )
            ..headers['Authorization'] = 'Bearer $token'
            ..fields['run_id'] = runId
            ..files.add(
              http.MultipartFile.fromBytes('image', image, filename: 'outfit'),
            );
      final response = await _client
          .send(request)
          .timeout(AppConfig.defaultApiTimeout);
      await response.stream.drain<void>();
      if (epoch != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return false;
      }
      AuthSession.noteStatus(response.statusCode);
      return response.statusCode == 201 || response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }
}
