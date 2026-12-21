import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const envelope = {
    'version': 1,
    'pattern': {
      'value': 'striped',
      'source': 'ai_estimated',
      'confidence': 0.4,
    },
    'length': {'value': 'maxi', 'source': 'customer_confirmed'},
  };

  test('wardrobe item parses attribute envelope and classifications', () {
    final item = WardrobeItem.fromJson({
      'id': 'item-1',
      'name': 'Linen dress',
      'category': 'one_piece',
      'color': 'brown',
      'attributes': envelope,
      'secondaryCategories': ['outerwear'],
    });
    expect(item.attributes?['pattern']['value'], 'striped');
    expect(item.secondaryCategories, ['outerwear']);
    final roundTrip = WardrobeItem.fromJson(item.toJson());
    expect(roundTrip.attributes?['length']['source'], 'customer_confirmed');
  });

  test('patch omits attributes unless explicitly set or cleared', () {
    expect(const WardrobeItemPatch(name: 'x').toJson().containsKey('attributes'), isFalse);
    expect(
      const WardrobeItemPatch(attributes: envelope).toJson()['attributes'],
      envelope,
    );
    final cleared = const WardrobeItemPatch(clearAttributes: true).toJson();
    expect(cleared.containsKey('attributes'), isTrue);
    expect(cleared['attributes'], isNull);
  });

  test('guest wardrobe entry round-trips and stays backward compatible', () {
    final entry = WardrobeEntry(
      id: 'local-1',
      name: 'Dress',
      category: 'one_piece',
      color: 'brown',
      attributes: envelope,
      secondaryCategories: const ['outerwear'],
    );
    final restored = WardrobeEntry.fromJson(entry.toJson());
    expect(restored.attributes?['pattern']['value'], 'striped');
    expect(restored.secondaryCategories, ['outerwear']);

    final legacy = WardrobeEntry.fromJson({
      'id': 'local-2',
      'name': 'Shirt',
      'category': 'tops',
      'color': 'navy',
    });
    expect(legacy.attributes, isNull);
    expect(legacy.secondaryCategories, isNull);
  });

  test('clearing attributes does not disturb other fields', () {
    const item = WardrobeItemData(
      id: 'item-1',
      name: 'Dress',
      category: 'one_piece',
      color: 'brown',
      attributes: envelope,
      secondaryCategories: ['outerwear'],
    );
    final cleared = item.copyWith(clearAttributes: true);
    expect(cleared.attributes, isNull);
    expect(cleared.secondaryCategories, ['outerwear']);
    expect(cleared.name, 'Dress');
  });
}
