"""Pure-domain Discovery Personalized Look Feed consumer (D1.4E).

Connects `CombinedDecisionInput` (D1.3) to Discovery's `GetForYouFeed`
personalized look-feed reordering semantics:
- Preserves `_FOR_YOU_SAVED_LOOK_BOOST = 0.03` and `(-_sortScore, id)` tie-break.
- Enforces `OwnerIsolationError` when `saved_look_records` belong to another
  owner or are supplied for a guest context.
- Enforces `LearningControls.enabled` and timestamped `LearningControls.allows`
  (with fail-closed exclusion of undated `saved_look_ids` when an active E7C
  cutoff is present).
- Preserves `ContextBuildResult` and `KnowledgeResolutionResult` unchanged.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services.context_builder import (
    ContextBuildResult,
    OwnerIsolationError,
    ResolutionTrace,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeResolutionResult,
)

FOR_YOU_SAVED_LOOK_BOOST: float = 0.03


@dataclass(frozen=True)
class LookFeedIntegrationTrace:
    """Audit trace for D1.4E personalized look-feed evaluation."""

    decision_task: str
    owner_id: str | None
    is_authenticated: bool
    adapted_fields: tuple[str, ...]
    consumed_fields: tuple[str, ...]
    unconsumed_fields: tuple[str, ...]
    eligible_behavioral_inputs: tuple[str, ...]
    preferred_codes: tuple[str, ...]
    learning_enabled: bool
    learning_cutoff_active: bool
    knowledge_available_count: int
    knowledge_eligible_count: int
    knowledge_consumed_by_evaluator: bool
    limitations: tuple[str, ...]
    unresolved_policies: tuple[str, ...]


@dataclass(frozen=True)
class LookFeedConsumerResult:
    """Pure-domain result for personalized look-feed reordering."""

    preferred_codes: frozenset[str]
    personalized: bool
    boost_applied: float
    ranked_rows: tuple[dict[str, Any], ...]
    context_result: ContextBuildResult
    knowledge_result: KnowledgeResolutionResult
    trace: LookFeedIntegrationTrace

    @property
    def resolution_trace(self) -> ResolutionTrace:
        """Preserve original D1.2 `ResolutionTrace`."""
        return self.context_result.trace


def _to_wire_score(score_seed: float) -> int:
    return int(round(float(score_seed) * 100))


def _ranked_catalog_rows(knowledge_source: KnowledgeSource) -> list[dict[str, Any]]:
    rows = [
        *knowledge_source.retrieve_hairstyle_looks(),
        *knowledge_source.retrieve_grooming_looks(),
    ]
    ranked = sorted(rows, key=lambda look: (-float(look.matchScore), look.id))
    return [
        {
            "id": look.id,
            "title": look.name,
            "description": look.description,
            "matchScore": _to_wire_score(look.matchScore),
            "reasons": list(look.reasons),
            "_sortScore": _to_wire_score(look.matchScore),
        }
        for look in ranked
    ]


def evaluate_look_feed_from_combined_input(
    combined_input: CombinedDecisionInput,
    *,
    knowledge_source: KnowledgeSource,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
) -> LookFeedConsumerResult:
    """Evaluate personalized look-feed ordering from `CombinedDecisionInput`."""
    ctx = combined_input.context_result.context
    owner = ctx.owner
    learning = ctx.history_learning.learning_controls
    limitations: list[str] = []

    records = tuple(saved_look_records or ())
    if records:
        if not owner.is_authenticated or not owner.owner_id:
            raise OwnerIsolationError(
                "Guest look-feed evaluation cannot accept persisted saved_look_records."
            )
        for rec in records:
            rec_uid = getattr(rec, "user_id", None)
            if rec_uid is not None and str(rec_uid) != str(owner.owner_id):
                raise OwnerIsolationError(
                    f"SavedLookRecord owner {str(rec_uid)!r} does not match OwnerScope {owner.owner_id!r}."
                )

    preferred_set: set[str] = set()
    eligible_behavioral: list[str] = []

    if not learning.enabled:
        if records or ctx.history_learning.saved_look_ids:
            limitations.append("saved_looks_excluded_learning_disabled")
    elif not owner.is_authenticated:
        if ctx.history_learning.saved_look_ids:
            limitations.append("guest_saved_looks_not_personalized")
    elif records:
        for rec in records:
            if not learning.allows(getattr(rec, "created_at", None)):
                continue
            look_id = getattr(rec, "look_id", None)
            if not look_id:
                continue
            try:
                if knowledge_source.lookup_hairstyle_look(look_id) is None:
                    if knowledge_source.lookup_grooming_look(look_id) is None:
                        continue
            except Exception:
                continue
            preferred_set.add(look_id)
        if preferred_set:
            eligible_behavioral.append("saved_look_records")
    elif ctx.history_learning.saved_look_ids:
        if learning.cutoff is not None:
            limitations.append(
                "saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps"
            )
        else:
            for look_id in ctx.history_learning.saved_look_ids:
                if not look_id:
                    continue
                try:
                    if knowledge_source.lookup_hairstyle_look(look_id) is None:
                        if knowledge_source.lookup_grooming_look(look_id) is None:
                            continue
                except Exception:
                    continue
                preferred_set.add(look_id)
            if preferred_set:
                eligible_behavioral.append("saved_look_ids")

    preferred_codes = frozenset(preferred_set)
    ranked = _ranked_catalog_rows(knowledge_source)
    personalized = bool(preferred_codes)
    if personalized:
        boosted: list[dict[str, Any]] = []
        for item in ranked:
            score = item["_sortScore"] / 100
            if item["id"] in preferred_codes:
                score = min(1.0, score + FOR_YOU_SAVED_LOOK_BOOST)
            wire = int(round(score * 100))
            boosted.append({**item, "_sortScore": wire, "matchScore": wire})
        ranked = sorted(boosted, key=lambda look: (-look["_sortScore"], look["id"]))

    consumed_fields: list[str] = ["owner", "history_learning.learning_controls"]
    if preferred_codes:
        consumed_fields.append("history_learning.saved_looks")

    unconsumed_fields = (
        "appearance",
        "goals",
        "preferences",
        "lifestyle",
        "request",
        "evidence",
        "knowledge_ffo_payloads",
    )

    k_res = combined_input.knowledge_result
    trace = LookFeedIntegrationTrace(
        decision_task=combined_input.decision_task,
        owner_id=owner.owner_id,
        is_authenticated=owner.is_authenticated,
        adapted_fields=("owner", "history_learning.learning_controls", "history_learning.saved_look_ids"),
        consumed_fields=tuple(consumed_fields),
        unconsumed_fields=unconsumed_fields,
        eligible_behavioral_inputs=tuple(eligible_behavioral),
        preferred_codes=tuple(sorted(preferred_codes)),
        learning_enabled=learning.enabled,
        learning_cutoff_active=learning.cutoff is not None,
        knowledge_available_count=len(k_res.items),
        knowledge_eligible_count=sum(1 for e in k_res.trace if e.eligible),
        knowledge_consumed_by_evaluator=False,
        limitations=tuple(dict.fromkeys(limitations)),
        unresolved_policies=tuple(combined_input.context_result.trace.unresolved_policies),
    )

    return LookFeedConsumerResult(
        preferred_codes=preferred_codes,
        personalized=personalized,
        boost_applied=FOR_YOU_SAVED_LOOK_BOOST if personalized else 0.0,
        ranked_rows=tuple(ranked),
        context_result=combined_input.context_result,
        knowledge_result=k_res,
        trace=trace,
    )
