import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';

/// Transport for the accepted K11.3 outfit-guidance contract (`k11.3.v1`).
///
/// Authenticated requests use `/v1/analysis/outfit/guidance/v1`; guests use
/// `/v1/analysis/outfit/guidance/v1/ephemeral` with no Authorization header.
/// Answer and correction operations use validated stateless fresh evaluation
/// (no continuation headers or server-side interaction history are invented).
class OutfitGuidanceClient {
  OutfitGuidanceClient({
    http.Client? client,
    String? baseUrl,
    Duration? timeout,
  }) : _client = client ?? http.Client(),
       _baseUrl = baseUrl ?? AppConfig.resolvedApiBaseUrl,
       _timeout = timeout ?? AppConfig.defaultApiTimeout;

  static const String _ownerPath = '/v1/analysis/outfit/guidance/v1';
  static const String _guestPath = '/v1/analysis/outfit/guidance/v1/ephemeral';

  final http.Client _client;
  final String _baseUrl;
  final Duration _timeout;

  Future<OutfitGuidanceOutcome> evaluate(OutfitGuidanceRequest request) =>
      _post(request.copyWith(operation: OutfitOperation.evaluate).toJson());

  Future<OutfitGuidanceOutcome> answer({
    required OutfitGuidanceRequest baseRequest,
    required String questionId,
    required String value,
  }) => _post(
    baseRequest
        .copyWith(
          operation: OutfitOperation.answer,
          answer: OutfitAnswer(questionId: questionId, value: value),
          clearCorrection: true,
          clearAlternative: true,
        )
        .toJson(),
  );

  Future<OutfitGuidanceOutcome> correct({
    required OutfitGuidanceRequest baseRequest,
    required String itemId,
    required OutfitCorrectionChanges changes,
  }) => _post(
    baseRequest
        .copyWith(
          operation: OutfitOperation.correct,
          correction: OutfitCorrection(itemId: itemId, changes: changes),
          clearAnswer: true,
          clearAlternative: true,
        )
        .toJson(),
  );

  Future<OutfitGuidanceOutcome> evaluateAlternative({
    required OutfitGuidanceRequest baseRequest,
    required OutfitAlternativeInput alternative,
  }) => _post(
    baseRequest
        .copyWith(
          operation: OutfitOperation.alternative,
          alternative: alternative,
          clearAnswer: true,
          clearCorrection: true,
        )
        .toJson(),
  );

  Future<OutfitGuidanceOutcome> _post(Map<String, dynamic> body) async {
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
      return const OutfitGuidanceOutcome(
        failure: OutfitGuidanceFailure(OutfitGuidanceFailureKind.network),
      );
    }

    AuthSession.noteStatus(response.statusCode);
    if (AuthSession.authVersion.value != authVersion) {
      return const OutfitGuidanceOutcome(
        failure: OutfitGuidanceFailure(
          OutfitGuidanceFailureKind.sessionChanged,
        ),
      );
    }

    switch (response.statusCode) {
      case 200:
      case 503:
        try {
          final decoded = jsonDecode(response.body);
          final result = OutfitGuidanceResult.fromJson(
            Map<String, dynamic>.from(decoded as Map),
          );
          return OutfitGuidanceOutcome(result: result);
        } catch (_) {
          return const OutfitGuidanceOutcome(
            failure: OutfitGuidanceFailure(
              OutfitGuidanceFailureKind.invalidResponse,
            ),
          );
        }
      case 401:
        return const OutfitGuidanceOutcome(
          failure: OutfitGuidanceFailure(
            OutfitGuidanceFailureKind.sessionChanged,
          ),
        );
      case 404:
        return const OutfitGuidanceOutcome(
          failure: OutfitGuidanceFailure(
            OutfitGuidanceFailureKind.referenceNotFound,
          ),
        );
      case 422:
        return const OutfitGuidanceOutcome(
          failure: OutfitGuidanceFailure(
            OutfitGuidanceFailureKind.validationError,
          ),
        );
      default:
        return const OutfitGuidanceOutcome(
          failure: OutfitGuidanceFailure(
            OutfitGuidanceFailureKind.invalidResponse,
          ),
        );
    }
  }
}
