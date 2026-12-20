import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/media/data/media_client.dart';
import 'package:fansivibe/features/wardrobe/data/garment_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_item_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_extraction_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const _id = '11111111-1111-4111-8111-111111111111';
const _item = WardrobeItemData(
  id: _id,
  name: 'Private tee',
  fit: 'regular',
  category: 'tops',
  color: 'Black',
);
final _png = base64Decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/aXcAAAAASUVORK5CYII=',
);

class _PendingRepository implements WardrobeRepository {
  final itemResult = Completer<WardrobeItemData?>();
  final deleteResult = Completer<bool?>();
  final wearResult = Completer<WearEventLogResponse?>();
  final calls = <String>[];

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async =>
      AuthSession.token == 'race-a' ? _item : null;

  @override
  Future<WardrobeItemData?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
  }) {
    calls.add('create:${AuthSession.token ?? 'guest'}');
    return itemResult.future;
  }

  @override
  Future<WardrobeItemData?> updateItem({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool? isFavorite,
    String? fit,
    double? fitConfidence,
  }) {
    calls.add('update:${AuthSession.token ?? 'guest'}');
    return itemResult.future;
  }

  @override
  Future<bool?> deleteItem({required String itemId}) {
    calls.add('delete:${AuthSession.token ?? 'guest'}');
    return deleteResult.future;
  }

  @override
  Future<WearEventLogResponse?> logWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) {
    calls.add('wear:${AuthSession.token ?? 'guest'}');
    return wearResult.future;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _PendingUpload extends MediaClient {
  final entered = Completer<void>();
  final result = Completer<bool>();
  int completions = 0;

  @override
  Future<UploadAuthorizationResponse?> authorizeUpload({
    required int clientSizeBytes,
    required String clientSha256,
    required String idempotencyKey,
    String mimeType = 'image/webp',
    int? clientDeclaredWidth,
    int? clientDeclaredHeight,
  }) async => UploadAuthorizationResponse(
    uploadId: 'upload',
    stagingKey: 'staging',
    presignedPutUrl: 'https://example.invalid/upload',
    expiresAt: DateTime(2030),
  );

  @override
  Future<bool> uploadBytesDirect({
    required String presignedPutUrl,
    required Uint8List bytes,
    String contentType = 'image/webp',
  }) {
    entered.complete();
    return result.future;
  }

  @override
  Future<PublishedMediaRefResponse?> completeUpload({
    required String uploadId,
  }) async {
    completions++;
    return null;
  }
}

class _NoUpload extends MediaClient {
  @override
  Future<UploadAuthorizationResponse?> authorizeUpload({
    required int clientSizeBytes,
    required String clientSha256,
    required String idempotencyKey,
    String mimeType = 'image/webp',
    int? clientDeclaredWidth,
    int? clientDeclaredHeight,
  }) async => null;
}

Future<void> _switch(WidgetTester tester) async {
  await tester.runAsync(() => AuthSession.saveSession('race-b'));
  await tester.pump();
}

Future<void> _frames(WidgetTester tester) async {
  for (var i = 0; i < 12; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('race-a');
  });
  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  for (final sameAccount in [true, false]) {
    testWidgets(
      sameAccount
          ? 'create completion after same-account login is ignored'
          : 'create completion after account switch is ignored',
      (tester) async {
        final repo = _PendingRepository();
        final category = AddItemConfig.categories.firstWhere(
          (c) => c.id == 'tops',
        );
        await tester.pumpWidget(
          MaterialApp(
            home: AddWardrobeItemScreen(category: category, repository: repo),
          ),
        );
        await tester.tap(find.text('T-Shirt'));
        await tester.scrollUntilVisible(
          find.text('Black'),
          200,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(find.text('Black'));
        await tester.scrollUntilVisible(
          find.text('Save Item'),
          300,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(find.text('Save Item'));
        await tester.pump();
        expect(repo.calls, ['create:race-a']);
        await tester.runAsync(() async {
          if (sameAccount) {
            await AuthSession.clearSession();
            await AuthSession.saveSession('race-a');
          } else {
            await AuthSession.saveSession('race-b');
          }
        });
        repo.itemResult.complete(_item);
        await _frames(tester);
        expect(find.text('Done'), findsNothing);
        expect(find.text('Build with this item'), findsNothing);
        expect(repo.calls, hasLength(1));
      },
    );
  }

  testWidgets('account switch after upload prevents publication and creation', (
    tester,
  ) async {
    final repo = _PendingRepository();
    final media = _PendingUpload();
    final category = AddItemConfig.categories.firstWhere((c) => c.id == 'tops');
    await tester.pumpWidget(
      MaterialApp(
        home: AddWardrobeItemScreen(
          category: category,
          repository: repo,
          mediaClient: media,
          photoGalleryPick: (_) async => XFile.fromData(
            base64Decode(
              '/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAAQABADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDyeiiigD//2Q==',
            ),
            name: 'test.jpg',
            mimeType: 'image/jpeg',
          ),
        ),
      ),
    );
    await tester.scrollUntilVisible(
      find.text('Take Photo'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Take Photo'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Choose from Gallery').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Use Photo'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('T-Shirt'));
    await tester.scrollUntilVisible(
      find.text('Black'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Black'));
    await tester.scrollUntilVisible(
      find.text('Save Item'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Save Item'));
    for (var i = 0; i < 30 && !media.entered.isCompleted; i++) {
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 100)),
      );
      await tester.pump();
    }
    expect(media.entered.isCompleted, isTrue);
    await _switch(tester);
    media.result.complete(true);
    await _frames(tester);
    expect(media.completions, 0);
    expect(repo.calls, isEmpty);
    expect(find.text('Done'), findsNothing);
    expect(find.byType(AddWardrobeItemScreen), findsOneWidget);
    media.dispose();
  });

  for (final operation in ['edit', 'delete', 'wear']) {
    testWidgets('$operation ignores stale completion and UI effects', (
      tester,
    ) async {
      await tester.binding.setSurfaceSize(const Size(1200, 1600));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final repo = _PendingRepository();
      await tester.pumpWidget(
        MaterialApp(
          home: WardrobeItemDetailsScreen(
            itemId: _id,
            item: _item,
            repository: repo,
          ),
        ),
      );
      await tester.pumpAndSettle();
      if (operation == 'edit') {
        await tester.tap(find.text('Edit'));
        await tester.pumpAndSettle();
        await tester.enterText(
          find.byWidgetPredicate(
            (w) =>
                w is TextField &&
                w.decoration?.labelText == 'Fit confidence (0-1)',
          ),
          '0.8',
        );
        await tester.tap(find.text('Save'));
      } else if (operation == 'delete') {
        await tester.tap(find.text('Delete'));
        await tester.pumpAndSettle();
        await tester.tap(
          find.descendant(
            of: find.byType(AlertDialog),
            matching: find.text('Delete'),
          ),
        );
      } else {
        await tester.tap(find.text('I wore this'));
      }
      await tester.pump();
      expect(repo.calls, hasLength(1));
      await _switch(tester);
      if (operation == 'delete') {
        repo.deleteResult.complete(true);
      } else if (operation == 'wear') {
        repo.wearResult.completeError(StateError('old request failed'));
      } else {
        repo.itemResult.complete(_item);
      }
      await _frames(tester);
      expect(find.textContaining('removed from wardrobe'), findsNothing);
      expect(find.text('Wear logged'), findsNothing);
      expect(find.textContaining("Couldn't log wear"), findsNothing);
      expect(find.textContaining('Failed to save'), findsNothing);
      expect(repo.calls.single, endsWith(':race-a'));
      expect(find.byType(WardrobeItemDetailsScreen), findsOneWidget);
    });
  }

  for (final phase in ['submit', 'poll', 'crop', 'save']) {
    testWidgets('extraction stops after account switch during $phase', (
      tester,
    ) async {
      final pending = Completer<http.Response>();
      final requests = <String>[];
      final client = GarmentClient(
        client: MockClient((request) async {
          final path = request.url.path;
          requests.add('$path:${request.headers['authorization'] ?? ''}');
          if (phase == 'submit' && path == '/v1/analysis/garment') {
            return pending.future;
          }
          if (path == '/v1/analysis/garment') {
            return http.Response('{"run_id":"run"}', 202);
          }
          if (phase == 'poll' && path == '/v1/analysis/runs/run') {
            return pending.future;
          }
          if (path == '/v1/analysis/runs/run') {
            return http.Response(
              jsonEncode({
                'status': 'completed',
                'result': {
                  'candidates': [
                    {
                      'id': 'one',
                      'category': 'tops',
                      'subcategory': 'shirt',
                      'color': 'black',
                      'has_crop': phase == 'crop',
                    },
                    {
                      'id': 'two',
                      'category': 'bottoms',
                      'subcategory': 'trousers',
                      'color': 'navy',
                      'has_crop': phase == 'crop',
                    },
                  ],
                },
              }),
              200,
            );
          }
          if (phase == 'crop' && path.endsWith('/image')) return pending.future;
          return http.Response('', 200);
        }),
        pollInterval: Duration.zero,
      );
      final repo = _PendingRepository();
      await tester.pumpWidget(
        MaterialApp(
          home: WardrobeExtractionScreen(
            initialImageBytes: Uint8List.fromList(_png),
            garmentClient: client,
            mediaClient: _NoUpload(),
            repository: repo,
          ),
        ),
      );
      await _frames(tester);
      if (phase == 'save') {
        await tester.tap(find.text('Save Selected to Wardrobe (2)'));
        // Image dimension decoding may require real async.
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 100)),
        );
        await _frames(tester);
        expect(repo.calls, ['create:race-a']);
      } else {
        expect(
          requests.any(
            (p) => phase == 'submit'
                ? p.startsWith('/v1/analysis/garment:')
                : phase == 'poll'
                ? p.startsWith('/v1/analysis/runs/run:')
                : p.contains('/image:'),
          ),
          isTrue,
        );
      }
      final count = requests.length;
      await _switch(tester);
      if (phase == 'save') {
        repo.itemResult.complete(_item);
      } else {
        pending.complete(http.Response('', 401));
      }
      await _frames(tester);
      expect(AuthSession.token, 'race-b');
      expect(requests, hasLength(count));
      expect(repo.calls.length, phase == 'save' ? 1 : 0);
      expect(find.textContaining('Save Selected to Wardrobe'), findsNothing);
      expect(find.textContaining('Saved '), findsNothing);
      expect(find.byType(WardrobeExtractionScreen), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
      client.dispose();
    });
  }
}
