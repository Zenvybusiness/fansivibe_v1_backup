/// Units for the Outfit Builder's rule-based score. This is not confidence.
class OutfitScoreSemantics {
  const OutfitScoreSemantics({required this.rankingPoints});

  final double rankingPoints;

  static OutfitScoreSemantics? tryParse(Object? value) {
    if (value is! Map<String, dynamic> ||
        value['version'] != 1 ||
        value['source'] != 'outfit_builder_rules' ||
        value['kind'] != 'rule_based_compatibility' ||
        value['scale'] != 'normalized_0_1' ||
        value['contributionUnit'] != 'points') {
      return null;
    }
    final raw = finiteScoreNumber(value['rankingPoints']);
    return raw != null && raw >= 0 && raw <= 100
        ? OutfitScoreSemantics(rankingPoints: raw)
        : null;
  }

  Map<String, dynamic> toJson() => {
    'version': 1,
    'source': 'outfit_builder_rules',
    'kind': 'rule_based_compatibility',
    'scale': 'normalized_0_1',
    'contributionUnit': 'points',
    'rankingPoints': rankingPoints,
  };
}

double? finiteScoreNumber(Object? input) =>
    input is num && input.isFinite ? input.toDouble() : null;

/// Live Builder DTOs had a documented normalized scale before metadata existed.
double? normalizedOutfitScore(Object? input, {Object? semantics}) {
  final score = finiteScoreNumber(input);
  if (score == null || score < 0 || score > 1) return null;
  if (semantics != null) {
    final metadata = OutfitScoreSemantics.tryParse(semantics);
    if (metadata == null ||
        (score * 100 - metadata.rankingPoints).abs() > 0.00000001) {
      return null;
    }
  }
  return score;
}

int? compatibilityDisplayPoints(double? normalized) => normalized == null
    ? null
    // Builder ranking points have two decimal places. Eliminate floating
    // multiplication noise at a half-point before rounding for display.
    : double.parse((normalized * 100).toStringAsFixed(2)).round();

String compatibilityText(double? normalized) {
  final points = compatibilityDisplayPoints(normalized);
  return points == null
      ? 'Compatibility unavailable'
      : 'Compatibility $points/100';
}

/// Saved scores are historical client-supplied content. Never use magnitude
/// to guess the scale or fill a missing value.
int? savedCompatibilityPoints(Map<String, dynamic> snapshot, String? source) {
  if (source != 'outfit' && source != 'daily') return null;
  if (snapshot.containsKey('scoreSemantics')) {
    final semantics = snapshot['scoreSemantics'];
    if (source != 'outfit' ||
        OutfitScoreSemantics.tryParse(semantics) == null) {
      return null;
    }
    return compatibilityDisplayPoints(
      normalizedOutfitScore(snapshot['matchScore'], semantics: semantics),
    );
  }
  if (source == 'outfit' &&
      snapshot['selectedOccasion'] is String &&
      snapshot['selectedMood'] is String &&
      snapshot['selectedColorPalette'] is String &&
      snapshot['components'] is List<dynamic>) {
    return compatibilityDisplayPoints(
      normalizedOutfitScore(snapshot['matchScore']),
    );
  }
  if (source == 'daily') {
    final score = finiteScoreNumber(snapshot['matchScore']);
    return score != null && score >= 0 && score <= 100 ? score.round() : null;
  }
  return null;
}

String contributionText(double? points) {
  if (points == null) return 'Unavailable';
  final number = points == points.roundToDouble()
      ? points.toInt().toString()
      : points.toString();
  return '${points > 0 ? '+' : ''}$number points';
}
