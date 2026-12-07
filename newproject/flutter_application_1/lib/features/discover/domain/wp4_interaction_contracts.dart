enum BattleEvidenceEligibility {
  /// Only the intended attribute meaningfully differs; eligible for scoped
  /// attribute reaction in this session and future WP4B review.
  scopedAttribute,

  /// Multiple meaningful attributes differ; eligible only as overall-look
  /// preference direction, never isolated attribute preference.
  overallLookOnly,

  /// Not eligible for preference evidence.
  ineligible,
}

enum OutfitPieceSource { illustrative, catalog, owned }

enum DreamOutfitSlot {
  top('Top'),
  bottom('Bottom'),
  footwear('Footwear'),
  layer('Layer'),
  accessory('Accessory');

  const DreamOutfitSlot(this.label);
  final String label;
}

class Wp4AssetMetadata {
  const Wp4AssetMetadata({
    required this.assetId,
    required this.context,
    required this.depictedGarments,
    required this.canonicalAttributes,
    required this.provenance,
    required this.responsiveVariants,
    required this.accessibilityDescription,
    this.isIllustrative = true,
  });

  final String assetId;
  final String context;
  final List<String> depictedGarments;
  final Map<String, String> canonicalAttributes;
  final String provenance;
  final List<int> responsiveVariants;
  final String accessibilityDescription;
  final bool isIllustrative;

  String assetPathForWidth(double width) {
    final size = width >= 400 ? 640 : 320;
    return 'assets/images/${assetId}_$size.webp';
  }
}

const List<Wp4AssetMetadata> wp4AssetRegistry = [
  Wp4AssetMetadata(
    assetId: 'wp4_color_a',
    context: 'style_battle_color',
    depictedGarments: [
      'Navy overshirt',
      'White crewneck tee',
      'Charcoal trousers',
      'White trainers',
    ],
    canonicalAttributes: {'color': 'navy', 'category': 'overshirt'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a navy overshirt over a white tee, charcoal trousers and white trainers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_color_b',
    context: 'style_battle_color',
    depictedGarments: [
      'Olive overshirt',
      'White crewneck tee',
      'Charcoal trousers',
      'White trainers',
    ],
    canonicalAttributes: {'color': 'olive', 'category': 'overshirt'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in an olive overshirt over a white tee, charcoal trousers and white trainers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_pattern_a',
    context: 'style_battle_pattern',
    depictedGarments: [
      'Cream and blue vertical-striped camp shirt',
      'Blue straight jeans',
      'Brown loafers',
    ],
    canonicalAttributes: {'pattern': 'stripe', 'category': 'shirt'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a vertical-striped short-sleeve shirt, blue jeans and brown loafers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_pattern_b',
    context: 'style_battle_pattern',
    depictedGarments: [
      'Cream and blue checked camp shirt',
      'Blue straight jeans',
      'Brown loafers',
    ],
    canonicalAttributes: {'pattern': 'check', 'category': 'shirt'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a checked short-sleeve shirt, blue jeans and brown loafers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_silhouette_a',
    context: 'style_battle_silhouette',
    depictedGarments: [
      'Navy crewneck tee',
      'Charcoal tapered trousers',
      'White trainers',
    ],
    canonicalAttributes: {'fit': 'tapered', 'category': 'trousers'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a navy tee, tapered charcoal trousers and white trainers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_silhouette_b',
    context: 'style_battle_silhouette',
    depictedGarments: [
      'Navy crewneck tee',
      'Charcoal straight trousers',
      'White trainers',
    ],
    canonicalAttributes: {'fit': 'straight', 'category': 'trousers'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a navy tee, straight charcoal trousers and white trainers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_formality_a',
    context: 'style_battle_formality',
    depictedGarments: ['Light shirt', 'Chinos', 'Loafers'],
    canonicalAttributes: {'formality': 'smart_casual'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a smart-casual shirt and chinos outfit.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_formality_b',
    context: 'style_battle_formality',
    depictedGarments: ['Navy tailored suit', 'Dress shirt', 'Leather shoes'],
    canonicalAttributes: {'formality': 'formal'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a formal navy suit and leather dress shoes.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_aesthetic_a',
    context: 'style_battle_aesthetic',
    depictedGarments: ['Relaxed tee', 'Cargo trousers', 'Sneakers'],
    canonicalAttributes: {'aesthetic': 'streetwear'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a streetwear tee, cargo trousers and sneakers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_aesthetic_b',
    context: 'style_battle_aesthetic',
    depictedGarments: ['Knit polo', 'Pleated trousers', 'Loafers'],
    canonicalAttributes: {'aesthetic': 'smart_casual'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a knit polo, tailored trousers and loafers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_combination_a',
    context: 'style_battle_combination',
    depictedGarments: ['Rust overshirt', 'Dark jeans', 'Casual shoes'],
    canonicalAttributes: {'combination': 'layered_casual'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a rust overshirt layered over dark jeans.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_combination_b',
    context: 'style_battle_combination',
    depictedGarments: ['Green overshirt', 'Light trousers', 'Loafers'],
    canonicalAttributes: {'combination': 'polished_casual'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a green overshirt paired with light trousers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_dream',
    context: 'dream_outfit_builder',
    depictedGarments: [
      'Pale blue oxford shirt',
      'Navy straight trousers',
      'Beige jacket',
      'Brown loafers',
    ],
    canonicalAttributes: {'occasion': 'smart_casual', 'palette': 'navy_beige'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man on a sunlit terrace wearing a pale blue oxford shirt, beige jacket, navy trousers and brown loafers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_budget',
    context: 'discovery_budget_example',
    depictedGarments: [
      'Cream crewneck tee',
      'Dark straight jeans',
      'Off-white canvas trainers',
    ],
    canonicalAttributes: {'occasion': 'casual', 'palette': 'neutral'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man wearing a cream tee, dark straight jeans and off-white canvas trainers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_inspiration_fusion',
    context: 'discovery_inspiration',
    depictedGarments: [
      'Ivory mandarin-collar short kurta',
      'Charcoal linen overshirt',
      'Olive-charcoal pleated trousers',
      'Brown leather loafers',
    ],
    canonicalAttributes: {
      'style': 'contemporary_fusion',
      'occasion': 'festive_smart',
    },
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man in a sunlit sandstone courtyard wearing an ivory mandarin-collar kurta under a charcoal linen overshirt with pleated trousers and loafers.',
  ),
  Wp4AssetMetadata(
    assetId: 'wp4_inspiration_weekend',
    context: 'discovery_inspiration',
    depictedGarments: [
      'Sage-green knit polo',
      'Off-white relaxed straight chinos',
      'Brown leather watch',
      'White suede sneakers',
    ],
    canonicalAttributes: {'style': 'elevated_casual', 'occasion': 'weekend'},
    provenance: 'ai_generated_editorial_indian_male',
    responsiveVariants: [320, 640],
    accessibilityDescription:
        'Indian man walking along a tree-lined boulevard in a sage-green knit polo, off-white chinos and white suede sneakers.',
  ),
];

class StyleBattleOutcomeContract {
  const StyleBattleOutcomeContract({
    required this.comparisonId,
    required this.battleId,
    required this.intendedAttribute,
    required this.choiceName,
    required this.evidenceEligibility,
    required this.scopedAttributeSignal,
    required this.overallLookSignal,
    required this.isNegativeEvidence,
    required this.reactionTag,
    required this.accountScoped,
    required this.authVersion,
  });

  final String comparisonId;
  final String battleId;
  final String intendedAttribute;
  final String choiceName;
  final BattleEvidenceEligibility evidenceEligibility;
  final String? scopedAttributeSignal;
  final String? overallLookSignal;

  /// Skip must never create negative evidence; Neither records no preference
  /// without fabricating an isolated negative attribute signal.
  final bool isNegativeEvidence;
  final String? reactionTag;
  final bool accountScoped;
  final int authVersion;

  Map<String, Object?> toJson() => {
    'comparisonId': comparisonId,
    'battleId': battleId,
    'intendedAttribute': intendedAttribute,
    'choice': choiceName,
    'evidenceEligibility': evidenceEligibility.name,
    'scopedAttributeSignal': scopedAttributeSignal,
    'overallLookSignal': overallLookSignal,
    'isNegativeEvidence': isNegativeEvidence,
    'reactionTag': reactionTag,
    'accountScoped': accountScoped,
    'authVersion': authVersion,
  };
}

class DreamOutfitPiece {
  const DreamOutfitPiece({
    required this.slot,
    required this.targetId,
    required this.label,
    required this.source,
    required this.isSelected,
  });

  final DreamOutfitSlot slot;
  final String? targetId;
  final String label;
  final OutfitPieceSource source;
  final bool isSelected;

  Map<String, Object?> toJson() => {
    'slot': slot.name,
    'targetId': targetId,
    'label': label,
    'source': source.name,
    'isSelected': isSelected,
  };
}

class DreamOutfitSelectionContract {
  const DreamOutfitSelectionContract({
    required this.draftId,
    required this.pieces,
    required this.wearIntent,
    required this.savedInSession,
    required this.accountScoped,
    required this.authVersion,
  });

  final String draftId;
  final Map<DreamOutfitSlot, DreamOutfitPiece> pieces;
  final bool wearIntent;
  final bool savedInSession;
  final bool accountScoped;
  final int authVersion;

  List<DreamOutfitSlot> get missingRequiredSlots => [
    for (final slot in const [
      DreamOutfitSlot.top,
      DreamOutfitSlot.bottom,
      DreamOutfitSlot.footwear,
    ])
      if (!(pieces[slot]?.isSelected ?? false)) slot,
  ];

  bool get isComplete => missingRequiredSlots.isEmpty;

  Map<String, Object?> toJson() => {
    'draftId': draftId,
    'pieces': {
      for (final entry in pieces.entries) entry.key.name: entry.value.toJson(),
    },
    'wearIntent': wearIntent,
    'isComplete': isComplete,
    'missingRequiredSlots': [
      for (final slot in missingRequiredSlots) slot.name,
    ],
    'savedInSession': savedInSession,
    'accountScoped': accountScoped,
    'authVersion': authVersion,
  };
}
