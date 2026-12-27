"""Deterministic offline explanations of freshly executed recommendation decisions."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields, replace
from datetime import datetime
from math import isfinite
from typing import Literal

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.contextual_evaluation import ContextualEvaluation, _scope
from app.application.decision_composition import SharedDecisionSession
from app.application.occasion_practical_guidance import default_index
from app.application.recommendation_intelligence import (
    OutfitRecommendation,
    OutfitRecommendations,
    RecommendationAssessment,
    evaluate_product_recommendations_internal,
    recommend_appearance_and_outfits_internal,
    recommend_outfits_internal,
)
from app.domain.ports.repositories import ProductFilterCriteria, WardrobeItemRecord, WardrobeItemRepository
from app.domain.practical_constraints import CURRENCIES
from app.domain.services.appearance_evaluation import DimensionEvaluation
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.grounded_explanations import (
    format_complete_look_explanation, format_product_recommendation_explanation,
)
from app.domain.services.outfit_compatibility import (
    DEFAULT_DIVERSITY_WEIGHT, DEFAULT_OUTFIT_SLOTS, CompleteLook,
    LookSlotDefinition, compute_look_similarity,
)
from app.domain.services.personalization import RankedCandidate


@dataclass(frozen=True)
class PersonalAttribution:
    field: str
    source: str | None
    state: str | None
    stale: bool | None
    conflicting: bool | None
    confidence: float | None
    observed_at: datetime | str | None
    confirmed_by_user: bool | None = None


@dataclass(frozen=True)
class Finding:
    evaluation: DimensionEvaluation
    influence: Literal["evaluation_only", "held_from_ranking", "budget_gate"]
    personal_evidence: tuple[PersonalAttribution, ...]


@dataclass(frozen=True)
class ScoreFactor:
    name: str
    contribution: float
    maximum: float


@dataclass(frozen=True)
class KnowledgeAttribution:
    document_id: str
    version: int
    lifecycle: str
    canonical_identity: str | None
    reference: str
    influence: Literal["evaluation_reference", "operational_style_factor"]


@dataclass(frozen=True)
class ScoreReasonAttribution:
    reason: str
    personal_evidence: PersonalAttribution


@dataclass(frozen=True)
class ScoreExplanation:
    mechanism: str
    score: float
    maximum: float
    factors: tuple[ScoreFactor, ...]
    reasons: tuple[str, ...]
    neutral_dimensions: tuple[str, ...] = ()
    personal_attribution: tuple[ScoreReasonAttribution, ...] = ()


@dataclass(frozen=True)
class ExplanationBinding:
    owner: OwnerScope
    evaluation_time: datetime
    knowledge_snapshot_digest: str
    usage_purpose: str
    is_synthetic: bool
    is_test_only: bool

    @classmethod
    def from_evaluation(cls, context: ContextualEvaluation) -> ExplanationBinding:
        return cls(
            context.context_result.context.owner, context.evaluation_time,
            context.knowledge_snapshot_digest, context.usage_purpose,
            context.is_synthetic, context.is_test_only,
        )


@dataclass(frozen=True)
class CandidateExplanation:
    candidate_id: str
    source: str
    disposition: str
    rank: int | None
    operational_rank: int | None
    ranking_mechanism: str | None
    score: ScoreExplanation | None
    findings: tuple[Finding, ...]
    binding: ExplanationBinding | None
    limitations: tuple[str, ...] = ()
    identity_resolution: tuple[Mapping[str, object], ...] = ()
    knowledge_eligibility: tuple[Mapping[str, object], ...] = ()
    diversity_adjusted_score: float | None = None
    knowledge_attribution: tuple[KnowledgeAttribution, ...] = ()
    purchase_subtotal: PurchaseSubtotal | None = None
    catalog_available: bool | None = None
    customer_eligible: Literal[False] = False

    @property
    def decision_summary(self) -> str:
        if self.rank == 1:
            return "Selected first among the retained candidates in this run."
        if self.rank is not None:
            return f"Retained as an alternative at position {self.rank}."
        if self.disposition in {"held", "held_before_assembly"}:
            return "This run held the candidate because an applicable requirement was unresolved or constrained."
        if self.disposition == "budget_supported_constraint":
            return "The known additional purchase amount exceeded the request budget."
        if self.disposition == "budget_unknown":
            return "The request budget could not be verified from the available purchase terms."
        if self.disposition == "filtered_upstream":
            return "The product consumer recorded an exclusion before the internal ranking."
        if self.disposition == "outside_observed_pool":
            return "This candidate has no recorded decision in the bounded result."
        return "This run evaluated the component during outfit preparation."


@dataclass(frozen=True)
class CandidateComparison:
    first: CandidateExplanation
    second: CandidateExplanation
    decision: str


@dataclass(frozen=True)
class ExplanationRun:
    status: str
    candidates: tuple[CandidateExplanation, ...]
    evaluated_at: datetime
    limitations: tuple[str, ...]

    def why_not(self, candidate_id: str) -> CandidateExplanation:
        for candidate in self.candidates:
            if candidate.candidate_id == candidate_id:
                return candidate
        return CandidateExplanation(
            candidate_id, "unknown", "outside_observed_pool", None, None, None, None, (), None,
            ("The bounded recommendation run recorded no decision for this identity.",),
        )

    def compare(self, first_id: str, second_id: str) -> CandidateComparison:
        first, second = self.why_not(first_id), self.why_not(second_id)
        if first.rank is None or second.rank is None:
            outcome = "ranking_unavailable_for_one_or_both_candidates"
        elif first.rank == second.rank:
            outcome = "same_rank"
        elif first.rank < second.rank:
            outcome = "first_ranked_ahead"
        else:
            outcome = "second_ranked_ahead"
        return CandidateComparison(first, second, outcome)


def _personal(context: ContextBuildResult, field: str) -> PersonalAttribution:
    resolved = context.trace.fields.get(field)
    if resolved is None:
        return PersonalAttribution(field, None, None, None, None, None, None)
    evidence = resolved.source_evidence
    return PersonalAttribution(
        field, resolved.selected_source,
        "cleared" if resolved.is_explicitly_cleared else resolved.status,
        resolved.is_stale, resolved.has_conflict,
        evidence.confidence if evidence else None,
        evidence.observed_at if evidence else None,
        evidence.confirmed_by_user if evidence else None,
    )


def _findings(
    context: ContextualEvaluation,
    dimensions: Sequence[DimensionEvaluation],
    holds: Sequence[DimensionEvaluation] = (),
) -> tuple[Finding, ...]:
    # Identical findings can pass through several evaluators. The exact dimension
    # remains part of the identity so separate component constraints survive.
    return tuple(
        Finding(
            dimension,
            "held_from_ranking" if dimension in holds else "evaluation_only",
            tuple(_personal(context.context_result, field) for field in dict.fromkeys(
                dimension.consumed_personal_fields
            )),
        )
        for dimension in dict.fromkeys((*holds, *dimensions))
    )


def _direct_dimensions(result: object) -> tuple[DimensionEvaluation, ...]:
    return tuple(
        value for field in fields(result)
        if isinstance(value := getattr(result, field.name), DimensionEvaluation)
    )


def _fashion_findings(assessment: RecommendationAssessment) -> tuple[Finding, ...]:
    evaluation = assessment.fashion
    dimensions = list(evaluation.as_dimension_map().values())
    for domain in (
        evaluation.color_evaluation, evaluation.garment_evaluation, evaluation.footwear_evaluation,
        evaluation.accessory_evaluation, evaluation.material_evaluation, evaluation.aesthetic_evaluation,
        evaluation.personalization_evaluation,
    ):
        if domain is not None:
            dimensions.extend(_direct_dimensions(domain))
    if evaluation.outfit_evaluation is not None:
        dimensions.extend(link.dimension for link in evaluation.outfit_evaluation.cross_component_relationships)
        dimensions.append(evaluation.outfit_evaluation.outfit_composition_completeness)
    dimensions.extend(assessment.contextual.dimensions.values())
    return _findings(assessment.contextual, dimensions, assessment.holds)


def _score(
    mechanism: str, breakdown: object, limits: Mapping[str, float], total: float,
    reasons: tuple[str, ...], neutral_dimensions: tuple[str, ...] = (),
) -> ScoreExplanation:
    return ScoreExplanation(
        mechanism, total, 100.0,
        tuple(ScoreFactor(name, getattr(breakdown, name), cap) for name, cap in limits.items()),
        tuple(dict.fromkeys(reasons)), neutral_dimensions,
    )


_PRODUCT_LIMITS = {
    "preference_match": 40.0, "style_profile_match": 25.0,
    "wardrobe_complementarity": 20.0, "budget_availability": 15.0,
}
_LOOK_LIMITS = {
    "category_completeness": 25.0, "color_harmony": 25.0, "material_consistency": 20.0,
    "style_concept_match": 15.0, "silhouette_formality": 15.0,
}


def _knowledge(
    findings: Sequence[Finding],
    corpus_documents: Sequence[dict[str, object]] | None = None,
) -> tuple[KnowledgeAttribution, ...]:
    by_id = default_index()["by_id"] if corpus_documents is None else {
        document["doc_id"]: document for document in corpus_documents
    }
    references = dict.fromkeys(
        ref for finding in findings for ref in finding.evaluation.consumed_knowledge_fields
    )
    citations = []
    for reference in references:
        document = by_id.get(reference) or by_id.get(reference.partition(".")[0])
        if document is not None:
            citations.append(KnowledgeAttribution(
                document["doc_id"], document["version"], document["status"],
                document.get("canonical_id"), reference, "evaluation_reference",
            ))
    return tuple(citations)


def _candidate(
    assessment: RecommendationAssessment, *, disposition: str, rank: int | None = None,
    operational_rank: int | None = None, ranking_mechanism: str | None = None,
    score: ScoreExplanation | None = None, diversity_score: float | None = None,
    corpus_documents: Sequence[dict[str, object]] | None = None,
) -> CandidateExplanation:
    trace = assessment.fashion.trace
    findings = _fashion_findings(assessment)
    if disposition.startswith("budget_"):
        findings = tuple(
            replace(finding, influence="budget_gate")
            if finding.evaluation == assessment.contextual.dimensions["budget_feasibility"]
            else finding for finding in findings
        )
    return CandidateExplanation(
        candidate_id=assessment.contextual.candidate_id,
        source=trace.candidate_identity["source_kind"], disposition=disposition, rank=rank,
        operational_rank=operational_rank, ranking_mechanism=ranking_mechanism, score=score,
        findings=findings, binding=ExplanationBinding.from_evaluation(assessment.contextual),
        limitations=trace.policy_or_knowledge_blockers,
        identity_resolution=trace.knowledge_identity_resolution,
        knowledge_eligibility=trace.knowledge_eligibility,
        diversity_adjusted_score=diversity_score,
        knowledge_attribution=_knowledge(findings, corpus_documents),
    )


def _timestamp(item: RankedCandidate) -> float:
    created = item.product.created_at
    return created.timestamp() if created is not None else 0.0


def _product_attribution(
    reasons: tuple[str, ...], context: ContextBuildResult, consumed_fields: Sequence[str],
) -> tuple[ScoreReasonAttribution, ...]:
    fields_by_reason = {
        "category": "preferred_categories", "brand": "preferred_brands",
        "color": "preferred_colors", "material": "preferred_materials",
        "fit": "preferred_fits", "silhouette": "preferred_silhouettes",
    }
    attribution = []
    for reason in reasons:
        for name, field in fields_by_reason.items():
            operative_field = f"preferences.{field}"
            if reason.startswith(f"Matches preferred {name} '") and operative_field in consumed_fields:
                explicit_field = f"preferences.explicit_style_preferences.{field}"
                resolved_field = explicit_field if explicit_field in context.trace.fields else operative_field
                attribution.append(ScoreReasonAttribution(reason, _personal(context, resolved_field)))
    return tuple(dict.fromkeys(attribution))


def explain_products_internal(
    session: SharedDecisionSession, retrieval: RetrieveProductCandidates, *,
    criteria: ProductFilterCriteria | None = None, request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
) -> ExplanationRun:
    """Run D6 directly so caller-supplied scores and dispositions cannot acquire authority."""
    _, when = _scope(session, request_context, evaluation_time)
    result = evaluate_product_recommendations_internal(
        session, retrieval, criteria=criteria,
        request_context=request_context, evaluation_time=when,
    )
    ranked = {row.id: rank for rank, row in enumerate(result.ranked, 1)}
    previous = None
    entries = []
    for item, assessment in zip(result.scored, result.assessed, strict=True):
        rank = ranked.get(item.id)
        grounded = format_product_recommendation_explanation(item, result.operational.applied_context)
        mechanism = None
        if rank is not None:
            if previous is None:
                mechanism = "first_retained_product"
            elif item.score != previous.score:
                mechanism = "score_descending"
            elif _timestamp(item) != _timestamp(previous):
                mechanism = "created_at_descending_tie_break"
            else:
                mechanism = "product_id_ascending_tie_break"
            previous = item
        budget_decision = assessment.contextual.dimensions["budget_feasibility"]
        status = ("selected" if rank == 1 else "ranked_alternative") if rank else (
            "held" if assessment.holds else f"budget_{budget_decision.status}"
        )
        price = _verified_catalog_price(item.product.price, item.product.currency)
        entries.append(replace(
            _candidate(
                assessment, disposition=status, rank=rank, operational_rank=item.rank,
                ranking_mechanism=mechanism,
                score=replace(
                    _score(
                        "product_personalization", item.breakdown, _PRODUCT_LIMITS,
                        item.score, grounded.reasons, grounded.neutral_dimensions,
                    ),
                    personal_attribution=_product_attribution(
                        grounded.reasons, assessment.contextual.context_result,
                        result.operational.trace.consumed_fields,
                    ),
                ),
            ),
            purchase_subtotal=price, catalog_available=item.product.availability,
        ))
    for product_id in dict.fromkeys(result.operational.excluded_candidate_ids):
        entries.append(CandidateExplanation(
            f"product:{product_id}", "catalog_product", "filtered_upstream",
            None, None, None, None, (), None,
            ("The product consumer recorded an exclusion. No candidate-specific reason was retained.",),
        ))
    return ExplanationRun(
        "ranked" if ranked else "no_ranked_candidates", tuple(entries), when,
        ("Product explanations cover the observed result page and recorded exclusions.",),
    )


@dataclass(frozen=True)
class PurchaseSubtotal:
    amount: float
    currency: str | None


@dataclass(frozen=True)
class SubstitutionExplanation:
    original: CandidateExplanation
    alternative: CandidateExplanation
    slot: str
    original_item_id: str
    original_item_source: str
    alternative_item_id: str
    alternative_item_source: str
    original_subtotal: PurchaseSubtotal | None
    alternative_subtotal: PurchaseSubtotal | None
    additional_purchase_delta: float | None
    currency: str | None
    unchanged_slots: tuple[str, ...]


@dataclass(frozen=True)
class OutfitExplanationRun:
    decisions: ExplanationRun
    substitutions: tuple[SubstitutionExplanation, ...]
    wardrobe_retrieval_complete: bool | None


def _verified_catalog_price(amount: float | None, currency: str | None) -> PurchaseSubtotal | None:
    normalized = (currency or "").strip().upper()
    if amount is None or type(amount) not in (int, float) or not isfinite(amount) or amount < 0 or normalized not in CURRENCIES:
        return None
    return PurchaseSubtotal(amount, normalized)


def _subtotal(entry: OutfitRecommendation) -> PurchaseSubtotal | None:
    # The operational scorer may sum only known prices. A monetary explanation
    # requires known terms across every purchased component.
    catalog = tuple(item for item in entry.look.slots.values() if item.source == "catalog")
    if not catalog:
        return PurchaseSubtotal(0.0, None)
    if any(_verified_catalog_price(item.price, item.currency) is None for item in catalog):
        return None
    currencies = {(item.currency or "").strip().upper() for item in catalog}
    if len(currencies) != 1:
        return None
    return PurchaseSubtotal(entry.look.total_catalog_price, next(iter(currencies)))


def _substitution(
    primary: OutfitRecommendation, alternative: OutfitRecommendation, slot: str,
    explained: Mapping[str, CandidateExplanation],
) -> SubstitutionExplanation:
    original_price, updated_price = _subtotal(primary), _subtotal(alternative)
    delta = None
    currency = None
    if original_price is not None and updated_price is not None:
        if original_price.currency == updated_price.currency:
            currency = original_price.currency
            delta = round(updated_price.amount - original_price.amount, 2)
    original_item, replacement_item = primary.look.slots[slot], alternative.look.slots[slot]
    return SubstitutionExplanation(
        explained[primary.look.look_id], explained[alternative.look.look_id], slot,
        str(original_item.item_id), original_item.source, str(replacement_item.item_id),
        replacement_item.source, original_price, updated_price, delta, currency,
        tuple(name for name in primary.look.slots if name != slot),
    )


def _outfits(
    result: OutfitRecommendations, when: datetime, target_aesthetic: str | None = None,
    corpus_documents: Sequence[dict[str, object]] | None = None,
) -> OutfitExplanationRun:
    ranks = {entry.look.look_id: rank for rank, entry in enumerate(result.ranked, 1)}
    explained = {}
    generated: list[CompleteLook] = []
    for position, entry in enumerate(result.evaluated, 1):
        look = entry.look
        rank = ranks.get(look.look_id)
        grounded = format_complete_look_explanation(look)
        marginal = None
        mechanism = (
            "compatibility_tie_then_component_preference" if entry.preference_tie_break_applied
            else "compatibility_tie_then_supported_activity" if entry.contextual_tie_breaks_applied
            else "compatibility_then_price_slots_and_identity"
        )
        if generated:
            similarity = max(compute_look_similarity(look, previous) for previous in generated)
            marginal = round(look.compatibility_score - DEFAULT_DIVERSITY_WEIGHT * 100.0 * similarity, 4)
            if not entry.preference_tie_break_applied and not entry.contextual_tie_breaks_applied:
                mechanism = "greedy_diversity_then_compatibility_price_slots_and_identity"
        generated.append(look)
        budget = entry.assessment.contextual.dimensions["budget_feasibility"]
        status = ("selected" if rank == 1 else "ranked_alternative") if rank else (
            "held" if entry.assessment.holds else f"budget_{budget.status}"
        )
        preference_reasons = (
            ("Matched explicit component preferences resolved an otherwise tied compatibility, price and slot count.",)
            if entry.preference_tie_break_applied else ()
        )
        contextual_reasons = tuple(
            "Matched the requested activity among candidates tied on existing compatibility, price, and component preferences."
            for factor in entry.contextual_tie_breaks_applied if factor == "activity_suitability"
        )
        explanation = _candidate(
            entry.assessment, disposition=status, rank=rank, operational_rank=position,
            ranking_mechanism=mechanism,
            score=_score(
                "complete_look_compatibility", look.compatibility_breakdown, _LOOK_LIMITS,
                look.compatibility_score, (*grounded.reasons, *preference_reasons, *contextual_reasons),
                grounded.neutral_dimensions,
            ),
            diversity_score=marginal,
            corpus_documents=corpus_documents,
        )
        cited = explanation.knowledge_attribution
        if target_aesthetic and f"Curated for {target_aesthetic} aesthetic" in grounded.reasons:
            concept = target_aesthetic.strip().lower()
            term = next((document for document in corpus_documents or ()
                         if document.get("doc_type") == "term" and document.get("canonical_id") == concept), None) \
                if corpus_documents is not None else default_index()["by_canonical"].get(("term", concept))
            if term is not None and term["status"] == "published":
                cited += (KnowledgeAttribution(
                    term["doc_id"], term["version"], term["status"], concept,
                    "Complete Looks style concept match", "operational_style_factor",
                ),)
        explained[look.look_id] = replace(
            explanation, purchase_subtotal=_subtotal(entry), knowledge_attribution=cited,
        )
    components = []
    for assessment in result.components:
        budget = assessment.contextual.dimensions["budget_feasibility"]
        if not assessment.rankable:
            disposition = "held_before_assembly"
        elif budget.status in {"supported_constraint", "unknown"}:
            disposition = f"component_budget_{budget.status}"
        else:
            disposition = "component_evaluated"
        components.append(_candidate(
            assessment, disposition=disposition, corpus_documents=corpus_documents,
        ))
    substitutions = ()
    if result.ranked:
        primary = result.ranked[0]
        substitutions = tuple(
            _substitution(primary, entry, slot, explained)
            for slot in primary.look.slots
            for entry in result.substitutions(slot)
        )
    return OutfitExplanationRun(
        ExplanationRun(result.status, (*explained.values(), *components), when, (
            "Coverage is limited to the observed component pool and generated looks.",
            "Assembly applies its budget and slot rules before generating look identities.",
        )),
        substitutions, result.wardrobe_retrieval_complete,
    )


def explain_outfits_internal(
    session: SharedDecisionSession, retrieval: RetrieveProductCandidates, *,
    wardrobe: Sequence[WardrobeItemRecord] = (),
    wardrobe_repo: WardrobeItemRepository | None = None,
    request_context: RequestContext | None = None, evaluation_time: datetime | None = None,
    slots: Sequence[LookSlotDefinition] = DEFAULT_OUTFIT_SLOTS,
    target_aesthetic: str | None = None, limit: int = 10, candidates_per_slot: int = 10,
) -> OutfitExplanationRun:
    _, when = _scope(session, request_context, evaluation_time)
    actual = recommend_outfits_internal(
        session, retrieval, wardrobe=wardrobe, wardrobe_repo=wardrobe_repo,
        request_context=request_context, evaluation_time=when, slots=slots,
        target_aesthetic=target_aesthetic, limit=limit, candidates_per_slot=candidates_per_slot,
    )
    return _outfits(actual, when, target_aesthetic, session.development_knowledge_documents)


@dataclass(frozen=True)
class CombinedExplanation:
    hairstyle: ExplanationRun | None
    grooming: ExplanationRun | None
    outfits: OutfitExplanationRun
    relationship_findings: tuple[DimensionEvaluation, ...]
    limitations: tuple[str, ...]


def explain_appearance_and_outfits_internal(
    session: SharedDecisionSession, retrieval: RetrieveProductCandidates,
    appearance_request: CombinedAppearanceRequest, *,
    wardrobe: Sequence[WardrobeItemRecord] = (),
    wardrobe_repo: WardrobeItemRepository | None = None,
    request_context: RequestContext | None = None, evaluation_time: datetime | None = None,
) -> CombinedExplanation:
    _, when = _scope(session, request_context, evaluation_time)
    actual = recommend_appearance_and_outfits_internal(
        session, retrieval, appearance_request, wardrobe=wardrobe, wardrobe_repo=wardrobe_repo,
        request_context=request_context, evaluation_time=when,
    )
    contexts = iter(actual.appearance_context)
    runs = []
    for name, domain in (
        ("hairstyle", actual.appearance.hairstyle_result),
        ("grooming", actual.appearance.grooming_result),
    ):
        if domain is None:
            runs.append(None)
            continue
        evaluations = {
            evaluation.candidate_id: (evaluation, next(contexts))
            for evaluation in domain.candidate_evaluations
        }
        legacy = domain.legacy_consumer_result.recommendation
        entries = []
        for rank, recommendation in enumerate((legacy.top, *legacy.alternatives), 1):
            bound = evaluations.get(recommendation.id)
            if bound is None:
                continue
            evaluated, context = bound
            findings = _findings(context, (*_direct_dimensions(evaluated), *context.dimensions.values()))
            entries.append(CandidateExplanation(
                recommendation.id, f"{name}_catalog", "selected" if rank == 1 else "ranked_alternative",
                rank, rank, "legacy_appearance_order",
                ScoreExplanation(
                    f"{name}_operational", recommendation.matchScore, 1.0, (),
                    tuple(dict.fromkeys(recommendation.reasons)),
                ),
                findings, ExplanationBinding.from_evaluation(context),
                ("Only the operational score total and recorded reasons are available.",),
                knowledge_attribution=_knowledge(findings, session.development_knowledge_documents),
            ))
        grooming_customer_eligible = bool(domain.candidate_evaluations) and all(
            candidate.customer_eligible for candidate in domain.candidate_evaluations
        )
        if name == "grooming" and not grooming_customer_eligible:
            entries = [replace(
                entry, disposition="general_information", rank=None, operational_rank=None,
                ranking_mechanism=None, score=None,
                limitations=(*entry.limitations, "Personalized grooming suitability is not evidence-eligible; this option is informational only."),
            ) for entry in entries]
            run_status = "informational_only_suitability_unverified" if entries else "suitability_unverified_no_options"
            run_limitations = ("No personalized grooming suitability ranking was returned because the evidence gate is closed.",)
        else:
            run_status = "ranked" if entries else "no_bound_appearance_candidates"
            run_limitations = ("Appearance positions preserve the original operational ranking.",)
        runs.append(ExplanationRun(run_status, tuple(entries), when, run_limitations))
    return CombinedExplanation(
        runs[0], runs[1], _outfits(
            actual.outfits, when, corpus_documents=session.development_knowledge_documents,
        ),
        tuple(link.dimension_evaluation for link in actual.appearance.cross_domain_relationships),
        (*actual.appearance.limitations, "No joint appearance-to-outfit ranking was applied."),
    )
