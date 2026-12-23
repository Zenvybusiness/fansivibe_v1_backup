import 'dart:async';
import 'dart:typed_data';

import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeInsightData, WardrobeItemData;

/// Maps an API [WardrobeItem] DTO to the UI-facing [WardrobeItemData] model.
/// This is the single controlled location for API ↔ domain model mapping.
///
/// The backend `imageRef` passes through verbatim (null unless the backend
/// returned one) — dropping it is what lost analyzed photos before. The
/// renderable bytes are overlaid separately from the on-device mirror.
WardrobeItemData mapItemDtoToUi(WardrobeItem item) => WardrobeItemData(
  id: item.id,
  name: item.name,
  category: item.category,
  color: item.color,
  material: item.material,
  isFavorite: item.isFavorite,
  fit: item.fit,
  fitConfidence: item.fitConfidence,
  sourceRunId: item.sourceRunId ?? item.imageRef?.sourceRunId,
  candidateId: item.candidateId ?? item.imageRef?.candidateId,
  extractionConfidence:
      item.extractionConfidence ?? item.imageRef?.extractionConfidence,
  attributes: item.attributes,
  secondaryCategories: item.secondaryCategories,
  imageRef: item.imageRef,
  imageUrl: item.imageUrl ?? item.imageRef?.downloadUrl ?? item.imageRef?.url,
  createdAt: item.createdAt,
  updatedAt: item.updatedAt,
);

/// Maps a backend [WardrobeInsight] DTO to the UI-facing [WardrobeInsightData].
/// The backend-provided title/insight/action pass through verbatim — Flutter
/// never reconstructs insight text. Visual identity (icon/accent) reuses the
/// established insight-card styling.
WardrobeInsightData mapInsightDtoToUi(WardrobeInsight insight) =>
    WardrobeInsightData(
      title: insight.title,
      insight: insight.insight,
      iconName: 'lightbulb_outline_rounded',
      accentColor: 0xFFC5A059,
      actionLabel: insight.action,
    );

/// Maps a backend [WearSummary] DTO to UI-facing [WardrobeInsightData]
/// copy following the accepted §10.5 rules (DEC-012, STEP 17.4).
///
/// Returns null when there is no usable wear history (`totalWears == 0`)
/// so the caller renders nothing — no claim beats an ungrounded one.
/// Otherwise counts-only sentences: logged totals, 30-day recency,
/// most/least-worn with ties named, unworn counts, and the top category.
/// Never item names (the summary carries backend UUIDs only, and UUIDs
/// are never user-facing prose), never favorites/saves/recommendations
/// inference, never banned language ("never wear", "neglected",
/// "should", "need", "balanced", rotation judgments). `actionLabel` is
/// always null so no CTA — and no dead navigation — is ever rendered.
WardrobeInsightData? mapWearSummaryToUi(WearSummary summary) {
  if (summary.totalWears == 0) return null;
  final parts = <String>[];
  final itemCount = summary.wearCounts.length;
  parts.add(
    'Logged ${summary.totalWears} '
    '${_plural(summary.totalWears, 'wear', 'wears')} '
    'across $itemCount ${_plural(itemCount, 'item', 'items')}.',
  );
  if (summary.recentlyWornItemIds.isNotEmpty) {
    final n = summary.recentlyWornItemIds.length;
    parts.add('$n ${_plural(n, 'item', 'items')} worn in the last 30 days.');
  }
  if (summary.mostWornItemIds.isNotEmpty) {
    final top = summary.wearCounts[summary.mostWornItemIds.first] ?? 0;
    final n = summary.mostWornItemIds.length;
    parts.add(
      'Most-worn: $n ${_plural(n, 'item', 'items')} at $top '
      '${_plural(top, 'wear', 'wears')}'
      '${n > 1 ? ' (tied)' : ''}.',
    );
  }
  if (summary.leastWornItemIds.isNotEmpty) {
    final floor = summary.wearCounts[summary.leastWornItemIds.first] ?? 0;
    final n = summary.leastWornItemIds.length;
    parts.add(
      'Least-worn: $n ${_plural(n, 'item', 'items')} at $floor '
      '${_plural(floor, 'wear', 'wears')}'
      '${n > 1 ? ' (tied)' : ''}.',
    );
  }
  if (summary.unwornItemIds.isNotEmpty) {
    final n = summary.unwornItemIds.length;
    parts.add('$n ${_plural(n, 'item', 'items')} not logged yet.');
  }
  final topCategory = _topCategoryLine(
    summary.wearsByCategory,
    summary.totalWears,
  );
  if (topCategory.isNotEmpty) parts.add(topCategory);
  return WardrobeInsightData(
    title: 'Wear Summary',
    insight: parts.join(' '),
    iconName: 'insights_rounded',
    accentColor: 0xFFC5A059,
  );
}

String _plural(int n, String one, String many) => n == 1 ? one : many;

/// Counts-only top-category line, or empty when nothing is logged.
/// Ties are named; single winners are stated as facts, never judgments.
String _topCategoryLine(Map<String, int> byCategory, int total) {
  if (byCategory.isEmpty || total == 0) return '';
  var peak = 0;
  for (final count in byCategory.values) {
    if (count > peak) peak = count;
  }
  if (peak == 0) return '';
  final tops = [
    for (final entry in byCategory.entries)
      if (entry.value == peak) entry.key,
  ]..sort();
  if (tops.length == 1) {
    return 'Most logged category: ${tops.single} ($peak of $total wears).';
  }
  return 'Most logged categories (tied): ${tops.join(', ')} '
      '($peak of $total wears each).';
}

/// Normalizes a UI display value to a backend vocabulary code.
///
/// Backend `wardrobe_categories`/`colors`/`materials` are lowercase
/// snake_case (`light_blue`); the add-item UI offers display labels
/// (`Light Blue`). Already-canonical codes pass through unchanged.
String _vocabCode(String value) {
  final clean = value.trim().toLowerCase().replaceAll(RegExp(r'\s+'), '_');
  // Only spelling and category aliases preserve meaning. Unsupported colors
  // must be explicitly selected from the server vocabulary by the customer.
  const aliases = {'gray': 'grey', 'shoes': 'footwear', 'layers': 'outerwear'};
  return aliases[clean] ?? clean;
}

/// Abstract contract for wardrobe data operations.
///
/// The [WardrobeRepository] becomes the single abstraction used by the feature,
/// backed by the [WardrobeClient] API as the single source of truth.
/// There is deliberately NO mock fallback — missing or unavailable data
/// propagates truthfully to the UI.
/// Optional capability: repositories backed by an account API can preview
/// the saved-outfit and wear impact of deleting a garment. A repository that
/// does not implement it reports "unavailable", never zero.
abstract class WardrobeDeletionImpactSource {
  Future<Map<String, dynamic>?> getDeletionImpact({required String itemId});
}

/// Optional capability: repositories that can persist reviewed garment
/// attributes and overlapping classifications. Callers fall back to an
/// explicit "unavailable" state when a repository does not implement it.
abstract class WardrobeAttributeStore {
  Future<WardrobeItemData?> updateGarmentMetadata({
    required String itemId,
    Map<String, dynamic>? attributes,
    List<String>? secondaryCategories,
    bool clearAttributes = false,
    bool clearSecondaryCategories = false,
  });
}

abstract class WardrobeRepository {
  /// Returns the current list of wardrobe items, filtered and paginated.
  /// API is the primary source; propagates errors when unreachable.
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  });

  /// Gets a single wardrobe item by ID.
  /// API is the primary source; returns null when unreachable or not found.
  Future<WardrobeItemData?> getItem({required String itemId});

  /// Creates a new wardrobe item.
  /// API is the primary source; [WardrobeMockData] is updated only on success
  /// to prevent accidental data loss on failure.
  Future<WardrobeItemData?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
  });

  /// Partially updates a wardrobe item.
  /// API is the primary source; [WardrobeMockData] is updated only on success
  /// to prevent accidental data loss on failure.
  Future<WardrobeItemData?> updateItem({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool? isFavorite,
    String? fit,
    double? fitConfidence,
  });

  /// Deletes a wardrobe item.
  /// API is the primary source; [WardrobeMockData] is updated only on success
  /// to prevent accidental data loss on failure.
  Future<bool?> deleteItem({required String itemId});

  /// Returns the live backend wardrobe insight, or null when there is none.
  ///
  /// The backend response is canonical: on success its title/insight render
  /// verbatim. There is deliberately NO mock fallback here — the static
  /// [WardrobeInsightData.mock] text ("8+ combinations", "lightweight
  /// jacket") is fabricated advice the backend never provided, so a 204
  /// (empty wardrobe), an unreachable backend, or any error all yield null
  /// and the caller hides the insight card instead of inventing one.
  Future<WardrobeInsightData?> getInsight();

  /// Returns the live backend wear summary, or null when unavailable.
  ///
  /// Simple pass-through of `WardrobeClient.getWearSummary` (W-9): the
  /// backend `WearSummary` DTO is returned verbatim — UUID strings
  /// untouched, no local-ID reconciliation, no mock fallback. A 200 zero
  /// object (empty wardrobe / no history) passes through as-is; the
  /// caller (via `mapWearSummaryToUi`) renders no claim for it. Null
  /// means unavailable — hide the summary surface, never fabricate one.
  Future<WearSummary?> getWearSummary();

  /// Logs a wear event for backend wardrobe items via the live backend.
  ///
  /// There is deliberately NO mock fallback here — a fabricated wear
  /// success would corrupt real wear history, so any failure yields null
  /// and the caller must treat the wear as unlogged (safe to retry with
  /// the same idempotency key).
  Future<WearEventLogResponse?> logWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  });

  /// Logs an ensemble wear event for multiple genuine backend wardrobe items.
  ///
  /// Maps to `POST /v1/wardrobe/wears` (STEP 15.4B). All items share one
  /// durable ledger group (`wardrobe_wear_groups`) and individual event rows.
  /// Replay with the same idempotency key and same items returns the original
  /// group with `created == false` (HTTP 201). Returns null on validation,
  /// ownership, conflict, network, or server failure.
  Future<WearEventLogResponse?> logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) =>
      logWear(itemIds: itemIds, wornAt: wornAt, idempotencyKey: idempotencyKey);
}

/// Extension on [WardrobeRepository] to update item media without breaking test mocks.
extension WardrobeRepositoryMediaExtension on WardrobeRepository {
  Future<WardrobeItemData?> updateItemMedia({
    required String itemId,
    MediaRef? imageRef,
    bool clearImageRef = false,
  }) async {
    final self = this;
    if (self is WardrobeRepositoryImpl) {
      return self.updateItemMediaDirect(
        itemId: itemId,
        imageRef: imageRef,
        clearImageRef: clearImageRef,
      );
    }
    try {
      final dynamic dyn = self;
      final res = await dyn.updateItemMediaDirect(
        itemId: itemId,
        imageRef: imageRef,
        clearImageRef: clearImageRef,
      );
      if (res is WardrobeItemData?) {
        return res;
      }
    } on NoSuchMethodError {
      // Older repository implementations only expose updateItem.
    }
    return updateItem(itemId: itemId);
  }

  /// Updates metadata and/or media fields (including explicit clears) without
  /// breaking existing [WardrobeRepository] test mocks.
  Future<WardrobeItemData?> updateItemDetails({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool clearMaterial = false,
    bool? isFavorite,
    String? fit,
    bool clearFit = false,
    double? fitConfidence,
    MediaRef? imageRef,
    bool clearImageRef = false,
    Uint8List? imageBytes,
  }) async {
    final self = this;
    if (self is WardrobeRepositoryImpl) {
      return self.updateItemDetailsDirect(
        itemId: itemId,
        name: name,
        category: category,
        color: color,
        material: material,
        clearMaterial: clearMaterial,
        isFavorite: isFavorite,
        fit: fit,
        clearFit: clearFit,
        fitConfidence: fitConfidence,
        imageRef: imageRef,
        clearImageRef: clearImageRef,
      );
    }
    try {
      final dynamic dyn = self;
      final res = await dyn.updateItemDetailsDirect(
        itemId: itemId,
        name: name,
        category: category,
        color: color,
        material: material,
        clearMaterial: clearMaterial,
        isFavorite: isFavorite,
        fit: fit,
        clearFit: clearFit,
        fitConfidence: fitConfidence,
        imageRef: imageRef,
        clearImageRef: clearImageRef,
        imageBytes: imageBytes,
      );
      if (res is WardrobeItemData?) {
        return res;
      }
    } catch (_) {}
    return updateItem(
      itemId: itemId,
      name: name,
      category: category,
      color: color,
      material: material,
      isFavorite: isFavorite,
      fit: fit,
      fitConfidence: fitConfidence,
    );
  }
}

/// UUID v4 regex pattern for backend wardrobe ID verification.
final RegExp _backendUuidPattern = RegExp(
  r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-'
  r'[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
);

/// Concrete implementation of [WardrobeRepository] that uses the [WardrobeClient]
/// as the primary and authoritative data source with zero mock fallback.
///
/// API success → domain model (mapped from [WardrobeItem] DTO)
/// API failure → truthful failure propagation (throw on listItems, null on getItem)
class WardrobeRepositoryImpl
    implements
        WardrobeRepository,
        WardrobeDeletionImpactSource,
        WardrobeAttributeStore {
  final WardrobeClient _client;

  /// Creates a [WardrobeRepositoryImpl] with an optional [WardrobeClient] for testing.
  /// Without a client, uses the default [WardrobeClient].
  WardrobeRepositoryImpl({WardrobeClient? client})
    : _client = client ?? WardrobeClient();

  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 20,
  }) async {
    final apiResult = await _client.listItems(
      category: category,
      color: color,
      sortBy: sortBy,
      order: order,
      page: page,
      pageSize: pageSize,
    );

    if (apiResult != null) {
      // API responded (200), return its items even if empty
      return apiResult.items.map(mapItemDtoToUi).toList();
    }

    // Backend unreachable / failed: propagate failure so WardrobeScreen
    // can display its loading/error/retry UI. Never fall back to mock data.
    throw StateError('Wardrobe backend unavailable');
  }

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async {
    final account = WardrobeAccountScope.capture();
    final apiItem = await _client.getItem(itemId: itemId);
    if (!account.isCurrent) return null;

    if (apiItem != null) {
      return mapItemDtoToUi(apiItem);
    }

    // Backend unreachable or item not found: truthfully return null.
    // Never fall back to mock data.
    return null;
  }

  @override
  Future<WardrobeItemData?> createItem({
    required String name,
    required String category,
    required String color,
    String? material,
    MediaRef? imageRef,
    String? fit,
    double? fitConfidence,
  }) async {
    final account = WardrobeAccountScope.capture();
    final apiItem = await _client.createItem(
      name: name,
      category: _vocabCode(category),
      color: _vocabCode(color),
      material: material == null ? null : _vocabCode(material),
      imageRef: imageRef,
      fit: fit,
      fitConfidence: fitConfidence,
    );
    if (!account.isCurrent) return null;

    if (apiItem != null) {
      // Success: also sync with mock data to keep it consistent
      // We don't modify the existing mock item; we just ensure the repo
      // returns the API-sourced model. The mock data remains as-is for
      // the fallback path — no accidental data loss.
      return mapItemDtoToUi(apiItem);
    }

    // Failure: do not modify mock data; return null so the caller can
    // handle the fallback independently without losing existing items.
    return null;
  }

  @override
  Future<WardrobeItemData?> updateItem({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool? isFavorite,
    String? fit,
    double? fitConfidence,
  }) async {
    final account = WardrobeAccountScope.capture();
    final apiItem = await _client.updateItem(
      itemId: itemId,
      name: name,
      category: category == null ? null : _vocabCode(category),
      color: color == null ? null : _vocabCode(color),
      material: material == null ? null : _vocabCode(material),
      isFavorite: isFavorite,
      fit: fit,
      fitConfidence: fitConfidence,
    );
    if (!account.isCurrent) return null;

    if (apiItem != null) {
      return mapItemDtoToUi(apiItem);
    }
    return null;
  }

  Future<WardrobeItemData?> updateItemMediaDirect({
    required String itemId,
    MediaRef? imageRef,
    bool clearImageRef = false,
  }) async {
    final account = WardrobeAccountScope.capture();
    final apiItem = await _client.updateItem(
      itemId: itemId,
      imageRef: imageRef,
      clearImageRef: clearImageRef,
    );
    if (!account.isCurrent) return null;
    if (apiItem != null) {
      return mapItemDtoToUi(apiItem);
    }
    return null;
  }

  Future<WardrobeItemData?> updateItemDetailsDirect({
    required String itemId,
    String? name,
    String? category,
    String? color,
    String? material,
    bool clearMaterial = false,
    bool? isFavorite,
    String? fit,
    bool clearFit = false,
    double? fitConfidence,
    MediaRef? imageRef,
    bool clearImageRef = false,
    Uint8List? imageBytes,
  }) async {
    final account = WardrobeAccountScope.capture();
    final apiItem = await _client.updateItem(
      itemId: itemId,
      name: name,
      category: category == null ? null : _vocabCode(category),
      color: color == null ? null : _vocabCode(color),
      material: clearMaterial
          ? null
          : (material == null ? null : _vocabCode(material)),
      clearMaterial: clearMaterial,
      isFavorite: isFavorite,
      fit: clearFit ? null : fit,
      clearFit: clearFit,
      fitConfidence: fitConfidence,
      imageRef: imageRef,
      clearImageRef: clearImageRef,
    );
    if (!account.isCurrent) return null;
    if (apiItem != null) {
      return mapItemDtoToUi(apiItem);
    }
    return null;
  }

  @override
  Future<bool?> deleteItem({required String itemId}) async {
    final account = WardrobeAccountScope.capture();
    final apiResult = await _client.deleteItem(itemId: itemId);
    if (!account.isCurrent) return null;

    if (apiResult != null && apiResult == true) {
      // Success: the item was deleted from the backend. We do not remove
      // it from [WardrobeMockData] here to avoid accidental data loss if
      // the caller later falls back to mock data — the mock stash preserves
      /// the item so the UI flow never breaks.
      return true;
    }

    // Failure: do not remove from mock data; return null so the caller
    // can handle the fallback independently without losing existing items.
    return null;
  }

  @override
  Future<Map<String, dynamic>?> getDeletionImpact({required String itemId}) {
    return _client.getDeletionImpact(itemId: itemId);
  }

  @override
  Future<WardrobeItemData?> updateGarmentMetadata({
    required String itemId,
    Map<String, dynamic>? attributes,
    List<String>? secondaryCategories,
    bool clearAttributes = false,
    bool clearSecondaryCategories = false,
  }) async {
    final account = WardrobeAccountScope.capture();
    final apiItem = await _client.updateItem(
      itemId: itemId,
      attributes: attributes,
      secondaryCategories: secondaryCategories,
      clearAttributes: clearAttributes,
      clearSecondaryCategories: clearSecondaryCategories,
    );
    if (!account.isCurrent) return null;
    return apiItem == null ? null : mapItemDtoToUi(apiItem);
  }

  @override
  Future<WardrobeInsightData?> getInsight() async {
    final apiInsight = await _client.getInsight();
    if (apiInsight != null) {
      return mapInsightDtoToUi(apiInsight);
    }
    // No insight (204 empty wardrobe, unreachable backend, or error):
    // return null so the UI hides the card. Never fall back to
    // [WardrobeInsightData.mock] — that text was never provided by the
    // backend and must not pose as live intelligence.
    return null;
  }

  @override
  Future<WearSummary?> getWearSummary() {
    // No mock fallback, no LearningService substitution, no ID
    // translation: a fabricated or remapped summary would corrupt the
    // read surface. Null means unavailable — the caller hides it.
    return _client.getWearSummary();
  }

  @override
  Future<WearEventLogResponse?> logWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) async {
    // No mock fallback: a fabricated success would corrupt real wear
    // history. Null means unlogged — safe to retry with the same key.
    final account = WardrobeAccountScope.capture();
    final result = await _client.logWear(
      itemIds: itemIds,
      wornAt: wornAt,
      idempotencyKey: idempotencyKey,
    );
    return account.isCurrent ? result : null;
  }

  @override
  Future<WearEventLogResponse?> logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
  }) =>
      _logEnsembleWear(
        itemIds: itemIds,
        wornAt: wornAt,
        idempotencyKey: idempotencyKey,
      );

  Future<WearEventLogResponse?> logSavedOutfitWear({
    required List<String> itemIds,
    required String savedLookId,
    DateTime? wornAt,
    String? idempotencyKey,
  }) =>
      _logEnsembleWear(
        itemIds: itemIds,
        wornAt: wornAt,
        idempotencyKey: idempotencyKey,
        savedLookId: savedLookId,
      );

  Future<WearEventLogResponse?> _logEnsembleWear({
    required List<String> itemIds,
    DateTime? wornAt,
    String? idempotencyKey,
    String? savedLookId,
  }) async {
    // 1. Guard against empty item list
    if (itemIds.isEmpty) return null;

    // 2. Validate every item ID against backend UUID format (zero fabrication)
    final canonicalIds = <String>[];
    for (final id in itemIds) {
      final trimmed = id.trim();
      if (!_backendUuidPattern.hasMatch(trimmed)) {
        return null;
      }
      if (!canonicalIds.contains(trimmed)) {
        canonicalIds.add(trimmed);
      }
    }

    // 3. Backend enforces at most 10 canonical items per wear action
    if (canonicalIds.isEmpty || canonicalIds.length > 10) {
      return null;
    }

    // 4. Delegate to authenticated client
    final account = WardrobeAccountScope.capture();
    final result = await _client.logWear(
      itemIds: canonicalIds,
      wornAt: wornAt,
      idempotencyKey: idempotencyKey,
      savedLookId: savedLookId,
    );
    return account.isCurrent ? result : null;
  }
}

extension WardrobeRepositoryOutfitWearExtension on WardrobeRepository {
  Future<WearEventLogResponse?> logSavedOutfitWear({
    required List<String> itemIds,
    required String savedLookId,
    DateTime? wornAt,
    String? idempotencyKey,
  }) {
    final self = this;
    if (self is WardrobeRepositoryImpl) {
      return self.logSavedOutfitWear(
        itemIds: itemIds,
        savedLookId: savedLookId,
        wornAt: wornAt,
        idempotencyKey: idempotencyKey,
      );
    }
    // Never downgrade explicit outfit attribution to garment-only wear.
    return Future<WearEventLogResponse?>.value(null);
  }
}
