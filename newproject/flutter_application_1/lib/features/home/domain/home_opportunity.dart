import 'package:flutter/foundation.dart';

import 'home_customer_context.dart';
import 'home_information_authority.dart';
import 'home_interest_resolver.dart';
import 'home_knowledge.dart';

/// Candidate fashion opportunity evaluated for bounded Home presentation.
@immutable
class HomeOpportunityCandidate {
  const HomeOpportunityCandidate({
    required this.id,
    required this.title,
    required this.description,
    required this.destination,
    required this.domain,
    required this.claimScope,
    this.category,
    this.materials = const [],
    this.brand,
    this.price,
    this.currency,
    this.isAvailable,
    this.knowledgeRecord,
    this.occasionTag,
    this.goalTag,
    this.styleTag,
    this.requiredMutableFacts = const [],
    this.requiresWardrobeItems = false,
    this.requiresStrictConstraintVerification = false,
    this.evaluatorAuthorized = false,
    this.isDormantEvaluator = false,
    this.referenceId,
    this.imageAsset,
    this.imageVerified = true,
    this.ctaLabel = 'Explore',
    this.source = 'home_curated',
    this.observedAt,
  });

  final String id;
  final String title;
  final String description;
  final HomeDestination destination;
  final HomeTaskDomain domain;
  final HomeKnowledgeClaimScope claimScope;
  final String? category;
  final List<String> materials;
  final String? brand;
  final num? price;
  final String? currency;
  final bool? isAvailable;
  final HomeKnowledgeRecord? knowledgeRecord;
  final String? occasionTag;
  final String? goalTag;
  final String? styleTag;
  final List<String> requiredMutableFacts;
  final bool requiresWardrobeItems;
  final bool requiresStrictConstraintVerification;
  final bool evaluatorAuthorized;
  final bool isDormantEvaluator;
  final String? referenceId;
  final String? imageAsset;
  final bool imageVerified;
  final String ctaLabel;
  final String source;
  final DateTime? observedAt;
}

/// Eligibility and deterministic priority decision for a [HomeOpportunityCandidate].
@immutable
class HomeOpportunityDecision {
  const HomeOpportunityDecision({
    required this.candidate,
    required this.eligible,
    required this.priorityTier,
    required this.reasonLabel,
    required this.reasonSource,
    required this.reasonScope,
    this.rejectionReasons = const [],
    this.limitations = const [],
    this.qualifiedKnowledge,
    this.affinityScore = 0.0,
  });

  final HomeOpportunityCandidate candidate;
  final bool eligible;
  final int priorityTier;
  final String reasonLabel;
  final String reasonSource;
  final String reasonScope;
  final List<String> rejectionReasons;
  final List<String> limitations;
  final HomeQualifiedKnowledge? qualifiedKnowledge;
  final double affinityScore;
}

/// Evaluates candidate admission, hard constraints, evidence/facts, applicability,
/// and deterministic priority tiers in the strict Package C order.
class HomeOpportunityResolver {
  const HomeOpportunityResolver({
    this.authority = const HomeAuthorityResolver(),
    this.qualifier = const HomeKnowledgeQualifier(),
  });

  final HomeAuthorityResolver authority;
  final HomeKnowledgeQualifier qualifier;

  /// Evaluates and ranks [candidates] for [context], returning eligible
  /// deduplicated, domain-diverse decisions in deterministic priority order.
  List<HomeOpportunityDecision> evaluateAndRank({
    required HomeCustomerContext context,
    required List<HomeOpportunityCandidate> candidates,
    required bool hasWardrobeItems,
    List<HomeEmergingInterest> emergingInterests = const [],
    Set<String> dismissedOpportunityIds = const {},
    int maxResults = 5,
  }) {
    final evaluated = <HomeOpportunityDecision>[];
    for (final candidate in candidates) {
      evaluated.add(
        evaluateCandidate(
          context: context,
          candidate: candidate,
          hasWardrobeItems: hasWardrobeItems,
          emergingInterests: emergingInterests,
          dismissedOpportunityIds: dismissedOpportunityIds,
        ),
      );
    }

    final eligible = evaluated.where((d) => d.eligible).toList()
      ..sort((a, b) {
        final tierCmp = a.priorityTier.compareTo(b.priorityTier);
        if (tierCmp != 0) return tierCmp;
        final affCmp = b.affinityScore.compareTo(a.affinityScore);
        if (affCmp != 0) return affCmp;
        return a.candidate.id.compareTo(b.candidate.id);
      });

    final seenKeys = <String>{};
    final deduped = <HomeOpportunityDecision>[];
    for (final decision in eligible) {
      final dedupeKey =
          '${decision.candidate.destination.name}:${decision.candidate.referenceId ?? decision.candidate.id}';
      if (seenKeys.add(dedupeKey)) {
        deduped.add(decision);
      }
    }

    if (deduped.length <= maxResults) {
      return List.unmodifiable(deduped);
    }

    // Preserve domain diversity: reserve up to 1 slot for a distinct eligible
    // domain if the top slice would otherwise be single-domain.
    final bounded = <HomeOpportunityDecision>[];
    final usedDomains = <HomeTaskDomain>{};
    final deferred = <HomeOpportunityDecision>[];

    for (final decision in deduped) {
      if (bounded.length >= maxResults) break;
      final domain = decision.candidate.domain;
      if (usedDomains.add(domain) || bounded.length < maxResults - 1) {
        bounded.add(decision);
      } else {
        deferred.add(decision);
      }
    }
    if (bounded.length < maxResults) {
      for (final decision in deferred) {
        if (bounded.length >= maxResults) break;
        if (!bounded.contains(decision)) {
          bounded.add(decision);
        }
      }
    }
    return List.unmodifiable(bounded);
  }

  /// Evaluates a single [candidate] following the Package C/D order:
  /// 1. Customer task & owner scope
  /// 2. Scoped dismissal & candidate identity
  /// 3. Content & knowledge publication authority
  /// 4. Applicable hard constraints (via [HomeAuthorityResolver.evaluateEligibility])
  /// 5. Required facts, mutable appearance freshness & evaluator authorization
  /// 6. Available customer context, emerging interest & applicability
  /// 7. Deterministic priority tier
  HomeOpportunityDecision evaluateCandidate({
    required HomeCustomerContext context,
    required HomeOpportunityCandidate candidate,
    required bool hasWardrobeItems,
    List<HomeEmergingInterest> emergingInterests = const [],
    Set<String> dismissedOpportunityIds = const {},
  }) {
    final rejections = <String>[];
    final limitations = <String>[];
    HomeQualifiedKnowledge? qualifiedKnowledge;

    if (dismissedOpportunityIds.contains(candidate.id) ||
        (candidate.referenceId != null &&
            dismissedOpportunityIds.contains(candidate.referenceId))) {
      rejections.add('scoped_dismissal');
    }

    // Step 3: Verify content and knowledge publication authority.
    if (candidate.knowledgeRecord case final record?) {
      qualifiedKnowledge = qualifier.qualify(record, context);
      if (candidate.claimScope == HomeKnowledgeClaimScope.generalEducation) {
        if (!qualifiedKnowledge.canDisplayGeneralEducation) {
          rejections.addAll(qualifiedKnowledge.withheldReasons);
        }
      } else if (!qualifiedKnowledge.canDisplayCustomerClaim) {
        rejections.addAll(qualifiedKnowledge.withheldReasons);
      }
      limitations.addAll(record.limitations);
    }

    if (candidate.imageAsset != null &&
        candidate.imageAsset!.trim().isNotEmpty &&
        !candidate.imageVerified) {
      rejections.add('unverified_media_association');
    }

    // Step 4: Evaluate applicable hard constraints via H05.2-R resolver.
    final materialsToCheck = candidate.materials.isEmpty
        ? <String?>[null]
        : candidate.materials;
    for (final mat in materialsToCheck) {
      final elig = authority.evaluateEligibility(
        context,
        category: candidate.category,
        material: mat,
        brand: candidate.brand,
        price: candidate.price,
        currency: candidate.currency,
      );
      if (!elig.eligible) {
        for (final reason in elig.blockedReasons) {
          if (!rejections.contains(reason)) rejections.add(reason);
        }
        if (elig.requiresCurrencyConfirmation &&
            !rejections.contains('requires_currency_confirmation')) {
          rejections.add('requires_currency_confirmation');
        }
      }
    }

    // Strict-constraint unknown-attribute guard: never infer compliance from
    // missing attributes when strict verification is required.
    final hard = context.hardConstraints;
    if (candidate.requiresStrictConstraintVerification) {
      if (hard.avoidCategories.isNotEmpty &&
          (candidate.category == null || candidate.category!.trim().isEmpty)) {
        rejections.add('unknown_strict_category_constraint');
      }
      if (hard.avoidMaterials.isNotEmpty && candidate.materials.isEmpty) {
        rejections.add('unknown_strict_material_constraint');
      }
      if (hard.avoidBrands.isNotEmpty &&
          (candidate.brand == null || candidate.brand!.trim().isEmpty)) {
        rejections.add('unknown_strict_brand_constraint');
      }
      if (hard.budget.hasAnyBound &&
          (candidate.price == null ||
              candidate.currency == null ||
              candidate.currency!.trim().isEmpty)) {
        rejections.add('unknown_strict_budget_constraint');
      }
    }

    // Step 5: Verify required facts, mutable observations, and evaluator auth.
    if (candidate.claimScope.requiresAuthorizedEvaluator) {
      if (candidate.isDormantEvaluator || !candidate.evaluatorAuthorized) {
        rejections.add('evaluator_unavailable_or_dormant');
      }
    }

    for (final factKey in candidate.requiredMutableFacts) {
      final fact = context.confirmedFacts[factKey];
      if (fact == null || !fact.isUsableForPersonalization) {
        rejections.add('insufficient_or_stale_appearance_fact:$factKey');
      }
    }

    if (candidate.requiresWardrobeItems &&
        (!context.customer.authenticated || !hasWardrobeItems)) {
      rejections.add('wardrobe_resources_unavailable');
    }

    // Step 6 & 7: Context applicability and deterministic priority tier.
    final intention = context.currentIntention?.trim().toLowerCase();
    final matchesIntention =
        intention != null &&
        intention.isNotEmpty &&
        _matchesIntention(intention, candidate);

    final matchesOccasion = _matchesOccasion(context, candidate);
    final matchesGoal = _matchesGoal(context, candidate);
    final matchesJourney =
        context.hasUnfinishedJourney &&
        candidate.destination == HomeDestination.progress;
    final matchesPreference =
        context.styleType.isUsableForPersonalization &&
        candidate.styleTag != null &&
        candidate.styleTag!.trim().toLowerCase() ==
            context.styleType.value!.trim().toLowerCase();

    HomeEmergingInterest? matchedInterest;
    if (context.learningPermission.available &&
        context.learningPermission.enabled) {
      for (final interest in emergingInterests) {
        final sameSubject =
            candidate.referenceId != null &&
            candidate.referenceId!.trim().toLowerCase() ==
                interest.subjectId.trim().toLowerCase();
        final sameDomain = interest.domain == candidate.domain;
        if (sameSubject || sameDomain) {
          if (matchedInterest == null ||
              (sameSubject &&
                  candidate.referenceId?.toLowerCase() !=
                      matchedInterest.subjectId.toLowerCase()) ||
              interest.affinityWeight > matchedInterest.affinityWeight) {
            matchedInterest = interest;
          }
        }
      }
    }

    final int tier;
    final String reasonLabel;
    final String reasonSource;
    final String reasonScope;
    double affinity = 0.0;

    if (matchesIntention) {
      tier = 1;
      reasonLabel = 'Matches your current intention.';
      reasonSource = 'explicit_intention';
      reasonScope = 'task_local';
    } else if (matchesOccasion) {
      tier = 2;
      final occTitle =
          context.upcomingOccasions.isNotEmpty
              ? context.upcomingOccasions.first.title
              : context.taskLocalOccasion!;
      reasonLabel = 'Prepared for your upcoming $occTitle.';
      reasonSource =
          context.upcomingOccasions.isNotEmpty
              ? 'events_repository'
              : 'task_local_occasion';
      reasonScope =
          context.upcomingOccasions.isNotEmpty ? 'owner_events' : 'task_local';
    } else if (matchesGoal) {
      tier = 3;
      reasonLabel = 'Aligned with your active ${candidate.domain.label.toLowerCase()} goal.';
      reasonSource = 'structured_goals';
      reasonScope = 'owner_goals';
    } else if (matchesJourney) {
      tier = 4;
      reasonLabel = 'Based on your recorded style journey.';
      reasonSource = 'style_journey';
      reasonScope = 'owner_journey';
    } else if (matchesPreference) {
      tier = 5;
      reasonLabel =
          'Matches your confirmed ${context.styleType.value} preference.';
      reasonSource = context.styleType.source ?? 'user_preference';
      reasonScope = 'confirmed_preference';
    } else if (matchedInterest != null) {
      tier = 6;
      reasonLabel = matchedInterest.reasonLabel;
      reasonSource = matchedInterest.source;
      reasonScope = 'emerging_interest';
      affinity = matchedInterest.affinityWeight;
    } else {
      tier = 7;
      reasonLabel = candidate.claimScope == HomeKnowledgeClaimScope.generalEducation
          ? 'General fashion knowledge.'
          : 'General editorial inspiration.';
      reasonSource = candidate.source;
      reasonScope = 'public_editorial';
    }

    return HomeOpportunityDecision(
      candidate: candidate,
      eligible: rejections.isEmpty,
      priorityTier: tier,
      reasonLabel: reasonLabel,
      reasonSource: reasonSource,
      reasonScope: reasonScope,
      rejectionReasons: List.unmodifiable(rejections),
      limitations: List.unmodifiable(limitations),
      qualifiedKnowledge: qualifiedKnowledge,
      affinityScore: affinity,
    );
  }

  bool _matchesIntention(
    String intention,
    HomeOpportunityCandidate candidate,
  ) {
    final domainWord = candidate.domain.label.toLowerCase();
    if (intention.contains(domainWord)) return true;
    if (candidate.occasionTag != null &&
        intention.contains(candidate.occasionTag!.toLowerCase())) {
      return true;
    }
    if (candidate.category != null &&
        intention.contains(candidate.category!.toLowerCase())) {
      return true;
    }
    if (candidate.domain == HomeTaskDomain.hair &&
        (intention.contains('hair') || intention.contains('cut'))) {
      return true;
    }
    if ((candidate.domain == HomeTaskDomain.beard ||
            candidate.domain == HomeTaskDomain.grooming) &&
        (intention.contains('beard') || intention.contains('groom'))) {
      return true;
    }
    if (candidate.domain == HomeTaskDomain.occasionPreparation &&
        (intention.contains('event') ||
            intention.contains('interview') ||
            intention.contains('wedding'))) {
      return true;
    }
    if ((candidate.domain == HomeTaskDomain.outfitCreation ||
            candidate.domain == HomeTaskDomain.clothing) &&
        (intention.contains('outfit') || intention.contains('wear'))) {
      return true;
    }
    return false;
  }

  bool _matchesOccasion(
    HomeCustomerContext context,
    HomeOpportunityCandidate candidate,
  ) {
    if (candidate.occasionTag == null) return false;
    final tag = candidate.occasionTag!.trim().toLowerCase();
    if (tag.isEmpty) return false;
    if (context.taskLocalOccasion != null &&
        context.taskLocalOccasion!.toLowerCase().contains(tag)) {
      return true;
    }
    for (final occ in context.upcomingOccasions) {
      if (occ.title.toLowerCase().contains(tag) ||
          occ.eventType.toLowerCase().contains(tag)) {
        return true;
      }
    }
    return false;
  }

  bool _matchesGoal(
    HomeCustomerContext context,
    HomeOpportunityCandidate candidate,
  ) {
    if (context.activeGoals.isEmpty) return false;
    final goal = context.activeGoals.first;
    if (candidate.goalTag != null &&
        goal.outcome.toLowerCase().contains(candidate.goalTag!.toLowerCase())) {
      return true;
    }
    return goal.category.toLowerCase().contains(
      candidate.domain.label.toLowerCase().split(' ').first,
    );
  }
}
