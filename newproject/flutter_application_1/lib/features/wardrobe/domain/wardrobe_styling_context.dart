/// Typed, additive styling context for Wardrobe handoffs.
///
/// This is a serialization/validation contract on top of the existing
/// go_router navigation - not a second navigation system. It preserves the
/// legacy keys the current receivers understand (`preferredItemId`,
/// `occasion`, `eventId`, `eventTitle`) and carries additional approved
/// context as extra keys that older receivers safely ignore.
///
/// Mandatory garment anchors are [requiredItemIds] (deduplicated owned
/// garment IDs). They are constraints, not advisory preferences. A catalog
/// reference is [referenceId] + [referenceSource] and is never an owned ID.
class WardrobeStylingContext {
  const WardrobeStylingContext({
    this.requiredItemIds = const [],
    this.occasion,
    this.eventId,
    this.eventTitle,
    this.weatherContext,
    this.stylingGoal,
    this.referenceId,
    this.referenceSource,
    this.returnDestination,
  });

  /// Mandatory owned garment anchors, deduplicated and order-preserving.
  final List<String> requiredItemIds;
  final String? occasion;
  final String? eventId;
  final String? eventTitle;
  final String? weatherContext;
  final String? stylingGoal;

  /// Inspiration reference (Discovery look or saved historical outfit).
  final String? referenceId;
  final String? referenceSource;

  /// Route name to return to; null keeps plain back navigation.
  final String? returnDestination;

  bool get hasRequiredGarments => requiredItemIds.isNotEmpty;

  bool get isEmpty =>
      requiredItemIds.isEmpty &&
      occasion == null &&
      eventId == null &&
      eventTitle == null &&
      weatherContext == null &&
      stylingGoal == null &&
      referenceId == null &&
      referenceSource == null &&
      returnDestination == null;

  static List<String> _dedupe(Iterable<String?> values) {
    final seen = <String>{};
    final result = <String>[];
    for (final raw in values) {
      final value = raw?.trim();
      if (value == null || value.isEmpty) continue;
      if (seen.add(value)) result.add(value);
    }
    return result;
  }

  static String? _clean(Object? value) {
    if (value is! String) return null;
    final trimmed = value.trim();
    return trimmed.isEmpty ? null : trimmed;
  }

  factory WardrobeStylingContext.fromRouteExtra(Object? extra) {
    final map = <String, String>{};
    if (extra is Map) {
      for (final entry in extra.entries) {
        if (entry.key is String && entry.value is String) {
          map[entry.key as String] = entry.value as String;
        }
      }
    }
    final required = _dedupe([
      if (map['requiredItemIds'] != null) ...map['requiredItemIds']!.split(','),
      map['preferredItemId'],
    ]);
    return WardrobeStylingContext(
      requiredItemIds: required,
      occasion: _clean(map['occasion']),
      eventId: _clean(map['eventId']),
      eventTitle: _clean(map['eventTitle']),
      weatherContext: _clean(map['weatherContext']),
      stylingGoal: _clean(map['stylingGoal']),
      referenceId: _clean(map['referenceId']),
      referenceSource: _clean(map['referenceSource']),
      returnDestination: _clean(map['returnDestination']),
    );
  }

  /// Legacy-compatible route payload. Unknown keys are ignored by existing
  /// receivers; `preferredItemId` stays the first mandatory anchor.
  Map<String, String> toRouteExtra() => {
    if (requiredItemIds.isNotEmpty) 'preferredItemId': requiredItemIds.first,
    if (requiredItemIds.length > 1)
      'requiredItemIds': requiredItemIds.join(','),
    if (occasion != null) 'occasion': occasion!,
    if (eventId != null) 'eventId': eventId!,
    if (eventTitle != null) 'eventTitle': eventTitle!,
    if (weatherContext != null) 'weatherContext': weatherContext!,
    if (stylingGoal != null) 'stylingGoal': stylingGoal!,
    if (referenceId != null) 'referenceId': referenceId!,
    if (referenceSource != null) 'referenceSource': referenceSource!,
    if (returnDestination != null) 'returnDestination': returnDestination!,
  };

  WardrobeStylingContext copyWith({
    List<String>? requiredItemIds,
    String? occasion,
    String? eventId,
    String? eventTitle,
    String? weatherContext,
    String? stylingGoal,
    String? referenceId,
    String? referenceSource,
    String? returnDestination,
  }) => WardrobeStylingContext(
    requiredItemIds: requiredItemIds == null
        ? this.requiredItemIds
        : _dedupe(requiredItemIds),
    occasion: occasion ?? this.occasion,
    eventId: eventId ?? this.eventId,
    eventTitle: eventTitle ?? this.eventTitle,
    weatherContext: weatherContext ?? this.weatherContext,
    stylingGoal: stylingGoal ?? this.stylingGoal,
    referenceId: referenceId ?? this.referenceId,
    referenceSource: referenceSource ?? this.referenceSource,
    returnDestination: returnDestination ?? this.returnDestination,
  );
}
