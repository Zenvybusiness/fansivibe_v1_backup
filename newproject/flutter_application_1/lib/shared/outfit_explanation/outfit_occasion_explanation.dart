/// The occasion trace captured when the outfit was scored.
class OutfitOccasionExplanation {
  const OutfitOccasionExplanation({
    required this.effectiveOccasion,
    required this.occasionSource,
    required this.confirmedPreferences,
    required this.temporaryPreferences,
    required this.applicable,
    required this.evaluated,
    required this.disposition,
    required this.contributions,
    required this.rawPoints,
    required this.ruleId,
    required this.provenance,
    required this.limitations,
    required this.summary,
  });

  final String? effectiveOccasion;
  final String? occasionSource;
  final List<String> confirmedPreferences;
  final List<String> temporaryPreferences;
  final bool applicable;
  final bool evaluated;
  final String disposition;
  final List<OutfitOccasionContribution> contributions;
  final double rawPoints;
  final String ruleId;
  final String provenance;
  final List<String> limitations;
  final String summary;

  static OutfitOccasionExplanation? tryParse(Object? value) {
    if (value is! Map || value['version'] != 1) return null;
    final summary = value['summary'];
    final points = value['rawPoints'];
    if (summary is! String ||
        summary.trim().isEmpty ||
        points is! num ||
        value['ruleId'] != 'legacy_category_occasion_v1' ||
        value['provenance'] != 'legacy_scoring_rule') {
      return null;
    }
    return OutfitOccasionExplanation(
      effectiveOccasion: _string(value['effectiveOccasion']),
      occasionSource: _string(value['occasionSource']),
      confirmedPreferences: _strings(value['confirmedPreferences']),
      temporaryPreferences: _strings(value['temporaryPreferences']),
      applicable: value['applicable'] == true,
      evaluated: value['evaluated'] == true,
      disposition: _string(value['disposition']) ?? 'unknown',
      contributions: [
        if (value['contributions'] case final List<dynamic> entries)
          for (final entry in entries)
            if (entry is Map && entry['code'] is String)
              OutfitOccasionContribution(
                entry['code'] as String,
                _strings(entry['sources']),
              ),
      ],
      rawPoints: points.toDouble(),
      ruleId: value['ruleId'] as String,
      provenance: value['provenance'] as String,
      limitations: _strings(value['limitations']),
      summary: summary,
    );
  }

  Map<String, dynamic> toJson() => {
    'version': 1,
    'effectiveOccasion': effectiveOccasion,
    'occasionSource': occasionSource,
    'confirmedPreferences': confirmedPreferences,
    'temporaryPreferences': temporaryPreferences,
    'applicable': applicable,
    'evaluated': evaluated,
    'disposition': disposition,
    'contributions': [
      for (final contribution in contributions)
        {'code': contribution.code, 'sources': contribution.sources},
    ],
    'rawPoints': rawPoints,
    'ruleId': ruleId,
    'provenance': provenance,
    'limitations': limitations,
    'summary': summary,
  };

  static String? _string(Object? value) => value is String ? value : null;

  static List<String> _strings(Object? value) =>
      value is List ? value.whereType<String>().toList() : const [];

  static String legacySummary(String? occasion) {
    final value = occasion?.trim() ?? '';
    return value.isEmpty
        ? 'Occasion suitability was not recorded.'
        : 'Requested occasion: $value. Occasion suitability was not recorded.';
  }

  static List<String> legacyReasons(List<String> reasons) => reasons
      .where((reason) => !_legacyOccasionClaim.hasMatch(reason.trim()))
      .toList();

  static final _legacyOccasionClaim = RegExp(
    r'^(picked for\b|matched for\b|matches the selected occasion\b|curated for\b)',
    caseSensitive: false,
  );

  /// A saved snapshot was supplied by the client and is historical display data.
  static String savedSummary(Map<String, dynamic> snapshot) {
    final evidence = tryParse(snapshot['occasionExplanation']);
    if (evidence != null) {
      return 'Saved explanation (unverified): ${evidence.summary}';
    }
    return legacySummary(
      _string(snapshot['selectedOccasion']) ?? _string(snapshot['occasion']),
    );
  }
}

class OutfitOccasionContribution {
  const OutfitOccasionContribution(this.code, this.sources);

  final String code;
  final List<String> sources;
}
