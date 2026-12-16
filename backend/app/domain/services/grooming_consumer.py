"""Controlled Beard & Grooming Consumer Integration for Module 4 (D1.4B).

Pure-domain compatibility integration (BA-3: no FastAPI, no SQLAlchemy, no HTTP,
no DB/file I/O, no environment reads, no hidden wall-clock calls, and no imports
from `app.application` or `app.infrastructure`).

Connects `CombinedDecisionInput` (D1.1 `DecisionContext` + D1.2 `ContextBuilder`
+ D1.3 `KnowledgeResolver`) to the existing deterministic
`grooming_rules.recommend_grooming` evaluator without altering scoring,
filtering, ranking, explanations, or operational catalog behavior.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Literal

from app.domain.ports.external import KnowledgeError, KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services import grooming_rules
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
from app.domain.value_objects import AppearanceProfile, HairstylePreferences

GroomingJourney = Literal["beard", "grooming"]

# Mirrors `app.application.analysis._BEARD_STYLE_LOOK_MAP` without importing
# from `app.application` (BA-3).
_BEARD_STYLE_LOOK_MAP: Mapping[str, str] = MappingProxyType(
    {
        "full_beard": "full_beard",
        "classic_stubble": "classic_stubble",
        "stubble": "classic_stubble",
        "goatee": "structured_goatee",
        "structured_goatee": "structured_goatee",
        "circle_beard": "structured_goatee",
        "van_dyke": "goatee_with_mustache",
        "goatee_with_mustache": "goatee_with_mustache",
        "moustache": "goatee_with_mustache",
    }
)

_LEGACY_FIELD_MAPPINGS: Mapping[str, str] = MappingProxyType(
    {
        "appearance.face.face_shape": "AppearanceProfile.faceShape",
        "appearance.skin.skin_tone": "AppearanceProfile.skinTone",
        "appearance.body.body_type": "AppearanceProfile.bodyType",
        "appearance.style_type": "AppearanceProfile.styleType",
        "appearance.source_run_id": "AppearanceProfile.sourceRunId",
        "preferences.preferred_look_ids": "HairstylePreferences.preferredLookIds",
        "preferences.excluded_look_ids": "HairstylePreferences.excludedLookIds",
        "history_learning.saved_look_ids": "HairstylePreferences.preferredLookIds (via E7C gating)",
        "requested_beard_style": "HairstylePreferences.preferredLookIds (beard journey only)",
        "knowledge.catalog_knowledge_version": "grooming_rules.DecisionContext.knowledge_version",
    }
)


@dataclass(frozen=True)
class GroomingIntegrationTrace:
    """Structured D1.4B consumption trace for one grooming evaluation."""

    decision_task: str
    journey: GroomingJourney
    resolved_personal_fields: Mapping[str, object]
    legacy_field_mappings: Mapping[str, str]
    consumed_fields: tuple[str, ...]
    decision_factors_affected: tuple[str, ...]
    knowledge_entries: tuple[KnowledgeResolutionTraceEntry, ...]
    unsupported_mappings: tuple[str, ...]
    unresolved_limitations: tuple[str, ...]
    original_resolution_trace: ResolutionTrace

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "resolved_personal_fields", _freeze_value(self.resolved_personal_fields)
        )
        object.__setattr__(
            self, "legacy_field_mappings", _freeze_value(self.legacy_field_mappings)
        )


@dataclass(frozen=True)
class GroomingConsumerResult:
    """Immutable output of the controlled D1.4B grooming consumer integration."""

    recommendation: grooming_rules.GroomingResult
    legacy_context: grooming_rules.DecisionContext
    trace: GroomingIntegrationTrace
    context_result: ContextBuildResult
    knowledge_result: KnowledgeResolutionResult
    journey: GroomingJourney
    personalization_used: bool = False
    saved_look_ids_applied: tuple[str, ...] = ()
    requested_beard_style_applied: str | None = None
    limitations: tuple[str, ...] = field(default_factory=tuple)


def _adapt_legacy_context(ctx: DecisionContext) -> grooming_rules.DecisionContext:
    """Adapt `DecisionContext` to `grooming_rules.DecisionContext` preserving corrections.

    Never revives cleared `BEARD_DETAILS` or stale `legacy_appearance` values
    over higher-precedence `ContextBuilder` resolutions.
    """
    base = ctx.to_grooming_context()
    resolved_face = ctx.appearance.face.face_shape or ""
    resolved_skin = ctx.appearance.skin.skin_tone or ""
    resolved_body = ctx.appearance.body.body_type or ""
    resolved_style = ctx.appearance.style_type or ""
    resolved_run_id = ctx.appearance.source_run_id or ""

    if (
        base.appearance.faceShape != resolved_face
        or base.appearance.skinTone != resolved_skin
        or base.appearance.bodyType != resolved_body
        or base.appearance.styleType != resolved_style
        or base.appearance.sourceRunId != resolved_run_id
    ):
        updated_appearance = AppearanceProfile(
            faceShape=resolved_face,
            skinTone=resolved_skin,
            bodyType=resolved_body,
            styleType=resolved_style,
            sourceRunId=resolved_run_id,
            face_shape_evidence=ctx.evidence.face_shape_evidence,
            hair_beard_observations=ctx.evidence.hair_beard_observations,
            skin_body_observations=ctx.evidence.skin_body_observations,
        )
        return grooming_rules.DecisionContext(
            appearance=updated_appearance,
            preferences=base.preferences,
            completeness=grooming_rules._completeness(updated_appearance),
            knowledge_version=base.knowledge_version,
        )
    return base


def _is_grooming_look(knowledge_source: KnowledgeSource, look_id: str) -> bool:
    try:
        return knowledge_source.lookup_grooming_look(look_id) is not None
    except KnowledgeError:
        return False


def _resolve_saved_grooming_ids(
    ctx: DecisionContext,
    knowledge_source: KnowledgeSource,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Resolve E7C-eligible saved grooming look IDs without fabricating timestamps."""
    unsupported: list[str] = []
    limitations: list[str] = []
    saved_ids = ctx.history_learning.saved_look_ids

    if not saved_ids and not saved_look_records:
        return (), (), ()

    if not ctx.owner.is_authenticated:
        raise OwnerIsolationError("Guest context cannot carry persistent saved_look_ids")

    learning = ctx.history_learning.learning_controls
    if not learning.enabled:
        unsupported.append("saved_look_ids_excluded_by_learning_controls")
        limitations.append("saved_look_ids_excluded_when_learning_disabled")
        return (), tuple(unsupported), tuple(limitations)

    if saved_look_records is not None:
        eligible_ids: list[str] = []
        for row in saved_look_records:
            look_id = getattr(row, "look_id", None)
            if not look_id:
                continue
            if not learning.allows(getattr(row, "created_at", None)):
                continue
            if _is_grooming_look(knowledge_source, look_id) and look_id not in eligible_ids:
                eligible_ids.append(look_id)
        if not eligible_ids and learning.cutoff is not None:
            unsupported.append("saved_look_records_excluded_by_learning_cutoff")
        return tuple(eligible_ids), tuple(unsupported), tuple(limitations)

    if learning.cutoff is not None:
        unsupported.append("saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps")
        limitations.append("saved_look_ids_lack_per_item_timestamps_under_e7c_cutoff")
        return (), tuple(unsupported), tuple(limitations)

    applied: list[str] = []
    for look_id in saved_ids or ():
        if look_id and _is_grooming_look(knowledge_source, look_id) and look_id not in applied:
            applied.append(look_id)
    return tuple(applied), tuple(unsupported), tuple(limitations)


def _apply_beard_style_preference(
    knowledge_source: KnowledgeSource,
    preferences: HairstylePreferences,
    requested_beard_style: str,
) -> tuple[HairstylePreferences, str | None]:
    label = requested_beard_style.strip().lower()
    if not label:
        return preferences, None
    look_id = _BEARD_STYLE_LOOK_MAP.get(label, label)
    if _is_grooming_look(knowledge_source, look_id):
        return replace(preferences, preferredLookIds=preferences.preferredLookIds | {look_id}), look_id
    return preferences, None


def _collect_unsupported_mappings(
    ctx: DecisionContext,
    *,
    journey: GroomingJourney,
    requested_beard_style: str,
) -> list[str]:
    """Identify resolved shared-context subjects not consumed by `grooming_rules`."""
    unsupported: list[str] = []
    beard = ctx.appearance.beard
    if (
        beard.beard_present is not None
        or any(
            val is not None
            for val in (
                beard.current_beard_style_id,
                beard.beard_density,
                beard.beard_length_category,
                beard.beard_length_cm,
                beard.beard_color,
                beard.beard_coverage_pattern,
                beard.beard_growth_direction,
            )
        )
    ):
        unsupported.append("beard_profile_attributes_not_consumed_by_legacy_evaluator")
    if beard.beard_present is False:
        unsupported.append("beard_present_false_atomic_clear_preserved")
    if journey == "grooming" and requested_beard_style.strip():
        unsupported.append("requested_beard_style_not_applied_for_general_grooming_journey")

    hair = ctx.appearance.hair
    if any(
        val is not None
        for val in (
            hair.hair_type,
            hair.hair_density,
            hair.hair_texture,
            hair.hair_length_category,
            hair.hair_length_cm,
            hair.hair_color,
            hair.hairline_boundary_shape,
            hair.hair_coverage_pattern,
            hair.hair_growth_direction,
            hair.cowlick_present,
            hair.current_hairstyle_id,
        )
    ):
        unsupported.append("hair_profile_attributes_not_consumed_by_legacy_evaluator")
    if ctx.goals.structured_goals:
        unsupported.append("structured_goals_not_consumed_by_legacy_evaluator")
    if ctx.preferences.explicit_style_preferences is not None:
        unsupported.append("explicit_style_preferences_not_consumed_by_legacy_evaluator")
    if ctx.history_learning.feedback_signals:
        unsupported.append("behavioral_feedback_signals_not_consumed_by_legacy_evaluator")
    if ctx.request.occasion or ctx.request.weather is not None:
        unsupported.append("request_context_not_consumed_by_legacy_evaluator")
    return unsupported


def evaluate_grooming_from_combined_input(
    combined_input: CombinedDecisionInput,
    *,
    knowledge_source: KnowledgeSource,
    journey: GroomingJourney = "beard",
    requested_beard_style: str = "",
    saved_look_records: Sequence[SavedLookRecord] | None = None,
) -> GroomingConsumerResult:
    """Invoke `grooming_rules.recommend_grooming` from a `CombinedDecisionInput`.

    Preserves `combined_input.context_result` and `combined_input.knowledge_result`
    without mutation, preserves `beard_present=False` atomic clearing, distinguishes
    `"beard"` vs `"grooming"` (general grooming) journeys, enforces E7C learning
    controls, and keeps retrieved FFO knowledge separate from evaluator consumption.
    """
    if not isinstance(combined_input, CombinedDecisionInput):
        raise TypeError("combined_input must be a CombinedDecisionInput")
    if journey not in ("beard", "grooming"):
        raise ValueError(f"Unsupported grooming journey: {journey!r}")

    context_result = combined_input.context_result
    knowledge_result = combined_input.knowledge_result
    ctx = context_result.context

    legacy_ctx = _adapt_legacy_context(ctx)
    saved_ids_applied, p_unsupported, p_limitations = _resolve_saved_grooming_ids(
        ctx, knowledge_source, saved_look_records=saved_look_records
    )

    effective_prefs = legacy_ctx.preferences
    if saved_ids_applied:
        effective_prefs = replace(
            effective_prefs,
            preferredLookIds=effective_prefs.preferredLookIds | frozenset(saved_ids_applied),
        )

    applied_beard_style: str | None = None
    if journey == "beard" and requested_beard_style.strip():
        effective_prefs, applied_beard_style = _apply_beard_style_preference(
            knowledge_source, effective_prefs, requested_beard_style
        )

    effective_legacy_ctx = replace(legacy_ctx, preferences=effective_prefs)

    recommendation = grooming_rules.recommend_grooming(
        knowledge_source,
        effective_legacy_ctx.appearance,
        effective_legacy_ctx.preferences,
    )

    consumed_fields: list[str] = [
        "faceShape",
        "skinTone",
        "bodyType",
        "styleType",
        "sourceRunId",
        "preferredLookIds",
        "excludedLookIds",
    ]
    if saved_ids_applied:
        consumed_fields.append("saved_looks")
    if applied_beard_style is not None:
        consumed_fields.append("requested_beard_style")

    factors: list[str] = ["completeness"]
    if grooming_rules._face_shape(effective_legacy_ctx.appearance) is not None:
        factors.append("face_shape_boost")
    if effective_legacy_ctx.preferences.excludedLookIds:
        factors.append("exclusion_filter")
    if effective_legacy_ctx.preferences.preferredLookIds:
        factors.append("preference_boost")

    unsupported = _collect_unsupported_mappings(
        ctx, journey=journey, requested_beard_style=requested_beard_style
    )
    unsupported.extend(p_unsupported)
    for entry in knowledge_result.trace:
        if entry.source == "ffo_corpus" and not entry.consumed_by_evaluator:
            tag = f"ffo_knowledge_unconsumed:{entry.requested_knowledge}"
            if tag not in unsupported:
                unsupported.append(tag)

    all_limitations: list[str] = list(combined_input.limitations)
    for lim in p_limitations:
        if lim not in all_limitations:
            all_limitations.append(lim)

    resolved_fields = {
        "journey": journey,
        "face_shape": effective_legacy_ctx.appearance.faceShape or None,
        "skin_tone": effective_legacy_ctx.appearance.skinTone or None,
        "body_type": effective_legacy_ctx.appearance.bodyType or None,
        "style_type": effective_legacy_ctx.appearance.styleType or None,
        "beard_present": ctx.appearance.beard.beard_present,
        "current_beard_style_id": ctx.appearance.beard.current_beard_style_id,
        "beard_density": ctx.appearance.beard.beard_density,
        "beard_color": ctx.appearance.beard.beard_color,
        "beard_length_category": ctx.appearance.beard.beard_length_category,
        "beard_length_cm": ctx.appearance.beard.beard_length_cm,
        "beard_coverage_pattern": ctx.appearance.beard.beard_coverage_pattern,
        "beard_growth_direction": ctx.appearance.beard.beard_growth_direction,
        "preferred_look_ids": tuple(sorted(effective_legacy_ctx.preferences.preferredLookIds)),
        "excluded_look_ids": tuple(sorted(effective_legacy_ctx.preferences.excludedLookIds)),
        "saved_look_ids_applied": saved_ids_applied,
        "requested_beard_style_applied": applied_beard_style,
        "learning_enabled": ctx.history_learning.learning_controls.enabled,
        "is_guest": not ctx.owner.is_authenticated,
        "completeness": effective_legacy_ctx.completeness,
    }

    trace = GroomingIntegrationTrace(
        decision_task=combined_input.decision_task,
        journey=journey,
        resolved_personal_fields=resolved_fields,
        legacy_field_mappings=_LEGACY_FIELD_MAPPINGS,
        consumed_fields=tuple(consumed_fields),
        decision_factors_affected=tuple(factors),
        knowledge_entries=knowledge_result.trace,
        unsupported_mappings=tuple(unsupported),
        unresolved_limitations=tuple(all_limitations),
        original_resolution_trace=context_result.trace,
    )

    return GroomingConsumerResult(
        recommendation=recommendation,
        legacy_context=effective_legacy_ctx,
        trace=trace,
        context_result=context_result,
        knowledge_result=knowledge_result,
        journey=journey,
        personalization_used=bool(saved_ids_applied),
        saved_look_ids_applied=saved_ids_applied,
        requested_beard_style_applied=applied_beard_style,
        limitations=tuple(all_limitations),
    )
