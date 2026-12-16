import 'package:flutter/material.dart';

import 'package:fansivibe/shared/components/fansivibe_card.dart';

/// Allowlisted scalar attribute keys permitted in owner-facing history (POL-01).
const Set<String> allowlistedHistoryAttributeKeys = {
  'faceShape',
  'skinTone',
  'bodyType',
  'hairType',
  'hairDensity',
  'styleType',
  'face_shape',
  'skin_tone',
  'body_type',
  'hair_type',
  'hair_density',
  'style_type',
};

/// Semantic classification distinguishing corrections from physical changes (POL-01).
enum AttributeHistoryClassification {
  initialAccepted,
  explicitDeclaration,
  confirmation,
  correction,
  physicalChange,
  unchangedReobservation,
}

/// Allowlisted, owner-facing scalar attribute history entry.
///
/// Excludes internal operation keys, ordinals, rejected observations, and raw
/// provider payloads.
class AttributeHistoryEntry {
  const AttributeHistoryEntry({
    required this.id,
    required this.attributeKey,
    required this.classification,
    required this.outcome,
    required this.acceptedValue,
    required this.recordedAt,
    this.previousValue,
  });

  final String id;
  final String attributeKey;
  final AttributeHistoryClassification classification;
  final String outcome;
  final String? previousValue;
  final String? acceptedValue;
  final DateTime recordedAt;

  bool get isVisible =>
      outcome == 'accepted' &&
      allowlistedHistoryAttributeKeys.contains(attributeKey) &&
      acceptedValue != null &&
      acceptedValue!.isNotEmpty;

  String get attributeLabel => switch (attributeKey) {
    'faceShape' || 'face_shape' => 'Face shape',
    'skinTone' || 'skin_tone' => 'Skin tone',
    'bodyType' || 'body_type' => 'Body type',
    'hairType' || 'hair_type' => 'Hair type',
    'hairDensity' || 'hair_density' => 'Hair density',
    'styleType' || 'style_type' => 'Style type',
    _ => attributeKey,
  };

  String get classificationLabel => switch (classification) {
    AttributeHistoryClassification.initialAccepted => 'Initial accepted value',
    AttributeHistoryClassification.explicitDeclaration => 'Explicit declaration',
    AttributeHistoryClassification.confirmation => 'Confirmed by you',
    AttributeHistoryClassification.correction => 'Correction of inaccurate value',
    AttributeHistoryClassification.physicalChange => 'Observed attribute change',
    AttributeHistoryClassification.unchangedReobservation =>
      'Re-observed unchanged',
  };
}

/// Dormant owner-facing attribute history presentation component (POL-01).
///
/// Not wired into production navigation while FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false
/// and EXT-04/05/09 remain gated (POL-06).
class AttributeHistorySection extends StatelessWidget {
  const AttributeHistorySection({
    super.key,
    required this.entries,
    this.onEraseAttributeHistory,
  });

  final List<AttributeHistoryEntry> entries;
  final ValueChanged<String>? onEraseAttributeHistory;

  @override
  Widget build(BuildContext context) {
    final visibleEntries = entries.where((e) => e.isVisible).toList();
    final textTheme = Theme.of(context).textTheme;

    return FansivibeCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Attribute History',
            style: textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 6),
          Text(
            'Accepted changes, confirmations, and corrections for your profile attributes.',
            style: textTheme.bodySmall,
          ),
          const SizedBox(height: 12),
          if (visibleEntries.isEmpty)
            Text(
              'No attribute history available.',
              style: textTheme.bodyMedium,
            )
          else
            ...visibleEntries.map(
              (entry) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Wrap(
                      spacing: 8,
                      runSpacing: 4,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Text(
                          entry.attributeLabel,
                          style: textTheme.labelLarge?.copyWith(
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        Text(
                          entry.classificationLabel,
                          style: textTheme.bodySmall,
                        ),
                      ],
                    ),
                    const SizedBox(height: 2),
                    Text(
                      entry.previousValue != null &&
                              entry.previousValue != entry.acceptedValue
                          ? '${entry.previousValue} -> ${entry.acceptedValue}'
                          : '${entry.acceptedValue}',
                      style: textTheme.bodyMedium,
                    ),
                    if (onEraseAttributeHistory != null)
                      Align(
                        alignment: Alignment.centerLeft,
                        child: TextButton(
                          onPressed: () =>
                              onEraseAttributeHistory!(entry.attributeKey),
                          child: const Text('Erase history'),
                        ),
                      ),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}
