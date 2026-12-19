import 'dart:typed_data';

/// Camera or gallery photo angle for Screen 3 (Upload Current Hair Photos).
enum HairPhotoAngle {
  front('Front View', isRequired: true),
  left('Left Side', isRequired: false),
  right('Right Side', isRequired: false);

  const HairPhotoAngle(this.label, {required this.isRequired});

  final String label;
  final bool isRequired;
}

/// In-memory photo attachment for the current hairstyle advisor session.
///
/// Held in memory only — never persisted to disk, never logged, and cleared
/// immediately on account switch.
class HairPhotoAttachment {
  const HairPhotoAttachment({
    required this.angle,
    required this.bytes,
    required this.filename,
    required this.attachedAt,
  });

  final HairPhotoAngle angle;
  final Uint8List bytes;
  final String filename;
  final DateTime attachedAt;
}

/// Hairstyle intention options for Screen 2.
enum HairstyleIntention {
  findWhatSuitsMe(
    'find_what_suits_me',
    'Find What Suits Me',
    'Discover balanced directions tailored to your hair and routine.',
    'assets/images/hairstyle/intention_find_what_suits_me.png',
  ),
  makeSmallChange(
    'make_small_change',
    'Make a Small Change',
    'Keep your familiar shape while tidying sides and balance.',
    'assets/images/hairstyle/intention_make_small_change.png',
  ),
  trySomethingNew(
    'try_something_new',
    'Try Something New',
    'Explore a fresh silhouette or noticeable change in structure.',
    'assets/images/hairstyle/intention_try_something_new.png',
  ),
  checkReference(
    'check_reference',
    'Check a Reference',
    'See how a style direction fits your hair texture and routine.',
    'assets/images/hairstyle/intention_check_reference.png',
  ),
  prepareForOccasion(
    'prepare_occasion',
    'Prepare for an Occasion',
    'Dial in a polished cut and finish for an upcoming event.',
    'assets/images/hairstyle/intention_prepare_occasion.png',
  );

  const HairstyleIntention(
    this.code,
    this.label,
    this.subtitle,
    this.imageAsset,
  );

  final String code;
  final String label;
  final String subtitle;
  final String imageAsset;
}

/// Hair texture options for Screen 4A.
enum HairTextureOption {
  straight(
    'straight',
    'Straight',
    'Smooth strands that lie flat',
    'assets/images/hairstyle/texture_straight.jpg',
  ),
  wavy(
    'wavy',
    'Wavy',
    'Gentle S-shaped bends and movement',
    'assets/images/hairstyle/texture_wavy.jpg',
  ),
  curly(
    'curly',
    'Curly',
    'Defined spirals and natural volume',
    'assets/images/hairstyle/texture_curly.jpg',
  ),
  coily(
    'coily',
    'Coily',
    'Tight coils with rich texture',
    'assets/images/hairstyle/texture_coily.jpg',
  ),
  notSure(
    'not_sure',
    'Not sure',
    'We will account for uncertainty',
    'assets/images/hairstyle/texture_not_sure.jpg',
  );

  const HairTextureOption(
    this.code,
    this.label,
    this.subtitle,
    this.imageAsset,
  );

  final String code;
  final String label;
  final String subtitle;
  final String imageAsset;

  static HairTextureOption? fromProfileValue(String? raw) {
    if (raw == null || raw.trim().isEmpty) return null;
    final normalized = raw.trim().toLowerCase();
    for (final option in values) {
      if (option.code == normalized ||
          option.label.toLowerCase() == normalized) {
        return option;
      }
    }
    return null;
  }
}

/// Current hair length options for Screen 4B.
enum HairLengthOption {
  veryShort(
    'very_short',
    'Very Short',
    'Close-cropped or clipper length',
    'assets/images/hairstyle/length_very_short.jpg',
  ),
  short(
    'short',
    'Short',
    'Above the ears and collar',
    'assets/images/hairstyle/length_short.jpg',
  ),
  medium(
    'medium',
    'Medium',
    'Covers ears or reaches brow',
    'assets/images/hairstyle/length_medium.jpg',
  ),
  long(
    'long',
    'Long',
    'Below the jawline or collar',
    'assets/images/hairstyle/length_long.jpg',
  ),
  notSure(
    'not_sure',
    'Not Sure',
    'We will keep options flexible',
    'assets/images/hairstyle/length_not_sure.jpg',
  );

  const HairLengthOption(this.code, this.label, this.subtitle, this.imageAsset);

  final String code;
  final String label;
  final String subtitle;
  final String imageAsset;

  static HairLengthOption? fromProfileValue(String? raw) {
    if (raw == null || raw.trim().isEmpty) return null;
    final normalized = raw.trim().toLowerCase().replaceAll(' ', '_');
    for (final option in values) {
      if (option.code == normalized ||
          option.label.toLowerCase() == raw.trim().toLowerCase()) {
        return option;
      }
    }
    return null;
  }
}

/// Daily styling effort options for Screen 4C.
enum StylingPreferenceOption {
  minimal(
    'minimal',
    'Minimal Styling',
    'Quick and easy.',
    'assets/images/hairstyle/styling_minimal.jpg',
  ),
  moderate(
    'moderate',
    'Some Styling Is Fine',
    'Comfortable with a little effort.',
    'assets/images/hairstyle/styling_moderate.jpg',
  ),
  high(
    'high',
    'I Enjoy Styling',
    'Happy to experiment with different looks.',
    'assets/images/hairstyle/styling_high.jpg',
  );

  const StylingPreferenceOption(
    this.code,
    this.label,
    this.subtitle,
    this.imageAsset,
  );

  final String code;
  final String label;
  final String subtitle;
  final String imageAsset;

  /// Legacy global `maintenancePreference` contract value (`low`/`medium`/`high`).
  ///
  /// Hairstyle Advisor now persists its own `hairStylingEffort` (`code`:
  /// `minimal`/`moderate`/`high`) under `settings['hairstyleAdvisor']` instead
  /// of writing to global `preferences['maintenancePreference']`.
  String get profileMaintenanceValue => switch (this) {
    StylingPreferenceOption.minimal => 'low',
    StylingPreferenceOption.moderate => 'medium',
    StylingPreferenceOption.high => 'high',
  };

  /// Parses the feature-specific `settings['hairstyleAdvisor']['hairStylingEffort']`
  /// value (`minimal`/`moderate`/`high`).
  static StylingPreferenceOption? fromHairStylingEffort(String? raw) {
    if (raw == null || raw.trim().isEmpty) return null;
    final normalized = raw.trim().toLowerCase();
    return switch (normalized) {
      'minimal' => StylingPreferenceOption.minimal,
      'moderate' => StylingPreferenceOption.moderate,
      'high' => StylingPreferenceOption.high,
      _ => null,
    };
  }

  /// Maps a legacy global `maintenancePreference` (`low`/`medium`/`high` or
  /// legacy aliases) to a read-only initial [StylingPreferenceOption] hint.
  static StylingPreferenceOption? fromLegacyMaintenancePreference(String? raw) {
    if (raw == null || raw.trim().isEmpty) return null;
    final normalized = raw.trim().toLowerCase();
    return switch (normalized) {
      'minimal' ||
      'low' ||
      'minimal_styling' => StylingPreferenceOption.minimal,
      'moderate' || 'medium' || 'balanced' => StylingPreferenceOption.moderate,
      'high' || 'enjoy_styling' => StylingPreferenceOption.high,
      _ => null,
    };
  }

  static StylingPreferenceOption? fromProfileValue(String? raw) =>
      fromLegacyMaintenancePreference(raw);
}

/// Supported preservation / avoidance chips for Screen 4D.
abstract final class HairPreservationOptions {
  static const String keepTopLength = 'Keep my top length';
  static const String avoidVeryShortSides = 'Avoid very short sides';
  static const String keepOverallShape = 'Keep my current overall shape';
  static const String avoidDailyStyling = 'Avoid daily styling';
  static const String avoidHighMaintenance = 'Avoid high-maintenance cuts';
  static const String openToCompleteChange = 'Open to a complete change';

  static const List<String> all = [
    keepTopLength,
    avoidVeryShortSides,
    keepOverallShape,
    avoidDailyStyling,
    avoidHighMaintenance,
    openToCompleteChange,
  ];
}

/// Top length refinement options for Screen 6.
enum TopLengthChoice {
  keepCurrent('keep_current', 'Keep Current'),
  shorter('shorter', 'Shorter'),
  slightlyLonger('slightly_longer', 'Slightly Longer');

  const TopLengthChoice(this.code, this.label);
  final String code;
  final String label;
}

/// Side transition refinement options for Screen 6.
enum SideTransitionChoice {
  lowTaper('low_taper', 'Low Taper'),
  midTaper('mid_taper', 'Mid Taper'),
  highTaper('high_taper', 'High Taper'),
  softerTransition('softer_transition', 'Softer Transition');

  const SideTransitionChoice(this.code, this.label);
  final String code;
  final String label;
}

/// Neckline refinement options for Screen 6.
enum NecklineChoice {
  natural('natural', 'Natural'),
  clean('clean', 'Clean'),
  tapered('tapered', 'Tapered');

  const NecklineChoice(this.code, this.label);
  final String code;
  final String label;
}

/// Finish / texture refinement options for Screen 6.
enum FinishChoice {
  natural('natural', 'Natural'),
  textured('textured', 'Textured'),
  defined('defined', 'Defined');

  const FinishChoice(this.code, this.label);
  final String code;
  final String label;
}

/// Mutable refinement parameters adjusted in Screen 6.
class HairstyleRefinement {
  const HairstyleRefinement({
    this.topLength = TopLengthChoice.keepCurrent,
    this.sideTransition = SideTransitionChoice.lowTaper,
    this.neckline = NecklineChoice.natural,
    this.finish = FinishChoice.natural,
  });

  final TopLengthChoice topLength;
  final SideTransitionChoice sideTransition;
  final NecklineChoice neckline;
  final FinishChoice finish;

  HairstyleRefinement copyWith({
    TopLengthChoice? topLength,
    SideTransitionChoice? sideTransition,
    NecklineChoice? neckline,
    FinishChoice? finish,
  }) {
    return HairstyleRefinement(
      topLength: topLength ?? this.topLength,
      sideTransition: sideTransition ?? this.sideTransition,
      neckline: neckline ?? this.neckline,
      finish: finish ?? this.finish,
    );
  }
}

/// Conflict detected when a refinement violates a protected user preference.
class RefinementConflict {
  const RefinementConflict({
    required this.protectedPreference,
    required this.requestedChange,
    required this.explanation,
  });

  final String protectedPreference;
  final String requestedChange;
  final String explanation;
}

/// Unified hairstyle catalog entry aligned with `HAIRSTYLE_LOOKS` and Discover 2.0.
class HairstyleCatalogEntry {
  const HairstyleCatalogEntry({
    required this.id,
    required this.name,
    required this.tagline,
    required this.overallAppearance,
    required this.imageAsset,
    this.sideImageAsset,
    required this.supportedTextures,
    required this.supportedLengths,
    required this.stylingEffort,
    required this.maintenance,
    required this.stylingTips,
    required this.bestFor,
    required this.defaultTopLength,
    required this.defaultSideTransition,
    required this.defaultNeckline,
    required this.defaultFinish,
    this.requiresDailyStyling = false,
    this.isHighMaintenance = false,
    this.hasVeryShortSides = false,
  });

  final String id;
  final String name;
  final String tagline;
  final String overallAppearance;
  final String imageAsset;
  final String? sideImageAsset;
  final Set<HairTextureOption> supportedTextures;
  final Set<HairLengthOption> supportedLengths;
  final StylingPreferenceOption stylingEffort;
  final String maintenance;
  final String stylingTips;
  final String bestFor;
  final TopLengthChoice defaultTopLength;
  final SideTransitionChoice defaultSideTransition;
  final NecklineChoice defaultNeckline;
  final FinishChoice defaultFinish;
  final bool requiresDailyStyling;
  final bool isHighMaintenance;
  final bool hasVeryShortSides;
}

/// A concrete hairstyle recommendation with personalized reasoning.
class HairstyleDirectionOption {
  const HairstyleDirectionOption({
    required this.entry,
    required this.refinement,
    required this.whyThisDirection,
    required this.tradeOffs,
    required this.uncertainDetails,
    required this.preservedPreferenceStatus,
  });

  final HairstyleCatalogEntry entry;
  final HairstyleRefinement refinement;
  final List<String> whyThisDirection;
  final List<String> tradeOffs;
  final List<String> uncertainDetails;
  final String preservedPreferenceStatus;

  HairstyleDirectionOption copyWith({
    HairstyleCatalogEntry? entry,
    HairstyleRefinement? refinement,
    List<String>? whyThisDirection,
    List<String>? tradeOffs,
    List<String>? uncertainDetails,
    String? preservedPreferenceStatus,
  }) {
    return HairstyleDirectionOption(
      entry: entry ?? this.entry,
      refinement: refinement ?? this.refinement,
      whyThisDirection: whyThisDirection ?? this.whyThisDirection,
      tradeOffs: tradeOffs ?? this.tradeOffs,
      uncertainDetails: uncertainDetails ?? this.uncertainDetails,
      preservedPreferenceStatus:
          preservedPreferenceStatus ?? this.preservedPreferenceStatus,
    );
  }
}

/// Status of the last profile persistence attempt.
enum ProfileSyncStatus { idle, sessionOnly, noUpdates, synced, partial, failed }

/// Full recommendation output for Screen 5, 7, 8, and 9.
class HairstyleDirectionResult {
  const HairstyleDirectionResult({
    required this.currentDirection,
    required this.alternatives,
    required this.knownInfo,
    required this.userProvidedInfo,
    required this.assumptions,
    required this.unknownInfo,
    this.limitationNote,
  });

  final HairstyleDirectionOption? currentDirection;
  final List<HairstyleDirectionOption> alternatives;
  final List<String> knownInfo;
  final List<String> userProvidedInfo;
  final List<String> assumptions;
  final List<String> unknownInfo;
  final String? limitationNote;

  bool get hasEligibleRecommendation => currentDirection != null;
  bool get hasReliableRecommendation =>
      currentDirection != null && limitationNote == null;
}

/// Practical barber instructions generated for Screen 8.
class BarberGuideData {
  const BarberGuideData({
    required this.selectedDirection,
    required this.instructions,
    required this.hairCharacteristics,
    required this.preservedPreferences,
    required this.maintenanceGuidance,
    required this.stylingRoutine,
    required this.confirmWithBarber,
  });

  final HairstyleDirectionOption selectedDirection;
  final List<String> instructions;
  final List<String> hairCharacteristics;
  final List<String> preservedPreferences;
  final String maintenanceGuidance;
  final String stylingRoutine;
  final List<String> confirmWithBarber;
}
