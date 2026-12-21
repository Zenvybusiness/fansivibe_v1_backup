import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/presentation/describe_clothes_screen.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('styling context serializes and restores every approved field', () {
    const context = WardrobeStylingContext(
      requiredItemIds: ['garment-a'],
      occasion: 'date',
      eventId: 'event-1',
      eventTitle: 'Dinner',
      weatherContext: 'rain',
      stylingGoal: 'smart casual',
      referenceId: 'look_0123456789abcdef',
      referenceSource: 'discovery',
      returnDestination: 'wardrobe',
    );
    final restored = WardrobeStylingContext.fromRouteExtra(
      context.toRouteExtra(),
    );
    expect(restored.requiredItemIds, ['garment-a']);
    expect(restored.occasion, 'date');
    expect(restored.eventId, 'event-1');
    expect(restored.weatherContext, 'rain');
    expect(restored.stylingGoal, 'smart casual');
    expect(restored.referenceId, 'look_0123456789abcdef');
    expect(restored.referenceSource, 'discovery');
    expect(restored.returnDestination, 'wardrobe');
  });

  test('multiple mandatory ids are preserved and deduplicated', () {
    final context = WardrobeStylingContext.fromRouteExtra({
      'requiredItemIds': 'a, b ,a,,b',
      'preferredItemId': 'c',
    });
    expect(context.requiredItemIds, ['a', 'b', 'c']);
    final extra = context.toRouteExtra();
    expect(extra['preferredItemId'], 'a');
    expect(extra['requiredItemIds'], 'a,b,c');
  });

  test('legacy preferredItemId remains the single-anchor contract', () {
    final context = WardrobeStylingContext.fromRouteExtra({
      'preferredItemId': 'legacy-id',
    });
    expect(context.requiredItemIds, ['legacy-id']);
    expect(context.toRouteExtra(), {'preferredItemId': 'legacy-id'});
  });

  test('one-piece garments are valid anchors', () {
    final context = WardrobeStylingContext.fromRouteExtra({
      'preferredItemId': 'one-piece-uuid',
      'requiredItemIds': 'one-piece-uuid',
    });
    expect(context.requiredItemIds, ['one-piece-uuid']);
  });

  test('missing or invalid context stays empty and never fabricated', () {
    for (final extra in [null, 'not-a-map', <String, dynamic>{'occasion': 7}]) {
      final context = WardrobeStylingContext.fromRouteExtra(extra);
      expect(context.isEmpty, isTrue);
      expect(context.occasion, isNull);
      expect(context.toRouteExtra(), isEmpty);
    }
  });

  test('one-piece entry prioritizes men\'s garments but keeps recognition', () {
    final types = AddItemConfig.categoryConfigFor('one_piece').types;
    expect(types.take(3).toList(), ['Jumpsuit', 'Overalls', 'Coveralls']);
    expect(types, contains('Dress'));

    expect(interpretClothes('a brown linen dress').single.category, 'one_piece');
    expect(interpretClothes('denim overalls').single.category, 'one_piece');
  });
}
