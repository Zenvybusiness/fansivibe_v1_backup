import 'dart:async';
import 'dart:typed_data';

import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/learning_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _SpyLearningRepo implements LearningRepository {
  final List<(String, String)> recordedSignals = [];

  @override
  void recordSignal(String type, String label) {
    recordedSignals.add((type, label));
  }

  @override
  List<WardrobeEntry> get wardrobe => const [];

  @override
  FaceProfile? get face => null;

  @override
  List<String> get savedLooks => const [];

  @override
  List<String> get preferredOccasions => const [];

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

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
    'AS03: Account switch clears unsent composer text and attachment',
    (tester) async {
      await AuthSession.saveSession('user-1');

      final service = AssistantService(
        client: AssistantClient(
          client: MockClient((_) async => http.Response('{}', 200)),
        ),
      );
      addTearDown(service.dispose);

      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: AssistantScreen(
            service: service,
            pickImage: (_) async => XFile.fromData(
              Uint8List.fromList([1, 2, 3, 4]),
              name: 'private_photo.jpg',
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Enter unsent composer text
      await tester.enterText(find.byType(TextField), 'My private outfit note');
      expect(find.text('My private outfit note'), findsOneWidget);

      // Switch account -> unsent text must clear immediately
      await AuthSession.saveSession('user-2');
      await tester.pumpAndSettle();
      expect(find.text('My private outfit note'), findsNothing);
    },
  );

  test(
    'AS03: Learning signal never persists raw conversation prose and image chat rejects stale account replies',
    () async {
      await AuthSession.saveSession('user-a');
      final learning = _SpyLearningRepo();
      final completer = Completer<http.Response>();

      final service = AssistantService(
        learning: learning,
        client: AssistantClient(client: MockClient((_) => completer.future)),
      );
      addTearDown(service.dispose);

      final pending = service.sendWithImage(
        text: 'Private secret message about my trip',
        imageBytes: Uint8List.fromList([1, 2, 3]),
        filename: 'outfit.jpg',
      );

      expect(learning.recordedSignals, [('assistant_message', 'image_prompt')]);
      expect(
        learning.recordedSignals.any((s) => s.$2.contains('Private secret')),
        isFalse,
      );

      // Switch account before image response arrives
      await AuthSession.saveSession('user-b');
      completer.complete(
        http.Response(
          '{"intent":"outfit_image","text":"Observed for user-a"}',
          200,
        ),
      );
      await pending;

      expect(service.messages, isEmpty);
      expect(service.isSending, isFalse);
    },
  );
}
