import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/data/models.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/grooming/data/grooming_client.dart';
import 'package:fansivibe/features/grooming/data/grooming_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_service.dart';
import 'package:fansivibe/features/learning/data/local_store.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/learning/learning_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

/// STEP B-A — card-feedback tests (#17 / UC-23).
///
/// Client: exact path/method/auth/body, optional-field serialization,
/// 204-only success, never-throws failure. Service: backend-first with no
/// double counting, local fallback only on failure, existing behavior
/// intact. No network, no backend: `MockClient` + fakes only.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('AssistantClient.submitCardFeedback', () {
    test('posts opened body to /v1/assistant/feedback with auth', () async {
      final client = AssistantClient(
        client: MockClient((request) async {
          expect(request.method, 'POST');
          expect(request.url.path, '/v1/assistant/feedback');
          expect(request.headers['Authorization'], 'Bearer dev');
          expect(
            request.headers['Content-Type'],
            'application/json; charset=UTF-8',
          );
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['interactionType'], 'opened');
          expect(body['cardTitle'], 'Textured Quiff');
          expect(body.containsKey('cardId'), isFalse);
          return http.Response('', 204);
        }),
      );

      expect(
        await client.submitCardFeedback(
          cardTitle: 'Textured Quiff',
          interactionType: 'opened',
        ),
        isTrue,
      );
    });

    test('posts navigated body with card reference', () async {
      final client = AssistantClient(
        client: MockClient((request) async {
          expect(request.url.path, '/v1/assistant/feedback');
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['interactionType'], 'navigated');
          expect(body['cardTitle'], 'stylist');
          return http.Response('', 204);
        }),
      );

      expect(
        await client.submitCardFeedback(
          cardTitle: 'stylist',
          interactionType: 'navigated',
        ),
        isTrue,
      );
    });

    test('serializes both optional fields when present', () async {
      final client = AssistantClient(
        client: MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['cardId'], 'look_suggestion_04');
          expect(body['cardTitle'], 'Textured Quiff');
          expect(body['interactionType'], 'opened');
          return http.Response('', 204);
        }),
      );

      expect(
        await client.submitCardFeedback(
          cardId: 'look_suggestion_04',
          cardTitle: 'Textured Quiff',
          interactionType: 'opened',
        ),
        isTrue,
      );
    });

    test('omits absent optional fields', () async {
      final client = AssistantClient(
        client: MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body.keys, ['interactionType']);
          return http.Response('', 204);
        }),
      );

      expect(
        await client.submitCardFeedback(interactionType: 'opened'),
        isTrue,
      );
    });

    test('non-204 is failure without throwing', () async {
      final client = AssistantClient(
        client: MockClient(
          (request) async => http.Response('{"error":{}}', 422),
        ),
      );

      expect(
        await client.submitCardFeedback(interactionType: 'bogus'),
        isFalse,
      );
    });

    test('network failure is failure without throwing', () async {
      final client = AssistantClient(
        client: MockClient(
          (request) async => throw http.ClientException('connection refused'),
        ),
      );

      expect(
        await client.submitCardFeedback(interactionType: 'opened'),
        isFalse,
      );
    });
  });

  group('AssistantService card interaction reporting', () {
    for (final logout in [false, true]) {
      testWidgets(
        logout
            ? 'late card response cannot record a signal after logout'
            : 'late 401 cannot expire the new owner or record a signal',
        (tester) async {
          SharedPreferences.setMockInitialValues({});
          LocalStorage.init(prefs: await SharedPreferences.getInstance());
          AuthSession.resetForTest();
          addTearDown(() async {
            await AuthSession.clearSession();
            AuthSession.resetForTest();
          });
          await AuthSession.saveSession('first-owner');
          final response = Completer<http.Response>();
          String? requestToken;
          final learning = _RecordingLearningRepository();
          final service = AssistantService(
            client: AssistantClient(
              client: MockClient((request) {
                requestToken = request.headers['Authorization'];
                return response.future;
              }),
            ),
            learning: learning,
          );
          addTearDown(service.dispose);
          service.onNavigated(
            const NavigationRequest(route: 'stylist', label: 'Stylist'),
          );
          await tester.pump();
          expect(requestToken, 'Bearer first-owner');
          if (logout) {
            await AuthSession.clearSession();
          } else {
            await AuthSession.saveSession('second-owner');
          }
          response.complete(http.Response('', 401));
          await tester.pump();
          expect(AuthSession.token, logout ? isNull : 'second-owner');
          expect(learning.recorded, isEmpty);
        },
      );
    }

    test('guest signals on disk do not hydrate into the first owner', () async {
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      AuthSession.resetForTest();
      final learning = LearningService.instance..resetForTest();
      addTearDown(() async {
        await AuthSession.clearSession();
        AuthSession.resetForTest();
        learning.resetForTest();
      });
      final store = LocalStore();
      await store.save(
        UserModel(
          wardrobe: const [
            WardrobeEntry(
              id: 'local-e7a',
              name: 'Jacket',
              category: 'outerwear',
              color: 'Navy',
            ),
          ],
          signals: [
            LearningSignal(type: 'assistant_navigation', label: 'guest'),
          ],
        ),
      );
      await AuthSession.saveSession('first-owner');
      await learning.load();
      expect(learning.wardrobe.single.id, 'local-e7a');
      expect(learning.signals, isEmpty);
      expect((await store.load())?.signals, isEmpty);

      learning.recordSignal('assistant_navigation', 'owner');
      await AuthSession.clearSession();
      expect(learning.signals, isEmpty);
      expect((await store.load())?.signals, isEmpty);
    });

    test(
      'grooming save acknowledgment stays with the originating owner',
      () async {
        SharedPreferences.setMockInitialValues({});
        LocalStorage.init(prefs: await SharedPreferences.getInstance());
        AuthSession.resetForTest();
        addTearDown(() async {
          await AuthSession.clearSession();
          AuthSession.resetForTest();
        });
        await AuthSession.saveSession('first-owner');
        final started = Completer<String?>();
        final response = Completer<http.Response>();
        final learning = _RecordingLearningRepository();
        final service = GroomingService(
          client: GroomingClient(
            client: MockClient((request) {
              started.complete(request.headers['Authorization']);
              return response.future;
            }),
          ),
          learning: learning,
        );
        addTearDown(service.dispose);
        final pending = service.saveGroomingLook(
          recommendation: GroomingRecommendation.fromBackend({
            'id': 'grooming-look',
            'name': 'Grooming look',
          }),
          title: 'Saved grooming look',
        );
        expect(await started.future, 'Bearer first-owner');
        await AuthSession.saveSession('second-owner');
        response.complete(http.Response('', 201));
        expect(await pending, isFalse);
        expect(learning.recorded, isEmpty);
      },
    );

    test('backend success records no local signal (no double count)', () async {
      final learning = _RecordingLearningRepository();
      final service = AssistantService(
        client: AssistantClient(
          client: MockClient((request) async => http.Response('', 204)),
        ),
        learning: learning,
      );
      addTearDown(service.dispose);

      service.onCardOpened(
        const SuggestionCard(
          kind: 'tip',
          title: 'Textured Quiff',
          subtitle: 'Volume on top',
        ),
      );
      await Future<void>.delayed(Duration.zero);

      expect(learning.recorded, isEmpty);
    });

    test('backend failure falls back to one local signal', () async {
      final learning = _RecordingLearningRepository();
      final service = AssistantService(
        client: AssistantClient(
          client: MockClient((request) async => http.Response('oops', 500)),
        ),
        learning: learning,
      );
      addTearDown(service.dispose);

      service.onNavigated(
        const NavigationRequest(route: 'stylist', label: 'Stylist'),
      );
      await Future<void>.delayed(Duration.zero);

      expect(learning.recorded, <(String, String)>[
        ('assistant_navigation', 'stylist'),
      ]);
    });

    test('offline exception falls back without throwing', () async {
      final learning = _RecordingLearningRepository();
      final service = AssistantService(
        client: AssistantClient(
          client: MockClient(
            (request) async => throw http.ClientException('connection refused'),
          ),
        ),
        learning: learning,
      );
      addTearDown(service.dispose);

      service.onCardOpened(
        const SuggestionCard(
          kind: 'tip',
          title: 'Textured Quiff',
          subtitle: 'Volume on top',
        ),
      );
      await Future<void>.delayed(Duration.zero);

      expect(learning.recorded, <(String, String)>[
        ('suggestion_opened', 'Textured Quiff'),
      ]);
    });

    test('existing message-signal behavior is intact', () async {
      final learning = _RecordingLearningRepository();
      final service = AssistantService(
        client: AssistantClient(
          client: MockClient(
            (request) async => http.Response(
              jsonEncode({
                'intent': 'greeting',
                'text': 'Hi',
                'cards': <Map<String, dynamic>>[],
                'clarifications': <Map<String, dynamic>>[],
              }),
              200,
            ),
          ),
        ),
        learning: learning,
      );
      addTearDown(service.dispose);

      await service.send('hello');
      expect(
        learning.recorded.any((entry) => entry.$1 == 'assistant_message'),
        isTrue,
      );
    });
  });
}

class _RecordingLearningRepository implements LearningRepository {
  final List<(String, String)> recorded = [];

  @override
  List<WardrobeEntry> get wardrobe => const [];

  @override
  FaceProfile? get face => null;

  @override
  String? get styleType => null;

  @override
  List<String> get savedLooks => const [];

  @override
  List<String> get preferredOccasions => const [];

  @override
  List<LearningSignal> get signals => const [];

  @override
  int get styleScore => 0;

  @override
  Future<void> load() async {}

  @override
  void addItem(WardrobeEntry item) {}

  @override
  void setFace(FaceProfile face) {}

  @override
  void setStyleType(String value) {}

  @override
  void addSavedLook(String title) {}

  @override
  void addPreferredOccasion(String occasion) {}

  @override
  void recordSignal(String type, String label) {
    recorded.add((type, label));
  }

  @override
  void updateItem(String itemId, WardrobeEntry item) {}
}
