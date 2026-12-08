import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';

/// HTTP client for the K14.3 Unified Trend Evaluation API (`k14.3.v1`).
///
/// Authenticated customers use `POST /v1/trends/evaluation/v1` with Bearer
/// token (the backend resolves the shared User Model; no ownerId is ever
/// sent). Guests use `POST /v1/trends/evaluation/v1/ephemeral` with no
/// Authorization header and only approved ephemeral preferences.
class TrendIntelligenceClient {
  TrendIntelligenceClient({
    http.Client? client,
    String? baseUrl,
    Duration? timeout,
  }) : _client = client ?? http.Client(),
       _baseUrl = baseUrl ?? AppConfig.resolvedApiBaseUrl,
       _timeout = timeout ?? AppConfig.defaultApiTimeout;

  static const String ownerPath = '/v1/trends/evaluation/v1';
  static const String guestPath = '/v1/trends/evaluation/v1/ephemeral';

  final http.Client _client;
  final String _baseUrl;
  final Duration _timeout;

  Future<TrendIntelligenceOutcome> evaluate(
    TrendEvaluationRequest request,
  ) async {
    final token = AuthSession.token;
    final authenticated = token != null && token.isNotEmpty;
    final authVersion = AuthSession.authVersion.value;

    final path = authenticated ? ownerPath : guestPath;
    final payload = authenticated
        ? request.toOwnerJson()
        : request.toEphemeralJson();

    late final http.Response response;
    try {
      response = await _client
          .post(
            Uri.parse('$_baseUrl$path'),
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              if (authenticated) 'Authorization': 'Bearer $token',
            },
            body: jsonEncode(payload),
          )
          .timeout(_timeout);
    } catch (_) {
      return const TrendIntelligenceOutcome(
        failure: TrendIntelligenceFailure(TrendIntelligenceFailureKind.network),
      );
    }

    AuthSession.noteStatus(response.statusCode);
    if (AuthSession.authVersion.value != authVersion) {
      return TrendIntelligenceOutcome(
        failure: const TrendIntelligenceFailure(
          TrendIntelligenceFailureKind.sessionChanged,
        ),
        httpStatusCode: response.statusCode,
      );
    }

    switch (response.statusCode) {
      case 200:
        return _parse200(response);
      case 503:
        return TrendIntelligenceOutcome(
          result: _tryParseResult(response.body),
          failure: const TrendIntelligenceFailure(
            TrendIntelligenceFailureKind.knowledgeUnavailable,
          ),
          httpStatusCode: 503,
        );
      case 429:
        return const TrendIntelligenceOutcome(
          failure: TrendIntelligenceFailure(
            TrendIntelligenceFailureKind.rateLimited,
          ),
          httpStatusCode: 429,
        );
      case 401:
        return const TrendIntelligenceOutcome(
          failure: TrendIntelligenceFailure(
            TrendIntelligenceFailureKind.unauthorized,
          ),
          httpStatusCode: 401,
        );
      case 422:
        return const TrendIntelligenceOutcome(
          failure: TrendIntelligenceFailure(
            TrendIntelligenceFailureKind.invalidRequest,
          ),
          httpStatusCode: 422,
        );
      default:
        return TrendIntelligenceOutcome(
          failure: const TrendIntelligenceFailure(
            TrendIntelligenceFailureKind.invalidResponse,
          ),
          httpStatusCode: response.statusCode,
        );
    }
  }

  TrendIntelligenceOutcome _parse200(http.Response response) {
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is! Map) {
        return const TrendIntelligenceOutcome(
          failure: TrendIntelligenceFailure(
            TrendIntelligenceFailureKind.invalidResponse,
          ),
          httpStatusCode: 200,
        );
      }
      final result = TrendEvaluationResult.fromJson(
        Map<String, dynamic>.from(decoded),
      );
      return TrendIntelligenceOutcome(result: result, httpStatusCode: 200);
    } on UnsupportedTrendContractException catch (e) {
      return TrendIntelligenceOutcome(
        failure: TrendIntelligenceFailure(
          TrendIntelligenceFailureKind.unsupportedContract,
          detail: e.contractVersion,
        ),
        httpStatusCode: 200,
      );
    } catch (_) {
      return const TrendIntelligenceOutcome(
        failure: TrendIntelligenceFailure(
          TrendIntelligenceFailureKind.invalidResponse,
        ),
        httpStatusCode: 200,
      );
    }
  }

  TrendEvaluationResult? _tryParseResult(String body) {
    try {
      final decoded = jsonDecode(body);
      if (decoded is Map) {
        return TrendEvaluationResult.fromJson(
          Map<String, dynamic>.from(decoded),
        );
      }
    } catch (_) {
      // Fall through to null; 503 failure still surfaces cleanly.
    }
    return null;
  }

  void dispose() => _client.close();
}
