import 'package:flutter/foundation.dart';

/// Read-only, non-medical grooming sensitivity and routine-effort preferences
/// derived from `settings['groomingAdvisor']` (or overridden locally for a
/// single session).
///
/// Shared across Beard Advisor and Hairstyle Advisor without creating circular
/// feature dependencies or duplicating sensitivity parsing.
@immutable
class GroomingSensitivityContext {
  const GroomingSensitivityContext({
    this.fragranceFree = false,
    this.alcoholFree = false,
    this.gentleOnly = false,
    this.lowMaintenance = false,
    this.isLocalOverride = false,
  });

  /// Whether the user prefers fragrance-free formulas (`settings.groomingAdvisor.sensitivities`).
  final bool fragranceFree;

  /// Whether the user prefers alcohol-free formulas (`settings.groomingAdvisor.sensitivities`).
  final bool alcoholFree;

  /// Whether the user prefers gentle-only formulas (`settings.groomingAdvisor.sensitivities`).
  final bool gentleOnly;

  /// Whether the user prefers a low-maintenance routine (`settings.groomingAdvisor.sensitivities`
  /// or `settings.groomingAdvisor.availableTime == 'quick'`).
  final bool lowMaintenance;

  /// Whether this context was explicitly overridden locally for the current session.
  final bool isLocalOverride;

  bool get hasAny =>
      fragranceFree || alcoholFree || gentleOnly || lowMaintenance;

  String get sourceLabel => isLocalOverride ? 'local override' : 'from profile';

  List<String> get activeLabels => [
    if (fragranceFree) 'Fragrance-free',
    if (alcoholFree) 'Alcohol-free',
    if (gentleOnly) 'Gentle formulas only',
    if (lowMaintenance) 'Low-maintenance routine',
  ];

  GroomingSensitivityContext copyWith({
    bool? fragranceFree,
    bool? alcoholFree,
    bool? gentleOnly,
    bool? lowMaintenance,
    bool? isLocalOverride,
  }) {
    return GroomingSensitivityContext(
      fragranceFree: fragranceFree ?? this.fragranceFree,
      alcoholFree: alcoholFree ?? this.alcoholFree,
      gentleOnly: gentleOnly ?? this.gentleOnly,
      lowMaintenance: lowMaintenance ?? this.lowMaintenance,
      isLocalOverride: isLocalOverride ?? this.isLocalOverride,
    );
  }

  /// Parses `settings['groomingAdvisor']` into a [GroomingSensitivityContext].
  ///
  /// Returns `null` when no relevant sensitivity or low-maintenance preferences
  /// are recorded.
  static GroomingSensitivityContext? fromProfileSettings(
    Map<String, dynamic> settings,
  ) {
    final grooming = settings['groomingAdvisor'];
    if (grooming is! Map) return null;

    var fragranceFree = grooming['fragranceFree'] == true;
    var alcoholFree = grooming['alcoholFree'] == true;
    var gentleOnly = grooming['gentleOnly'] == true;
    var lowMaintenance =
        grooming['lowMaintenance'] == true ||
        _normalizeCode(grooming['availableTime']) == 'quick';

    final rawSensitivities = grooming['sensitivities'];
    if (rawSensitivities is List) {
      for (final raw in rawSensitivities.whereType<String>()) {
        switch (_normalizeCode(raw)) {
          case 'fragrance_free':
            fragranceFree = true;
          case 'alcohol_free':
            alcoholFree = true;
          case 'gentle_only':
            gentleOnly = true;
          case 'low_maintenance':
            lowMaintenance = true;
        }
      }
    }

    final ctx = GroomingSensitivityContext(
      fragranceFree: fragranceFree,
      alcoholFree: alcoholFree,
      gentleOnly: gentleOnly,
      lowMaintenance: lowMaintenance,
    );
    return ctx.hasAny ? ctx : null;
  }

  static String? _normalizeCode(Object? raw) {
    if (raw is! String) return null;
    final trimmed = raw.trim();
    if (trimmed.isEmpty) return null;
    final snake = trimmed
        .replaceAllMapped(
          RegExp(r'([a-z0-9])([A-Z])'),
          (m) => '${m[1]}_${m[2]}',
        )
        .replaceAll('-', '_')
        .replaceAll(' ', '_')
        .toLowerCase();
    return snake;
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is GroomingSensitivityContext &&
        other.fragranceFree == fragranceFree &&
        other.alcoholFree == alcoholFree &&
        other.gentleOnly == gentleOnly &&
        other.lowMaintenance == lowMaintenance &&
        other.isLocalOverride == isLocalOverride;
  }

  @override
  int get hashCode => Object.hash(
    fragranceFree,
    alcoholFree,
    gentleOnly,
    lowMaintenance,
    isLocalOverride,
  );
}
