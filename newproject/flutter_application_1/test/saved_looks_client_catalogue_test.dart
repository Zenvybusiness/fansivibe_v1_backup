import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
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

  test('saveVisualCatalogueItem sends lookId for catalogue: refs', () async {
    await AuthSession.saveSession('test-jwt');
    Map<String, dynamic>? capturedBody;
    String? capturedIdempotencyKey;

    final mockClient = MockClient((http.Request req) async {
      capturedIdempotencyKey = req.headers['Idempotency-Key'];
      capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
      return http.Response(
        jsonEncode(<String, dynamic>{
          'id': '00000000-0000-0000-0000-000000000001',
          'title': 'Navy Blazer',
          'sourceContext': 'outfit',
          'snapshot': <String, dynamic>{'look_id': 'catalogue:TEST-01'},
          'createdAt': '2026-12-30T00:00:00Z',
        }),
        201,
      );
    });

    final client = SavedLooksClient(client: mockClient);
    final saved = await client.saveVisualCatalogueItem(
      assetId: 'catalogue:TEST-01',
      title: 'Navy Blazer',
      sourceContext: 'outfit',
      snapshot: <String, dynamic>{'collection_code': 'TEST-01'},
      idempotencyKey: 'catalogue-save-TEST-01',
    );

    expect(saved, isNotNull);
    expect(capturedIdempotencyKey, 'catalogue-save-TEST-01');
    expect(capturedBody?['lookId'], 'catalogue:TEST-01');
  });

  test('saveVisualCatalogueItem omits lookId for legacy visual assets', () async {
    await AuthSession.saveSession('test-jwt');
    Map<String, dynamic>? capturedBody;

    final mockClient = MockClient((http.Request req) async {
      capturedBody = jsonDecode(req.body) as Map<String, dynamic>;
      return http.Response(
        jsonEncode(<String, dynamic>{
          'id': '00000000-0000-0000-0000-000000000002',
          'title': 'Legacy Hair Ref',
          'sourceContext': 'hairstyle',
          'snapshot': <String, dynamic>{'asset_id': 'legacy-asset-uuid'},
          'createdAt': '2026-12-30T00:00:00Z',
        }),
        201,
      );
    });

    final client = SavedLooksClient(client: mockClient);
    await client.saveVisualCatalogueItem(
      assetId: 'legacy-asset-uuid',
      title: 'Legacy Hair Ref',
      sourceContext: 'hairstyle',
      snapshot: <String, dynamic>{'asset_id': 'legacy-asset-uuid'},
      idempotencyKey: 'visual-save-legacy-asset-uuid',
    );

    expect(capturedBody?.containsKey('lookId'), isFalse);
  });
}
