import 'package:fansivibe/features/wardrobe/data/garment_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/presentation/describe_clothes_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_experience_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_overview.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('brown and tan are both supported and remain distinct', () {
    expect(AddItemConfig.supportedColor('brown'), 'Brown');
    expect(AddItemConfig.supportedColor('Brown'), 'Brown');
    expect(AddItemConfig.supportedColor('tan'), 'Tan');
    expect(AddItemConfig.supportedColor('gray'), 'Grey');
    expect(AddItemConfig.supportedColor('chartreuse'), isNull);
  });

  test('one-piece is part of the canonical garment vocabulary', () {
    expect(GarmentAnalysisResult.categories, contains('one_piece'));
    expect(AddItemConfig.categoryConfigFor('one_piece').id, 'one_piece');
    expect(AddItemConfig.categoryConfigFor('dress').id, 'one_piece');
    expect(AddItemConfig.categoryConfigFor('jumpsuit').id, 'one_piece');
    expect(wardrobeSlots.containsKey('one_piece'), isTrue);
  });

  test('text entry recognizes a brown one-piece garment', () {
    final candidate = interpretClothes('a brown linen dress').single;
    expect(candidate.category, 'one_piece');
    expect(candidate.color, 'Brown');
    expect(candidate.material, 'Linen');
  });

  test('separates text entry is unchanged', () {
    final candidates = interpretClothes('navy cotton shirt and beige chinos');
    expect(candidates.first.category, 'tops');
    expect(candidates[1].category, 'bottoms');
    expect(candidates.first.color, 'Navy');
  });

  testWidgets('category views count each physical garment once', (tester) async {
    final items = [
      WardrobeItemData(id: 't1', name: 'Shirt', category: 'tops', color: 'Navy'),
      WardrobeItemData(id: 't2', name: 'Blouse', category: 'tops', color: 'White'),
      WardrobeItemData(
        id: 'd1',
        name: 'Dress',
        category: 'one_piece',
        color: 'Brown',
      ),
      WardrobeItemData(
        id: 'f1',
        name: 'Shoes',
        category: 'footwear',
        color: 'Black',
      ),
    ];
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: WardrobeCategoryStrip(
            items: items,
            onCategory: (_) {},
            categories: const [
              WardrobeCategory(id: 'tops', name: 'Tops', iconName: ''),
              WardrobeCategory(
                id: 'one_piece',
                name: 'One-piece',
                iconName: '',
              ),
            ],
          ),
        ),
      ),
    );
    // All counts the four physical garments once; category views partition.
    expect(find.text('4'), findsOneWidget);
    expect(find.text('2'), findsOneWidget);
    expect(find.text('1'), findsOneWidget);
  });
}
