import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_models.dart';

/// Transport for the accepted K9.3 color-guidance contract.
///
/// Authenticated requests use the owner endpoint; guests use the ephemeral
/// endpoint with no Authorization header. No caller-supplied owner id is ever
/// sent, and temporary answers are never persisted client-side.
class ColorGuidanceClient {
  ColorGuidanceClient({http.Client? client, String? baseUrl, Duration? timeout})
    : _client = client ?? http.Client(),
      _baseUrl = baseUrl ?? AppConfig.resolvedApiBaseUrl,
      _timeout = timeout ?? AppConfig.defaultApiTimeout;

  static const String _ownerPath = '/v1/analysis/color/guidance/v1';
  static const String _guestPath = '/v1/analysis/color/guidance/v1/ephemeral';
  static const String _continuationHeader = 'color-continuation';

  final http.Client _client;
  final String _baseUrl;
  final Duration _timeout;

  Future<ColorGuidanceOutcome> evaluate(ColorGuidanceRequest request) =>
      _post(request.toJson());

  Future<ColorGuidanceOutcome> answer({
    required String continuation,
    required String questionId,
    required String value,
  }) => _post({
    'contract_version': kColorGuidanceContractVersion,
    'operation': 'answer',
    'continuation': continuation,
    'answer': {'key': questionId, 'value': value},
  });

  Future<ColorGuidanceOutcome> _post(Map<String, dynamic> body) async {
    final token = AuthSession.token;
    final authenticated = token != null && token.isNotEmpty;
    final authVersion = AuthSession.authVersion.value;

    late final http.Response response;
    try {
      response = await _client
          .post(
            Uri.parse('$_baseUrl${authenticated ? _ownerPath : _guestPath}'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              if (authenticated) 'Authorization': 'Bearer $token',
            },
            body: jsonEncode(body),
          )
          .timeout(_timeout);
    } catch (_) {
      return const ColorGuidanceOutcome(
        failure: ColorGuidanceFailure(ColorGuidanceFailureKind.network),
      );
    }

    AuthSession.noteStatus(response.statusCode);
    if (AuthSession.authVersion.value != authVersion) {
      return const ColorGuidanceOutcome(
        failure: ColorGuidanceFailure(ColorGuidanceFailureKind.sessionChanged),
      );
    }

    switch (response.statusCode) {
      case 200:
      case 503:
        try {
          final decoded = jsonDecode(response.body);
          final result = ColorGuidanceResult.fromJson(
            Map<String, dynamic>.from(decoded as Map),
          );
          final continuation = response.headers.entries
              .where((entry) => entry.key.toLowerCase() == _continuationHeader)
              .map((entry) => entry.value)
              .firstOrNull;
          return ColorGuidanceOutcome(
            result: result,
            continuation: continuation != null && continuation.isNotEmpty
                ? continuation
                : null,
          );
        } catch (_) {
          return const ColorGuidanceOutcome(
            failure: ColorGuidanceFailure(
              ColorGuidanceFailureKind.invalidResponse,
            ),
          );
        }
      case 401:
        return const ColorGuidanceOutcome(
          failure: ColorGuidanceFailure(
            ColorGuidanceFailureKind.sessionChanged,
          ),
        );
      case 404:
        return const ColorGuidanceOutcome(
          failure: ColorGuidanceFailure(
            ColorGuidanceFailureKind.profileNotFound,
          ),
        );
      case 409:
        return const ColorGuidanceOutcome(
          failure: ColorGuidanceFailure(ColorGuidanceFailureKind.expired),
        );
      case 422:
        return const ColorGuidanceOutcome(
          failure: ColorGuidanceFailure(ColorGuidanceFailureKind.invalidAnswer),
        );
      default:
        return const ColorGuidanceOutcome(
          failure: ColorGuidanceFailure(
            ColorGuidanceFailureKind.invalidResponse,
          ),
        );
    }
  }
}
