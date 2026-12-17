import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/domain/wp4_interaction_contracts.dart';

export 'package:fansivibe/features/discover/domain/wp4_interaction_contracts.dart';

enum BattleChoice { a, b, both, neither, skip }

class StyleBattle {
  const StyleBattle(
    this.id,
    this.dimension,
    this.a,
    this.b,
    this.metadata,
    this.confounds, {
    this.scopedReaction = false,
    String? stableComparisonId,
    String? intendedAttribute,
    String? matchedCharacteristics,
    BattleEvidenceEligibility? evidenceEligibility,
  }) : stableComparisonId = stableComparisonId ?? 'wp4_battle_${id}_v1',
       intendedAttribute = intendedAttribute ?? id,
       matchedCharacteristics =
           matchedCharacteristics ??
           'Studio backdrop, lighting, model pose and unaffected pieces held steady where noted',
       evidenceEligibility =
           evidenceEligibility ??
           (scopedReaction
               ? BattleEvidenceEligibility.scopedAttribute
               : BattleEvidenceEligibility.overallLookOnly);

  final String id;
  final String stableComparisonId;
  final String dimension;
  final String intendedAttribute;
  final String a;
  final String b;
  final String metadata;
  final String matchedCharacteristics;
  final String confounds;

  /// An explicit reaction may describe this attribute in this session.
  /// No generated pair qualifies for durable suggestion evidence in WP4.
  final bool scopedReaction;
  final BattleEvidenceEligibility evidenceEligibility;

  String get evidenceScopeLabel =>
      evidenceEligibility == BattleEvidenceEligibility.scopedAttribute
      ? 'Scoped attribute contrast · session-only reaction'
      : 'Overall look direction · multiple visual details vary';

  String? direction(BattleChoice choice) => switch (choice) {
    BattleChoice.a => a,
    BattleChoice.b => b,
    BattleChoice.both => 'Both: $a and $b',
    BattleChoice.neither || BattleChoice.skip => null,
  };

  String? stylingTakeaway(BattleChoice choice) => switch (choice) {
    BattleChoice.a =>
      'Session takeaway: $a stood out for $dimension. Explore catalog outfits for a related occasion below.',
    BattleChoice.b =>
      'Session takeaway: $b stood out for $dimension. Explore catalog outfits for a related occasion below.',
    BattleChoice.both => 'Session takeaway: You picked both $a and $b.',
    BattleChoice.neither => null,
    BattleChoice.skip => null,
  };

  String catalogOccasionHint(BattleChoice choice) {
    if (id == 'formality' && choice == BattleChoice.b) return 'formal';
    if (id == 'aesthetic' && choice == BattleChoice.b) return 'smart_casual';
    return 'casual';
  }

  StyleBattleOutcomeContract toOutcomeContract({
    required BattleChoice choice,
    required String? reactionTag,
    required bool accountScoped,
    required int authVersion,
  }) {
    final chosenDirection = direction(choice);
    final hasSelection =
        choice == BattleChoice.a ||
        choice == BattleChoice.b ||
        choice == BattleChoice.both;
    final isPositive = hasSelection && reactionTag != 'Not my style';
    final scopedSignal =
        isPositive &&
            evidenceEligibility == BattleEvidenceEligibility.scopedAttribute
        ? chosenDirection
        : null;
    return StyleBattleOutcomeContract(
      comparisonId: stableComparisonId,
      battleId: id,
      intendedAttribute: intendedAttribute,
      choiceName: choice.name,
      evidenceEligibility: evidenceEligibility,
      scopedAttributeSignal: scopedSignal,
      overallLookSignal: isPositive ? chosenDirection : null,
      isNegativeEvidence: false,
      reactionTag: hasSelection ? reactionTag : null,
      accountScoped: accountScoped,
      authVersion: authVersion,
    );
  }
}

const styleBattles = [
  StyleBattle(
    'color',
    'Color',
    'Navy overshirt',
    'Olive overshirt',
    'Overshirt color: navy / olive',
    'Closely matched tee, trousers, trainers, pose and light. Small texture differences remain.',
    scopedReaction: true,
    stableComparisonId: 'wp4_battle_color_navy_olive_v1',
    intendedAttribute: 'garment_color',
    matchedCharacteristics:
        'Same model, pose, studio background, lighting, white tee, charcoal trousers and white trainers',
    evidenceEligibility: BattleEvidenceEligibility.scopedAttribute,
  ),
  StyleBattle(
    'pattern',
    'Pattern',
    'Blue stripes',
    'Blue checks',
    'Shirt pattern: stripe / check',
    'Jeans and loafers are similar; collar, pattern scale and shirt drape vary.',
    stableComparisonId: 'wp4_battle_pattern_stripe_check_v1',
    intendedAttribute: 'shirt_pattern',
    matchedCharacteristics:
        'Same model, pose, studio background, lighting, blue jeans and brown loafers',
    evidenceEligibility: BattleEvidenceEligibility.overallLookOnly,
  ),
  StyleBattle(
    'silhouette',
    'Fit and silhouette',
    'Tapered trousers',
    'Straight trousers',
    'Trouser silhouette: tapered / straight',
    'The navy tee and trainers are similar; hems and trouser drape also change.',
    stableComparisonId: 'wp4_battle_silhouette_tapered_straight_v1',
    intendedAttribute: 'trouser_silhouette',
    matchedCharacteristics:
        'Same model, pose, studio background, lighting, navy tee and white trainers',
    evidenceEligibility: BattleEvidenceEligibility.overallLookOnly,
  ),
  StyleBattle(
    'formality',
    'Formality',
    'Shirt and chinos',
    'Navy suit',
    'Whole outfit: smart casual / formal',
    'Shirt, tailoring and footwear change together.',
    stableComparisonId: 'wp4_battle_formality_smart_formal_v1',
    intendedAttribute: 'outfit_formality',
    matchedCharacteristics: 'Studio backdrop and neutral lighting',
    evidenceEligibility: BattleEvidenceEligibility.overallLookOnly,
  ),
  StyleBattle(
    'aesthetic',
    'Aesthetic',
    'Tee and cargo trousers',
    'Knit polo and trousers',
    'Whole outfit: streetwear / smart casual',
    'Color, fabrics and silhouettes change together.',
    stableComparisonId: 'wp4_battle_aesthetic_street_smart_v1',
    intendedAttribute: 'style_aesthetic',
    matchedCharacteristics: 'Studio backdrop and full-body framing',
    evidenceEligibility: BattleEvidenceEligibility.overallLookOnly,
  ),
  StyleBattle(
    'combination',
    'Garment combinations',
    'Rust overshirt and jeans',
    'Green overshirt and light trousers',
    'Whole outfit: layered casual / polished casual',
    'Overshirt, trousers and footwear change together.',
    stableComparisonId: 'wp4_battle_combination_layered_polished_v1',
    intendedAttribute: 'garment_combination',
    matchedCharacteristics:
        'Layered overshirt silhouette and neutral studio light',
    evidenceEligibility: BattleEvidenceEligibility.overallLookOnly,
  ),
];

const String dreamUnselectedLabel = 'Not selected yet';

const Map<String, List<String>> dreamOutfitOptions = {
  'Top': [
    'Pale blue oxford shirt',
    'Cream crewneck tee',
    'Ivory mandarin kurta',
    dreamUnselectedLabel,
  ],
  'Bottom': [
    'Navy straight trousers',
    'Dark indigo jeans',
    'Off-white relaxed chinos',
    dreamUnselectedLabel,
  ],
  'Footwear': [
    'Brown loafers',
    'Off-white canvas trainers',
    dreamUnselectedLabel,
  ],
  'Layer': ['Beige jacket', 'Navy overshirt', 'No layer'],
  'Accessory': [
    'Brown leather watch',
    'Minimalist silver watch',
    'No accessory',
  ],
};

String? dreamOutfitTargetId(DreamOutfitSlot slot, String label) {
  if (label == dreamUnselectedLabel ||
      label == 'No layer' ||
      label == 'No accessory') {
    return null;
  }
  final slug = label
      .toLowerCase()
      .replaceAll(RegExp(r'[^a-z0-9]+'), '_')
      .replaceAll(RegExp(r'^_+|_+$'), '');
  return 'illustrative_${slot.name}_$slug';
}

DreamOutfitSelectionContract buildDreamOutfitContract({
  required Map<String, String> pieces,
  required bool wearIntent,
  required bool savedInSession,
  required bool accountScoped,
  required int authVersion,
}) {
  final mapped = <DreamOutfitSlot, DreamOutfitPiece>{};
  for (final slot in DreamOutfitSlot.values) {
    final label =
        pieces[slot.label] ??
        (slot == DreamOutfitSlot.layer
            ? 'No layer'
            : slot == DreamOutfitSlot.accessory
            ? 'No accessory'
            : dreamUnselectedLabel);
    final targetId = dreamOutfitTargetId(slot, label);
    mapped[slot] = DreamOutfitPiece(
      slot: slot,
      targetId: targetId,
      label: label,
      source: OutfitPieceSource.illustrative,
      isSelected: targetId != null,
    );
  }
  final draftKey = mapped.values.map((p) => p.targetId ?? 'none').join('__');
  return DreamOutfitSelectionContract(
    draftId: 'wp4_dream_draft_$draftKey',
    pieces: mapped,
    wearIntent: wearIntent,
    savedInSession: savedInSession,
    accountScoped: accountScoped,
    authVersion: authVersion,
  );
}

bool qualifiesForInrCap({
  required double? price,
  required String currency,
  required double cap,
}) =>
    price != null &&
    price.isFinite &&
    price >= 0 &&
    price <= cap &&
    currency.trim().toUpperCase() == 'INR';

/// Check visible catalog components as well as the reported subtotal.
double? verifiedLookSubtotal(CompleteLook look, double cap) {
  final subtotal = look.totalCatalogPrice;
  final categories = look.slots.values.map((item) => item.category).toSet();
  if (subtotal == null ||
      look.containsSyntheticFixtures ||
      !categories.containsAll({'tops', 'bottoms', 'footwear'}) ||
      !qualifiesForInrCap(price: subtotal, currency: look.currency, cap: cap)) {
    return null;
  }
  var total = 0.0;
  for (final item in look.slots.values) {
    if (!item.isCatalog ||
        item.isSyntheticFixture ||
        !qualifiesForInrCap(
          price: item.price,
          currency: item.currency,
          cap: cap,
        )) {
      return null;
    }
    total += item.price!;
  }
  if (total > cap || (subtotal - total).abs() > 0.005) {
    return null;
  }
  return total;
}

String outfitCombinationExplanation(Map<String, String> pieces) {
  final top = pieces['Top'] ?? 'Pale blue oxford shirt';
  final bottom = pieces['Bottom'] ?? 'Navy straight trousers';
  final footwear = pieces['Footwear'] ?? 'Brown loafers';
  final layer = pieces['Layer'] ?? 'No layer';
  final accessory = pieces['Accessory'] ?? 'No accessory';

  final missing = <String>[
    if (top == dreamUnselectedLabel) 'a top',
    if (bottom == dreamUnselectedLabel) 'bottoms',
    if (footwear == dreamUnselectedLabel) 'footwear',
  ];
  if (missing.isNotEmpty) {
    final chosen = <String>[
      if (top != dreamUnselectedLabel) top,
      if (bottom != dreamUnselectedLabel) bottom,
      if (footwear != dreamUnselectedLabel) footwear,
      if (layer != 'No layer') layer,
      if (accessory != 'No accessory') accessory,
    ];
    final currentSummary = chosen.isEmpty
        ? 'No pieces selected yet.'
        : 'Current draft: ${chosen.join(', ')}.';
    return '$currentSummary Add ${missing.join(' and ')} to complete the base outfit.';
  }

  final base = switch (bottom) {
    'Navy straight trousers' => 'deep navy trousers',
    'Off-white relaxed chinos' => 'crisp off-white chinos',
    _ => 'dark indigo denim',
  };
  final finish = footwear == 'Brown loafers'
      ? 'Brown loafers add a polished finish'
      : 'Canvas trainers keep the look relaxed';
  final layerNote = layer == 'No layer'
      ? 'wearing the $top cleanly on its own'
      : 'adding a $layer for structure';
  final accessoryNote = accessory == 'No accessory'
      ? ''
      : ' Finished with a $accessory.';
  return '$finish to $base, $layerNote.$accessoryNote';
}
