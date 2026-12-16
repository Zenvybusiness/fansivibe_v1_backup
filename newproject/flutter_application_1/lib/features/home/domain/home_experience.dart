import 'package:flutter/foundation.dart';
import '../../../shared/stylist_request.dart';
export '../../../shared/stylist_request.dart';

import 'home_contextual_question.dart';
import 'home_customer_context.dart';
import 'home_decision_intelligence.dart';
import 'home_interest_resolver.dart';
import 'home_knowledge.dart';
import 'home_opportunity.dart';
import 'home_task_sufficiency.dart';

export 'home_behavioural_evidence.dart';
export 'home_contextual_question.dart';
export 'home_customer_context.dart';
export 'home_decision_intelligence.dart';
export 'home_information_authority.dart';
export 'home_interest_resolver.dart';
export 'home_knowledge.dart';
export 'home_opportunity.dart';
export 'home_style_progress.dart';
export 'home_task_sufficiency.dart';

@immutable
class HomeAction {
  const HomeAction(
    this.destination, {
    this.enabled = true,
    this.intention,
    this.emphasized = false,
    this.handoff,
    this.request,
    this.event,
    this.epoch,
    this.occasion,
  });

  final HomeOccasionSummary? event;
  final int? epoch;
  final String? occasion;
  final HomeDestination destination;
  final bool enabled;
  final String? intention;
  final bool emphasized;
  final HomeStylistHandoff? handoff;
  final StylistRequest? request;
}

@immutable
class HomeSummary {
  const HomeSummary.loading() : this._(HomeAvailability.loading);
  const HomeSummary.unavailable({bool retryable = false})
    : this._(HomeAvailability.unavailable, retryable: retryable);
  const HomeSummary.empty(DateTime checkedAt)
    : this._(HomeAvailability.empty, checkedAt: checkedAt, count: 0);
  const HomeSummary.ready(DateTime checkedAt, {int? count})
    : this._(HomeAvailability.ready, checkedAt: checkedAt, count: count);

  const HomeSummary._(
    this.availability, {
    this.checkedAt,
    this.count,
    this.retryable = false,
  });

  final HomeAvailability availability;
  final DateTime? checkedAt;
  final int? count;
  final bool retryable;
}

@immutable
class HomeEvidenceReason {
  const HomeEvidenceReason({
    required this.label,
    required this.source,
    required this.observedAt,
    this.scope,
  });

  final String label;
  final String source;
  final DateTime observedAt;
  final String? scope;
}

@immutable
class HomeHero {
  const HomeHero({
    required this.label,
    required this.title,
    required this.description,
    required this.imageAsset,
    required this.action,
    this.ctaLabel = 'Explore the edit',
    this.reason,
    this.claimScope = HomeKnowledgeClaimScope.generalEducation,
    this.referenceId,
    this.limitations = const [],
  });

  final String label;
  final String title;
  final String description;
  final String imageAsset;
  final HomeAction action;
  final String ctaLabel;
  final HomeEvidenceReason? reason;
  final HomeKnowledgeClaimScope claimScope;
  final String? referenceId;
  final List<String> limitations;
}

@immutable
class HomeExperience {
  const HomeExperience({
    required this.customer,
    required this.hero,
    this.dailyPrimary = false,
    required this.assistance,
    required this.resources,
    required this.adaptive,
    this.intention,
    this.context,
    this.sufficiency = const {},
    this.activeQuestion,
    this.questionError,
    this.contextTags = const [],
    this.knowledgeAvailability = HomeDependencyAvailability.notRequested,
    this.behaviouralAvailability = HomeDependencyAvailability.notRequested,
    this.behaviouralIsFixtureOnly = false,
    this.emergingInterests = const [],
    this.insights = const [],
    this.opportunities = const [],
    this.decisionStatus = const HomeDecisionIntelligenceStatus(),
    this.stylistHandoff,
  });

  final HomeCustomer customer;
  final HomeHero hero;
  final bool dailyPrimary;
  final List<HomeAction> assistance;
  final Map<HomeSource, HomeSummary> resources;
  final List<HomeAction> adaptive;
  final String? intention;
  final HomeCustomerContext? context;
  final Map<HomeTaskDomain, HomeTaskSufficiency> sufficiency;
  final HomeContextualQuestion? activeQuestion;
  final String? questionError;
  final List<String> contextTags;
  final HomeDependencyAvailability knowledgeAvailability;
  final HomeDependencyAvailability behaviouralAvailability;
  final bool behaviouralIsFixtureOnly;
  final List<HomeEmergingInterest> emergingInterests;
  final List<HomeContextualInsight> insights;
  final List<HomeOpportunityDecision> opportunities;
  final HomeDecisionIntelligenceStatus decisionStatus;
  final HomeStylistHandoff? stylistHandoff;

  HomeSummary get progress => resources[HomeSource.progress]!;
}

/// Per-source reads use the existing owner session. No write capabilities are
/// exposed here. Unsupported sections return an unavailable result.
abstract interface class HomeExperienceRepository {
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer);
}

/// Optional authorized context & progressive-understanding port for Home.
///
/// Implemented in the composition layer (`home_foundation_binding.dart`) so
/// Home never directly imports other features' internal repositories.
abstract interface class HomeContextPort {
  Future<HomeCustomerContext> readContext(HomeCustomer customer);

  Future<HomeCustomerContext?> persistQuestionAnswer({
    required HomeCustomer customer,
    required HomeContextualQuestion question,
    required String value,
  });
}
