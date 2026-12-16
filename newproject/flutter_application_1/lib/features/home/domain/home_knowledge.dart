import 'package:flutter/foundation.dart';

import 'home_customer_context.dart';

/// Publication lifecycle state of a fashion knowledge record.
enum HomeKnowledgePublicationState {
  published,
  reviewed,
  draft,
  deprecated,
  withdrawn,
  superseded,
  unknown,
}

/// Concept-mapping precision between a customer/catalog term and a canonical FFO concept.
enum HomeConceptMappingKind { exact, equivalent, approximate, unresolved }

/// Standing of supporting evidence for a knowledge claim.
enum HomeKnowledgeEvidenceStanding {
  supported,
  missingEvidence,
  conflicting,
  withdrawnOrSuperseded,
  approximateOnly,
  unapproved,
  unknownApplicability,
}

/// Evidence-separated claim scope (Package E).
enum HomeKnowledgeClaimScope {
  generalEducation('General editorial & fashion education'),
  preferenceRelevance('Preference-related exploration'),
  contextualAssistance('Contextual preparation'),
  personalCompatibility('Personal compatibility'),
  practicalFeasibility('Practical feasibility'),
  detailedRecommendation('Detailed professional recommendation');

  const HomeKnowledgeClaimScope(this.label);
  final String label;

  bool get requiresAuthorizedEvaluator =>
      this == personalCompatibility ||
      this == practicalFeasibility ||
      this == detailedRecommendation;
}

/// Qualification outcome for a single knowledge record.
enum HomeKnowledgeDisposition {
  eligibleCustomerClaim,
  eligibleGeneralEducation,
  retrievalOnly,
  ineligibleDraftOrUnapproved,
  ineligibleFixtureOnly,
  ineligibleMissingFacts,
  ineligibleUnknownApplicability,
  ineligibleConflicting,
  ineligibleWithdrawn,
  ineligibleMedia,
  unavailable,
}

/// Immutable fashion-knowledge record adapted from an authorized API/repository.
///
/// Home never loads or interprets the full backend FFO corpus directly.
@immutable
class HomeKnowledgeRecord {
  const HomeKnowledgeRecord({
    required this.conceptId,
    required this.conceptKind,
    required this.domain,
    required this.title,
    required this.summary,
    required this.publicationState,
    required this.mappingKind,
    required this.source,
    required this.claimScope,
    this.revision,
    this.evidenceRefs = const [],
    this.evidenceStanding = HomeKnowledgeEvidenceStanding.missingEvidence,
    this.applicabilityConditions = const [],
    this.requiredFacts = const [],
    this.limitations = const [],
    this.mediaAsset,
    this.mediaVerified = true,
    this.isFixtureOnly = false,
    this.isAuthorizedPublicCatalog = false,
  });

  final String conceptId;
  final String conceptKind;
  final HomeTaskDomain domain;
  final String title;
  final String summary;
  final HomeKnowledgePublicationState publicationState;
  final HomeConceptMappingKind mappingKind;
  final String source;
  final String? revision;
  final HomeKnowledgeClaimScope claimScope;
  final List<String> evidenceRefs;
  final HomeKnowledgeEvidenceStanding evidenceStanding;
  final List<String> applicabilityConditions;
  final List<String> requiredFacts;
  final List<String> limitations;
  final String? mediaAsset;
  final bool mediaVerified;
  final bool isFixtureOnly;
  final bool isAuthorizedPublicCatalog;
}

/// Result of qualifying a [HomeKnowledgeRecord] against customer context.
@immutable
class HomeQualifiedKnowledge {
  const HomeQualifiedKnowledge({
    required this.record,
    required this.disposition,
    required this.canDisplayCustomerClaim,
    required this.canDisplayGeneralEducation,
    required this.canDisplayMedia,
    this.withheldReasons = const [],
    this.missingFacts = const [],
  });

  final HomeKnowledgeRecord record;
  final HomeKnowledgeDisposition disposition;
  final bool canDisplayCustomerClaim;
  final bool canDisplayGeneralEducation;
  final bool canDisplayMedia;
  final List<String> withheldReasons;
  final List<String> missingFacts;
}

/// Bounded response from [HomeKnowledgePort].
@immutable
class HomeKnowledgeQueryResult {
  const HomeKnowledgeQueryResult({
    required this.availability,
    required this.epoch,
    this.records = const [],
    this.checkedAt,
    this.knowledgeVersion,
    this.errorReason,
  });

  const HomeKnowledgeQueryResult.unavailable({
    required this.epoch,
    this.errorReason,
  }) : availability = HomeDependencyAvailability.unavailable,
       records = const [],
       checkedAt = null,
       knowledgeVersion = null;

  final HomeDependencyAvailability availability;
  final int epoch;
  final List<HomeKnowledgeRecord> records;
  final DateTime? checkedAt;
  final String? knowledgeVersion;
  final String? errorReason;
}

/// Public port for qualified Home fashion-knowledge retrieval.
abstract interface class HomeKnowledgePort {
  Future<HomeKnowledgeQueryResult> fetchQualifiedKnowledge({
    required HomeCustomer customer,
    required HomeCustomerContext context,
  });
}

/// Evaluates publication authority, mapping precision, evidence standing,
/// applicability, and media integrity for [HomeKnowledgeRecord] items.
class HomeKnowledgeQualifier {
  const HomeKnowledgeQualifier();

  HomeQualifiedKnowledge qualify(
    HomeKnowledgeRecord record,
    HomeCustomerContext context,
  ) {
    final withheld = <String>[];
    final missingFacts = <String>[];

    if (record.isFixtureOnly) {
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleFixtureOnly,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation: false,
        canDisplayMedia: false,
        withheldReasons: const ['fixture_only_not_customer_eligible'],
      );
    }

    if (record.publicationState == HomeKnowledgePublicationState.withdrawn ||
        record.publicationState == HomeKnowledgePublicationState.superseded ||
        record.publicationState == HomeKnowledgePublicationState.deprecated ||
        record.evidenceStanding ==
            HomeKnowledgeEvidenceStanding.withdrawnOrSuperseded) {
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleWithdrawn,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation: false,
        canDisplayMedia: false,
        withheldReasons: const ['withdrawn_or_superseded_knowledge'],
      );
    }

    if (record.publicationState != HomeKnowledgePublicationState.published) {
      if (record.publicationState == HomeKnowledgePublicationState.unknown &&
          record.isAuthorizedPublicCatalog &&
          record.claimScope == HomeKnowledgeClaimScope.generalEducation &&
          record.conceptId.trim().isNotEmpty &&
          record.evidenceStanding != HomeKnowledgeEvidenceStanding.conflicting &&
          record.evidenceStanding != HomeKnowledgeEvidenceStanding.unapproved) {
        final hasMedia =
            record.mediaAsset != null && record.mediaAsset!.trim().isNotEmpty;
        return HomeQualifiedKnowledge(
          record: record,
          disposition: HomeKnowledgeDisposition.eligibleGeneralEducation,
          canDisplayCustomerClaim: false,
          canDisplayGeneralEducation: true,
          canDisplayMedia: hasMedia && record.mediaVerified,
          withheldReasons: const ['ffo_metadata_unknown_catalog_only'],
        );
      }
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleDraftOrUnapproved,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation: false,
        canDisplayMedia: false,
        withheldReasons: ['publication_state_${record.publicationState.name}'],
      );
    }

    if (record.evidenceStanding == HomeKnowledgeEvidenceStanding.conflicting) {
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleConflicting,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation: false,
        canDisplayMedia: false,
        withheldReasons: const ['conflicting_evidence'],
      );
    }

    if (record.conceptId.trim().isEmpty ||
        record.mappingKind == HomeConceptMappingKind.unresolved) {
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.retrievalOnly,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation: false,
        canDisplayMedia: false,
        withheldReasons: const ['unresolved_concept_identity'],
      );
    }

    // Media association check: invalid/unverified media must not be rendered.
    final hasMedia =
        record.mediaAsset != null && record.mediaAsset!.trim().isNotEmpty;
    final canDisplayMedia = hasMedia && record.mediaVerified;
    if (hasMedia && !record.mediaVerified) {
      withheld.add('unverified_media_association');
    }

    // Approximate mappings may support retrieval or general education, never exact claims.
    if (record.mappingKind == HomeConceptMappingKind.approximate ||
        record.evidenceStanding ==
            HomeKnowledgeEvidenceStanding.approximateOnly) {
      withheld.add('approximate_mapping_only');
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.retrievalOnly,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation:
            record.claimScope == HomeKnowledgeClaimScope.generalEducation,
        canDisplayMedia: canDisplayMedia,
        withheldReasons: List.unmodifiable(withheld),
      );
    }

    // A citation reference alone does not prove support if standing is not supported.
    if (record.evidenceStanding != HomeKnowledgeEvidenceStanding.supported ||
        record.evidenceRefs.isEmpty) {
      withheld.add('missing_supported_evidence');
      if (record.claimScope == HomeKnowledgeClaimScope.generalEducation &&
          record.evidenceStanding !=
              HomeKnowledgeEvidenceStanding.unapproved) {
        return HomeQualifiedKnowledge(
          record: record,
          disposition: HomeKnowledgeDisposition.eligibleGeneralEducation,
          canDisplayCustomerClaim: false,
          canDisplayGeneralEducation: true,
          canDisplayMedia: canDisplayMedia,
          withheldReasons: List.unmodifiable(withheld),
        );
      }
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleMissingFacts,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation: false,
        canDisplayMedia: false,
        withheldReasons: List.unmodifiable(withheld),
      );
    }

    // Check required facts against usable customer context.
    for (final factKey in record.requiredFacts) {
      final fact = context.confirmedFacts[factKey];
      final styleMatch =
          factKey == 'styleType' && context.styleType.isUsableForPersonalization;
      final maintMatch =
          factKey == 'maintenancePreference' &&
          context.maintenancePreference.isUsableForPersonalization;
      final occasionMatch =
          factKey == 'occasion' &&
          (context.upcomingOccasions.isNotEmpty ||
              context.taskLocalOccasion != null);
      if (styleMatch || maintMatch || occasionMatch) {
        continue;
      }
      if (fact == null || !fact.isUsableForPersonalization) {
        missingFacts.add(factKey);
      }
    }

    if (record.evidenceStanding ==
        HomeKnowledgeEvidenceStanding.unknownApplicability) {
      withheld.add('unknown_applicability');
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleUnknownApplicability,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation:
            record.claimScope == HomeKnowledgeClaimScope.generalEducation,
        canDisplayMedia: canDisplayMedia,
        withheldReasons: List.unmodifiable(withheld),
        missingFacts: List.unmodifiable(missingFacts),
      );
    }

    if (missingFacts.isNotEmpty) {
      withheld.add('missing_required_facts');
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleMissingFacts,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation:
            record.claimScope == HomeKnowledgeClaimScope.generalEducation,
        canDisplayMedia: canDisplayMedia,
        withheldReasons: List.unmodifiable(withheld),
        missingFacts: List.unmodifiable(missingFacts),
      );
    }

    if (hasMedia && !record.mediaVerified) {
      return HomeQualifiedKnowledge(
        record: record,
        disposition: HomeKnowledgeDisposition.ineligibleMedia,
        canDisplayCustomerClaim: false,
        canDisplayGeneralEducation: false,
        canDisplayMedia: false,
        withheldReasons: List.unmodifiable(withheld),
      );
    }

    return HomeQualifiedKnowledge(
      record: record,
      disposition: record.claimScope == HomeKnowledgeClaimScope.generalEducation
          ? HomeKnowledgeDisposition.eligibleGeneralEducation
          : HomeKnowledgeDisposition.eligibleCustomerClaim,
      canDisplayCustomerClaim:
          record.claimScope != HomeKnowledgeClaimScope.generalEducation,
      canDisplayGeneralEducation: true,
      canDisplayMedia: canDisplayMedia,
      withheldReasons: List.unmodifiable(withheld),
    );
  }
}
