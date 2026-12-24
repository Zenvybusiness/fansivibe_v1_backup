"""Controlled Hairstyle Consumer Integration for Module 4 (D1.4A).

Pure-domain compatibility integration (BA-3: no FastAPI, no SQLAlchemy, no HTTP,
no DB/file I/O, no environment reads, no hidden wall-clock calls, and no imports
from `app.application` or `app.infrastructure`).

Connects `CombinedDecisionInput` (D1.1 `DecisionContext` + D1.2 `ContextBuilder`
+ D1.3 `KnowledgeResolver`) to the existing deterministic
`analysis_rules.recommend_hairstyle` evaluator without altering scoring,
filtering, ranking, explanations, or operational catalog behavior.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from types import MappingProxyType
from uuid import UUID

from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services import analysis_rules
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
from app.domain.value_objects import AppearanceProfile, HairstyleResult

_EPOCH_UTC = datetime(1970, 1, 1, tzinfo=timezone.utc)

_LEGACY_FIELD_MAPPINGS: Mapping[str, str] = MappingProxyType(
    {
        "appearance.face.face_shape": "AppearanceProfile.faceShape",
        "appearance.skin.skin_tone": "AppearanceProfile.skinTone",
        "appearance.body.body_type": "AppearanceProfile.bodyType",
        "appearance.style_type": "AppearanceProfile.styleType",
        "appearance.source_run_id": "AppearanceProfile.sourceRunId",
        "preferences.preferred_look_ids": "HairstylePreferences.preferredLookIds",
        "preferences.excluded_look_ids": "HairstylePreferences.excludedLookIds",
        "history_learning.saved_look_ids": "PersonalizationContext.saved_looks[*].look_id",
        "knowledge.catalog_knowledge_version": "analysis_rules.DecisionContext.knowledge_version",
    }
)


@dataclass(frozen=True)
class HairstyleIntegrationTrace:
    """Structured D1.4A consumption trace for one hairstyle evaluation."""

    decision_task: str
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
class HairstyleConsumerResult:
    """Immutable output of the controlled D1.4A hairstyle consumer integration."""

    recommendation: HairstyleResult
    legacy_context: analysis_rules.DecisionContext
    trace: HairstyleIntegrationTrace
    context_result: ContextBuildResult
    knowledge_result: KnowledgeResolutionResult
    personalization_used: bool = False
    saved_look_ids_applied: tuple[str, ...] = ()
    limitations: tuple[str, ...] = field(default_factory=tuple)


def _adapt_legacy_context(ctx: DecisionContext) -> analysis_rules.DecisionContext:
    """Adapt `DecisionContext` to `analysis_rules.DecisionContext` preserving corrections."""
    base = ctx.to_hairstyle_context()
    resolved_face = ctx.appearance.face.face_shape or ""
    resolved_skin = ctx.appearance.skin.skin_tone or ""
    resolved_body = ctx.appearance.body.body_type or ""
    resolved_style = ctx.appearance.style_type or ""
    resolved_run_id = ctx.appearance.source_run_id or ""

    # If ContextBuilder resolved/corrected any legacy appearance field away from
    # the raw `legacy_appearance` snapshot, construct an updated AppearanceProfile
    # so explicit corrections and higher-precedence sources are never shadowed.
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
        return analysis_rules.DecisionContext(
            appearance=updated_appearance,
            preferences=base.preferences,
            completeness=analysis_rules._completeness(updated_appearance),
            knowledge_version=base.knowledge_version,
        )
    return base


def _resolve_personalization_context(
    ctx: DecisionContext,
    legacy_appearance: AppearanceProfile,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
) -> tuple[analysis_rules.PersonalizationContext | None, tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Build `PersonalizationContext` only for permitted, non-guest saved-look signals."""
    unsupported: list[str] = []
    limitations: list[str] = []
    saved_ids = ctx.history_learning.saved_look_ids

    if not saved_ids and not saved_look_records:
        return None, (), (), ()

    if not ctx.owner.is_authenticated:
        raise OwnerIsolationError("Guest context cannot carry persistent saved_look_ids")

    learning = ctx.history_learning.learning_controls
    if not learning.enabled:
        unsupported.append("saved_look_ids_excluded_by_learning_controls")
        limitations.append("saved_look_ids_excluded_when_learning_disabled")
        return None, (), tuple(unsupported), tuple(limitations)

    if saved_look_records is not None:
        eligible_records = [
            row
            for row in saved_look_records
            if getattr(row, "look_id", None)
            and learning.allows(getattr(row, "created_at", None))
        ]
        if not eligible_records:
            if learning.cutoff is not None:
                unsupported.append("saved_look_records_excluded_by_learning_cutoff")
            return None, (), tuple(unsupported), tuple(limitations)
        applied_ids = tuple(r.look_id for r in eligible_records if r.look_id)
        pctx = analysis_rules.PersonalizationContext(
            appearance=legacy_appearance,
            saved_looks=eligible_records,
        )
        return pctx, applied_ids, tuple(unsupported), tuple(limitations)

    if learning.cutoff is not None:
        unsupported.append("saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps")
        limitations.append("saved_look_ids_lack_per_item_timestamps_under_e7c_cutoff")
        return None, (), tuple(unsupported), tuple(limitations)

    records = [
        SavedLookRecord(
            id=UUID(int=idx + 1),
            look_id=look_id,
            title="",
            snapshot={},
            source_run_id=None,
            created_at=_EPOCH_UTC,
            source_context="hairstyle",
        )
        for idx, look_id in enumerate(saved_ids or ())
        if look_id
    ]
    if not records:
        return None, (), tuple(unsupported), tuple(limitations)

    applied_ids = tuple(r.look_id for r in records if r.look_id)
    pctx = analysis_rules.PersonalizationContext(
        appearance=legacy_appearance,
        saved_looks=records,
    )
    return pctx, applied_ids, tuple(unsupported), tuple(limitations)


def _collect_unsupported_mappings(ctx: DecisionContext) -> list[str]:
    """Identify resolved shared-context subjects not consumed by the legacy evaluator."""
    unsupported: list[str] = []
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


def evaluate_hairstyle_from_combined_input(
    combined_input: CombinedDecisionInput,
    *,
    knowledge_source: KnowledgeSource,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    knowledge_signals: Mapping[str, Mapping[str, Any]] | None = None,
) -> HairstyleConsumerResult:
    """Invoke `analysis_rules.recommend_hairstyle` from a `CombinedDecisionInput`.

    Preserves `combined_input.context_result` and `combined_input.knowledge_result`
    without mutation, adapts only supported fields into `analysis_rules.DecisionContext`,
    and keeps retrieved FFO knowledge separate from evaluator consumption.
    """
    if not isinstance(combined_input, CombinedDecisionInput):
        raise TypeError("combined_input must be a CombinedDecisionInput")

    context_result = combined_input.context_result
    knowledge_result = combined_input.knowledge_result
    ctx = context_result.context

    legacy_ctx = _adapt_legacy_context(ctx)
    personalization_ctx, applied_saved_ids, p_unsupported, p_limitations = (
        _resolve_personalization_context(
            ctx, legacy_ctx.appearance, saved_look_records=saved_look_records
        )
    )

    recommendation = analysis_rules.recommend_hairstyle(
        knowledge_source,
        legacy_ctx.appearance,
        legacy_ctx.preferences,
        personalization_context=personalization_ctx,
        knowledge_signals=knowledge_signals,
    )

    if knowledge_signals:
        consumed_canonical: set[str] = set()
        consumed_rules: set[str] = set()
        for signal in knowledge_signals.values():
            for contribution in signal.get("contributions", ()):
                canonical = contribution.get("canonical_id")
                if canonical:
                    consumed_canonical.add(str(canonical))
                consumed_rules.update(str(r) for r in contribution.get("rule_ids", ()))
        updated_trace = tuple(
            replace(entry, consumed_by_evaluator=True)
            if (
                entry.source == "ffo_corpus"
                and entry.eligible
                and entry.resolved
                and (
                    (entry.resolved_identity in consumed_canonical)
                    or (entry.requested_knowledge in consumed_canonical)
                    or bool(set(entry.rule_references) & consumed_rules)
                )
            )
            else entry
            for entry in knowledge_result.trace
        )
        knowledge_result = replace(knowledge_result, trace=updated_trace)

    consumed_fields: list[str] = [
        "faceShape",
        "skinTone",
        "bodyType",
        "styleType",
        "sourceRunId",
        "preferredLookIds",
        "excludedLookIds",
    ]
    if applied_saved_ids:
        consumed_fields.append("saved_looks")

    factors: list[str] = ["completeness"]
    if analysis_rules._face_shape(legacy_ctx.appearance) is not None:
        factors.append("face_shape_boost")
    if legacy_ctx.preferences.excludedLookIds:
        factors.append("exclusion_filter")
    if legacy_ctx.preferences.preferredLookIds:
        factors.append("preference_boost")
    if applied_saved_ids:
        factors.append("saved_look_boost")
    if knowledge_signals:
        factors.append("development_knowledge_signal")

    unsupported = _collect_unsupported_mappings(ctx)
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
        "face_shape": legacy_ctx.appearance.faceShape or None,
        "skin_tone": legacy_ctx.appearance.skinTone or None,
        "body_type": legacy_ctx.appearance.bodyType or None,
        "style_type": legacy_ctx.appearance.styleType or None,
        "preferred_look_ids": tuple(sorted(legacy_ctx.preferences.preferredLookIds)),
        "excluded_look_ids": tuple(sorted(legacy_ctx.preferences.excludedLookIds)),
        "saved_look_ids_applied": applied_saved_ids,
        "learning_enabled": ctx.history_learning.learning_controls.enabled,
        "is_guest": not ctx.owner.is_authenticated,
        "completeness": legacy_ctx.completeness,
    }

    trace = HairstyleIntegrationTrace(
        decision_task=combined_input.decision_task,
        resolved_personal_fields=resolved_fields,
        legacy_field_mappings=_LEGACY_FIELD_MAPPINGS,
        consumed_fields=tuple(consumed_fields),
        decision_factors_affected=tuple(factors),
        knowledge_entries=knowledge_result.trace,
        unsupported_mappings=tuple(unsupported),
        unresolved_limitations=tuple(all_limitations),
        original_resolution_trace=context_result.trace,
    )

    return HairstyleConsumerResult(
        recommendation=recommendation,
        legacy_context=legacy_ctx,
        trace=trace,
        context_result=context_result,
        knowledge_result=knowledge_result,
        personalization_used=personalization_ctx is not None,
        saved_look_ids_applied=applied_saved_ids,
        limitations=tuple(all_limitations),
    )
