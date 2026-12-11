"""Controlled Outfit and Wardrobe Consumer Integration for Module 4 (D1.4C).

Pure-domain compatibility integration (BA-3: no FastAPI, no SQLAlchemy, no HTTP,
no DB/file I/O, no environment reads, no hidden wall-clock calls, and no imports
from `app.application` or `app.infrastructure`).

Connects `CombinedDecisionInput` (D1.1 `DecisionContext` + D1.2 `ContextBuilder`
+ D1.3 `KnowledgeResolver`) and caller-supplied scoped wardrobe/behavioral records
to the existing deterministic `analysis_rules` outfit pipeline
(`generate_outfit_candidates` -> `score_outfit_candidate` -> `rank_outfit_candidates`
-> `select_best_outfit_candidate` / `select_outfit_alternatives`) without altering
scoring weights, candidate skeletons, candidate caps, compatibility rules, or
operational catalog behavior.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType, SimpleNamespace
from typing import Any
from uuid import UUID

from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    FeedbackEventRecord,
    SavedLookRecord,
    WearEventRecord,
)
from app.domain.services import analysis_rules, vibe_mapping
from app.domain.services.context_builder import (
    ContextBuildResult,
    OwnerIsolationError,
    ResolutionTrace,
)
from app.domain.services.decision_context import DecisionContext, _freeze_value
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeResolutionResult,
    KnowledgeResolutionTraceEntry,
)
from app.domain.value_objects import (
    FeedbackContext,
    OutfitCandidate,
    WeatherContext,
)

EMPTY_WARDROBE = "empty_wardrobe"
MISSING_REQUIRED_CATEGORY = "missing_required_category"
NO_LEGAL_CANDIDATE = "no_legal_candidate"

_LEGACY_FIELD_MAPPINGS: Mapping[str, str] = MappingProxyType(
    {
        "appearance.style_type": "vibe_mapping.resolve_vibe_attributes -> palette/fit/default_occasion",
        "preferences.style_type": "vibe_mapping.resolve_vibe_attributes (fallback)",
        "preferences.preferred_fits": "vibe_mapping.resolve_effective_fit -> score_outfit_candidate(preferred_fit)",
        "preferences.preferred_occasions": "vibe_mapping.resolve_effective_occasions -> score_outfit_candidate(preferred_occasions)",
        "request.occasion": "vibe_mapping.resolve_effective_occasions(explicit_occasion)",
        "request.dated_event_type": "vibe_mapping.resolve_effective_occasions(event_code)",
        "request.weather": "score_outfit_candidate(weather_context)",
        "history_learning.learning_controls": "LearningControls (is_favorite, FeedbackRecord, WearEventRecord)",
        "lifestyle.wardrobe_item_ids": "Scoped wardrobe identity cross-check (read-only)",
    }
)


class _InMemoryFeedbackRepo:
    """Pure in-memory read adapter for `analysis_rules.build_feedback_context`."""

    def __init__(self, records: Sequence[FeedbackEventRecord]) -> None:
        self._records = tuple(records)

    def list_for_user(
        self, *, user_id: UUID, limit: int = 100
    ) -> Sequence[FeedbackEventRecord]:
        return [r for r in self._records if r.user_id == user_id][:limit]

    def list_for_learning(
        self, *, user_id: UUID, after: Any = None, limit: int = 100
    ) -> Sequence[FeedbackEventRecord]:
        rows = [r for r in self._records if r.user_id == user_id]
        if after is not None:
            rows = [
                r
                for r in rows
                if getattr(r, "occurred_at", None) is not None and r.occurred_at > after
            ]
        return rows[:limit]


class _InMemorySavedLookRepo:
    """Pure in-memory read adapter for `analysis_rules.build_feedback_context`."""

    def __init__(self, records: Sequence[SavedLookRecord]) -> None:
        self._by_id: dict[UUID, SavedLookRecord] = {r.id: r for r in records}

    def get_for_user(
        self, *, user_id: UUID, saved_look_id: UUID
    ) -> SavedLookRecord | None:
        rec = self._by_id.get(saved_look_id)
        if rec is None:
            return None
        rec_uid = getattr(rec, "user_id", None)
        if rec_uid is not None and rec_uid != user_id:
            return None
        return rec


class _InMemoryWearRepo:
    """Pure in-memory read adapter for `analysis_rules.build_feedback_context`."""

    def __init__(self, records: Sequence[WearEventRecord]) -> None:
        self._records = tuple(records)

    def list_for_user(
        self, *, user_id: UUID, page: int = 1, page_size: int = 100
    ) -> tuple[Sequence[WearEventRecord], int]:
        rows = [r for r in self._records if r.user_id == user_id]
        start = max(0, (page - 1) * page_size)
        return rows[start : start + page_size], len(rows)


@dataclass(frozen=True)
class OutfitIntegrationTrace:
    """Structured D1.4C consumption trace for one outfit evaluation."""

    decision_task: str
    resolved_personal_fields: Mapping[str, object]
    legacy_field_mappings: Mapping[str, str]
    scoped_wardrobe_item_ids: tuple[str, ...]
    wardrobe_item_count: int
    consumed_fields: tuple[str, ...]
    decision_factors_affected: tuple[str, ...]
    learning_signal_eligibility: Mapping[str, object]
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
            self, "legacy_field_mappings", _freeze_value(self.legacy_field_mappings)
        )
        object.__setattr__(
            self,
            "learning_signal_eligibility",
            _freeze_value(self.learning_signal_eligibility),
        )


@dataclass(frozen=True)
class OutfitConsumerResult:
    """Immutable output of the controlled D1.4C outfit consumer integration."""

    winner: OutfitCandidate | None
    alternatives: tuple[OutfitCandidate, ...]
    ranked_candidates: tuple[OutfitCandidate, ...]
    candidate_count: int
    empty_reason: str | None
    resolved_occasion: str | None
    resolved_occasions: tuple[str, ...]
    resolved_palette: str | None
    resolved_fit: str | None
    resolved_mood: str
    preferred_item_ids: frozenset[str]
    feedback_context: FeedbackContext
    weather_context: WeatherContext | None
    adapted_items: tuple[Any, ...]
    trace: OutfitIntegrationTrace
    context_result: ContextBuildResult
    knowledge_result: KnowledgeResolutionResult
    limitations: tuple[str, ...] = field(default_factory=tuple)


def _validate_owner_scope_for_records(
    ctx: DecisionContext,
    *,
    wardrobe_items: Sequence[Any],
    feedback_records: Sequence[FeedbackEventRecord],
    saved_look_records: Sequence[SavedLookRecord],
    wear_records: Sequence[WearEventRecord],
) -> UUID | None:
    """Enforce owner/guest isolation across all supplied wardrobe and learning records."""
    if not ctx.owner.is_authenticated:
        for idx, item in enumerate(wardrobe_items):
            item_uid = getattr(item, "user_id", None)
            if item_uid is not None:
                raise OwnerIsolationError(
                    f"Guest context cannot receive owner-bound wardrobe_items[{idx}] ({item_uid})"
                )
        if feedback_records:
            raise OwnerIsolationError("Guest context cannot receive feedback_records")
        if saved_look_records:
            raise OwnerIsolationError("Guest context cannot receive saved_look_records")
        if wear_records:
            raise OwnerIsolationError("Guest context cannot receive wear_records")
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
    for idx, rec in enumerate(feedback_records):
        if str(rec.user_id) != owner_id:
            raise OwnerIsolationError(
                f"Owner mismatch in feedback_records[{idx}]: expected {owner_id}, got {rec.user_id}"
            )
    for idx, rec in enumerate(saved_look_records):
        rec_uid = getattr(rec, "user_id", None)
        if rec_uid is not None and str(rec_uid) != owner_id:
            raise OwnerIsolationError(
                f"Owner mismatch in saved_look_records[{idx}]: expected {owner_id}, got {rec_uid}"
            )
    for idx, rec in enumerate(wear_records):
        if str(rec.user_id) != owner_id:
            raise OwnerIsolationError(
                f"Owner mismatch in wear_records[{idx}]: expected {owner_id}, got {rec.user_id}"
            )
    return owner_uuid


class _InMemorySavedLookListRepo:
    """Pure in-memory list adapter for `analysis_rules.resolve_preferred_item_ids`."""

    def __init__(self, records: Sequence[SavedLookRecord]) -> None:
        self._records = tuple(records)

    def list_for_user(
        self, *, user_id: UUID, page: int = 1, page_size: int = 100
    ) -> tuple[Sequence[SavedLookRecord], int]:
        rows = [
            r
            for r in self._records
            if getattr(r, "user_id", None) in (None, user_id)
        ]
        start = max(0, (page - 1) * page_size)
        return rows[start : start + page_size], len(rows)


def _normalize_preferred_ids(preferred_item_ids: Sequence[str] | None) -> frozenset[str]:
    if not preferred_item_ids:
        return frozenset()
    result: set[str] = set()
    for raw in preferred_item_ids:
        canonical = analysis_rules._canonical_item_id(raw)
        if canonical is not None:
            result.add(canonical)
    return frozenset(result)


def evaluate_outfit_from_combined_input(
    combined_input: CombinedDecisionInput,
    *,
    wardrobe_items: Sequence[Any] = (),
    explicit_occasion: str | None = None,
    explicit_mood: str | None = None,
    explicit_fit: str | None = None,
    explicit_color_palette: str | None = None,
    preferred_item_ids: Sequence[str] | None = None,
    preferred_item_ids_source: str = "explicit",
    weather_context: WeatherContext | None = None,
    feedback_records: Sequence[FeedbackEventRecord] = (),
    saved_look_records: Sequence[SavedLookRecord] = (),
    wear_records: Sequence[WearEventRecord] = (),
    required_ids: frozenset[str] = frozenset(),
) -> OutfitConsumerResult:
    """Evaluate wardrobe outfit candidates from a resolved `CombinedDecisionInput`.

    Pure-domain compatibility integration: does not fetch repositories, does
    not mutate `combined_input`, and delegates candidate generation, scoring,
    ranking, winner selection, and alternative selection to `analysis_rules`.
    """
    ctx = combined_input.context_result.context
    items_list = list(wardrobe_items or ())
    fb_list = list(feedback_records or ())
    sl_list = list(saved_look_records or ())
    wear_list = list(wear_records or ())

    owner_uuid = _validate_owner_scope_for_records(
        ctx,
        wardrobe_items=items_list,
        feedback_records=fb_list,
        saved_look_records=sl_list,
        wear_records=wear_list,
    )

    learning: LearningControls = ctx.history_learning.learning_controls
    limitations: list[str] = list(combined_input.limitations)
    unsupported: list[str] = []

    if (
        learning.cutoff is not None
        and ctx.history_learning.saved_look_ids
    ):
        limitations.append(
            "saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps"
        )
    if ctx.history_learning.feedback_signals and not fb_list:
        limitations.append(
            "dict_feedback_signals_require_typed_feedback_and_saved_look_records"
        )

    # Resolve vibe, occasion, fit, palette, mood, weather using existing contracts
    raw_style_type = ctx.appearance.style_type or ctx.preferences.style_type
    vibe_attrs = vibe_mapping.resolve_vibe_attributes(raw_style_type)

    raw_explicit_occasion = (
        explicit_occasion if explicit_occasion is not None else ctx.request.occasion
    )
    resolved_occasion, resolved_occasions_list = vibe_mapping.resolve_effective_occasions(
        explicit_occasion=raw_explicit_occasion,
        event_code=ctx.request.dated_event_type,
        preferred_occasions=ctx.preferences.preferred_occasions or (),
        vibe_attrs=vibe_attrs,
    )

    confirmed_fits = ctx.preferences.preferred_fits or ()
    resolved_fit = vibe_mapping.resolve_effective_fit(
        explicit_fit=explicit_fit,
        confirmed_fits=confirmed_fits,
        vibe_attrs=vibe_attrs,
    )

    if explicit_color_palette is not None and explicit_color_palette.strip():
        resolved_palette: str | None = explicit_color_palette.strip().lower()
    elif vibe_attrs is not None:
        resolved_palette = vibe_attrs.preferred_palette
    else:
        resolved_palette = None

    resolved_mood = (
        explicit_mood.strip().lower()
        if isinstance(explicit_mood, str) and explicit_mood.strip()
        else "classic"
    )
    resolved_weather = (
        weather_context if weather_context is not None else ctx.request.weather
    )
    weather_trace = combined_input.context_result.trace.fields.get("request.weather")
    weather_is_stale = bool(weather_trace.is_stale) if weather_trace is not None else False
    if weather_is_stale and resolved_weather is not None:
        limitations.append("weather_context_marked_stale_no_outfit_freshness_rule")

    if preferred_item_ids_source not in ("explicit", "saved_outfits"):
        raise ValueError(
            f"Unsupported preferred_item_ids_source: {preferred_item_ids_source!r}"
        )

    if preferred_item_ids_source == "saved_outfits":
        if not learning.enabled:
            pref_item_ids = frozenset()
            limitations.append("saved_outfit_preferred_item_ids_excluded_learning_disabled")
        elif learning.cutoff is not None:
            if owner_uuid is not None and sl_list:
                permitted_looks = [
                    rec
                    for rec in sl_list
                    if learning.allows(getattr(rec, "created_at", None))
                ]
                pref_item_ids = analysis_rules.resolve_preferred_item_ids(
                    saved_looks=_InMemorySavedLookListRepo(permitted_looks),
                    user_id=owner_uuid,
                )
            else:
                pref_item_ids = frozenset()
                limitations.append(
                    "saved_outfit_preferred_item_ids_excluded_under_active_e7c_cutoff_without_timestamps"
                )
        else:
            if owner_uuid is not None and sl_list and not preferred_item_ids:
                pref_item_ids = analysis_rules.resolve_preferred_item_ids(
                    saved_looks=_InMemorySavedLookListRepo(sl_list),
                    user_id=owner_uuid,
                )
            else:
                pref_item_ids = _normalize_preferred_ids(preferred_item_ids)
    else:
        pref_item_ids = _normalize_preferred_ids(preferred_item_ids)

    # Build FeedbackContext using existing analysis_rules.build_feedback_context
    if owner_uuid is not None and (fb_list or wear_list):
        feedback_ctx = analysis_rules.build_feedback_context(
            user_id=owner_uuid,
            feedback=_InMemoryFeedbackRepo(fb_list) if fb_list else None,
            saved_looks=_InMemorySavedLookRepo(sl_list) if sl_list else None,
            wears=_InMemoryWearRepo(wear_list) if wear_list else None,
            learning=learning,
        )
    else:
        feedback_ctx = FeedbackContext()

    # Adapt wardrobe items exactly as _derive_outfit does
    adapted = tuple(
        SimpleNamespace(
            id=str(getattr(record, "id")),
            category=getattr(record, "category", None),
            color=getattr(record, "color", None),
            material=getattr(record, "material", None),
            is_favorite=bool(
                learning.allows_undated
                and getattr(
                    record,
                    "is_favorite",
                    getattr(record, "isFavorite", False),
                )
            ),
            fit=getattr(record, "fit", None),
            fit_confidence=getattr(record, "fit_confidence", None),
        )
        for record in items_list
    )
    items_by_id = {item.id: item for item in adapted}

    if not adapted:
        ranked: list[OutfitCandidate] = []
        winner: OutfitCandidate | None = None
        alternatives: tuple[OutfitCandidate, ...] = ()
        empty_reason: str | None = EMPTY_WARDROBE
    else:
        raw_candidates = analysis_rules.generate_outfit_candidates(
            list(adapted), required_ids=required_ids
        )
        scored = [
            analysis_rules.score_outfit_candidate(
                candidate,
                items_by_id,
                pref_item_ids,
                resolved_occasions_list,
                preferred_palette=resolved_palette,
                preferred_fit=resolved_fit,
                feedback_context=feedback_ctx,
                weather_context=resolved_weather,
            )
            for candidate in raw_candidates
        ]
        ranked = analysis_rules.rank_outfit_candidates(scored)
        if not ranked:
            categories = {item.category for item in adapted}
            if "tops" not in categories or "bottoms" not in categories:
                empty_reason = MISSING_REQUIRED_CATEGORY
            else:
                empty_reason = NO_LEGAL_CANDIDATE
            winner = None
            alternatives = ()
        else:
            empty_reason = None
            winner = analysis_rules.select_best_outfit_candidate(ranked)
            alternatives = tuple(analysis_rules.select_outfit_alternatives(ranked))

    # Record represented-but-unconsumed limitations transparently
    if ctx.preferences.explicit_style_preferences.preferred_colors:
        unsupported.append("explicit_style_preferences.preferred_colors_not_read_by_outfit_evaluator")
    if ctx.preferences.explicit_style_preferences.disliked_colors:
        unsupported.append("explicit_style_preferences.disliked_colors_context_only")
    if ctx.request.request_budget_cap is not None:
        unsupported.append("request.request_budget_cap_not_enforced_by_wardrobe_outfit_evaluator")
    if ctx.appearance.skin.skin_tone is not None:
        unsupported.append("appearance.skin.skin_tone_not_consumed_by_outfit_evaluator")
    if ctx.appearance.body.body_type is not None:
        unsupported.append("appearance.body.body_type_not_consumed_by_outfit_evaluator")
    if ctx.lifestyle.clothing_sizes is not None:
        unsupported.append("lifestyle.clothing_sizes_not_converted_or_consumed")

    consumed_fields: list[str] = ["wardrobe_items"]
    if resolved_occasions_list:
        consumed_fields.append("resolved_occasions")
    if resolved_palette is not None:
        consumed_fields.append("resolved_palette")
    if resolved_fit is not None:
        consumed_fields.append("resolved_fit")
    if pref_item_ids:
        consumed_fields.append("preferred_item_ids")
    if resolved_weather is not None:
        consumed_fields.append("weather_context")
    if learning.allows_undated and any(item.is_favorite for item in adapted):
        consumed_fields.append("wardrobe_item.is_favorite")
    if feedback_ctx.liked_outfits or feedback_ctx.disliked_outfits:
        consumed_fields.append("feedback_context.feedback")
    if feedback_ctx.worn_combinations:
        consumed_fields.append("feedback_context.wears")

    factors_affected: list[str] = []
    if adapted:
        factors_affected.append("candidate_generation")
        factors_affected.append("compatibility_scoring")
    if resolved_occasions_list:
        factors_affected.append("occasion_points")
    if resolved_palette is not None:
        factors_affected.append("palette_points")
    if resolved_fit is not None:
        factors_affected.append("fit_points")
    if pref_item_ids:
        factors_affected.append("preference_points")
    if learning.allows_undated and any(item.is_favorite for item in adapted):
        factors_affected.append("favorite_points")
    if feedback_ctx.liked_outfits or feedback_ctx.disliked_outfits:
        factors_affected.append("feedback_points")
    if feedback_ctx.worn_combinations:
        factors_affected.append("wear_points")
    if resolved_weather is not None:
        factors_affected.append("weather_points")

    resolved_personal = {
        "owner_type": "authenticated" if ctx.owner.is_authenticated else "guest",
        "style_type": raw_style_type,
        "resolved_occasion": resolved_occasion,
        "resolved_occasions": tuple(resolved_occasions_list),
        "resolved_palette": resolved_palette,
        "resolved_fit": resolved_fit,
        "resolved_mood": resolved_mood,
        "preferred_item_ids": tuple(sorted(pref_item_ids)),
        "preferred_item_ids_source": preferred_item_ids_source,
        "weather_present": resolved_weather is not None,
        "weather_is_stale": weather_is_stale,
    }
    learning_eligibility = {
        "enabled": learning.enabled,
        "cutoff": learning.cutoff.isoformat() if learning.cutoff is not None else None,
        "allows_undated_favorites": learning.allows_undated,
        "liked_outfits_count": len(feedback_ctx.liked_outfits),
        "disliked_outfits_count": len(feedback_ctx.disliked_outfits),
        "worn_combinations_count": len(feedback_ctx.worn_combinations),
    }

    trace = OutfitIntegrationTrace(
        decision_task=combined_input.decision_task,
        resolved_personal_fields=resolved_personal,
        legacy_field_mappings=_LEGACY_FIELD_MAPPINGS,
        scoped_wardrobe_item_ids=tuple(item.id for item in adapted),
        wardrobe_item_count=len(adapted),
        consumed_fields=tuple(consumed_fields),
        decision_factors_affected=tuple(factors_affected),
        learning_signal_eligibility=learning_eligibility,
        knowledge_entries=combined_input.knowledge_result.trace,
        knowledge_consumed_by_evaluator=False,
        unsupported_mappings=tuple(dict.fromkeys(unsupported)),
        unresolved_limitations=tuple(dict.fromkeys(limitations)),
        original_resolution_trace=combined_input.context_result.trace,
    )

    return OutfitConsumerResult(
        winner=winner,
        alternatives=alternatives,
        ranked_candidates=tuple(ranked),
        candidate_count=len(ranked),
        empty_reason=empty_reason,
        resolved_occasion=resolved_occasion,
        resolved_occasions=tuple(resolved_occasions_list),
        resolved_palette=resolved_palette,
        resolved_fit=resolved_fit,
        resolved_mood=resolved_mood,
        preferred_item_ids=pref_item_ids,
        feedback_context=feedback_ctx,
        weather_context=resolved_weather,
        adapted_items=adapted,
        trace=trace,
        context_result=combined_input.context_result,
        knowledge_result=combined_input.knowledge_result,
        limitations=tuple(dict.fromkeys(limitations)),
    )
