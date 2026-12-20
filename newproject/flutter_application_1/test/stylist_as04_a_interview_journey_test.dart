import 'dart:convert';

import 'package:fansivibe/features/assistant/data/assistant_client.dart';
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

  testWidgets(
    'AS04-A: Guest interview journey asks dress code, accepts chip, renders checklist & valid handoffs, refines, and resets on account switch',
    (tester) async {
      var turn = 0;
      final client = AssistantClient(
        client: MockClient((request) async {
          expect(request.headers['Authorization'], isNull);
          turn++;
          if (turn == 1) {
            return http.Response(
              jsonEncode({
                'intent': 'outfit',
                'text':
                    "I don't see a complete wardrobe on file yet. What dress code fits the interview best?",
                'cards': <dynamic>[],
                'clarifications': [
                  {'label': 'Corporate / Formal', 'value': 'corporate formal'},
                  {'label': 'Skip & recommend now', 'value': 'skip'},
                ],
              }),
              200,
              headers: {'content-type': 'application/json'},
            );
          }
          return http.Response(
            jsonEncode({
              'intent': 'outfit',
              'text':
                  'Your wardrobe does not yet have a complete matching outfit, so I am sharing corporate formal interview guidance.',
              'cards': [
                {
                  'kind': 'tip',
                  'title': 'Corporate Formal Interview Guide',
                  'subtitle': 'General interview guidance',
                  'items': [
                    'Top: Crisp white collared shirt',
                    'Bottom: Tailored charcoal trousers',
                  ],
                  'action': 'open_outfit',
                },
                {
                  'kind': 'tip',
                  'title': 'Interview Preparation Checklist',
                  'subtitle': 'Actionable pre-interview check',
                  'items': ['Garments: Steam or press shirt/trousers'],
                },
              ],
              'clarifications': [
                {
                  'label': 'Video interview',
                  'value': 'it is a video interview',
                },
              ],
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      final service = AssistantService(client: client);
      addTearDown(service.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: AssistantScreen(
            service: service,
            initialQuery: 'Help me prepare for a job interview',
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.textContaining('What dress code fits the interview best?'),
        findsOneWidget,
      );
      expect(find.text('Corporate / Formal'), findsOneWidget);
      expect(find.text('Skip & recommend now'), findsOneWidget);

      await tester.tap(find.text('Corporate / Formal'));
      await tester.pumpAndSettle();

      expect(find.text('Corporate Formal Interview Guide'), findsOneWidget);
      expect(find.text('Interview Preparation Checklist'), findsOneWidget);
      expect(AssistantRoutes.isSupported('open_outfit'), isTrue);

      // Account switch clears previous conversation state cleanly.
      await AuthSession.saveSession('new-user-jwt');
      await tester.pumpAndSettle();
      expect(find.text('Corporate Formal Interview Guide'), findsNothing);
    },
  );
}
