import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_composition_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_collection_insights.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_experience_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class FakeComposition extends WardrobeCompositionClient {
  List<String> ids = [];
  String? occasion;
  String? weather;
  String? event;
  String? key;
  bool failSave = true;
  Completer<Map<String, dynamic>?>? pending;

  @override
  Future<Map<String, dynamic>?> evaluate(
    List<String> ids,
    String occasion,
    String? weather, {
    String? eventId,
    String? discoveryLookId,
    String? stylingGoal,
  }) async {
    this.ids = ids;
    this.occasion = occasion;
    this.weather = weather;
    event = eventId;
    if (pending != null) return pending!.future;
    final complete = ids.length == 2;
    return {
      'complete': complete,
      'reasons': ['Selected garments retained.'],
      'snapshot': complete ? {'selectedItemIds': ids} : null,
    };
  }

  @override
  Future<bool> save(Map<String, dynamic> snapshot, String key) async {
    if (this.key != null) expect(key, this.key);
    this.key = key;
    if (failSave) {
      failSave = false;
      return false;
    }
    return true;
  }

  @override
  Future<Map<String, dynamic>?> references(int page) async => {
    'items': <Map<String, dynamic>>[
      {
        'id': 'ref',
        'title': 'Reference',
        'snapshot': {'components': <Object>[]},
      },
    ],
    'hasMore': false,
  };

  @override
  Future<Map<String, dynamic>?> matches(String id) async => {
    'id': id,
    'title': 'Reference',
    'requirements': <Map<String, dynamic>>[
      {
        'reference': {'category': 'tops', 'name': 'Reference top'},
        'matches': [
          {'id': 'a', 'kind': 'recorded_match'},
          {'id': 'b', 'kind': 'alternative'},
        ],
      },
      {
        'reference': {'category': 'footwear', 'name': 'Shoes'},
        'matches': <Object>[],
      },
    ],
  };
}

class SavedComposition extends FakeComposition {
  @override
  Future<Map<String, dynamic>?> references(int page) async => {
    'items': <Map<String, dynamic>>[
      {
        'id': 'saved',
        'title': 'Earlier outfit',
        'snapshot': {
          'selectedOccasion': 'office',
          'components': [
            {'id': 'a', 'name': 'Original shirt'},
            {'id': 'deleted', 'name': 'Old trousers'},
          ],
        },
      },
    ],
    'hasMore': false,
  };
}

const items = [
  WardrobeItemData(
    id: 'a',
    name: 'Blue shirt',
    category: 'tops',
    color: 'navy',
  ),
  WardrobeItemData(
    id: 'b',
    name: 'White shirt',
    category: 'tops',
    color: 'white',
  ),
  WardrobeItemData(
    id: 'c',
    name: 'Trousers',
    category: 'bottoms',
    color: 'black',
  ),
];

void main() {
  test('collection facts distinguish missing wear data from recorded wear', () {
    final unknown = WardrobeCollectionInsights(items, null);
    expect(unknown.categories, {'tops': 2, 'bottoms': 1});
    expect(unknown.ranked, isEmpty);
    final facts = WardrobeCollectionInsights(items, {'a': 4, 'c': 1});
    expect(facts.ranked.map((i) => i.id), ['a', 'c']);
    expect(facts.leastRecorded.map((i) => i.id), ['c']);
  });

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('test-account-a');
  });
  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  Future<void> tap(WidgetTester tester, Finder finder) async {
    await Scrollable.ensureVisible(tester.element(finder), alignment: 0.5);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  testWidgets(
    'empty studio supports replacement, partial evaluation and safe save retry',
    (tester) async {
      final client = FakeComposition();
      await tester.pumpWidget(
        MaterialApp(
          home: WardrobeExperienceScreen(
            mode: WardrobeExperience.studio,
            items: items,
            client: client,
          ),
        ),
      );
      expect(find.text('Blue shirt'), findsNothing);
      await tap(tester, find.text('Add').first);
      await tap(tester, find.text('Blue shirt'));
      await tap(tester, find.text('Evaluate selection'));
      expect(client.ids, ['a']);
      expect(find.text('Incomplete draft'), findsOneWidget);
      expect(find.text('Save outfit'), findsNothing);
      await tap(tester, find.text('Replace').first);
      await tap(tester, find.text('White shirt'));
      await tap(tester, find.text('Add').first);
      await tap(tester, find.text('Trousers'));
      await tap(tester, find.text('Remove').first);
      expect(find.textContaining('White shirt'), findsNothing);
      await tap(tester, find.text('Add').first);
      await tap(tester, find.text('White shirt'));
      await tap(tester, find.text('Evaluate selection'));
      expect(client.ids.toSet(), {'b', 'c'});
      expect(client.occasion, 'casual');
      await tap(tester, find.text('Save outfit'));
      expect(find.textContaining('Save failed'), findsOneWidget);
      await tester.pump(const Duration(seconds: 5));
      await tester.pumpAndSettle();
      await tap(tester, find.text('Save outfit'));
      expect(find.text('Outfit saved.'), findsOneWidget);
    },
  );

  testWidgets('recreation distinguishes alternatives and missing pieces', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: WardrobeExperienceScreen(
          mode: WardrobeExperience.recreate,
          items: items,
          client: FakeComposition(),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tap(tester, find.text('Reference'));
    expect(find.text('Missing owned piece'), findsOneWidget);
    expect(find.text('Owned alternative'), findsOneWidget);
    await tap(tester, find.text('White shirt'));
    expect(find.text('Coverage: 1 / 2'), findsOneWidget);
    await tap(tester, find.text('Recreate using my clothes'));
    expect(find.textContaining('White shirt'), findsOneWidget);
  });

  testWidgets('account switch discards pending evaluation', (tester) async {
    final client = FakeComposition()..pending = Completer();
    await tester.pumpWidget(
      MaterialApp(
        home: WardrobeExperienceScreen(
          mode: WardrobeExperience.studio,
          items: items,
          initialIds: ['a'],
          client: client,
        ),
      ),
    );
    final button = find.text('Evaluate selection');
    await Scrollable.ensureVisible(tester.element(button), alignment: 0.5);
    await tester.pumpAndSettle();
    await tester.tap(button);
    await tester.pump();
    await AuthSession.saveSession('test-account-b');
    client.pending!.complete({
      'complete': true,
      'snapshot': {'secret': 'old'},
    });
    await tester.pumpAndSettle();
    expect(find.textContaining('Account changed'), findsOneWidget);
    expect(find.text('Save outfit'), findsNothing);
  });

  testWidgets(
    'historical details retain snapshot and reuse only available items',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: WardrobeExperienceScreen(
            mode: WardrobeExperience.saved,
            items: items,
            client: SavedComposition(),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tap(tester, find.text('Earlier outfit'));
      expect(find.text('Original shirt'), findsOneWidget);
      expect(find.text('Unavailable or archived'), findsOneWidget);
      await tap(tester, find.text('Reuse or customize'));
      expect(find.textContaining('Blue shirt'), findsOneWidget);
      expect(find.text('Old trousers'), findsNothing);
      expect(find.text('Workplace'), findsOneWidget);
    },
  );

  testWidgets('valid combination can save without requesting evaluation', (
    tester,
  ) async {
    final client = FakeComposition()..failSave = false;
    await tester.pumpWidget(
      MaterialApp(
        home: WardrobeExperienceScreen(
          mode: WardrobeExperience.studio,
          items: items,
          initialIds: ['a', 'c'],
          occasion: 'Interview',
          initialWeather: 'rain',
          initialEventId: 'event-id',
          client: client,
        ),
      ),
    );
    await tap(tester, find.text('Save outfit'));
    expect(client.ids.toSet(), {'a', 'c'});
    expect(client.occasion, 'interview');
    expect(client.weather, 'rain');
    expect(client.event, 'event-id');
    expect(find.text('Outfit saved.'), findsOneWidget);
    expect(find.text('Outfit saved'), findsOneWidget);
  });
}
