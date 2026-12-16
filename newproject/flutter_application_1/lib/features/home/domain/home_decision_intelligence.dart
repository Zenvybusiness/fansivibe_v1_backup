import 'package:flutter/foundation.dart';

import 'home_customer_context.dart';
import 'home_knowledge.dart';

/// Five-level Decision Intelligence evidence hierarchy (Package E).
enum HomeDecisionCapabilityKind {
  generalFashionKnowledge('General fashion knowledge'),
  preferenceRelevance('Preference relevance'),
  personalCompatibility('Personal compatibility'),
  practicalFeasibility('Practical feasibility'),
  detailedRecommendation('Detailed professional recommendation');

  const HomeDecisionCapabilityKind(this.label);
  final String label;
}

/// Availability of an evaluator pathway for Home.
enum HomeEvaluatorState { available, unavailable, dormant, unauthorized }

/// Honest readiness status of Decision Intelligence pathways in Home.
///
/// Dormant K8–K14 gates and `SharedDecisionSession` remain inactive until
/// separately authorized.
@immutable
class HomeDecisionIntelligenceStatus {
  const HomeDecisionIntelligenceStatus({
    this.generalKnowledge = HomeEvaluatorState.unavailable,
    this.preferenceRelevance = HomeEvaluatorState.unavailable,
    this.personalCompatibility = HomeEvaluatorState.dormant,
    this.practicalFeasibility = HomeEvaluatorState.dormant,
    this.detailedRecommendation = HomeEvaluatorState.dormant,
    this.sharedDecisionSessionActive = false,
    this.dormantGates = const ['K8', 'K9', 'K10', 'K11', 'K12', 'K13', 'K14'],
  });

  final HomeEvaluatorState generalKnowledge;
  final HomeEvaluatorState preferenceRelevance;
  final HomeEvaluatorState personalCompatibility;
  final HomeEvaluatorState practicalFeasibility;
  final HomeEvaluatorState detailedRecommendation;
  final bool sharedDecisionSessionActive;
  final List<String> dormantGates;

  HomeEvaluatorState stateFor(HomeDecisionCapabilityKind kind) => switch (kind) {
    HomeDecisionCapabilityKind.generalFashionKnowledge => generalKnowledge,
    HomeDecisionCapabilityKind.preferenceRelevance => preferenceRelevance,
    HomeDecisionCapabilityKind.personalCompatibility => personalCompatibility,
    HomeDecisionCapabilityKind.practicalFeasibility => practicalFeasibility,
    HomeDecisionCapabilityKind.detailedRecommendation => detailedRecommendation,
  };
}

/// Bounded contextual insight surfaced in Z05 (Adaptive Value).
@immutable
class HomeContextualInsight {
  const HomeContextualInsight({
    required this.id,
    required this.title,
    required this.body,
    required this.claimScope,
    required this.source,
    this.evidenceRefs = const [],
    this.limitations = const [],
    this.destination,
    this.ctaLabel,
    this.referenceId,
  });

  final String id;
  final String title;
  final String body;
  final HomeKnowledgeClaimScope claimScope;
  final String source;
  final List<String> evidenceRefs;
  final List<String> limitations;
  final HomeDestination? destination;
  final String? ctaLabel;
  final String? referenceId;
}

/// Context-preserving, editable handoff to AI Stylist (Package E).
///
/// Never auto-submits, never copies unnecessary private profile data, and
/// never invents an exact reference when only a general concept is available.
@immutable
class HomeStylistHandoff {
  const HomeStylistHandoff({
    required this.authEpoch,
    this.intention,
    this.referenceId,
    this.referenceTitle,
    this.domain,
    this.occasion,
    this.goal,
    this.constraintSummary = const [],
    this.origin = 'home_foundation',
    this.returnRoute = '/home',
  });

  final int authEpoch;
  final String? intention;
  final String? referenceId;
  final String? referenceTitle;
  final HomeTaskDomain? domain;
  final String? occasion;
  final String? goal;
  final List<String> constraintSummary;
  final String origin;
  final String returnRoute;

  /// Builds a concise, editable draft string without leaking unnecessary
  /// private profile fields.
  String buildEditableDraft() {
    final base = intention?.trim();
    if (base != null && base.isNotEmpty) {
      return base;
    }
    if (referenceTitle != null && referenceTitle!.trim().isNotEmpty) {
      return 'Help me explore ${referenceTitle!.trim()}';
    }
    if (occasion != null && occasion!.trim().isNotEmpty) {
      return 'Help me prepare for ${occasion!.trim()}';
    }
    if (goal != null && goal!.trim().isNotEmpty) {
      return 'Help me work on ${goal!.trim()}';
    }
    return '';
  }

  /// Builds a typed handoff from current Home context without inventing
  /// an exact reference when none is selected.
  factory HomeStylistHandoff.fromContext(
    HomeCustomerContext context, {
    String? intention,
    String? exactReferenceId,
    String? exactReferenceTitle,
    HomeTaskDomain? domain,
  }) {
    final constraints = <String>[];
    if (context.hardConstraints.budget.isValid) {
      final b = context.hardConstraints.budget;
      if (b.maxBudget != null) {
        constraints.add('Budget <= ${b.currency} ${b.maxBudget}');
      } else if (b.minBudget != null) {
        constraints.add('Budget >= ${b.currency} ${b.minBudget}');
      }
    }
    if (context.hardConstraints.avoidCategories.isNotEmpty) {
      constraints.add(
        'Exclude categories: ${context.hardConstraints.avoidCategories.join(', ')}',
      );
    }
    if (context.hardConstraints.avoidMaterials.isNotEmpty) {
      constraints.add(
        'Exclude materials: ${context.hardConstraints.avoidMaterials.join(', ')}',
      );
    }
    if (context.hardConstraints.avoidBrands.isNotEmpty) {
      constraints.add(
        'Exclude brands: ${context.hardConstraints.avoidBrands.join(', ')}',
      );
    }

    final occasion = context.upcomingOccasions.isNotEmpty
        ? context.upcomingOccasions.first.title
        : context.taskLocalOccasion;
    final goal = context.activeGoals.isNotEmpty
        ? context.activeGoals.first.outcome
        : null;

    return HomeStylistHandoff(
      authEpoch: context.customer.epoch,
      intention: intention ?? context.currentIntention,
      referenceId: exactReferenceId,
      referenceTitle: exactReferenceId != null ? exactReferenceTitle : null,
      domain: domain,
      occasion: occasion,
      goal: goal,
      constraintSummary: List.unmodifiable(constraints),
    );
  }
}
