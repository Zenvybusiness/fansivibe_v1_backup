/// Media reference for item images, as defined in §13.3 of WARDROBE_API.md.
class MediaRef {
  const MediaRef({
    required this.objectKey,
    required this.mediaType,
    this.uploadId,
    this.downloadUrl,
    this.url,
    this.expiresAt,
    this.width,
    this.height,
    this.sizeBytes,
    this.contentHash,
    this.isGenerated,
    this.uploadedAt,
    this.sourceRunId,
    this.candidateId,
    this.extractionConfidence,
  });

  final String objectKey;
  final String mediaType;
  final String? uploadId;
  final String? downloadUrl;
  final String? url;
  final DateTime? expiresAt;
  final int? width;
  final int? height;
  final int? sizeBytes;
  final String? contentHash;
  final bool? isGenerated;
  final DateTime? uploadedAt;

  /// Producing analysis run id (M11 provenance: garment run ↔ wardrobe
  /// item traceability). Stored verbatim in `imageRef`; unknown keys are
  /// ignored by readers, so older rows without it still parse.
  final String? sourceRunId;

  /// Originating extraction candidate id and extraction confidence when saved
  /// from AI garment extraction (kept distinct from fit confidence).
  final String? candidateId;
  final double? extractionConfidence;

  MediaRef copyWith({
    String? objectKey,
    String? mediaType,
    String? uploadId,
    String? downloadUrl,
    String? url,
    DateTime? expiresAt,
    int? width,
    int? height,
    int? sizeBytes,
    String? contentHash,
    bool? isGenerated,
    DateTime? uploadedAt,
    String? sourceRunId,
    String? candidateId,
    double? extractionConfidence,
  }) => MediaRef(
    objectKey: objectKey ?? this.objectKey,
    mediaType: mediaType ?? this.mediaType,
    uploadId: uploadId ?? this.uploadId,
    downloadUrl: downloadUrl ?? this.downloadUrl,
    url: url ?? this.url,
    expiresAt: expiresAt ?? this.expiresAt,
    width: width ?? this.width,
    height: height ?? this.height,
    sizeBytes: sizeBytes ?? this.sizeBytes,
    contentHash: contentHash ?? this.contentHash,
    isGenerated: isGenerated ?? this.isGenerated,
    uploadedAt: uploadedAt ?? this.uploadedAt,
    sourceRunId: sourceRunId ?? this.sourceRunId,
    candidateId: candidateId ?? this.candidateId,
    extractionConfidence: extractionConfidence ?? this.extractionConfidence,
  );

  factory MediaRef.fromJson(Map<String, dynamic> json) => MediaRef(
    objectKey:
        (json['objectKey'] ??
                json['canonicalKey'] ??
                json['canonical_key'] ??
                '')
            as String,
    mediaType:
        (json['mediaType'] ?? json['media_type'] ?? 'image/webp') as String,
    uploadId: (json['uploadId'] ?? json['upload_id']) as String?,
    downloadUrl:
        (json['downloadUrl'] ?? json['download_url'] ?? json['url']) as String?,
    url:
        (json['url'] ?? json['downloadUrl'] ?? json['download_url']) as String?,
    expiresAt: json['expiresAt'] != null
        ? DateTime.tryParse(json['expiresAt'] as String)
        : null,
    width: (json['width'] as num?)?.toInt(),
    height: (json['height'] as num?)?.toInt(),
    sizeBytes: ((json['sizeBytes'] ?? json['size_bytes']) as num?)?.toInt(),
    contentHash: (json['contentHash'] ?? json['sha256']) as String?,
    isGenerated: json['isGenerated'] as bool?,
    uploadedAt: json['uploadedAt'] != null
        ? DateTime.tryParse(json['uploadedAt'] as String)
        : null,
    sourceRunId: json['sourceRunId'] as String?,
    candidateId: json['candidateId'] as String?,
    extractionConfidence: (json['extractionConfidence'] as num?)?.toDouble(),
  );

  Map<String, dynamic> toJson() => {
    if (uploadId != null) 'uploadId': uploadId,
    'objectKey': objectKey,
    'mediaType': mediaType,
    if (width != null) 'width': width,
    if (height != null) 'height': height,
    if (sizeBytes != null) 'sizeBytes': sizeBytes,
    if (contentHash != null) 'contentHash': contentHash,
    if (isGenerated != null) 'isGenerated': isGenerated,
    if (uploadedAt != null) 'uploadedAt': uploadedAt!.toIso8601String(),
    if (sourceRunId != null) 'sourceRunId': sourceRunId,
    if (candidateId != null) 'candidateId': candidateId,
    if (extractionConfidence != null)
      'extractionConfidence': extractionConfidence,
    if (downloadUrl != null) 'downloadUrl': downloadUrl,
    if (url != null) 'url': url,
    if (expiresAt != null) 'expiresAt': expiresAt!.toIso8601String(),
  };
}

/// Vocabulary item from the knowledge catalog, as defined in §5.6 of WARDROBE_API.md.
class VocabularyItem {
  const VocabularyItem({
    required this.code,
    required this.label,
    this.sortOrder,
    this.active = true,
  });

  final String code;
  final String label;
  final int? sortOrder;
  final bool active;

  factory VocabularyItem.fromJson(Map<String, dynamic> json) => VocabularyItem(
    code: json['code'] as String,
    label: json['label'] as String,
    sortOrder: json['sortOrder'] as int?,
    active: json['active'] as bool? ?? true,
  );

  Map<String, dynamic> toJson() => {
    'code': code,
    'label': label,
    'sortOrder': sortOrder,
    'active': active,
  };
}

/// The full wardrobe item DTO returned by the API, as defined in §4.7 and §5.1 of
/// WARDROBE_API.md.
class WardrobeItem {
  const WardrobeItem({
    required this.id,
    required this.name,
    required this.category,
    required this.color,
    this.material,
    this.isFavorite = false,
    this.fit,
    this.fitConfidence,
    this.sourceRunId,
    this.candidateId,
    this.extractionConfidence,
    this.attributes,
    this.secondaryCategories,
    this.imageRef,
    this.imageUrl,
    this.createdAt,
    this.updatedAt,
  });

  final String id;
  final String name;
  final String category;
  final String color;
  final String? material;
  final bool isFavorite;
  // STEP 2.9 (C-02-F Option B): vision-observed fit + analyzer confidence,
  // null when absent. Readback only — never fabricated client-side.
  final String? fit;
  final double? fitConfidence;
  // P5.1A: originating extraction candidate id & extraction confidence, kept
  // separate from fitConfidence.
  final String? sourceRunId;
  final String? candidateId;
  final double? extractionConfidence;
  // WD-CLOSE-02A-R1: versioned attribute envelope with provenance and
  // overlapping classification membership. Null means no information.
  final Map<String, dynamic>? attributes;
  final List<String>? secondaryCategories;
  final MediaRef? imageRef;
  final String? imageUrl;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  WardrobeItem copyWith({
    String? id,
    String? name,
    String? category,
    String? color,
    String? material,
    bool? isFavorite,
    String? fit,
    double? fitConfidence,
    String? sourceRunId,
    String? candidateId,
    double? extractionConfidence,
    Map<String, dynamic>? attributes,
    List<String>? secondaryCategories,
    MediaRef? imageRef,
    String? imageUrl,
    DateTime? createdAt,
    DateTime? updatedAt,
  }) => WardrobeItem(
    id: id ?? this.id,
    name: name ?? this.name,
    category: category ?? this.category,
    color: color ?? this.color,
    material: material ?? this.material,
    isFavorite: isFavorite ?? this.isFavorite,
    fit: fit ?? this.fit,
    fitConfidence: fitConfidence ?? this.fitConfidence,
    sourceRunId: sourceRunId ?? this.sourceRunId,
    candidateId: candidateId ?? this.candidateId,
    extractionConfidence: extractionConfidence ?? this.extractionConfidence,
    attributes: attributes ?? this.attributes,
    secondaryCategories: secondaryCategories ?? this.secondaryCategories,
    imageRef: imageRef ?? this.imageRef,
    imageUrl: imageUrl ?? this.imageUrl,
    createdAt: createdAt ?? this.createdAt,
    updatedAt: updatedAt ?? this.updatedAt,
  );

  factory WardrobeItem.fromJson(Map<String, dynamic> json) {
    final parsedImageRef = json['imageRef'] != null
        ? MediaRef.fromJson(json['imageRef'] as Map<String, dynamic>)
        : null;
    return WardrobeItem(
      id: json['id'] as String,
      name: json['name'] as String,
      category: json['category'] as String,
      color: json['color'] as String,
      material: json['material'] as String?,
      isFavorite: json['isFavorite'] as bool? ?? false,
      fit: json['fit'] as String?,
      fitConfidence: (json['fitConfidence'] as num?)?.toDouble(),
      sourceRunId:
          json['sourceRunId'] as String? ?? parsedImageRef?.sourceRunId,
      candidateId:
          json['candidateId'] as String? ?? parsedImageRef?.candidateId,
      extractionConfidence:
          (json['extractionConfidence'] as num?)?.toDouble() ??
          parsedImageRef?.extractionConfidence,
      attributes: json['attributes'] is Map<String, dynamic>
          ? json['attributes'] as Map<String, dynamic>
          : null,
      secondaryCategories: (json['secondaryCategories'] as List?)
          ?.whereType<String>()
          .toList(),
      imageRef: parsedImageRef,
      imageUrl:
          json['imageUrl'] as String? ??
          (json['imageRef'] != null
              ? ((json['imageRef'] as Map<String, dynamic>)['downloadUrl'] ??
                        (json['imageRef'] as Map<String, dynamic>)['url'])
                    as String?
              : null),
      createdAt: json['createdAt'] != null
          ? DateTime.tryParse(json['createdAt'] as String)
          : null,
      updatedAt: json['updatedAt'] != null
          ? DateTime.tryParse(json['updatedAt'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'name': name,
    'category': category,
    'color': color,
    'material': material,
    'isFavorite': isFavorite,
    'fit': fit,
    'fitConfidence': fitConfidence,
    if (sourceRunId != null) 'sourceRunId': sourceRunId,
    if (candidateId != null) 'candidateId': candidateId,
    if (extractionConfidence != null)
      'extractionConfidence': extractionConfidence,
    if (attributes != null) 'attributes': attributes,
    if (secondaryCategories != null)
      'secondaryCategories': secondaryCategories,
    'imageRef': imageRef?.toJson(),
    if (imageUrl != null) 'imageUrl': imageUrl,
    if (createdAt != null) 'createdAt': createdAt!.toIso8601String(),
    if (updatedAt != null) 'updatedAt': updatedAt!.toIso8601String(),
  };
}

/// The payload for creating a new wardrobe item (POST /v1/wardrobe/items), as defined
/// in §5.3 of WARDROBE_API.md.
class WardrobeItemCreate {
  const WardrobeItemCreate({
    required this.name,
    required this.category,
    required this.color,
    this.material,
    this.fit,
    this.fitConfidence,
    this.imageRef,
    this.attributes,
    this.secondaryCategories,
  });

  final String name;
  final String category;
  final String color;
  final String? material;
  // Vision-observed fit + confidence (C-02-F); null unless analysis produced them.
  final String? fit;
  final double? fitConfidence;
  final MediaRef? imageRef;
  final Map<String, dynamic>? attributes;
  final List<String>? secondaryCategories;

  WardrobeItemCreate copyWith({
    String? name,
    String? category,
    String? color,
    String? material,
    String? fit,
    double? fitConfidence,
    MediaRef? imageRef,
    Map<String, dynamic>? attributes,
    List<String>? secondaryCategories,
  }) => WardrobeItemCreate(
    name: name ?? this.name,
    category: category ?? this.category,
    color: color ?? this.color,
    material: material ?? this.material,
    fit: fit ?? this.fit,
    fitConfidence: fitConfidence ?? this.fitConfidence,
    imageRef: imageRef ?? this.imageRef,
    attributes: attributes ?? this.attributes,
    secondaryCategories: secondaryCategories ?? this.secondaryCategories,
  );

  factory WardrobeItemCreate.fromJson(Map<String, dynamic> json) =>
      WardrobeItemCreate(
        name: json['name'] as String,
        category: json['category'] as String,
        color: json['color'] as String,
        material: json['material'] as String?,
        fit: json['fit'] as String?,
        fitConfidence: (json['fitConfidence'] as num?)?.toDouble(),
        imageRef: json['imageRef'] != null
            ? MediaRef.fromJson(json['imageRef'] as Map<String, dynamic>)
            : null,
        attributes: json['attributes'] is Map<String, dynamic>
            ? json['attributes'] as Map<String, dynamic>
            : null,
        secondaryCategories: (json['secondaryCategories'] as List?)
            ?.whereType<String>()
            .toList(),
      );

  Map<String, dynamic> toJson() => {
    'name': name,
    'category': category,
    'color': color,
    'material': material,
    if (fit != null) 'fit': fit,
    if (fitConfidence != null) 'fitConfidence': fitConfidence,
    'imageRef': imageRef?.toJson(),
    if (attributes != null) 'attributes': attributes,
    if (secondaryCategories != null)
      'secondaryCategories': secondaryCategories,
  };
}

/// The partial payload for updating a wardrobe item (PATCH /v1/wardrobe/items/{item_id}),
/// as defined in §5.4 of WARDROBE_API.md.
class WardrobeItemPatch {
  const WardrobeItemPatch({
    this.name,
    this.category,
    this.color,
    this.material,
    this.isFavorite,
    this.fit,
    this.fitConfidence,
    this.imageRef,
    this.clearImageRef = false,
    this.attributes,
    this.secondaryCategories,
    this.clearAttributes = false,
    this.clearSecondaryCategories = false,
  });

  final String? name;
  final String? category;
  final String? color;
  final String? material;
  final bool? isFavorite;
  final String? fit;
  final double? fitConfidence;
  final MediaRef? imageRef;
  final bool clearImageRef;
  final Map<String, dynamic>? attributes;
  final List<String>? secondaryCategories;
  final bool clearAttributes;
  final bool clearSecondaryCategories;

  WardrobeItemPatch copyWith({
    String? name,
    String? category,
    String? color,
    String? material,
    bool? isFavorite,
    String? fit,
    double? fitConfidence,
    MediaRef? imageRef,
    bool? clearImageRef,
    Map<String, dynamic>? attributes,
    List<String>? secondaryCategories,
    bool? clearAttributes,
    bool? clearSecondaryCategories,
  }) => WardrobeItemPatch(
    name: name ?? this.name,
    category: category ?? this.category,
    color: color ?? this.color,
    material: material ?? this.material,
    isFavorite: isFavorite ?? this.isFavorite,
    fit: fit ?? this.fit,
    fitConfidence: fitConfidence ?? this.fitConfidence,
    imageRef: imageRef ?? this.imageRef,
    clearImageRef: clearImageRef ?? this.clearImageRef,
    attributes: attributes ?? this.attributes,
    secondaryCategories: secondaryCategories ?? this.secondaryCategories,
    clearAttributes: clearAttributes ?? this.clearAttributes,
    clearSecondaryCategories:
        clearSecondaryCategories ?? this.clearSecondaryCategories,
  );

  factory WardrobeItemPatch.fromJson(Map<String, dynamic> json) =>
      WardrobeItemPatch(
        name: json['name'] as String?,
        category: json['category'] as String?,
        color: json['color'] as String?,
        material: json['material'] as String?,
        isFavorite: json['isFavorite'] as bool?,
        fit: json['fit'] as String?,
        fitConfidence: (json['fitConfidence'] as num?)?.toDouble(),
        imageRef: json['imageRef'] != null
            ? MediaRef.fromJson(json['imageRef'] as Map<String, dynamic>)
            : null,
        clearImageRef: json['clearImageRef'] as bool? ?? false,
        attributes: json['attributes'] is Map<String, dynamic>
            ? json['attributes'] as Map<String, dynamic>
            : null,
        secondaryCategories: (json['secondaryCategories'] as List?)
            ?.whereType<String>()
            .toList(),
        clearAttributes: json['clearAttributes'] as bool? ?? false,
        clearSecondaryCategories:
            json['clearSecondaryCategories'] as bool? ?? false,
      );

  Map<String, dynamic> toJson() => {
    if (name != null) 'name': name!,
    if (category != null) 'category': category!,
    if (color != null) 'color': color!,
    if (material != null) 'material': material!,
    if (isFavorite != null) 'isFavorite': isFavorite!,
    if (fit != null) 'fit': fit!,
    if (fitConfidence != null) 'fitConfidence': fitConfidence!,
    if (clearImageRef)
      'imageRef': null
    else if (imageRef != null)
      'imageRef': imageRef!.toJson(),
    if (clearAttributes)
      'attributes': null
    else if (attributes != null)
      'attributes': attributes,
    if (clearSecondaryCategories)
      'secondaryCategories': null
    else if (secondaryCategories != null)
      'secondaryCategories': secondaryCategories,
  };
}

/// The list envelope returned by `GET /v1/wardrobe/items`, as defined in §4.4 and
/// §5.1 of WARDROBE_API.md.
class ListEnvelope {
  const ListEnvelope({
    required this.items,
    required this.page,
    required this.pageSize,
    required this.total,
  });

  final List<WardrobeItem> items;
  final int page;
  final int pageSize;
  final int total;

  factory ListEnvelope.fromJson(Map<String, dynamic> json) => ListEnvelope(
    items: (json['items'] as List<dynamic>? ?? const [])
        .map((e) => WardrobeItem.fromJson(e as Map<String, dynamic>))
        .toList(),
    page: json['page'] as int? ?? 1,
    pageSize: json['page_size'] as int? ?? 20,
    total: json['total'] as int? ?? 0,
  );

  List<WardrobeItem> get sortedByCreatedAt =>
      items.where((item) => item.createdAt != null).map((item) => item).toList()
        ..sort((a, b) => b.createdAt!.compareTo(a.createdAt!));

  List<WardrobeItem> get sortedByName =>
      items..sort((a, b) => a.name.compareTo(b.name));

  bool get isEmpty => items.isEmpty;

  ListEnvelope copyWith({
    List<WardrobeItem>? items,
    int? page,
    int? pageSize,
    int? total,
  }) => ListEnvelope(
    items: items ?? this.items,
    page: page ?? this.page,
    pageSize: pageSize ?? this.pageSize,
    total: total ?? this.total,
  );

  Map<String, dynamic> toJson() => {
    'items': items.map((e) => e.toJson()).toList(),
    'page': page,
    'page_size': pageSize,
    'total': total,
  };
}

/// The derived wardrobe insight DTO returned by `GET /v1/wardrobe/insight`
/// (W-7/UC-14).
///
/// The backend composes [title] and [insight] from persisted wardrobe facts
/// (plus saved-look coverage since Step 14.4) — Flutter renders them
/// verbatim and never reconstructs the text locally. [action]/[route] are
/// currently omitted by the backend; when present they decode compatibly
/// but Flutter must not invent navigation for them.
class WardrobeInsight {
  const WardrobeInsight({
    required this.title,
    required this.insight,
    this.action,
    this.route,
  });

  final String title;
  final String insight;
  final String? action;
  final String? route;

  WardrobeInsight copyWith({
    String? title,
    String? insight,
    String? action,
    String? route,
  }) => WardrobeInsight(
    title: title ?? this.title,
    insight: insight ?? this.insight,
    action: action ?? this.action,
    route: route ?? this.route,
  );

  factory WardrobeInsight.fromJson(Map<String, dynamic> json) =>
      WardrobeInsight(
        title: json['title'] as String,
        insight: json['insight'] as String,
        action: json['action'] as String?,
        route: json['route'] as String?,
      );

  Map<String, dynamic> toJson() => {
    'title': title,
    'insight': insight,
    'action': action,
    'route': route,
  };
}

/// The payload for logging a wear event (`POST /v1/wardrobe/wears`),
/// as defined by the Step 15.4 backend contract.
///
/// [itemIds] are backend wardrobe UUIDs passed through verbatim — the
/// client never translates local mock IDs into backend UUIDs. [wornAt]
/// is omitted from the wire body when null (server defaults to now).
class WearEventLogRequest {
  const WearEventLogRequest({
    required this.itemIds,
    this.wornAt,
    this.savedLookId,
  });

  final List<String> itemIds;
  final DateTime? wornAt;
  final String? savedLookId;

  WearEventLogRequest copyWith({
    List<String>? itemIds,
    DateTime? wornAt,
    String? Function()? savedLookId,
  }) =>
      WearEventLogRequest(
        itemIds: itemIds ?? this.itemIds,
        wornAt: wornAt ?? this.wornAt,
        savedLookId: savedLookId != null ? savedLookId() : this.savedLookId,
      );

  factory WearEventLogRequest.fromJson(Map<String, dynamic> json) =>
      WearEventLogRequest(
        itemIds: (json['itemIds'] as List<dynamic>? ?? const [])
            .map((e) => e as String)
            .toList(),
        wornAt: json['wornAt'] != null
            ? DateTime.tryParse(json['wornAt'] as String)
            : null,
        savedLookId: json['savedLookId'] as String?,
      );

  Map<String, dynamic> toJson() => {
    'itemIds': itemIds,
    if (wornAt != null) 'wornAt': wornAt!.toUtc().toIso8601String(),
    if (savedLookId != null) 'savedLookId': savedLookId,
  };
}

/// One persisted wear-event row returned by the wear surface.
class WearEvent {
  const WearEvent({
    required this.id,
    required this.wardrobeItemId,
    required this.wornAt,
    required this.wearGroupId,
    required this.createdAt,
  });

  final String id;
  final String wardrobeItemId;
  final DateTime? wornAt;
  final String wearGroupId;
  final DateTime? createdAt;

  factory WearEvent.fromJson(Map<String, dynamic> json) => WearEvent(
    id: json['id'] as String,
    wardrobeItemId: json['wardrobeItemId'] as String,
    wornAt: json['wornAt'] != null
        ? DateTime.tryParse(json['wornAt'] as String)
        : null,
    wearGroupId: json['wearGroupId'] as String,
    createdAt: json['createdAt'] != null
        ? DateTime.tryParse(json['createdAt'] as String)
        : null,
  );

  Map<String, dynamic> toJson() => {
    'id': id,
    'wardrobeItemId': wardrobeItemId,
    if (wornAt != null) 'wornAt': wornAt!.toUtc().toIso8601String(),
    'wearGroupId': wearGroupId,
    if (createdAt != null) 'createdAt': createdAt!.toUtc().toIso8601String(),
  };
}

/// The response for `POST /v1/wardrobe/wears` (STEP 15.4/15.4B).
///
/// [created] distinguishes a fresh log (`true`) from an idempotent replay
/// (`false`, still HTTP 201) — both carry the same group and rows.
class WearEventLogResponse {
  const WearEventLogResponse({
    required this.wears,
    required this.wearGroupId,
    required this.wornAt,
    required this.created,
  });

  final List<WearEvent> wears;
  final String wearGroupId;
  final DateTime? wornAt;
  final bool created;

  factory WearEventLogResponse.fromJson(Map<String, dynamic> json) =>
      WearEventLogResponse(
        wears: (json['wears'] as List<dynamic>? ?? const [])
            .map((e) => WearEvent.fromJson(e as Map<String, dynamic>))
            .toList(),
        wearGroupId: json['wearGroupId'] as String,
        wornAt: json['wornAt'] != null
            ? DateTime.tryParse(json['wornAt'] as String)
            : null,
        created: json['created'] as bool? ?? false,
      );

  Map<String, dynamic> toJson() => {
    'wears': wears.map((e) => e.toJson()).toList(),
    'wearGroupId': wearGroupId,
    if (wornAt != null) 'wornAt': wornAt!.toUtc().toIso8601String(),
    'created': created,
  };
}

/// The read-only wear summary DTO returned by
/// `GET /v1/wardrobe/wear-summary` (W-9, STEP 17.3, DEC-012).
///
/// Counts-only facts grounded in the owner's persisted wear events:
/// per-item counts, last-worn instants (`null` = never worn), ranked ID
/// lists, and per-category frequencies. Map keys are backend wardrobe
/// UUID strings passed through verbatim — never local mock IDs, never
/// transformed. Flutter never reconstructs judgments from these facts;
/// see `mapWearSummaryToUi` for the only accepted copy rules.
///
/// Decoding is strict: a wrong-typed field or an unparseable non-null
/// instant throws (contained by the client's try/catch into null) rather
/// than fabricating data — a garbage instant must hide the card, never
/// pose as "never worn".
class WearSummary {
  const WearSummary({
    required this.totalWears,
    required this.wearCounts,
    required this.lastWorn,
    required this.mostWornItemIds,
    required this.leastWornItemIds,
    required this.unwornItemIds,
    required this.recentlyWornItemIds,
    required this.wearsByCategory,
  });

  final int totalWears;
  final Map<String, int> wearCounts;
  final Map<String, DateTime?> lastWorn;
  final List<String> mostWornItemIds;
  final List<String> leastWornItemIds;
  final List<String> unwornItemIds;
  final List<String> recentlyWornItemIds;
  final Map<String, int> wearsByCategory;

  WearSummary copyWith({
    int? totalWears,
    Map<String, int>? wearCounts,
    Map<String, DateTime?>? lastWorn,
    List<String>? mostWornItemIds,
    List<String>? leastWornItemIds,
    List<String>? unwornItemIds,
    List<String>? recentlyWornItemIds,
    Map<String, int>? wearsByCategory,
  }) => WearSummary(
    totalWears: totalWears ?? this.totalWears,
    wearCounts: wearCounts ?? this.wearCounts,
    lastWorn: lastWorn ?? this.lastWorn,
    mostWornItemIds: mostWornItemIds ?? this.mostWornItemIds,
    leastWornItemIds: leastWornItemIds ?? this.leastWornItemIds,
    unwornItemIds: unwornItemIds ?? this.unwornItemIds,
    recentlyWornItemIds: recentlyWornItemIds ?? this.recentlyWornItemIds,
    wearsByCategory: wearsByCategory ?? this.wearsByCategory,
  );

  factory WearSummary.fromJson(Map<String, dynamic> json) => WearSummary(
    totalWears: json['totalWears'] as int,
    wearCounts: ((json['wearCounts'] as Map<String, dynamic>?) ?? const {}).map(
      (key, value) => MapEntry(key, value as int),
    ),
    lastWorn: ((json['lastWorn'] as Map<String, dynamic>?) ?? const {}).map(
      (key, value) =>
          MapEntry(key, value == null ? null : DateTime.parse(value as String)),
    ),
    mostWornItemIds: (json['mostWornItemIds'] as List<dynamic>? ?? const [])
        .map((e) => e as String)
        .toList(),
    leastWornItemIds: (json['leastWornItemIds'] as List<dynamic>? ?? const [])
        .map((e) => e as String)
        .toList(),
    unwornItemIds: (json['unwornItemIds'] as List<dynamic>? ?? const [])
        .map((e) => e as String)
        .toList(),
    recentlyWornItemIds:
        (json['recentlyWornItemIds'] as List<dynamic>? ?? const [])
            .map((e) => e as String)
            .toList(),
    wearsByCategory:
        ((json['wearsByCategory'] as Map<String, dynamic>?) ?? const {}).map(
          (key, value) => MapEntry(key, value as int),
        ),
  );

  Map<String, dynamic> toJson() => {
    'totalWears': totalWears,
    'wearCounts': wearCounts,
    'lastWorn': lastWorn.map(
      (key, value) => MapEntry(key, value?.toUtc().toIso8601String()),
    ),
    'mostWornItemIds': mostWornItemIds,
    'leastWornItemIds': leastWornItemIds,
    'unwornItemIds': unwornItemIds,
    'recentlyWornItemIds': recentlyWornItemIds,
    'wearsByCategory': wearsByCategory,
  };
}
