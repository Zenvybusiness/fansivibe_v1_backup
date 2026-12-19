import 'dart:convert';

import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/data/models.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_routes.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  const sampleIntelligence = OutfitIntelligence(
    selectedItemIds: ['00000000-0000-0000-0000-000000000001'],
    outfitComposition: OutfitComposition(
      topIds: ['00000000-0000-0000-0000-000000000001'],
      bottomIds: [],
      outerwearIds: [],
      footwearIds: [],
      accessoryIds: [],
      styleScore: 85,
    ),
    occasion: 'office',
    stylingRationale: 'Tailored shirt for interview.',
    compatibilityRationale: '',
    confidence: 0.85,
    explanation: 'Owned shirt fits interview setting.',
    dataAvailability: 'full',
  );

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
    'AS05-A: Authenticated save sends Idempotency-Key, handles duplicate retry & network failure',
    () async {
      await AuthSession.saveSession('auth-user-jwt');
      final seenKeys = <String?>[];
      var failNext = false;

      final service = AssistantService(
        client: AssistantClient(
          client: MockClient((request) async {
            if (failNext) {
              throw Exception('network_down');
            }
            seenKeys.add(request.headers['Idempotency-Key']);
            expect(request.headers['Authorization'], 'Bearer auth-user-jwt');
            return http.Response(
              jsonEncode({
                'id': '00000000-0000-0000-0000-000000000099',
                'title': 'Office Outfit',
                'sourceContext': 'outfit',
                'snapshot': {'occasion': 'office'},
                'createdAt': '2026-12-18T00:00:00Z',
              }),
              201,
            );
          }),
        ),
      );
      addTearDown(service.dispose);

      // Duplicate submission with same key preserves Idempotency-Key
      final ok1 = await service.saveOutfit(
        sampleIntelligence,
        idempotencyKey: 'idem-key-1',
      );
      final ok2 = await service.saveOutfit(
        sampleIntelligence,
        idempotencyKey: 'idem-key-1',
      );
      expect(ok1, isTrue);
      expect(ok2, isTrue);
      expect(seenKeys, ['idem-key-1', 'idem-key-1']);

      // Failed network request returns false cleanly
      failNext = true;
      final failed = await service.saveOutfit(sampleIntelligence);
      expect(failed, isFalse);
    },
  );

  testWidgets(
    'AS05-A: Unavailable action destination shows honest message and does not navigate',
    (tester) async {
      expect(AssistantRoutes.routeFor('unsupported_dest'), isNull);

      final service = AssistantService(
        client: AssistantClient(
          client: MockClient((request) async {
            return http.Response(
              jsonEncode({
                'intent': 'outfit',
                'text': 'Here is a suggestion.',
                'cards': [
                  {
                    'kind': 'tip',
                    'title': 'Test Card',
                    'subtitle': 'Tap to test unavailable route',
                    'action': 'unsupported_dest',
                  },
                ],
                'clarifications': <dynamic>[],
              }),
              200,
              headers: {'content-type': 'application/json'},
            );
          }),
        ),
      );
      addTearDown(service.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: AssistantScreen(
            service: service,
            initialQuery: 'Suggest an interview outfit',
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Open'));
      await tester.pumpAndSettle();

      expect(
        find.text("That suggestion isn't available in this version"),
        findsOneWidget,
      );
    },
  );
}
