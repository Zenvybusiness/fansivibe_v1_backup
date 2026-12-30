import 'package:fansivibe/features/discover/data/unified_catalogue_client.dart';
import 'package:fansivibe/features/grooming/data/grooming_models.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/shared/appearance/appearance_reference_gallery.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('catalogue media preserves role and sorts primary front first', () {
    final entry = UnifiedCatalogueEntry.fromJson({
      'id': 'fixture-entry',
      'collection_code': 'TEST-ONLY-HAIR',
      'content_family': 'D',
      'primary_category': 'Appearance',
      'primary_subcategory': 'Practical styling guides',
      'title': 'Test French Crop',
      'short_description': 'Synthetic fixture',
      'media': [
        {
          'id': 'right',
          'asset_role': 'detail',
          'view_role': 'right',
          'sort_order': 2,
          'content_type': 'image/png',
        },
        {
          'id': 'front',
          'asset_role': 'primary',
          'view_role': 'front',
          'sort_order': 0,
          'content_type': 'image/png',
        },
        {
          'id': 'left',
          'asset_role': 'detail',
          'view_role': 'left',
          'sort_order': 1,
          'content_type': 'image/png',
        },
      ],
    });

    expect(entry.primaryMedia?.id, 'front');
    expect(entry.media.map((asset) => asset.viewRole), [
      'front',
      'left',
      'right',
    ]);
  });

  test('hair and beard recommendations preserve exact reference identity', () {
    const reference = {
      'canonical_id': 'hair-french-crop',
      'gallery': <Map<String, dynamic>>[],
    };
    final hair = HairstyleRecommendation.fromJson({
      'id': 'look-test',
      'name': 'French Crop',
      'appearance_reference': reference,
    });
    final beard = GroomingRecommendation.fromBackend({
      'id': 'look-beard-test',
      'name': 'Short Boxed Beard',
      'appearance_reference': {'canonical_id': 'grooming-short-boxed-beard'},
    });

    expect(hair.appearanceReference?['canonical_id'], 'hair-french-crop');
    expect(
      beard.appearanceReference?['canonical_id'],
      'grooming-short-boxed-beard',
    );
  });

  testWidgets(
    'appearance gallery labels roles and advances its counter by swipe',
    (tester) async {
      tester.view.physicalSize = const Size(900, 1100);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: AppearanceReferenceGallery(
              reference: {
                'canonical_id': 'hair-french-crop',
                'name': 'French Crop',
                'gallery': [
                  {'view_role': 'front', 'sort_order': 0, 'url': '/front.png'},
                  {'view_role': 'left', 'sort_order': 1, 'url': '/left.png'},
                  {'view_role': 'right', 'sort_order': 2, 'url': '/right.png'},
                  {'view_role': 'back', 'sort_order': 3, 'url': '/back.png'},
                ],
              },
            ),
          ),
        ),
      );
      await tester.pump();
      expect(find.text('front · 1/4'), findsOneWidget);
      await tester.drag(find.byType(PageView), const Offset(-500, 0));
      await tester.pumpAndSettle();
      expect(find.text('left · 2/4'), findsOneWidget);
      expect(find.text('Reference · French Crop'), findsOneWidget);
    },
  );

  testWidgets('missing reference renders no gallery', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(body: AppearanceReferenceGallery(reference: null)),
      ),
    );
    expect(find.byType(PageView), findsNothing);
  });
}
