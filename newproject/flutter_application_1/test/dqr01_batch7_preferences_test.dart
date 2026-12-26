import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/discover/data/discover_client.dart';
import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

void main() {
  setUp(() async {
    TestWidgetsFlutterBinding.ensureInitialized();
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    SecureTokenStorage.resetForTest();
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  test('UserPersonalizationContextSummary parses neverRecommendAesthetics and overrides', () {
    final summary = UserPersonalizationContextSummary.fromJson({
      'isGuest': false,
      'userId': 'user-1',
      'neverRecommendAesthetics': ['punk'],
      'overrideDislikedAesthetics': ['streetwear'],
    });
    expect(summary.neverRecommendAesthetics, ['punk']);
    expect(summary.overrideDislikedAesthetics, ['streetwear']);
    expect(summary.toJson()['neverRecommendAesthetics'], ['punk']);
    expect(summary.toJson()['overrideDislikedAesthetics'], ['streetwear']);
  });

  test('DiscoverClient sends override_disliked_aesthetics only when explicitly supplied', () async {
    final captured = <Uri>[];
    final mock = MockClient((request) async {
      captured.add(request.url);
      return http.Response(
        jsonEncode({
          'items': [],
          'totalCount': 0,
          'page': 1,
          'pageSize': 20,
          'totalPages': 0,
          'hasNext': false,
          'hasPrev': false,
          'isPersonalized': false,
          'appliedContext': {'isGuest': true},
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });

    final client = DiscoverClient(baseUrl: 'https://api.test', client: mock);
    await client.getForYouRecommendations(
      isGuest: true,
      overrideDislikedAesthetics: ['streetwear'],
    );
    await client.getForYouRecommendations(isGuest: true);

    expect(
      captured[0].queryParametersAll['override_disliked_aesthetics'],
      ['streetwear'],
    );
    expect(
      captured[1].queryParametersAll.containsKey('override_disliked_aesthetics'),
      isFalse,
    );
  });
}
