import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';

/// Transport for the accepted K13.3 occasion-guidance contract.
///
/// Authenticated requests use `/v1/analysis/occasion/guidance/v1`; guests use
/// `/v1/analysis/occasion/guidance/v1/ephemeral` with no Authorization header,
/// no continuation token, and no answer operations. The
/// `X-Occasion-Continuation` response header is read whenever issued.
class OccasionGuidanceClient {
  OccasionGuidanceClient({
    http.Client? client,
    String? baseUrl,
    Duration? timeout,
  }) : _client = client ?? http.Client(),
       _baseUrl = baseUrl ?? AppConfig.resolvedApiBaseUrl,
       _timeout = timeout ?? AppConfig.defaultApiTimeout;

  static const String _ownerPath = '/v1/analysis/occasion/guidance/v1';
  static const String _guestPath =
      '/v1/analysis/occasion/guidance/v1/ephemeral';
  static const String _continuationHeader = 'x-occasion-continuation';

  final http.Client _client;
  final String _baseUrl;
  final Duration _timeout;

  Future<OccasionGuidanceOutcome> evaluate(OccasionGuidanceRequest request) =>
      _post(request.toEvaluateJson());

  Future<OccasionGuidanceOutcome> answer({
    required OccasionGuidanceRequest initial,
    required List<OccasionAnswerInput> answers,
    required OccasionAnswerInput answer,
    required String continuation,
  }) {
    // Guests never receive a continuation token, so an answer operation can
    // never be valid for them. Fail closed locally instead of hitting 422.
    if (!AuthSession.isAuthenticated) {
      return Future.value(
        const OccasionGuidanceOutcome(
          failure: OccasionGuidanceFailure(
            OccasionGuidanceFailureKind.invalidAnswer,
          ),
        ),
      );
    }
    return _post(
      initial.toAnswerJson(
        continuation: continuation,
        answers: answers,
        answer: answer,
      ),
    );
  }

  Future<OccasionGuidanceOutcome> correct({
    required OccasionGuidanceRequest evaluation,
    required Map<String, dynamic> corrections,
    String? itemId,
    String? continuation,
    List<OccasionAnswerInput> answers = const [],
  }) => _post(
    evaluation.toCorrectJson(
      corrections: corrections,
      itemId: itemId,
      continuation: continuation,
      answers: answers,
    ),
  );

  Future<OccasionGuidanceOutcome> evaluateAlternatives({
    required OccasionGuidanceRequest evaluation,
    required List<OccasionAlternativeInput> alternatives,
    String? continuation,
    List<OccasionAnswerInput> answers = const [],
  }) => _post(
    evaluation.toAlternativeJson(
      alternatives: alternatives,
      continuation: continuation,
      answers: answers,
    ),
  );

  Future<OccasionGuidanceOutcome> _post(Map<String, dynamic> body) async {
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
      return const OccasionGuidanceOutcome(
        failure: OccasionGuidanceFailure(OccasionGuidanceFailureKind.network),
      );
    }

    AuthSession.noteStatus(response.statusCode);
    if (AuthSession.authVersion.value != authVersion) {
      return const OccasionGuidanceOutcome(
        failure: OccasionGuidanceFailure(
          OccasionGuidanceFailureKind.sessionChanged,
        ),
      );
    }

    switch (response.statusCode) {
      case 200:
      case 503:
        try {
          final decoded = jsonDecode(response.body);
          final result = OccasionGuidanceResult.fromJson(
            Map<String, dynamic>.from(decoded as Map),
          );
          final continuation = response.headers.entries
              .where((e) => e.key.toLowerCase() == _continuationHeader)
              .map((e) => e.value)
              .firstOrNull;
          return OccasionGuidanceOutcome(
            result: result,
            continuation: continuation != null && continuation.isNotEmpty
                ? continuation
                : null,
          );
        } catch (_) {
          return const OccasionGuidanceOutcome(
            failure: OccasionGuidanceFailure(
              OccasionGuidanceFailureKind.invalidResponse,
            ),
          );
        }
      case 401:
        return const OccasionGuidanceOutcome(
          failure: OccasionGuidanceFailure(
            OccasionGuidanceFailureKind.sessionChanged,
          ),
        );
      case 404:
        return const OccasionGuidanceOutcome(
          failure: OccasionGuidanceFailure(
            OccasionGuidanceFailureKind.notFound,
          ),
        );
      case 409:
        return const OccasionGuidanceOutcome(
          failure: OccasionGuidanceFailure(OccasionGuidanceFailureKind.expired),
        );
      case 422:
        return const OccasionGuidanceOutcome(
          failure: OccasionGuidanceFailure(
            OccasionGuidanceFailureKind.invalidAnswer,
          ),
        );
      default:
        return const OccasionGuidanceOutcome(
          failure: OccasionGuidanceFailure(
            OccasionGuidanceFailureKind.invalidResponse,
          ),
        );
    }
  }
}
