/// Reads explicit limitations for the observations used by a result screen.
/// Legacy snapshots without quality metadata keep their existing presentation.
bool hasLimitedPhotoEvidence(
  Map<String, dynamic> result,
  Set<String> subjects,
) {
  final assessability = result['attributeAssessability'];
  final dispositions = result['observationDispositions'];
  return subjects.any((subject) {
    final assessment = assessability is Map ? assessability[subject] : null;
    final disposition = dispositions is Map ? dispositions[subject] : null;
    final status = assessment is Map ? assessment['status'] : null;
    return status == 'unassessable' || status == 'unknown' ||
        disposition == 'insufficient_evidence';
  });
}
