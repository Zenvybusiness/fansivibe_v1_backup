import 'dart:convert';
import 'dart:typed_data';

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/data/models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  test(
    'AS03-R2: Guest text and photo requests omit Authorization header (never Bearer dev)',
    () async {
      final seenAuthHeaders = <String?>[];
      final client = AssistantClient(
        client: MockClient((request) async {
          seenAuthHeaders.add(request.headers['Authorization']);
          return http.Response(
            jsonEncode({'intent': 'greeting', 'text': 'Guest OK'}),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      final textReply = await client.chat(
        history: [const AssistantMessage(role: 'user', text: 'hello')],
        context: const AssistantUserContext(),
      );
      expect(textReply?.text, 'Guest OK');

      final imageReply = await client.chatWithImage(
        bytes: Uint8List.fromList([1, 2, 3]),
        filename: 'outfit.jpg',
        message: 'What shoes work?',
        history: const [],
        context: const AssistantUserContext(),
      );
      expect(imageReply?.text, 'Guest OK');
      expect(seenAuthHeaders, [null, null]);
    },
  );

  test(
    'AS03-R2: Valid authenticated text and photo requests preserve Bearer token',
    () async {
      await AuthSession.saveSession('valid-user-jwt-123');
      final seenAuthHeaders = <String?>[];
      final client = AssistantClient(
        client: MockClient((request) async {
          seenAuthHeaders.add(request.headers['Authorization']);
          return http.Response(
            jsonEncode({'intent': 'greeting', 'text': 'Auth OK'}),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      final textReply = await client.chat(
        history: [const AssistantMessage(role: 'user', text: 'hello')],
        context: const AssistantUserContext(),
      );
      expect(textReply?.text, 'Auth OK');

      final imageReply = await client.chatWithImage(
        bytes: Uint8List.fromList([1, 2, 3]),
        filename: 'outfit.jpg',
        message: 'What shoes work?',
        history: const [],
        context: const AssistantUserContext(),
      );
      expect(imageReply?.text, 'Auth OK');
      expect(seenAuthHeaders, [
        'Bearer valid-user-jwt-123',
        'Bearer valid-user-jwt-123',
      ]);
    },
  );

  test(
    'AS03-R2: Rejected authenticated text and photo requests (401) are never retried as guest',
    () async {
      await AuthSession.saveSession('expired-token-xyz');
      var callCount = 0;
      var expectedToken = 'expired-token-xyz';

      final client = AssistantClient(
        client: MockClient((request) async {
          callCount++;
          expect(request.headers['Authorization'], 'Bearer $expectedToken');
          return http.Response('{"detail":"Unauthorized"}', 401);
        }),
      );

      final reply = await client.chat(
        history: [
          const AssistantMessage(role: 'user', text: 'show my wardrobe'),
        ],
        context: const AssistantUserContext(),
      );
      expect(reply, isNull);
      expect(callCount, 1);
      expect(AuthSession.isAuthenticated, isFalse);

      await AuthSession.saveSession('expired-token-img');
      expectedToken = 'expired-token-img';
      callCount = 0;
      final imageReply = await client.chatWithImage(
        bytes: Uint8List.fromList([1, 2, 3]),
        filename: 'outfit.jpg',
        message: 'What shoes work?',
        history: const [],
        context: const AssistantUserContext(),
      );
      expect(imageReply, isNull);
      expect(callCount, 1);
      expect(AuthSession.isAuthenticated, isFalse);
    },
  );

  test(
    'AS03-R2: Account switch & logout clear previous credentials and profile mirrors',
    () async {
      await AuthSession.saveSession('account-a-token');
      LocalStorage.displayName = 'User A';
      LocalStorage.userProfile = {'styleType': 'classic', 'faceShape': 'oval'};

      await AuthSession.saveSession('account-b-token');
      expect(AuthSession.token, 'account-b-token');
      expect(LocalStorage.displayName, isNull);
      expect(LocalStorage.userProfile.containsKey('styleType'), isFalse);
      expect(LocalStorage.userProfile.containsKey('faceShape'), isFalse);

      await AuthSession.clearSession();
      expect(AuthSession.isAuthenticated, isFalse);
      expect(AuthSession.token, isNull);
    },
  );

  test(
    'AS03-R2: Protected endpoints preserve session Bearer when signed in and never emit Bearer dev in production',
    () async {
      await AuthSession.saveSession('protected-session-token');
      String? saveAuth;
      String? profileAuth;
      final client = AssistantClient(
        client: MockClient((request) async {
          if (request.url.path == '/v1/looks/saved') {
            saveAuth = request.headers['Authorization'];
            return http.Response(
              jsonEncode({
                'id': '00000000-0000-0000-0000-000000000001',
                'title': 'Look',
                'sourceContext': 'outfit',
                'snapshot': {
                  'items': ['Shirt'],
                },
                'createdAt': '2026-12-18T00:00:00Z',
              }),
              201,
            );
          } else if (request.url.path == '/v1/users/me') {
            profileAuth = request.headers['Authorization'];
            return http.Response(
              jsonEncode({
                'preferences': {'preferredOccasions': <String>[]},
              }),
              200,
            );
          }
          return http.Response('{"detail":"Unauthorized"}', 401);
        }),
      );

      await client.saveOutfitLook(
        request: const OutfitSaveRequest(
          title: 'Look',
          snapshot: {
            'items': ['Shirt'],
          },
        ),
        idempotencyKey: 'k-1',
      );
      await client.fetchPreferredOccasions();

      expect(saveAuth, 'Bearer protected-session-token');
      expect(profileAuth, 'Bearer protected-session-token');

      await AuthSession.clearSession();
      saveAuth = null;
      profileAuth = null;
      await client.saveOutfitLook(
        request: const OutfitSaveRequest(
          title: 'Look',
          snapshot: {
            'items': ['Shirt'],
          },
        ),
        idempotencyKey: 'k-2',
      );
      await client.fetchPreferredOccasions();
      if (AppConfig.isProduction) {
        expect(saveAuth, isNull);
        expect(profileAuth, isNull);
      } else {
        expect(saveAuth, 'Bearer dev');
        expect(profileAuth, 'Bearer dev');
      }
    },
  );
}
