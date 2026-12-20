import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';

void main() {
  test(
    'mandatory anchors and advisory preferences are separate on the wire',
    () async {
      late Map<String, dynamic> payload;
      final client = OutfitBuilderClient(
        client: MockClient((request) async {
          payload = jsonDecode(request.body) as Map<String, dynamic>;
          return http.Response('', 204);
        }),
      );
      final result = await client.composeOutfits(
        requiredItemIds: ['anchor'],
        preferredItemIds: ['preference'],
        occasion: 'work',
        weatherContext: 'cold',
      );
      expect(result.noneAvailable, isTrue);
      expect(payload['requiredItemIds'], ['anchor']);
      expect(payload['preferredItemIds'], ['preference']);
      expect(payload['occasion'], 'work');
      expect(payload['weatherContext'], 'cold');
    },
  );

  test('regeneration retains the required anchor and context', () {
    final request = OutfitGenerateRequest.fromJson({
      'occasion': 'work',
      'mood': 'calm',
      'fit': 'regular',
      'colorPalette': 'cool',
      'requiredItemIds': ['anchor'],
      'query': 'office',
      'weatherContext': 'cold',
    });
    expect(request.toJson()['requiredItemIds'], ['anchor']);
    expect(request.toJson()['weatherContext'], 'cold');
    expect(request.toJson()['query'], 'office');
  });
}
