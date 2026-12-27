"""Offline recommendation composition over operational candidates and trusted D1–D5 findings."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, fields, replace
from datetime import datetime
from math import isfinite
from types import MappingProxyType
from uuid import UUID

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.contextual_evaluation import ContextualEvaluation, _scope
from app.application.decision_composition import SharedDecisionSession
from app.application.occasion_practical_guidance import load_owner_wardrobe
from app.domain.ports.repositories import (
    CatalogProductRecord, ProductFilterCriteria, WardrobeItemRecord, WardrobeItemRepository,
)
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION, POLICY_BLOCKED, SUPPORTED_COMPATIBLE, SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE, SUPPORTED_INCOMPATIBLE, UNKNOWN, DimensionEvaluation,
)
from app.domain.services.candidate_filters import filter_candidate
from app.domain.services.combined_appearance_evaluation import (
    CombinedAppearanceHarmonyResult, CombinedAppearanceRequest,
)
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.decision_context import RequestContext
from app.domain.services.fashion_evaluation import (
    FashionCandidateEvaluation, FashionCandidateInput,
    build_fashion_candidate_from_product, build_fashion_candidate_from_wardrobe_item,
)
from app.domain.services.ffo_bridge import map_product_attributes_to_ffo
from app.domain.services.outfit_compatibility import (
    DEFAULT_OUTFIT_SLOTS, CompleteLook, LookItem, LookSlotDefinition,
    assemble_look_combinations, catalog_product_to_look_item, wardrobe_item_to_look_item,
)
from app.domain.services.outfit_evaluation import OutfitComponentInput
from app.domain.services.personalization import RankedCandidate
from app.domain.services.product_consumer import ProductConsumerResult


@dataclass(frozen=True)
class RecommendationAssessment:
    contextual: ContextualEvaluation
    fashion: FashionCandidateEvaluation
    holds: tuple[DimensionEvaluation, ...]

    @property
    def rankable(self) -> bool:
        return not (self.holds or self.contextual.is_synthetic or self.contextual.is_test_only)


@dataclass(frozen=True)
class OutfitRecommendation:
    look: CompleteLook
    assessment: RecommendationAssessment
    preference_tie_break_applied: bool = False
    contextual_tie_breaks_applied: tuple[str, ...] = ()


@dataclass(frozen=True)
class OutfitRecommendations:
    components: tuple[RecommendationAssessment, ...]
    evaluated: tuple[OutfitRecommendation, ...]
    ranked: tuple[OutfitRecommendation, ...]
    status: str
    wardrobe_retrieval_complete: bool | None = None
    missing_required_slots: tuple[str, ...] = ()

    def substitutions(
        self, slot: str, *, excluding_item_ids: Sequence[str] = (),
    ) -> tuple[OutfitRecommendation, ...]:
        """Return independently evaluated alternatives that change only this slot."""
        if not self.ranked or slot not in self.ranked[0].look.slots:
            return ()
        primary = self.ranked[0].look.slots
        return tuple(
            entry for entry in self.ranked[1:]
            if entry.look.slots.keys() == primary.keys()
            and entry.look.slots[slot].item_id != primary[slot].item_id
            and str(entry.look.slots[slot].item_id) not in {str(value) for value in excluding_item_ids}
            and all(
                entry.look.slots[key].item_id == item.item_id
                and entry.look.slots[key].source == item.source
                for key, item in primary.items() if key != slot
            )
        )


def _assess(
    session: SharedDecisionSession,
    candidates: Sequence[FashionCandidateInput],
    wardrobe: Sequence[WardrobeItemRecord],
    when: datetime,
) -> tuple[RecommendationAssessment, ...]:
    if not candidates:
        return ()
    fashion, contextual = session.evaluate_contextual_fashion(
        candidates, wardrobe_items=wardrobe, evaluation_time=when,
    )
    assessments = []
    for evaluated, context in zip(fashion.evaluations, contextual, strict=True):
        holds = tuple(
            dimension for name, dimension in context.dimensions.items()
            if (
                name.startswith(("practical_restrictions", "material_exclusions:"))
                and dimension.status in {
                    UNKNOWN, CONFLICTING_INFORMATION, POLICY_BLOCKED,
                    SUPPORTED_CONSTRAINT, SUPPORTED_INCOMPATIBLE,
                }
            ) or (
                name == "dress_requirement_suitability"
                and (
                    dimension.status in {POLICY_BLOCKED, SUPPORTED_INCOMPATIBLE}
                    or (evaluated.outfit_evaluation is not None and dimension.status == UNKNOWN)
                )
            ) or (
                name.startswith("wardrobe_availability:") and dimension.status == SUPPORTED_CONSTRAINT
            )
        )
        if evaluated.personalization_evaluation is not None:
            exclusions = evaluated.personalization_evaluation.exclusions_and_boundaries
            if exclusions.status in {SUPPORTED_INCOMPATIBLE, CONFLICTING_INFORMATION, POLICY_BLOCKED} or (
                exclusions.status == UNKNOWN
                and "material_exclusion_compliance_unverified" in exclusions.reasons
            ):
                holds += (exclusions,)
        hard_finding_statuses = {CONFLICTING_INFORMATION, SUPPORTED_CONSTRAINT, SUPPORTED_INCOMPATIBLE}
        for dimension in (
            evaluated.physical_feasibility,
            *(context.dimensions.get(name) for name in (
                "activity_suitability", "lifestyle_suitability",
            )),
            *(
                (
                    evaluated.outfit_evaluation.outfit_component_compatibility,
                    evaluated.outfit_evaluation.outfit_physical_feasibility,
                    evaluated.outfit_evaluation.outfit_practical_suitability,
                ) if evaluated.outfit_evaluation is not None else ()
            ),
        ):
            if dimension is not None and dimension.status in hard_finding_statuses:
                holds += (dimension,)
        if evaluated.outfit_evaluation is not None:
            completeness = evaluated.outfit_evaluation.outfit_composition_completeness
            if completeness.status != SUPPORTED_FEASIBLE:
                holds += (completeness,)
        assessments.append(RecommendationAssessment(context, evaluated, holds))
    return tuple(assessments)


def _category(category: str | None) -> str:
    return {"footwear": "footwear", "accessories": "accessory"}.get(category, "garment")


def _component(candidate: FashionCandidateInput, slot: str, owner_id: str | None) -> OutfitComponentInput:
    attrs = {
        field.name: getattr(candidate, field.name)
        for field in fields(OutfitComponentInput)
        if field.name != "ffo_bridge_result" and hasattr(candidate, field.name)
    }
    return OutfitComponentInput(
        **attrs, slot=slot, component_id=candidate.candidate_id,
        owner_id=owner_id if candidate.source_kind == "wardrobe_item" else None,
        wardrobe_item_id=candidate.operational_id if candidate.source_kind == "wardrobe_item" else None,
    )


def recommend_outfits_internal(
    session: SharedDecisionSession,
    retrieval: RetrieveProductCandidates,
    *,
    wardrobe: Sequence[WardrobeItemRecord] = (),
    wardrobe_repo: WardrobeItemRepository | None = None,
    request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
    slots: Sequence[LookSlotDefinition] = DEFAULT_OUTFIT_SLOTS,
    target_aesthetic: str | None = None,
    limit: int = 10,
    candidates_per_slot: int = 10,
) -> OutfitRecommendations:
    """Retrieve owner-scoped components and use the existing Complete Looks assembler.

    Holds are internal unresolved dispositions. They carry no production exclusion
    or scoring authority.
    """
    if limit < 1 or not slots or not any(slot.is_required for slot in slots):
        raise ValueError("recommendation requires a positive limit and at least one required slot")
    if len({slot.name for slot in slots}) != len(slots):
        raise ValueError("outfit slots must have unique names")
    scoped, when = _scope(session, request_context, evaluation_time)
    session = replace(session, base_context_result=scoped, evaluation_time=when)
    request = scoped.context.request
    owner = scoped.context.owner
    wardrobe_complete = None
    if wardrobe_repo is not None:
        if wardrobe:
            raise ValueError("supply either a wardrobe selection or a wardrobe repository")
        if owner.is_authenticated:
            wardrobe, wardrobe_complete, _, _ = load_owner_wardrobe(
                UUID(owner.owner_id), wardrobe_repo,
            )
    if wardrobe and (
        not owner.is_authenticated or any(str(item.user_id) != owner.owner_id for item in wardrobe)
    ):
        raise OwnerIsolationError("recommendation wardrobe must belong to the scoped owner")

    candidates: dict[tuple[str, UUID], FashionCandidateInput] = {}
    items: dict[tuple[str, UUID], LookItem] = {}
    pools: dict[str, list[tuple[str, UUID]]] = {}
    products: dict[UUID, CatalogProductRecord] = {}
    for item in wardrobe:
        key = ("wardrobe", item.id)
        built = build_fashion_candidate_from_wardrobe_item(
            item, owner=owner, fashion_category=_category(item.category),
        )
        if key in candidates and built != candidates[key]:
            raise ValueError("conflicting records for the same wardrobe item")
        candidates[key] = built
        bridge = map_product_attributes_to_ffo({
            "id": item.id, "title": item.name, "category": item.category,
            "attributes": {"color": item.color, "material": item.material, "fit": item.fit},
        })
        items[key] = wardrobe_item_to_look_item(item, bridge)

    for slot in slots:
        available = [key for key, item in items.items() if key[0] == "wardrobe" and item.category == slot.category]
        criteria = ProductFilterCriteria(
            categories=(slot.category,), in_stock_only=True, include_synthetic=False,
        )
        retrieved = retrieval(criteria, page_size=candidates_per_slot)
        for result in retrieved.items:
            product = result.product
            key = ("catalog", product.id)
            if not filter_candidate(product, criteria):
                continue
            if product.id in products and products[product.id] != product:
                raise ValueError("conflicting records for the same catalog product")
            if key not in candidates:
                products[product.id] = product
                candidates[key] = build_fashion_candidate_from_product(
                    product, fashion_category=_category(product.category),
                )
                items[key] = catalog_product_to_look_item(product, result.ffo_bridge)
            available.append(key)
        pools[slot.name] = list(dict.fromkeys(available))

    component_findings = _assess(session, tuple(candidates.values()), wardrobe, when)
    by_key = dict(zip(candidates, component_findings, strict=True))
    cap = request.request_budget_cap
    currency = request.request_budget_currency
    budget_unresolved = cap is not None and (
        type(cap) not in (int, float) or not isfinite(cap) or cap < 0 or not (currency or "").strip()
    )
    if budget_unresolved:
        return OutfitRecommendations(component_findings, (), (), "unresolved_budget", wardrobe_complete)
    pool = {
        slot: [items[key] for key in keys if by_key[key].rankable]
        for slot, keys in pools.items()
    }
    missing_required_slots = tuple(
        slot.name for slot in slots if slot.is_required and not pool.get(slot.name)
    )
    generated = assemble_look_combinations(
        pool, slot_definitions=slots, max_budget=cap, budget_currency=currency,
        target_occasion=request.occasion, target_aesthetic=target_aesthetic,
        max_combinations=limit,
    )
    outfit_inputs = tuple(
        FashionCandidateInput(
            candidate_id=look.look_id, fashion_category="outfit", source_kind="outfit_combination",
            colors=tuple(dict.fromkeys(item.color for item in look.slots.values() if item.color)),
            aesthetic=target_aesthetic,
            outfit_components=tuple(
                _component(candidates[(item.source, item.item_id)], slot, owner.owner_id)
                for slot, item in look.slots.items()
            ),
        )
        for look in generated
    )
    outcomes = _assess(session, outfit_inputs, wardrobe, when)
    evaluated = tuple(
        OutfitRecommendation(replace(look, slots=MappingProxyType(dict(look.slots))), finding)
        for look, finding in zip(generated, outcomes, strict=True)
    )
    if evaluated:
        first = next((entry for entry in evaluated if entry.assessment.rankable), evaluated[0])
        tied = [entry for entry in evaluated if entry.assessment.rankable and (
            entry.look.compatibility_score == first.look.compatibility_score
            and entry.look.total_catalog_price == first.look.total_catalog_price
            and len(entry.look.slots) == len(first.look.slots)
        )]
        def preference_component_count(entry: OutfitRecommendation) -> int:
            evaluation = entry.assessment.fashion.personalization_evaluation
            if evaluation is None:
                return 0
            candidate = evaluation.candidate
            return sum(status == SUPPORTED_COMPATIBLE for status in (
                candidate.component_preference_statuses if candidate is not None else ()
            ))

        best_preference_count = max((preference_component_count(entry) for entry in tied), default=0)
        preferred = next((entry for entry in tied if (
            preference_component_count(entry) == best_preference_count
            and best_preference_count > preference_component_count(first)
        )), None)
        if preferred is not None and preferred.look.look_id != first.look.look_id:
            evaluated = (
                replace(preferred, preference_tie_break_applied=True),
                *(entry for entry in evaluated if entry.look.look_id != preferred.look.look_id),
            )
        else:
            activity_reason = ("candidate_activity_match_without_complete_functional_verification",)
            activity_tied = [entry for entry in tied if (
                entry.assessment.contextual.dimensions["activity_suitability"].reasons == activity_reason
            )]
            if activity_tied and first.assessment.contextual.dimensions["activity_suitability"].reasons != activity_reason:
                selected = activity_tied[0]
                evaluated = (
                    replace(selected, contextual_tie_breaks_applied=("activity_suitability",)),
                    *(entry for entry in evaluated if entry.look.look_id != selected.look.look_id),
                )
    ranked = tuple(
        entry for entry in evaluated if entry.assessment.rankable
        and (
            cap is None
            or entry.assessment.contextual.dimensions["budget_feasibility"].status == SUPPORTED_FEASIBLE
        )
    )
    if ranked:
        status = "ranked"
    elif not candidates:
        status = "no_candidates"
    elif missing_required_slots:
        status = "requirements_unresolved"
    elif any(not assessment.rankable for assessment in component_findings) or evaluated:
        status = "requirements_unresolved"
    else:
        status = "no_feasible_combination"
    return OutfitRecommendations(
        component_findings, evaluated, ranked, status, wardrobe_complete, missing_required_slots,
    )


@dataclass(frozen=True)
class ProductRecommendations:
    ranked: tuple[RankedCandidate, ...]
    assessed: tuple[RecommendationAssessment, ...]
    scored: tuple[RankedCandidate, ...]
    operational: ProductConsumerResult


def evaluate_product_recommendations_internal(
    session: SharedDecisionSession,
    retrieval: RetrieveProductCandidates,
    *,
    criteria: ProductFilterCriteria | None = None,
    request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
) -> ProductRecommendations:
    """Retain actual product scores and upstream exclusions for internal attribution."""
    scoped, when = _scope(session, request_context, evaluation_time)
    session = replace(session, base_context_result=scoped, evaluation_time=when)
    operational = session.evaluate_products(
        retrieval,
        criteria=replace(criteria or ProductFilterCriteria(), include_synthetic=False),
        evaluation_time=when,
        operational_candidates_only=True,
    ).consumer_result
    outcomes = _assess(
        session,
        tuple(
            build_fashion_candidate_from_product(item.product, fashion_category=_category(item.category))
            for item in operational.items
        ),
        (),
        when,
    )
    has_budget = scoped.context.request.request_budget_cap is not None
    eligible = tuple(
        item for item, assessment in zip(operational.items, outcomes, strict=True)
        if assessment.rankable and (
            not has_budget
            or assessment.contextual.dimensions["budget_feasibility"].status == SUPPORTED_FEASIBLE
        )
    )
    return ProductRecommendations(eligible, outcomes, operational.items, operational)


def recommend_products_internal(
    session: SharedDecisionSession,
    retrieval: RetrieveProductCandidates,
    *,
    criteria: ProductFilterCriteria | None = None,
    request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
) -> tuple[tuple[RankedCandidate, ...], tuple[RecommendationAssessment, ...]]:
    """Reuse product scores and tie-breaking, then apply internal holds."""
    result = evaluate_product_recommendations_internal(
        session, retrieval, criteria=criteria,
        request_context=request_context, evaluation_time=evaluation_time,
    )
    return result.ranked, result.assessed


@dataclass(frozen=True)
class CombinedRecommendations:
    appearance: CombinedAppearanceHarmonyResult
    appearance_context: tuple[ContextualEvaluation, ...]
    outfits: OutfitRecommendations


def recommend_appearance_and_outfits_internal(
    session: SharedDecisionSession,
    retrieval: RetrieveProductCandidates,
    appearance_request: CombinedAppearanceRequest,
    *,
    wardrobe: Sequence[WardrobeItemRecord] = (),
    wardrobe_repo: WardrobeItemRepository | None = None,
    request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
) -> CombinedRecommendations:
    """Run independently supported appearance rankings and outfit composition in one scope."""
    scoped, when = _scope(session, request_context, evaluation_time)
    session = replace(session, base_context_result=scoped, evaluation_time=when)
    appearance, contextual = session.evaluate_contextual_appearance(
        appearance_request, evaluation_time=when,
    )
    outfits = recommend_outfits_internal(
        session, retrieval, wardrobe=wardrobe, wardrobe_repo=wardrobe_repo, evaluation_time=when,
    )
    return CombinedRecommendations(appearance, contextual, outfits)
