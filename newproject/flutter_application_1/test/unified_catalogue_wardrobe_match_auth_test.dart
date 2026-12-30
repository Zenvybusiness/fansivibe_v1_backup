import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/discover/data/unified_catalogue_client.dart';
import 'package:fansivibe/features/discover/presentation/catalogue/unified_catalogue_detail_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    SecureTokenStorage.resetForTest();
    AuthSession.resetForTest();
  });

  tearDown(() async {
    AuthSession.resetForTest();
    SecureTokenStorage.resetForTest();
    LocalStorage.resetForTest();
  });

  test('getWardrobeMatch returns null without HTTP call when signed out', () async {
    var calls = 0;
    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request _) async {
        calls++;
        return http.Response('{}', 200);
      }),
    );

    final result = await client.getWardrobeMatch('CAT-001');

    expect(result, isNull);
    expect(calls, 0);
  });

  test('getWardrobeMatch returns JSON and sends bearer token on 200', () async {
    await AuthSession.saveSession('token-a');
    String? authHeader;
    Uri? requestedUri;

    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request req) async {
        authHeader = req.headers['Authorization'];
        requestedUri = req.url;
        return http.Response(
          jsonEncode(<String, dynamic>{'match_count': 2, 'items': <dynamic>[]}),
          200,
        );
      }),
    );

    final result = await client.getWardrobeMatch('CAT-001');

    expect(authHeader, 'Bearer token-a');
    expect(requestedUri?.path, '/v1/catalogue/CAT-001/wardrobe-match');
    expect(result, <String, dynamic>{'match_count': 2, 'items': <dynamic>[]});
    expect(AuthSession.isAuthenticated, isTrue);
  });

  test('getWardrobeMatch discards stale 200 response after account switch', () async {
    await AuthSession.saveSession('token-a');
    final requestStarted = Completer<void>();
    final releaseResponse = Completer<void>();

    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request _) async {
        requestStarted.complete();
        await releaseResponse.future;
        return http.Response(
          jsonEncode(<String, dynamic>{'owner': 'user-a', 'match_count': 5}),
          200,
        );
      }),
    );

    final pending = client.getWardrobeMatch('CAT-001');
    await requestStarted.future;

    await AuthSession.saveSession('token-b');
    releaseResponse.complete();

    final result = await pending;
    expect(result, isNull);
    expect(AuthSession.token, 'token-b');
    expect(AuthSession.isAuthenticated, isTrue);
  });

  test('getWardrobeMatch ignores stale 401 after account switch', () async {
    await AuthSession.saveSession('token-a');
    var expiredCalls = 0;
    AuthSession.onSessionExpired = () => expiredCalls++;

    final requestStarted = Completer<void>();
    final releaseResponse = Completer<void>();

    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request _) async {
        requestStarted.complete();
        await releaseResponse.future;
        return http.Response('{"detail":"expired"}', 401);
      }),
    );

    final pending = client.getWardrobeMatch('CAT-001');
    await requestStarted.future;

    await AuthSession.saveSession('token-b');
    releaseResponse.complete();

    final result = await pending;
    expect(result, isNull);
    expect(expiredCalls, 0);
    expect(AuthSession.token, 'token-b');
    expect(AuthSession.isAuthenticated, isTrue);
    expect(AuthSession.sessionExpired, isFalse);
  });

  test('getWardrobeMatch discards response after explicit clearSession', () async {
    await AuthSession.saveSession('token-a');
    final requestStarted = Completer<void>();
    final releaseResponse = Completer<void>();

    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request _) async {
        requestStarted.complete();
        await releaseResponse.future;
        return http.Response('{"match_count": 1}', 200);
      }),
    );

    final pending = client.getWardrobeMatch('CAT-001');
    await requestStarted.future;

    await AuthSession.clearSession();
    releaseResponse.complete();

    expect(await pending, isNull);
    expect(AuthSession.isAuthenticated, isFalse);
  });

  test('getWardrobeMatch expires active session on HTTP 401', () async {
    await AuthSession.saveSession('token-a');
    final epochBefore = AuthSession.authVersion.value;
    var expiredCalls = 0;
    AuthSession.onSessionExpired = () => expiredCalls++;

    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request _) async {
        return http.Response('{"detail":"unauthorized"}', 401);
      }),
    );

    final result = await client.getWardrobeMatch('CAT-001');

    expect(result, isNull);
    expect(expiredCalls, 1);
    expect(AuthSession.isAuthenticated, isFalse);
    expect(AuthSession.sessionExpired, isTrue);
    expect(AuthSession.authVersion.value, greaterThan(epochBefore));
  });

  test('getWardrobeMatch returns null on 500 without expiring session', () async {
    await AuthSession.saveSession('token-a');
    var expiredCalls = 0;
    AuthSession.onSessionExpired = () => expiredCalls++;

    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request _) async {
        return http.Response('{"detail":"boom"}', 500);
      }),
    );

    final result = await client.getWardrobeMatch('CAT-001');

    expect(result, isNull);
    expect(expiredCalls, 0);
    expect(AuthSession.isAuthenticated, isTrue);
    expect(AuthSession.sessionExpired, isFalse);
  });

  testWidgets(
      'UnifiedCatalogueDetailScreen loads and clears Family C wardrobe match across auth changes',
      (WidgetTester tester) async {
    await AuthSession.saveSession('token-a');
    final entry = UnifiedCatalogueEntry.fromJson(<String, dynamic>{
      'id': 'look-1',
      'collection_code': 'LOOK-001',
      'content_family': 'C',
      'primary_category': 'Complete outfits',
      'primary_subcategory': 'Office looks',
      'title': 'Smart Casual Navy Look',
      'short_description': 'Navy shirt with beige chinos.',
    });
    final client = UnifiedCatalogueClient(
      baseUrl: 'https://example.test',
      httpClient: MockClient((http.Request req) async {
        expect(req.url.path, '/v1/catalogue/LOOK-001/wardrobe-match');
        return http.Response(
          jsonEncode(<String, dynamic>{
            'look_collection_code': 'LOOK-001',
            'owned_count': 1,
            'missing_count': 1,
            'slots': <Map<String, dynamic>>[
              <String, dynamic>{
                'slot_name': 'top',
                'is_required': true,
                'status': 'owned',
                'matched_wardrobe_item': <String, dynamic>{
                  'id': 'w1',
                  'name': 'Navy Oxford Shirt',
                },
              },
              <String, dynamic>{
                'slot_name': 'bottom',
                'is_required': true,
                'status': 'missing',
                'matched_wardrobe_item': null,
              },
            ],
          }),
          200,
        );
      }),
    );

    await tester.pumpWidget(
      MaterialApp(
        home: UnifiedCatalogueDetailScreen(entry: entry, client: client),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Wardrobe Match (1 owned · 1 missing)'), findsOneWidget);
    expect(find.text('• top: Navy Oxford Shirt'), findsOneWidget);
    expect(find.text('• bottom: Not in wardrobe'), findsOneWidget);

    await AuthSession.clearSession();
    await tester.pumpAndSettle();

    expect(find.textContaining('Wardrobe Match'), findsNothing);
  });
}
