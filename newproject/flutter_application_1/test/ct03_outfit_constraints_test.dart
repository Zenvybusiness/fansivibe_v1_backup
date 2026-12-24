import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_generation_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('CT03 outfit constraints', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      LocalStorage.init(prefs: prefs);
      await AuthSession.saveSession('test-token');
    });

    tearDown(() {
      AuthSession.clearSession();
      LocalStorage.resetForTest();
    });

    test('forwards occasionRequirement and parses mandatory empty reason', () async {
      final client = OutfitBuilderClient(
        client: MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['occasion'], 'travel');
          expect(body['occasionRequirement'], 'mandatory');
          return http.Response(
            '',
            204,
            headers: {
              'x-outfit-empty-reason':
                  OutfitEmptyReason.mandatoryOccasionUnsatisfied,
            },
          );
        }),
      );

      final result = await client.generateOutfit(
        occasion: 'travel',
        mood: 'confident',
        fit: 'regular',
        colorPalette: 'monochrome',
        occasionRequirement: 'mandatory',
      );

      expect(result.noneAvailable, isTrue);
      expect(
        result.emptyReason,
        OutfitEmptyReason.mandatoryOccasionUnsatisfied,
      );
      expect(
        OutfitGenerationScreen.emptyMessageFor(result.emptyReason),
        contains('required occasion constraint'),
      );
    });
  });
}
