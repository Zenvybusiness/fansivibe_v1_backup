import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/outfits_tab.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeRepo implements SavedLooksRepository {
  _FakeRepo(this.rows);

  final List<SavedLookItem> rows;
  int calls = 0;

  @override
  Future<SavedLookListPage?> listSavedLooks({
    int page = 1,
    int pageSize = 20,
    bool includeItems = true,
  }) async {
    calls++;
    final start = (page - 1) * pageSize;
    final slice = rows.skip(start).take(pageSize).toList();
    return SavedLookListPage(
      items: slice,
      page: page,
      pageSize: pageSize,
      total: rows.length,
    );
  }

  @override
  Future<SavedLookItem?> getSavedLook({
    required String id,
    bool includeItems = true,
  }) async => rows.where((r) => r.id == id).firstOrNull;

  @override
  Future<SavedLookDeleteOutcome?> deleteSavedLook({
    required String id,
  }) async => SavedLookDeleteOutcome.deleted;
}

SavedLookItem _look(
  String id,
  String title,
  DateTime createdAt, {
  String? sourceContext = 'outfit',
  String? occasion,
  bool archived = false,
  SavedLookWearStats? wear,
}) {
  return SavedLookItem(
    id: id,
    title: title,
    createdAt: createdAt,
    sourceContext: sourceContext,
    wear: wear,
    snapshot: {
      if (occasion != null) 'occasion': occasion,
    },
    items: [
      HydratedGarmentItem(
        id: 'g-$id',
        name: 'Linen $title Shirt',
        category: 'tops',
        color: 'cream',
        material: 'linen',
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

void main() {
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

  testWidgets('guest sees sign-in card and backend is never called', (tester) async {
    LocalStorage.savedLocally = true;
    final repo = _FakeRepo([]);
    final refresh = ValueNotifier<int>(0);
    addTearDown(refresh.dispose);

    await tester.pumpWidget(
      _wrap(
        OutfitsTab(
          onCreateOutfit: () {},
          onAddClothes: () {},
          hasGarments: false,
          refreshNotifier: refresh,
          repository: repo,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Your lookbook needs an account'), findsOneWidget);
    expect(repo.calls, 0);
  });

  testWidgets('empty authenticated lookbook shows exact copy without wear stats',
      (tester) async {
    await AuthSession.saveSession('outfits-tab-token');
    final repo = _FakeRepo([]);
    final refresh = ValueNotifier<int>(0);
    addTearDown(refresh.dispose);

    await tester.pumpWidget(
      _wrap(
        OutfitsTab(
          onCreateOutfit: () {},
          onAddClothes: () {},
          hasGarments: true,
          refreshNotifier: refresh,
          repository: repo,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('My lookbook'), findsOneWidget);
    expect(find.text('Your style, already put together.'), findsOneWidget);
    expect(find.text('Your first look starts here.'), findsOneWidget);
    expect(
      find.text(
        'Create combinations from your wardrobe and save the ones you love.',
      ),
      findsOneWidget,
    );
    expect(find.textContaining('worn'), findsNothing);
    expect(repo.calls, 1);
  });

  testWidgets('shows only outfit looks with honest stats, search and refresh',
      (tester) async {
    tester.view.physicalSize = const Size(800, 1400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await AuthSession.saveSession('outfits-tab-token');
    final rows = [
      _look('3', 'Legacy Hair', DateTime(2026, 4, 1), sourceContext: 'hairstyle'),
      _look('2', 'Newest Brunch', DateTime(2026, 3, 1),
          occasion: 'Brunch',
          wear: SavedLookWearStats(
            wearCount: 3,
            lastWornAt: DateTime.utc(2026, 12, 12),
            hasRecordedWear: true,
          )),
      _look('1', 'Older Dinner', DateTime(2026, 1, 1),
          occasion: 'Dinner',
          archived: true,
          wear: const SavedLookWearStats(
            wearCount: 0,
            hasRecordedWear: false,
          )),
    ];
    final repo = _FakeRepo(rows);
    final refresh = ValueNotifier<int>(0);
    addTearDown(refresh.dispose);

    await tester.pumpWidget(
      _wrap(
        OutfitsTab(
          onCreateOutfit: () {},
          onAddClothes: () {},
          hasGarments: true,
          refreshNotifier: refresh,
          repository: repo,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Wear it again.'), findsOneWidget);
    expect(find.text('From your lookbook.'), findsWidgets);
    expect(find.text('LAST WORN 12 DEC 2026.'), findsOneWidget);
    expect(find.text('Newest Brunch'), findsWidgets);
    expect(find.text('Older Dinner'), findsWidgets);
    expect(find.text('Legacy Hair'), findsNothing);
    expect(find.text('Saved looks'), findsOneWidget);
    expect(find.text('Looks with recorded wear'), findsOneWidget);
    expect(find.text('Looks with no recorded wear'), findsOneWidget);
    expect(find.text('Has unavailable'), findsOneWidget);
    expect(find.text('1 unavailable'), findsWidgets);
    expect(find.text('All available'), findsWidgets);
    expect(find.textContaining('Worn 3 times'), findsWidgets);
    expect(find.textContaining('No wear recorded'), findsWidgets);

    await tester.tap(find.text('Recorded wear'));
    await tester.pumpAndSettle();
    expect(find.text('Older Dinner'), findsNothing);
    expect(find.text('Newest Brunch'), findsWidgets);

    await tester.tap(find.text('Any wear'));
    await tester.pumpAndSettle();
    expect(find.text('Older Dinner'), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'Brunch');
    await tester.pumpAndSettle();
    expect(find.text('Older Dinner'), findsNothing);
    expect(find.text('Newest Brunch'), findsWidgets);

    await tester.enterText(find.byType(TextField), '');
    await tester.pumpAndSettle();
    await tester.tap(find.text('Has unavailable'));
    await tester.pumpAndSettle();
    expect(find.text('Older Dinner'), findsOneWidget);
    expect(find.text('Newest Brunch'), findsOneWidget);

    final before = repo.calls;
    refresh.value++;
    await tester.pumpAndSettle();
    expect(repo.calls, before + 1);
  });
}
