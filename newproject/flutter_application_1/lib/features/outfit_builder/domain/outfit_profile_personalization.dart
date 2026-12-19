import 'package:fansivibe/features/outfit_builder/data/outfit_builder_mock_data.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';

/// Profile-derived preselection defaults for [BuildOutfitScreen].
class OutfitProfileDefaults {
  const OutfitProfileDefaults({this.occasionId, this.moodId, this.fitId});

  final String? occasionId;
  final String? moodId;
  final String? fitId;
}

/// Maps canonical [UserProfile] preferences and style archetype into
/// supported [BuilderOption] IDs without inventing unsupported values.
abstract final class OutfitProfilePersonalizer {
  /// Valid fallback IDs used when building an outfit via natural-language
  /// query without explicit chip selections.
  static const String defaultNaturalLanguageOccasion = 'casual';
  static const String defaultNaturalLanguageMood = 'classic';
  static const String defaultNaturalLanguageFit = 'relaxed';
  static const String defaultNaturalLanguageColorPalette = 'monochrome';

  /// Conservative, semantically equivalent mapping from `styleProfile.styleType`
  /// to supported [BuilderOption.moodOptions] IDs.
  static const Map<String, String> _styleTypeToMoodId = {
    'minimal': 'minimal',
    'minimalist': 'minimal',
    'classic': 'classic',
    'bold': 'bold',
    'eclectic': 'eclectic',
  };

  /// Resolves supported [BuilderOption] IDs from [profile].
  ///
  /// When [initialOccasion] is provided (e.g., from an event handoff),
  /// profile `preferredOccasions` is not used so the event occasion keeps
  /// priority.
  static OutfitProfileDefaults resolveDefaults(
    UserProfile profile, {
    String? initialOccasion,
  }) {
    return OutfitProfileDefaults(
      occasionId: initialOccasion == null
          ? mapOccasionFromProfile(profile)
          : null,
      moodId: mapMoodFromStyleType(profile.styleProfile.styleType),
      fitId: mapFitFromProfile(profile),
    );
  }

  /// Returns the first `preferences.preferredOccasions` entry only if it
  /// matches a supported [BuilderOption.occasionOptions] ID.
  static String? mapOccasionFromProfile(UserProfile profile) {
    final raw =
        profile.preferences['preferredOccasions'] ??
        profile.preferences['preferred_occasions'];
    if (raw is! List || raw.isEmpty) return null;
    final first = raw.first;
    if (first is! String) return null;
    final normalized = first.trim().toLowerCase();
    if (BuilderOption.occasionOptions.any((o) => o.id == normalized)) {
      return normalized;
    }
    return null;
  }

  /// Maps [styleType] to a supported [BuilderOption.moodOptions] ID only when
  /// an explicit semantic equivalence exists.
  static String? mapMoodFromStyleType(String? styleType) {
    if (styleType == null) return null;
    final normalized = styleType.trim().toLowerCase();
    final mapped = _styleTypeToMoodId[normalized];
    if (mapped == null) return null;
    if (BuilderOption.moodOptions.any((o) => o.id == mapped)) {
      return mapped;
    }
    return null;
  }

  /// Returns a supported [BuilderOption.fitOptions] ID from
  /// `preferences.preferredFits` only when an exact supported ID exists.
  ///
  /// Body type and body measurements are never mapped to clothing fit.
  static String? mapFitFromProfile(UserProfile profile) {
    final raw =
        profile.preferences['preferredFits'] ??
        profile.preferences['preferred_fits'];
    if (raw is! List) return null;
    for (final item in raw) {
      if (item is! String) continue;
      final normalized = item.trim().toLowerCase();
      if (BuilderOption.fitOptions.any((o) => o.id == normalized)) {
        return normalized;
      }
    }
    return null;
  }
}
