import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/discover/data/unified_catalogue_client.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/catalogue/unified_catalogue_card_section.dart';
import 'package:fansivibe/features/discover/presentation/catalogue/unified_catalogue_detail_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';

class _FailingUnifiedCatalogueClient extends UnifiedCatalogueClient {
  _FailingUnifiedCatalogueClient() : super(baseUrl: 'http://127.0.0.1:1');

  @override
  Future<UnifiedCatalogueResult<List<UnifiedCatalogueEntry>>> listEntries({
    String? family,
    String? category,
    String? subcategory,
    String? query,
    int limit = 20,
    int offset = 0,
    bool forceRefresh = false,
  }) async {
    return const UnifiedCatalogueResult.failure(
      UnifiedCatalogueFailure.networkError,
    );
  }
}

UnifiedCatalogueEntry _entry({
  required String code,
  required String family,
  required String category,
  required String subcategory,
  String title = 'Synthetic Item',
  Map<String, dynamic> ext = const {},
  List<UnifiedVariant> variants = const [],
  List<UnifiedOffer> offers = const [],
  List<UnifiedLookComponent> components = const [],
}) {
  return UnifiedCatalogueEntry(
    id: '00000000-0000-0000-0000-000000000001',
    collectionCode: code,
    contentFamily: family,
    primaryCategory: category,
    primarySubcategory: subcategory,
    title: title,
    shortDescription: 'Synthetic VC-05 test description for template checks.',
    secondaryTags: const ['vc05'],
    extensionPayload: ext,
    media: const [],
    variants: variants,
    offers: offers,
    lookComponents: components,
    knowledgeMappings: const [],
  );
}

void main() {
  test('all 14 VC-02G templateKind mappings resolve accurately', () {
    final cases = <(String, String, String, String)>[
      ('A', 'Clothing', 'Shirts', 'clothing'),
      ('A', 'Footwear', 'Sneakers', 'footwear'),
      ('A', 'Accessories', 'Watches', 'accessory'),
      ('B', 'Hairstyles', 'Short', 'hairstyle'),
      ('B', 'Beard and grooming', 'Beard styles', 'beard_reference'),
      ('A', 'Beard and grooming', 'Grooming products and tools', 'grooming_product'),
      ('D', 'Beard and grooming', 'Grooming routines', 'grooming_routine'),
      ('C', 'Complete outfits', 'Office and interview', 'complete_outfit'),
      ('C', 'Hairstyles', 'Hair and beard combinations', 'hair_beard_combo'),
      ('B', 'Appearance education and trends', 'Color palettes', 'color_palette'),
      ('B', 'Appearance education and trends', 'Fashion aesthetics', 'aesthetic'),
      ('D', 'Appearance education and trends', 'Face education', 'appearance_education'),
      ('D', 'Appearance education and trends', 'Practical styling guides', 'styling_guide'),
      ('E', 'Appearance education and trends', 'Trend references', 'trend_observation'),
    ];
    for (final c in cases) {
      final e = _entry(code: 'T-${c.$4}', family: c.$1, category: c.$2, subcategory: c.$3);
      expect(e.templateKind, c.$4, reason: '${c.$2} / ${c.$3}');
    }
  });

  test('SavedLookItem parses DEC-079 availability, suppression, and identity fields', () {
    final avail = SavedLookItem.fromJson({
      'id': '11111111-1111-1111-1111-111111111111',
      'lookId': null,
      'title': 'Authoritative Title',
      'sourceContext': 'outfit',
      'availabilityStatus': 'available',
      'createdAt': '2026-12-29T00:00:00Z',
      'snapshot': {
        'kind': 'unified_catalogue',
        'look_id': 'catalogue:VC05-A1',
        'catalogue_id': '22222222-2222-2222-2222-222222222222',
        'collection_code': 'VC05-A1',
      },
    });
    expect(avail.isUnavailable, isFalse);
    expect(avail.isContentSuppressed, isFalse);
    expect(avail.effectiveCatalogueLookId, 'catalogue:VC05-A1');
    expect(avail.catalogueId, '22222222-2222-2222-2222-222222222222');
    expect(avail.collectionCode, 'VC05-A1');
    expect(avail.toJson()['availabilityStatus'], 'available');

    final suppressed = SavedLookItem.fromJson({
      'id': '33333333-3333-3333-3333-333333333333',
      'lookId': null,
      'title': 'Removed due to rights review',
      'sourceContext': 'outfit',
      'availabilityStatus': 'unavailable',
      'unavailableReason': 'rights_takedown',
      'createdAt': '2026-12-29T00:00:00Z',
      'snapshot': {
        'kind': 'unified_catalogue',
        'look_id': 'catalogue:VC05-R1',
        'collection_code': 'VC05-R1',
        'content_suppressed': true,
      },
    });
    expect(suppressed.isUnavailable, isTrue);
    expect(suppressed.isContentSuppressed, isTrue);
    expect(suppressed.unavailableMessage, contains('rights review'));
    expect(suppressed.toJson()['unavailableReason'], 'rights_takedown');
  });

  testWidgets('SavedLookDetailsScreen suppresses restricted content and keeps remove action', (tester) async {
    final look = SavedLookItem.fromJson({
      'id': '44444444-4444-4444-4444-444444444444',
      'title': 'Secret Restricted Title',
      'sourceContext': 'outfit',
      'availabilityStatus': 'unavailable',
      'unavailableReason': 'rights_takedown',
      'createdAt': '2026-12-29T00:00:00Z',
      'snapshot': {
        'kind': 'unified_catalogue',
        'look_id': 'catalogue:VC05-HIDE',
        'collection_code': 'VC05-HIDE',
        'content_suppressed': true,
      },
    });
    await tester.pumpWidget(MaterialApp(home: SavedLookDetailsScreen(look: look)));
    await tester.pumpAndSettle();
    expect(find.text('Removed due to rights review'), findsOneWidget);
    expect(find.text('Secret Restricted Title'), findsNothing);
    expect(find.text('Remove from Saved'), findsOneWidget);
    expect(find.text('Ref: VC05-HIDE'), findsOneWidget);
  });

  testWidgets('all 14 detail templates render structured content without errors', (tester) async {
    final templates = <UnifiedCatalogueEntry>[
      _entry(code: 'T01', family: 'A', category: 'Clothing', subcategory: 'Shirts', title: 'Oxford Shirt', variants: const [UnifiedVariant(id: 'v1', size: 'M', color: 'White')], offers: const [UnifiedOffer(id: 'o1', retailerName: 'Store A', price: 1499, currency: 'INR', inStock: true, freshnessStatus: 'fresh')]),
      _entry(code: 'T02', family: 'A', category: 'Footwear', subcategory: 'Sneakers', title: 'Low Sneaker', variants: const [UnifiedVariant(id: 'v2', size: '9', color: 'White')]),
      _entry(code: 'T03', family: 'A', category: 'Accessories', subcategory: 'Watches', title: 'Field Watch', variants: const [UnifiedVariant(id: 'v3', size: '38mm', color: 'Silver')]),
      _entry(code: 'T04', family: 'B', category: 'Hairstyles', subcategory: 'Short', title: 'Textured Crop', ext: const {'app_barber_instructions': ['Low taper on sides']}),
      _entry(code: 'T05', family: 'B', category: 'Beard and grooming', subcategory: 'Beard styles', title: 'Short Stubble', ext: const {'app_barber_instructions': ['Keep 3mm guard']}),
      _entry(code: 'T06', family: 'A', category: 'Beard and grooming', subcategory: 'Grooming products and tools', title: 'Beard Oil', variants: const [UnifiedVariant(id: 'v6', size: '30ml', color: 'Clear')]),
      _entry(code: 'T07', family: 'D', category: 'Beard and grooming', subcategory: 'Grooming routines', title: 'Morning Routine', ext: const {'edu_steps': ['Cleanse gently', 'Moisturize']}),
      _entry(code: 'T08', family: 'C', category: 'Complete outfits', subcategory: 'Office and interview', title: 'Interview Look', components: const [UnifiedLookComponent(slotName: 'top', isRequired: true, componentTitle: 'Oxford Shirt')]),
      _entry(code: 'T09', family: 'C', category: 'Hairstyles', subcategory: 'Hair and beard combinations', title: 'Crop + Stubble', components: const [UnifiedLookComponent(slotName: 'hair', isRequired: true, componentTitle: 'Textured Crop')], ext: const {'app_barber_instructions': ['Blend sideburns']}),
      _entry(code: 'T10', family: 'B', category: 'Appearance education and trends', subcategory: 'Color palettes', title: 'Warm Neutral Palette', ext: const {'app_palette_hex_swatches': ['#1F2937', '#B45309', '#F3F4F6']}),
      _entry(code: 'T11', family: 'B', category: 'Appearance education and trends', subcategory: 'Fashion aesthetics', title: 'Smart Minimal'),
      _entry(code: 'T12', family: 'D', category: 'Appearance education and trends', subcategory: 'Face education', title: 'Neckline Basics', ext: const {'edu_do_list': ['Balance collar'], 'edu_dont_list': ['Over-tight fit']}),
      _entry(code: 'T13', family: 'D', category: 'Appearance education and trends', subcategory: 'Practical styling guides', title: 'Layering Guide', ext: const {'edu_steps': ['Start breathable']}),
      _entry(code: 'T14', family: 'E', category: 'Appearance education and trends', subcategory: 'Trend references', title: 'Relaxed Tailoring'),
    ];
    final client = UnifiedCatalogueClient(baseUrl: 'http://127.0.0.1:1');
    addTearDown(client.dispose);
    for (final entry in templates) {
      await tester.pumpWidget(
        MaterialApp(
          home: UnifiedCatalogueDetailScreen(
            key: ValueKey(entry.collectionCode),
            entry: entry,
            client: client,
            onSave: () {},
            onAskStylist: (_) {},
            onRecreateLook: entry.templateKind == 'complete_outfit' ? () {} : null,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text(entry.title), findsOneWidget);
      if (entry.templateKind == 'complete_outfit') {
        await tester.scrollUntilVisible(
          find.text('Recreate Look'),
          200,
          scrollable: find.byType(Scrollable).first,
        );
        expect(find.text('Recreate Look'), findsOneWidget);
      }
      if (entry.templateKind == 'trend_observation') {
        await tester.scrollUntilVisible(
          find.textContaining('Editorial observation only'),
          200,
          scrollable: find.byType(Scrollable).first,
        );
        expect(find.textContaining('Editorial observation only'), findsOneWidget);
      }
      expect(tester.takeException(), isNull, reason: 'Template ${entry.collectionCode} (${entry.templateKind})');
    }
  });

  for (final width in <double>[320, 360, 390, 430, 480]) {
    testWidgets('UnifiedCatalogueDetailScreen renders cleanly at ${width.toInt()}px', (tester) async {
      tester.view.physicalSize = Size(width, 900);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });
      final entry = _entry(
        code: 'VC05-TRD',
        family: 'E',
        category: 'Appearance education and trends',
        subcategory: 'Trend references',
        title: 'A Very Long Representative Trend Title For Narrow Mobile Layout Checks',
        ext: const {
          'app_palette_hex_swatches': ['#111827', '#D97706', '#F3F4F6'],
          'app_barber_instructions': ['Low taper fade on sides'],
        },
        variants: const [UnifiedVariant(id: 'v1', size: 'M', color: 'Navy')],
        offers: const [
          UnifiedOffer(
            id: 'o1',
            retailerName: 'Synthetic Store',
            price: 1299,
            currency: 'INR',
            inStock: true,
            freshnessStatus: 'fresh',
          ),
        ],
      );
      final client = UnifiedCatalogueClient(baseUrl: 'http://127.0.0.1:1');
      addTearDown(client.dispose);
      await tester.pumpWidget(
        MaterialApp(
          home: UnifiedCatalogueDetailScreen(
            entry: entry,
            client: client,
            onSave: () {},
            onAskStylist: (_) {},
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.textContaining('Editorial observation only'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.pumpAndSettle();
      expect(find.textContaining('Editorial observation only'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }

  for (final scale in <double>[1.0, 1.3, 1.65, 2.0]) {
    testWidgets('UnifiedCatalogueCardSection error state does not overflow at 320px / ${scale}x', (tester) async {
      tester.view.physicalSize = const Size(320, 800);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });
      final client = _FailingUnifiedCatalogueClient();
      addTearDown(client.dispose);
      await tester.pumpWidget(
        MaterialApp(
          home: MediaQuery(
            data: MediaQueryData(textScaler: TextScaler.linear(scale)),
            child: Scaffold(
              body: UnifiedCatalogueCardSection(
                category: Category.clothing,
                client: client,
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Could not load catalogue.'), findsOneWidget);
      expect(find.text('Retry'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}
