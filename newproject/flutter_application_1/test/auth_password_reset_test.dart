import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:fansivibe/features/auth/data/auth_client.dart';
import 'package:fansivibe/features/auth/data/auth_models.dart';

void main() {
  test('requests reset without revealing account data to the client', () async {
    late Uri requestUri;
    late Map<String, dynamic> body;
    final client = AuthClient(
      baseUrl: 'https://api.test',
      client: MockClient((request) async {
        requestUri = request.url;
        body = jsonDecode(request.body) as Map<String, dynamic>;
        return http.Response('{"message":"If an account exists..."}', 202);
      }),
    );

    expect(
      await client.requestPasswordReset(email: 'person@example.com'),
      AuthStatus.passwordResetSent,
    );
    expect(requestUri.path, '/v1/auth/password-reset/request');
    expect(body, {'email': 'person@example.com'});
    client.dispose();
  });

  test('submits the one-time token and new password', () async {
    late Map<String, dynamic> body;
    final client = AuthClient(
      baseUrl: 'https://api.test',
      client: MockClient((request) async {
        body = jsonDecode(request.body) as Map<String, dynamic>;
        return http.Response('', 204);
      }),
    );

    expect(
      await client.resetPassword(
        token: 'opaque-token',
        password: 'NewPassw0rd',
      ),
      AuthStatus.passwordReset,
    );
    expect(body, {'token': 'opaque-token', 'newPassword': 'NewPassw0rd'});
    client.dispose();
  });
}
