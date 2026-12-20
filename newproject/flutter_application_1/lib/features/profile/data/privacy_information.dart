import 'dart:convert';
import 'user_profile_models.dart';

class PrivacyInformationItem {
  const PrivacyInformationItem(this.name, this.value, this.details);
  final String name;
  final String value;
  final String details;
}

List<PrivacyInformationItem> privacyInformation(UserProfile profile) {
  final style = profile.styleProfile.toJson();
  final keys = <String>{
    'faceShape', 'skinTone', 'bodyType', 'styleType',
    ...style.keys.where((key) => key != 'sourceRunId'),
    ...profile.attributeEvidence.keys,
  };
  return [
    for (final key in keys)
      _appearanceItem(key, style[key], profile.attributeEvidence[key]),
    for (final goal in profile.structuredGoals)
      ..._recordItems('Goals', goal.toJson()),
    if (profile.learningControls case final learning?)
      PrivacyInformationItem('Behavioural learning', learning.enabled ? 'Enabled' : 'Disabled',
          'Source: account permission. Reset cutoff: ${learning.evidenceCutoffAt?.toIso8601String() ?? 'none recorded'}. '
          'Review or reset in Learning & personalization.'),
    for (final entry in profile.preferences.entries)
      if (!{'privacy_controls', 'behavioral_learning', 'settings'}.contains(entry.key))
        ..._recordItems(entry.key, entry.value),
  ];
}

Iterable<PrivacyInformationItem> _recordItems(String name, Object? value) sync* {
  if (value is List) {
    for (final record in value) {
      yield* _recordItems(name, record);
    }
    return;
  }
  final Map<dynamic, dynamic> map = value is Map ? value : const <dynamic, dynamic>{};
  final label = map['title'] ?? map['desiredOutcome'] ?? map['executionId'];
  final stamp = map['correctedAt'] ?? map['updatedAt'] ?? map['recordedAt'] ?? map['createdAt'];
  final status = map['withdrawnAt'] != null ? 'Withdrawn' : map['correctedAt'] != null ? 'Corrected' : map['status'] ?? 'Not recorded';
  final display = value == null ? 'Unknown' : jsonEncode(_publicRecord(value));
  yield PrivacyInformationItem(
    '${name.replaceAll('_', ' ')}${label is String ? ' · $label' : ''}', display,
    [
      'Source: ${map['source'] ?? 'unknown'}.',
      'Collection method: ${map['collectionMethod'] ?? 'unknown'}.',
      'Confirmation: ${map['confirmedByUser'] == true ? 'confirmed' : 'not recorded'}.',
      'Status: $status.',
      'Confidence: ${map['confidence'] ?? 'unknown'}.',
      'Last update or review: ${stamp ?? 'unknown'}.',
      'Freshness: ${status == 'outdated' ? 'outdated' : 'not established'}.',
      'Usage depends on record type and current permissions. Review in the owning screen.',
    ].join('\n'),
  );
  if (map['executions'] is List) {
    yield* _recordItems('Executions', map['executions']);
  }
  if (map['outcome'] is Map) {
    yield* _recordItems('Outcome', map['outcome']);
  }
}

Object? _publicRecord(Object? value) {
  if (value is Map) return {for (final entry in value.entries) if (!entry.key.toString().startsWith('_')) entry.key: _publicRecord(entry.value)};
  if (value is List) return value.map(_publicRecord).toList();
  return value;
}

PrivacyInformationItem _appearanceItem(String key, Object? value, UserAttributeProvenance? evidence) {
  final status = evidence?.hasExplicitConfirmation == true
      ? 'Customer-confirmed'
      : switch (evidence?.status) {
          'outdated' => 'Outdated',
          'removed' => 'Removed',
          'not_applicable' => 'Not applicable',
          'inferred' || 'estimated' => 'Inferred / unconfirmed',
          'unknown' || null => value == null ? 'Unknown' : 'Unconfirmed',
          final value => value,
        };
  final stamp = evidence?.confirmedAt ?? evidence?.acceptedAt ?? evidence?.observedAt;
  return PrivacyInformationItem(key, value?.toString() ?? 'Unknown', [
    'Status: $status.',
    'Source: ${evidence?.source ?? 'unknown'}.',
    'Collection method: ${evidence?.entryMethod ?? evidence?.measurementMethod ?? 'unknown'}.',
    'Customer confirmation: ${evidence?.hasExplicitConfirmation == true ? 'confirmed' : 'not recorded'}.',
    'Confidence: ${evidence?.confidence?.toString() ?? 'unknown'}.',
    'Last recorded update or review: ${stamp ?? 'unknown'}.',
    'Freshness: ${evidence?.isPotentiallyOutdated == true ? 'outdated' : 'not established'}.',
    if (evidence?.limitations.isNotEmpty == true) 'Limitations: ${evidence!.limitations.join('; ')}.',
    'May inform supported appearance recommendations when permitted. Review, correct or clear in Style DNA.',
  ].join('\n'));
}
