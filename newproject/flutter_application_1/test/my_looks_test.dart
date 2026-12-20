import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/profile/presentation/my_looks_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FakeSavedLooks implements SavedLooksRepository {
  _FakeSavedLooks(this.items);

  final List<SavedLookItem> items;

  @override
  Future<SavedLookListPage?> listSavedLooks({
    int page = 1,
    int pageSize = 20,
  }) async => SavedLookListPage(
    items: page == 1 ? items : const [],
    page: page,
    pageSize: pageSize,
    total: items.length,
  );

  @override
  Future<SavedLookItem?> getSavedLook({
    required String id,
    bool includeItems = true,
  }) async {
    for (final item in items) {
      if (item.id == id) return item;
    }
    return null;
  }

  @override
  Future<SavedLookDeleteOutcome?> deleteSavedLook({
    required String id,
  }) async => SavedLookDeleteOutcome.deleted;
}

SavedLookItem _look({
  required String id,
  required String title,
  required String context,
}) => SavedLookItem(
  id: id,
  title: title,
  sourceContext: context,
  createdAt: DateTime.utc(2026, 1, 1),
);

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({'saved_look_ids': ['look-a']});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  testWidgets('four collections render and category filters stay honest', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: MyLooksScreen(
          repository: _FakeSavedLooks([
            _look(id: '1', title: 'Fresh cut', context: 'hairstyle'),
            _look(id: '2', title: 'Everyday fit', context: 'outfit'),
          ]),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Saved inspiration'), findsOneWidget);
    expect(find.text('Selected looks'), findsOneWidget);
    expect(find.text('Tried looks'), findsOneWidget);
    expect(find.text('Previous solutions'), findsOneWidget);
    expect(find.text('Fresh cut'), findsOneWidget);
    expect(find.text('Everyday fit'), findsOneWidget);

    await tester.ensureVisible(find.text('Outfits'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Outfits'));
    await tester.pumpAndSettle();
    expect(find.text('Everyday fit'), findsOneWidget);
    expect(find.text('Fresh cut'), findsNothing);

    await tester.ensureVisible(find.text('Accessories'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Accessories'));
    await tester.pumpAndSettle();
    expect(
      find.text('No saved look is categorized as Accessories.'),
      findsOneWidget,
    );
  });

  testWidgets('narrow large-text layout does not overflow', (tester) async {
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
      tester.platformDispatcher.clearTextScaleFactorTestValue();
    });
    tester.view.physicalSize = const Size(320, 3000);
    tester.view.devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 2.0;

    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: MyLooksScreen(
          repository: _FakeSavedLooks([
            _look(id: '1', title: 'Fresh cut', context: 'hairstyle'),
          ]),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
  });
}
