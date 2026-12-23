import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const _lookId = 'b0000000-0000-0000-0000-000000000001';
const _itemA = 'a0000000-0000-0000-0000-000000000001';
const _itemB = 'a0000000-0000-0000-0000-000000000002';

class _CountingLocalWardrobeRepository extends LocalWardrobeRepository {
  int ensembleCalls = 0;

  @override
  Future<WearEventLogResponse?> logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) {
    ensembleCalls++;
    return super.logEnsembleWear(
      itemIds: itemIds,
      wornAt: wornAt,
      idempotencyKey: idempotencyKey,
    );
  }
}

Map<String, dynamic> _responseJson({
  required List<String> itemIds,
  bool created = true,
}) {
  final now = DateTime.utc(2026, 12, 23).toIso8601String();
  return {
    'wearGroupId': 'c0000000-0000-0000-0000-000000000001',
    'wornAt': now,
    'created': created,
    'wears': [
      for (final id in itemIds)
        {
          'id': 'd0000000-0000-0000-0000-00000000000$id',
          'wardrobeItemId': id,
          'wornAt': now,
          'wearGroupId': 'c0000000-0000-0000-0000-000000000001',
          'createdAt': now,
        },
    ],
  };
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('outfit-wear-token');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  test('WearEventLogRequest includes savedLookId only when present', () {
    expect(
      WearEventLogRequest(itemIds: const [_itemA]).toJson().containsKey('savedLookId'),
      isFalse,
    );
    expect(
      WearEventLogRequest(itemIds: const [_itemA], savedLookId: _lookId)
          .toJson()['savedLookId'],
      _lookId,
    );
  });

  test('repository logSavedOutfitWear sends attribution through client', () async {
    Map<String, dynamic>? body;
    final mock = MockClient((request) async {
      body = jsonDecode(request.body) as Map<String, dynamic>;
      return http.Response(
        jsonEncode(_responseJson(itemIds: [_itemA, _itemB])),
        201,
      );
    });
    final repo = WardrobeRepositoryImpl(client: WardrobeClient(client: mock));

    final result = await repo.logSavedOutfitWear(
      itemIds: const [_itemB, _itemA],
      savedLookId: _lookId,
    );

    expect(result, isNotNull);
    expect(body!['savedLookId'], _lookId);
    expect(body!['itemIds'], [_itemB, _itemA]);
  });

  test('unsupported repository never downgrades outfit wear to garments',
      () async {
    final repo = _CountingLocalWardrobeRepository();

    final outfit = await repo.logSavedOutfitWear(
      itemIds: const [_itemA, _itemB],
      savedLookId: _lookId,
    );

    expect(outfit, isNull);
    expect(repo.ensembleCalls, 0);
  });

  test('partial garment wear keeps the existing garment-only contract',
      () async {
    final repo = _CountingLocalWardrobeRepository();

    final partial = await repo.logEnsembleWear(itemIds: const [_itemA]);

    expect(partial, isNull);
    expect(repo.ensembleCalls, 1);
  });

  testWidgets('full outfit confirmation sends savedLookId, partial does not', (
    tester,
  ) async {
    final sentBodies = <Map<String, dynamic>>[];
    final mock = MockClient((request) async {
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      sentBodies.add(body);
      final ids = (body['itemIds'] as List).cast<String>();
      return http.Response(jsonEncode(_responseJson(itemIds: ids)), 201);
    });
    final repo = WardrobeRepositoryImpl(client: WardrobeClient(client: mock));
    final garments = [
      const EnsembleWearGarment(id: _itemA, name: 'Shirt', category: 'tops'),
      const EnsembleWearGarment(id: _itemB, name: 'Trousers', category: 'bottoms'),
    ];

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Builder(
            builder: (context) => TextButton(
              onPressed: () => showEnsembleWearConfirmationSheet(
                context: context,
                outfitTitle: 'Saved outfit',
                garments: garments,
                wardrobeRepository: repo,
                savedLookId: _lookId,
              ),
              child: const Text('Open'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Open'));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('confirm_wear_button')));
    await tester.pumpAndSettle();
    expect(sentBodies.single['savedLookId'], _lookId);
    await tester.tap(find.byKey(const Key('wear_success_done_button')));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Open'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('garment_toggle_$_itemB')));
    await tester.pumpAndSettle();
    expect(
      find.textContaining('Full outfit wear is only recorded'),
      findsOneWidget,
    );
    await tester.tap(find.byKey(const Key('confirm_wear_button')));
    await tester.pumpAndSettle();
    expect(sentBodies.last.containsKey('savedLookId'), isFalse);
  });

  test('SavedLookWearStats parses and labels verified wear only', () {
    final none = SavedLookWearStats.fromJson({
      'wearCount': 0,
      'hasRecordedWear': false,
    });
    expect(none.summaryLabel, isNull);

    final worn = SavedLookWearStats.fromJson({
      'wearCount': 3,
      'lastWornAt': '2026-12-12T10:00:00Z',
      'hasRecordedWear': true,
    });
    expect(worn.summaryLabel, contains('Worn 3 times'));
    expect(worn.summaryLabel, contains('Last worn'));
  });
}
