import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/shared/advisor_context/grooming_sensitivity_context.dart';

/// Deterministic, explainable rule engine for Beard Advisor.
///
/// Never invents face-shape, facial-measurement, or beard-density results
/// when missing.
abstract final class BeardAdvisorEngine {
  static const List<BeardCatalogEntry> catalog = [
    BeardCatalogEntry(
      id: 'beard-clean-shaven',
      name: 'Clean-Shaven Finish',
      assetPath: 'assets/images/beard/beard_clean_shaven.jpg',
      tagline: 'Smooth, open jawline with zero facial hair bulk',
      overallAppearance:
          'A clean, polished finish that highlights your natural jawline without beard upkeep.',
      lengthCategory: 'Clean-shaven (0 mm)',
      shapeCharacteristics:
          'Open jaw and cheeks with zero facial hair silhouette.',
      cheekLineCharacteristics: 'None — full cheek shave.',
      necklineCharacteristics: 'Smoothly shaved neck and jawline.',
      maintenanceEffort: 'medium',
      coverageConsiderations:
          'Works regardless of facial hair density or patchiness.',
      compatibleConstraints: [
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidSharpLines,
      ],
      incompatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.avoidDailyRazor,
      ],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_clean_shaven.jpg',
          viewLabel: 'Front view',
          caption: 'Smooth jawline with zero facial hair bulk.',
        ),
      ],
      negativeNoteKeywords: ['clean', 'clean-shaven', 'shaven', 'no beard'],
      supportedGoals: [BeardGoal.cleanShaven],
      supportedAppearances: [
        BeardAppearanceStyle.minimal,
        BeardAppearanceStyle.wellGroomed,
        BeardAppearanceStyle.sharp,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: false,
      requiresMoustacheCoverage: false,
      hasMoustache: false,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: true,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.clean,
        cheekLine: BeardCheekLine.natural,
        neckline: BeardNeckline.naturalClean,
        sideburnTransition: BeardSideburnTransition.tapered,
        finish: BeardFinish.naturalMatte,
      ),
      maintenanceCadence: 'Shave every 1–3 days depending on growth speed.',
      trimmingGuidance:
          'Shave with the grain using warm water and a soothing post-shave balm.',
      bestFor: 'Minimalist routines and clean, sharp presentation',
    ),
    BeardCatalogEntry(
      id: 'beard-designer-stubble',
      name: 'Light Stubble',
      assetPath: 'assets/images/beard/beard_light_stubble.jpg',
      tagline: 'Low-bulk 2–4 mm shadow with natural cheek edges',
      overallAppearance:
          'Even short stubble that adds subtle definition while staying easy to maintain.',
      lengthCategory: 'Light stubble (2–4 mm)',
      shapeCharacteristics:
          'Close, uniform facial shadow following your natural jaw contour.',
      cheekLineCharacteristics: 'Natural or lightly tidied upper cheek border.',
      necklineCharacteristics: 'Clean edge two fingers above the Adam’s apple.',
      maintenanceEffort: 'low',
      coverageConsiderations:
          'Forgiving on mild patchiness; works best with even or lightly varied growth.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.keepNaturalCheekLine,
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidDailyRazor,
        BeardConstraintOptions.sensitiveNeckSkin,
      ],
      incompatibleConstraints: [],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_light_stubble.jpg',
          viewLabel: 'Front view',
          caption: '2–4 mm even shadow with natural cheek transition.',
        ),
      ],
      negativeNoteKeywords: ['stubble', 'light stubble', 'designer stubble'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.minimal,
        BeardAppearanceStyle.natural,
        BeardAppearanceStyle.wellGroomed,
        BeardAppearanceStyle.rugged,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: false,
      requiresMoustacheCoverage: false,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.stubble,
        cheekLine: BeardCheekLine.natural,
        neckline: BeardNeckline.twoFingersAbove,
        sideburnTransition: BeardSideburnTransition.blended,
        finish: BeardFinish.naturalMatte,
      ),
      maintenanceCadence: 'Trim every 3–4 days with a 2–4 mm guard.',
      trimmingGuidance:
          'Keep the neckline clean two fingers above the Adam’s apple and leave cheeks natural.',
      bestFor: 'Low-effort definition and sensitive-skin comfort',
    ),
    BeardCatalogEntry(
      id: 'beard-heavy-stubble',
      name: 'Heavy Stubble',
      assetPath: 'assets/images/beard/beard_heavy_stubble.jpg',
      tagline: 'Textured 5–6 mm shadow with stronger jaw presence',
      overallAppearance:
          'Denser stubble that frames the lower face clearly without committing to full beard bulk.',
      lengthCategory: 'Heavy stubble (5–6 mm)',
      shapeCharacteristics:
          'Defined lower-face coverage with slightly fuller chin and moustache weight.',
      cheekLineCharacteristics:
          'Softly tapered cheek line to avoid harsh grow-out.',
      necklineCharacteristics:
          'Clean neckline two fingers above the Adam’s apple.',
      maintenanceEffort: 'low',
      coverageConsiderations:
          'Benefits from moderate cheek and jaw coverage to look cohesive.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.keepNaturalCheekLine,
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidDailyRazor,
        BeardConstraintOptions.sensitiveNeckSkin,
      ],
      incompatibleConstraints: [],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_heavy_stubble.jpg',
          viewLabel: 'Front view',
          caption: '5–6 mm textured shadow with softly tapered cheek edges.',
        ),
      ],
      negativeNoteKeywords: ['stubble', 'heavy stubble'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.rugged,
        BeardAppearanceStyle.natural,
        BeardAppearanceStyle.wellGroomed,
      ],
      requiresFullCheeks: true,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: false,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.softlyTapered,
        neckline: BeardNeckline.twoFingersAbove,
        sideburnTransition: BeardSideburnTransition.blended,
        finish: BeardFinish.naturalMatte,
      ),
      maintenanceCadence: 'Trim every 4–5 days with a 5–6 mm guard.',
      trimmingGuidance:
          'Use a 5–6 mm guard overall and taper sideburns cleanly into your haircut.',
      bestFor: 'Balanced texture without long-beard upkeep',
    ),
    BeardCatalogEntry(
      id: 'beard-short-boxed',
      name: 'Short Boxed Beard',
      assetPath: 'assets/images/beard/beard_short_boxed.jpg',
      sideAssetPath: 'assets/images/beard/beard_short_boxed_side.jpg',
      tagline: 'Structured 6–8 mm beard with balanced cheek & neck lines',
      overallAppearance:
          'A neat, proportional short beard that frames the jaw without heavy volume.',
      lengthCategory: 'Short (6–8 mm)',
      shapeCharacteristics:
          'Squared, structured jaw profile with controlled cheek bulk.',
      cheekLineCharacteristics: 'Defined or softly angled cheek line.',
      necklineCharacteristics:
          'Crisp neckline two fingers above the Adam’s apple.',
      maintenanceEffort: 'medium',
      coverageConsiderations:
          'Requires fairly even cheek and jaw coverage for clean upper lines.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidDailyRazor,
      ],
      incompatibleConstraints: [
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.keepNaturalCheekLine,
      ],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_short_boxed.jpg',
          viewLabel: 'Front view',
          caption: 'Structured 6–8 mm short boxed silhouette.',
        ),
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_short_boxed_side.jpg',
          viewLabel: 'Side view',
          caption: 'Tapered sideburn and clean neckline detail.',
        ),
      ],
      negativeNoteKeywords: ['boxed', 'short boxed'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.wellGroomed,
        BeardAppearanceStyle.sharp,
      ],
      requiresFullCheeks: true,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: false,
      hasMoustache: true,
      requiresSharpLines: true,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.defined,
        neckline: BeardNeckline.twoFingersAbove,
        sideburnTransition: BeardSideburnTransition.tapered,
        finish: BeardFinish.crispTrimmed,
      ),
      maintenanceCadence:
          'Trim every 4–5 days and tidy cheek/neck lines twice weekly.',
      trimmingGuidance:
          'Use a 6–8 mm guard overall, taper sideburns into the temple, and define the cheek line.',
      bestFor: 'Structured, work-ready grooming with moderate upkeep',
    ),
    BeardCatalogEntry(
      id: 'beard-corporate',
      name: 'Corporate Beard',
      assetPath: 'assets/images/beard/beard_corporate.jpg',
      tagline:
          'Polished 8–12 mm tailored beard built for professional settings',
      overallAppearance:
          'A tidy, medium-short full beard with blended edges and disciplined bulk.',
      lengthCategory: 'Short–Medium (8–12 mm)',
      shapeCharacteristics:
          'Even, tailored fullness that narrows slightly toward the cheeks.',
      cheekLineCharacteristics:
          'Softly tapered cheek line for a neat, non-severe look.',
      necklineCharacteristics:
          'Cleanly shaped two fingers above the Adam’s apple.',
      maintenanceEffort: 'medium',
      coverageConsiderations: 'Works best with even cheek and chin density.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.keepNaturalCheekLine,
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidDailyRazor,
        BeardConstraintOptions.sensitiveNeckSkin,
      ],
      incompatibleConstraints: [],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_corporate.jpg',
          viewLabel: 'Front view',
          caption: 'Tailored, office-ready proportions with blended cheeks.',
        ),
      ],
      negativeNoteKeywords: ['corporate'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.wellGroomed,
        BeardAppearanceStyle.natural,
      ],
      requiresFullCheeks: true,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: false,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.softlyTapered,
        neckline: BeardNeckline.twoFingersAbove,
        sideburnTransition: BeardSideburnTransition.tapered,
        finish: BeardFinish.conditionedSoft,
      ),
      maintenanceCadence: 'Trim every 5–7 days; condition 2–3 times weekly.',
      trimmingGuidance:
          'Keep cheeks slightly shorter than the chin and blend sideburns smoothly.',
      bestFor: 'Polished workplace appearance with natural-feeling edges',
    ),
    BeardCatalogEntry(
      id: 'beard-full',
      name: 'Full Beard',
      assetPath: 'assets/images/beard/beard_full.jpg',
      sideAssetPath: 'assets/images/beard/beard_full_side.jpg',
      tagline: 'Substantial 15–25 mm beard with sculpted volume',
      overallAppearance:
          'A classic full beard with strong chin depth, balanced cheeks, and a tapered neck.',
      lengthCategory: 'Medium–Long (15–25 mm)',
      shapeCharacteristics:
          'Full jaw and chin silhouette with gradual sideburn taper.',
      cheekLineCharacteristics: 'Natural or softly tapered upper cheek line.',
      necklineCharacteristics: 'Tapered neck fade or clean lower jaw border.',
      maintenanceEffort: 'high',
      coverageConsiderations:
          'Requires consistent cheek, jaw, and chin coverage.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.keepNaturalCheekLine,
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.avoidDailyRazor,
      ],
      incompatibleConstraints: [BeardConstraintOptions.avoidHeavyBulk],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_full.jpg',
          viewLabel: 'Front view',
          caption: 'Balanced full volume across cheeks, chin, and moustache.',
        ),
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_full_side.jpg',
          viewLabel: 'Side view',
          caption: 'Tapered sideburn and sculpted lower jaw profile.',
        ),
      ],
      negativeNoteKeywords: ['full beard', 'full', 'long beard'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.rugged,
        BeardAppearanceStyle.natural,
        BeardAppearanceStyle.wellGroomed,
      ],
      requiresFullCheeks: true,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: true,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.medium,
        cheekLine: BeardCheekLine.softlyTapered,
        neckline: BeardNeckline.taperedFade,
        sideburnTransition: BeardSideburnTransition.tapered,
        finish: BeardFinish.conditionedSoft,
      ),
      maintenanceCadence: 'Shape every 2–3 weeks; daily brush and beard oil.',
      trimmingGuidance:
          'Keep slightly more length at the chin than the cheeks and taper the neck transition.',
      bestFor: 'Dense coverage and patient, conditioned growth',
    ),
    BeardCatalogEntry(
      id: 'beard-classic-goatee',
      name: 'Goatee',
      assetPath: 'assets/images/beard/beard_goatee.jpg',
      tagline: 'Focused chin and moustache framing without cheek bulk',
      overallAppearance:
          'Centers structure around the mouth and chin while keeping cheeks clean.',
      lengthCategory: 'Short–Medium chin (6–12 mm)',
      shapeCharacteristics:
          'Compact oval or squared chin beard connected to the moustache.',
      cheekLineCharacteristics: 'Cheeks kept clean-shaven.',
      necklineCharacteristics: 'Natural clean under-chin border.',
      maintenanceEffort: 'medium',
      coverageConsiderations:
          'Ideal when cheek coverage is lighter or patchy, provided chin & lip grow evenly.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidSharpLines,
      ],
      incompatibleConstraints: [BeardConstraintOptions.avoidDailyRazor],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_goatee.jpg',
          viewLabel: 'Front view',
          caption: 'Clean cheeks with connected moustache and chin framing.',
        ),
      ],
      negativeNoteKeywords: ['goatee'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.sharp,
        BeardAppearanceStyle.wellGroomed,
        BeardAppearanceStyle.minimal,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: true,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.natural,
        neckline: BeardNeckline.naturalClean,
        sideburnTransition: BeardSideburnTransition.blended,
        finish: BeardFinish.crispTrimmed,
      ),
      maintenanceCadence: 'Tidy cheeks every 2–3 days; trim chin/lip weekly.',
      trimmingGuidance:
          'Keep the upper lip line neat and blend the chin edges evenly.',
      bestFor: 'Lighter cheek density and focused chin definition',
    ),
    BeardCatalogEntry(
      id: 'beard-van-dyke',
      name: 'Van Dyke',
      assetPath: 'assets/images/beard/beard_van_dyke.jpg',
      tagline: 'Disconnected moustache and pointed chin beard',
      overallAppearance:
          'An expressive, sculpted style pairing a distinct moustache with a narrow chin beard.',
      lengthCategory: 'Shaped chin & moustache (6–12 mm)',
      shapeCharacteristics:
          'Separated moustache above a tapered or pointed chin anchor.',
      cheekLineCharacteristics: 'Cheeks and jawline kept clean.',
      necklineCharacteristics: 'Cleanly defined under the chin.',
      maintenanceEffort: 'medium',
      coverageConsiderations:
          'Works well without cheek coverage; requires steady chin and upper-lip growth.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.avoidHeavyBulk,
      ],
      incompatibleConstraints: [
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.avoidDailyRazor,
      ],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_van_dyke.jpg',
          viewLabel: 'Front view',
          caption: 'Disconnected moustache paired with a sculpted chin beard.',
        ),
      ],
      negativeNoteKeywords: ['van dyke', 'vandyke'],
      supportedGoals: [BeardGoal.maintainCurrent, BeardGoal.reshapeStyle],
      supportedAppearances: [
        BeardAppearanceStyle.sharp,
        BeardAppearanceStyle.wellGroomed,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: true,
      hasMoustache: true,
      requiresSharpLines: true,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.defined,
        neckline: BeardNeckline.naturalClean,
        sideburnTransition: BeardSideburnTransition.defined,
        finish: BeardFinish.crispTrimmed,
      ),
      maintenanceCadence:
          'Detail cheeks/jaw every 2 days; shape moustache and chin weekly.',
      trimmingGuidance:
          'Keep a clean gap between the moustache corners and chin beard.',
      bestFor: 'Distinctive chin definition when cheeks are lighter',
    ),
    BeardCatalogEntry(
      id: 'beard-balbo',
      name: 'Balbo',
      assetPath: 'assets/images/beard/beard_balbo.jpg',
      tagline: 'Wide chin-and-jaw anchor with a detached moustache',
      overallAppearance:
          'Frames the lower jaw without sideburns, pairing a floating moustache with a neat chin strip.',
      lengthCategory: 'Short–Medium sculpted (6–10 mm)',
      shapeCharacteristics:
          'Broad chin anchor extending partway along the lower jaw, disconnected from moustache.',
      cheekLineCharacteristics: 'Upper cheeks and sideburns shaved clean.',
      necklineCharacteristics: 'Crisp neckline following the lower jaw.',
      maintenanceEffort: 'medium',
      coverageConsiderations:
          'Great option when upper cheeks or sideburns are sparse.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.avoidHeavyBulk,
      ],
      incompatibleConstraints: [
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.avoidDailyRazor,
      ],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_balbo.jpg',
          viewLabel: 'Front view',
          caption:
              'Detached moustache with clean cheeks and jaw-anchoring chin.',
        ),
      ],
      negativeNoteKeywords: ['balbo'],
      supportedGoals: [BeardGoal.maintainCurrent, BeardGoal.reshapeStyle],
      supportedAppearances: [
        BeardAppearanceStyle.sharp,
        BeardAppearanceStyle.wellGroomed,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: true,
      hasMoustache: true,
      requiresSharpLines: true,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.defined,
        neckline: BeardNeckline.twoFingersAbove,
        sideburnTransition: BeardSideburnTransition.defined,
        finish: BeardFinish.crispTrimmed,
      ),
      maintenanceCadence:
          'Keep cheeks and sideburns clean every 2–3 days; trim chin weekly.',
      trimmingGuidance:
          'Trim the moustache and chin anchor symmetrically before edging the cheeks.',
      bestFor:
          'Jawline structure without needing full sideburn-to-cheek growth',
    ),
    BeardCatalogEntry(
      id: 'beard-extended-goatee',
      name: 'Extended Goatee',
      assetPath: 'assets/images/beard/beard_extended_goatee.jpg',
      tagline: 'Connected chin beard extending along the lower jawline',
      overallAppearance:
          'Bridges the gap between a classic goatee and a full beard while keeping upper cheeks open.',
      lengthCategory: 'Short–Medium (6–10 mm)',
      shapeCharacteristics:
          'Connected moustache and chin extending cleanly along the jaw.',
      cheekLineCharacteristics:
          'Upper cheeks kept clean or lightly tapered low.',
      necklineCharacteristics:
          'Clean border two fingers above the Adam’s apple.',
      maintenanceEffort: 'medium',
      coverageConsiderations:
          'Strong choice if upper cheeks are less dense but lower jaw is solid.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidSharpLines,
      ],
      incompatibleConstraints: [BeardConstraintOptions.avoidDailyRazor],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_extended_goatee.jpg',
          viewLabel: 'Front view',
          caption: 'Goatee silhouette extended cleanly along the jawline.',
        ),
      ],
      negativeNoteKeywords: ['extended goatee', 'goatee'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.wellGroomed,
        BeardAppearanceStyle.sharp,
        BeardAppearanceStyle.natural,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: true,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.softlyTapered,
        neckline: BeardNeckline.twoFingersAbove,
        sideburnTransition: BeardSideburnTransition.blended,
        finish: BeardFinish.crispTrimmed,
      ),
      maintenanceCadence:
          'Tidy upper cheeks every 3 days; even out jaw length weekly.',
      trimmingGuidance:
          'Keep the jaw extension uniform and blend smoothly at the corners.',
      bestFor: 'Jawline framing when upper cheeks are lighter',
    ),
    BeardCatalogEntry(
      id: 'beard-natural',
      name: 'Natural Beard',
      assetPath: 'assets/images/beard/beard_natural.jpg',
      tagline: 'Organic 10–16 mm beard with unforced cheek & neck lines',
      overallAppearance:
          'Embraces your natural growth pattern with soft, conditioned texture and minimal razor edging.',
      lengthCategory: 'Medium natural (10–16 mm)',
      shapeCharacteristics:
          'Relaxed, organic silhouette following natural facial contours.',
      cheekLineCharacteristics:
          'Natural uncarved cheek line with stray hairs tidied only.',
      necklineCharacteristics: 'Soft natural neckline with minimal irritation.',
      maintenanceEffort: 'low',
      coverageConsiderations:
          'Adapts to your natural growth pattern; best with moderate overall coverage.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.keepNaturalCheekLine,
        BeardConstraintOptions.avoidSharpLines,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidDailyRazor,
        BeardConstraintOptions.sensitiveNeckSkin,
      ],
      incompatibleConstraints: [],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_natural.jpg',
          viewLabel: 'Front view',
          caption: 'Natural cheek edges and relaxed, conditioned texture.',
        ),
      ],
      negativeNoteKeywords: ['natural beard'],
      supportedGoals: [
        BeardGoal.growBeard,
        BeardGoal.maintainCurrent,
        BeardGoal.reshapeStyle,
      ],
      supportedAppearances: [
        BeardAppearanceStyle.natural,
        BeardAppearanceStyle.rugged,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: true,
      requiresMoustacheCoverage: false,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.medium,
        cheekLine: BeardCheekLine.natural,
        neckline: BeardNeckline.naturalClean,
        sideburnTransition: BeardSideburnTransition.blended,
        finish: BeardFinish.conditionedSoft,
      ),
      maintenanceCadence:
          'Lightly tidy stray hairs weekly; daily brush and beard oil.',
      trimmingGuidance:
          'Avoid carving down the cheek line; shape only stray silhouette hairs.',
      bestFor: 'Low-irritation, organic growth with minimal edging',
    ),
    BeardCatalogEntry(
      id: 'beard-moustache',
      name: 'Moustache-Focused Style',
      assetPath: 'assets/images/beard/beard_moustache.jpg',
      tagline: 'Signature moustache paired with clean cheeks or light stubble',
      overallAppearance:
          'Places visual emphasis on the upper lip while keeping cheeks open and breathable.',
      lengthCategory: 'Moustache-led (8–15 mm lip)',
      shapeCharacteristics:
          'Defined upper-lip silhouette with clean or lightly shadowed jaw.',
      cheekLineCharacteristics: 'Cheeks kept open or very lightly stubbled.',
      necklineCharacteristics: 'Clean neck and under-jaw finish.',
      maintenanceEffort: 'medium',
      coverageConsiderations:
          'Works well even with sparse cheek or chin coverage if upper-lip growth is solid.',
      compatibleConstraints: [
        BeardConstraintOptions.keepMoustache,
        BeardConstraintOptions.avoidHeavyBulk,
        BeardConstraintOptions.avoidSharpLines,
      ],
      incompatibleConstraints: [],
      recommendedVisualReferences: [
        BeardVisualReference(
          assetPath: 'assets/images/beard/beard_moustache.jpg',
          viewLabel: 'Front view',
          caption: 'Focused upper-lip character with open cheek framing.',
        ),
      ],
      negativeNoteKeywords: ['moustache', 'mustache'],
      supportedGoals: [BeardGoal.maintainCurrent, BeardGoal.reshapeStyle],
      supportedAppearances: [
        BeardAppearanceStyle.rugged,
        BeardAppearanceStyle.sharp,
        BeardAppearanceStyle.natural,
      ],
      requiresFullCheeks: false,
      requiresChinCoverage: false,
      requiresMoustacheCoverage: true,
      hasMoustache: true,
      requiresSharpLines: false,
      isHeavyBulk: false,
      isCleanShaven: false,
      defaultRefinement: BeardRefinement(
        length: BeardRefinementLength.short,
        cheekLine: BeardCheekLine.natural,
        neckline: BeardNeckline.naturalClean,
        sideburnTransition: BeardSideburnTransition.blended,
        finish: BeardFinish.conditionedSoft,
      ),
      maintenanceCadence:
          'Trim lip edge every 4–5 days; comb and balm as needed.',
      trimmingGuidance:
          'Follow the natural lip line with small scissors or a detailer guard.',
      bestFor: 'Upper-lip emphasis without cheek or neck bulk',
    ),
  ];

  static BeardCatalogEntry? findById(String? id) {
    if (id == null) return null;
    for (final entry in catalog) {
      if (entry.id == id) return entry;
    }
    return null;
  }

  static BeardDirectionResult recommend({
    required BeardGoal? goal,
    required BeardCurrentLength? currentLength,
    required BeardCoverageOption? coverage,
    required BeardGrowthDirectionOption? growthDirection,
    required String currentHabits,
    required BeardAppearanceStyle? appearanceStyle,
    required BeardMaintenanceTime? maintenanceTime,
    required Set<String> constraints,
    required String customNotes,
    Set<String> knownFromProfile = const {},
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    final unknownInfo = <String>[];
    if (currentLength == null || currentLength == BeardCurrentLength.notSure) {
      unknownInfo.add('Current beard length was not specified.');
    }
    if (coverage == null || coverage == BeardCoverageOption.notSure) {
      unknownInfo.add(
        'Beard coverage pattern is unknown (no automated density scan performed).',
      );
    }
    if (growthDirection == null ||
        growthDirection == BeardGrowthDirectionOption.notSure) {
      unknownInfo.add('Beard growth direction is unknown.');
    }
    if (currentHabits.trim().isEmpty) {
      unknownInfo.add('Current maintenance habits were not provided.');
    }

    final knownInfo = <String>[
      if (knownFromProfile.contains('length') && currentLength != null)
        'Current length from profile: ${currentLength.label}',
      if (knownFromProfile.contains('coverage') && coverage != null)
        'Coverage pattern from profile: ${coverage.label}',
      if (knownFromProfile.contains('growthDirection') &&
          growthDirection != null)
        'Growth direction from profile: ${growthDirection.label}',
      if (groomingSensitivities != null && groomingSensitivities.hasAny)
        'Grooming preferences (${groomingSensitivities.sourceLabel}): ${groomingSensitivities.activeLabels.join(', ')}',
    ];

    final userProvidedInfo = <String>[
      if (goal != null) 'Goal: ${goal.label}',
      if (appearanceStyle != null) 'Desired look: ${appearanceStyle.label}',
      if (maintenanceTime != null) 'Maintenance time: ${maintenanceTime.label}',
      if (constraints.isNotEmpty) 'Constraints: ${constraints.join(', ')}',
      if (customNotes.trim().isNotEmpty) 'Notes: ${customNotes.trim()}',
    ];

    final notesLower = customNotes.trim().toLowerCase();
    final eligible = <_ScoredBeard>[];

    for (final entry in catalog) {
      if (_isExcluded(
        entry: entry,
        goal: goal,
        coverage: coverage,
        maintenanceTime: maintenanceTime,
        constraints: constraints,
        notesLower: notesLower,
      )) {
        continue;
      }

      var score = 0;
      if (goal != null && entry.supportedGoals.contains(goal)) {
        score += 4;
      }
      if (appearanceStyle != null &&
          entry.supportedAppearances.contains(appearanceStyle)) {
        score += 3;
      }
      if (maintenanceTime == BeardMaintenanceTime.minimal &&
          entry.maintenanceEffort == 'low') {
        score += 2;
      } else if (maintenanceTime == BeardMaintenanceTime.moderate &&
          entry.maintenanceEffort != 'high') {
        score += 2;
      } else if (maintenanceTime == BeardMaintenanceTime.dedicated) {
        score += 1;
      }
      if (coverage == BeardCoverageOption.cheeksLessDense ||
          coverage == BeardCoverageOption.patchy) {
        if (!entry.requiresFullCheeks) score += 2;
      }
      if (coverage == BeardCoverageOption.chinLessDense &&
          !entry.requiresChinCoverage) {
        score += 2;
      }
      if (coverage == BeardCoverageOption.moustacheLessDense &&
          !entry.requiresMoustacheCoverage) {
        score += 2;
      }
      if (constraints.contains(BeardConstraintOptions.sensitiveNeckSkin) &&
          !entry.isCleanShaven) {
        score += 1;
      }
      if (currentLength == BeardCurrentLength.stubble &&
          entry.defaultRefinement.length == BeardRefinementLength.stubble) {
        score += 1;
      } else if (currentLength == BeardCurrentLength.short &&
          entry.defaultRefinement.length == BeardRefinementLength.short) {
        score += 1;
      } else if ((currentLength == BeardCurrentLength.medium ||
              currentLength == BeardCurrentLength.long) &&
          entry.defaultRefinement.length == BeardRefinementLength.medium) {
        score += 1;
      }

      // Only positively match custom note keywords when NOT negated.
      for (final kw in entry.negativeNoteKeywords) {
        if (_hasPositiveNoteTerm(notesLower, kw)) {
          score += 2;
          break;
        }
      }
      if (groomingSensitivities?.lowMaintenance == true &&
          entry.maintenanceEffort == 'low') {
        score += 1;
      }

      eligible.add(_ScoredBeard(entry: entry, score: score));
    }

    eligible.sort((a, b) {
      final byScore = b.score.compareTo(a.score);
      if (byScore != 0) return byScore;
      return a.entry.id.compareTo(b.entry.id);
    });

    final isInsufficient =
        (currentLength == null ||
            currentLength == BeardCurrentLength.notSure) &&
        (coverage == null || coverage == BeardCoverageOption.notSure) &&
        appearanceStyle == null;

    String? limitationNote;
    if (eligible.isEmpty) {
      limitationNote =
          'No beard style matches all of your active exclusions at once. Relax one constraint or adjust your goal to see options.';
      return BeardDirectionResult(
        currentDirection: null,
        alternatives: const [],
        knownInfo: knownInfo,
        userProvidedInfo: userProvidedInfo,
        unknownInfo: unknownInfo,
        limitationNote: limitationNote,
        hasEligibleRecommendation: false,
      );
    }

    if (isInsufficient) {
      limitationNote =
          'Several details (length, coverage, or desired appearance) are still unknown, so these suggestions are general starting directions rather than final prescriptions.';
    } else if (unknownInfo.isNotEmpty) {
      limitationNote =
          'Recommendations rely on your self-reported details. Any unknown coverage or growth-direction factors should be checked in good lighting or with a barber.';
    }

    final options = eligible
        .map(
          (item) => _buildOption(
            entry: item.entry,
            refinement: _initialRefinementFor(
              entry: item.entry,
              constraints: constraints,
              currentLength: currentLength,
            ),
            goal: goal,
            coverage: coverage,
            growthDirection: growthDirection,
            appearanceStyle: appearanceStyle,
            maintenanceTime: maintenanceTime,
            constraints: constraints,
            unknownInfo: unknownInfo,
            groomingSensitivities: groomingSensitivities,
          ),
        )
        .toList(growable: false);

    return BeardDirectionResult(
      currentDirection: options.first,
      alternatives: options.skip(1).take(3).toList(growable: false),
      knownInfo: knownInfo,
      userProvidedInfo: userProvidedInfo,
      unknownInfo: unknownInfo,
      limitationNote: limitationNote,
      hasEligibleRecommendation: true,
    );
  }

  static bool _isExcluded({
    required BeardCatalogEntry entry,
    required BeardGoal? goal,
    required BeardCoverageOption? coverage,
    required BeardMaintenanceTime? maintenanceTime,
    required Set<String> constraints,
    required String notesLower,
  }) {
    for (final constraint in entry.incompatibleConstraints) {
      if (constraints.contains(constraint)) {
        return true;
      }
    }
    if (goal == BeardGoal.cleanShaven && !entry.isCleanShaven) {
      return true;
    }
    if (goal != null && goal != BeardGoal.cleanShaven && entry.isCleanShaven) {
      return true;
    }
    if (constraints.contains(BeardConstraintOptions.avoidDailyRazor) &&
        entry.isCleanShaven) {
      return true;
    }
    if (constraints.contains(BeardConstraintOptions.avoidSharpLines) &&
        entry.requiresSharpLines) {
      return true;
    }
    if (constraints.contains(BeardConstraintOptions.keepNaturalCheekLine) &&
        entry.requiresSharpLines) {
      return true;
    }
    if (constraints.contains(BeardConstraintOptions.avoidHeavyBulk) &&
        entry.isHeavyBulk) {
      return true;
    }
    if (constraints.contains(BeardConstraintOptions.keepMoustache) &&
        !entry.hasMoustache) {
      return true;
    }
    if (maintenanceTime == BeardMaintenanceTime.minimal &&
        entry.maintenanceEffort == 'high') {
      return true;
    }
    if ((coverage == BeardCoverageOption.cheeksLessDense ||
            coverage == BeardCoverageOption.patchy) &&
        entry.requiresFullCheeks) {
      return true;
    }
    if (coverage == BeardCoverageOption.chinLessDense &&
        entry.requiresChinCoverage) {
      return true;
    }
    if (coverage == BeardCoverageOption.moustacheLessDense &&
        entry.requiresMoustacheCoverage) {
      return true;
    }

    // Respect explicit negative notes such as "no goatee", "avoid van dyke",
    // "without stubble", "not balbo", "skip moustache".
    for (final keyword in entry.negativeNoteKeywords) {
      if (_hasNegativeNoteTerm(notesLower, keyword)) {
        return true;
      }
    }

    return false;
  }

  static bool _hasNegativeNoteTerm(String notesLower, String term) {
    if (notesLower.isEmpty) return false;
    final normalized = notesLower.replaceAll('’', "'");
    final escaped = RegExp.escape(term.replaceAll('’', "'"));
    final negPattern = RegExp(
      r"\b(no|avoid|without|not|skip|never|dislike|hate|dont want|don't want|do not want)\s+(?:a\s+|an\s+|any\s+)?" +
          escaped +
          r'\b',
    );
    return negPattern.hasMatch(normalized);
  }

  static bool _hasPositiveNoteTerm(String notesLower, String term) {
    if (notesLower.isEmpty) return false;
    if (_hasNegativeNoteTerm(notesLower, term)) return false;
    final escaped = RegExp.escape(term);
    return RegExp(r'\b' + escaped + r'\b').hasMatch(notesLower);
  }

  static BeardRefinement _initialRefinementFor({
    required BeardCatalogEntry entry,
    required Set<String> constraints,
    required BeardCurrentLength? currentLength,
  }) {
    var refinement = entry.defaultRefinement;
    if (constraints.contains(BeardConstraintOptions.keepNaturalCheekLine)) {
      refinement = refinement.copyWith(cheekLine: BeardCheekLine.natural);
    }
    if (constraints.contains(BeardConstraintOptions.sensitiveNeckSkin) &&
        refinement.neckline == BeardNeckline.taperedFade) {
      refinement = refinement.copyWith(neckline: BeardNeckline.twoFingersAbove);
    }
    if (currentLength == BeardCurrentLength.long &&
        !constraints.contains(BeardConstraintOptions.avoidHeavyBulk) &&
        (entry.id == 'beard-full' || entry.id == 'beard-natural')) {
      refinement = refinement.copyWith(length: BeardRefinementLength.long);
    }
    return refinement;
  }

  static BeardRefinementConflict? detectConflict({
    required BeardRefinement requested,
    required Set<String> constraints,
  }) {
    if (constraints.contains(BeardConstraintOptions.keepNaturalCheekLine) &&
        requested.cheekLine == BeardCheekLine.defined) {
      return const BeardRefinementConflict(
        constraintLabel: BeardConstraintOptions.keepNaturalCheekLine,
        attemptedLabel: 'Defined crisp cheek line',
        explanation:
            'You asked to keep a natural cheek line, which conflicts with a sharply defined cheek line.',
      );
    }
    if (constraints.contains(BeardConstraintOptions.avoidSharpLines) &&
        requested.cheekLine == BeardCheekLine.defined) {
      return const BeardRefinementConflict(
        constraintLabel: BeardConstraintOptions.avoidSharpLines,
        attemptedLabel: 'Defined crisp cheek line',
        explanation:
            'A defined cheek line requires frequent razor or detail-trimmer upkeep.',
      );
    }
    if (constraints.contains(BeardConstraintOptions.avoidHeavyBulk) &&
        requested.length == BeardRefinementLength.long) {
      return const BeardRefinementConflict(
        constraintLabel: BeardConstraintOptions.avoidHeavyBulk,
        attemptedLabel: 'Long (20+ mm)',
        explanation:
            'You chose to avoid heavy or long bulk, which conflicts with a 20+ mm length.',
      );
    }
    if (constraints.contains(BeardConstraintOptions.avoidDailyRazor) &&
        requested.length == BeardRefinementLength.clean) {
      return const BeardRefinementConflict(
        constraintLabel: BeardConstraintOptions.avoidDailyRazor,
        attemptedLabel: 'Clean-shaven',
        explanation:
            'You chose to avoid daily razor shaving, which conflicts with maintaining a clean-shaven finish.',
      );
    }
    if (constraints.contains(BeardConstraintOptions.sensitiveNeckSkin) &&
        requested.cheekLine == BeardCheekLine.defined) {
      return const BeardRefinementConflict(
        constraintLabel: BeardConstraintOptions.sensitiveNeckSkin,
        attemptedLabel: 'Defined crisp cheek line',
        explanation:
            'You noted sensitive neck skin, and a sharply defined cheek line requires frequent razor or detail-trimmer edging.',
      );
    }
    return null;
  }

  static BeardDirectionOption applyRefinement({
    required BeardDirectionOption option,
    required BeardRefinement refinement,
    required BeardGoal? goal,
    required BeardCoverageOption? coverage,
    required BeardGrowthDirectionOption? growthDirection,
    required BeardAppearanceStyle? appearanceStyle,
    required BeardMaintenanceTime? maintenanceTime,
    required Set<String> constraints,
    required List<String> unknownInfo,
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    return _buildOption(
      entry: option.entry,
      refinement: refinement,
      goal: goal,
      coverage: coverage,
      growthDirection: growthDirection,
      appearanceStyle: appearanceStyle,
      maintenanceTime: maintenanceTime,
      constraints: constraints,
      unknownInfo: unknownInfo,
      groomingSensitivities: groomingSensitivities,
    );
  }

  static BeardDirectionOption _buildOption({
    required BeardCatalogEntry entry,
    required BeardRefinement refinement,
    required BeardGoal? goal,
    required BeardCoverageOption? coverage,
    required BeardGrowthDirectionOption? growthDirection,
    required BeardAppearanceStyle? appearanceStyle,
    required BeardMaintenanceTime? maintenanceTime,
    required Set<String> constraints,
    required List<String> unknownInfo,
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    final why = <String>[
      if (goal != null && entry.supportedGoals.contains(goal))
        'Aligned with your goal: ${goal.label.toLowerCase()}.',
      if (appearanceStyle != null &&
          entry.supportedAppearances.contains(appearanceStyle))
        'Matches your ${appearanceStyle.label.toLowerCase()} appearance preference.',
      if ((coverage == BeardCoverageOption.cheeksLessDense ||
              coverage == BeardCoverageOption.patchy) &&
          !entry.requiresFullCheeks)
        'Works cleanly without requiring dense upper-cheek growth.',
      if (growthDirection == BeardGrowthDirectionOption.sideways ||
          growthDirection == BeardGrowthDirectionOption.mixed)
        'Refinement (${refinement.length.label}, ${refinement.finish.label.toLowerCase()}) helps tame outward growth.',
      if (groomingSensitivities?.lowMaintenance == true &&
          entry.maintenanceEffort == 'low')
        'Fits your low-maintenance grooming preference.',
    ];
    if (why.isEmpty) {
      why.add(entry.bestFor);
    }

    final tradeOffs = <String>[
      if (refinement.cheekLine == BeardCheekLine.defined)
        'Defined cheek lines show grow-out within 2–3 days and need steady edging.',
      if (refinement.length == BeardRefinementLength.long ||
          refinement.length == BeardRefinementLength.medium)
        'Longer lengths benefit from daily brushing and conditioning to prevent dryness.',
      if (entry.isCleanShaven &&
          constraints.contains(BeardConstraintOptions.sensitiveNeckSkin))
        'Frequent wet shaving on sensitive neck skin requires gentle blades and alcohol-free balm.',
      if (entry.maintenanceEffort == 'low')
        'Less structured than a boxed beard, trading crisp edges for easier upkeep.',
      if (entry.maintenanceEffort == 'medium')
        'Requires regular guard trims to keep proportions balanced.',
      if (groomingSensitivities?.lowMaintenance == true &&
          entry.maintenanceEffort == 'high')
        'Higher upkeep than a low-maintenance routine — requires more frequent trimming and conditioning.',
    ];

    final maintenance = <String>[
      entry.maintenanceCadence,
      if (maintenanceTime != null)
        'Fits ${maintenanceTime.label.toLowerCase()} routine.',
      entry.trimmingGuidance,
      if (groomingSensitivities?.fragranceFree == true)
        'Product caution: Choose fragrance-free beard wash, oil, or balm.',
      if (groomingSensitivities?.alcoholFree == true)
        'Product caution: Avoid alcohol-heavy aftershaves, splashes, or tonics.',
      if (groomingSensitivities?.gentleOnly == true)
        'Gentle care: Avoid aggressive scrubs or harsh bar soap on facial skin.',
    ];

    return BeardDirectionOption(
      entry: entry,
      refinement: refinement,
      whySuitable: why,
      tradeOffs: tradeOffs,
      maintenanceRequirements: maintenance,
      uncertainDetails: unknownInfo,
    );
  }

  static bool whyIsEmptyFallback(
    BeardGoal? goal,
    BeardAppearanceStyle? appearanceStyle,
    BeardCoverageOption? coverage,
  ) {
    return goal == null &&
        appearanceStyle == null &&
        coverage != BeardCoverageOption.cheeksLessDense &&
        coverage != BeardCoverageOption.patchy;
  }

  static BeardBarberGuideData buildBarberGuide({
    required BeardDirectionOption direction,
    required BeardCurrentLength? currentLength,
    required BeardCoverageOption? coverage,
    required BeardGrowthDirectionOption? growthDirection,
    required Set<String> constraints,
    required String customNotes,
  }) {
    final ref = direction.refinement;
    final instructions = <String>[
      'Target style: ${direction.entry.name} (${ref.length.label}).',
      'Cheek line: ${ref.cheekLine.label}.',
      'Neckline: ${ref.neckline.label}.',
      'Sideburn transition: ${ref.sideburnTransition.label}.',
      'Finish: ${ref.finish.label}.',
    ];

    final preserve = <String>[
      if (constraints.isNotEmpty) ...constraints,
      if (constraints.isEmpty) 'Keep natural cheek fullness where possible.',
    ];

    final change = <String>[
      if (currentLength != null && currentLength != BeardCurrentLength.notSure)
        'Adjust from ${currentLength.label.toLowerCase()} length to ${ref.length.label.toLowerCase()}.'
      else
        'Set overall length to ${ref.length.label.toLowerCase()}.',
      'Shape neckline to ${ref.neckline.label.toLowerCase()} and ${ref.sideburnTransition.label.toLowerCase()} sideburns.',
      if (customNotes.trim().isNotEmpty) 'Note: ${customNotes.trim()}',
    ];

    final confirm = <String>[
      if (coverage == null || coverage == BeardCoverageOption.notSure)
        'Ask your barber to assess cheek and chin density before setting the final cheek line.',
      if (growthDirection == null ||
          growthDirection == BeardGrowthDirectionOption.notSure)
        'Confirm natural grain direction along the neck and jawline before edging.',
      'Confirm guard millimeter setting and whether you prefer scissors or clippers for bulk.',
    ];

    return BeardBarberGuideData(
      styleId: direction.entry.id,
      styleName: direction.entry.name,
      assetPath: direction.entry.assetPath,
      sideAssetPath: direction.entry.sideAssetPath,
      visualReferences: direction.entry.recommendedVisualReferences,
      practicalInstructions: instructions,
      whatToPreserve: preserve,
      whatToChange: change,
      maintenanceSchedule: direction.maintenanceRequirements,
      confirmWithBarber: confirm,
    );
  }
}

class _ScoredBeard {
  const _ScoredBeard({required this.entry, required this.score});
  final BeardCatalogEntry entry;
  final int score;
}
