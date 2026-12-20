import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/learning/data/local_store.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/wardrobe/data/garment_client.dart';
import 'package:fansivibe/features/wardrobe/data/garment_models.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _ControlledStore extends LocalStore {
  UserModel? saved;
  bool fail = false;
  bool failNext = false;
  Completer<void>? entered;
  Completer<void>? release;
  @override
  Future<UserModel?> load() async => saved;
  @override
  Future<void> save(UserModel model) async {
    saved = model;
  }

  @override
  Future<void> saveRequired(UserModel model) async {
    final shouldFail = fail || failNext;
    failNext = false;
    final signal = entered;
    final gate = release;
    entered = null;
    release = null;
    signal?.complete();
    if (gate != null) await gate.future;
    if (shouldFail) throw StateError('Storage unavailable');
    saved = model;
  }
}

class _PendingWearRepository implements WardrobeRepository {
  final response = Completer<WearEventLogResponse?>();
  int calls = 0;
  @override
  Future<WearEventLogResponse?> logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) {
    calls++;
    return response.future;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('test-session-a');
  });
  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });
  final operations = <String, Future<Object?> Function(WardrobeClient)>{
    'create': (c) => c.createItem(name: 'Tee', category: 'tops', color: 'blue'),
    'update': (c) => c.updateItem(itemId: 'item', name: 'Tee'),
    'delete': (c) => c.deleteItem(itemId: 'item'),
    'wear': (c) => c.logWear(itemIds: ['item'], idempotencyKey: 'wear-key'),
    'ensemble': (c) =>
        c.logEnsembleWear(itemIds: ['item'], idempotencyKey: 'wear-key'),
  };
  for (final operation in operations.entries) {
    test('stale ${operation.key} 401 cannot expire the next session', () async {
      final sent = Completer<void>();
      final reply = Completer<http.Response>();
      final client = WardrobeClient(
        client: MockClient((request) {
          expect(request.headers['authorization'], 'Bearer test-session-a');
          sent.complete();
          return reply.future;
        }),
      );
      final pending = operation.value(client);
      await sent.future;
      await AuthSession.saveSession('test-session-b');
      reply.complete(http.Response('', 401));
      expect(await pending, isNull);
      expect(AuthSession.token, 'test-session-b');
      client.dispose();
    });
  }
  test('same account after logout has a distinct generation', () async {
    final sent = Completer<void>();
    final reply = Completer<http.Response>();
    final client = WardrobeClient(
      client: MockClient((_) {
        sent.complete();
        return reply.future;
      }),
    );
    final pending = client.deleteItem(itemId: 'item');
    await sent.future;
    await AuthSession.clearSession();
    await AuthSession.saveSession('test-session-a');
    reply.complete(http.Response('', 204));
    expect(await pending, isNull);
    client.dispose();
  });
  test('obsolete poll stops before issuing another request', () async {
    final sent = Completer<void>();
    final reply = Completer<http.Response>();
    var calls = 0;
    final client = GarmentClient(
      client: MockClient((_) {
        calls++;
        sent.complete();
        return reply.future;
      }),
    );
    final pending = client.pollGarmentRun(runId: 'run');
    await sent.future;
    await AuthSession.saveSession('test-session-b');
    reply.complete(http.Response('{"status":"processing"}', 200));
    expect(await pending, isNull);
    expect(calls, 1);
    client.dispose();
  });
  test('obsolete crop and extraction save responses are suppressed', () async {
    final replies = <Completer<http.Response>>[];
    final client = GarmentClient(
      client: MockClient((_) {
        final reply = Completer<http.Response>();
        replies.add(reply);
        return reply.future;
      }),
    );
    final crop = client.fetchCandidateCropBytes(runId: 'run', candidateId: 'c');
    final save = client.saveExtractedGarments(
      runId: 'run',
      candidates: const [
        GarmentCandidate(id: 'c', category: 'tops', color: 'Black'),
      ],
    );
    await Future<void>.delayed(Duration.zero);
    expect(replies, hasLength(2));
    await AuthSession.saveSession('test-session-b');
    for (final reply in replies) {
      reply.complete(http.Response('', 401));
    }
    expect(await crop, isNull);
    expect(await save, isNull);
    expect(AuthSession.token, 'test-session-b');
    client.dispose();
  });
  test('media transport suppresses stale unauthorized responses', () async {
    final sent = Completer<void>();
    final reply = Completer<http.Response>();
    final client = WardrobeSessionHttpClient(
      MockClient((_) {
        sent.complete();
        return reply.future;
      }),
    );
    final pending = client.post(Uri.parse('https://example.invalid/upload'));
    await sent.future;
    await AuthSession.saveSession('test-session-b');
    reply.complete(http.Response('', 401));
    expect((await pending).statusCode, 499);
    expect(AuthSession.token, 'test-session-b');
    client.close();
  });
  test('guest writes serialize and failures preserve previous data', () async {
    await AuthSession.clearSession();
    final store = _ControlledStore();
    final service = LearningService.forTest(store: store);
    final repo = LocalWardrobeRepository(service: service);
    final entered = store.entered = Completer<void>();
    final release = store.release = Completer<void>();
    final first = repo.createItem(name: 'A', category: 'tops', color: 'blue');
    await entered.future;
    final second = repo.createItem(name: 'B', category: 'tops', color: 'red');
    expect(service.wardrobe, isEmpty);
    release.complete();
    final a = (await first)!;
    final b = (await second)!;
    expect(store.saved!.wardrobe, hasLength(2));
    store.fail = true;
    await expectLater(
      repo.updateItem(itemId: a.id, name: 'Changed'),
      throwsStateError,
    );
    await expectLater(repo.deleteItem(itemId: b.id), throwsStateError);
    await expectLater(
      repo.createItem(name: 'C', category: 'tops', color: 'red'),
      throwsStateError,
    );
    expect((await repo.getItem(itemId: a.id))!.name, 'A');
    expect(service.wardrobe, hasLength(2));
    expect(store.saved!.wardrobe, hasLength(2));
    store.fail = false;
    expect(await repo.deleteItem(itemId: b.id), isTrue);
    expect(store.saved!.wardrobe, hasLength(1));
    service.dispose();
  });
  test('a failed queued write does not block the next mutation', () async {
    await AuthSession.clearSession();
    final store = _ControlledStore()..failNext = true;
    final service = LearningService.forTest(store: store);
    final repo = LocalWardrobeRepository(service: service);
    final entered = store.entered = Completer<void>();
    final release = store.release = Completer<void>();
    final first = repo.createItem(
      name: 'Failed',
      category: 'tops',
      color: 'blue',
    );
    final failure = expectLater(first, throwsStateError);
    await entered.future;
    final second = repo.createItem(
      name: 'Saved',
      category: 'tops',
      color: 'red',
    );
    release.complete();
    await failure;
    expect((await second)!.name, 'Saved');
    expect(service.wardrobe.map((item) => item.name), ['Saved']);
    expect(store.saved!.wardrobe.map((item) => item.name), ['Saved']);
    service.dispose();
  });
  testWidgets('wear confirmation clears old account state without success', (
    tester,
  ) async {
    final repo = _PendingWearRepository();
    var notified = false;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: EnsembleWearConfirmationSheet(
            outfitTitle: 'Test outfit',
            garments: const [
              EnsembleWearGarment(
                id: '11111111-1111-4111-8111-111111111111',
                name: 'Private garment',
                category: 'tops',
              ),
            ],
            wardrobeRepository: repo,
            onWearLogged: (_) => notified = true,
          ),
        ),
      ),
    );
    await tester.tap(find.text('Confirm Wear (1)'));
    await tester.pump();
    expect(repo.calls, 1);
    await tester.runAsync(() => AuthSession.saveSession('test-session-b'));
    repo.response.complete(null);
    await tester.pump();
    expect(notified, isFalse);
    expect(find.text('Private garment'), findsNothing);
    expect(find.textContaining('Account changed'), findsOneWidget);
  });
}
