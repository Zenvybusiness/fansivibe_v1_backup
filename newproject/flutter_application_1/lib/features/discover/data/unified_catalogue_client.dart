import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Media asset attached to a published unified catalogue entry.
class UnifiedMediaAsset {
  const UnifiedMediaAsset({
    required this.id,
    required this.assetRole,
    required this.sortOrder,
    required this.contentType,
    this.variantId,
    this.viewRole,
    this.pixelWidth,
    this.pixelHeight,
    this.altText,
    this.url,
    this.thumbnailUrl,
    this.attributionText,
  });

  factory UnifiedMediaAsset.fromJson(Map<String, dynamic> json) {
    final prov = json['provenance'];
    return UnifiedMediaAsset(
      id: (json['id'] ?? '').toString(),
      assetRole: (json['asset_role'] ?? 'primary').toString(),
      sortOrder: (json['sort_order'] as num?)?.toInt() ?? 0,
      contentType: (json['content_type'] ?? '').toString(),
      variantId: json['variant_id'] as String?,
      viewRole: json['view_role'] as String?,
      pixelWidth: (json['pixel_width'] as num?)?.toInt(),
      pixelHeight: (json['pixel_height'] as num?)?.toInt(),
      altText: json['alt_text'] as String?,
      url: json['url'] as String?,
      thumbnailUrl: json['thumbnail_url'] as String?,
      attributionText: prov is Map<String, dynamic>
          ? prov['attribution_text'] as String?
          : null,
    );
  }

  final String id;
  final String assetRole;
  final int sortOrder;
  final String contentType;
  final String? variantId;
  final String? viewRole;
  final int? pixelWidth;
  final int? pixelHeight;
  final String? altText;
  final String? url;
  final String? thumbnailUrl;
  final String? attributionText;
}

class UnifiedVariant {
  const UnifiedVariant({required this.id, this.sku, this.size, this.color});

  factory UnifiedVariant.fromJson(Map<String, dynamic> json) => UnifiedVariant(
    id: (json['id'] ?? '').toString(),
    sku: json['sku'] as String?,
    size: json['size'] as String?,
    color: json['color'] as String?,
  );

  final String id;
  final String? sku;
  final String? size;
  final String? color;
}

class UnifiedOffer {
  const UnifiedOffer({
    required this.id,
    this.variantId,
    this.retailerName,
    this.productUrl,
    this.price,
    this.originalPrice,
    required this.currency,
    required this.inStock,
    required this.freshnessStatus,
    this.freshnessWarning,
    this.includeInPriceComparison = false,
  });

  factory UnifiedOffer.fromJson(Map<String, dynamic> json) => UnifiedOffer(
    id: (json['id'] ?? '').toString(),
    variantId: json['variant_id'] as String?,
    retailerName: (json['retailer_name'] ?? json['retailer_slug']) as String?,
    productUrl: (json['customer_eligible'] == false)
        ? null
        : (json['buy_url'] as String? ?? json['product_url'] as String?),
    price: (json['price'] as num?)?.toDouble(),
    originalPrice: (json['original_price'] as num?)?.toDouble(),
    currency: (json['currency'] ?? 'INR').toString(),
    inStock: json['in_stock'] == true,
    freshnessStatus: (json['freshness_status'] ?? 'unverified').toString(),
    freshnessWarning: json['freshness_warning'] as String?,
    includeInPriceComparison: json['include_in_price_comparison'] == true,
  );

  final String id;
  final String? variantId;
  final String? retailerName;
  final String? productUrl;
  final double? price;
  final double? originalPrice;
  final String currency;
  final bool inStock;
  final String freshnessStatus;
  final String? freshnessWarning;
  final bool includeInPriceComparison;
}

class UnifiedLookComponent {
  const UnifiedLookComponent({
    required this.slotName,
    required this.isRequired,
    this.componentEntryId,
    this.componentCollectionCode,
    this.componentTitle,
  });

  factory UnifiedLookComponent.fromJson(Map<String, dynamic> json) =>
      UnifiedLookComponent(
        slotName: (json['slot_name'] ?? '').toString(),
        isRequired: json['is_required'] != false,
        componentEntryId: json['component_entry_id'] as String?,
        componentCollectionCode: json['component_collection_code'] as String?,
        componentTitle: json['component_title'] as String?,
      );

  final String slotName;
  final bool isRequired;
  final String? componentEntryId;
  final String? componentCollectionCode;
  final String? componentTitle;
}

class UnifiedKnowledgeRef {
  const UnifiedKnowledgeRef({
    required this.docId,
    required this.label,
    required this.mappingRole,
    required this.customerEligible,
  });

  factory UnifiedKnowledgeRef.fromJson(Map<String, dynamic> json) =>
      UnifiedKnowledgeRef(
        docId: (json['canonical_doc_id'] ?? '').toString(),
        label: (json['label'] ?? '').toString(),
        mappingRole: (json['mapping_role'] ?? 'primary').toString(),
        customerEligible: json['customer_eligible'] == true,
      );

  final String docId;
  final String label;
  final String mappingRole;
  final bool customerEligible;
}

/// Customer-safe published entry from `GET /v1/catalogue` (VC-05A).
class UnifiedCatalogueEntry {
  const UnifiedCatalogueEntry({
    required this.id,
    required this.collectionCode,
    required this.contentFamily,
    required this.primaryCategory,
    required this.primarySubcategory,
    required this.title,
    this.subtitle,
    required this.shortDescription,
    required this.secondaryTags,
    required this.extensionPayload,
    required this.media,
    required this.variants,
    required this.offers,
    required this.lookComponents,
    required this.knowledgeMappings,
    this.demandSignalAvailable = false,
  });

  factory UnifiedCatalogueEntry.fromJson(Map<String, dynamic> json) {
    final ext = json['extension_payload'];
    return UnifiedCatalogueEntry(
      id: (json['id'] ?? '').toString(),
      collectionCode: (json['collection_code'] ?? '').toString(),
      contentFamily: (json['content_family'] ?? '').toString(),
      primaryCategory: (json['primary_category'] ?? '').toString(),
      primarySubcategory: (json['primary_subcategory'] ?? '').toString(),
      title: (json['title'] ?? '').toString(),
      subtitle: json['subtitle'] as String?,
      shortDescription: (json['short_description'] ?? '').toString(),
      secondaryTags: (json['secondary_tags'] is List)
          ? (json['secondary_tags'] as List)
                .map((e) => e.toString())
                .toList(growable: false)
          : const <String>[],
      extensionPayload: ext is Map<String, dynamic>
          ? ext
          : const <String, dynamic>{},
      media: (json['media'] is List)
          ? ((json['media'] as List)
                .map(
                  (m) => UnifiedMediaAsset.fromJson(m as Map<String, dynamic>),
                )
                .toList()
              ..sort((a, b) => a.sortOrder.compareTo(b.sortOrder)))
          : const <UnifiedMediaAsset>[],
      variants: (json['variants'] is List)
          ? (json['variants'] as List)
                .map((v) => UnifiedVariant.fromJson(v as Map<String, dynamic>))
                .toList(growable: false)
          : const <UnifiedVariant>[],
      offers: (json['offers'] is List)
          ? (json['offers'] as List)
                .map((o) => UnifiedOffer.fromJson(o as Map<String, dynamic>))
                .toList(growable: false)
          : const <UnifiedOffer>[],
      lookComponents: (json['look_components'] is List)
          ? (json['look_components'] as List)
                .map(
                  (c) =>
                      UnifiedLookComponent.fromJson(c as Map<String, dynamic>),
                )
                .toList(growable: false)
          : const <UnifiedLookComponent>[],
      knowledgeMappings: (json['knowledge_mappings'] is List)
          ? (json['knowledge_mappings'] as List)
                .map(
                  (k) =>
                      UnifiedKnowledgeRef.fromJson(k as Map<String, dynamic>),
                )
                .where((k) => k.customerEligible)
                .toList(growable: false)
          : const <UnifiedKnowledgeRef>[],
      demandSignalAvailable: json['demand_signal_available'] == true,
    );
  }

  final String id;
  final String collectionCode;
  final String contentFamily;
  final String primaryCategory;
  final String primarySubcategory;
  final String title;
  final String? subtitle;
  final String shortDescription;
  final List<String> secondaryTags;
  final Map<String, dynamic> extensionPayload;
  final List<UnifiedMediaAsset> media;
  final List<UnifiedVariant> variants;
  final List<UnifiedOffer> offers;
  final List<UnifiedLookComponent> lookComponents;
  final List<UnifiedKnowledgeRef> knowledgeMappings;
  final bool demandSignalAvailable;

  UnifiedMediaAsset? get primaryMedia => media.isNotEmpty ? media.first : null;

  /// Deterministic variant-aware gallery: returns only the selected variant's
  /// images when present, falling back to shared product images (variantId == null).
  /// Never exposes another variant's exclusive images.
  List<UnifiedMediaAsset> mediaForVariant(String? variantId) {
    if (variantId == null || variantId.isEmpty) {
      final shared = media
          .where((m) => m.variantId == null)
          .toList(growable: false);
      return shared.isNotEmpty ? shared : media;
    }
    final exact = media
        .where((m) => m.variantId == variantId)
        .toList(growable: false);
    if (exact.isNotEmpty) return exact;
    return media.where((m) => m.variantId == null).toList(growable: false);
  }

  /// Resolves one of the 14 VC-02G template identifiers without per-product code.
  String get templateKind {
    switch (primarySubcategory) {
      case 'Color palettes':
        return 'color_palette';
      case 'Fashion aesthetics':
        return 'aesthetic';
      case 'Face education':
      case 'Body fit and silhouette':
        return 'appearance_education';
      case 'Practical styling guides':
      case 'Occasion and lifestyle guides':
        return 'styling_guide';
      case 'Trend references':
        return 'trend_observation';
      case 'Hair and beard combinations':
        return 'hair_beard_combo';
      case 'Grooming routines':
        return 'grooming_routine';
      case 'Grooming products and tools':
        return 'grooming_product';
      case 'Beard styles':
      case 'Moustache styles':
        return 'beard_reference';
    }
    switch (primaryCategory) {
      case 'Clothing':
        return 'clothing';
      case 'Footwear':
        return 'footwear';
      case 'Accessories':
        return 'accessory';
      case 'Hairstyles':
        return 'hairstyle';
      case 'Complete outfits':
        return 'complete_outfit';
      default:
        return 'styling_guide';
    }
  }
}

enum UnifiedCatalogueFailure { notFound, unauthorized, networkError, unknown }

class UnifiedCatalogueResult<T> {
  const UnifiedCatalogueResult._({this.data, this.failure});
  const UnifiedCatalogueResult.success(T data) : this._(data: data);
  const UnifiedCatalogueResult.failure(UnifiedCatalogueFailure failure)
    : this._(failure: failure);

  final T? data;
  final UnifiedCatalogueFailure? failure;
  bool get isSuccess => data != null && failure == null;
}

class _CacheEntry<T> {
  _CacheEntry(this.value, this.storedAt);
  final T value;
  final DateTime storedAt;
}

/// Customer-only HTTP client for `/v1/catalogue` with 2-minute TTL caching.
class UnifiedCatalogueClient {
  UnifiedCatalogueClient({
    http.Client? httpClient,
    String? baseUrl,
    this.cacheTtl = const Duration(minutes: 2),
  }) : _client = httpClient ?? http.Client(),
       _baseUrl = (baseUrl ?? AppConfig.resolvedApiBaseUrl).replaceAll(
         RegExp(r'/$'),
         '',
       );

  final http.Client _client;
  final String _baseUrl;
  final Duration cacheTtl;
  final Map<String, _CacheEntry<List<UnifiedCatalogueEntry>>> _listCache = {};

  void invalidateCache() => _listCache.clear();

  void dispose() => _client.close();

  String resolveMediaUrl(String relativeOrAbsolute) {
    if (relativeOrAbsolute.startsWith('http://') ||
        relativeOrAbsolute.startsWith('https://')) {
      return relativeOrAbsolute;
    }
    return '$_baseUrl$relativeOrAbsolute';
  }

  Future<UnifiedCatalogueResult<List<UnifiedCatalogueEntry>>> listEntries({
    String? family,
    String? category,
    String? subcategory,
    String? query,
    int limit = 20,
    int offset = 0,
    bool forceRefresh = false,
  }) async {
    final params = <String, String>{'limit': limit.toString()};
    if (offset > 0) params['offset'] = offset.toString();
    if (family != null && family.isNotEmpty) params['family'] = family;
    if (category != null && category.isNotEmpty) params['category'] = category;
    if (subcategory != null && subcategory.isNotEmpty) {
      params['subcategory'] = subcategory;
    }
    if (query != null && query.trim().isNotEmpty) params['q'] = query.trim();

    final cacheKey = params.entries.map((e) => '${e.key}=${e.value}').join('&');
    if (!forceRefresh) {
      final cached = _listCache[cacheKey];
      if (cached != null &&
          DateTime.now().difference(cached.storedAt) < cacheTtl) {
        return UnifiedCatalogueResult.success(cached.value);
      }
    }

    try {
      final uri = Uri.parse(
        '$_baseUrl/v1/catalogue',
      ).replace(queryParameters: params);
      final resp = await _client.get(uri).timeout(const Duration(seconds: 12));
      if (resp.statusCode == 200) {
        final decoded = jsonDecode(resp.body) as Map<String, dynamic>;
        final rawItems = (decoded['items'] as List?) ?? const [];
        final items = rawItems
            .map(
              (e) => UnifiedCatalogueEntry.fromJson(e as Map<String, dynamic>),
            )
            .toList(growable: false);
        _listCache[cacheKey] = _CacheEntry(items, DateTime.now());
        return UnifiedCatalogueResult.success(items);
      }
      return const UnifiedCatalogueResult.failure(
        UnifiedCatalogueFailure.unknown,
      );
    } on Exception catch (e) {
      debugPrint('UnifiedCatalogueClient.listEntries error: $e');
      return const UnifiedCatalogueResult.failure(
        UnifiedCatalogueFailure.networkError,
      );
    }
  }

  Future<UnifiedCatalogueResult<UnifiedCatalogueEntry>> getEntry(
    String idOrCode,
  ) async {
    try {
      final uri = Uri.parse('$_baseUrl/v1/catalogue/$idOrCode');
      final resp = await _client.get(uri).timeout(const Duration(seconds: 12));
      if (resp.statusCode == 200) {
        return UnifiedCatalogueResult.success(
          UnifiedCatalogueEntry.fromJson(
            jsonDecode(resp.body) as Map<String, dynamic>,
          ),
        );
      }
      if (resp.statusCode == 404) {
        return const UnifiedCatalogueResult.failure(
          UnifiedCatalogueFailure.notFound,
        );
      }
      return const UnifiedCatalogueResult.failure(
        UnifiedCatalogueFailure.unknown,
      );
    } on Exception {
      return const UnifiedCatalogueResult.failure(
        UnifiedCatalogueFailure.networkError,
      );
    }
  }

  Future<Map<String, dynamic>?> resolveStylistContext({
    required String idOrCode,
    required String question,
    String? selectedVariantId,
  }) async {
    try {
      final uri = Uri.parse('$_baseUrl/v1/catalogue/$idOrCode/stylist-context');
      final resp = await _client
          .post(
            uri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({
              'question': question,
              if (selectedVariantId != null)
                'selected_variant_id': selectedVariantId,
            }),
          )
          .timeout(const Duration(seconds: 12));
      if (resp.statusCode == 200) {
        return jsonDecode(resp.body) as Map<String, dynamic>;
      }
      return null;
    } on Exception {
      return null;
    }
  }

  Future<Map<String, dynamic>?> getWardrobeMatch(String idOrCode) async {
    final token = AuthSession.token;
    if (!AuthSession.isAuthenticated || token == null || token.isEmpty) {
      return null;
    }
    final epoch = AuthSession.authVersion.value;
    try {
      final uri = Uri.parse('$_baseUrl/v1/catalogue/$idOrCode/wardrobe-match');
      final resp = await _client
          .get(uri, headers: {'Authorization': 'Bearer $token'})
          .timeout(const Duration(seconds: 12));
      if (epoch != AuthSession.authVersion.value ||
          token != AuthSession.token) {
        return null;
      }
      AuthSession.noteStatus(resp.statusCode);
      if (resp.statusCode == 200) {
        return jsonDecode(resp.body) as Map<String, dynamic>;
      }
      return null;
    } on Exception {
      return null;
    }
  }
}
