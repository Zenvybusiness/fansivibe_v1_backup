"""Controlled Product Personalization Consumer Integration for Module 4 (D1.4D).

Pure-domain compatibility integration (BA-3: no FastAPI, no SQLAlchemy, no HTTP,
no DB/file I/O, no environment reads, no hidden wall-clock calls, and no imports
from `app.application` or `app.infrastructure`).

Connects `CombinedDecisionInput` (D1.1 `DecisionContext` + D1.2 `ContextBuilder`
+ D1.3 `KnowledgeResolver`) and caller-supplied scoped catalog/wardrobe records
to the existing deterministic `personalization` pipeline
(`filter_candidate` -> `score_product_candidate` -> `rank_personalized_candidates`)
without altering scoring weights, eligibility rules, availability semantics,
budget precedence, or operational catalog behavior.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any
from uuid import UUID

from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    CatalogProductRecord,
    ProductFilterCriteria,
    WardrobeItemRecord,
)
from app.domain.services.candidate_filters import (
    filter_candidate,
    validate_criteria,
    validate_pagination,
)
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
from app.domain.services.personalization import (
    PersonalizationPreferences,
    RankedCandidate,
    UserPersonalizationContext,
    WardrobeAffinityContext,
    build_wardrobe_affinity_context,
    normalize_preferences,
    rank_personalized_candidates,
)
from app.domain.style_preferences import ExplicitStylePreferences

_LEGACY_PRODUCT_FIELD_MAPPINGS: Mapping[str, str] = MappingProxyType(
    {
        "appearance.style_type": "UserPersonalizationContext.style_profile['style_type']",
        "preferences.style_type": "UserPersonalizationContext.style_profile['style_type'] (fallback)",
        "preferences.explicit_style_preferences.preferred_colors": "PersonalizationPreferences.preferred_colors",
        "preferences.explicit_style_preferences.disliked_colors": "PersonalizationPreferences.disliked_colors (unconsumed)",
        "preferences.explicit_style_preferences.preferred_materials": "PersonalizationPreferences.preferred_materials",
        "preferences.explicit_style_preferences.excluded_materials": "PersonalizationPreferences.excluded_materials (unconsumed)",
        "preferences.explicit_style_preferences.preferred_aesthetics": "PersonalizationPreferences.preferred_aesthetics",
        "preferences.explicit_style_preferences.disliked_aesthetics": "PersonalizationPreferences.disliked_aesthetics (reason-only)",
        "preferences.preferred_fits": "PersonalizationPreferences.preferred_fits",
        "preferences.preferred_occasions": "PersonalizationPreferences.preferred_occasions",
        "history_learning.learning_controls": "LearningControls.allows_undated -> build_wardrobe_affinity_context(include_inferred)",
        "lifestyle.wardrobe_item_ids": "Scoped wardrobe identity cross-check (read-only)",
    }
)


@dataclass(frozen=True)
class ProductIntegrationTrace:
    """Structured D1.4D consumption trace for one product personalization run."""

    decision_task: str
    resolved_personal_fields: Mapping[str, object]
    legacy_field_mappings: Mapping[str, str]
    scoped_candidate_ids: tuple[str, ...]
    scoped_wardrobe_item_ids: tuple[str, ...]
    wardrobe_item_count: int
    consumed_fields: tuple[str, ...]
    eligibility_factors: tuple[str, ...]
    score_components: tuple[str, ...]
    ranking_factors: tuple[str, ...]
    learning_signal_eligibility: Mapping[str, object]
    budget_currency_behavior: Mapping[str, object]
    explanation_factors: tuple[str, ...]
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
            "learning_signal_eligibility",
            _freeze_value(self.learning_signal_eligibility),
        )
        object.__setattr__(
            self,
            "budget_currency_behavior",
            _freeze_value(self.budget_currency_behavior),
        )


@dataclass(frozen=True)
class ProductConsumerResult:
    """Immutable output of the controlled D1.4D product personalization consumer."""

    items: tuple[RankedCandidate, ...]
    total_count: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool
    applied_context: UserPersonalizationContext
    applied_criteria: ProductFilterCriteria
    excluded_candidate_ids: tuple[str, ...]
    trace: ProductIntegrationTrace
    context_result: ContextBuildResult
    knowledge_result: KnowledgeResolutionResult
    limitations: tuple[str, ...] = field(default_factory=tuple)


def _validate_owner_scope(
    ctx: DecisionContext,
    *,
    wardrobe_items: Sequence[WardrobeItemRecord],
) -> UUID | None:
    """Enforce owner/guest isolation across all supplied wardrobe records.

    Public catalog candidates are not owner-bound and are permitted for both
    authenticated and guest contexts.
    """
    if not ctx.owner.is_authenticated:
        for idx, item in enumerate(wardrobe_items):
            item_uid = getattr(item, "user_id", None)
            if item_uid is not None:
                raise OwnerIsolationError(
                    f"Guest context cannot receive owner-bound wardrobe_items[{idx}] ({item_uid})"
                )
        if wardrobe_items:
            raise OwnerIsolationError("Guest context cannot receive wardrobe_items")
        return None

    owner_id = ctx.owner.owner_id
    if not owner_id:
        raise OwnerIsolationError("Authenticated context requires owner_id")
    owner_uuid = UUID(owner_id)

    for idx, item in enumerate(wardrobe_items):
        item_uid = getattr(item, "user_id", None)
        if item_uid is not None and str(item_uid) != owner_id:
            raise OwnerIsolationError(
                f"Owner mismatch in wardrobe_items[{idx}]: expected {owner_id}, got {item_uid}"
            )
    return owner_uuid


def _merge_explicit_with_stored(
    ctx: DecisionContext,
    *,
    explicit_prefs: PersonalizationPreferences | None,
    explicit_style: ExplicitStylePreferences | None,
    stored_product_prefs: PersonalizationPreferences | None,
) -> PersonalizationPreferences:
    """Merge resolved DecisionContext preferences with optional request overrides.

    Preserves E5A explicit-clear semantics: when an E5A group on
    `DecisionContext` is an empty tuple `()`, it must not fall back to
    legacy `stored_product_prefs`.
    """
    e5a = ctx.preferences.explicit_style_preferences
    stored = stored_product_prefs or PersonalizationPreferences()

    stored_colors = (
        e5a.preferred_colors
        if e5a.preferred_colors is not None
        else stored.preferred_colors
    )
    stored_disliked_colors = (
        e5a.disliked_colors
        if e5a.disliked_colors is not None
        else stored.disliked_colors
    )
    stored_materials = (
        e5a.preferred_materials
        if e5a.preferred_materials is not None
        else stored.preferred_materials
    )
    stored_excluded_materials = (
        e5a.excluded_materials
        if e5a.excluded_materials is not None
        else stored.excluded_materials
    )
    stored_aesthetics = (
        e5a.preferred_aesthetics
        if e5a.preferred_aesthetics is not None
        else stored.preferred_aesthetics
    )
    stored_disliked_aesthetics = (
        e5a.disliked_aesthetics
        if e5a.disliked_aesthetics is not None
        else stored.disliked_aesthetics
    )
    stored_fits = (
        ctx.preferences.preferred_fits
        if ctx.preferences.preferred_fits is not None
        else stored.preferred_fits
    )
    stored_occasions = (
        ctx.preferences.preferred_occasions
        if ctx.preferences.preferred_occasions is not None
        else stored.preferred_occasions
    )

    return PersonalizationPreferences(
        preferred_categories=(
            explicit_prefs.preferred_categories
            if (explicit_prefs and explicit_prefs.preferred_categories)
            else stored.preferred_categories
        ),
        excluded_categories=(
            explicit_prefs.excluded_categories
            if (explicit_prefs and explicit_prefs.excluded_categories)
            else stored.excluded_categories
        ),
        preferred_brands=(
            explicit_prefs.preferred_brands
            if (explicit_prefs and explicit_prefs.preferred_brands)
            else stored.preferred_brands
        ),
        excluded_brands=(
            explicit_prefs.excluded_brands
            if (explicit_prefs and explicit_prefs.excluded_brands)
            else stored.excluded_brands
        ),
        preferred_colors=(
            explicit_prefs.preferred_colors
            if (explicit_prefs and explicit_prefs.preferred_colors)
            else stored_colors
        ),
        disliked_colors=(
            explicit_prefs.disliked_colors
            if (explicit_prefs and explicit_prefs.disliked_colors)
            else stored_disliked_colors
        ),
        preferred_materials=(
            explicit_prefs.preferred_materials
            if (explicit_prefs and explicit_prefs.preferred_materials)
            else stored_materials
        ),
        excluded_materials=(
            explicit_prefs.excluded_materials
            if (explicit_prefs and explicit_prefs.excluded_materials)
            else stored_excluded_materials
        ),
        preferred_fits=(
            explicit_prefs.preferred_fits
            if (explicit_prefs and explicit_prefs.preferred_fits)
            else stored_fits
        ),
        preferred_silhouettes=(
            explicit_prefs.preferred_silhouettes
            if (explicit_prefs and explicit_prefs.preferred_silhouettes)
            else stored.preferred_silhouettes
        ),
        preferred_occasions=(
            explicit_prefs.preferred_occasions
            if (explicit_prefs and explicit_prefs.preferred_occasions)
            else stored_occasions
        ),
        preferred_aesthetics=(
            explicit_style.preferred_aesthetics
            if (explicit_style is not None and explicit_style.preferred_aesthetics is not None)
            else (
                explicit_prefs.preferred_aesthetics
                if (explicit_prefs and explicit_prefs.preferred_aesthetics)
                else stored_aesthetics
            )
        ),
        disliked_aesthetics=(
            explicit_style.disliked_aesthetics
            if (explicit_style is not None and explicit_style.disliked_aesthetics is not None)
            else (
                explicit_prefs.disliked_aesthetics
                if (explicit_prefs and explicit_prefs.disliked_aesthetics)
                else stored_disliked_aesthetics
            )
        ),
        max_price=(
            explicit_prefs.max_price
            if (explicit_prefs and explicit_prefs.max_price is not None)
            else stored.max_price
        ),
        min_price=(
            explicit_prefs.min_price
            if (explicit_prefs and explicit_prefs.min_price is not None)
            else stored.min_price
        ),
        currency=(
            explicit_prefs.currency
            if (explicit_prefs and explicit_prefs.currency is not None)
            else stored.currency
        ),
    )


def evaluate_product_personalization_from_combined_input(
    combined_input: CombinedDecisionInput,
    *,
    candidates: Sequence[
        CatalogProductRecord | tuple[CatalogProductRecord, ProductFfoBridgeResult]
    ],
    wardrobe_items: Sequence[WardrobeItemRecord] = (),
    criteria: ProductFilterCriteria | None = None,
    explicit_preferences: PersonalizationPreferences | Mapping[str, Any] | None = None,
    stored_product_preferences: PersonalizationPreferences | Mapping[str, Any] | None = None,
    display_name: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> ProductConsumerResult:
    """Evaluate product personalization from a resolved `CombinedDecisionInput`.

    Pure-domain compatibility integration: does not fetch repositories, does
    not mutate `combined_input`, and delegates hard filtering, scoring, and
    ranking to `candidate_filters.filter_candidate` and
    `personalization.rank_personalized_candidates`.
    """
    validate_pagination(page, page_size)

    ctx = combined_input.context_result.context
    w_items = list(wardrobe_items or ())
    owner_uuid = _validate_owner_scope(ctx, wardrobe_items=w_items)

    learning: LearningControls = ctx.history_learning.learning_controls
    limitations: list[str] = list(combined_input.limitations)
    unsupported: list[str] = []

    explicit_style = (
        ExplicitStylePreferences.from_preferences(explicit_preferences)
        if isinstance(explicit_preferences, Mapping)
        else None
    )
    explicit_prefs = (
        normalize_preferences(explicit_preferences)
        if isinstance(explicit_preferences, Mapping)
        else explicit_preferences
    )
    stored_prod_prefs = (
        normalize_preferences(stored_product_preferences)
        if isinstance(stored_product_preferences, Mapping)
        else stored_product_preferences
    )

    if not ctx.owner.is_authenticated:
        user_context = UserPersonalizationContext(
            user_id=None,
            is_guest=True,
            display_name=None,
            style_profile={},
            preferences=explicit_prefs or PersonalizationPreferences(),
            wardrobe_context=WardrobeAffinityContext(has_wardrobe=False),
        )
    else:
        style_type = ctx.appearance.style_type or ctx.preferences.style_type
        style_profile: dict[str, Any] = (
            {"style_type": style_type} if style_type else {}
        )
        effective_prefs = _merge_explicit_with_stored(
            ctx,
            explicit_prefs=explicit_prefs,
            explicit_style=explicit_style,
            stored_product_prefs=stored_prod_prefs,
        )
        wardrobe_affinity = build_wardrobe_affinity_context(
            w_items,
            include_inferred=learning.allows_undated,
        )
        user_context = UserPersonalizationContext(
            user_id=owner_uuid,
            is_guest=False,
            display_name=display_name,
            style_profile=style_profile,
            preferences=effective_prefs,
            wardrobe_context=wardrobe_affinity,
        )

    # Build hard filter criteria identically to PersonalizeForYou.__call__
    user_prefs = user_context.preferences
    hard_criteria = ProductFilterCriteria(
        categories=criteria.categories if criteria else None,
        exclude_categories=(
            criteria.exclude_categories
            if (criteria and criteria.exclude_categories)
            else (user_prefs.excluded_categories if user_prefs.excluded_categories else None)
        ),
        subcategories=criteria.subcategories if criteria else None,
        exclude_subcategories=criteria.exclude_subcategories if criteria else None,
        brands=criteria.brands if criteria else None,
        exclude_brands=(
            criteria.exclude_brands
            if (criteria and criteria.exclude_brands)
            else (user_prefs.excluded_brands if user_prefs.excluded_brands else None)
        ),
        min_price=(
            criteria.min_price
            if (criteria and criteria.min_price is not None)
            else user_prefs.min_price
        ),
        max_price=(
            criteria.max_price
            if (criteria and criteria.max_price is not None)
            else user_prefs.max_price
        ),
        currency=(
            criteria.currency
            if (criteria and criteria.currency is not None)
            else user_prefs.currency
        ),
        materials=criteria.materials if criteria else None,
        colors=criteria.colors if criteria else None,
        fits=criteria.fits if criteria else None,
        silhouettes=criteria.silhouettes if criteria else None,
        in_stock_only=criteria.in_stock_only if criteria else None,
        include_synthetic=criteria.include_synthetic if criteria else True,
        has_price=criteria.has_price if criteria else None,
        has_images=criteria.has_images if criteria else None,
        ffo_concepts=criteria.ffo_concepts if criteria else None,
        q=criteria.q if criteria else None,
    )
    validate_criteria(hard_criteria)

    # Normalize candidate pairs and apply hard eligibility filters
    eligible_pairs: list[tuple[CatalogProductRecord, ProductFfoBridgeResult]] = []
    excluded_ids: list[str] = []
    scoped_candidate_ids: list[str] = []

    for entry in candidates:
        if isinstance(entry, tuple):
            product, bridge = entry
        else:
            product = entry
            bridge = map_product_attributes_to_ffo(product)
        scoped_candidate_ids.append(str(product.id))
        if filter_candidate(product, hard_criteria, bridge):
            eligible_pairs.append((product, bridge))
        else:
            excluded_ids.append(str(product.id))

    ranked = rank_personalized_candidates(eligible_pairs, user_context)

    total_count = len(ranked)
    total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 0
    offset = (page - 1) * page_size
    items_slice = tuple(ranked[offset : offset + page_size])
    has_next = (page * page_size) < total_count
    has_prev = page > 1 and total_count > 0

    # Document represented-but-unconsumed fields transparently
    if user_prefs.disliked_colors:
        unsupported.append("explicit_style_preferences.disliked_colors_not_consumed_by_product_evaluator")
    if user_prefs.excluded_materials:
        unsupported.append("explicit_style_preferences.excluded_materials_not_consumed_by_product_evaluator")
    if ctx.preferences.preferred_patterns or ctx.preferences.disliked_patterns:
        unsupported.append("g4.patterns_not_consumed_by_product_evaluator")
    if ctx.preferences.preferred_garment_categories or ctx.preferences.excluded_garment_categories:
        unsupported.append("g4.garment_categories_not_consumed_by_product_evaluator")
    if ctx.lifestyle.owner_context.max_budget is not None and user_prefs.max_price is None:
        unsupported.append("owner_context.max_budget_distinct_from_preferences.max_price")
    if ctx.request.request_budget_cap is not None:
        unsupported.append("request.request_budget_cap_not_read_by_product_evaluator")
    if ctx.appearance.skin.skin_tone is not None:
        unsupported.append("appearance.skin.skin_tone_not_consumed_by_product_evaluator")
    if ctx.appearance.body.body_type is not None:
        unsupported.append("appearance.body.body_type_not_consumed_by_product_evaluator")
    if ctx.lifestyle.clothing_sizes is not None:
        unsupported.append("lifestyle.clothing_sizes_not_consumed_by_product_evaluator")
    if ctx.goals.structured_goals or ctx.goals.appearance_goals:
        unsupported.append("goals_not_consumed_by_product_evaluator")

    consumed_fields: list[str] = []
    if user_prefs.preferred_categories:
        consumed_fields.append("preferences.preferred_categories")
    if user_prefs.preferred_brands:
        consumed_fields.append("preferences.preferred_brands")
    if user_prefs.preferred_colors:
        consumed_fields.append("preferences.preferred_colors")
    if user_prefs.preferred_materials:
        consumed_fields.append("preferences.preferred_materials")
    if user_prefs.preferred_fits:
        consumed_fields.append("preferences.preferred_fits")
    if user_prefs.preferred_silhouettes:
        consumed_fields.append("preferences.preferred_silhouettes")
    if user_prefs.preferred_aesthetics:
        consumed_fields.append("preferences.preferred_aesthetics")
    if user_prefs.disliked_aesthetics:
        consumed_fields.append("preferences.disliked_aesthetics (reason_only)")
    if user_prefs.preferred_occasions:
        consumed_fields.append("preferences.preferred_occasions")
    if user_context.style_profile.get("style_type"):
        consumed_fields.append("style_profile.style_type")
    if user_context.wardrobe_context.has_wardrobe:
        consumed_fields.append("wardrobe_items")
        if learning.allows_undated:
            consumed_fields.append("wardrobe_context.inferred_colors")
    if user_prefs.max_price is not None:
        consumed_fields.append("preferences.max_price")
    if user_prefs.currency is not None:
        consumed_fields.append("preferences.currency")

    eligibility_factors: list[str] = ["filter_candidate"]
    if hard_criteria.exclude_categories:
        eligibility_factors.append("exclude_categories")
    if hard_criteria.exclude_brands:
        eligibility_factors.append("exclude_brands")
    if hard_criteria.min_price is not None:
        eligibility_factors.append("min_price")
    if hard_criteria.max_price is not None:
        eligibility_factors.append("max_price")
    if hard_criteria.currency is not None:
        eligibility_factors.append("currency")
    if hard_criteria.in_stock_only is not None:
        eligibility_factors.append("in_stock_only")

    trace = ProductIntegrationTrace(
        decision_task=combined_input.decision_task,
        resolved_personal_fields={
            "owner_type": "authenticated" if ctx.owner.is_authenticated else "guest",
            "style_type": user_context.style_profile.get("style_type"),
            "preferred_colors": user_prefs.preferred_colors,
            "preferred_materials": user_prefs.preferred_materials,
            "preferred_aesthetics": user_prefs.preferred_aesthetics,
            "disliked_aesthetics": user_prefs.disliked_aesthetics,
            "preferred_fits": user_prefs.preferred_fits,
            "preferred_occasions": user_prefs.preferred_occasions,
            "preferred_categories": user_prefs.preferred_categories,
            "preferred_brands": user_prefs.preferred_brands,
            "preferred_silhouettes": user_prefs.preferred_silhouettes,
            "max_price": user_prefs.max_price,
            "min_price": user_prefs.min_price,
            "currency": user_prefs.currency,
        },
        legacy_field_mappings=_LEGACY_PRODUCT_FIELD_MAPPINGS,
        scoped_candidate_ids=tuple(scoped_candidate_ids),
        scoped_wardrobe_item_ids=tuple(str(getattr(w, "id")) for w in w_items),
        wardrobe_item_count=len(w_items),
        consumed_fields=tuple(consumed_fields),
        eligibility_factors=tuple(eligibility_factors),
        score_components=(
            "preference_match (0-40)",
            "style_profile_match (0-25)",
            "wardrobe_complementarity (0-20)",
            "budget_availability (0-15)",
        ),
        ranking_factors=("total_score desc", "created_at desc", "product_id asc"),
        learning_signal_eligibility={
            "enabled": learning.enabled,
            "cutoff": learning.cutoff.isoformat() if learning.cutoff is not None else None,
            "allows_undated_wardrobe_affinity": learning.allows_undated,
            "wardrobe_frequent_colors_count": len(user_context.wardrobe_context.frequent_colors),
            "wardrobe_favorite_colors_count": len(user_context.wardrobe_context.favorite_colors),
        },
        budget_currency_behavior={
            "hard_min_price": hard_criteria.min_price,
            "hard_max_price": hard_criteria.max_price,
            "hard_currency": hard_criteria.currency,
            "scoring_max_price": user_prefs.max_price,
            "scoring_currency": user_prefs.currency,
            "owner_context_max_budget_unused": ctx.lifestyle.owner_context.max_budget,
            "request_budget_cap_unused": ctx.request.request_budget_cap,
        },
        explanation_factors=(
            "breakdown.match_reasons",
            "breakdown.neutral_dimensions",
            "product.price",
            "product.availability",
        ),
        knowledge_entries=combined_input.knowledge_result.trace,
        knowledge_consumed_by_evaluator=False,
        unsupported_mappings=tuple(dict.fromkeys(unsupported)),
        unresolved_limitations=tuple(dict.fromkeys(limitations)),
        original_resolution_trace=combined_input.context_result.trace,
    )

    return ProductConsumerResult(
        items=items_slice,
        total_count=total_count,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=has_next,
        has_prev=has_prev,
        applied_context=user_context,
        applied_criteria=hard_criteria,
        excluded_candidate_ids=tuple(excluded_ids),
        trace=trace,
        context_result=combined_input.context_result,
        knowledge_result=combined_input.knowledge_result,
        limitations=tuple(dict.fromkeys(limitations)),
    )
