import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/shared/advisor_context/grooming_sensitivity_context.dart';

/// Deterministic recommendation, conflict-checking, and barber-guide engine
/// aligned with the backend `HAIRSTYLE_LOOKS` and Discover 2.0 hair catalog.
abstract final class HairstyleAdvisorEngine {
  static const List<HairstyleCatalogEntry> catalog = [
    HairstyleCatalogEntry(
      id: 'soft_taper',
      name: 'Soft Taper',
      tagline: 'Keep the top. Refine the sides.',
      overallAppearance:
          'Natural length on top with a gradual, clean taper around the ears and neckline.',
      imageAsset: 'assets/images/hairstyle/style_soft_taper.jpg',
      supportedTextures: {
        HairTextureOption.straight,
        HairTextureOption.wavy,
        HairTextureOption.curly,
        HairTextureOption.coily,
        HairTextureOption.notSure,
      },
      supportedLengths: {
        HairLengthOption.short,
        HairLengthOption.medium,
        HairLengthOption.long,
        HairLengthOption.notSure,
      },
      stylingEffort: StylingPreferenceOption.minimal,
      maintenance: 'Low-Medium • Trim every 4–5 weeks',
      stylingTips:
          'Towel-dry and apply a light cream or leave-in if needed. Works naturally without heavy heat.',
      bestFor: 'Balanced everyday shape while preserving top length',
      defaultTopLength: TopLengthChoice.keepCurrent,
      defaultSideTransition: SideTransitionChoice.lowTaper,
      defaultNeckline: NecklineChoice.natural,
      defaultFinish: FinishChoice.natural,
    ),
    HairstyleCatalogEntry(
      id: 'textured_crop',
      name: 'Textured Crop',
      tagline: 'Relaxed texture with clean, low-effort structure.',
      overallAppearance:
          'Slightly layered top with a soft, natural fringe and tapered sides.',
      imageAsset: 'assets/images/hairstyle/style_textured_crop.jpg',
      supportedTextures: {
        HairTextureOption.straight,
        HairTextureOption.wavy,
        HairTextureOption.curly,
        HairTextureOption.coily,
        HairTextureOption.notSure,
      },
      supportedLengths: {
        HairLengthOption.veryShort,
        HairLengthOption.short,
        HairLengthOption.medium,
        HairLengthOption.notSure,
      },
      stylingEffort: StylingPreferenceOption.minimal,
      maintenance: 'Low-Medium • Trim every 3–4 weeks',
      stylingTips:
          'Work a small amount of matte clay or sea salt spray through damp hair with fingers.',
      bestFor: 'Quick mornings and natural forward movement',
      defaultTopLength: TopLengthChoice.shorter,
      defaultSideTransition: SideTransitionChoice.lowTaper,
      defaultNeckline: NecklineChoice.tapered,
      defaultFinish: FinishChoice.textured,
    ),
    HairstyleCatalogEntry(
      id: 'side_part',
      name: 'Classic Side Part',
      tagline: 'Refined, versatile shape with tapered sides.',
      overallAppearance:
          'Medium length on top guided to one side, paired with neat scissor-tapered sides.',
      imageAsset: 'assets/images/hairstyle/style_side_part.jpg',
      supportedTextures: {
        HairTextureOption.straight,
        HairTextureOption.wavy,
        HairTextureOption.notSure,
      },
      supportedLengths: {
        HairLengthOption.short,
        HairLengthOption.medium,
        HairLengthOption.notSure,
      },
      stylingEffort: StylingPreferenceOption.moderate,
      maintenance: 'Low • Trim every 5–6 weeks',
      stylingTips:
          'Apply light styling cream to damp hair, set a natural part, and comb into place.',
      bestFor: 'Professional and smart-casual versatility',
      defaultTopLength: TopLengthChoice.keepCurrent,
      defaultSideTransition: SideTransitionChoice.softerTransition,
      defaultNeckline: NecklineChoice.clean,
      defaultFinish: FinishChoice.defined,
      requiresDailyStyling: true,
    ),
    HairstyleCatalogEntry(
      id: 'textured_quiff',
      name: 'Textured Quiff',
      tagline: 'Added lift and movement with clean proportions.',
      overallAppearance:
          'Volume through the front and crown with a textured finish and balanced taper.',
      imageAsset: 'assets/images/hairstyle/style_textured_quiff.jpg',
      supportedTextures: {
        HairTextureOption.straight,
        HairTextureOption.wavy,
        HairTextureOption.notSure,
      },
      supportedLengths: {
        HairLengthOption.medium,
        HairLengthOption.long,
        HairLengthOption.notSure,
      },
      stylingEffort: StylingPreferenceOption.high,
      maintenance: 'Medium • Trim every 4–5 weeks',
      stylingTips:
          'Apply volumizing mousse to damp hair, blow-dry upward, and finish with light matte clay.',
      bestFor: 'Adding height and expressive texture',
      defaultTopLength: TopLengthChoice.keepCurrent,
      defaultSideTransition: SideTransitionChoice.midTaper,
      defaultNeckline: NecklineChoice.tapered,
      defaultFinish: FinishChoice.textured,
      requiresDailyStyling: true,
    ),
    HairstyleCatalogEntry(
      id: 'classic_pompadour',
      name: 'Classic Pompadour',
      tagline: 'Swept-back volume with sharp, intentional sides.',
      overallAppearance:
          'Polished swept-back height on top with clean, structured sides.',
      imageAsset: 'assets/images/hairstyle/style_classic_pompadour.jpg',
      supportedTextures: {HairTextureOption.straight, HairTextureOption.wavy},
      supportedLengths: {HairLengthOption.medium, HairLengthOption.long},
      stylingEffort: StylingPreferenceOption.high,
      maintenance: 'High • Trim every 3–4 weeks',
      stylingTips:
          'Use pomade on towel-dried hair, blow-dry back and up, then comb smoothly.',
      bestFor: 'Formal polish and strong silhouette',
      defaultTopLength: TopLengthChoice.slightlyLonger,
      defaultSideTransition: SideTransitionChoice.midTaper,
      defaultNeckline: NecklineChoice.clean,
      defaultFinish: FinishChoice.defined,
      requiresDailyStyling: true,
      isHighMaintenance: true,
    ),
    HairstyleCatalogEntry(
      id: 'curly_fringe',
      name: 'Open Curly Fringe',
      tagline: 'Let natural curls frame the forehead with tapered sides.',
      overallAppearance:
          'Defined curl pattern preserved on top with gentle weight removal and soft sides.',
      imageAsset: 'assets/images/hairstyle/style_curly_fringe.jpg',
      supportedTextures: {
        HairTextureOption.curly,
        HairTextureOption.coily,
        HairTextureOption.wavy,
      },
      supportedLengths: {
        HairLengthOption.short,
        HairLengthOption.medium,
        HairLengthOption.long,
        HairLengthOption.notSure,
      },
      stylingEffort: StylingPreferenceOption.minimal,
      maintenance: 'Low-Medium • Trim every 5–6 weeks',
      stylingTips:
          'Scrunch curl cream or leave-in conditioner into damp hair and air-dry or diffuse gently.',
      bestFor:
          'Working with natural curls and coils without fighting shrinkage',
      defaultTopLength: TopLengthChoice.keepCurrent,
      defaultSideTransition: SideTransitionChoice.lowTaper,
      defaultNeckline: NecklineChoice.natural,
      defaultFinish: FinishChoice.natural,
    ),
    HairstyleCatalogEntry(
      id: 'flowing_medium',
      name: 'Flowing Medium',
      tagline: 'Layered movement with a soft, natural perimeter.',
      overallAppearance:
          'Medium-to-long layers that move naturally away from the face with minimal clippering.',
      imageAsset: 'assets/images/hairstyle/style_flowing_medium.jpg',
      supportedTextures: {
        HairTextureOption.straight,
        HairTextureOption.wavy,
        HairTextureOption.curly,
      },
      supportedLengths: {HairLengthOption.medium, HairLengthOption.long},
      stylingEffort: StylingPreferenceOption.moderate,
      maintenance: 'Low • Trim every 6–8 weeks',
      stylingTips:
          'Use a light leave-in conditioner or cream on damp ends and tuck behind ears as it dries.',
      bestFor: 'Preserving length and natural movement',
      defaultTopLength: TopLengthChoice.slightlyLonger,
      defaultSideTransition: SideTransitionChoice.softerTransition,
      defaultNeckline: NecklineChoice.natural,
      defaultFinish: FinishChoice.natural,
    ),
    HairstyleCatalogEntry(
      id: 'brushed_up_undercut',
      name: 'Brushed Up Undercut',
      tagline: 'Bold contrast between a lifted top and tight sides.',
      overallAppearance:
          'Longer brushed-up top paired with a crisp high-contrast side taper.',
      imageAsset: 'assets/images/hairstyle/style_brushed_up_undercut.jpg',
      supportedTextures: {
        HairTextureOption.straight,
        HairTextureOption.wavy,
        HairTextureOption.curly,
      },
      supportedLengths: {HairLengthOption.medium, HairLengthOption.long},
      stylingEffort: StylingPreferenceOption.high,
      maintenance: 'High • Trim sides every 2–3 weeks',
      stylingTips:
          'Apply sea salt spray, blow-dry upward, and shape with matte paste.',
      bestFor: 'High-contrast modern silhouettes',
      defaultTopLength: TopLengthChoice.keepCurrent,
      defaultSideTransition: SideTransitionChoice.highTaper,
      defaultNeckline: NecklineChoice.clean,
      defaultFinish: FinishChoice.defined,
      requiresDailyStyling: true,
      isHighMaintenance: true,
      hasVeryShortSides: true,
    ),
  ];

  /// Recommends a primary direction and ordered alternatives without
  /// fabricating face-shape analysis or match percentages.
  static HairstyleDirectionResult recommend({
    required HairTextureOption? texture,
    required HairLengthOption? currentLength,
    required StylingPreferenceOption? stylingPreference,
    required Set<String> preservedOrAvoided,
    HairstyleIntention intention = HairstyleIntention.findWhatSuitsMe,
    String customNotes = '',
    String? authorizedFaceShape,
    int photoCount = 0,
    Set<String> knownFromProfile = const {},
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    final hasConfirmedTexture =
        texture != null && texture != HairTextureOption.notSure;
    final hasConfirmedLength =
        currentLength != null && currentLength != HairLengthOption.notSure;
    final hasConfirmedStyling = stylingPreference != null;

    final eligible = <(HairstyleCatalogEntry, int)>[];
    final excluded = <(HairstyleCatalogEntry, int, List<String>)>[];

    for (final entry in catalog) {
      final exclusions = _hardExclusionsFor(
        entry,
        texture: texture,
        currentLength: currentLength,
        stylingPreference: stylingPreference,
        preservedOrAvoided: preservedOrAvoided,
      );
      final score = _scoreEntry(
        entry,
        texture: texture,
        currentLength: currentLength,
        stylingPreference: stylingPreference,
        preservedOrAvoided: preservedOrAvoided,
        intention: intention,
        customNotes: customNotes,
        authorizedFaceShape: authorizedFaceShape,
        groomingSensitivities: groomingSensitivities,
      );
      if (exclusions.isEmpty) {
        eligible.add((entry, score));
      } else {
        excluded.add((entry, score, exclusions));
      }
    }

    eligible.sort((a, b) => b.$2.compareTo(a.$2));
    excluded.sort((a, b) {
      final countCmp = a.$3.length.compareTo(b.$3.length);
      if (countCmp != 0) return countCmp;
      return b.$2.compareTo(a.$2);
    });

    if (!hasConfirmedTexture && !hasConfirmedLength && !hasConfirmedStyling) {
      if (eligible.isEmpty) {
        final unmetReasons = excluded.isNotEmpty
            ? excluded.first.$3.join('; ')
            : 'selected constraints';
        return HairstyleDirectionResult(
          currentDirection: null,
          alternatives: const [],
          knownInfo: [
            if (authorizedFaceShape != null && authorizedFaceShape.isNotEmpty)
              'Authorized profile face shape: $authorizedFaceShape',
            if (groomingSensitivities != null && groomingSensitivities.hasAny)
              'Grooming preferences (${groomingSensitivities.sourceLabel}): ${groomingSensitivities.activeLabels.join(', ')}',
          ],
          userProvidedInfo: [
            'Goal: ${intention.label}',
            if (texture == HairTextureOption.notSure) 'Hair texture: Not sure',
            if (currentLength == HairLengthOption.notSure)
              'Current length: Not sure',
            if (preservedOrAvoided.isNotEmpty)
              'Preferences: ${preservedOrAvoided.join(', ')}',
            if (customNotes.trim().isNotEmpty) 'Notes: ${customNotes.trim()}',
            if (photoCount > 0)
              '$photoCount current hair ${photoCount == 1 ? 'photo' : 'photos'} attached for reference',
          ],
          assumptions: const [],
          unknownInfo: [
            if (!hasConfirmedTexture) 'Hair texture is not confirmed.',
            if (!hasConfirmedLength) 'Current hair length is not confirmed.',
            if (!hasConfirmedStyling) 'Daily styling preference is not set.',
            if (authorizedFaceShape == null || authorizedFaceShape.isEmpty)
              'Face shape is not recorded in your profile (no face-shape claims made).',
          ],
          limitationNote:
              'No style in the catalog meets every selected constraint ($unmetReasons). Share confirmed hair details or relax a constraint to see eligible options.',
        );
      }

      final fallback = _buildOption(
        eligible.first.$1,
        texture: texture,
        currentLength: currentLength,
        stylingPreference: stylingPreference,
        preservedOrAvoided: preservedOrAvoided,
        intention: intention,
        customNotes: customNotes,
        authorizedFaceShape: authorizedFaceShape,
        groomingSensitivities: groomingSensitivities,
      );
      return HairstyleDirectionResult(
        currentDirection: fallback,
        alternatives: [
          for (final item in eligible.skip(1).take(3))
            _buildOption(
              item.$1,
              texture: texture,
              currentLength: currentLength,
              stylingPreference: stylingPreference,
              preservedOrAvoided: preservedOrAvoided,
              intention: intention,
              customNotes: customNotes,
              authorizedFaceShape: authorizedFaceShape,
              groomingSensitivities: groomingSensitivities,
            ),
        ],
        knownInfo: [
          if (authorizedFaceShape != null && authorizedFaceShape.isNotEmpty)
            'Authorized profile face shape: $authorizedFaceShape',
          if (groomingSensitivities != null && groomingSensitivities.hasAny)
            'Grooming preferences (${groomingSensitivities.sourceLabel}): ${groomingSensitivities.activeLabels.join(', ')}',
        ],
        userProvidedInfo: [
          'Goal: ${intention.label}',
          if (texture == HairTextureOption.notSure) 'Hair texture: Not sure',
          if (currentLength == HairLengthOption.notSure)
            'Current length: Not sure',
          if (preservedOrAvoided.isNotEmpty)
            'Preferences: ${preservedOrAvoided.join(', ')}',
          if (customNotes.trim().isNotEmpty) 'Notes: ${customNotes.trim()}',
          if (photoCount > 0)
            '$photoCount current hair ${photoCount == 1 ? 'photo' : 'photos'} attached for reference',
        ],
        assumptions: const ['Using general low-risk starting options.'],
        unknownInfo: [
          if (!hasConfirmedTexture) 'Hair texture is not confirmed.',
          if (!hasConfirmedLength) 'Current hair length is not confirmed.',
          if (!hasConfirmedStyling) 'Daily styling preference is not set.',
          if (authorizedFaceShape == null || authorizedFaceShape.isEmpty)
            'Face shape is not recorded in your profile (no face-shape claims made).',
        ],
        limitationNote:
            'Share at least one confirmed hair texture, length, or styling preference for a tailored recommendation.',
      );
    }

    final String? conflictLimitationNote;
    final HairstyleDirectionOption? primary;
    final List<HairstyleDirectionOption> alternatives;

    if (eligible.isNotEmpty) {
      conflictLimitationNote = null;
      final primaryEntry = eligible.first.$1;
      final alternativeEntries = eligible
          .skip(1)
          .take(4)
          .map((e) => e.$1)
          .toList();
      primary = _buildOption(
        primaryEntry,
        texture: texture,
        currentLength: currentLength,
        stylingPreference: stylingPreference,
        preservedOrAvoided: preservedOrAvoided,
        intention: intention,
        customNotes: customNotes,
        authorizedFaceShape: authorizedFaceShape,
        groomingSensitivities: groomingSensitivities,
      );
      alternatives = alternativeEntries
          .map(
            (entry) => _buildOption(
              entry,
              texture: texture,
              currentLength: currentLength,
              stylingPreference: stylingPreference,
              preservedOrAvoided: preservedOrAvoided,
              intention: intention,
              customNotes: customNotes,
              authorizedFaceShape: authorizedFaceShape,
              groomingSensitivities: groomingSensitivities,
            ),
          )
          .toList();
    } else {
      final unmetReasons = excluded.isNotEmpty
          ? excluded.first.$3.join('; ')
          : 'selected constraints';
      conflictLimitationNote =
          'No style in the catalog meets every selected constraint ($unmetReasons). Relax one or more constraints to see eligible directions.';
      primary = null;
      alternatives = const [];
    }

    final knownInfo = <String>[
      if (authorizedFaceShape != null && authorizedFaceShape.isNotEmpty)
        'Authorized profile face shape: $authorizedFaceShape',
      if (knownFromProfile.contains('texture') && texture != null)
        'Saved hair texture: ${texture.label}',
      if (knownFromProfile.contains('length') && currentLength != null)
        'Saved hair length: ${currentLength.label}',
      if (knownFromProfile.contains('styling') && stylingPreference != null)
        'Saved styling routine: ${stylingPreference.label}',
      if (groomingSensitivities != null && groomingSensitivities.hasAny)
        'Grooming preferences (${groomingSensitivities.sourceLabel}): ${groomingSensitivities.activeLabels.join(', ')}',
    ];

    final userProvidedInfo = <String>[
      'Goal: ${intention.label}',
      if (!knownFromProfile.contains('texture') && texture != null)
        'Hair texture: ${texture.label}',
      if (!knownFromProfile.contains('length') && currentLength != null)
        'Current length: ${currentLength.label}',
      if (!knownFromProfile.contains('styling') && stylingPreference != null)
        'Daily styling: ${stylingPreference.label}',
      if (preservedOrAvoided.isNotEmpty)
        'Preferences: ${preservedOrAvoided.join(', ')}',
      if (customNotes.trim().isNotEmpty) 'Notes: ${customNotes.trim()}',
      if (photoCount > 0)
        '$photoCount current hair ${photoCount == 1 ? 'photo' : 'photos'} attached for reference',
    ];

    final assumptions = <String>[
      if (texture == HairTextureOption.notSure)
        'Assuming medium-hold natural movement until your barber checks strand texture.',
      if (currentLength == HairLengthOption.notSure)
        'Assuming adaptable top length to avoid over-shortening.',
      if (photoCount > 0)
        'Attached photos are for your reference; automated vision measurement was not run.',
    ];

    final unknownInfo = <String>[
      if (authorizedFaceShape == null || authorizedFaceShape.isEmpty)
        'Face shape is not recorded in your profile (no face-shape claims made).',
      'Crown whorl, cowlicks, and exact hairline density must be checked in person.',
    ];

    return HairstyleDirectionResult(
      currentDirection: primary,
      alternatives: alternatives,
      knownInfo: knownInfo,
      userProvidedInfo: userProvidedInfo,
      assumptions: assumptions,
      unknownInfo: unknownInfo,
      limitationNote: conflictLimitationNote,
    );
  }

  static List<String> _hardExclusionsFor(
    HairstyleCatalogEntry entry, {
    required HairTextureOption? texture,
    required HairLengthOption? currentLength,
    required StylingPreferenceOption? stylingPreference,
    required Set<String> preservedOrAvoided,
  }) {
    final reasons = <String>[];

    if (texture != null &&
        texture != HairTextureOption.notSure &&
        !entry.supportedTextures.contains(texture)) {
      reasons.add('Not suited for ${texture.label.toLowerCase()} hair texture');
    }
    if (currentLength != null &&
        currentLength != HairLengthOption.notSure &&
        !entry.supportedLengths.contains(currentLength)) {
      reasons.add(
        'Requires different starting length than ${currentLength.label.toLowerCase()}',
      );
    }
    if (stylingPreference == StylingPreferenceOption.minimal &&
        entry.stylingEffort == StylingPreferenceOption.high) {
      reasons.add('Exceeds your minimal daily styling preference');
    }
    if (preservedOrAvoided.contains(
          HairPreservationOptions.avoidVeryShortSides,
        ) &&
        entry.hasVeryShortSides) {
      reasons.add('Conflicts with "Avoid very short sides"');
    }
    if (preservedOrAvoided.contains(
          HairPreservationOptions.avoidDailyStyling,
        ) &&
        entry.requiresDailyStyling) {
      reasons.add('Conflicts with "Avoid daily styling"');
    }
    if (preservedOrAvoided.contains(
          HairPreservationOptions.avoidHighMaintenance,
        ) &&
        entry.isHighMaintenance) {
      reasons.add('Conflicts with "Avoid high-maintenance cuts"');
    }
    if (preservedOrAvoided.contains(HairPreservationOptions.keepTopLength) &&
        entry.defaultTopLength == TopLengthChoice.shorter) {
      reasons.add('Conflicts with "Keep my top length"');
    }

    return reasons;
  }

  static int _scoreEntry(
    HairstyleCatalogEntry entry, {
    required HairTextureOption? texture,
    required HairLengthOption? currentLength,
    required StylingPreferenceOption? stylingPreference,
    required Set<String> preservedOrAvoided,
    required HairstyleIntention intention,
    required String customNotes,
    required String? authorizedFaceShape,
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    var score = 0;
    if (texture != null &&
        texture != HairTextureOption.notSure &&
        entry.supportedTextures.contains(texture)) {
      score += 4;
      if ((texture == HairTextureOption.curly ||
              texture == HairTextureOption.coily) &&
          entry.id == 'curly_fringe') {
        score += 2;
      }
    }
    if (currentLength != null &&
        currentLength != HairLengthOption.notSure &&
        entry.supportedLengths.contains(currentLength)) {
      score += 4;
    }
    if (stylingPreference != null) {
      if (entry.stylingEffort == stylingPreference) {
        score += 5;
      } else if (stylingPreference == StylingPreferenceOption.minimal &&
          entry.stylingEffort == StylingPreferenceOption.moderate) {
        score -= 2;
      } else if (stylingPreference == StylingPreferenceOption.moderate &&
          entry.stylingEffort == StylingPreferenceOption.high) {
        score -= 2;
      } else if (stylingPreference == StylingPreferenceOption.high &&
          entry.stylingEffort == StylingPreferenceOption.moderate) {
        score += 2;
      }
    }

    if (preservedOrAvoided.contains(HairPreservationOptions.keepTopLength)) {
      if (entry.defaultTopLength == TopLengthChoice.keepCurrent ||
          entry.defaultTopLength == TopLengthChoice.slightlyLonger) {
        score += 3;
      }
    }
    if (preservedOrAvoided.contains(HairPreservationOptions.keepOverallShape) &&
        (entry.id == 'soft_taper' || entry.id == 'side_part')) {
      score += entry.id == 'soft_taper' ? 3 : 1;
    }
    if (preservedOrAvoided.contains(
          HairPreservationOptions.openToCompleteChange,
        ) &&
        entry.id != 'soft_taper') {
      score += 2;
    }

    switch (intention) {
      case HairstyleIntention.findWhatSuitsMe:
        break;
      case HairstyleIntention.makeSmallChange:
        if (entry.id == 'soft_taper') score += 4;
        if (entry.id == 'side_part' || entry.id == 'curly_fringe') score += 2;
        if (entry.id == 'brushed_up_undercut') score -= 3;
      case HairstyleIntention.trySomethingNew:
        if (entry.id == 'textured_quiff' ||
            entry.id == 'classic_pompadour' ||
            entry.id == 'brushed_up_undercut' ||
            entry.id == 'flowing_medium' ||
            entry.id == 'curly_fringe') {
          score += 3;
        }
        if (entry.id == 'soft_taper') score -= 2;
      case HairstyleIntention.checkReference:
        if (entry.id == 'textured_crop' ||
            entry.id == 'side_part' ||
            entry.id == 'textured_quiff') {
          score += 2;
        }
      case HairstyleIntention.prepareForOccasion:
        if (entry.id == 'classic_pompadour' ||
            entry.id == 'side_part' ||
            entry.id == 'textured_quiff') {
          score += 3;
        }
    }

    final notes = customNotes.trim().toLowerCase();
    if (notes.isNotEmpty) {
      if ((_hasPositiveNoteTerm(notes, 'crop') ||
              _hasPositiveNoteTerm(notes, 'fringe')) &&
          (entry.id == 'textured_crop' || entry.id == 'curly_fringe')) {
        score += 4;
      }
      if ((_hasPositiveNoteTerm(notes, 'part') ||
              _hasPositiveNoteTerm(notes, 'classic')) &&
          entry.id == 'side_part') {
        score += 4;
      }
      if ((_hasPositiveNoteTerm(notes, 'quiff') ||
              _hasPositiveNoteTerm(notes, 'volume')) &&
          entry.id == 'textured_quiff') {
        score += 4;
      }
      if (_hasPositiveNoteTerm(notes, 'pompadour') &&
          entry.id == 'classic_pompadour') {
        score += 4;
      }
      if (_hasPositiveNoteTerm(notes, 'undercut') &&
          entry.id == 'brushed_up_undercut') {
        score += 4;
      }
      if ((_hasPositiveNoteTerm(notes, 'long') ||
              _hasPositiveNoteTerm(notes, 'flowing')) &&
          entry.id == 'flowing_medium') {
        score += 4;
      }
      if ((_hasPositiveNoteTerm(notes, 'taper') ||
              _hasPositiveNoteTerm(notes, 'ears covered')) &&
          entry.id == 'soft_taper') {
        score += 3;
      }
    }

    final face = authorizedFaceShape?.trim().toLowerCase();
    if (face != null && face.isNotEmpty && face != 'unknown') {
      if ((face == 'round' || face == 'oval') &&
          (entry.id == 'textured_quiff' ||
              entry.id == 'textured_crop' ||
              entry.id == 'classic_pompadour')) {
        score += 2;
      } else if (face == 'square' &&
          (entry.id == 'side_part' || entry.id == 'soft_taper')) {
        score += 2;
      } else if ((face == 'oblong' || face == 'long') &&
          (entry.id == 'textured_crop' ||
              entry.id == 'curly_fringe' ||
              entry.id == 'flowing_medium')) {
        score += 2;
      }
    }

    if (groomingSensitivities?.lowMaintenance == true &&
        entry.stylingEffort == StylingPreferenceOption.minimal) {
      score += 1;
    }

    return score;
  }

  static final RegExp _negationCuePattern = RegExp(
    r"\b(?:no|not|avoid|avoiding|without|never|don't|dont|do not|skip|dislike|hate|minus|except)\b",
  );

  static bool _hasPositiveNoteTerm(String notes, String term) {
    final pattern = RegExp(r'\b' + RegExp.escape(term) + r'\b');
    for (final match in pattern.allMatches(notes)) {
      final before = notes.substring(0, match.start);
      final clauseStart = [
        before.lastIndexOf(','),
        before.lastIndexOf(';'),
        before.lastIndexOf('.'),
        before.lastIndexOf('\n'),
        before.lastIndexOf(' but '),
        before.lastIndexOf(' however '),
      ].reduce((a, b) => a > b ? a : b);
      final clausePrefix = before.substring(
        clauseStart < 0 ? 0 : clauseStart + 1,
      );
      if (!_negationCuePattern.hasMatch(clausePrefix)) {
        return true;
      }
    }
    return false;
  }

  static HairstyleDirectionOption _buildOption(
    HairstyleCatalogEntry entry, {
    required HairTextureOption? texture,
    required HairLengthOption? currentLength,
    required StylingPreferenceOption? stylingPreference,
    required Set<String> preservedOrAvoided,
    HairstyleIntention intention = HairstyleIntention.findWhatSuitsMe,
    String customNotes = '',
    String? authorizedFaceShape,
    List<String> extraTradeOffs = const [],
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    var topLength = entry.defaultTopLength;
    var sideTransition = entry.defaultSideTransition;

    if (preservedOrAvoided.contains(HairPreservationOptions.keepTopLength) &&
        topLength == TopLengthChoice.shorter) {
      topLength = TopLengthChoice.keepCurrent;
    }
    if (preservedOrAvoided.contains(
          HairPreservationOptions.avoidVeryShortSides,
        ) &&
        sideTransition == SideTransitionChoice.highTaper) {
      sideTransition = SideTransitionChoice.lowTaper;
    }

    final refinement = HairstyleRefinement(
      topLength: topLength,
      sideTransition: sideTransition,
      neckline: entry.defaultNeckline,
      finish: entry.defaultFinish,
    );

    final why = _buildWhyList(
      entry: entry,
      refinement: refinement,
      texture: texture,
      stylingPreference: stylingPreference,
      preservedOrAvoided: preservedOrAvoided,
      intention: intention,
      customNotes: customNotes,
      authorizedFaceShape: authorizedFaceShape,
      isCustomRefinement: false,
      groomingSensitivities: groomingSensitivities,
    );

    final tradeOffs = _buildTradeOffs(
      entry: entry,
      refinement: refinement,
      extraTradeOffs: extraTradeOffs,
      groomingSensitivities: groomingSensitivities,
    );

    final uncertain = _buildUncertainDetails(refinement);

    final preservedStatus = preservedOrAvoided.isEmpty
        ? 'No strict exclusions set'
        : 'Honors ${preservedOrAvoided.length} saved ${preservedOrAvoided.length == 1 ? 'preference' : 'preferences'}';

    return HairstyleDirectionOption(
      entry: entry,
      refinement: refinement,
      whyThisDirection: why,
      tradeOffs: tradeOffs,
      uncertainDetails: uncertain,
      preservedPreferenceStatus: preservedStatus,
    );
  }

  static List<String> _buildWhyList({
    required HairstyleCatalogEntry entry,
    required HairstyleRefinement refinement,
    required HairTextureOption? texture,
    required StylingPreferenceOption? stylingPreference,
    required Set<String> preservedOrAvoided,
    required HairstyleIntention intention,
    required String customNotes,
    required String? authorizedFaceShape,
    required bool isCustomRefinement,
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    return <String>[
      if (isCustomRefinement) ...[
        switch (refinement.topLength) {
          TopLengthChoice.keepCurrent => 'Keeps your current top length.',
          TopLengthChoice.shorter =>
            'Trims the top shorter for easier control.',
          TopLengthChoice.slightlyLonger =>
            'Leaves slightly more length on top for movement.',
        },
        'Uses a ${refinement.sideTransition.label.toLowerCase()} on the sides.',
        'Finished with a ${refinement.neckline.label.toLowerCase()} neckline and ${refinement.finish.label.toLowerCase()} texture.',
      ] else if (preservedOrAvoided.contains(
        HairPreservationOptions.keepTopLength,
      ))
        'Preserves your requested top length.'
      else
        'Balances top proportion (${refinement.topLength.label.toLowerCase()}) with clean sides.',
      if (texture != null && texture != HairTextureOption.notSure)
        'Works well with ${texture.label.toLowerCase()} hair texture.'
      else
        'Adapts smoothly across natural hair textures.',
      if (stylingPreference != null)
        'Matches your "${stylingPreference.label}" daily routine.',
      if (authorizedFaceShape != null && authorizedFaceShape.isNotEmpty)
        'Complements your recorded $authorizedFaceShape face shape.',
      if (intention != HairstyleIntention.findWhatSuitsMe)
        'Aligned with your goal: ${intention.label}.',
      if (customNotes.trim().isNotEmpty)
        'Incorporates your note: "${customNotes.trim()}".',
      if (groomingSensitivities?.lowMaintenance == true &&
          entry.stylingEffort == StylingPreferenceOption.minimal)
        'Fits a simpler, low-maintenance styling routine.',
    ];
  }

  static List<String> _buildTradeOffs({
    required HairstyleCatalogEntry entry,
    required HairstyleRefinement refinement,
    List<String> extraTradeOffs = const [],
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    return <String>[
      ...extraTradeOffs,
      'Requires periodic maintenance (${entry.maintenance}).',
      if (refinement.sideTransition == SideTransitionChoice.highTaper)
        'High taper grows out visibly faster and needs side touch-ups every 2–3 weeks.',
      if (refinement.finish == FinishChoice.defined ||
          entry.requiresDailyStyling)
        'Benefits from light daily styling product to hold shape.'
      else
        'Exact side transition should be confirmed with your barber before cutting.',
      if (groomingSensitivities?.fragranceFree == true)
        'Product caution: Choose fragrance-free styling creams, clays, or leave-ins.',
      if (groomingSensitivities?.alcoholFree == true)
        'Product caution: Avoid alcohol-heavy hairsprays, gels, or drying styling sprays.',
      if (groomingSensitivities?.gentleOnly == true)
        'Gentle care: Prefer mild, sulfate-free washes and lightweight, non-irritating styling products.',
      if (groomingSensitivities?.lowMaintenance == true &&
          (entry.requiresDailyStyling || entry.isHighMaintenance))
        'Requires more daily styling than a low-maintenance routine.',
    ];
  }

  static List<String> _buildUncertainDetails(HairstyleRefinement refinement) {
    return <String>[
      'Exact ${refinement.sideTransition.label.toLowerCase()} height relative to your temple and ear line.',
      'How a ${refinement.neckline.label.toLowerCase()} neckline sits against your natural nape hairline.',
      'Crown growth direction and natural parting behavior.',
    ];
  }

  /// Checks whether [requested] conflicts with any protected preference in
  /// [preservedOrAvoided]. Returns `null` if compatible.
  static RefinementConflict? detectConflict({
    required HairstyleRefinement requested,
    required Set<String> preservedOrAvoided,
  }) {
    if (preservedOrAvoided.contains(HairPreservationOptions.keepTopLength) &&
        requested.topLength == TopLengthChoice.shorter) {
      return const RefinementConflict(
        protectedPreference: HairPreservationOptions.keepTopLength,
        requestedChange: 'Top Length: Shorter',
        explanation:
            'You asked to keep your top length. Choosing "Shorter" on top conflicts with that protected preference.',
      );
    }

    if (preservedOrAvoided.contains(
          HairPreservationOptions.avoidVeryShortSides,
        ) &&
        requested.sideTransition == SideTransitionChoice.highTaper) {
      return const RefinementConflict(
        protectedPreference: HairPreservationOptions.avoidVeryShortSides,
        requestedChange: 'Side Transition: High Taper',
        explanation:
            'You asked to avoid very short sides. A High Taper exposes more skin high on the sides.',
      );
    }

    if (preservedOrAvoided.contains(
          HairPreservationOptions.avoidDailyStyling,
        ) &&
        requested.finish == FinishChoice.defined) {
      return const RefinementConflict(
        protectedPreference: HairPreservationOptions.avoidDailyStyling,
        requestedChange: 'Finish: Defined',
        explanation:
            'You asked to avoid daily styling. A Defined finish usually requires daily product or blow-drying.',
      );
    }

    if (preservedOrAvoided.contains(
          HairPreservationOptions.avoidHighMaintenance,
        ) &&
        requested.sideTransition == SideTransitionChoice.highTaper) {
      return const RefinementConflict(
        protectedPreference: HairPreservationOptions.avoidHighMaintenance,
        requestedChange: 'Side Transition: High Taper',
        explanation:
            'You asked to avoid high-maintenance cuts. A High Taper grows out quickly and needs frequent side cleanups.',
      );
    }

    return null;
  }

  /// Applies a conflict-free [refinement] to [option] and refreshes its
  /// reasons, trade-offs, and uncertain details.
  static HairstyleDirectionOption applyRefinement({
    required HairstyleDirectionOption option,
    required HairstyleRefinement refinement,
    required Set<String> preservedOrAvoided,
    HairTextureOption? texture,
    StylingPreferenceOption? stylingPreference,
    HairstyleIntention intention = HairstyleIntention.findWhatSuitsMe,
    String customNotes = '',
    String? authorizedFaceShape,
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    final updatedWhy = _buildWhyList(
      entry: option.entry,
      refinement: refinement,
      texture: texture,
      stylingPreference: stylingPreference,
      preservedOrAvoided: preservedOrAvoided,
      intention: intention,
      customNotes: customNotes,
      authorizedFaceShape: authorizedFaceShape,
      isCustomRefinement: true,
      groomingSensitivities: groomingSensitivities,
    );

    return option.copyWith(
      refinement: refinement,
      whyThisDirection: updatedWhy,
      tradeOffs: _buildTradeOffs(
        entry: option.entry,
        refinement: refinement,
        groomingSensitivities: groomingSensitivities,
      ),
      uncertainDetails: _buildUncertainDetails(refinement),
      preservedPreferenceStatus: preservedOrAvoided.isEmpty
          ? 'Custom refinement applied'
          : 'Honors ${preservedOrAvoided.length} protected ${preservedOrAvoided.length == 1 ? 'preference' : 'preferences'}',
    );
  }

  /// Builds practical barber instructions for Screen 8.
  static BarberGuideData buildBarberGuide({
    required HairstyleDirectionOption direction,
    required HairTextureOption? texture,
    required HairLengthOption? currentLength,
    required StylingPreferenceOption? stylingPreference,
    required Set<String> preservedOrAvoided,
    String customNotes = '',
    GroomingSensitivityContext? groomingSensitivities,
  }) {
    final ref = direction.refinement;
    final topInstruction = switch (ref.topLength) {
      TopLengthChoice.keepCurrent =>
        'Keep the requested top length — only lightly tidy split ends if needed.',
      TopLengthChoice.shorter =>
        'Take the top slightly shorter while keeping balanced proportion.',
      TopLengthChoice.slightlyLonger =>
        'Leave extra length through the top so it can be styled with movement.',
    };

    final sideInstruction = switch (ref.sideTransition) {
      SideTransitionChoice.lowTaper =>
        'Create a low, soft taper around the ears and temple without going too high.',
      SideTransitionChoice.midTaper =>
        'Blend a clean mid taper on the sides into the top length.',
      SideTransitionChoice.highTaper =>
        'Cut a crisp high taper on the sides with a clean blend to the crown.',
      SideTransitionChoice.softerTransition =>
        'Use scissor-over-comb for a softer, gradual transition on the sides.',
    };

    final necklineInstruction = switch (ref.neckline) {
      NecklineChoice.natural =>
        'Maintain a natural neckline that grows out cleanly.',
      NecklineChoice.clean =>
        'Square/clean up the neckline lightly without raising it too high.',
      NecklineChoice.tapered =>
        'Taper the neckline smoothly into the skin for a seamless grow-out.',
    };

    final finishInstruction = switch (ref.finish) {
      FinishChoice.natural =>
        'Preserve natural movement without heavy texturizing.',
      FinishChoice.textured =>
        'Point-cut lightly on top to add subtle separation and texture.',
      FinishChoice.defined =>
        'Shape clean perimeter lines for a structured, defined finish.',
    };

    final instructions = <String>[
      topInstruction,
      sideInstruction,
      necklineInstruction,
      finishInstruction,
      'Confirm the exact transition height and hairline around the ears before cutting.',
    ];

    final characteristics = <String>[
      if (texture != null) 'Texture: ${texture.label}',
      if (currentLength != null) 'Current length: ${currentLength.label}',
      if (stylingPreference != null)
        'Routine: ${stylingPreference.label} (${stylingPreference.subtitle})',
    ];

    final preserved = <String>[
      ...preservedOrAvoided,
      if (customNotes.trim().isNotEmpty) 'Note: ${customNotes.trim()}',
    ];

    final sensitivityCautions = <String>[
      if (groomingSensitivities?.fragranceFree == true)
        'Choose fragrance-free styling products.',
      if (groomingSensitivities?.alcoholFree == true)
        'Avoid alcohol-heavy gels or sprays.',
      if (groomingSensitivities?.gentleOnly == true)
        'Prefer gentle, non-irritating formulas.',
    ];
    final stylingRoutine = sensitivityCautions.isEmpty
        ? direction.entry.stylingTips
        : '${direction.entry.stylingTips} (${sensitivityCautions.join(' ')})';

    return BarberGuideData(
      selectedDirection: direction,
      instructions: instructions,
      hairCharacteristics: characteristics,
      preservedPreferences: preserved,
      maintenanceGuidance: direction.entry.maintenance,
      stylingRoutine: stylingRoutine,
      confirmWithBarber: direction.uncertainDetails,
    );
  }
}
