import 'package:fansivibe/features/discover/data/unified_catalogue_client.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_models.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_result_screen.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_result_screen.dart';
import 'package:fansivibe/shared/appearance/appearance_reference_gallery.dart';
import 'package:fansivibe/shared/appearance/conditional_guidance.dart';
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

  testWidgets('French Crop traverses all four views forward and reverse', (
    tester,
  ) async {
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
                {'view_role': 'back', 'sort_order': 3, 'url': '/back.png'},
                {'view_role': 'front', 'sort_order': 0, 'url': '/front.png'},
                {'view_role': 'right', 'sort_order': 2, 'url': '/right.png'},
                {'view_role': 'left', 'sort_order': 1, 'url': '/left.png'},
              ],
            },
          ),
        ),
      ),
    );
    await tester.pump();
    expect(find.text('Reference · French Crop'), findsOneWidget);
    expect(find.text('front · 1/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(-500, 0));
    await tester.pumpAndSettle();
    expect(find.text('left · 2/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(-500, 0));
    await tester.pumpAndSettle();
    expect(find.text('right · 3/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(-500, 0));
    await tester.pumpAndSettle();
    expect(find.text('back · 4/4'), findsOneWidget);
    // Reverse navigation back to front
    await tester.drag(find.byType(PageView), const Offset(500, 0));
    await tester.pumpAndSettle();
    expect(find.text('right · 3/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(500, 0));
    await tester.pumpAndSettle();
    expect(find.text('left · 2/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(500, 0));
    await tester.pumpAndSettle();
    expect(find.text('front · 1/4'), findsOneWidget);
  });

  testWidgets('Short Boxed Beard traverses all four views and reverse', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(900, 1100);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: AppearanceReferenceGallery(
            reference: {
              'canonical_id': 'grooming-short-boxed-beard',
              'name': 'Short Boxed Beard',
              'gallery': [
                {'view_role': 'neckline', 'sort_order': 3, 'url': '/neck.png'},
                {'view_role': 'left', 'sort_order': 1, 'url': '/left.png'},
                {'view_role': 'right', 'sort_order': 2, 'url': '/right.png'},
                {'view_role': 'front', 'sort_order': 0, 'url': '/front.png'},
              ],
            },
          ),
        ),
      ),
    );
    await tester.pump();
    expect(find.text('Reference · Short Boxed Beard'), findsOneWidget);
    expect(find.text('front · 1/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(-500, 0));
    await tester.pumpAndSettle();
    expect(find.text('left · 2/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(-500, 0));
    await tester.pumpAndSettle();
    expect(find.text('right · 3/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(-500, 0));
    await tester.pumpAndSettle();
    expect(find.text('neckline · 4/4'), findsOneWidget);
    await tester.drag(find.byType(PageView), const Offset(500, 0));
    await tester.pumpAndSettle();
    expect(find.text('right · 3/4'), findsOneWidget);
  });

  testWidgets('empty image URL renders fallback icon safely', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: AppearanceReferenceGallery(
            reference: {
              'canonical_id': 'hair-french-crop',
              'name': 'French Crop',
              'gallery': [
                {'view_role': 'front', 'sort_order': 0, 'url': ''},
              ],
            },
          ),
        ),
      ),
    );
    expect(find.byType(PageView), findsNothing);
  });

  test(
    'ConditionalGuidance parses hairstyle and grooming payloads and drops malformed/wrong-purpose items',
    () {
      final hair = HairstyleAnalysisResult.fromRunResult({
        'appearance': {
          'faceShape': 'Oval',
          'skinTone': 'Warm',
          'styleType': 'Classic',
        },
        'recommendations': {
          'top': {
            'id': 'french_crop',
            'name': 'French Crop',
            'matchScore': 0.88,
          },
          'alternatives': <Map<String, dynamic>>[],
        },
        'appearanceGuidance': {
          'purpose': 'conditional_guidance',
          'customerEligible': false,
          'claims': [
            {
              'doc_id': 'INTERNAL-DOC-001',
              'version': '2.0',
              'claim_id': 'INTERNAL-CLAIM-9',
              'statement':
                  'Assess dry fringe fall before committing to a blunt edge.',
              'support': 'limited',
              'limitations':
                  'Applies only when front growth direction is checked.',
              'receipt_purpose': 'conditional_guidance',
            },
            {
              'doc_id': 'WRONG-PURPOSE',
              'statement': 'Must not appear.',
              'support': 'supported',
              'receipt_purpose': 'ranking',
            },
            'malformed-entry',
          ],
          'unknownInformation': ['relaxed_dry_fall', '', 42],
        },
      });
      expect(hair.topRecommendation.id, 'french_crop');
      expect(hair.topRecommendation.matchScore, 0.88);
      expect(hair.conditionalGuidance?.claims.length, 1);
      expect(
        hair.conditionalGuidance?.claims.single.statement,
        'Assess dry fringe fall before committing to a blunt edge.',
      );
      expect(hair.conditionalGuidance?.unknownInformation, [
        'relaxed_dry_fall',
      ]);

      final grooming = GroomingAnalysisResult.fromSnapshot({
        'appearance': {'faceShape': 'Oval'},
        'recommendations': {
          'top': {
            'id': 'short_boxed_beard',
            'name': 'Short Boxed Beard',
            'matchScore': 0.91,
          },
          'alternatives': <Map<String, dynamic>>[],
        },
        'conditional_guidance': [
          {
            'doc_id': 'INTERNAL-GROOM-1',
            'statement':
                'Verify cheek line coverage before setting a sharp taper.',
            'support': 'supported',
            'receipt_purpose': 'conditional_guidance',
          },
        ],
        'unknown_information': ['cheeks.coverage'],
      });
      expect(grooming.topRecommendation.matchScore, 0.91);
      expect(grooming.conditionalGuidance?.claims.length, 1);
      expect(grooming.conditionalGuidance?.unknownInformation, [
        'cheeks.coverage',
      ]);

      final k8 = GroomingGuidanceResult.fromJson({
        'contract_version': 'k8r4.v1',
        'authorization': 'synthetic_only',
        'customer_eligible': false,
        'status': 'explanation_only',
        'assessments': <Map<String, dynamic>>[],
        'questions': <Map<String, dynamic>>[],
        'conditional_guidance': [
          {
            'doc_id': 'INTERNAL-K8',
            'statement': 'Maintain neckline gently.',
            'support': 'supported',
            'receipt_purpose': 'conditional_guidance',
          },
        ],
        'unknown_information': ['regional_growth_direction'],
      });
      expect(
        k8.conditionalGuidance?.claims.single.statement,
        'Maintain neckline gently.',
      );
      expect(k8.conditionalGuidance?.unknownInformation, [
        'regional_growth_direction',
      ]);

      expect(
        ConditionalGuidance.fromHairstyleResult({
          'appearanceGuidance': {
            'purpose': 'explanation',
            'claims': <Map<String, dynamic>>[],
          },
        }),
        isNull,
      );
    },
  );

  testWidgets(
    'Hairstyle and Grooming result screens display authorized guidance without leaking internal IDs',
    (tester) async {
      tester.view.physicalSize = const Size(430, 1400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      final hair = HairstyleAnalysisResult.fromRunResult({
        'appearance': {
          'faceShape': 'Oval',
          'skinTone': 'Warm',
          'styleType': 'Classic',
        },
        'recommendations': {
          'top': {
            'id': 'french_crop',
            'name': 'French Crop',
            'matchScore': 0.88,
          },
          'alternatives': <Map<String, dynamic>>[],
        },
        'appearanceGuidance': {
          'purpose': 'conditional_guidance',
          'claims': [
            {
              'doc_id': 'SECRET-DOC-ID',
              'version': '9.9',
              'claim_id': 'SECRET-CLAIM-ID',
              'statement': 'Assess dry fringe fall before cutting short.',
              'support': 'limited',
              'limitations': 'Limited to straight-to-wavy dry shapes.',
              'receipt_purpose': 'conditional_guidance',
            },
          ],
          'unknownInformation': ['relaxed_dry_fall'],
        },
      });
      await tester.pumpWidget(
        MaterialApp(home: HairstyleResultScreen(result: hair)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Conditional guidance'), findsOneWidget);
      expect(
        find.text('Assess dry fringe fall before cutting short.'),
        findsOneWidget,
      );
      expect(
        find.text('Limited to straight-to-wavy dry shapes.'),
        findsOneWidget,
      );
      expect(find.text('Unknown information (not confirmed)'), findsOneWidget);
      expect(find.text('Relaxed dry fall'), findsOneWidget);
      expect(find.textContaining('SECRET-DOC-ID'), findsNothing);
      expect(find.textContaining('SECRET-CLAIM-ID'), findsNothing);

      final beard = GroomingAnalysisResult.fromSnapshot({
        'appearance': {'faceShape': 'Oval'},
        'recommendations': {
          'top': {
            'id': 'short_boxed_beard',
            'name': 'Short Boxed Beard',
            'matchScore': 0.91,
          },
          'alternatives': <Map<String, dynamic>>[],
        },
        'conditional_guidance': [
          {
            'doc_id': 'SECRET-BEARD-DOC',
            'statement': 'Confirm cheek coverage before shaping high edges.',
            'support': 'supported',
            'receipt_purpose': 'conditional_guidance',
          },
        ],
        'unknown_information': ['cheeks.coverage'],
      });
      await tester.pumpWidget(
        MaterialApp(
          home: GroomingResultScreen(
            faceShape: 'Oval',
            beardStyle: 'Short Boxed Beard',
            beardDensity: 'Medium',
            beardColor: 'Dark',
            result: beard,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Conditional guidance'), findsOneWidget);
      expect(
        find.text('Confirm cheek coverage before shaping high edges.'),
        findsOneWidget,
      );
      expect(find.text('Cheeks coverage'), findsOneWidget);
      expect(find.textContaining('SECRET-BEARD-DOC'), findsNothing);

      // Absent guidance renders no empty section.
      final absent = HairstyleAnalysisResult.fromRunResult({
        'appearance': {
          'faceShape': 'Oval',
          'skinTone': 'Warm',
          'styleType': 'Classic',
        },
        'recommendations': {
          'top': {
            'id': 'french_crop',
            'name': 'French Crop',
            'matchScore': 0.88,
          },
          'alternatives': <Map<String, dynamic>>[],
        },
      });
      await tester.pumpWidget(
        MaterialApp(home: HairstyleResultScreen(result: absent)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Conditional guidance'), findsNothing);
    },
  );
}
