import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_composition_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_experience_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class FixtureDiscovery implements DiscoverRepository {
  bool? synthetic;
  bool? wardrobe;
  @override
  Future<CompleteLooksDiscoveryResult> getCompleteLooks({
    int limit = 10,
    double? maxBudget,
    String? targetOccasion,
    String? targetAesthetic,
    String? anchorProductId,
    String? anchorWardrobeItemId,
    bool allowWardrobe = true,
    bool includeSynthetic = true,
  }) async {
    synthetic = includeSynthetic;
    wardrobe = allowWardrobe;
    return CompleteLooksDiscoveryResult.success(
      CompleteLooksDiscoveryResponse.fromJson({
        'looks': [
          {
            'lookId': 'look_0123456789abcdef',
            'slots': {
              'top': {
                'itemId': 'product',
                'source': 'catalog',
                'title': 'Catalog shirt',
                'category': 'tops',
                'color': 'navy',
                'material': 'cotton',
              },
            },
          },
        ],
      }),
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class FixtureComposition extends WardrobeCompositionClient {
  String? lookId;
  String? requestedDiscoveryId;
  @override
  Future<Map<String, dynamic>?> references(int page) async => {
    'items': <Object>[],
    'hasMore': false,
  };
  @override
  Future<Map<String, dynamic>?> discoveryMatches(String id) async {
    requestedDiscoveryId = id;
    return {
      'id': id,
      'title': 'Discovery look',
      'source': 'discovery_complete_look',
      'requirements': [
        {
          'reference': {'category': 'tops', 'name': 'Catalog shirt'},
          'matches': [
            {'id': 'owned', 'kind': 'recorded_match'},
          ],
        },
      ],
    };
  }

  @override
  Future<Map<String, dynamic>?> evaluate(
    List<String> ids,
    String occasion,
    String? weather, {
    String? eventId,
    String? discoveryLookId,
    String? stylingGoal,
  }) async {
    lookId = discoveryLookId;
    return {
      'snapshot': <String, dynamic>{'selectedItemIds': ids},
    };
  }

  @override
  Future<bool> save(Map<String, dynamic> snapshot, String key) async => true;
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('test-account');
  });
  tearDown(() async {
    await AuthSession.clearSession();
    AuthSession.resetForTest();
  });

  testWidgets('Incoming Discovery reference opens governed recreation', (
    tester,
  ) async {
    final client = FixtureComposition();
    await tester.pumpWidget(
      MaterialApp(
        home: WardrobeExperienceScreen(
          mode: WardrobeExperience.recreate,
          client: client,
          discoveryLookId: 'look_0123456789abcdef',
          items: const [],
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(client.requestedDiscoveryId, 'look_0123456789abcdef');
    expect(find.text('Discovery look'), findsOneWidget);
  });

  testWidgets(
    'Discovery reference reaches owned Studio save without treating catalog as owned',
    (tester) async {
      final discovery = FixtureDiscovery();
      final client = FixtureComposition();
      await tester.pumpWidget(
        MaterialApp(
          home: WardrobeExperienceScreen(
            mode: WardrobeExperience.recreate,
            client: client,
            discoverRepository: discovery,
            items: const [
              WardrobeItemData(
                id: 'owned',
                name: 'My shirt',
                category: 'tops',
                color: 'navy',
              ),
              WardrobeItemData(
                id: 'bottom',
                name: 'My trousers',
                category: 'bottoms',
                color: 'black',
              ),
            ],
          ),
        ),
      );
      await tester.pumpAndSettle();
      Future<void> tap(Finder finder) async {
        await Scrollable.ensureVisible(tester.element(finder), alignment: .5);
        await tester.pumpAndSettle();
        await tester.tap(finder);
        await tester.pumpAndSettle();
      }

      await tap(find.text('Browse Discovery references'));
      expect(discovery.synthetic, isFalse);
      expect(discovery.wardrobe, isFalse);
      await tap(find.text('Catalog shirt'));
      expect(find.textContaining('Source · Discovery'), findsOneWidget);
      await tap(find.text('My shirt'));
      await tap(find.text('Recreate using my clothes'));
      expect(find.text('Discovery inspiration linked'), findsOneWidget);
      await tap(find.text('Add').first);
      await tap(find.text('My trousers'));
      await tap(find.text('Save outfit'));
      expect(client.lookId, 'look_0123456789abcdef');
    },
  );
}
