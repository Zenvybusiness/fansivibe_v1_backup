"""Style Progress router â€” H05.5-B owner-scoped goals & preparation tasks."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.schemas.style_progress import (
    AcceptOrDismissChallengeRequest,
    ChallengeActivityView,
    ChallengeSuggestionView,
    CorrectOrWithdrawActionRequest,
    CorrectOrWithdrawOutcomeRequest,
    CreatePreparationTaskRequest,
    CreateStyleProgressGoalRequest,
    CreateStyleRoutineRequest,
    JourneyEntryView,
    OutcomeNextActionView,
    PausePeriodView,
    PreparationProgressView,
    PreparationTaskMutationResponse,
    PreparationTaskView,
    ReportOutcomeRequest,
    ReportRealWorldActionRequest,
    RoutineCheckInMutationResponse,
    RoutineCheckInRequest,
    RoutineCheckInView,
    RoutineHistoryResponse,
    RoutineStreakView,
    ScheduleRevisionView,
    StyleActionMutationResponse,
    StyleActionsListResponse,
    StyleChallengeMutationResponse,
    StyleChallengesOverviewResponse,
    StyleChallengeView,
    StyleJourneyResponse,
    StyleOutcomeView,
    StyleProgressGoalMutationResponse,
    StyleProgressGoalView,
    StyleProgressSnapshotResponse,
    StyleRealWorldActionView,
    StyleRoutineMutationResponse,
    StyleRoutinesListResponse,
    StyleRoutineView,
    UnifiedStyleProgressResponse,
    UpdateChallengeRequest,
    UpdatePreparationTaskRequest,
    UpdateStyleProgressGoalRequest,
    UpdateStyleRoutineRequest,
    WeeklyActivityView,
    WeeklyReviewMetricView,
    WeeklyReviewReflectionStateView,
    WeeklyReviewResponse,
    DependencyStatusView,
    DerivedMilestoneView,
    DomainProgressMeasuresView,
    GrowthAchievementView,
    GrowthDomainView,
    GrowthMetricView,
    StyleGrowthView,
    NextUsefulActionView,
    PersonalRoadmapView,
    RoadmapGoalItemView,
    RoadmapOptionalDirectionView,
)
from app.application.style_actions_outcomes import (
    ActionWithOutcome,
    StyleActionOutcomeService,
)
from app.application.style_challenges import StyleChallengeService
from app.application.style_progress import StyleProgressGoalItem, StyleProgressService
from app.application.style_routines import StyleRoutineBundle, StyleRoutineService
from app.application.style_unified_progress import StyleUnifiedProgressService
from app.domain.ports.repositories import (
    StyleChallengeRecord,
    StyleOutcomeRecordData,
    StylePreparationTaskRecord,
    StyleRoutineCheckInRecord,
)
from app.domain.style_challenges import ChallengeEligibility
from app.domain.style_progress import PreparationProgressSummary
from app.infrastructure.db.repositories import (
    SavedLookRepositorySQL,
    StyleChallengeRepositorySQL,
    StyleOutcomeRepositorySQL,
    StylePreparationTaskRepositorySQL,
    StyleRealWorldActionRepositorySQL,
    StyleRoutineCheckInRepositorySQL,
    StyleRoutineRepositorySQL,
    UserEventRepositorySQL,
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/v1/style-progress", tags=["style-progress"])


def _progress_to_wire(summary: PreparationProgressSummary) -> PreparationProgressView:
    return PreparationProgressView(
        totalActiveTasks=summary.total_active_tasks,
        completedTasks=summary.completed_tasks,
        ratio=summary.ratio,
        allTasksCompleted=summary.all_tasks_completed,
    )


def _task_to_wire(task: StylePreparationTaskRecord) -> PreparationTaskView:
    return PreparationTaskView(
        taskId=task.id,
        goalId=task.goal_id,
        title=task.title,
        description=task.description,
        lifecycleState=task.lifecycle_state,  # type: ignore[arg-type]
        isCompleted=task.is_completed,
        completedAt=task.completed_at,
        source=task.source,  # type: ignore[arg-type]
        linkedResourceId=task.linked_resource_id,
        linkedResourceType=task.linked_resource_type,
        linkedResourceRevision=task.linked_resource_revision,
        sortOrder=task.sort_order,
        version=task.version,
        createdAt=task.created_at,
        updatedAt=task.updated_at,
    )


def _goal_item_to_wire(item: StyleProgressGoalItem) -> StyleProgressGoalView:
    g = item.goal
    return StyleProgressGoalView(
        goalId=UUID(str(g["goalId"])),
        category=g["category"],
        targetSubject=g.get("targetSubject"),
        desiredOutcome=g["desiredOutcome"],
        desiredChanges=g.get("desiredChanges"),
        preserveCharacteristics=g.get("preserveCharacteristics"),
        acceptableTradeoffs=g.get("acceptableTradeoffs"),
        priority=g.get("priority"),
        priorityRank=g.get("priorityRank"),
        targetDate=g.get("targetDate"),
        successCriteria=g.get("successCriteria"),
        status=g.get("status", "planned"),
        linkedReferenceId=g.get("linkedReferenceId"),
        linkedReferenceDomain=g.get("linkedReferenceDomain"),
        linkedReferenceRevision=g.get("linkedReferenceRevision"),
        createdAt=g["createdAt"],
        updatedAt=g["updatedAt"],
        source=g.get("source", "user"),
        preparationProgress=_progress_to_wire(item.preparation_progress),
        tasks=[_task_to_wire(t) for t in item.tasks],
    )


def _service(db: Session) -> StyleProgressService:
    return StyleProgressService(
        user_state=UserStateRepositorySQL(db),
        tasks=StylePreparationTaskRepositorySQL(db),
    )


@router.get(
    "",
    response_model=StyleProgressSnapshotResponse,
    responses={401: {"model": dict}, 404: {"model": dict}},
)
def get_style_progress(
    response: Response,
    includeArchivedTasks: bool = Query(default=False),
    includeInactiveGoals: bool = Query(default=True),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleProgressSnapshotResponse:
    response.headers["Cache-Control"] = "no-store"
    snapshot = _service(db).get_snapshot(
        user_id=user_id,
        include_archived_tasks=includeArchivedTasks,
        include_inactive_goals=includeInactiveGoals,
    )
    return StyleProgressSnapshotResponse(
        profileVersion=snapshot.profile_version,
        goals=[_goal_item_to_wire(item) for item in snapshot.goals],
    )


@router.post(
    "/goals",
    response_model=StyleProgressGoalMutationResponse,
    responses={401: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def create_style_progress_goal(
    request: CreateStyleProgressGoalRequest,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleProgressGoalMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    fields = request.model_dump(
        exclude={"expectedVersion", "idempotencyKey"},
        exclude_none=True,
    )
    version, item = _service(db).create_goal(
        user_id=user_id,
        expected_version=request.expectedVersion,
        fields=fields,
        idempotency_key=request.idempotencyKey or idempotency_key_header,
    )
    db.commit()
    return StyleProgressGoalMutationResponse(
        profileVersion=version,
        goal=_goal_item_to_wire(item),
    )


@router.patch(
    "/goals/{goal_id}",
    response_model=StyleProgressGoalMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def update_style_progress_goal(
    goal_id: UUID,
    request: UpdateStyleProgressGoalRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleProgressGoalMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    fields = request.model_dump(exclude={"expectedVersion"}, exclude_unset=True)
    version, item = _service(db).update_goal(
        user_id=user_id,
        goal_id=goal_id,
        expected_version=request.expectedVersion,
        fields=fields,
    )
    db.commit()
    return StyleProgressGoalMutationResponse(
        profileVersion=version,
        goal=_goal_item_to_wire(item),
    )


@router.post(
    "/goals/{goal_id}/tasks",
    response_model=PreparationTaskMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def create_preparation_task(
    goal_id: UUID,
    request: CreatePreparationTaskRequest,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> PreparationTaskMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    task, progress = _service(db).create_task(
        user_id=user_id,
        goal_id=goal_id,
        title=request.title,
        description=request.description,
        source=request.source,
        linked_resource_id=request.linkedResourceId,
        linked_resource_type=request.linkedResourceType,
        linked_resource_revision=request.linkedResourceRevision,
        sort_order=request.sortOrder,
        idempotency_key=request.idempotencyKey or idempotency_key_header,
    )
    db.commit()
    return PreparationTaskMutationResponse(
        task=_task_to_wire(task),
        preparationProgress=_progress_to_wire(progress),
    )


def _routine_service(db: Session) -> StyleRoutineService:
    return StyleRoutineService(
        routines=StyleRoutineRepositorySQL(db),
        check_ins=StyleRoutineCheckInRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        wardrobe=WardrobeItemRepositorySQL(db),
        actions=StyleRealWorldActionRepositorySQL(db),
    )


def _checkin_to_wire(rec: StyleRoutineCheckInRecord) -> RoutineCheckInView:
    return RoutineCheckInView(
        checkInId=rec.id,
        routineId=rec.routine_id,
        scheduledDate=rec.scheduled_date,
        scheduleRevision=rec.schedule_revision,
        status=rec.status,
        completedAt=rec.completed_at,
        correctedAt=rec.corrected_at,
        correctionReason=rec.correction_reason,
        version=rec.version,
        createdAt=rec.created_at,
        updatedAt=rec.updated_at,
    )


def _bundle_to_wire(bundle: StyleRoutineBundle) -> StyleRoutineView:
    r = bundle.routine
    s = bundle.streak
    w = s.weekly_summary
    return StyleRoutineView(
        routineId=r.id,
        goalId=r.goal_id,
        linkedResourceId=r.linked_resource_id,
        linkedResourceType=r.linked_resource_type,
        linkedResourceRevision=r.linked_resource_revision,
        linkedResourceStatus=bundle.linked_resource_status,
        title=r.title,
        description=r.description,
        domain=r.domain,
        source=r.source,
        explicitlyAccepted=r.explicitly_accepted,
        lifecycleState=r.lifecycle_state,
        timezone=r.timezone,
        currentScheduleRevision=r.current_schedule_revision,
        scheduleRevisions=[ScheduleRevisionView(**rev) for rev in r.schedule_revisions],
        pausePeriods=[PausePeriodView(**p) for p in r.pause_periods],
        startedOn=r.started_on,
        version=r.version,
        streak=RoutineStreakView(
            currentStreak=s.current_streak,
            longestStreak=s.longest_streak,
            completedEligiblePeriods=s.completed_eligible_periods,
            missedEligiblePeriods=s.missed_eligible_periods,
            openCurrentPeriod=s.open_current_period,
            todayEligible=s.today_eligible,
            todayCompleted=s.today_completed,
            weeklySummary=WeeklyActivityView(
                weekStart=w.week_start,
                weekEnd=w.week_end,
                scheduledDays=w.scheduled_days,
                completedDays=w.completed_days,
                missedDays=w.missed_days,
                openDays=w.open_days,
                completedDates=list(w.completed_dates),
            ),
        ),
        recentCheckIns=[_checkin_to_wire(ci) for ci in bundle.recent_check_ins],
        createdAt=r.created_at,
        updatedAt=r.updated_at,
    )


@router.get(
    "/routines",
    response_model=StyleRoutinesListResponse,
    responses={401: {"model": dict}},
)
def list_style_routines(
    response: Response,
    include_archived: bool = Query(default=False, alias="includeArchived"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleRoutinesListResponse:
    response.headers["Cache-Control"] = "no-store"
    bundles = _routine_service(db).list_routines(
        user_id=user_id, include_archived=include_archived
    )
    return StyleRoutinesListResponse(
        routines=[_bundle_to_wire(b) for b in bundles]
    )


@router.post(
    "/routines",
    response_model=StyleRoutineMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def create_style_routine(
    request: CreateStyleRoutineRequest,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleRoutineMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    idem_key = request.idempotencyKey or idempotency_key_header
    bundle = _routine_service(db).create_routine(
        user_id=user_id,
        title=request.title,
        description=request.description,
        domain=request.domain,
        schedule_kind=request.scheduleKind,
        weekdays=request.weekdays,
        timezone_name=request.timezone,
        goal_id=request.goalId,
        linked_resource_id=request.linkedResourceId,
        linked_resource_type=request.linkedResourceType,
        linked_resource_revision=request.linkedResourceRevision,
        source=request.source,
        explicitly_accepted=request.explicitlyAccepted,
        idempotency_key=idem_key,
    )
    db.commit()
    return StyleRoutineMutationResponse(routine=_bundle_to_wire(bundle))


@router.patch(
    "/routines/{routine_id}",
    response_model=StyleRoutineMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def update_style_routine(
    routine_id: UUID,
    request: UpdateStyleRoutineRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleRoutineMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    provided = request.model_fields_set
    bundle = _routine_service(db).update_routine(
        user_id=user_id,
        routine_id=routine_id,
        expected_version=request.expectedVersion,
        title=request.title if "title" in provided else None,
        description=request.description,
        description_set="description" in provided,
        domain=request.domain if "domain" in provided else None,
        lifecycle_state=request.lifecycleState if "lifecycleState" in provided else None,
        schedule_kind=request.scheduleKind if "scheduleKind" in provided else None,
        weekdays=request.weekdays if "weekdays" in provided else None,
        timezone_name=request.timezone if "timezone" in provided else None,
    )
    db.commit()
    return StyleRoutineMutationResponse(routine=_bundle_to_wire(bundle))


@router.post(
    "/routines/{routine_id}/check-ins",
    response_model=RoutineCheckInMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def record_routine_check_in(
    routine_id: UUID,
    request: RoutineCheckInRequest,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> RoutineCheckInMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    idem_key = request.idempotencyKey or idempotency_key_header
    ci, bundle = _routine_service(db).record_check_in(
        user_id=user_id,
        routine_id=routine_id,
        action=request.action,
        scheduled_date=request.scheduledDate,
        correction_reason=request.correctionReason,
        idempotency_key=idem_key,
    )
    db.commit()
    return RoutineCheckInMutationResponse(
        checkIn=_checkin_to_wire(ci),
        routine=_bundle_to_wire(bundle),
    )


@router.get(
    "/routines/{routine_id}/history",
    response_model=RoutineHistoryResponse,
    responses={401: {"model": dict}, 404: {"model": dict}},
)
def get_routine_history(
    routine_id: UUID,
    response: Response,
    limit: int = Query(default=30, ge=1, le=90),
    offset: int = Query(default=0, ge=0),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> RoutineHistoryResponse:
    response.headers["Cache-Control"] = "no-store"
    page = _routine_service(db).get_history(
        user_id=user_id, routine_id=routine_id, limit=limit, offset=offset
    )
    return RoutineHistoryResponse(
        routineId=page.routine.id,
        items=[_checkin_to_wire(ci) for ci in page.items],
        limit=page.limit,
        offset=page.offset,
    )


# ---------------------------------------------------------------------------
# H05.5-D Â· Style Challenges, Real-World Actions, Outcomes & Journey
# ---------------------------------------------------------------------------


def _challenge_service(db: Session) -> StyleChallengeService:
    return StyleChallengeService(
        challenges=StyleChallengeRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        wardrobe=WardrobeItemRepositorySQL(db),
        routines=StyleRoutineRepositorySQL(db),
    )


def _action_outcome_service(db: Session) -> StyleActionOutcomeService:
    return StyleActionOutcomeService(
        actions=StyleRealWorldActionRepositorySQL(db),
        outcomes=StyleOutcomeRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        challenges=StyleChallengeRepositorySQL(db),
        wardrobe=WardrobeItemRepositorySQL(db),
        routines=StyleRoutineRepositorySQL(db),
        check_ins=StyleRoutineCheckInRepositorySQL(db),
    )


def _suggestion_to_wire(item: ChallengeEligibility) -> ChallengeSuggestionView:
    d = item.definition
    return ChallengeSuggestionView(
        challengeKey=d.challenge_key,
        revision=d.revision,
        title=d.title,
        description=d.description,
        purpose=d.purpose,
        domain=d.domain,
        requiredResources=list(d.required_resources),
        activities=[
            ChallengeActivityView(
                stepId=a.step_id,
                label=a.label,
                requiresConfirmation=a.requires_confirmation,
                completed=False,
                completedAt=None,
                evidenceConfirmed=False,
            )
            for a in d.activities
        ],
        completionCriteria=list(d.completion_criteria),
        evidenceAuthority=d.evidence_authority,
        destination=d.destination,
        actionLabel=d.action_label,
        eligible=item.eligible,
        ineligibleReason=item.ineligible_reason,
        alternativeHint=d.alternative_hint,
    )


def _challenge_to_wire(rec: StyleChallengeRecord) -> StyleChallengeView:
    activities: list[ChallengeActivityView] = []
    for raw in rec.activities_state:
        completed_raw = raw.get("completedAt")
        completed_dt = (
            datetime.fromisoformat(completed_raw.replace("Z", "+00:00"))
            if isinstance(completed_raw, str) and completed_raw
            else None
        )
        activities.append(
            ChallengeActivityView(
                stepId=str(raw.get("stepId") or ""),
                label=str(raw.get("label") or ""),
                requiresConfirmation=bool(raw.get("requiresConfirmation", True)),
                completed=bool(raw.get("completed", False)),
                completedAt=completed_dt,
                evidenceConfirmed=bool(raw.get("evidenceConfirmed", False)),
            )
        )
    return StyleChallengeView(
        challengeId=rec.id,
        challengeKey=rec.challenge_key,
        challengeRevision=rec.challenge_revision,
        title=rec.title,
        domain=rec.domain,
        status=rec.status,  # type: ignore[arg-type]
        explicitlyAccepted=rec.explicitly_accepted,
        goalId=rec.goal_id,
        linkedResourceId=rec.linked_resource_id,
        linkedResourceType=rec.linked_resource_type,
        linkedResourceRevision=rec.linked_resource_revision,
        activities=activities,
        progressCompleted=rec.progress_completed,
        progressTotal=rec.progress_total,
        customerConfirmationNote=rec.customer_confirmation_note,
        acceptedAt=rec.accepted_at,
        pausedAt=rec.paused_at,
        completedAt=rec.completed_at,
        withdrawnAt=rec.withdrawn_at,
        version=rec.version,
        createdAt=rec.created_at,
        updatedAt=rec.updated_at,
    )


def _outcome_to_wire(rec: StyleOutcomeRecordData) -> StyleOutcomeView:
    return StyleOutcomeView(
        outcomeId=rec.id,
        actionId=rec.action_id,
        outcome=rec.outcome,  # type: ignore[arg-type]
        feedbackNote=rec.feedback_note,
        purpose=rec.purpose,
        provenance=rec.provenance,
        lifecycleState=rec.lifecycle_state,  # type: ignore[arg-type]
        correctionReason=rec.correction_reason,
        correctedAt=rec.corrected_at,
        withdrawnAt=rec.withdrawn_at,
        recordedAt=rec.recorded_at,
        version=rec.version,
        createdAt=rec.created_at,
        updatedAt=rec.updated_at,
    )


def _action_to_wire(bundle: ActionWithOutcome) -> StyleRealWorldActionView:
    a = bundle.action
    return StyleRealWorldActionView(
        actionId=a.id,
        actionType=a.action_type,  # type: ignore[arg-type]
        title=a.title,
        goalId=a.goal_id,
        challengeId=a.challenge_id,
        decisionId=a.decision_id,
        linkedResourceId=a.linked_resource_id,
        linkedResourceType=a.linked_resource_type,
        linkedResourceRevision=a.linked_resource_revision,
        occurredOn=a.occurred_on,
        datePrecision=a.date_precision,  # type: ignore[arg-type]
        approximatePeriod=a.approximate_period,
        explicitlyConfirmed=a.explicitly_confirmed,
        source=a.source,  # type: ignore[arg-type]
        lifecycleState=a.lifecycle_state,  # type: ignore[arg-type]
        correctionReason=a.correction_reason,
        correctedAt=a.corrected_at,
        withdrawnAt=a.withdrawn_at,
        recordedAt=a.recorded_at,
        version=a.version,
        createdAt=a.created_at,
        updatedAt=a.updated_at,
        outcome=_outcome_to_wire(bundle.outcome) if bundle.outcome is not None else None,
        nextAction=OutcomeNextActionView(
            kind=bundle.next_action.kind,  # type: ignore[arg-type]
            title=bundle.next_action.title,
            description=bundle.next_action.description,
            destination=bundle.next_action.destination,
            editableDraft=bundle.next_action.editable_draft,
        ),
    )


@router.get(
    "/challenges",
    response_model=StyleChallengesOverviewResponse,
    responses={401: {"model": dict}, 404: {"model": dict}},
)
def get_style_challenges(
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleChallengesOverviewResponse:
    response.headers["Cache-Control"] = "no-store"
    overview = _challenge_service(db).list_challenges(user_id=user_id)
    return StyleChallengesOverviewResponse(
        eligibleSuggestions=[_suggestion_to_wire(s) for s in overview.eligible_suggestions],
        unavailableSuggestions=[_suggestion_to_wire(s) for s in overview.unavailable_suggestions],
        challenges=[_challenge_to_wire(c) for c in overview.challenges],
    )


@router.post(
    "/challenges",
    response_model=StyleChallengeMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def accept_or_dismiss_challenge(
    request: AcceptOrDismissChallengeRequest,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleChallengeMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    rec = _challenge_service(db).accept_or_dismiss(
        user_id=user_id,
        challenge_key=request.challengeKey,
        action=request.action,
        explicitly_accepted=request.explicitlyAccepted,
        goal_id=request.goalId,
        linked_resource_id=request.linkedResourceId,
        linked_resource_type=request.linkedResourceType,
        linked_resource_revision=request.linkedResourceRevision,
        idempotency_key=idempotency_key_header or request.idempotencyKey,
    )
    db.commit()
    return StyleChallengeMutationResponse(challenge=_challenge_to_wire(rec))


@router.patch(
    "/challenges/{challenge_id}",
    response_model=StyleChallengeMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def update_style_challenge(
    challenge_id: UUID,
    request: UpdateChallengeRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleChallengeMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    rec = _challenge_service(db).update_challenge(
        user_id=user_id,
        challenge_id=challenge_id,
        expected_version=request.expectedVersion,
        action=request.action,
        step_id=request.stepId,
        step_completed=request.stepCompleted,
        evidence_confirmed=request.evidenceConfirmed,
        customer_confirmation_note=request.customerConfirmationNote,
    )
    db.commit()
    return StyleChallengeMutationResponse(challenge=_challenge_to_wire(rec))


@router.get(
    "/actions",
    response_model=StyleActionsListResponse,
    responses={401: {"model": dict}},
)
def list_real_world_actions(
    response: Response,
    includeWithdrawn: bool = Query(default=True),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleActionsListResponse:
    response.headers["Cache-Control"] = "no-store"
    items = _action_outcome_service(db).list_actions(
        user_id=user_id, include_withdrawn=includeWithdrawn
    )
    return StyleActionsListResponse(items=[_action_to_wire(i) for i in items])


@router.post(
    "/actions",
    response_model=StyleActionMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def report_real_world_action(
    request: ReportRealWorldActionRequest,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleActionMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    bundle = _action_outcome_service(db).report_action(
        user_id=user_id,
        action_type=request.actionType,
        title=request.title,
        explicitly_confirmed=request.explicitlyConfirmed,
        date_precision=request.datePrecision,
        occurred_on=request.occurredOn,
        approximate_period=request.approximatePeriod,
        goal_id=request.goalId,
        challenge_id=request.challengeId,
        decision_id=request.decisionId,
        linked_resource_id=request.linkedResourceId,
        linked_resource_type=request.linkedResourceType,
        linked_resource_revision=request.linkedResourceRevision,
        idempotency_key=idempotency_key_header or request.idempotencyKey,
    )
    db.commit()
    return StyleActionMutationResponse(item=_action_to_wire(bundle))


@router.patch(
    "/actions/{action_id}",
    response_model=StyleActionMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def correct_or_withdraw_real_world_action(
    action_id: UUID,
    request: CorrectOrWithdrawActionRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleActionMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    bundle = _action_outcome_service(db).correct_or_withdraw_action(
        user_id=user_id,
        action_id=action_id,
        expected_version=request.expectedVersion,
        operation=request.operation,
        title=request.title,
        date_precision=request.datePrecision,
        occurred_on=request.occurredOn,
        approximate_period=request.approximatePeriod,
        correction_reason=request.correctionReason,
    )
    db.commit()
    return StyleActionMutationResponse(item=_action_to_wire(bundle))


@router.post(
    "/actions/{action_id}/outcome",
    response_model=StyleActionMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def report_action_outcome(
    action_id: UUID,
    request: ReportOutcomeRequest,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleActionMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    bundle = _action_outcome_service(db).report_outcome(
        user_id=user_id,
        action_id=action_id,
        outcome=request.outcome,
        feedback_note=request.feedbackNote,
        idempotency_key=idempotency_key_header or request.idempotencyKey,
    )
    db.commit()
    return StyleActionMutationResponse(item=_action_to_wire(bundle))


@router.patch(
    "/outcomes/{outcome_id}",
    response_model=StyleActionMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def correct_or_withdraw_outcome(
    outcome_id: UUID,
    request: CorrectOrWithdrawOutcomeRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleActionMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    bundle = _action_outcome_service(db).correct_or_withdraw_outcome(
        user_id=user_id,
        outcome_id=outcome_id,
        expected_version=request.expectedVersion,
        operation=request.operation,
        outcome=request.outcome,
        feedback_note=request.feedbackNote,
        correction_reason=request.correctionReason,
    )
    db.commit()
    return StyleActionMutationResponse(item=_action_to_wire(bundle))


@router.get(
    "/journey",
    response_model=StyleJourneyResponse,
    responses={401: {"model": dict}, 404: {"model": dict}},
)
def get_style_journey(
    response: Response,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StyleJourneyResponse:
    response.headers["Cache-Control"] = "no-store"
    page = _action_outcome_service(db).get_journey(
        user_id=user_id, limit=limit, offset=offset
    )
    return StyleJourneyResponse(
        items=[
            JourneyEntryView(
                entryId=e.entry_id,
                kind=e.kind,
                title=e.title,
                detail=e.detail,
                occurredAt=e.occurred_at,
                lifecycleState=e.lifecycle_state,
                linkedId=e.linked_id,
            )
            for e in page.entries
        ],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.patch(
    "/tasks/{task_id}",
    response_model=PreparationTaskMutationResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def update_preparation_task(
    task_id: UUID,
    request: UpdatePreparationTaskRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> PreparationTaskMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    provided = request.model_fields_set
    task, progress = _service(db).update_task(
        user_id=user_id,
        task_id=task_id,
        expected_version=request.expectedVersion,
        title=request.title if "title" in provided else None,
        description=request.description,
        description_set="description" in provided,
        lifecycle_state=request.lifecycleState if "lifecycleState" in provided else None,
        is_completed=request.isCompleted if "isCompleted" in provided else None,
        sort_order=request.sortOrder if "sortOrder" in provided else None,
    )
    db.commit()
    return PreparationTaskMutationResponse(
        task=_task_to_wire(task),
        preparationProgress=_progress_to_wire(progress),
    )


def _unified_service(db: Session) -> StyleUnifiedProgressService:
    return StyleUnifiedProgressService(
        user_state=UserStateRepositorySQL(db),
        tasks=StylePreparationTaskRepositorySQL(db),
        routines=StyleRoutineRepositorySQL(db),
        check_ins=StyleRoutineCheckInRepositorySQL(db),
        challenges=StyleChallengeRepositorySQL(db),
        actions=StyleRealWorldActionRepositorySQL(db),
        outcomes=StyleOutcomeRepositorySQL(db),
        wardrobe=WardrobeItemRepositorySQL(db),
        saved_looks=SavedLookRepositorySQL(db),
        events=UserEventRepositorySQL(db),
    )


def _weekly_review_to_wire(review) -> WeeklyReviewResponse:
    return WeeklyReviewResponse(
        weekOffset=review.week_offset,
        weekStart=review.week_start,
        weekEnd=review.week_end,
        reviewTimezone=review.review_timezone,
        timezoneIsFallback=review.timezone_is_fallback,
        isCurrentWeek=review.is_current_week,
        isIncompleteWeek=review.is_incomplete_week,
        periodLabel=review.period_label,
        dataStatus=review.data_status,
        metrics=[
            WeeklyReviewMetricView(
                metricKey=m.metric_key,
                label=m.label,
                count=m.count,
                countingUnit=m.counting_unit,
                isSelfReported=m.is_self_reported,
                limitation=m.limitation,
            )
            for m in review.metrics
        ],
        limitations=review.limitations,
        reflection=WeeklyReviewReflectionStateView(
            persistenceAvailable=review.reflection.persistence_available,
            prompts=list(review.reflection.prompts),
            statusMessage=review.reflection.status_message,
        ),
    )


@router.get(
    "/unified",
    response_model=UnifiedStyleProgressResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 422: {"model": dict}},
)
def get_unified_style_progress(
    response: Response,
    timezone: Optional[str] = Query(default=None),
    weekOffset: int = Query(default=0, ge=0, le=26),
    dismissedKeys: Optional[str] = Query(default=None),
    explicitIntention: Optional[str] = Query(default=None),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> UnifiedStyleProgressResponse:
    response.headers["Cache-Control"] = "no-store"
    dismissed_set = (
        {k.strip() for k in dismissedKeys.split(",") if k.strip()}
        if isinstance(dismissedKeys, str) and dismissedKeys.strip()
        else frozenset()
    )
    proj = _unified_service(db).get_unified_projection(
        user_id=user_id,
        timezone_override=timezone,
        week_offset=weekOffset,
        dismissed_keys=set(dismissed_set),
        explicit_intention=explicitIntention,
    )
    return UnifiedStyleProgressResponse(
        dataStatus=proj.data_status,
        customerStateKind=proj.customer_state_kind,
        dependencyStatuses=[
            DependencyStatusView(domain=d.domain, status=d.status, detail=d.detail)
            for d in proj.dependency_statuses
        ],
        measures=DomainProgressMeasuresView(
            activeGoals=proj.measures.active_goals,
            pausedGoals=proj.measures.paused_goals,
            completedGoals=proj.measures.completed_goals,
            prepTasksCompleted=proj.measures.prep_tasks_completed,
            prepTasksTotal=proj.measures.prep_tasks_total,
            activeRoutines=proj.measures.active_routines,
            pausedRoutines=proj.measures.paused_routines,
            routinesEligibleToday=proj.measures.routines_eligible_today,
            routinesCompletedToday=proj.measures.routines_completed_today,
            bestCurrentRoutineStreak=proj.measures.best_current_routine_streak,
            activeChallenges=proj.measures.active_challenges,
            completedChallenges=proj.measures.completed_challenges,
            eligibleChallengeSuggestions=proj.measures.eligible_challenge_suggestions,
            reportedActionsActive=proj.measures.reported_actions_active,
            actionsAwaitingReflection=proj.measures.actions_awaiting_reflection,
            outcomeReflectionsActive=proj.measures.outcome_reflections_active,
        ),
        roadmap=PersonalRoadmapView(
            currentFocusGoalId=proj.roadmap.current_focus_goal_id,
            activeGoals=[
                RoadmapGoalItemView(
                    goalId=g.goal_id,
                    category=g.category,
                    title=g.title,
                    status=g.status,
                    priorityRank=g.priority_rank,
                    prepCompleted=g.prep_completed,
                    prepTotal=g.prep_total,
                    isAcceptedGoal=g.is_accepted_goal,
                    isCurrentFocus=g.is_current_focus,
                )
                for g in proj.roadmap.active_goals
            ],
            pausedGoals=[
                RoadmapGoalItemView(
                    goalId=g.goal_id,
                    category=g.category,
                    title=g.title,
                    status=g.status,
                    priorityRank=g.priority_rank,
                    prepCompleted=g.prep_completed,
                    prepTotal=g.prep_total,
                    isAcceptedGoal=g.is_accepted_goal,
                    isCurrentFocus=g.is_current_focus,
                )
                for g in proj.roadmap.paused_goals
            ],
            completedGoals=[
                RoadmapGoalItemView(
                    goalId=g.goal_id,
                    category=g.category,
                    title=g.title,
                    status=g.status,
                    priorityRank=g.priority_rank,
                    prepCompleted=g.prep_completed,
                    prepTotal=g.prep_total,
                    isAcceptedGoal=g.is_accepted_goal,
                    isCurrentFocus=g.is_current_focus,
                )
                for g in proj.roadmap.completed_goals
            ],
            optionalDirections=[
                RoadmapOptionalDirectionView(
                    directionId=d.direction_id,
                    title=d.title,
                    description=d.description,
                    destination=d.destination,
                    isAcceptedGoal=d.is_accepted_goal,
                )
                for d in proj.roadmap.optional_directions
            ],
            hasUnfinishedPreparation=proj.roadmap.has_unfinished_preparation,
        ),
        nextActions=[
            NextUsefulActionView(
                actionKey=a.action_key,
                priorityTier=a.priority_tier,
                kind=a.kind,
                title=a.title,
                description=a.description,
                destination=a.destination,
                supportingRecordId=a.supporting_record_id,
                supportingRecordType=a.supporting_record_type,
                editableDraft=a.editable_draft,
                dismissible=a.dismissible,
            )
            for a in proj.next_actions
        ],
        weeklyReview=_weekly_review_to_wire(proj.weekly_review),
        milestones=[
            DerivedMilestoneView(
                milestoneId=m.definition.milestone_id,
                revision=m.definition.revision,
                title=m.definition.title,
                purpose=m.definition.purpose,
                qualifyingEvidence=m.definition.qualifying_evidence,
                scope=m.definition.scope,
                reconciliationRule=m.definition.reconciliation_rule,
                safeWording=m.definition.safe_wording,
                qualified=m.qualified,
                achievedAt=m.achieved_at,
                achievedDateKnown=m.achieved_date_known,
                supportingRecordId=m.supporting_record_id,
            )
            for m in proj.milestones
        ],
        growth=StyleGrowthView(
            metrics=[
                GrowthMetricView(
                    metricKey=m.metric_key,
                    title=m.title,
                    count=m.count,
                    available=m.available,
                    qualifyingEvidence=m.qualifying_evidence,
                    exclusions=m.exclusions,
                )
                for m in proj.growth.metrics
            ],
            domains=[
                GrowthDomainView(
                    domainKey=d.domain_key,
                    title=d.title,
                    state=d.state,
                    evidence=d.evidence,
                )
                for d in proj.growth.domains
            ],
            achievements=[
                GrowthAchievementView(
                    achievementId=a.achievement_id,
                    title=a.title,
                    qualified=a.qualified,
                    achievedAt=a.achieved_at,
                    achievedDateKnown=a.achieved_date_known,
                    supportingRecordId=a.supporting_record_id,
                    reconciliation=a.reconciliation,
                )
                for a in proj.growth.achievements
            ],
        ),
    )


@router.get(
    "/weekly-review",
    response_model=WeeklyReviewResponse,
    responses={401: {"model": dict}, 404: {"model": dict}, 422: {"model": dict}},
)
def get_weekly_review(
    response: Response,
    timezone: Optional[str] = Query(default=None),
    weekOffset: int = Query(default=0, ge=0, le=26),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> WeeklyReviewResponse:
    response.headers["Cache-Control"] = "no-store"
    review = _unified_service(db).get_weekly_review(
        user_id=user_id,
        timezone_override=timezone,
        week_offset=weekOffset,
    )
    return _weekly_review_to_wire(review)

