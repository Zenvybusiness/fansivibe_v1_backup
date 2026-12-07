import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_models.dart';

/// Transport for the accepted K10.3 garment-guidance contract.
///
/// Authenticated requests use the owner endpoint; guests use the ephemeral
/// endpoint with no Authorization header. No caller-supplied owner id is ever
/// sent, and temporary answers are never persisted client-side.
class GarmentGuidanceClient {
  GarmentGuidanceClient({
    http.Client? client,
    String? baseUrl,
    Duration? timeout,
  }) : _client = client ?? http.Client(),
       _baseUrl = baseUrl ?? AppConfig.resolvedApiBaseUrl,
       _timeout = timeout ?? AppConfig.defaultApiTimeout;

  static const String _ownerPath = '/v1/analysis/garment/guidance/v1';
  static const String _guestPath = '/v1/analysis/garment/guidance/v1/ephemeral';
  static const String _continuationHeader = 'garment-continuation';

  final http.Client _client;
  final String _baseUrl;
  final Duration _timeout;

  Future<GarmentGuidanceOutcome> evaluate(GarmentGuidanceRequest request) =>
      _post(request.toJson());

  Future<GarmentGuidanceOutcome> answer({
    required String continuation,
    required GarmentGuidanceRequest initial,
    required String questionId,
    required String value,
    List<Map<String, String>> answers = const [],
  }) => _post({
    'contract_version': kGarmentGuidanceContractVersion,
    'operation': 'answer',
    'continuation': continuation,
    'initial': initial.toJson(),
    'answers': answers,
    'answer': {'key': questionId, 'value': value},
  });

  Future<GarmentGuidanceOutcome> _post(Map<String, dynamic> body) async {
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
      return const GarmentGuidanceOutcome(
        failure: GarmentGuidanceFailure(GarmentGuidanceFailureKind.network),
      );
    }

    AuthSession.noteStatus(response.statusCode);
    if (AuthSession.authVersion.value != authVersion) {
      return const GarmentGuidanceOutcome(
        failure: GarmentGuidanceFailure(
          GarmentGuidanceFailureKind.sessionChanged,
        ),
      );
    }

    switch (response.statusCode) {
      case 200:
      case 503:
        try {
          final decoded = jsonDecode(response.body);
          final result = GarmentGuidanceResult.fromJson(
            Map<String, dynamic>.from(decoded as Map),
          );
          final continuation = response.headers.entries
              .where((entry) => entry.key.toLowerCase() == _continuationHeader)
              .map((entry) => entry.value)
              .firstOrNull;
          return GarmentGuidanceOutcome(
            result: result,
            continuation: continuation != null && continuation.isNotEmpty
                ? continuation
                : null,
          );
        } catch (_) {
          return const GarmentGuidanceOutcome(
            failure: GarmentGuidanceFailure(
              GarmentGuidanceFailureKind.invalidResponse,
            ),
          );
        }
      case 401:
        return const GarmentGuidanceOutcome(
          failure: GarmentGuidanceFailure(
            GarmentGuidanceFailureKind.sessionChanged,
          ),
        );
      case 404:
        return const GarmentGuidanceOutcome(
          failure: GarmentGuidanceFailure(
            GarmentGuidanceFailureKind.profileNotFound,
          ),
        );
      case 409:
        return const GarmentGuidanceOutcome(
          failure: GarmentGuidanceFailure(GarmentGuidanceFailureKind.expired),
        );
      case 422:
        return const GarmentGuidanceOutcome(
          failure: GarmentGuidanceFailure(
            GarmentGuidanceFailureKind.invalidAnswer,
          ),
        );
      default:
        return const GarmentGuidanceOutcome(
          failure: GarmentGuidanceFailure(
            GarmentGuidanceFailureKind.invalidResponse,
          ),
        );
    }
  }
}
