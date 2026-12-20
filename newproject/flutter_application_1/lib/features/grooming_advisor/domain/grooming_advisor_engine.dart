import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_visual_library.dart';

/// Deterministic rule engine for Grooming Advisor.
///
/// Generates non-medical daily, weekly, and (where appropriate) monthly
/// grooming routines. Never diagnoses skin conditions or assumes product
/// suitability when key information is missing.
abstract final class GroomingAdvisorEngine {
  static const String defaultSafetyDisclaimer =
      'This routine offers general grooming guidance only and does not diagnose skin or scalp conditions. Patch-test new products and consult a qualified clinician for persistent irritation.';

  static GroomingRoutineResult generate({
    required Set<GroomingFocusArea> focusAreas,
    required SkinTypeOption? skinType,
    required Set<SkinConcernOption> skinConcerns,
    required String existingProducts,
    required Set<ProductSensitivityOption> sensitivities,
    required CurrentRoutineLevel? currentRoutine,
    required GroomingTimeBudget? availableTime,
    required GroomingBudgetTier? budgetTier,
    required String preferencesNote,
    Set<String> knownFromProfile = const {},
    GroomingProfileContext? profileContext,
  }) {
    final activeFocus = focusAreas.isEmpty
        ? {GroomingFocusArea.skinCare}
        : focusAreas;

    final unknownInfo = <String>[];
    if (skinType == null || skinType == SkinTypeOption.notSure) {
      unknownInfo.add(
        'Skin type is unknown — gentle, fragrance-free basics are prioritized until you confirm how your skin responds.',
      );
    }
    if (sensitivities.isEmpty) {
      unknownInfo.add(
        'Product sensitivities were not specified — patch-test any new product on a small area before full use.',
      );
    }
    if (existingProducts.trim().isEmpty) {
      unknownInfo.add(
        'Existing products were not listed, so overlap with active ingredients cannot be checked.',
      );
    }
    if (currentRoutine == null) {
      unknownInfo.add(
        'Current routine baseline was not specified — steps start conservatively.',
      );
    }

    final knownInfo = <String>[
      'Focus areas: ${activeFocus.map((e) => e.label).join(', ')}',
      if (skinType != null && skinType != SkinTypeOption.notSure)
        'Skin type: ${skinType.label}${knownFromProfile.contains('skinType') ? ' (from profile)' : ''}',
      if (availableTime != null) 'Time budget: ${availableTime.label}',
      if (budgetTier != null) 'Budget preference: ${budgetTier.label}',
    ];

    final hasHairFocus = activeFocus.contains(GroomingFocusArea.hairCare);
    final hasBeardFocus = activeFocus.contains(GroomingFocusArea.beardCare);

    final profileHairType = hasHairFocus
        ? _normalizedProfileCode(profileContext?.hairType)
        : null;
    final profileHairLength = hasHairFocus
        ? _normalizedProfileCode(profileContext?.hairLengthCategory)
        : null;
    final profileHairPrefs = hasHairFocus
        ? (profileContext?.hairPreferences ?? const <String>[])
        : const <String>[];
    final profileHairEffort = hasHairFocus
        ? _normalizedProfileCode(profileContext?.hairStylingEffort)
        : null;

    if (profileHairType != null) {
      knownInfo.add(
        'Hair type: ${_formatProfileCode(profileHairType)} (from profile)',
      );
    }
    if (profileHairLength != null) {
      knownInfo.add(
        'Hair length: ${_formatProfileCode(profileHairLength)} (from profile)',
      );
    }
    if (profileHairPrefs.isNotEmpty) {
      knownInfo.add(
        'Hair preferences: ${profileHairPrefs.join(', ')} (from profile)',
      );
    }
    if (profileHairEffort != null) {
      knownInfo.add(
        'Hair styling effort: ${_formatProfileCode(profileHairEffort)} (from profile)',
      );
    }

    final profileBeardPresent = hasBeardFocus
        ? profileContext?.beardPresent
        : null;
    final profileBeardLength = hasBeardFocus
        ? _normalizedProfileCode(profileContext?.beardLengthCategory)
        : null;
    final profileBeardConstraints = hasBeardFocus
        ? (profileContext?.beardConstraints ?? const <String>[])
        : const <String>[];
    final profileBeardGoal = hasBeardFocus
        ? _normalizedProfileCode(profileContext?.beardGoal)
        : null;
    final profileNoBeard =
        hasBeardFocus &&
        (profileBeardPresent == false ||
            (profileBeardPresent == null &&
                profileBeardGoal == 'clean_shaven'));

    if (hasBeardFocus && profileContext != null) {
      if (profileNoBeard) {
        knownInfo.add(
          'Beard status: Clean-shaven / no existing beard (from profile)',
        );
      } else if (profileBeardPresent == true && profileBeardLength != null) {
        knownInfo.add(
          'Beard: ${_formatProfileCode(profileBeardLength)} (from profile)',
        );
      } else if (profileBeardPresent == true) {
        knownInfo.add('Beard present (from profile)');
      } else if (profileBeardLength != null) {
        knownInfo.add(
          'Beard length: ${_formatProfileCode(profileBeardLength)} (from profile)',
        );
      }
      if (profileBeardConstraints.isNotEmpty) {
        knownInfo.add(
          'Beard constraints: ${profileBeardConstraints.join(', ')} (from profile)',
        );
      }
      if (profileBeardGoal != null && !profileNoBeard) {
        knownInfo.add(
          'Beard goal: ${_formatProfileCode(profileBeardGoal)} (from profile)',
        );
      }
    }

    final existingLower = existingProducts.trim().toLowerCase();
    final notesLower = preferencesNote.trim().toLowerCase();

    final preferGentle =
        skinType == SkinTypeOption.sensitive ||
        skinType == SkinTypeOption.notSure ||
        skinType == null ||
        sensitivities.contains(ProductSensitivityOption.fragranceFree) ||
        sensitivities.contains(ProductSensitivityOption.gentleOnly) ||
        skinConcerns.contains(SkinConcernOption.rednessIrritation);

    final avoidAlcohol = sensitivities.contains(
      ProductSensitivityOption.alcoholFree,
    );
    final avoidFragrance =
        sensitivities.contains(ProductSensitivityOption.fragranceFree) ||
        RegExp(
          r'\b(no fragrance|fragrance[-\s]+free|unscented|without fragrance)\b',
        ).hasMatch(notesLower);
    final avoidBeardOil = RegExp(
      r'\b(no|avoid|without)\s+(?:beard\s+)?oil\b',
    ).hasMatch(notesLower);
    final avoidExfoliation =
        notesLower.contains('no exfoliat') ||
        notesLower.contains('avoid exfoliat') ||
        notesLower.contains('no scrub') ||
        (skinType == SkinTypeOption.sensitive &&
            skinConcerns.contains(SkinConcernOption.rednessIrritation));

    final alreadyUsesExfoliant =
        existingLower.contains('aha') ||
        existingLower.contains('bha') ||
        existingLower.contains('salicylic') ||
        existingLower.contains('glycolic') ||
        existingLower.contains('scrub') ||
        existingLower.contains('exfoli');
    final alreadyUsesRetinoid = RegExp(
      r'\b(retinol|retinoid|tretinoin|adapalene|differin|retinal)\b',
    ).hasMatch(existingLower);
    final alreadyUsesCleanser = RegExp(
      r'\b(cleanser|face wash|facial wash)\b',
    ).hasMatch(existingLower);
    final alreadyUsesMoisturizer = RegExp(
      r'\b(moisturi[sz]er|lotion|face cream|hydrating cream)\b',
    ).hasMatch(existingLower);
    final alreadyUsesSpf = RegExp(
      r'\b(spf|sunscreen|sunblock)\b',
    ).hasMatch(existingLower);
    final alreadyUsesBeardOil = RegExp(
      r'\b(beard oil|beard balm)\b',
    ).hasMatch(existingLower);

    if (alreadyUsesRetinoid) {
      knownInfo.add(
        'Existing products include a retinoid — weekly exfoliation is omitted to avoid over-exfoliating.',
      );
    }
    if (alreadyUsesCleanser ||
        alreadyUsesMoisturizer ||
        alreadyUsesSpf ||
        alreadyUsesBeardOil) {
      final overlaps = <String>[
        if (alreadyUsesCleanser) 'cleanser',
        if (alreadyUsesMoisturizer) 'moisturizer',
        if (alreadyUsesSpf) 'SPF',
        if (alreadyUsesBeardOil) 'beard oil/balm',
      ];
      knownInfo.add(
        'Existing products already cover: ${overlaps.join(', ')} (keep tolerated staples instead of duplicating).',
      );
    }

    final budgetHint = switch (budgetTier) {
      GroomingBudgetTier.essential =>
        'drugstore or single-ingredient essentials',
      GroomingBudgetTier.midRange => 'reliable mid-range formulas',
      GroomingBudgetTier.premium => 'refined, targeted formulas',
      _ => 'simple, accessible formulas',
    };

    final isQuickBudget = availableTime == GroomingTimeBudget.quick;
    final daily = <GroomingRoutineStep>[];
    final weekly = <GroomingRoutineStep>[];
    final monthly = <GroomingRoutineStep>[];
    final adjustments = <GroomingRoutineAdjustment>[];
    final seenIds = <String>{};

    void addStep(List<GroomingRoutineStep> target, GroomingRoutineStep step) {
      if (seenIds.add(step.id)) {
        target.add(step);
      }
    }

    var dailyOrder = 1;
    var weeklyOrder = 1;
    var monthlyOrder = 1;

    final consolidateDailySkin =
        isQuickBudget &&
        activeFocus.contains(GroomingFocusArea.skinCare) &&
        activeFocus.length >= 3;
    final dailySkinStepId = consolidateDailySkin
        ? 'skin_daily_essentials'
        : 'skin_cleanse';

    // ── Skin care ──
    if (activeFocus.contains(GroomingFocusArea.skinCare)) {
      final cleanserCategory = skinType == SkinTypeOption.oily
          ? 'Gentle foaming or gel cleanser'
          : 'Hydrating non-stripping cream/gel cleanser';
      final moisturizerCategory =
          skinType == SkinTypeOption.oily ||
              skinConcerns.contains(SkinConcernOption.excessShine)
          ? 'Lightweight oil-free gel moisturizer'
          : 'Barrier-supporting lotion or cream moisturizer';

      if (consolidateDailySkin) {
        final routineRef = GroomingVisualLibrary.byId('skin_routine');
        final skinCautionParts = <String>[
          if (skinType == null || skinType == SkinTypeOption.notSure)
            'Because skin type is unconfirmed, avoid harsh scrubs or strong acids initially.',
          if (alreadyUsesRetinoid)
            'Because you already use a retinoid, keep daily care gentle and skip extra exfoliating acids.',
        ];
        final overlapLabels = <String>[
          if (alreadyUsesCleanser) 'cleanser',
          if (alreadyUsesMoisturizer) 'moisturizer',
          if (alreadyUsesSpf) 'SPF',
        ];
        addStep(
          daily,
          GroomingRoutineStep(
            id: 'skin_daily_essentials',
            cadence: RoutineCadence.daily,
            focusArea: GroomingFocusArea.skinCare,
            title: 'Quick facial cleanse, hydrate & SPF',
            purpose:
                'Cleanse gently, lock in hydration, and apply daily UV protection in one streamlined step.',
            instructions:
                'Wash with lukewarm water and a gentle cleanser for 30 seconds, pat slightly damp, and apply a moisturizer with built-in broad-spectrum SPF 30+ in the morning.',
            frequency: skinType == SkinTypeOption.dry || preferGentle
                ? 'Gentle evening wash + morning rinse with moisturizer/SPF'
                : 'Daily (SPF every morning)',
            productCategory:
                '${avoidFragrance ? 'Fragrance-free ' : ''}${avoidAlcohol ? 'Alcohol-free ' : ''}$cleanserCategory + $moisturizerCategory with SPF 30+',
            usageGuidance: preferGentle || avoidAlcohol
                ? 'Choose ${avoidAlcohol ? 'strictly alcohol-free, ' : ''}fragrance-free, sulfate-free formulas ($budgetHint).'
                : 'Use lukewarm water and a pea-to-nickel sized amount of moisturizer/SPF ($budgetHint).',
            practicalAlternative: overlapLabels.isNotEmpty
                ? 'You already listed ${overlapLabels.join(', ')} — keep using your tolerated staples rather than duplicating.'
                : 'A daytime moisturizer with built-in SPF 30+ keeps cleansing and sun protection under 1 minute.',
            timeEstimateMinutes: 1,
            orderIndex: dailyOrder++,
            visualReferenceId: routineRef?.id,
            visualAssetPath: routineRef?.assetPath,
            cautionNote: skinCautionParts.isEmpty
                ? null
                : skinCautionParts.join(' '),
          ),
        );
        adjustments.add(
          const GroomingRoutineAdjustment(
            kind: GroomingAdjustmentKind.consolidated,
            focusArea: GroomingFocusArea.skinCare,
            title: 'Facial cleanse, moisturizer & SPF',
            reason:
                'Combined into one 1-minute daily step (using a moisturizer with built-in SPF) to fit the Quick (2–3 min) budget.',
          ),
        );
      } else {
        final cleanserRef = GroomingVisualLibrary.byId('skin_cleansing');
        addStep(
          daily,
          GroomingRoutineStep(
            id: 'skin_cleanse',
            cadence: RoutineCadence.daily,
            focusArea: GroomingFocusArea.skinCare,
            title: 'Gentle facial cleanse',
            purpose: 'Remove daily oil, sweat, and debris without stripping.',
            instructions:
                'Wash with lukewarm water for 30 seconds, massage cleanser lightly, and pat dry with a clean towel.',
            frequency: skinType == SkinTypeOption.dry || preferGentle
                ? 'Once daily in the evening (lukewarm water rinse in the morning)'
                : 'Morning and evening',
            productCategory:
                '${avoidFragrance ? 'Fragrance-free ' : ''}${avoidAlcohol ? 'Alcohol-free ' : ''}$cleanserCategory',
            usageGuidance: preferGentle || avoidAlcohol
                ? 'Choose a ${avoidAlcohol ? 'strictly alcohol-free, ' : ''}fragrance-free, sulfate-free formula ($budgetHint).'
                : 'Avoid hot water to prevent tightness ($budgetHint).',
            practicalAlternative: alreadyUsesCleanser
                ? 'You already listed a cleanser — keep using it if your skin tolerates it well rather than adding a second wash.'
                : 'If you already have a mild facial wash you tolerate well, keep using it.',
            timeEstimateMinutes: 1,
            orderIndex: dailyOrder++,
            visualReferenceId: cleanserRef?.id,
            visualAssetPath: cleanserRef?.assetPath,
            cautionNote: skinType == null || skinType == SkinTypeOption.notSure
                ? 'Because skin type is unconfirmed, avoid harsh scrubs or strong acids initially.'
                : null,
          ),
        );

        final spfRef = GroomingVisualLibrary.byId('skin_sunscreen');
        addStep(
          daily,
          GroomingRoutineStep(
            id: 'skin_moisturize_spf',
            cadence: RoutineCadence.daily,
            focusArea: GroomingFocusArea.skinCare,
            title: 'Hydrate & protect',
            purpose: 'Support the skin barrier and shield against daily UV.',
            instructions:
                'Apply moisturizer to slightly damp skin. In the morning, follow with broad-spectrum SPF 30+.',
            frequency: 'Daily (SPF every morning)',
            productCategory:
                '${avoidFragrance ? 'Fragrance-free ' : ''}$moisturizerCategory + Broad-spectrum SPF 30+',
            usageGuidance: avoidAlcohol
                ? 'Use a pea-to-nickel sized amount; choose strictly alcohol-free and fragrance-free formulas.'
                : 'Use a pea-to-nickel sized amount; choose alcohol-free if dryness or irritation occurs.',
            practicalAlternative: alreadyUsesMoisturizer && alreadyUsesSpf
                ? 'You already listed moisturizer and SPF — keep using your tolerated staples rather than duplicating.'
                : alreadyUsesSpf
                ? 'You already listed SPF/sunscreen — continue wearing it each morning over a light moisturizer.'
                : alreadyUsesMoisturizer
                ? 'You already listed a moisturizer — pair it with a dedicated broad-spectrum SPF 30+ in the morning.'
                : 'A lightweight daytime moisturizer with built-in SPF 30+ combines both steps in 30 seconds.',
            timeEstimateMinutes: 1,
            orderIndex: dailyOrder++,
            dependsOnStepId: 'skin_cleanse',
            visualReferenceId: spfRef?.id,
            visualAssetPath: spfRef?.assetPath,
            cautionNote: alreadyUsesRetinoid
                ? 'Because you already use a retinoid, keep daily care gentle and skip extra exfoliating acids.'
                : null,
          ),
        );
      }

      final wantsExfoliation =
          skinConcerns.contains(SkinConcernOption.ingrownHairs) ||
          skinConcerns.contains(SkinConcernOption.dullness);
      if (wantsExfoliation) {
        if (!isQuickBudget &&
            !avoidExfoliation &&
            !alreadyUsesExfoliant &&
            !alreadyUsesRetinoid) {
          final exfoliateRef = GroomingVisualLibrary.byId('skin_exfoliation');
          addStep(
            weekly,
            GroomingRoutineStep(
              id: 'skin_weekly_exfoliate',
              cadence: RoutineCadence.weekly,
              focusArea: GroomingFocusArea.skinCare,
              title: 'Mild weekly surface reset',
              purpose:
                  'Loosen surface buildup and help reduce post-shave ingrown hairs.',
              instructions:
                  'Use a gentle chemical exfoliant or soft washcloth on clean, dry skin in the evening, then moisturize.',
              frequency: '1x per week',
              productCategory: preferGentle
                  ? 'Mild PHA or low-strength lactic cleanser'
                  : 'Gentle BHA/AHA toner or wash',
              usageGuidance:
                  'Skip on any day you notice stinging, redness, or freshly shaved skin.',
              practicalAlternative:
                  'A warm damp microfiber cloth used gently once a week works without extra products.',
              timeEstimateMinutes: 2,
              orderIndex: weeklyOrder++,
              dependsOnStepId: dailySkinStepId,
              visualReferenceId: exfoliateRef?.id,
              visualAssetPath: exfoliateRef?.assetPath,
              cautionNote:
                  'Do not combine with other exfoliating products until you confirm skin tolerance.',
            ),
          );
        } else if (alreadyUsesRetinoid) {
          adjustments.add(
            const GroomingRoutineAdjustment(
              kind: GroomingAdjustmentKind.omittedForSafety,
              focusArea: GroomingFocusArea.skinCare,
              title: 'Weekly surface exfoliation',
              reason:
                  'Omitted because your existing products include a retinoid, preventing over-exfoliation.',
            ),
          );
        } else if (avoidExfoliation) {
          adjustments.add(
            const GroomingRoutineAdjustment(
              kind: GroomingAdjustmentKind.omittedForSafety,
              focusArea: GroomingFocusArea.skinCare,
              title: 'Weekly surface exfoliation',
              reason: 'Omitted to protect sensitive or irritation-prone skin.',
            ),
          );
        } else if (alreadyUsesExfoliant) {
          adjustments.add(
            const GroomingRoutineAdjustment(
              kind: GroomingAdjustmentKind.omittedForSafety,
              focusArea: GroomingFocusArea.skinCare,
              title: 'Weekly surface exfoliation',
              reason:
                  'Omitted because your existing products already include an exfoliant.',
            ),
          );
        } else if (isQuickBudget) {
          adjustments.add(
            const GroomingRoutineAdjustment(
              kind: GroomingAdjustmentKind.omittedForTimeBudget,
              focusArea: GroomingFocusArea.skinCare,
              title: 'Optional weekly skin exfoliation',
              reason:
                  'Omitted under the Quick (2–3 min) budget so the routine stays focused on daily essentials.',
            ),
          );
        }
      }
    }

    // ── Beard care ──
    if (activeFocus.contains(GroomingFocusArea.beardCare)) {
      if (profileNoBeard) {
        knownInfo.add(
          'Beard care: Existing-beard oil and wash steps skipped because your profile indicates clean-shaven (from profile).',
        );
      } else {
        final beardSensitiveNeck = profileBeardConstraints.contains(
          'Sensitive neck skin',
        );
        final beardAvoidDailyRazor = profileBeardConstraints.contains(
          'Avoid daily razor shaving',
        );
        final beardNaturalCheek =
            profileBeardConstraints.contains('Keep natural cheek line') ||
            profileBeardConstraints.contains('Avoid sharp razor lines');
        final beardPreferGentle =
            preferGentle || avoidFragrance || beardSensitiveNeck;
        final isStubble = profileBeardLength == 'stubble';

        final oilRef = GroomingVisualLibrary.byId('beard_oil');
        final brushRef = GroomingVisualLibrary.byId('beard_brushing');
        final beardCautionParts = <String>[
          if (avoidFragrance && avoidAlcohol)
            'Avoid essential-oil fragrances and drying alcohols in beard products.'
          else if (avoidFragrance)
            'Avoid essential-oil scented beard oils if your skin reacts to fragrance.'
          else if (avoidAlcohol)
            'Avoid beard balms or tonics containing drying alcohol.',
          if (beardSensitiveNeck)
            'Because your profile notes sensitive neck skin, use gentle, fragrance-free formulas and avoid razor passes over irritated skin.',
        ];
        addStep(
          daily,
          GroomingRoutineStep(
            id: 'beard_daily_condition',
            cadence: RoutineCadence.daily,
            focusArea: GroomingFocusArea.beardCare,
            title: avoidBeardOil
                ? 'Brush & hydrate skin underneath'
                : 'Soften beard & skin underneath',
            purpose:
                'Keep facial hair manageable and prevent dry, flaky skin under the beard.',
            instructions: avoidBeardOil
                ? 'Gently massage a light non-comedogenic facial moisturizer into the skin beneath the beard, then brush downward.'
                : isStubble
                ? 'Work 1–2 drops of light beard oil or a gentle moisturizer into the jawline and stubble after rinsing.'
                : 'Work 2–4 drops of beard oil into the skin beneath the beard first, then comb downward.',
            frequency: 'Daily after showering or rinsing',
            productCategory: avoidBeardOil
                ? 'Oil-free${avoidAlcohol ? ', alcohol-free' : ''} hydrating gel + beard brush'
                : (beardPreferGentle || avoidAlcohol
                      ? '${avoidAlcohol ? 'Alcohol-free, ' : ''}${beardPreferGentle ? 'unscented ' : ''}lightweight beard oil'
                      : 'Beard oil or light balm'),
            usageGuidance: avoidAlcohol
                ? 'Focus on the skin under the chin and jaw using an alcohol-free formula to prevent dryness.'
                : 'Focus on the skin under the chin and jaw to reduce flaking.',
            practicalAlternative: alreadyUsesBeardOil && !avoidBeardOil
                ? 'You already listed beard oil/balm — continue using 2–4 drops daily without adding another bottle.'
                : 'For very short stubble, a gentle facial moisturizer massaged into the jawline works well.',
            timeEstimateMinutes: 1,
            orderIndex: dailyOrder++,
            dependsOnStepId: activeFocus.contains(GroomingFocusArea.skinCare)
                ? dailySkinStepId
                : null,
            visualReferenceId: avoidBeardOil ? brushRef?.id : oilRef?.id,
            visualAssetPath: avoidBeardOil
                ? brushRef?.assetPath
                : oilRef?.assetPath,
            cautionNote: beardCautionParts.isEmpty
                ? null
                : beardCautionParts.join(' '),
          ),
        );

        final washRef = GroomingVisualLibrary.byId('beard_washing');
        final washInstructions = beardNaturalCheek
            ? 'Cleanse with a mild beard wash 2–3x weekly, keep your natural cheek line, and tidy only stray lower-neck hairs${beardAvoidDailyRazor ? ' with a guarded trimmer (skipping daily razor passes)' : ''}.'
            : beardAvoidDailyRazor
            ? 'Cleanse with a mild beard wash 2–3x weekly and tidy stray neckline hairs with a guarded trimmer instead of a daily razor.'
            : 'Cleanse with a mild beard wash 2–3x weekly and tidy stray neckline hairs.';
        addStep(
          weekly,
          GroomingRoutineStep(
            id: 'beard_weekly_wash',
            cadence: RoutineCadence.weekly,
            focusArea: GroomingFocusArea.beardCare,
            title: 'Dedicated beard wash & edge tidy',
            purpose:
                'Cleanse trapped oils and maintain clean cheek and neck contours.',
            instructions: washInstructions,
            frequency: '2–3x per week',
            productCategory: beardPreferGentle || avoidAlcohol
                ? '${avoidAlcohol ? 'Alcohol-free, ' : ''}${beardPreferGentle ? 'fragrance-free ' : ''}mild beard wash + trimmer'
                : 'Mild beard wash + trimmer/detailer',
            usageGuidance: avoidAlcohol || beardSensitiveNeck
                ? 'Choose a mild, ${avoidAlcohol ? 'alcohol-free ' : ''}fragrance-free beard wash; avoid regular bar soap on facial hair.'
                : 'Avoid regular bar soap on facial hair, which can leave skin dry.',
            practicalAlternative:
                'A gentle sulfate-free facial cleanser can double as a beard wash.',
            timeEstimateMinutes: 4,
            orderIndex: weeklyOrder++,
            visualReferenceId: washRef?.id,
            visualAssetPath: washRef?.assetPath,
          ),
        );
      }
    }

    // ── Hair care ──
    if (activeFocus.contains(GroomingFocusArea.hairCare)) {
      final hairStyleRef = GroomingVisualLibrary.byId('hair_styling');
      final isCurlyOrCoily =
          profileHairType == 'curly' || profileHairType == 'coily';
      final isWavy = profileHairType == 'wavy';
      final isStraight = profileHairType == 'straight';
      final preferMinimalHair =
          profileHairEffort == 'minimal' ||
          profileHairPrefs.contains('Avoid daily styling') ||
          profileHairPrefs.contains('Avoid high-maintenance styles');
      final isLongOrMediumHair =
          profileHairLength == 'long' || profileHairLength == 'medium';

      // Under quick 2–3 min budget with all 4 focus areas selected, keep
      // daily steps capped at <= 3 min by omitting daily hair styling
      // (with explicit disclosure). Hair care remains covered weekly via
      // the scalp & product-buildup rinse.
      if (!isQuickBudget || activeFocus.length < 4) {
        final String hairDailyInstructions;
        if (preferMinimalHair) {
          hairDailyInstructions = isCurlyOrCoily
              ? 'Mist hair lightly with water and finger-detangle to keep $profileHairType texture neat without heavy daily styling.'
              : 'Rinse or mist hair lightly with water and finger-comb into place — skip heavy daily styling products.';
        } else if (isCurlyOrCoily) {
          hairDailyInstructions =
              'Dampen hair lightly, detangle gently with fingers or a wide-tooth comb, and smooth in a small amount of hydrating leave-in conditioner for $profileHairType hair.';
        } else if (isWavy) {
          hairDailyInstructions =
              'Mist hair lightly and work a small amount of lightweight cream through mid-lengths to support natural wave without weighing it down.';
        } else if (isStraight) {
          hairDailyInstructions =
              'Rinse or mist hair lightly and apply a pea-sized amount of lightweight matte cream if needed so straight strands stay light.';
        } else {
          hairDailyInstructions =
              'Rinse or mist hair lightly and apply a small amount of lightweight leave-in or styling cream if needed.';
        }

        final String hairDailyProductCategory;
        if (isCurlyOrCoily) {
          hairDailyProductCategory = preferGentle || avoidAlcohol
              ? 'Sulfate-free ${avoidAlcohol ? 'alcohol-free, ' : ''}${preferGentle ? 'fragrance-free ' : ''}moisturizing wash + hydrating leave-in'
              : 'Sulfate-free moisturizing shampoo/conditioner + curl-friendly leave-in';
        } else {
          hairDailyProductCategory = preferGentle || avoidAlcohol
              ? 'Gentle ${avoidAlcohol ? 'alcohol-free, ' : ''}${preferGentle ? 'fragrance-free ' : ''}shampoo/conditioner + light styler'
              : 'Gentle shampoo/conditioner + lightweight styler';
        }

        addStep(
          daily,
          GroomingRoutineStep(
            id: 'hair_daily_style',
            cadence: RoutineCadence.daily,
            focusArea: GroomingFocusArea.hairCare,
            title: 'Scalp-friendly daily prep',
            purpose: 'Maintain natural scalp balance and effortless shape.',
            instructions: hairDailyInstructions,
            frequency: 'Daily (shampoo 2–4x per week as needed)',
            productCategory: hairDailyProductCategory,
            usageGuidance: avoidAlcohol || isCurlyOrCoily
                ? 'Massage shampoo into the scalp${avoidAlcohol ? ' and avoid alcohol-heavy styling sprays or gels' : ''}${isCurlyOrCoily ? '; focus hydration on mid-lengths and ends' : ''}.'
                : 'Massage shampoo into the scalp rather than scrubbing hair ends.',
            practicalAlternative:
                'Water-only rinsing between wash days keeps natural oils balanced.',
            timeEstimateMinutes: 1,
            orderIndex: dailyOrder++,
            visualReferenceId: hairStyleRef?.id,
            visualAssetPath: hairStyleRef?.assetPath,
          ),
        );
      } else {
        adjustments.add(
          const GroomingRoutineAdjustment(
            kind: GroomingAdjustmentKind.omittedForTimeBudget,
            focusArea: GroomingFocusArea.hairCare,
            title: 'Daily hair styling',
            reason:
                'Daily hair styling is omitted under the Quick (2–3 minute) budget when all four focus areas are selected. Hair care remains covered weekly through the scalp and product-buildup rinse.',
          ),
        );
      }

      final hairCondRef = GroomingVisualLibrary.byId('hair_conditioning');
      final weeklyHairGuidance = isCurlyOrCoily
          ? 'Follow with a hydrating${avoidAlcohol ? ', alcohol-free' : ''} conditioner on mid-lengths and ends${isLongOrMediumHair ? ' suited to $profileHairLength hair' : ''} to preserve curl/coil moisture.'
          : isLongOrMediumHair
          ? 'Follow with ${avoidAlcohol ? 'an alcohol-free ' : ''}conditioner on mid-lengths and ends suited to $profileHairLength hair.'
          : avoidAlcohol
          ? 'Follow with an alcohol-free conditioner on mid-lengths to keep hair manageable.'
          : 'Follow with conditioner on mid-lengths to keep hair manageable.';
      addStep(
        weekly,
        GroomingRoutineStep(
          id: 'hair_weekly_condition',
          cadence: RoutineCadence.weekly,
          focusArea: GroomingFocusArea.hairCare,
          title: 'Deep scalp & product-buildup rinse',
          purpose: 'Remove styling residue while keeping hair strands soft.',
          instructions:
              'Take an extra minute to thoroughly massage the scalp and rinse out any styling residue.',
          frequency: '1x per week',
          productCategory: avoidAlcohol
              ? 'Alcohol-free clarifying or balancing shampoo + conditioner'
              : 'Clarifying or balancing shampoo + conditioner',
          usageGuidance: weeklyHairGuidance,
          practicalAlternative:
              'Two light passes with your regular gentle shampoo removes buildup without buying a second bottle.',
          timeEstimateMinutes: 3,
          orderIndex: weeklyOrder++,
          visualReferenceId: hairCondRef?.id,
          visualAssetPath: hairCondRef?.assetPath,
        ),
      );
    }

    // ── General hygiene ──
    if (activeFocus.contains(GroomingFocusArea.generalHygiene)) {
      final cleanserToolRef = GroomingVisualLibrary.byId('tool_cleanser');
      addStep(
        daily,
        GroomingRoutineStep(
          id: 'hygiene_daily_essentials',
          cadence: RoutineCadence.daily,
          focusArea: GroomingFocusArea.generalHygiene,
          title: 'Freshness & body care',
          purpose: 'Maintain daily cleanliness and underarm comfort.',
          instructions:
              'Cleanse body with lukewarm water, apply deodorant to dry skin, and trim/clean nails as needed.',
          frequency: 'Daily',
          productCategory: preferGentle || avoidFragrance || avoidAlcohol
              ? '${avoidFragrance || preferGentle ? 'Fragrance-free ' : ''}body wash & ${avoidAlcohol ? 'alcohol-free ' : ''}gentle deodorant'
              : 'Mild body cleanser & daily deodorant',
          usageGuidance: avoidAlcohol
              ? 'Use an alcohol-free deodorant and let underarms dry completely before applying.'
              : 'Let underarms dry completely before applying deodorant to reduce irritation.',
          practicalAlternative:
              'Keep a travel-size deodorant and lip balm in your bag for busy days.',
          timeEstimateMinutes: isQuickBudget ? 1 : 2,
          orderIndex: dailyOrder++,
          visualReferenceId: cleanserToolRef?.id,
          visualAssetPath: cleanserToolRef?.assetPath,
        ),
      );

      final towelRef = GroomingVisualLibrary.byId('tool_towel');
      addStep(
        weekly,
        GroomingRoutineStep(
          id: 'hygiene_weekly_nails_tools',
          cadence: RoutineCadence.weekly,
          focusArea: GroomingFocusArea.generalHygiene,
          title: 'Nail care & tool rinse',
          purpose:
              'Keep nails tidy and prevent oil/bacteria buildup on combs and linens.',
          instructions:
              'Trim and file fingernails, wash combs/brushes with warm soapy water, and change pillowcases.',
          frequency: '1x per week',
          productCategory: 'Nail clipper/file + mild soap + clean towels',
          usageGuidance:
              'Clean pillowcases weekly to reduce oil transfer to your face and beard.',
          practicalAlternative:
              'A quick Sunday-evening reset keeps nails and tools consistent.',
          timeEstimateMinutes: 5,
          orderIndex: weeklyOrder++,
          visualReferenceId: towelRef?.id,
          visualAssetPath: towelRef?.assetPath,
        ),
      );
    }

    // ── Monthly steps ONLY where appropriate ──
    final needsMonthlyToolCare =
        availableTime == GroomingTimeBudget.thorough ||
        activeFocus.contains(GroomingFocusArea.beardCare) ||
        activeFocus.contains(GroomingFocusArea.generalHygiene) ||
        skinConcerns.contains(SkinConcernOption.ingrownHairs);

    if (needsMonthlyToolCare) {
      final trimmerRef = GroomingVisualLibrary.byId('tool_trimmer');
      addStep(
        monthly,
        GroomingRoutineStep(
          id: 'monthly_tool_reset',
          cadence: RoutineCadence.monthly,
          focusArea: GroomingFocusArea.generalHygiene,
          title: 'Blade, trimmer & brush deep clean',
          purpose: 'Prevent dull-blade tugging and maintain hygienic tools.',
          instructions:
              'Brush out clipper guards, sanitize blades with blade spray or 70% isopropyl alcohol, and swap dull razor cartridges.',
          frequency: '1x per month (or every 4–6 shaves for blades)',
          productCategory: 'Blade brush + clipper oil / fresh razor blades',
          usageGuidance:
              'Clean, sharp blades significantly reduce tugging and post-shave bumps.',
          practicalAlternative:
              'Warm soapy water for plastic guards and a drop of clipper oil on metal teeth.',
          timeEstimateMinutes: 5,
          orderIndex: monthlyOrder++,
          visualReferenceId: trimmerRef?.id,
          visualAssetPath: trimmerRef?.assetPath,
        ),
      );
    }

    if (activeFocus.contains(GroomingFocusArea.hairCare)) {
      if (!isQuickBudget) {
        final hairScalpRef = GroomingVisualLibrary.byId('hair_scalp');
        final keepTopLength =
            hasHairFocus && profileHairPrefs.contains('Keep length on top');
        addStep(
          monthly,
          GroomingRoutineStep(
            id: 'monthly_trim_check',
            cadence: RoutineCadence.monthly,
            focusArea: GroomingFocusArea.hairCare,
            title: 'Neckline & haircut maintenance check',
            purpose: 'Keep sideburns and nape clean between full haircuts.',
            instructions: keepTopLength
                ? 'Keep your requested top length intact and check sideburns, ear edges, and nape growth for a light tidy-up.'
                : 'Check sideburns, ear edges, and nape growth to decide if a tidy-up trim is due.',
            frequency: 'Every 3–5 weeks',
            productCategory: 'Barber visit or home detailer',
            usageGuidance:
                'Booking on a predictable rhythm keeps shape effortless between cuts.',
            practicalAlternative:
                'Use a handheld mirror to check the nape before deciding if a full cut is needed.',
            timeEstimateMinutes: 5,
            orderIndex: monthlyOrder++,
            visualReferenceId: hairScalpRef?.id,
            visualAssetPath: hairScalpRef?.assetPath,
          ),
        );
      } else {
        adjustments.add(
          const GroomingRoutineAdjustment(
            kind: GroomingAdjustmentKind.omittedForTimeBudget,
            focusArea: GroomingFocusArea.hairCare,
            title: 'Monthly neckline & haircut check',
            reason:
                'Omitted under the Quick (2–3 min) budget; check sideburns and nape between regular barber visits.',
          ),
        );
      }
    }

    for (final adj in adjustments) {
      knownInfo.add('${adj.kind.label}: ${adj.title} — ${adj.reason}');
    }

    final noteParts = <String>[
      if (unknownInfo.isNotEmpty)
        'Some profile details (such as skin type or sensitivities) are missing, so this routine defaults to gentle, non-irritating categories.',
      if (adjustments.isNotEmpty)
        'Routine adjustments applied: ${adjustments.map((a) => '${a.title} (${a.kind.label.toLowerCase()})').join('; ')}.',
    ];
    final String? limitationNote = noteParts.isEmpty
        ? null
        : noteParts.join(' ');
    if (preferencesNote.trim().isNotEmpty) {
      knownInfo.add('Preferences note: ${preferencesNote.trim()}');
    }

    final totalDailyMins = daily.fold<int>(
      0,
      (sum, s) => sum + s.timeEstimateMinutes,
    );
    final String summary;
    if (isQuickBudget && activeFocus.length == 4) {
      summary =
          'Quick (~$totalDailyMins min daily) routine covering skin care, beard care, and daily hygiene, with hair care scheduled weekly.';
    } else {
      summary =
          'Personalized ${activeFocus.map((e) => e.label.toLowerCase()).join(', ')} routine'
          '${availableTime != null ? ' tailored to ${availableTime.label.toLowerCase()}' : ''}'
          ' (~$totalDailyMins min daily).';
    }

    return GroomingRoutineResult(
      summary: summary,
      dailySteps: daily,
      weeklySteps: weekly,
      monthlySteps: monthly,
      knownInfo: knownInfo,
      unknownInfo: unknownInfo,
      safetyDisclaimer: defaultSafetyDisclaimer,
      limitationNote: limitationNote,
      budgetAdjustments: adjustments,
    );
  }

  static String? _normalizedProfileCode(String? raw) {
    if (raw == null) return null;
    final norm = raw.trim().toLowerCase().replaceAll(' ', '_');
    if (norm.isEmpty || norm == 'not_sure' || norm == 'unknown') return null;
    return norm;
  }

  static String _formatProfileCode(String code) {
    final spaced = code.replaceAll('_', ' ');
    if (spaced.isEmpty) return spaced;
    return spaced[0].toUpperCase() + spaced.substring(1);
  }
}
