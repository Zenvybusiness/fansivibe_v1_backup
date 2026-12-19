import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';

/// Curated, non-endorsement visual reference library for Grooming Advisor.
///
/// Covers Skin care, Beard care, Hair care, and Tools & products using
/// verified local assets.
abstract final class GroomingVisualLibrary {
  static const String nonEndorsementNotice =
      'Reference imagery illustrates product categories and techniques only — it is not a brand endorsement and no single formula suits every skin or hair type.';

  static const List<GroomingVisualEntry> entries = [
    // ── Skin care (5) ──
    GroomingVisualEntry(
      id: 'skin_cleansing',
      category: GroomingVisualCategory.skinCare,
      title: 'Gentle Facial Cleanser',
      assetPath: 'assets/images/grooming/skin_cleansing.jpg',
      whatItIs: 'Mild cream or gel wash formulated for facial skin.',
      usedFor:
          'Removing daily oil, sweat, and surface debris without stripping.',
      whenAppropriate:
          'Daily evening wash for all skin types; morning + evening if oily.',
      usageGuidance:
          'Massage a dime-sized amount onto damp skin with lukewarm water for 30 seconds.',
      cautions:
          'Avoid hot water or harsh bar soaps, which can worsen dryness and redness.',
      relatedStepIds: ['skin_cleanse'],
    ),
    GroomingVisualEntry(
      id: 'skin_moisturizing',
      category: GroomingVisualCategory.skinCare,
      title: 'Daily Facial Moisturizer',
      assetPath: 'assets/images/grooming/skin_moisturizing.jpg',
      whatItIs: 'Lightweight lotion, gel, or barrier cream.',
      usedFor: 'Locking in hydration and supporting the skin barrier.',
      whenAppropriate:
          'After cleansing or shaving while skin is slightly damp.',
      usageGuidance:
          'Apply a pea-to-nickel sized amount evenly across face and neck.',
      cautions:
          'Choose fragrance-free and alcohol-free formulas if you experience stinging.',
      relatedStepIds: ['skin_moisturize_spf'],
    ),
    GroomingVisualEntry(
      id: 'skin_sunscreen',
      category: GroomingVisualCategory.skinCare,
      title: 'Broad-Spectrum Sunscreen (SPF 30+)',
      assetPath: 'assets/images/grooming/skin_sunscreen.jpg',
      whatItIs: 'Daytime UV protection lotion or fluid.',
      usedFor: 'Protecting exposed skin from daily UVA/UVB exposure.',
      whenAppropriate: 'Every morning as the final skincare step.',
      usageGuidance:
          'Apply generously to face, ears, and neck 15 minutes before sun exposure.',
      cautions:
          'Patch-test near the eye area if sensitive; reapply during extended outdoor time.',
      relatedStepIds: ['skin_moisturize_spf'],
    ),
    GroomingVisualEntry(
      id: 'skin_exfoliation',
      category: GroomingVisualCategory.skinCare,
      title: 'Gentle Exfoliation',
      assetPath: 'assets/images/grooming/skin_exfoliation.jpg',
      whatItIs: 'Mild chemical exfoliant (PHA/lactic/BHA) or soft cloth.',
      usedFor: 'Loosening surface buildup and helping reduce ingrown hairs.',
      whenAppropriate: 'Once weekly when skin is calm and not freshly shaved.',
      usageGuidance:
          'Use on clean skin in the evening and follow immediately with moisturizer.',
      cautions:
          'Skip if skin is irritated, sunburned, or broken; never stack multiple acids.',
      relatedStepIds: ['skin_weekly_exfoliate'],
    ),
    GroomingVisualEntry(
      id: 'skin_routine',
      category: GroomingVisualCategory.skinCare,
      title: 'Core Daily Routine Setup',
      assetPath: 'assets/images/grooming/skin_routine.jpg',
      whatItIs: 'Simple 2–3 step sequence: cleanse, moisturize, protect.',
      usedFor: 'Keeping daily skin care consistent without clutter.',
      whenAppropriate: 'Starting or simplifying a sustainable daily habit.',
      usageGuidance:
          'Keep only the essentials visible on your counter so the routine fits 2–3 minutes.',
      cautions:
          'Introduce one new product at a time so you can identify any sensitivity.',
      relatedStepIds: [
        'skin_cleanse',
        'skin_moisturize_spf',
        'skin_daily_essentials',
      ],
    ),

    // ── Beard care (6) ──
    GroomingVisualEntry(
      id: 'beard_washing',
      category: GroomingVisualCategory.beardCare,
      title: 'Beard Washing',
      assetPath: 'assets/images/grooming/beard_washing.jpg',
      whatItIs: 'Dedicated mild beard wash or gentle sulfate-free cleanser.',
      usedFor: 'Cleaning trapped oil, food, and dry skin beneath facial hair.',
      whenAppropriate: '2–3 times per week (more often after heavy workouts).',
      usageGuidance:
          'Work lather down to the skin beneath the beard, then rinse thoroughly.',
      cautions:
          'Washing too often with harsh scalp shampoo can dry out coarse beard hair.',
      relatedStepIds: ['beard_weekly_wash'],
    ),
    GroomingVisualEntry(
      id: 'beard_conditioning',
      category: GroomingVisualCategory.beardCare,
      title: 'Beard Conditioning',
      assetPath: 'assets/images/grooming/beard_conditioning.jpg',
      whatItIs: 'Softening beard conditioner or balm.',
      usedFor:
          'Reducing coarseness and making medium/long beards easier to comb.',
      whenAppropriate: '2–3 times weekly after washing.',
      usageGuidance:
          'Leave on for 1–2 minutes in the shower before rinsing with lukewarm water.',
      cautions: 'Rinse well to avoid residue buildup on the jawline.',
      relatedStepIds: ['beard_daily_condition', 'beard_weekly_wash'],
    ),
    GroomingVisualEntry(
      id: 'beard_oil',
      category: GroomingVisualCategory.beardCare,
      title: 'Beard Oil Application',
      assetPath: 'assets/images/grooming/beard_oil.jpg',
      whatItIs: 'Lightweight carrier-oil blend for skin and beard hair.',
      usedFor:
          'Hydrating the skin under the beard and reducing itch or flaking.',
      whenAppropriate: 'Daily after showering on towel-dried facial hair.',
      usageGuidance:
          'Warm 2–4 drops between palms, massage into the skin first, then smooth outward.',
      cautions:
          'Select unscented oils if you have fragrance sensitivity or acne-prone skin.',
      relatedStepIds: ['beard_daily_condition'],
    ),
    GroomingVisualEntry(
      id: 'beard_brushing',
      category: GroomingVisualCategory.beardCare,
      title: 'Brushing & Combing',
      assetPath: 'assets/images/grooming/beard_brushing.jpg',
      whatItIs: 'Boar-bristle brush or wide-tooth beard comb.',
      usedFor: 'Distributing natural oils and training beard hair downward.',
      whenAppropriate: 'Daily after applying beard oil or before trimming.',
      usageGuidance:
          'Brush gently downward with the grain; detangle longer beards from tips upward.',
      cautions:
          'Avoid aggressive brushing on dry, tangled hair which can cause breakage.',
      relatedStepIds: ['beard_daily_condition'],
    ),
    GroomingVisualEntry(
      id: 'beard_trimming',
      category: GroomingVisualCategory.beardCare,
      title: 'Guarded Beard Trimming',
      assetPath: 'assets/images/grooming/beard_trimming.jpg',
      whatItIs: 'Even length maintenance using clipper guards.',
      usedFor: 'Keeping beard bulk uniform and preventing stray overhang.',
      whenAppropriate: 'Every 3–7 days depending on target length.',
      usageGuidance:
          'Always trim a completely dry, combed beard; start one guard size longer than target.',
      cautions:
          'Never trim wet beard hair — it shrinks as it dries and can end up uneven.',
      relatedStepIds: ['beard_weekly_wash'],
    ),
    GroomingVisualEntry(
      id: 'beard_lines',
      category: GroomingVisualCategory.beardCare,
      title: 'Neckline & Cheek-Line Tidying',
      assetPath: 'assets/images/grooming/beard_lines.jpg',
      whatItIs: 'Precision edging around the upper cheeks and lower neck.',
      usedFor: 'Creating clean contrast without cutting too high into the jaw.',
      whenAppropriate:
          '2–3 times weekly for defined styles; weekly for natural styles.',
      usageGuidance:
          'Place two fingers above the Adam’s apple as a baseline for the neckline.',
      cautions:
          'On sensitive neck skin, use a detailer or shave with the grain rather than against.',
      relatedStepIds: ['beard_weekly_wash'],
    ),

    // ── Hair care (4) ──
    GroomingVisualEntry(
      id: 'hair_washing',
      category: GroomingVisualCategory.hairCare,
      title: 'Scalp-Focused Washing',
      assetPath: 'assets/images/grooming/hair_washing.jpg',
      whatItIs: 'Gentle shampoo cleanse focused on the scalp.',
      usedFor: 'Removing excess sebum and styling product buildup.',
      whenAppropriate: '2–4 times per week depending on scalp oiliness.',
      usageGuidance:
          'Emulsify a small amount in hands and massage the scalp with fingertips.',
      cautions:
          'Avoid scratching with fingernails; overwashing can trigger dryness.',
      relatedStepIds: ['hair_daily_style', 'hair_weekly_condition'],
    ),
    GroomingVisualEntry(
      id: 'hair_conditioning',
      category: GroomingVisualCategory.hairCare,
      title: 'Hair Conditioning',
      assetPath: 'assets/images/grooming/hair_conditioning.jpg',
      whatItIs: 'Moisturizing rinse-out conditioner.',
      usedFor: 'Softening hair strands and reducing frizz or tangles.',
      whenAppropriate:
          'After shampooing, especially on medium/long or wavy hair.',
      usageGuidance:
          'Apply from mid-lengths to ends, wait 1–2 minutes, then rinse cleanly.',
      cautions:
          'Keep heavy conditioners off the scalp if your roots get oily quickly.',
      relatedStepIds: ['hair_weekly_condition'],
    ),
    GroomingVisualEntry(
      id: 'hair_scalp',
      category: GroomingVisualCategory.hairCare,
      title: 'Scalp Comfort & Rinse',
      assetPath: 'assets/images/grooming/hair_scalp.jpg',
      whatItIs: 'Balanced scalp care between full wash days.',
      usedFor: 'Maintaining scalp comfort without stripping natural oils.',
      whenAppropriate: 'On non-shampoo days or after light sweating.',
      usageGuidance:
          'Rinse with lukewarm water and gently pat dry with a clean towel.',
      cautions:
          'Persistent flaking or itching should be evaluated by a qualified clinician.',
      relatedStepIds: ['hair_daily_style'],
    ),
    GroomingVisualEntry(
      id: 'hair_styling',
      category: GroomingVisualCategory.hairCare,
      title: 'Lightweight Daily Styling',
      assetPath: 'assets/images/grooming/hair_styling.jpg',
      whatItIs: 'Low-weight cream, paste, or leave-in styler.',
      usedFor: 'Adding natural control and shape without stiff residue.',
      whenAppropriate: 'Daily on towel-dried or damp hair.',
      usageGuidance:
          'Start with a pea-sized amount rubbed evenly across palms before working through hair.',
      cautions:
          'Wash out heavy waxes before sleep to prevent transfer onto pillowcases.',
      relatedStepIds: ['hair_daily_style', 'monthly_trim_check'],
    ),

    // ── Tools & products (6) ──
    GroomingVisualEntry(
      id: 'tool_trimmer',
      category: GroomingVisualCategory.toolsAndProducts,
      title: 'Beard Trimmer & Guards',
      assetPath: 'assets/images/grooming/tool_trimmer.jpg',
      whatItIs: 'Adjustable electric trimmer with snap-on length guards.',
      usedFor: 'Controlling beard length and tidying neck/cheek edges.',
      whenAppropriate: 'Weekly or twice-weekly beard maintenance.',
      usageGuidance:
          'Brush out hair clippings after each use and oil metal blades monthly.',
      cautions:
          'Sanitize guards regularly; dull blades pull hair and irritate skin.',
      relatedStepIds: ['monthly_tool_reset'],
    ),
    GroomingVisualEntry(
      id: 'tool_comb_brush',
      category: GroomingVisualCategory.toolsAndProducts,
      title: 'Combs & Brushes',
      assetPath: 'assets/images/grooming/tool_comb_brush.jpg',
      whatItIs: 'Wide-tooth comb and soft bristle brush.',
      usedFor: 'Detangling hair/beard and distributing oils evenly.',
      whenAppropriate: 'Daily grooming and pre-trim prep.',
      usageGuidance:
          'Wash combs and brushes weekly in warm soapy water and air-dry.',
      cautions:
          'Replace brushes with bent or sharp pins that can scratch the scalp or face.',
      relatedStepIds: ['hygiene_weekly_nails_tools', 'beard_daily_condition'],
    ),
    GroomingVisualEntry(
      id: 'tool_cleanser',
      category: GroomingVisualCategory.toolsAndProducts,
      title: 'Cleanser Category Reference',
      assetPath: 'assets/images/grooming/tool_cleanser.jpg',
      whatItIs: 'Non-stripping facial or beard cleanser.',
      usedFor: 'Gentle daily removal of oil and impurities.',
      whenAppropriate: 'Everyday skin and beard hygiene.',
      usageGuidance:
          'Check labels for "fragrance-free" or "gentle" if you have sensitive skin.',
      cautions: 'Discontinue use if tightness, burning, or rash develops.',
      relatedStepIds: ['skin_cleanse', 'hygiene_daily_essentials'],
    ),
    GroomingVisualEntry(
      id: 'tool_moisturizer',
      category: GroomingVisualCategory.toolsAndProducts,
      title: 'Moisturizer Category Reference',
      assetPath: 'assets/images/grooming/tool_moisturizer.jpg',
      whatItIs: 'Hydrating lotion or gel-cream.',
      usedFor: 'Maintaining skin softness and barrier comfort.',
      whenAppropriate: 'Daily after washing or shaving.',
      usageGuidance:
          'Pick lighter gels for oily skin and richer creams for dry skin.',
      cautions: 'Patch-test new formulas on the jawline for 24–48 hours first.',
      relatedStepIds: ['skin_moisturize_spf'],
    ),
    GroomingVisualEntry(
      id: 'tool_beard_oil',
      category: GroomingVisualCategory.toolsAndProducts,
      title: 'Beard Oils & Conditioners',
      assetPath: 'assets/images/grooming/tool_beard_oil.jpg',
      whatItIs: 'Conditioning oils and wash-off beard softeners.',
      usedFor: 'Preventing beard brittleness and dry skin underneath.',
      whenAppropriate: 'Stubble, short, medium, and full beards.',
      usageGuidance:
          'Use 2–3 drops for short beards and 4–6 drops for fuller lengths.',
      cautions:
          'Avoid essential-oil heavy blends if your skin reacts to fragrance.',
      relatedStepIds: ['beard_daily_condition', 'beard_weekly_wash'],
    ),
    GroomingVisualEntry(
      id: 'tool_towel',
      category: GroomingVisualCategory.toolsAndProducts,
      title: 'Clean Towels & Linen',
      assetPath: 'assets/images/grooming/tool_towel.jpg',
      whatItIs: 'Dedicated clean face towel and fresh pillowcases.',
      usedFor: 'Patting skin dry gently without transferring bacteria or oil.',
      whenAppropriate: 'After every wash and weekly linen refresh.',
      usageGuidance:
          'Pat rather than rub facial skin; swap face towels every 2–3 days.',
      cautions:
          'Rough, damp, or shared towels can worsen skin irritation and breakouts.',
      relatedStepIds: ['hygiene_weekly_nails_tools', 'skin_cleanse'],
    ),
  ];

  static GroomingVisualEntry? byId(String? id) {
    if (id == null) return null;
    for (final entry in entries) {
      if (entry.id == id) return entry;
    }
    return null;
  }

  static List<GroomingVisualEntry> byCategory(GroomingVisualCategory category) {
    return entries.where((e) => e.category == category).toList(growable: false);
  }

  static List<GroomingVisualEntry> forFocusAreas(
    Set<GroomingFocusArea> focusAreas,
  ) {
    final result = <GroomingVisualEntry>[];
    if (focusAreas.contains(GroomingFocusArea.skinCare)) {
      result.addAll(byCategory(GroomingVisualCategory.skinCare));
    }
    if (focusAreas.contains(GroomingFocusArea.beardCare)) {
      result.addAll(byCategory(GroomingVisualCategory.beardCare));
    }
    if (focusAreas.contains(GroomingFocusArea.hairCare)) {
      result.addAll(byCategory(GroomingVisualCategory.hairCare));
    }
    if (focusAreas.contains(GroomingFocusArea.generalHygiene) ||
        result.isEmpty) {
      result.addAll(byCategory(GroomingVisualCategory.toolsAndProducts));
    }
    return result;
  }
}
