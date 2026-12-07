import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Transport for the accepted K12.3 aesthetic-guidance contract (`k12.3.v1`).
///
/// Authenticated requests use `/v1/analysis/aesthetic/guidance/v1`; guests use
/// `/v1/analysis/aesthetic/guidance/v1/ephemeral` with no Authorization header.
/// Answer, correction, and alternative operations use validated stateless fresh
/// evaluation (no continuation headers or server-side interaction history).
class AestheticGuidanceClient {
  AestheticGuidanceClient({
    http.Client? client,
    String? baseUrl,
    Duration? timeout,
  }) : _client = client ?? http.Client(),
       _baseUrl = baseUrl ?? AppConfig.resolvedApiBaseUrl,
       _timeout = timeout ?? AppConfig.defaultApiTimeout;

  static const String _ownerPath = '/v1/analysis/aesthetic/guidance/v1';
  static const String _guestPath =
      '/v1/analysis/aesthetic/guidance/v1/ephemeral';

  final http.Client _client;
  final String _baseUrl;
  final Duration _timeout;

  Future<AestheticGuidanceOutcome> evaluate(AestheticGuidanceRequest request) =>
      _post(request.toEvaluateJson());

  Future<AestheticGuidanceOutcome> answer({
    required AestheticGuidanceRequest baseRequest,
    required String questionId,
    required String value,
  }) => _post(baseRequest.toAnswerJson(questionId: questionId, answer: value));

  Future<AestheticGuidanceOutcome> correct({
    required AestheticGuidanceRequest baseRequest,
    required String itemId,
    required AestheticCorrectionChanges changes,
  }) => _post(baseRequest.toCorrectJson(itemId: itemId, changes: changes));

  Future<AestheticGuidanceOutcome> evaluateAlternatives({
    required AestheticGuidanceRequest baseRequest,
    required List<AestheticAlternativeInput> alternatives,
  }) => _post(baseRequest.toAlternativeJson(alternatives));

  Future<AestheticGuidanceOutcome> _post(Map<String, dynamic> body) async {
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
      return const AestheticGuidanceOutcome(
        failure: AestheticGuidanceFailure(AestheticGuidanceFailureKind.network),
      );
    }

    AuthSession.noteStatus(response.statusCode);
    if (AuthSession.authVersion.value != authVersion) {
      return const AestheticGuidanceOutcome(
        failure: AestheticGuidanceFailure(
          AestheticGuidanceFailureKind.sessionChanged,
        ),
      );
    }

    switch (response.statusCode) {
      case 200:
      case 503:
        try {
          final decoded = jsonDecode(response.body);
          final result = AestheticGuidanceResult.fromJson(
            Map<String, dynamic>.from(decoded as Map),
          );
          return AestheticGuidanceOutcome(result: result);
        } catch (_) {
          return const AestheticGuidanceOutcome(
            failure: AestheticGuidanceFailure(
              AestheticGuidanceFailureKind.invalidResponse,
            ),
          );
        }
      case 401:
        return const AestheticGuidanceOutcome(
          failure: AestheticGuidanceFailure(
            AestheticGuidanceFailureKind.sessionChanged,
          ),
        );
      case 404:
        return const AestheticGuidanceOutcome(
          failure: AestheticGuidanceFailure(
            AestheticGuidanceFailureKind.referenceNotFound,
          ),
        );
      case 422:
        return const AestheticGuidanceOutcome(
          failure: AestheticGuidanceFailure(
            AestheticGuidanceFailureKind.validationError,
          ),
        );
      default:
        return const AestheticGuidanceOutcome(
          failure: AestheticGuidanceFailure(
            AestheticGuidanceFailureKind.invalidResponse,
          ),
        );
    }
  }
}
