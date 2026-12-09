"""Controlled Complete Looks Consumer Integration for Module 4 (D1.4D).

Pure-domain compatibility integration (BA-3: no FastAPI, no SQLAlchemy, no HTTP,
no DB/file I/O, no environment reads, no hidden wall-clock calls, and no imports
from `app.application` or `app.infrastructure`).

Connects `CombinedDecisionInput` and caller-supplied scoped catalog/wardrobe
items to `outfit_compatibility.assemble_look_combinations` without altering
slot definitions, candidate composition, compatibility scoring, budget/currency
enforcement, or diversity re-ranking.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from uuid import UUID

from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.context_builder import (
    ContextBuildResult,
    OwnerIsolationError,
    ResolutionTrace,
)
from app.domain.services.decision_context import DecisionContext, _freeze_value
from app.domain.services.ffo_bridge import (
    ProductFfoBridgeResult,
    map_product_attributes_to_ffo,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeResolutionResult,
    KnowledgeResolutionTraceEntry,
)
from app.domain.services.outfit_compatibility import (
    DEFAULT_DIVERSITY_WEIGHT,
    DEFAULT_OUTFIT_SLOTS,
    CompleteLook,
    LookItem,
    LookSlotDefinition,
    assemble_look_combinations,
    catalog_product_to_look_item,
    wardrobe_item_to_look_item,
)

_LEGACY_COMPLETE_LOOKS_MAPPINGS: Mapping[str, str] = MappingProxyType(
    {
        "owner": "Owner/guest isolation for wardrobe_items and wardrobe anchor",
        "request.occasion": "target_occasion fallback when request occasion not overridden",
        "request.request_budget_cap": "max_budget fallback (temporary request cap only)",
        "request.request_budget_currency": "budget_currency fallback (temporary request cap only)",
        "lifestyle.wardrobe_item_ids": "Scoped wardrobe identity cross-check (read-only)",
    }
)


@dataclass(frozen=True)
class CompleteLooksIntegrationTrace:
    """Structured D1.4D trace for Complete Looks composition (separate from product scoring)."""

    decision_task: str
    resolved_personal_fields: Mapping[str, object]
    legacy_field_mappings: Mapping[str, str]
    scoped_catalog_item_ids: tuple[str, ...]
    scoped_wardrobe_item_ids: tuple[str, ...]
    slot_names: tuple[str, ...]
    compatibility_factors: tuple[str, ...]
    budget_currency_behavior: Mapping[str, object]
    knowledge_entries: tuple[KnowledgeResolutionTraceEntry, ...]
    knowledge_consumed_by_evaluator: bool
    unsupported_mappings: tuple[str, ...]
    unresolved_limitations: tuple[str, ...]
    original_resolution_trace: ResolutionTrace

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "resolved_personal_fields",
            _freeze_value(self.resolved_personal_fields),
        )
        object.__setattr__(
            self,
            "legacy_field_mappings",
            _freeze_value(self.legacy_field_mappings),
        )
        object.__setattr__(
            self,
            "budget_currency_behavior",
            _freeze_value(self.budget_currency_behavior),
        )


@dataclass(frozen=True)
class CompleteLooksConsumerResult:
    """Immutable output of the controlled D1.4D Complete Looks consumer."""

    looks: tuple[CompleteLook, ...]
    total_looks: int
    target_occasion: str | None
    target_aesthetic: str | None
    max_budget: float | None
    budget_currency: str | None
    anchor_item: LookItem | None
    is_wardrobe_aware: bool
    slot_definitions: tuple[LookSlotDefinition, ...]
    trace: CompleteLooksIntegrationTrace
    context_result: ContextBuildResult
    knowledge_result: KnowledgeResolutionResult
    limitations: tuple[str, ...] = field(default_factory=tuple)


def _validate_complete_looks_owner_scope(
    ctx: DecisionContext,
    *,
    wardrobe_items: Sequence[WardrobeItemRecord],
    anchor_wardrobe_user_id: UUID | None,
    has_wardrobe_anchor: bool,
) -> UUID | None:
    if not ctx.owner.is_authenticated:
        if has_wardrobe_anchor:
            raise OwnerIsolationError(
                "Guest context cannot anchor a complete look to a wardrobe item"
            )
        if wardrobe_items:
            raise OwnerIsolationError(
                "Guest context cannot receive owner-bound wardrobe_items"
            )
        return None

    owner_id = ctx.owner.owner_id
    if not owner_id:
        raise OwnerIsolationError("Authenticated context requires owner_id")
    owner_uuid = UUID(owner_id)

    if (
        has_wardrobe_anchor
        and anchor_wardrobe_user_id is not None
        and str(anchor_wardrobe_user_id) != owner_id
    ):
        raise OwnerIsolationError(
            f"Owner mismatch in anchor wardrobe item: expected {owner_id}, got {anchor_wardrobe_user_id}"
        )

    for idx, item in enumerate(wardrobe_items):
        item_uid = getattr(item, "user_id", None)
        if item_uid is not None and str(item_uid) != owner_id:
            raise OwnerIsolationError(
                f"Owner mismatch in wardrobe_items[{idx}]: expected {owner_id}, got {item_uid}"
            )
    return owner_uuid


def evaluate_complete_looks_from_combined_input(
    combined_input: CombinedDecisionInput,
    *,
    catalog_candidates_by_slot: Mapping[
        str,
        Sequence[CatalogProductRecord | tuple[CatalogProductRecord, ProductFfoBridgeResult]],
    ],
    wardrobe_items: Sequence[WardrobeItemRecord] = (),
    anchor_slot: str | None = None,
    anchor_item: LookItem | None = None,
    anchor_wardrobe_user_id: UUID | None = None,
    target_occasion: str | None = None,
    target_aesthetic: str | None = None,
    max_budget: float | None = None,
    budget_currency: str | None = None,
    slot_definitions: Sequence[LookSlotDefinition] = DEFAULT_OUTFIT_SLOTS,
    limit: int = 10,
    allow_wardrobe: bool = True,
    diversity_weight: float = DEFAULT_DIVERSITY_WEIGHT,
) -> CompleteLooksConsumerResult:
    """Evaluate Complete Looks from a resolved `CombinedDecisionInput`.

    Pure-domain compatibility integration: does not mutate `combined_input` and
    delegates look assembly, compatibility scoring, budget enforcement, and
    diversity re-ranking to `outfit_compatibility.assemble_look_combinations`.
    """
    if limit < 1:
        raise ValueError("limit must be >= 1")
    effective_max_budget = (
        max_budget
        if max_budget is not None
        else combined_input.context_result.context.request.request_budget_cap
    )
    if effective_max_budget is not None and effective_max_budget < 0:
        raise ValueError("max_budget must be non-negative")

    ctx = combined_input.context_result.context
    w_items = list(wardrobe_items or ())
    has_wardrobe_anchor = anchor_item is not None and anchor_item.source == "wardrobe"
    _validate_complete_looks_owner_scope(
        ctx,
        wardrobe_items=w_items if allow_wardrobe else (),
        anchor_wardrobe_user_id=anchor_wardrobe_user_id,
        has_wardrobe_anchor=has_wardrobe_anchor,
    )

    effective_occasion = (
        target_occasion if target_occasion is not None else ctx.request.occasion
    )
    effective_currency = (
        budget_currency
        if budget_currency is not None
        else (
            ctx.request.request_budget_currency
            if max_budget is None
            else None
        )
    )
    effective_slots = tuple(slot_definitions or DEFAULT_OUTFIT_SLOTS)

    is_wardrobe_enabled = allow_wardrobe and ctx.owner.is_authenticated
    wardrobe_by_cat: dict[str, list[LookItem]] = {}
    scoped_wardrobe_ids: list[str] = []

    if is_wardrobe_enabled:
        for w_rec in w_items:
            scoped_wardrobe_ids.append(str(w_rec.id))
            cat = (w_rec.category or "").strip().lower()
            w_bridge = map_product_attributes_to_ffo(
                {
                    "id": w_rec.id,
                    "title": w_rec.name,
                    "category": w_rec.category,
                    "attributes": {
                        "color": w_rec.color,
                        "material": w_rec.material,
                        "fit": w_rec.fit,
                    },
                }
            )
            wardrobe_by_cat.setdefault(cat, []).append(
                wardrobe_item_to_look_item(w_rec, bridge=w_bridge)
            )

    candidate_pool: dict[str, list[LookItem]] = {}
    scoped_catalog_ids: list[str] = []

    for s_def in effective_slots:
        items_for_slot: list[LookItem] = []
        if is_wardrobe_enabled and s_def.category in wardrobe_by_cat:
            items_for_slot.extend(wardrobe_by_cat[s_def.category])

        raw_slot_cands = catalog_candidates_by_slot.get(s_def.name, ())
        for entry in raw_slot_cands:
            if isinstance(entry, tuple):
                prod, bridge = entry
            else:
                prod = entry
                bridge = map_product_attributes_to_ffo(prod)
            scoped_catalog_ids.append(str(prod.id))
            items_for_slot.append(catalog_product_to_look_item(prod, bridge))
        candidate_pool[s_def.name] = items_for_slot

    assembled = assemble_look_combinations(
        candidate_pool=candidate_pool,
        slot_definitions=effective_slots,
        max_budget=effective_max_budget,
        budget_currency=effective_currency,
        anchor_slot=anchor_slot,
        anchor_item=anchor_item,
        target_occasion=effective_occasion,
        target_aesthetic=target_aesthetic,
        max_combinations=limit,
        diversity_weight=diversity_weight,
    )

    limitations: list[str] = list(combined_input.limitations)
    unsupported: list[str] = []
    if ctx.lifestyle.owner_context.max_budget is not None and max_budget is None:
        unsupported.append("owner_context.max_budget_not_substituted_for_complete_looks_subtotal")
    if ctx.preferences.explicit_style_preferences.preferred_colors:
        unsupported.append("explicit_style_preferences.preferred_colors_not_consumed_by_complete_looks")

    trace = CompleteLooksIntegrationTrace(
        decision_task=combined_input.decision_task,
        resolved_personal_fields={
            "owner_type": "authenticated" if ctx.owner.is_authenticated else "guest",
            "target_occasion": effective_occasion,
            "target_aesthetic": target_aesthetic,
            "allow_wardrobe": is_wardrobe_enabled,
        },
        legacy_field_mappings=_LEGACY_COMPLETE_LOOKS_MAPPINGS,
        scoped_catalog_item_ids=tuple(scoped_catalog_ids),
        scoped_wardrobe_item_ids=tuple(scoped_wardrobe_ids),
        slot_names=tuple(s.name for s in effective_slots),
        compatibility_factors=(
            "category_completeness (0-25)",
            "color_harmony (0-25)",
            "material_consistency (0-20)",
            "style_concept_match (0-15)",
            "silhouette_formality (0-15)",
        ),
        budget_currency_behavior={
            "max_budget": effective_max_budget,
            "budget_currency": effective_currency,
            "wardrobe_item_cost": 0.0,
            "enforces_catalog_subtotal": effective_max_budget is not None,
        },
        knowledge_entries=combined_input.knowledge_result.trace,
        knowledge_consumed_by_evaluator=False,
        unsupported_mappings=tuple(dict.fromkeys(unsupported)),
        unresolved_limitations=tuple(dict.fromkeys(limitations)),
        original_resolution_trace=combined_input.context_result.trace,
    )

    return CompleteLooksConsumerResult(
        looks=tuple(assembled),
        total_looks=len(assembled),
        target_occasion=effective_occasion,
        target_aesthetic=target_aesthetic,
        max_budget=effective_max_budget,
        budget_currency=effective_currency,
        anchor_item=anchor_item,
        is_wardrobe_aware=any(look.is_wardrobe_aware for look in assembled),
        slot_definitions=effective_slots,
        trace=trace,
        context_result=combined_input.context_result,
        knowledge_result=combined_input.knowledge_result,
        limitations=tuple(dict.fromkeys(limitations)),
    )
