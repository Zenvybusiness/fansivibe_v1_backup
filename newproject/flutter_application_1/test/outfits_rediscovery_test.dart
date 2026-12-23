import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/outfits_tab.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _Repo implements SavedLooksRepository {
  _Repo(this.rows);

  final List<SavedLookItem> rows;

  @override
  Future<SavedLookListPage?> listSavedLooks({
    int page = 1,
    int pageSize = 20,
    bool includeItems = true,
  }) async => SavedLookListPage(
    items: page == 1 ? rows : const [],
    page: page,
    pageSize: pageSize,
    total: rows.length,
  );

  @override
  Future<SavedLookItem?> getSavedLook({
    required String id,
    bool includeItems = true,
  }) async => rows.where((row) => row.id == id).firstOrNull;

  @override
  Future<SavedLookDeleteOutcome?> deleteSavedLook({required String id}) async =>
      SavedLookDeleteOutcome.deleted;
}

SavedLookItem _look(
  String id,
  String title,
  DateTime saved, {
  String? occasion,
  bool archived = false,
  bool unknownAvailability = false,
  int wearCount = 0,
  DateTime? lastWornAt,
}) {
  final hasWear = wearCount > 0 || lastWornAt != null;
  return SavedLookItem(
    id: id,
    title: title,
    createdAt: saved,
    sourceContext: 'outfit',
    snapshot: {if (occasion != null) 'occasion': occasion},
    wear: SavedLookWearStats(
      wearCount: wearCount,
      lastWornAt: lastWornAt,
      hasRecordedWear: hasWear,
    ),
    items: unknownAvailability
        ? null
        : [
            HydratedGarmentItem(
              id: 'g-$id',
              name: 'Shirt',
              category: 'tops',
              color: 'cream',
              isArchived: archived,
            ),
          ],
  );
}

Widget _wrap(Widget child) => MaterialApp(
  home: Scaffold(
    body: RefreshIndicator(
      onRefresh: () async {},
      child: SingleChildScrollView(child: child),
    ),
  ),
);

Future<void> _pump(WidgetTester tester, List<SavedLookItem> rows) async {
  tester.view.physicalSize = const Size(800, 1600);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  final refresh = ValueNotifier<int>(0);
  addTearDown(refresh.dispose);
  await tester.pumpWidget(
    _wrap(
      OutfitsTab(
        onCreateOutfit: () {},
        onAddClothes: () {},
        hasGarments: true,
        refreshNotifier: refresh,
        repository: _Repo(rows),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('rediscovery-token');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  testWidgets('ready-to-wear skips unavailable and unknown, oldest wear first',
      (tester) async {
    await _pump(tester, [
      _look('4', 'Unavailable Newest', DateTime(2026, 4, 1), archived: true),
      _look('5', 'Unknown', DateTime(2026, 5, 1), unknownAvailability: true),
      _look(
        '2',
        'Worn December',
        DateTime(2026, 2, 1),
        wearCount: 2,
        lastWornAt: DateTime.utc(2026, 12, 10),
      ),
      _look(
        '1',
        'Worn January',
        DateTime(2026, 1, 1),
        wearCount: 1,
        lastWornAt: DateTime.utc(2026, 1, 5),
      ),
      _look('3', 'Never Logged', DateTime(2026, 3, 1)),
    ]);

    expect(find.text('Wear it again.'), findsOneWidget);
    expect(find.text('LAST WORN 5 JAN 2026.'), findsOneWidget);
    expect(find.text('RECENTLY SAVED.'), findsNothing);
    expect(find.text('Update this look.'), findsNothing);
  });

  testWidgets('no recorded wear stays honest and never claims never-worn',
      (tester) async {
    await _pump(tester, [
      _look('1', 'Saved Once', DateTime(2026, 1, 1)),
    ]);

    expect(find.text('Revisit a saved look.'), findsOneWidget);
    expect(find.text('SAVED OUTFIT.'), findsOneWidget);
    expect(find.textContaining('never worn'), findsNothing);
    expect(find.text('Wear it again.'), findsNothing);
  });

  testWidgets('equal last-worn timestamps break ties deterministically',
      (tester) async {
    await _pump(tester, [
      _look(
        '2',
        'Tie Newer',
        DateTime(2026, 2, 1),
        wearCount: 1,
        lastWornAt: DateTime.utc(2026, 6, 1),
      ),
      _look(
        '1',
        'Tie Older',
        DateTime(2026, 1, 1),
        wearCount: 1,
        lastWornAt: DateTime.utc(2026, 6, 1),
      ),
    ]);

    expect(find.text('Tie Older'), findsNWidgets(2));
    expect(find.text('Tie Newer'), findsOneWidget);
  });

  testWidgets('occasion context narrows rediscovery only when selected',
      (tester) async {
    await _pump(tester, [
      _look(
        '1',
        'Brunch Worn',
        DateTime(2026, 1, 1),
        occasion: 'Brunch',
        wearCount: 1,
        lastWornAt: DateTime.utc(2026, 1, 2),
      ),
      _look(
        '2',
        'Dinner Worn',
        DateTime(2026, 2, 1),
        occasion: 'Dinner',
        wearCount: 1,
        lastWornAt: DateTime.utc(2026, 2, 2),
      ),
    ]);

    expect(find.text('LAST WORN 2 JAN 2026.'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilterChip, 'Dinner'));
    await tester.pumpAndSettle();
    expect(find.text('LAST WORN 2 FEB 2026.'), findsOneWidget);
  });

  testWidgets('unavailable-only collection offers update, not ready-to-wear',
      (tester) async {
    await _pump(tester, [
      _look('1', 'Archived Look', DateTime(2026, 1, 1), archived: true),
    ]);

    expect(find.text('Update this look.'), findsOneWidget);
    expect(find.text('UNAVAILABLE PIECES.'), findsOneWidget);
    expect(find.text('Wear it again.'), findsNothing);
  });

  testWidgets('unknown-only collection omits rediscovery', (tester) async {
    await _pump(tester, [
      _look('1', 'Unknown Look', DateTime(2026, 1, 1), unknownAvailability: true),
    ]);

    expect(find.text('Wear it again.'), findsNothing);
    expect(find.text('Revisit a saved look.'), findsNothing);
    expect(find.text('Update this look.'), findsNothing);
  });
}
