class PreferenceSuggestion {
  const PreferenceSuggestion({
    required this.id,
    required this.group,
    required this.value,
    required this.label,
    required this.distinctTargets,
    required this.limitation,
  });

  factory PreferenceSuggestion.fromJson(Map<String, dynamic> json) =>
      PreferenceSuggestion(
        id: json['id'] as String,
        group: json['group'] as String,
        value: json['value'] as String,
        label: json['label'] as String,
        distinctTargets: json['distinctTargets'] as int,
        limitation: json['limitation'] as String,
      );

  final String id;
  final String group;
  final String value;
  final String label;
  final int distinctTargets;
  final String limitation;
}

class PreferenceSuggestionBatch {
  const PreferenceSuggestionBatch({
    required this.profileVersion,
    required this.evidenceLimitReached,
    required this.suggestions,
  });

  factory PreferenceSuggestionBatch.fromJson(Map<String, dynamic> json) =>
      PreferenceSuggestionBatch(
        profileVersion: json['profileVersion'] as int,
        evidenceLimitReached: json['evidenceLimitReached'] as bool,
        suggestions: (json['suggestions'] as List<dynamic>)
            .map(
              (item) =>
                  PreferenceSuggestion.fromJson(item as Map<String, dynamic>),
            )
            .toList(growable: false),
      );

  final int profileVersion;
  final bool evidenceLimitReached;
  final List<PreferenceSuggestion> suggestions;
}

enum PreferenceSuggestionAction { accept, dismiss }
