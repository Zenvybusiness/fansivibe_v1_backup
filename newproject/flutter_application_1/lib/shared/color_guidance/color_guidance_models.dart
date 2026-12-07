/// Typed client for the K9.3 color-guidance contract (`k9.3.v1`).
///
/// Only customer-safe presentation fields are modelled. Claim references,
/// evidence references, eligibility metadata, and synthetic authorization
/// details stay unparsed so they can never leak into the UI.
const String kColorGuidanceContractVersion = 'k9.3.v1';

enum ColorGuidanceStatus {
  supported('supported', 'Supported'),
  supportedWithConditions(
    'supported_with_conditions',
    'Supported with conditions',
  ),
  needsInformation('needs_information', 'Needs information'),
  partial('partial', 'Partial guidance'),
  conflict('conflict', 'Needs a preference decision'),
  blocked('blocked', 'Blocked by an exclusion'),
  noAlternative('no_alternative', 'No alternative found'),
  knowledgeUnavailable('knowledge_unavailable', 'Not available yet'),
  processingFailure('processing_failure', 'Could not complete');

  const ColorGuidanceStatus(this.wireName, this.label);

  final String wireName;
  final String label;

  static ColorGuidanceStatus parse(String value) {
    for (final status in values) {
      if (status.wireName == value) return status;
    }
    throw FormatException('Unsupported color guidance status: $value');
  }
}

/// One garment color submitted for evaluation.
class ColorGuidanceItem {
  const ColorGuidanceItem({
    required this.color,
    this.itemId,
    this.name,
    this.role,
    this.category,
    this.material,
    this.finish,
    this.available,
    this.owned,
    this.price,
    this.currency,
  });

  final String color;
  final String? itemId;
  final String? name;
  final String? role;
  final String? category;
  final String? material;
  final String? finish;
  final bool? available;
  final bool? owned;
  final double? price;
  final String? currency;

  Map<String, dynamic> toJson() => {
    'color': color,
    if (itemId != null) 'item_id': itemId,
    if (name != null) 'name': name,
    if (role != null) 'role': role,
    if (category != null) 'category': category,
    if (material != null) 'material': material,
    if (finish != null) 'finish': finish,
    if (available != null) 'available': available,
    if (owned != null) 'owned': owned,
    if (price != null) 'price': price,
    if (currency != null) 'currency': currency,
  };
}

/// User intent plus garment colors sent to the evaluate operation.
class ColorGuidanceRequest {
  const ColorGuidanceRequest({
    required this.items,
    this.palette,
    this.occasion,
    this.dressRequirements = const [],
    this.desiredEffect,
    this.temporaryPreferredColors,
    this.temporaryDislikedColors,
    this.exclusions,
    this.keepItemId,
    this.lighting,
    this.wantsAlternatives = false,
  });

  final List<ColorGuidanceItem> items;
  final String? palette;
  final String? occasion;
  final List<String> dressRequirements;
  final String? desiredEffect;
  final List<String>? temporaryPreferredColors;
  final List<String>? temporaryDislikedColors;
  final List<String>? exclusions;
  final String? keepItemId;
  final String? lighting;
  final bool wantsAlternatives;

  /// Stable per-request fingerprint so a panel can reset when the outfit,
  /// palette, or intent changes underneath it.
  String get fingerprint => [
    for (final item in items)
      [
        item.color,
        item.itemId ?? '',
        item.name ?? '',
        item.role ?? '',
        item.category ?? '',
        item.material ?? '',
        item.finish ?? '',
        item.available ?? '',
        item.owned ?? '',
        item.price ?? '',
        item.currency ?? '',
      ].join('\u0001'),
    palette ?? '',
    occasion ?? '',
    dressRequirements.join('|'),
    desiredEffect ?? '',
    temporaryPreferredColors?.join('|') ?? '',
    temporaryDislikedColors?.join('|') ?? '',
    exclusions?.join('|') ?? '',
    keepItemId ?? '',
    lighting ?? '',
    wantsAlternatives,
  ].join('\u0002');

  Map<String, dynamic> toJson() => {
    'contract_version': kColorGuidanceContractVersion,
    'operation': 'evaluate',
    'items': [for (final item in items) item.toJson()],
    if (palette != null) 'palette': palette,
    if (occasion != null) 'occasion': occasion,
    if (dressRequirements.isNotEmpty) 'dress_requirements': dressRequirements,
    if (desiredEffect != null) 'desired_effect': desiredEffect,
    if (temporaryPreferredColors != null)
      'temporary_preferred_colors': temporaryPreferredColors,
    if (temporaryDislikedColors != null)
      'temporary_disliked_colors': temporaryDislikedColors,
    if (exclusions != null) 'exclusions': exclusions,
    if (keepItemId != null) 'keep_item_id': keepItemId,
    if (lighting != null) 'lighting': lighting,
    'wants_alternatives': wantsAlternatives,
  };
}

class ColorGuidanceFinding {
  const ColorGuidanceFinding({
    required this.subject,
    required this.status,
    required this.statement,
    this.conditions = const [],
    this.limitations = const [],
  });

  final String subject;
  final String status;
  final String statement;
  final List<String> conditions;
  final List<String> limitations;

  factory ColorGuidanceFinding.fromJson(Map<String, dynamic> json) =>
      ColorGuidanceFinding(
        subject: _text(json['subject']),
        status: _text(json['status']),
        statement: _text(json['statement']),
        conditions: _strings(json['conditions']),
        limitations: _strings(json['limitations']),
      );
}

class ColorGuidanceDimension {
  const ColorGuidanceDimension({
    required this.key,
    required this.status,
    required this.findings,
    required this.conditions,
    required this.limitations,
  });

  final String key;
  final String status;
  final List<ColorGuidanceFinding> findings;
  final List<String> conditions;
  final List<String> limitations;

  factory ColorGuidanceDimension.fromJson(
    String key,
    Map<String, dynamic> json,
  ) => ColorGuidanceDimension(
    key: key,
    status: _text(json['status']),
    findings: [
      for (final value in _list(json['findings']))
        ColorGuidanceFinding.fromJson(_map(value)),
    ],
    conditions: _strings(json['conditions']),
    limitations: _strings(json['limitations']),
  );
}

class ColorResolvedItem {
  const ColorResolvedItem({
    required this.color,
    required this.name,
    required this.role,
    required this.canonicalId,
    required this.resolution,
    required this.issue,
  });

  final String color;
  final String? name;
  final String? role;
  final String? canonicalId;
  final String resolution;
  final String? issue;

  bool get isResolved => resolution != 'unknown' && resolution != 'ambiguous';

  factory ColorResolvedItem.fromJson(Map<String, dynamic> json) {
    final item = _map(json['item']);
    return ColorResolvedItem(
      color: _text(item['color'], fallback: _text(json['raw'])),
      name: _nullableText(item['name']),
      role: _nullableText(json['role']) ?? _nullableText(item['role']),
      canonicalId: _nullableText(json['canonical_id']),
      resolution: _text(json['resolution'], fallback: 'unknown'),
      issue: _nullableText(json['issue']),
    );
  }
}

class ColorPaletteResult {
  const ColorPaletteResult({
    required this.requested,
    required this.status,
    required this.interpretation,
    required this.conditions,
    required this.limitations,
  });

  final String? requested;
  final String status;
  final String? interpretation;
  final List<String> conditions;
  final List<String> limitations;

  bool get wasRequested => requested != null && requested!.isNotEmpty;

  factory ColorPaletteResult.fromJson(Map<String, dynamic> json) =>
      ColorPaletteResult(
        requested: _nullableText(json['requested']),
        status: _text(json['status'], fallback: 'not_assessed'),
        interpretation: _nullableText(json['interpretation']),
        conditions: _strings(json['conditions']),
        limitations: _strings(json['limitations']),
      );
}

class ColorPreferenceGroup {
  const ColorPreferenceGroup({required this.state, required this.values});

  final String state;
  final List<String> values;

  factory ColorPreferenceGroup.fromJson(Map<String, dynamic> json) =>
      ColorPreferenceGroup(
        state: _text(json['state'], fallback: 'unknown'),
        values: _strings(json['values']),
      );
}

class ColorPreferenceSummary {
  const ColorPreferenceSummary({
    required this.preferred,
    required this.disliked,
    required this.exclusions,
    required this.effects,
    required this.conflicts,
    required this.mode,
  });

  final ColorPreferenceGroup preferred;
  final ColorPreferenceGroup disliked;
  final ColorPreferenceGroup exclusions;
  final List<String> effects;
  final List<String> conflicts;
  final String mode;

  factory ColorPreferenceSummary.fromJson(Map<String, dynamic> json) =>
      ColorPreferenceSummary(
        preferred: ColorPreferenceGroup.fromJson(_map(json['preferred'])),
        disliked: ColorPreferenceGroup.fromJson(_map(json['disliked'])),
        exclusions: ColorPreferenceGroup.fromJson(_map(json['exclusions'])),
        effects: _strings(json['effects']),
        conflicts: _strings(json['conflicts']),
        mode: _text(json['preference_mode'], fallback: 'merge'),
      );
}

class ColorGuidanceAlternative {
  const ColorGuidanceAlternative({
    required this.replacesColor,
    required this.alternativeColor,
    required this.kind,
    required this.reason,
    this.replacesItemId,
    this.alternativeItemId,
    this.available,
    this.owned,
    this.affordability = 'not_verified',
  });

  final String replacesColor;
  final String alternativeColor;
  final String kind;
  final String reason;
  final String? replacesItemId;
  final String? alternativeItemId;
  final bool? available;
  final bool? owned;
  final String affordability;

  factory ColorGuidanceAlternative.fromJson(Map<String, dynamic> json) =>
      ColorGuidanceAlternative(
        replacesColor: _text(json['replaces_color']),
        alternativeColor: _text(json['alternative_color']),
        kind: _text(json['kind'], fallback: 'relationship_alternative'),
        reason: _text(json['reason']),
        replacesItemId: _nullableText(json['replaces_item_id']),
        alternativeItemId: _nullableText(json['alternative_item_id']),
        available: _nullableBool(json['available']),
        owned: _nullableBool(json['owned']),
        affordability: _text(json['affordability'], fallback: 'not_verified'),
      );
}

class ColorGuidanceQuestion {
  const ColorGuidanceQuestion({
    required this.id,
    required this.prompt,
    required this.reason,
    required this.kind,
    this.affects = const [],
    this.options = const [],
    this.rawValue,
    this.itemIds = const [],
  });

  final String id;
  final String prompt;
  final String reason;
  final String kind;
  final List<String> affects;
  final List<String> options;
  final String? rawValue;
  final List<String> itemIds;

  bool get isColorQuestion => kind == 'color';
  bool get isPreferenceQuestion => kind == 'preference';
  bool get isSupported => isColorQuestion || isPreferenceQuestion;

  factory ColorGuidanceQuestion.fromJson(Map<String, dynamic> json) =>
      ColorGuidanceQuestion(
        id: _text(json['question_id']),
        prompt: _text(json['prompt']),
        reason: _text(json['reason']),
        kind: _text(json['kind']),
        affects: _strings(json['affects']),
        options: _strings(json['options']),
        rawValue: _nullableText(json['raw_value']),
        itemIds: _strings(json['item_ids']),
      );
}

class ColorGuidanceResult {
  const ColorGuidanceResult({
    required this.status,
    required this.summary,
    required this.dimensions,
    required this.resolvedItems,
    required this.palette,
    required this.preferences,
    required this.alternatives,
    required this.questions,
    required this.limitations,
  });

  final ColorGuidanceStatus status;
  final String summary;
  final Map<String, ColorGuidanceDimension> dimensions;
  final List<ColorResolvedItem> resolvedItems;
  final ColorPaletteResult palette;
  final ColorPreferenceSummary preferences;
  final List<ColorGuidanceAlternative> alternatives;
  final List<ColorGuidanceQuestion> questions;
  final List<String> limitations;

  bool get isUnavailable =>
      status == ColorGuidanceStatus.knowledgeUnavailable ||
      status == ColorGuidanceStatus.processingFailure;

  List<ColorGuidanceFinding> get safeFindings {
    const hiddenSubjects = {
      'appearance',
      'appearance_coordination',
      'personal_harmony',
    };
    return [
      for (final dimension in dimensions.values)
        if (!hiddenSubjects.contains(dimension.key))
          for (final finding in dimension.findings)
            if (finding.statement.trim().isNotEmpty &&
                finding.status !=
                    ColorGuidanceStatus.knowledgeUnavailable.wireName)
              finding,
    ];
  }

  List<String> get allLimitations => [
    ...limitations,
    ...palette.limitations,
    for (final dimension in dimensions.values) ...dimension.limitations,
  ];

  factory ColorGuidanceResult.fromJson(Map<String, dynamic> json) {
    if (json['contract_version'] != kColorGuidanceContractVersion ||
        json['result_type'] != 'color_guidance') {
      throw const FormatException('Unexpected color guidance contract.');
    }
    final dimensions = <String, ColorGuidanceDimension>{};
    _map(json['dimensions']).forEach((key, value) {
      dimensions[key] = ColorGuidanceDimension.fromJson(key, _map(value));
    });
    return ColorGuidanceResult(
      status: ColorGuidanceStatus.parse(_text(json['status'])),
      summary: _text(json['summary']),
      dimensions: dimensions,
      resolvedItems: [
        for (final value in _list(json['resolved_items']))
          ColorResolvedItem.fromJson(_map(value)),
      ],
      palette: ColorPaletteResult.fromJson(_map(json['palette'])),
      preferences: ColorPreferenceSummary.fromJson(_map(json['preferences'])),
      alternatives: [
        for (final value in _list(json['alternatives']))
          ColorGuidanceAlternative.fromJson(_map(value)),
      ],
      questions: [
        for (final value in _list(json['questions']))
          ColorGuidanceQuestion.fromJson(_map(value)),
      ],
      limitations: _strings(json['limitations']),
    );
  }
}

enum ColorGuidanceFailureKind {
  network,
  invalidResponse,
  expired,
  invalidAnswer,
  profileNotFound,
  sessionChanged,
}

class ColorGuidanceFailure {
  const ColorGuidanceFailure(this.kind);

  final ColorGuidanceFailureKind kind;

  String get message => switch (kind) {
    ColorGuidanceFailureKind.network =>
      'Could not reach the color guidance service. Check your connection and try again.',
    ColorGuidanceFailureKind.invalidResponse =>
      'The color guidance response could not be read. Try again.',
    ColorGuidanceFailureKind.expired =>
      'This color check expired. Start a fresh check.',
    ColorGuidanceFailureKind.invalidAnswer =>
      'That answer was not accepted. Choose a listed option or enter a known color.',
    ColorGuidanceFailureKind.profileNotFound =>
      'Your style profile is not available for color guidance yet.',
    ColorGuidanceFailureKind.sessionChanged =>
      'Your sign-in changed. Start a fresh color check.',
  };

  bool get canRestart => switch (kind) {
    ColorGuidanceFailureKind.expired ||
    ColorGuidanceFailureKind.invalidAnswer ||
    ColorGuidanceFailureKind.sessionChanged ||
    ColorGuidanceFailureKind.network ||
    ColorGuidanceFailureKind.invalidResponse => true,
    ColorGuidanceFailureKind.profileNotFound => false,
  };
}

class ColorGuidanceOutcome {
  const ColorGuidanceOutcome({this.result, this.continuation, this.failure});

  final ColorGuidanceResult? result;
  final String? continuation;
  final ColorGuidanceFailure? failure;
}

Map<String, dynamic> _map(Object? value) =>
    value is Map ? Map<String, dynamic>.from(value) : const {};

List<dynamic> _list(Object? value) => value is List ? value : const [];

String _text(Object? value, {String fallback = ''}) =>
    value is String && value.isNotEmpty ? value : fallback;

String? _nullableText(Object? value) =>
    value is String && value.isNotEmpty ? value : null;

bool? _nullableBool(Object? value) => value is bool ? value : null;

List<String> _strings(Object? value) => [
  for (final entry in _list(value))
    if (entry is String && entry.isNotEmpty) entry,
];
