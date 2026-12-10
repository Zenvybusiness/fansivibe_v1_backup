"""Internal / Test-Only Application Composition for Shared Personalization (D4.1).

Connects `SharedDecisionSession` / `ContextBuildResult` (D1.2/D1.5) to
`evaluate_personalization` (D4.1).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- Existing production scoring, ranking, and candidate eligibility remain untouched.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime

from app.application.decision_composition import SharedDecisionSession
from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import FavoriteTransition
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.decision_context import RequestContext
from app.domain.services.goal_evaluation import (
    GoalCandidateContext,
    SyntheticGoalEvaluationSpec,
)
from app.domain.services.knowledge_resolver import KnowledgeResolutionResult
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    PersonalizationEvaluationResult,
    PersonalizationResolvedInputBoundary,
    evaluate_personalization,
)


def evaluate_personalization_internal(
    *,
    context_result: ContextBuildResult | None = None,
    session: SharedDecisionSession | None = None,
    request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
    candidate: PersonalizationCandidateInput | None = None,
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
    personal_input: PersonalizationResolvedInputBoundary | None = None,
    goal_candidate: GoalCandidateContext | None = None,
    synthetic_goal_spec: SyntheticGoalEvaluationSpec | None = None,
    knowledge_result: KnowledgeResolutionResult | None = None,
    requested_beard_style: str | None = None,
    requested_palette: str | None = None,
    dismissed_suggestions: Mapping[str, Sequence[str]] | None = None,
    removed_preferences: Mapping[str, Sequence[str]] | None = None,
    decision_task: str = "personalization_evaluation",
) -> PersonalizationEvaluationResult:
    """Evaluate shared personalization using `SharedDecisionSession` or `ContextBuildResult`."""
    if session is not None:
        resolved_context = session.for_task_request(
            request_context,
            evaluation_time=evaluation_time,
        )
    elif context_result is not None:
        resolved_context = context_result
    else:
        raise ValueError("Either `session` or `context_result` must be provided.")

    return evaluate_personalization(
        resolved_context,
        candidate,
        wardrobe_items=wardrobe_items,
        saved_look_records=saved_look_records,
        feedback_records=feedback_records,
        wear_records=wear_records,
        discovery_events=discovery_events,
        behavioral_evidence=behavioral_evidence,
        favorite_transitions=favorite_transitions,
        evaluation_time=evaluation_time,
        personal_input=personal_input,
        goal_candidate=goal_candidate,
        synthetic_goal_spec=synthetic_goal_spec,
        knowledge_result=knowledge_result,
        requested_beard_style=requested_beard_style,
        requested_palette=requested_palette,
        dismissed_suggestions=dismissed_suggestions,
        removed_preferences=removed_preferences,
        decision_task=decision_task,
    )
