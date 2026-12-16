/// Explicit in-memory action, never reconstructed from a URL or draft.
enum StylistTask { ask, hair, outfit, wardrobe }

/// Structured intelligence outcome returned from Stylist for a Home request.
class StylistOutcome {
  const StylistOutcome({
    required this.intent,
    required this.epoch,
    this.hasClarifications = false,
    this.hasCards = false,
    this.occasion,
    this.primaryCardTitle,
    this.primaryCardSubtitle,
    this.primaryCardReferenceId,
    this.outfitStatus,
    this.sequence,
  });

  final String intent;
  final int epoch;
  final bool hasClarifications;
  final bool hasCards;
  final String? occasion;
  final String? primaryCardTitle;
  final String? primaryCardSubtitle;
  final String? primaryCardReferenceId;
  final String? outfitStatus;
  final int? sequence;
}

class StylistRequest {
  StylistRequest(
    this.task,
    this.text,
    this.epoch, {
    this.occasion,
    this.onOutcome,
    this.sequence,
  });
  final StylistTask task;
  final String text;
  final int epoch;
  final String? occasion;
  final void Function(StylistOutcome outcome)? onOutcome;
  final int? sequence;
  bool _claimed = false;

  bool claim(int currentEpoch) {
    if (_claimed || epoch != currentEpoch || text.trim().isEmpty) return false;
    _claimed = true;
    return true;
  }
}
