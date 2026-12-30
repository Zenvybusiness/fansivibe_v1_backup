import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/discover/data/unified_catalogue_client.dart';

void main() {
  test('mediaForVariant returns exact variant media, falls back to shared, never leaks other variants', () {
    final entry = UnifiedCatalogueEntry.fromJson({
      'id': 'e1',
      'collection_code': 'WP02-1',
      'content_family': 'A',
      'primary_category': 'Clothing',
      'primary_subcategory': 'Shirts',
      'title': 'Oxford Shirt',
      'short_description': 'Three-color test fixture.',
      'media': [
        {'id': 'shared', 'asset_role': 'detail', 'sort_order': 0, 'content_type': 'image/png', 'variant_id': null},
        {'id': 'w1', 'asset_role': 'primary', 'sort_order': 1, 'content_type': 'image/png', 'variant_id': 'v_white'},
        {'id': 'n1', 'asset_role': 'front', 'sort_order': 2, 'content_type': 'image/png', 'variant_id': 'v_navy'},
      ],
      'variants': [
        {'id': 'v_white', 'color': 'White', 'size': 'M'},
        {'id': 'v_navy', 'color': 'Navy', 'size': 'M'},
        {'id': 'v_olive', 'color': 'Olive', 'size': 'M'},
      ],
    });

    expect(entry.mediaForVariant('v_white').map((m) => m.id), ['w1']);
    expect(entry.mediaForVariant('v_navy').map((m) => m.id), ['n1']);
    // Olive has no exclusive images -> shared ONLY (never w1 or n1)
    expect(entry.mediaForVariant('v_olive').map((m) => m.id), ['shared']);
    expect(entry.mediaForVariant(null).map((m) => m.id), ['shared']);
  });
}
