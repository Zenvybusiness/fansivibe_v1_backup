import 'package:flutter/foundation.dart';

import 'home_customer_context.dart';

/// Distinct interaction stages preserved across behavioural evidence projection.
///
/// Impressions never count as decisions; saves never count as confirmed
/// preferences or completed real-world actions; guidance requests never count
/// as achieved outcomes.
enum HomeBehaviouralStage {
  impression,
  click,
  save,
  unsave,
  selection,
  decision,
  preparation,
  action,
  outcome,
  unsupported,
}

/// Authorized purpose for behavioural evidence.
enum HomeEvidencePurpose {
  analyticsOnly,
  homePersonalization,
  preferenceSuggestion,
  continuity,
}

/// Owner-scoped behavioural evidence item projected from an authorized source.
@immutable
class HomeBehaviouralEvent {
  const HomeBehaviouralEvent({
    required this.ownerEpoch,
    required this.eventId,
    required this.eventType,
    required this.stage,
    required this.subjectId,
    required this.subjectDomain,
    required this.source,
    required this.occurredAt,
    required this.purpose,
    this.semanticActionId,
    this.subjectLabel,
    this.category,
    this.revision,
    this.consentEligible = false,
    this.valid = true,
    this.withdrawnOrDeleted = false,
    this.isFixtureOnly = false,
  });

  final int ownerEpoch;
  final String eventId;
  final String? semanticActionId;
  final String eventType;
  final HomeBehaviouralStage stage;
  final String subjectId;
  final HomeTaskDomain subjectDomain;
  final String? subjectLabel;
  final String? category;
  final String source;
  final int? revision;
  final DateTime occurredAt;
  final HomeEvidencePurpose purpose;
  final bool consentEligible;
  final bool valid;
  final bool withdrawnOrDeleted;
  final bool isFixtureOnly;

  /// Whether this event is eligible to contribute to soft emerging-interest
  /// ranking under [permission] and [cutoff].
  bool isQualifyingForInterest(
    HomeLearningPermission permission, {
    required bool allowFixtureEvaluation,
  }) {
    if (!valid || withdrawnOrDeleted || !consentEligible) return false;
    if (isFixtureOnly && !allowFixtureEvaluation) return false;
    if (purpose != HomeEvidencePurpose.homePersonalization &&
        purpose != HomeEvidencePurpose.preferenceSuggestion) {
      return false;
    }
    if (!permission.available || !permission.enabled) return false;
    if (permission.evidenceCutoffAt != null &&
        !occurredAt.isAfter(permission.evidenceCutoffAt!)) {
      return false;
    }
    return stage == HomeBehaviouralStage.click ||
        stage == HomeBehaviouralStage.save ||
        stage == HomeBehaviouralStage.selection ||
        stage == HomeBehaviouralStage.decision ||
        stage == HomeBehaviouralStage.preparation ||
        stage == HomeBehaviouralStage.action;
  }
}

/// Scoped dismissal of an inferred suggestion or topic (never a global dislike).
@immutable
class HomeBehaviouralDismissal {
  const HomeBehaviouralDismissal({
    required this.subjectId,
    required this.domain,
    required this.dismissedAt,
    this.scope = 'home_suggestion',
  });

  final String subjectId;
  final HomeTaskDomain domain;
  final DateTime dismissedAt;
  final String scope;
}

/// Bounded result from [HomeBehaviouralEvidencePort].
@immutable
class HomeBehaviouralEvidenceResult {
  const HomeBehaviouralEvidenceResult({
    required this.availability,
    required this.epoch,
    this.events = const [],
    this.dismissals = const [],
    this.checkedAt,
    this.isFixtureOnly = false,
    this.errorReason,
  });

  const HomeBehaviouralEvidenceResult.unavailable({
    required this.epoch,
    this.errorReason,
  }) : availability = HomeDependencyAvailability.unavailable,
       events = const [],
       dismissals = const [],
       checkedAt = null,
       isFixtureOnly = false;

  const HomeBehaviouralEvidenceResult.unauthorized({required this.epoch})
    : availability = HomeDependencyAvailability.unauthorized,
      events = const [],
      dismissals = const [],
      checkedAt = null,
      isFixtureOnly = false,
      errorReason = 'unauthorized';

  final HomeDependencyAvailability availability;
  final int epoch;
  final List<HomeBehaviouralEvent> events;
  final List<HomeBehaviouralDismissal> dismissals;
  final DateTime? checkedAt;
  final bool isFixtureOnly;
  final String? errorReason;
}

/// Port for reading owner-scoped behavioural evidence and recording scoped
/// suggestion dismissals without creating a parallel User Model.
abstract interface class HomeBehaviouralEvidencePort {
  Future<HomeBehaviouralEvidenceResult> readEvidence({
    required HomeCustomer customer,
    required HomeCustomerContext context,
  });

  Future<bool> dismissSuggestion({
    required HomeCustomer customer,
    required String suggestionId,
    required HomeTaskDomain domain,
  });
}
