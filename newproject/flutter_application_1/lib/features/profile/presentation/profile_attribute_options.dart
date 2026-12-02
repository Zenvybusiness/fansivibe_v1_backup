import 'package:fansivibe/features/profile/data/user_profile_models.dart';

abstract final class ProfileAttributeOptions {
  static const List<String> allArchetypes = [
    'Minimalist',
    'Classic',
    'Street Style',
    'Bold',
    'Trendy',
    'Natural',
    'Bohemian',
    'Edgy',
    'Athleisure',
  ];

  static const Map<String, String?> faceShapeOptions = {
    'Not set': null,
    'Oval': 'oval',
    'Round': 'round',
    'Square': 'square',
    'Heart': 'heart',
    'Diamond': 'diamond',
    'Rectangular': 'rectangular',
  };
  static const Map<String, String?> skinToneOptions = {
    'Not set': null,
    'W00 · Warm 00': 'W00',
    'W01 · Warm 01': 'W01',
    'W02 · Warm 02': 'W02',
    'W03 · Warm 03': 'W03',
    'W04 · Warm 04': 'W04',
    'W05 · Warm 05': 'W05',
    'C00 · Cool 00': 'C00',
    'C01 · Cool 01': 'C01',
    'C02 · Cool 02': 'C02',
    'C03 · Cool 03': 'C03',
    'C04 · Cool 04': 'C04',
    'C05 · Cool 05': 'C05',
  };
  static const Map<String, String?> bodyTypeOptions = {
    'Not set': null,
    'Slim': 'slim',
    'Average': 'average',
    'Curvy': 'curvy',
    'Plus': 'plus',
  };
  static const Map<String, String?> hairTypeOptions = {
    'Not set': null,
    'Straight': 'straight',
    'Wavy': 'wavy',
    'Curly': 'curly',
    'Coily': 'coily',
  };
  static const Map<String, String?> hairDensityOptions = {
    'Not set': null,
    'Sparse': 'sparse',
    'Medium': 'medium',
    'Dense': 'dense',
  };

  static Map<String, String> replacements(ProfileAttribute attribute) {
    final options = switch (attribute) {
      ProfileAttribute.faceShape => faceShapeOptions,
      ProfileAttribute.skinTone => skinToneOptions,
      ProfileAttribute.bodyType => bodyTypeOptions,
      ProfileAttribute.hairType => hairTypeOptions,
      ProfileAttribute.hairDensity => hairDensityOptions,
      ProfileAttribute.styleType => {
        for (final style in allArchetypes) style: style,
      },
    };
    return {
      for (final entry in options.entries)
        if (entry.value case final value?)
          entry.key: attribute.normalize(value),
    };
  }

  static String label(ProfileAttribute attribute, String value) {
    final canonical = attribute.normalize(value);
    for (final entry in replacements(attribute).entries) {
      if (entry.value == canonical) return entry.key;
    }
    return value;
  }
}
