"""Shared Internal Decision Composition & Cross-Feature Adapters (D1.4E).

Provides the smallest coherent internal composition boundary across Home,
Discovery, AI Stylist, Wardrobe, and Profile-supplied `ContextBuildResult`
snapshots, reusing the D1.1-D1.4D + D1.4E consumers without modifying
customer-facing production endpoints, scoring weights, or AI prompts.

IMPORTANT:
- Internal / test-only composition boundary.
- Does NOT activate customer traffic for any integrated consumer.
- Does NOT create a global mutable singleton, second User Model, or new
  knowledge repository.
- All 7 K8-K14 production gates remain dormant (`None`).
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from types import MappingProxyType
from typing import TYPE_CHECKING, Any
from uuid import UUID

from app.ai.tools import _format_tips, _safe_subtitle
from app.models.schemas import (
    OutfitComposition,
    OutfitIntelligence,
    SuggestionCard,
)
from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.complete_looks_consumer import (
    CompleteLooksInternalEvaluationResult,
    evaluate_complete_looks_internal,
)
from app.application.grooming_consumer import evaluate_grooming_internal
from app.application.hairstyle_consumer import evaluate_hairstyle_internal
from app.application.look_feed_consumer import (
    LookFeedInternalEvaluationResult,
    evaluate_look_feed_internal,
)
from app.application.outfit_consumer import (
    OutfitInternalEvaluationResult,
    evaluate_outfit_internal,
)
from app.application.product_consumer import (
    ProductInternalEvaluationResult,
    evaluate_product_personalization_internal,
)
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import (
    FeedbackEventRecord,
    ProductFilterCriteria,
    SavedLookRecord,
    WardrobeItemRecord,
    WardrobeItemRepository,
    WearEventRecord,
)
from app.domain.services.context_builder import (
    ContextBuilder,
    ContextBuildResult,
)
from app.domain.services.decision_context import (
    DecisionContext,
    OwnerScope,
    RequestContext,
)
from app.domain.services.grooming_consumer import (
    GroomingConsumerResult,
    GroomingJourney,
)
from app.domain.services.hairstyle_consumer import HairstyleConsumerResult
from app.domain.services.vibe_mapping import (
    resolve_effective_fit,
    resolve_effective_occasions,
    resolve_vibe_attributes,
)
from app.domain.style_preferences import catalog as style_preference_catalog
from app.domain.value_objects import WeatherContext
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

# Provenance values allowed to treat caller-supplied `preferred_item_ids` as
# genuine explicit user-request preferences rather than behavioral/derived IDs.
EXPLICIT_ITEM_ID_PROVENANCES: frozenset[str] = frozenset(
    {"user_request", "explicit_anchor", "explicit_garment_mention"}
)


if TYPE_CHECKING:
    from app.application.contextual_evaluation import ContextualEvaluation
    from app.domain.ports.repositories import WardrobeItemRecord
    from app.domain.services.combined_appearance_evaluation import (
        CombinedAppearanceHarmonyResult,
        CombinedAppearanceRequest,
    )
    from app.domain.services.fashion_evaluation import FashionCandidateInput, FashionEvaluationResult


@dataclass(frozen=True)
class SharedDecisionSession:
    """Immutable per-evaluation shared personal context + task-scoped runner.

    Holds one resolved `ContextBuildResult` (built once from appropriately
    scoped source inputs) and allows each decision task to attach its own
    temporary `RequestContext` without mutating the shared personal snapshot
    or leaking temporary state across tasks.
    """

    base_context_result: ContextBuildResult
    operational_source: KnowledgeSource
    evaluation_time: datetime | None = None
    weather_max_age_seconds: int | None = None
    development_knowledge_documents: tuple[dict[str, Any], ...] | None = None

    def __post_init__(self) -> None:
        if self.development_knowledge_documents is not None and os.environ.get(
            "FANSIVIBE_ENV", "development",
        ).strip().lower() in {"production", "staging"}:
            raise ValueError("development knowledge injection is disabled in production/staging")

    def for_task_request(
        self,
        request_context: RequestContext | None = None,
        *,
        evaluation_time: datetime | None = None,
        weather_max_age_seconds: int | None = None,
    ) -> ContextBuildResult:
        """Return a task-scoped `ContextBuildResult` with freshly resolved request trace.

        Persistent personal `ResolutionTrace` fields are preserved unchanged, while
        any prior `request.*` trace entries are stripped and recomputed for the new
        `request_context` so an old request trace is never presented as evidence
        for a changed request.
        """
        if request_context is None:
            return self.base_context_result
        effective_eval_time = (
            evaluation_time if evaluation_time is not None else self.evaluation_time
        )
        effective_max_age = (
            weather_max_age_seconds
            if weather_max_age_seconds is not None
            else self.weather_max_age_seconds
        )
        preserved_fields = {
            k: v
            for k, v in self.base_context_result.trace.fields.items()
            if not k.startswith("request.")
        }
        resolved_req = ContextBuilder.resolve_request_context(
            request_context,
            evaluation_time=effective_eval_time,
            weather_max_age_seconds=effective_max_age,
            trace_fields=preserved_fields,
        )
        updated_ctx = replace(self.base_context_result.context, request=resolved_req)
        updated_trace = replace(
            self.base_context_result.trace,
            fields=MappingProxyType(preserved_fields),
        )
        return ContextBuildResult(
            context=updated_ctx,
            trace=updated_trace,
        )

    def evaluate_contextual_fashion(
        self,
        candidates: Sequence[FashionCandidateInput],
        *,
        request_context: RequestContext | None = None,
        evaluation_time: datetime | None = None,
        wardrobe_items: Sequence[WardrobeItemRecord] = (),
    ) -> tuple[FashionEvaluationResult, tuple[ContextualEvaluation, ...]]:
        from app.application.contextual_evaluation import evaluate_contextual_fashion_internal

        return evaluate_contextual_fashion_internal(
            self, candidates, request_context=request_context,
            evaluation_time=evaluation_time, wardrobe_items=wardrobe_items,
        )

    def evaluate_contextual_appearance(
        self,
        request: CombinedAppearanceRequest,
        *,
        request_context: RequestContext | None = None,
        evaluation_time: datetime | None = None,
    ) -> tuple[CombinedAppearanceHarmonyResult, tuple[ContextualEvaluation, ...]]:
        from app.application.contextual_evaluation import evaluate_contextual_appearance_internal

        return evaluate_contextual_appearance_internal(
            self, request, request_context=request_context, evaluation_time=evaluation_time,
        )

    def evaluate_hairstyle(
        self,
        *,
        request_context: RequestContext | None = None,
        saved_look_records: Sequence[SavedLookRecord] | None = None,
        corpus_documents: list[dict[str, Any]] | None = None,
        receipt_bundle: ReceiptBundleResult | None = None,
        allow_test_only: bool = False,
        isolated_inspection: bool = False,
        evaluation_time: datetime | None = None,
    ) -> HairstyleConsumerResult:
        return evaluate_hairstyle_internal(
            self.for_task_request(request_context, evaluation_time=evaluation_time),
            operational_source=self.operational_source,
            saved_look_records=saved_look_records,
            corpus_documents=corpus_documents,
            receipt_bundle=receipt_bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            evaluation_time=evaluation_time,
        )

    def evaluate_grooming(
        self,
        *,
        journey: GroomingJourney = "beard",
        requested_beard_style: str = "",
        request_context: RequestContext | None = None,
        saved_look_records: Sequence[SavedLookRecord] | None = None,
        corpus_documents: list[dict[str, Any]] | None = None,
        receipt_bundle: ReceiptBundleResult | None = None,
        allow_test_only: bool = False,
        isolated_inspection: bool = False,
        evaluation_time: datetime | None = None,
    ) -> GroomingConsumerResult:
        return evaluate_grooming_internal(
            self.for_task_request(request_context, evaluation_time=evaluation_time),
            journey=journey,
            requested_beard_style=requested_beard_style,
            operational_source=self.operational_source,
            saved_look_records=saved_look_records,
            corpus_documents=corpus_documents,
            receipt_bundle=receipt_bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            evaluation_time=evaluation_time,
        )

    def evaluate_outfit(
        self,
        *,
        wardrobe_items: Sequence[Any] = (),
        request_context: RequestContext | None = None,
        explicit_occasion: str | None = None,
        explicit_mood: str | None = None,
        explicit_fit: str | None = None,
        explicit_color_palette: str | None = None,
        preferred_item_ids: Sequence[str] | None = None,
        preferred_item_ids_source: str = "explicit",
        preferred_item_ids_provenance: str = "unverified",
        weather_context: WeatherContext | None = None,
        feedback_records: Sequence[FeedbackEventRecord] = (),
        saved_look_records: Sequence[SavedLookRecord] = (),
        wear_records: Sequence[WearEventRecord] = (),
        required_ids: frozenset[str] = frozenset(),
        corpus_documents: list[dict[str, Any]] | None = None,
        receipt_bundle: ReceiptBundleResult | None = None,
        allow_test_only: bool = False,
        isolated_inspection: bool = False,
        evaluation_time: datetime | None = None,
    ) -> OutfitInternalEvaluationResult:
        return evaluate_outfit_with_provenance(
            self.for_task_request(request_context, evaluation_time=evaluation_time),
            wardrobe_items=wardrobe_items,
            explicit_occasion=explicit_occasion,
            explicit_mood=explicit_mood,
            explicit_fit=explicit_fit,
            explicit_color_palette=explicit_color_palette,
            preferred_item_ids=preferred_item_ids,
            preferred_item_ids_source=preferred_item_ids_source,
            preferred_item_ids_provenance=preferred_item_ids_provenance,
            weather_context=weather_context,
            feedback_records=feedback_records,
            saved_look_records=saved_look_records,
            wear_records=wear_records,
            required_ids=required_ids,
            operational_source=self.operational_source,
            corpus_documents=corpus_documents,
            receipt_bundle=receipt_bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            evaluation_time=evaluation_time,
        )

    def evaluate_products(
        self,
        candidate_retrieval: RetrieveProductCandidates,
        *,
        wardrobe_items: Sequence[WardrobeItemRecord] = (),
        request_context: RequestContext | None = None,
        criteria: ProductFilterCriteria | None = None,
        explicit_preferences: Any = None,
        stored_product_preferences: Any = None,
        display_name: str | None = None,
        page: int = 1,
        page_size: int = 20,
        corpus_documents: list[dict[str, Any]] | None = None,
        receipt_bundle: ReceiptBundleResult | None = None,
        allow_test_only: bool = False,
        isolated_inspection: bool = False,
        evaluation_time: datetime | None = None,
        operational_candidates_only: bool = False,
    ) -> ProductInternalEvaluationResult:
        return evaluate_product_personalization_internal(
            self.for_task_request(request_context, evaluation_time=evaluation_time),
            candidate_retrieval,
            wardrobe_items=wardrobe_items,
            criteria=criteria,
            explicit_preferences=explicit_preferences,
            stored_product_preferences=stored_product_preferences,
            display_name=display_name,
            page=page,
            page_size=page_size,
            operational_source=self.operational_source,
            corpus_documents=corpus_documents,
            receipt_bundle=receipt_bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            evaluation_time=evaluation_time,
            operational_candidates_only=operational_candidates_only,
        )

    def evaluate_complete_looks(
        self,
        candidate_retrieval: RetrieveProductCandidates,
        *,
        wardrobe_repo: WardrobeItemRepository | None = None,
        request_context: RequestContext | None = None,
        anchor_wardrobe_item_id: UUID | None = None,
        anchor_product_id: UUID | None = None,
        target_occasion: str | None = None,
        target_aesthetic: str | None = None,
        max_budget: float | None = None,
        budget_currency: str | None = None,
        limit: int = 10,
        allow_wardrobe: bool = True,
        include_synthetic: bool = True,
        corpus_documents: list[dict[str, Any]] | None = None,
        receipt_bundle: ReceiptBundleResult | None = None,
        allow_test_only: bool = False,
        isolated_inspection: bool = False,
        evaluation_time: datetime | None = None,
    ) -> CompleteLooksInternalEvaluationResult:
        return evaluate_complete_looks_internal(
            self.for_task_request(request_context, evaluation_time=evaluation_time),
            candidate_retrieval,
            wardrobe_repo=wardrobe_repo,
            anchor_wardrobe_item_id=anchor_wardrobe_item_id,
            anchor_product_id=anchor_product_id,
            target_occasion=target_occasion,
            target_aesthetic=target_aesthetic,
            max_budget=max_budget,
            budget_currency=budget_currency,
            limit=limit,
            allow_wardrobe=allow_wardrobe,
            include_synthetic=include_synthetic,
            operational_source=self.operational_source,
            corpus_documents=corpus_documents,
            receipt_bundle=receipt_bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            evaluation_time=evaluation_time,
        )

    def evaluate_look_feed(
        self,
        *,
        saved_look_records: Sequence[SavedLookRecord] | None = None,
        cursor: object = None,
        limit: object = None,
        request_context: RequestContext | None = None,
        corpus_documents: list[dict[str, Any]] | None = None,
        receipt_bundle: ReceiptBundleResult | None = None,
        allow_test_only: bool = False,
        isolated_inspection: bool = False,
        evaluation_time: datetime | None = None,
    ) -> LookFeedInternalEvaluationResult:
        return evaluate_look_feed_internal(
            self.for_task_request(request_context, evaluation_time=evaluation_time),
            saved_look_records=saved_look_records,
            cursor=cursor,
            limit=limit,
            operational_source=self.operational_source,
            corpus_documents=corpus_documents,
            receipt_bundle=receipt_bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            evaluation_time=evaluation_time,
        )


def build_shared_decision_session(
    *,
    owner: OwnerScope | None = None,
    operational_source: KnowledgeSource | None = None,
    **builder_kwargs: Any,
) -> SharedDecisionSession:
    """Build a `SharedDecisionSession` once from `ContextBuilder.build`."""
    context_result = ContextBuilder.build(owner=owner, **builder_kwargs)
    source = (
        operational_source if operational_source is not None else CatalogKnowledgeSource()
    )
    return SharedDecisionSession(
        base_context_result=context_result,
        operational_source=source,
        evaluation_time=builder_kwargs.get("evaluation_time"),
        weather_max_age_seconds=builder_kwargs.get("weather_max_age_seconds"),
    )


# ---------------------------------------------------------------------------
# Task K — Provenance-hardened outfit evaluation
# ---------------------------------------------------------------------------


def evaluate_outfit_with_provenance(
    context_result: ContextBuildResult,
    *,
    wardrobe_items: Sequence[Any] = (),
    explicit_occasion: str | None = None,
    explicit_mood: str | None = None,
    explicit_fit: str | None = None,
    explicit_color_palette: str | None = None,
    preferred_item_ids: Sequence[str] | None = None,
    preferred_item_ids_source: str = "explicit",
    preferred_item_ids_provenance: str = "unverified",
    weather_context: WeatherContext | None = None,
    feedback_records: Sequence[FeedbackEventRecord] = (),
    saved_look_records: Sequence[SavedLookRecord] = (),
    wear_records: Sequence[WearEventRecord] = (),
    required_ids: frozenset[str] = frozenset(),
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    evaluation_time: datetime | None = None,
) -> OutfitInternalEvaluationResult:
    """Enforce caller provenance on `preferred_item_ids` before D1.4C evaluation.

    A caller-provided `preferred_item_ids_source="explicit"` string alone does
    not prove arbitrary IDs are genuine explicit preferences when
    `preferred_item_ids_provenance` is not an explicit user-request provenance.
    Under active E7C cutoff or disabled learning, unverified IDs are restricted
    fail-closed (treated as `"saved_outfits"` unless proven explicit).
    """
    effective_source = preferred_item_ids_source
    effective_ids = preferred_item_ids
    learning = context_result.context.history_learning.learning_controls

    if (
        preferred_item_ids
        and preferred_item_ids_source == "explicit"
        and preferred_item_ids_provenance not in EXPLICIT_ITEM_ID_PROVENANCES
    ):
        if not learning.enabled or learning.cutoff is not None:
            effective_source = "saved_outfits"
            effective_ids = None

    return evaluate_outfit_internal(
        context_result,
        wardrobe_items=wardrobe_items,
        explicit_occasion=explicit_occasion,
        explicit_mood=explicit_mood,
        explicit_fit=explicit_fit,
        explicit_color_palette=explicit_color_palette,
        preferred_item_ids=effective_ids,
        preferred_item_ids_source=effective_source,
        weather_context=weather_context,
        feedback_records=feedback_records,
        saved_look_records=saved_look_records,
        wear_records=wear_records,
        required_ids=required_ids,
        operational_source=operational_source,
        corpus_documents=corpus_documents,
        receipt_bundle=receipt_bundle,
        allow_test_only=allow_test_only,
        isolated_inspection=isolated_inspection,
        evaluation_time=evaluation_time,
    )


# ---------------------------------------------------------------------------
# Task C — Home Today's Look internal integration
# ---------------------------------------------------------------------------


def evaluate_home_today_look_internal(
    context_result: ContextBuildResult,
    *,
    wardrobe_items: Sequence[Any] = (),
    explicit_occasion: str | None = None,
    event_code: str | None = None,
    vibe: str | None = None,
    weather_context: WeatherContext | None = None,
    required_ids: frozenset[str] = frozenset(),
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    evaluation_time: datetime | None = None,
) -> OutfitInternalEvaluationResult:
    """Internal Home Today's Look adapter reusing D1.4C outfit consumer."""
    ctx = context_result.context
    effective_vibe = (
        vibe.strip()
        if isinstance(vibe, str) and vibe.strip()
        else ctx.appearance.style_type
    )
    vibe_attrs = resolve_vibe_attributes(effective_vibe)
    primary_occasion, _ = resolve_effective_occasions(
        explicit_occasion=explicit_occasion,
        event_code=event_code or ctx.request.dated_event_type,
        preferred_occasions=list(ctx.preferences.preferred_occasions or ()),
        vibe_attrs=vibe_attrs,
    )
    effective_fit = resolve_effective_fit(
        confirmed_fits=ctx.preferences.preferred_fits or (),
        vibe_attrs=vibe_attrs,
    )
    return evaluate_outfit_internal(
        context_result,
        wardrobe_items=wardrobe_items,
        explicit_occasion=primary_occasion,
        explicit_fit=effective_fit,
        explicit_color_palette=vibe_attrs.preferred_palette if vibe_attrs else None,
        weather_context=weather_context if weather_context is not None else ctx.request.weather,
        required_ids=required_ids,
        operational_source=operational_source,
        corpus_documents=corpus_documents,
        receipt_bundle=receipt_bundle,
        allow_test_only=allow_test_only,
        isolated_inspection=isolated_inspection,
        evaluation_time=evaluation_time,
    )


# ---------------------------------------------------------------------------
# Task E — AI Stylist shared context summary adapter
# ---------------------------------------------------------------------------


def build_ai_stylist_context_summary(
    context: DecisionContext,
    *,
    include_inventory: bool = True,
    wardrobe_names: Sequence[str] = (),
    saved_looks: Sequence[str] = (),
    legacy_dislikes_text: str | None = None,
) -> str:
    """Generate AI Stylist context summary from resolved `DecisionContext`.

    Preserves `_context_summary` format while enforcing:
    - Unknown attributes remain omitted (never fabricated).
    - Unconfirmed inferred appearance attributes are not presented as facts
      (only confirmed/resolved appearance fields are included).
    - Explicit corrections and explicit clears are preserved.
    - Temporary `RequestContext` fields are not merged into durable preferences.
    """
    app = context.appearance
    face_bits = [
        app.face.face_shape,
        app.skin.skin_tone,
        app.body.body_type,
        app.hair.hair_type,
        app.hair.hair_density,
        app.style_type,
    ]
    face_line = (
        "Face/analysis: " + ", ".join(b for b in face_bits if b) + "."
        if any(face_bits)
        else ""
    )

    prefs = context.preferences
    esp = prefs.explicit_style_preferences
    goals_text = context.goals.appearance_goals
    dislikes_text = (
        legacy_dislikes_text
        if legacy_dislikes_text
        else prefs.dislikes_note
    )
    maint_pref = context.lifestyle.maintenance_preference
    pref_bits = [
        goals_text,
        dislikes_text,
        (
            f"Qualitative maintenance preference: {maint_pref}"
            if maint_pref
            else None
        ),
    ]
    preference_line = (
        "Profile preferences: " + ", ".join(b for b in pref_bits if b) + "."
        if any(pref_bits)
        else ""
    )

    labels = style_preference_catalog()
    style_bits: list[str] = []
    for ctx_attr, catalog_key, label in (
        ("preferred_aesthetics", "preferredAesthetics", "Preferred aesthetics"),
        ("disliked_aesthetics", "dislikedAesthetics", "Disliked aesthetics"),
        ("preferred_colors", "preferredColors", "Preferred colors"),
        ("disliked_colors", "dislikedColors", "Disliked colors"),
        ("preferred_materials", "preferredMaterials", "Preferred materials"),
        ("excluded_materials", "excludedMaterials", "Excluded materials"),
    ):
        values = getattr(esp, ctx_attr, ()) or ()
        options = labels.get(catalog_key, {})
        named = [options[v] for v in values if v in options]
        if named:
            style_bits.append(f"{label}: {', '.join(named)}.")
    if style_bits:
        preference_line = " ".join(
            part for part in (preference_line, *style_bits) if part
        )

    lines: list[str] = [face_line, preference_line]
    if include_inventory:
        w_names = list(wardrobe_names[:12])
        wardrobe_line = (
            "Wardrobe: " + ", ".join(w_names) + "."
            if w_names
            else "Wardrobe: empty."
        )
        looks_list = list(saved_looks) or list(context.history_learning.saved_look_ids or ())
        looks_line = (
            "Saved looks: " + ", ".join(looks_list) + "." if looks_list else ""
        )
        lines.extend((wardrobe_line, looks_line))

    owner_ctx = context.lifestyle.owner_context
    lifestyle_dict = owner_ctx.lifestyle_labels()
    if lifestyle_dict:
        lines.append(
            "Usual lifestyle (user-authored data): " + json.dumps(lifestyle_dict)
        )
    if any(
        v is not None
        for v in (owner_ctx.min_budget, owner_ctx.max_budget, owner_ctx.budget_currency)
    ):
        lines.append(
            "General shopping budget (user-authored context): "
            + json.dumps(
                {
                    "minimum": owner_ctx.min_budget,
                    "maximum": owner_ctx.max_budget,
                    "currency": owner_ctx.budget_currency or "unknown",
                }
            )
        )
    if owner_ctx.daily_styling_minutes is not None:
        lines.append(
            f"Daily styling: {owner_ctx.daily_styling_minutes} minutes per day."
        )
    if owner_ctx.weekly_maintenance_minutes is not None:
        lines.append(
            f"Recurring upkeep: {owner_ctx.weekly_maintenance_minutes} minutes per week."
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Task F — AI Stylist deterministic tool delegation adapters
# ---------------------------------------------------------------------------


def recommend_hairstyle_cards_internal(
    context_result: ContextBuildResult,
    *,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    operational_source: KnowledgeSource | None = None,
) -> tuple[list[SuggestionCard], HairstyleConsumerResult]:
    """Delegate AI Stylist hairstyle tool evaluation to D1.4A consumer."""
    consumer_res = evaluate_hairstyle_internal(
        context_result,
        operational_source=operational_source,
        saved_look_records=saved_look_records,
    )
    raw_face = context_result.context.appearance.face.face_shape or ""
    top = consumer_res.recommendation.top
    cards = [
        SuggestionCard(
            kind="hairstyle",
            title=top.name,
            subtitle=_safe_subtitle(
                list(top.reasons),
                top.description,
                raw_face,
                "Versatile style that works across various face proportions. Add a face scan to personalize.",
            ),
            score=int(round(top.matchScore * 100)),
            items=_format_tips(top.stylingTips),
            action="open_hairstyle",
        )
    ]
    if consumer_res.recommendation.alternatives:
        alt = consumer_res.recommendation.alternatives[0]
        cards.append(
            SuggestionCard(
                kind="hairstyle",
                title=alt.name,
                subtitle=_safe_subtitle(
                    list(alt.reasons),
                    alt.description,
                    raw_face,
                    "Alternative versatile style. Add a face scan to see personalized fit.",
                ),
                score=int(round(alt.matchScore * 100)),
                items=_format_tips(alt.stylingTips),
                action="open_hairstyle",
            )
        )
    return cards, consumer_res


def recommend_grooming_cards_internal(
    context_result: ContextBuildResult,
    *,
    journey: GroomingJourney = "beard",
    requested_beard_style: str = "",
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    operational_source: KnowledgeSource | None = None,
) -> tuple[list[SuggestionCard], GroomingConsumerResult]:
    """Delegate AI Stylist grooming tool evaluation to D1.4B consumer."""
    consumer_res = evaluate_grooming_internal(
        context_result,
        journey=journey,
        requested_beard_style=requested_beard_style,
        operational_source=operational_source,
        saved_look_records=saved_look_records,
    )
    raw_face = context_result.context.appearance.face.face_shape or ""
    top = consumer_res.recommendation.top
    cards = [
        SuggestionCard(
            kind="grooming",
            title=top.name,
            subtitle=_safe_subtitle(
                list(top.reasons),
                top.description,
                raw_face,
                "Versatile grooming style with clean defined lines. Add a face scan to personalize.",
            ),
            score=int(round(top.matchScore * 100)),
            items=_format_tips(top.stylingTips),
            action="open_grooming",
        )
    ]
    if consumer_res.recommendation.alternatives:
        alt = consumer_res.recommendation.alternatives[0]
        cards.append(
            SuggestionCard(
                kind="grooming",
                title=alt.name,
                subtitle=_safe_subtitle(
                    list(alt.reasons),
                    alt.description,
                    raw_face,
                    "Alternative grooming option with minimal daily maintenance.",
                ),
                score=int(round(alt.matchScore * 100)),
                items=_format_tips(alt.stylingTips),
                action="open_grooming",
            )
        )
    return cards, consumer_res


def recommend_outfit_cards_internal(
    context_result: ContextBuildResult,
    *,
    wardrobe_items: Sequence[Any] = (),
    explicit_occasion: str | None = None,
    explicit_mood: str | None = None,
    explicit_fit: str | None = None,
    explicit_color_palette: str | None = None,
    preferred_item_ids: Sequence[str] | None = None,
    preferred_item_ids_provenance: str = "user_request",
    weather_context: WeatherContext | None = None,
    operational_source: KnowledgeSource | None = None,
) -> tuple[list[SuggestionCard], OutfitIntelligence | None, OutfitInternalEvaluationResult]:
    """Delegate AI Stylist outfit tool evaluation to D1.4C consumer."""
    eval_res = evaluate_outfit_with_provenance(
        context_result,
        wardrobe_items=wardrobe_items,
        explicit_occasion=explicit_occasion,
        explicit_mood=explicit_mood,
        explicit_fit=explicit_fit,
        explicit_color_palette=explicit_color_palette,
        preferred_item_ids=preferred_item_ids,
        preferred_item_ids_source="explicit",
        preferred_item_ids_provenance=preferred_item_ids_provenance,
        weather_context=weather_context,
        operational_source=operational_source,
    )
    rec = eval_res.recommendation
    if rec is None:
        return [], None, eval_res

    card_score = int(round(rec.match_score * 100))
    card_subtitle = (
        ". ".join(r.rstrip(".") for r in rec.reasons[:2]) + "."
        if rec.reasons
        else (rec.occasion_match or "Assembled for your outfit.")
    )
    items = [f"{c.name} - {c.category.title()}" for c in rec.components]
    card = SuggestionCard(
        kind="outfit",
        title=rec.title,
        subtitle=card_subtitle,
        score=card_score,
        items=items,
        action="open_outfit",
    )
    comp = OutfitComposition(
        topIds=[c.id for c in rec.components if c.category.lower() in ("top", "tops", "shirt", "shirts")],
        bottomIds=[c.id for c in rec.components if c.category.lower() in ("bottom", "bottoms", "pants", "trousers", "jeans")],
        outerwearIds=[c.id for c in rec.components if c.category.lower() in ("outerwear", "jacket", "jackets", "blazer", "coat")],
        footwearIds=[c.id for c in rec.components if c.category.lower() in ("footwear", "shoes", "shoe", "sneakers", "boots", "loafers")],
        accessoryIds=[c.id for c in rec.components if c.category.lower() in ("accessory", "accessories", "hat", "belt", "watch", "tie", "scarf")],
        styleScore=0,
    )
    oi = OutfitIntelligence(
        selectedItemIds=[c.id for c in rec.components],
        outfitComposition=comp,
        occasion=eval_res.consumer_result.resolved_occasion or "",
        stylingRationale=card_subtitle,
        compatibilityRationale=rec.color_harmony or rec.body_fit or "",
        confidence=round(rec.match_score, 2),
        explanation=rec.reasons[0] if rec.reasons else (rec.occasion_match or ""),
        dataAvailability="full" if len(rec.components) >= 4 else "partial",
        matchScore=card_score,
        status="success",
    )
    return [card], oi, eval_res


# ---------------------------------------------------------------------------
# Task O — Cross-feature trace consolidation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CrossFeatureTraceRecord:
    """Minimal common comparison record across feature integration traces."""

    customer_feature: str
    decision_task: str
    context_source: str
    owner_scope_label: str
    is_authenticated: bool
    resolved_field_keys: tuple[str, ...]
    adapted_fields: tuple[str, ...]
    consumed_fields: tuple[str, ...]
    unconsumed_fields: tuple[str, ...]
    eligible_behavioral_inputs: tuple[str, ...]
    knowledge_available_count: int
    knowledge_eligible_count: int
    knowledge_consumed_by_evaluator: bool
    unresolved_policies: tuple[str, ...]
    limitations: tuple[str, ...]
    resolution_trace_field_count: int


def summarize_consumer_trace(
    customer_feature: str,
    context_result: ContextBuildResult,
    consumer_result: Any,
    *,
    context_source: str = "ContextBuilder",
) -> CrossFeatureTraceRecord:
    """Summarize any D1.4A-D1.4E consumer trace into a common comparison record."""
    trace = consumer_result.trace
    owner = context_result.context.owner
    owner_label = "authenticated" if owner.is_authenticated else "guest"
    res_trace = context_result.trace

    adapted = tuple(getattr(trace, "adapted_fields", ()) or ())
    consumed = tuple(getattr(trace, "consumed_fields", ()) or ())
    unconsumed = tuple(getattr(trace, "unconsumed_fields", ()) or ())
    behavioral = tuple(getattr(trace, "eligible_behavioral_inputs", ()) or ())
    limitations = tuple(
        getattr(trace, "limitations", None)
        or getattr(trace, "unresolved_limitations", None)
        or getattr(consumer_result, "limitations", ())
        or ()
    )
    unresolved = tuple(getattr(trace, "unresolved_policies", ()) or ())

    k_entries = getattr(trace, "knowledge_entries", None)
    if k_entries is not None:
        k_avail = len(k_entries)
        k_elig = sum(1 for e in k_entries if getattr(e, "eligible", False))
        k_consumed = any(getattr(e, "consumed_by_evaluator", False) for e in k_entries)
    else:
        k_avail = int(getattr(trace, "knowledge_available_count", 0))
        k_elig = int(getattr(trace, "knowledge_eligible_count", 0))
        k_consumed = bool(getattr(trace, "knowledge_consumed_by_evaluator", False))

    return CrossFeatureTraceRecord(
        customer_feature=customer_feature,
        decision_task=str(getattr(trace, "decision_task", "")),
        context_source=context_source,
        owner_scope_label=owner_label,
        is_authenticated=owner.is_authenticated,
        resolved_field_keys=tuple(sorted(res_trace.fields.keys())),
        adapted_fields=adapted,
        consumed_fields=consumed,
        unconsumed_fields=unconsumed,
        eligible_behavioral_inputs=behavioral,
        knowledge_available_count=k_avail,
        knowledge_eligible_count=k_elig,
        knowledge_consumed_by_evaluator=k_consumed,
        unresolved_policies=unresolved,
        limitations=limitations,
        resolution_trace_field_count=len(res_trace.fields),
    )
