import 'package:fansivibe/features/wardrobe/presentation/wardrobe_overview.dart';
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const _first = WardrobeItemData(
  id: '11111111-1111-4111-8111-111111111111',
  name: 'Black tee',
  category: 'tops',
  color: 'black',
);
const _second = WardrobeItemData(
  id: 'two',
  name: 'Blue jeans',
  category: 'bottoms',
  color: 'blue',
);

class _Repository implements WardrobeRepository {
  List<WardrobeItemData> items = [_first];
  final reads = <Completer<List<WardrobeItemData>>>[];
  bool controlled = false;
  bool realDetail = false;
  int wears = 0;
  int lists = 0;
  int insights = 0;
  int summaries = 0;
  bool controlInsights = false;
  final insightReads = <Completer<WardrobeInsightData?>>[];
  bool controlSummaries = false;
  final summaryReads = <Completer<WearSummary?>>[];

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) {
    lists++;
    if (!controlled) return Future.value(List.of(items));
    final result = Completer<List<WardrobeItemData>>();
    reads.add(result);
    return result.future;
  }

  @override
  Future<WardrobeInsightData?> getInsight() async {
    insights++;
    if (controlInsights) {
      final read = Completer<WardrobeInsightData?>();
      insightReads.add(read);
      return read.future;
    }
    return WardrobeInsightData(
      title: 'Insight $insights',
      insight: 'Scoped insight',
      iconName: 'lightbulb_outline_rounded',
      accentColor: 0xffc5a059,
    );
  }

  @override
  Future<WearSummary?> getWearSummary() async {
    summaries++;
    if (controlSummaries) {
      final read = Completer<WearSummary?>();
      summaryReads.add(read);
      return read.future;
    }
    return null;
  }

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async =>
      items.where((item) => item.id == itemId).firstOrNull;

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
  }) async {
    final current = await getItem(itemId: itemId);
    if (current == null) return null;
    final updated = current.copyWith(
      name: name,
      category: category,
      color: color,
      material: material,
      isFavorite: isFavorite,
      fit: fit,
      fitConfidence: fitConfidence,
    );
    items = [
      for (final item in items)
        if (item.id == itemId) updated else item,
    ];
    return updated;
  }

  @override
  Future<bool?> deleteItem({required String itemId}) async {
    items = items.where((item) => item.id != itemId).toList();
    return true;
  }

  @override
  Future<WearEventLogResponse?> logWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) async {
    wears++;
    return WearEventLogResponse(
      wears: [],
      wearGroupId: 'group',
      wornAt: null,
      created: true,
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

GoRouter _router(_Repository repo) => GoRouter(
  routes: [
    GoRoute(
      path: '/',
      builder: (_, __) => WardrobeScreen(
        initialSection: WardrobeSection.clothes,
        repository: repo,
      ),
      routes: [
        GoRoute(
          path: 'add',
          name: RouteNames.wardrobeAddCategory,
          builder: (context, _) => Scaffold(
            body: TextButton(
              onPressed: () {
                repo.items = [_first, _second];
                context.pop(_second);
              },
              child: const Text('Complete creation'),
            ),
          ),
        ),
        GoRoute(
          path: 'detail',
          name: RouteNames.wardrobeItemDetails,
          builder: (context, state) => repo.realDetail
              ? WardrobeItemDetailsScreen(
                  itemId: state.extra as String,
                  repository: repo,
                )
              : Scaffold(
                  body: TextButton(
                    onPressed: () => context.pop(),
                    child: const Text('Return from detail'),
                  ),
                ),
        ),
      ],
    ),
  ],
);

Future<void> _mount(WidgetTester tester, _Repository repo) async {
  final router = _router(repo);
  addTearDown(router.dispose);
  await tester.pumpWidget(MaterialApp.router(routerConfig: router));
  await tester.pump();
}

Future<void> _frames(WidgetTester tester) async {
  for (var i = 0; i < 8; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('account-a');
  });
  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  testWidgets('initial failure is distinct from empty and retry recovers', (
    tester,
  ) async {
    final repo = _Repository()..controlled = true;
    await _mount(tester, repo);
    expect(find.byType(CircularProgressIndicator), findsWidgets);
    expect(find.text('No wardrobe items yet.'), findsNothing);
    repo.reads.single.completeError(StateError('offline'));
    await _frames(tester);
    expect(find.textContaining('Failed to load wardrobe'), findsOneWidget);
    expect(find.text('No wardrobe items yet.'), findsNothing);
    await tester.ensureVisible(find.text('Retry'));
    await tester.tap(find.text('Retry'));
    await tester.pump();
    repo.reads.last.complete([]);
    await _frames(tester);
    expect(find.text('No wardrobe items yet.'), findsOneWidget);
  });

  testWidgets('refresh failure keeps valid items and exposes retry', (
    tester,
  ) async {
    final repo = _Repository();
    await _mount(tester, repo);
    await _frames(tester);
    repo.controlled = true;
    final refresh = tester
        .widget<RefreshIndicator>(find.byType(RefreshIndicator))
        .onRefresh;
    final pending = refresh();
    final duplicate = refresh();
    expect(repo.reads, hasLength(1));
    await tester.pump();
    expect(find.text('Black tee'), findsWidgets);
    repo.reads.single.completeError(StateError('offline'));
    await pending;
    await duplicate;
    await _frames(tester);
    expect(find.textContaining('Failed to load wardrobe'), findsOneWidget);
    expect(find.text('Black tee'), findsWidgets);
    expect(find.text('No wardrobe items yet.'), findsNothing);
  });

  testWidgets('creation refreshes collection and independent overview cards', (
    tester,
  ) async {
    final repo = _Repository();
    await _mount(tester, repo);
    await _frames(tester);
    final before = [repo.lists, repo.insights, repo.summaries];
    await tester.tap(find.byTooltip('Add clothes'));
    await _frames(tester);
    await tester.tap(find.text('Complete creation'));
    await _frames(tester);
    expect(repo.lists, greaterThan(before[0]));
    expect(repo.insights, greaterThan(before[1]));
    expect(repo.summaries, greaterThan(before[2]));
    expect(find.text('Blue jeans'), findsWidgets);
  });

  testWidgets('detail return refreshes wear and collection information', (
    tester,
  ) async {
    final repo = _Repository();
    await _mount(tester, repo);
    await _frames(tester);
    await tester.ensureVisible(find.text('Black tee').last);
    await tester.tap(find.text('Black tee').last);
    await _frames(tester);
    final before = [repo.lists, repo.insights, repo.summaries];
    repo.items = [_first.copyWith(name: 'Updated tee', isFavorite: true)];
    await tester.tap(find.text('Return from detail'));
    await _frames(tester);
    expect(repo.lists, greaterThan(before[0]));
    expect(repo.insights, greaterThan(before[1]));
    expect(repo.summaries, greaterThan(before[2]));
    expect(find.text('Updated tee'), findsWidgets);
  });

  for (final operation in ['edit', 'favorite', 'delete', 'wear']) {
    testWidgets('real detail $operation refreshes overview on return', (
      tester,
    ) async {
      await tester.binding.setSurfaceSize(const Size(1200, 1600));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final repo = _Repository()..realDetail = true;
      await _mount(tester, repo);
      await _frames(tester);
      await tester.ensureVisible(find.text('Black tee').last);
      await tester.tap(find.text('Black tee').last);
      await _frames(tester);
      final before = [repo.lists, repo.insights, repo.summaries];
      if (operation == 'favorite' || operation == 'edit') {
        await tester.tap(find.text('Edit'));
        await _frames(tester);
        if (operation == 'favorite') {
          await tester.ensureVisible(find.text('Favorite').first);
          await tester.tap(find.text('Favorite').first);
        } else {
          final name = find.byType(TextFormField).first;
          await tester.ensureVisible(name);
          await tester.enterText(name, 'Updated tee');
        }
        await tester.ensureVisible(find.text('Save'));
        await tester.tap(find.text('Save'));
        await _frames(tester);
        if (operation == 'favorite') {
          expect(repo.items.single.isFavorite, isTrue);
        } else {
          expect(repo.items.single.name, 'Updated tee');
        }
      } else if (operation == 'delete') {
        await tester.tap(find.text('Delete'));
        await _frames(tester);
        await tester.tap(
          find.descendant(
            of: find.byType(AlertDialog),
            matching: find.text('Delete'),
          ),
        );
        await _frames(tester);
        expect(repo.items, isEmpty);
      } else {
        await tester.tap(find.text('I wore this'));
        await _frames(tester);
        expect(repo.wears, 1);
      }
      if (operation != 'delete') {
        await tester.pageBack();
        await _frames(tester);
      }
      expect(repo.lists, greaterThan(before[0]));
      expect(repo.insights, greaterThan(before[1]));
      expect(repo.summaries, greaterThan(before[2]));
    });
  }

  testWidgets('account switch discards outstanding collection responses', (
    tester,
  ) async {
    final repo = _Repository()..controlled = true;
    await _mount(tester, repo);
    await tester.runAsync(() => AuthSession.saveSession('account-b'));
    await _frames(tester);
    expect(repo.reads.length, greaterThanOrEqualTo(2));
    final stale = List.of(repo.reads)..removeLast();
    await tester.runAsync(() async {
      repo.reads.last.complete([_second]);
      await Future<void>.delayed(Duration.zero);
    });
    await _frames(tester);
    await tester.runAsync(() async {
      for (final read in stale) {
        read.complete([_first]);
      }
      await Future<void>.delayed(Duration.zero);
    });
    await _frames(tester);
    expect(find.text('Blue jeans'), findsWidgets);
    expect(find.text('Black tee'), findsNothing);
  });

  testWidgets('mutation supersedes an older pending collection read', (
    tester,
  ) async {
    final repo = _Repository();
    await _mount(tester, repo);
    await _frames(tester);
    repo.controlled = true;
    final refresh = tester
        .widget<RefreshIndicator>(find.byType(RefreshIndicator))
        .onRefresh;
    final pending = refresh();
    final old = repo.reads.single;
    await tester.tap(find.byTooltip('Add clothes'));
    await _frames(tester);
    await tester.tap(find.text('Complete creation'));
    await _frames(tester);
    expect(repo.reads, hasLength(2));
    repo.reads.last.complete([_first, _second]);
    await _frames(tester);
    old.complete([_first]);
    await pending;
    await _frames(tester);
    expect(find.text('Blue jeans'), findsWidgets);
  });

  testWidgets('older insight cannot replace a newer refresh', (tester) async {
    final repo = _Repository()..controlInsights = true;
    await _mount(tester, repo);
    await _frames(tester);
    final old = repo.insightReads.single;
    final refresh = tester
        .widget<RefreshIndicator>(find.byType(RefreshIndicator))
        .onRefresh;
    final pending = refresh();
    await tester.pump();
    final newest = repo.insightReads.last;
    expect(newest, isNot(same(old)));
    WardrobeInsightData insight(String title) => WardrobeInsightData(
      title: title,
      insight: 'Scoped',
      iconName: 'lightbulb_outline_rounded',
      accentColor: 0xffc5a059,
    );
    newest.complete(insight('New insight'));
    await pending;
    await _frames(tester);
    old.complete(insight('Old insight'));
    await _frames(tester);
    expect(find.text('New insight'), findsOneWidget);
    expect(find.text('Old insight'), findsNothing);
  });

  testWidgets('successful creation remains distinct from refresh failure', (
    tester,
  ) async {
    final repo = _Repository();
    await _mount(tester, repo);
    await _frames(tester);
    repo.controlled = true;
    await tester.tap(find.byTooltip('Add clothes'));
    await _frames(tester);
    await tester.tap(find.text('Complete creation'));
    await _frames(tester);
    repo.reads.last.completeError(StateError('refresh failed'));
    await _frames(tester);
    expect(find.text('Blue jeans added to wardrobe'), findsOneWidget);
    expect(find.textContaining('Failed to load wardrobe'), findsOneWidget);
    expect(find.text('Black tee'), findsWidgets);
  });

  testWidgets('older wear summary cannot replace newer refresh', (
    tester,
  ) async {
    final repo = _Repository()..controlSummaries = true;
    await _mount(tester, repo);
    await _frames(tester);
    final old = repo.summaryReads.single;
    final refresh = tester
        .widget<RefreshIndicator>(find.byType(RefreshIndicator))
        .onRefresh;
    final pending = refresh();
    await tester.pump();
    WearSummary summary(int count) => WearSummary(
      totalWears: count,
      wearCounts: {'one': count},
      lastWorn: {},
      mostWornItemIds: ['one'],
      leastWornItemIds: [],
      unwornItemIds: [],
      recentlyWornItemIds: [],
      wearsByCategory: {},
    );
    repo.summaryReads.last.complete(summary(2));
    await pending;
    await _frames(tester);
    old.complete(summary(1));
    await _frames(tester);
    expect(find.textContaining('Logged 2 wears'), findsOneWidget);
    expect(find.textContaining('Logged 1 wear'), findsNothing);
  });

  testWidgets('filtered empty does not suggest an empty wardrobe', (
    tester,
  ) async {
    final repo = _Repository();
    await _mount(tester, repo);
    await _frames(tester);
    await tester.enterText(find.byType(TextField).first, 'missing garment');
    await _frames(tester);
    expect(find.text('No items match your filters.'), findsOneWidget);
    expect(find.text('No wardrobe items yet.'), findsNothing);
  });

  testWidgets('disposed screen ignores pending requests', (tester) async {
    final repo = _Repository()..controlled = true;
    await _mount(tester, repo);
    await tester.pumpWidget(const SizedBox());
    repo.reads.single.complete([_first]);
    await _frames(tester);
    expect(tester.takeException(), isNull);
  });
}
