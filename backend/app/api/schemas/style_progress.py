"""Wire schemas for H05.5-A/B Style Progress endpoints (`/v1/style-progress`)."""

from __future__ import annotations

from datetime import date, datetime
import re
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.structured_goals import G4_TEXT_FIELDS, SUBJECTS


class PreparationProgressView(BaseModel):
    totalActiveTasks: int
    completedTasks: int
    ratio: float
    allTasksCompleted: bool


class PreparationTaskView(BaseModel):
    taskId: UUID
    goalId: UUID
    title: str
    description: Optional[str] = None
    lifecycleState: Literal["active", "archived"]
    isCompleted: bool
    completedAt: Optional[datetime] = None
    source: Literal["user", "qualified_template"]
    linkedResourceId: Optional[str] = None
    linkedResourceType: Optional[str] = None
    linkedResourceRevision: Optional[str] = None
    linkedResourceStatus: Optional[str] = None
    sortOrder: int
    version: int
    createdAt: datetime
    updatedAt: datetime


class StyleProgressGoalView(BaseModel):
    goalId: UUID
    category: str
    targetSubject: Optional[str] = None
    desiredOutcome: str
    desiredChanges: Optional[str] = None
    preserveCharacteristics: Optional[str] = None
    acceptableTradeoffs: Optional[str] = None
    priority: Optional[Literal["low", "medium", "high"]] = None
    priorityRank: Optional[int] = None
    targetDate: Optional[str] = None
    successCriteria: Optional[str] = None
    status: Literal["planned", "in_progress", "paused", "completed", "cancelled"]
    linkedReferenceId: Optional[str] = None
    linkedReferenceDomain: Optional[str] = None
    linkedReferenceRevision: Optional[str] = None
    createdAt: str
    updatedAt: str
    source: Literal["user"]
    preparationProgress: PreparationProgressView
    tasks: list[PreparationTaskView] = Field(default_factory=list)


class StyleProgressSnapshotResponse(BaseModel):
    profileVersion: int
    goals: list[StyleProgressGoalView]


class CreateStyleProgressGoalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=0, strict=True)
    category: str
    targetSubject: Optional[str] = None
    desiredOutcome: str = Field(min_length=1, max_length=500)
    desiredChanges: Optional[str] = Field(default=None, max_length=500)
    preserveCharacteristics: Optional[str] = Field(default=None, max_length=500)
    acceptableTradeoffs: Optional[str] = Field(default=None, max_length=500)
    priority: Optional[Literal["low", "medium", "high"]] = None
    priorityRank: Optional[int] = Field(default=None, ge=0, le=1000, strict=True)
    targetDate: Optional[str] = None
    successCriteria: Optional[str] = Field(default=None, max_length=500)
    status: Literal["planned", "in_progress", "paused"] = "planned"
    linkedReferenceId: Optional[str] = Field(default=None, max_length=128)
    linkedReferenceDomain: Optional[str] = Field(default=None, max_length=64)
    linkedReferenceRevision: Optional[str] = Field(default=None, max_length=64)
    idempotencyKey: Optional[str] = Field(default=None, min_length=1, max_length=128)

    @field_validator("desiredOutcome", *G4_TEXT_FIELDS, "successCriteria", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if value not in SUBJECTS:
            raise ValueError("unsupported goal category")
        return value

    @field_validator("targetDate")
    @classmethod
    def validate_date(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                raise ValueError("must use YYYY-MM-DD")
            date.fromisoformat(value)
        return value


class UpdateStyleProgressGoalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=0, strict=True)
    category: Optional[str] = None
    targetSubject: Optional[str] = None
    desiredOutcome: Optional[str] = Field(default=None, min_length=1, max_length=500)
    desiredChanges: Optional[str] = Field(default=None, max_length=500)
    preserveCharacteristics: Optional[str] = Field(default=None, max_length=500)
    acceptableTradeoffs: Optional[str] = Field(default=None, max_length=500)
    priority: Optional[Literal["low", "medium", "high"]] = None
    priorityRank: Optional[int] = Field(default=None, ge=0, le=1000, strict=True)
    targetDate: Optional[str] = None
    successCriteria: Optional[str] = Field(default=None, max_length=500)
    status: Optional[Literal["planned", "in_progress", "paused", "completed", "cancelled"]] = None
    linkedReferenceId: Optional[str] = Field(default=None, max_length=128)
    linkedReferenceDomain: Optional[str] = Field(default=None, max_length=64)
    linkedReferenceRevision: Optional[str] = Field(default=None, max_length=64)

    @field_validator("desiredOutcome", *G4_TEXT_FIELDS, "successCriteria", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in SUBJECTS:
            raise ValueError("unsupported goal category")
        return value

    @field_validator("targetDate")
    @classmethod
    def validate_date(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                raise ValueError("must use YYYY-MM-DD")
            date.fromisoformat(value)
        return value


class StyleProgressGoalMutationResponse(BaseModel):
    profileVersion: int
    goal: StyleProgressGoalView


class CreatePreparationTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=500)
    source: Literal["user", "qualified_template"] = "user"
    linkedResourceId: Optional[str] = Field(default=None, max_length=128)
    linkedResourceType: Optional[str] = Field(default=None, max_length=64)
    linkedResourceRevision: Optional[str] = Field(default=None, max_length=64)
    sortOrder: Optional[int] = Field(default=None, ge=0, strict=True)
    idempotencyKey: Optional[str] = Field(default=None, min_length=1, max_length=128)

    @field_validator("title", "description", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class UpdatePreparationTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=1, strict=True)
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=500)
    lifecycleState: Optional[Literal["active", "archived"]] = None
    isCompleted: Optional[bool] = None
    sortOrder: Optional[int] = Field(default=None, ge=0, strict=True)

    @field_validator("title", "description", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class PreparationTaskMutationResponse(BaseModel):
    task: PreparationTaskView
    preparationProgress: PreparationProgressView


class ScheduleRevisionView(BaseModel):
    revision: int
    kind: Literal["daily", "weekly", "custom_weekdays"]
    weekdays: list[int]
    effectiveFrom: date
    createdAt: str


class PausePeriodView(BaseModel):
    pausedOn: date
    resumedOn: Optional[date] = None


class WeeklyActivityView(BaseModel):
    weekStart: date
    weekEnd: date
    scheduledDays: int
    completedDays: int
    missedDays: int
    openDays: int
    completedDates: list[date]


class RoutineStreakView(BaseModel):
    currentStreak: int
    longestStreak: int
    completedEligiblePeriods: int
    missedEligiblePeriods: int
    openCurrentPeriod: bool
    todayEligible: bool
    todayCompleted: bool
    weeklySummary: WeeklyActivityView


class RoutineCheckInView(BaseModel):
    checkInId: UUID
    routineId: UUID
    scheduledDate: date
    scheduleRevision: int
    status: Literal["completed", "undone"]
    completedAt: Optional[datetime] = None
    correctedAt: Optional[datetime] = None
    correctionReason: Optional[str] = None
    version: int
    createdAt: datetime
    updatedAt: datetime


class StyleRoutineView(BaseModel):
    routineId: UUID
    goalId: Optional[UUID] = None
    linkedResourceId: Optional[str] = None
    linkedResourceType: Optional[str] = None
    linkedResourceRevision: Optional[str] = None
    linkedResourceStatus: Optional[str] = None
    title: str
    description: Optional[str] = None
    domain: str
    source: Literal["user", "accepted_suggestion"]
    explicitlyAccepted: bool
    lifecycleState: Literal["active", "paused", "archived"]
    timezone: str
    currentScheduleRevision: int
    scheduleRevisions: list[ScheduleRevisionView]
    pausePeriods: list[PausePeriodView]
    startedOn: date
    version: int
    streak: RoutineStreakView
    recentCheckIns: list[RoutineCheckInView]
    createdAt: datetime
    updatedAt: datetime


class StyleRoutinesListResponse(BaseModel):
    routines: list[StyleRoutineView]


class CreateStyleRoutineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=500)
    domain: Literal[
        "hair",
        "beard",
        "skin_appearance",
        "personal_style",
        "clothing_fit",
        "wardrobe",
        "occasion",
        "general",
    ] = "general"
    scheduleKind: Literal["daily", "weekly", "custom_weekdays"] = "daily"
    weekdays: Optional[list[int]] = None
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    goalId: Optional[UUID] = None
    linkedResourceId: Optional[str] = Field(default=None, max_length=128)
    linkedResourceType: Optional[str] = Field(default=None, max_length=64)
    linkedResourceRevision: Optional[str] = Field(default=None, max_length=64)
    source: Literal["user", "accepted_suggestion"] = "user"
    explicitlyAccepted: bool = True
    idempotencyKey: Optional[str] = Field(default=None, min_length=1, max_length=128)

    @field_validator("title", "description", "timezone", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class UpdateStyleRoutineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=1, strict=True)
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=500)
    domain: Optional[
        Literal[
            "hair",
            "beard",
            "skin_appearance",
            "personal_style",
            "clothing_fit",
            "wardrobe",
            "occasion",
            "general",
        ]
    ] = None
    lifecycleState: Optional[Literal["active", "paused", "archived"]] = None
    scheduleKind: Optional[Literal["daily", "weekly", "custom_weekdays"]] = None
    weekdays: Optional[list[int]] = None
    timezone: Optional[str] = Field(default=None, min_length=1, max_length=64)

    @field_validator("title", "description", "timezone", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class StyleRoutineMutationResponse(BaseModel):
    routine: StyleRoutineView


class RoutineCheckInRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["complete", "undo", "correct_complete", "correct_undo"] = "complete"
    scheduledDate: Optional[date] = None
    correctionReason: Optional[str] = Field(default=None, max_length=300)
    idempotencyKey: Optional[str] = Field(default=None, min_length=1, max_length=128)

    @field_validator("correctionReason", mode="before")
    @classmethod
    def trim_reason(cls, value):
        return value.strip() if isinstance(value, str) else value


class RoutineCheckInMutationResponse(BaseModel):
    checkIn: RoutineCheckInView
    routine: StyleRoutineView


class RoutineHistoryResponse(BaseModel):
    routineId: UUID
    items: list[RoutineCheckInView]
    limit: int
    offset: int


# ---------------------------------------------------------------------------
# H05.5-D · Style Challenges, Real-World Actions, Outcomes & Journey
# ---------------------------------------------------------------------------


class ChallengeActivityView(BaseModel):
    stepId: str
    label: str
    requiresConfirmation: bool = True
    completed: bool = False
    completedAt: Optional[datetime] = None
    evidenceConfirmed: bool = False


class ChallengeSuggestionView(BaseModel):
    challengeKey: str
    revision: int
    title: str
    description: str
    purpose: str
    domain: str
    requiredResources: list[str]
    activities: list[ChallengeActivityView]
    completionCriteria: list[str]
    evidenceAuthority: str
    destination: str
    actionLabel: str
    eligible: bool
    ineligibleReason: Optional[str] = None
    alternativeHint: Optional[str] = None


class StyleChallengeView(BaseModel):
    challengeId: UUID
    challengeKey: str
    challengeRevision: int
    title: str
    domain: str
    status: Literal["suggested", "active", "paused", "completed", "withdrawn"]
    explicitlyAccepted: bool
    goalId: Optional[UUID] = None
    linkedResourceId: Optional[str] = None
    linkedResourceType: Optional[str] = None
    linkedResourceRevision: Optional[str] = None
    linkedResourceStatus: Optional[str] = None
    activities: list[ChallengeActivityView]
    progressCompleted: int
    progressTotal: int
    customerConfirmationNote: Optional[str] = None
    acceptedAt: Optional[datetime] = None
    pausedAt: Optional[datetime] = None
    completedAt: Optional[datetime] = None
    withdrawnAt: Optional[datetime] = None
    version: int
    createdAt: datetime
    updatedAt: datetime


class StyleChallengesOverviewResponse(BaseModel):
    eligibleSuggestions: list[ChallengeSuggestionView]
    unavailableSuggestions: list[ChallengeSuggestionView]
    challenges: list[StyleChallengeView]


class AcceptOrDismissChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challengeKey: str = Field(min_length=1, max_length=100)
    action: Literal["accept", "dismiss"]
    explicitlyAccepted: bool = False
    goalId: Optional[UUID] = None
    linkedResourceId: Optional[str] = Field(default=None, max_length=200)
    linkedResourceType: Optional[str] = Field(default=None, max_length=60)
    linkedResourceRevision: Optional[str] = Field(default=None, max_length=60)
    idempotencyKey: Optional[str] = Field(default=None, min_length=1, max_length=128)


class UpdateChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=1)
    action: Optional[Literal["pause", "resume", "complete", "withdraw"]] = None
    stepId: Optional[str] = Field(default=None, min_length=1, max_length=100)
    stepCompleted: Optional[bool] = None
    evidenceConfirmed: Optional[bool] = None
    customerConfirmationNote: Optional[str] = Field(default=None, max_length=300)


class StyleChallengeMutationResponse(BaseModel):
    challenge: StyleChallengeView


class OutcomeNextActionView(BaseModel):
    kind: Literal["offer_maintenance", "offer_stylist_adjustment", "offer_exploration", "none"]
    title: str
    description: str
    destination: Optional[str] = None
    editableDraft: Optional[str] = None


class StyleOutcomeView(BaseModel):
    outcomeId: UUID
    actionId: UUID
    outcome: Literal["satisfied", "partially_satisfied", "unsatisfied", "prefer_not_to_answer"]
    feedbackNote: Optional[str] = None
    purpose: str
    provenance: str
    lifecycleState: Literal["active", "corrected", "withdrawn"]
    correctionReason: Optional[str] = None
    correctedAt: Optional[datetime] = None
    withdrawnAt: Optional[datetime] = None
    recordedAt: datetime
    version: int
    createdAt: datetime
    updatedAt: datetime


class StyleRealWorldActionView(BaseModel):
    actionId: UUID
    actionType: Literal[
        "received_haircut",
        "wore_selected_outfit",
        "completed_occasion_prep",
        "tried_grooming_change",
        "used_new_outfit_combo",
        "other_appearance_action",
    ]
    title: str
    goalId: Optional[UUID] = None
    challengeId: Optional[UUID] = None
    decisionId: Optional[str] = None
    linkedResourceId: Optional[str] = None
    linkedResourceType: Optional[str] = None
    linkedResourceRevision: Optional[str] = None
    linkedResourceStatus: Optional[str] = None
    occurredOn: Optional[date] = None
    datePrecision: Literal["exact", "approximate", "unknown"]
    approximatePeriod: Optional[str] = None
    explicitlyConfirmed: bool
    source: Literal["customer_reported"]
    lifecycleState: Literal["active", "corrected", "withdrawn"]
    correctionReason: Optional[str] = None
    correctedAt: Optional[datetime] = None
    withdrawnAt: Optional[datetime] = None
    recordedAt: datetime
    version: int
    createdAt: datetime
    updatedAt: datetime
    outcome: Optional[StyleOutcomeView] = None
    nextAction: OutcomeNextActionView


class StyleActionsListResponse(BaseModel):
    items: list[StyleRealWorldActionView]


class ReportRealWorldActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actionType: Literal[
        "received_haircut",
        "wore_selected_outfit",
        "completed_occasion_prep",
        "tried_grooming_change",
        "used_new_outfit_combo",
        "other_appearance_action",
    ]
    title: str = Field(min_length=1, max_length=200)
    explicitlyConfirmed: bool = True
    datePrecision: Literal["exact", "approximate", "unknown"] = "unknown"
    occurredOn: Optional[date] = None
    approximatePeriod: Optional[str] = Field(default=None, max_length=100)
    goalId: Optional[UUID] = None
    challengeId: Optional[UUID] = None
    decisionId: Optional[str] = Field(default=None, max_length=120)
    linkedResourceId: Optional[str] = Field(default=None, max_length=200)
    linkedResourceType: Optional[str] = Field(default=None, max_length=60)
    linkedResourceRevision: Optional[str] = Field(default=None, max_length=60)
    idempotencyKey: Optional[str] = Field(default=None, min_length=1, max_length=128)


class CorrectOrWithdrawActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=1)
    operation: Literal["correct", "withdraw"]
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    datePrecision: Optional[Literal["exact", "approximate", "unknown"]] = None
    occurredOn: Optional[date] = None
    approximatePeriod: Optional[str] = Field(default=None, max_length=100)
    correctionReason: Optional[str] = Field(default=None, max_length=300)


class StyleActionMutationResponse(BaseModel):
    item: StyleRealWorldActionView


class ReportOutcomeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: Literal["satisfied", "partially_satisfied", "unsatisfied", "prefer_not_to_answer"]
    feedbackNote: Optional[str] = Field(default=None, max_length=500)
    idempotencyKey: Optional[str] = Field(default=None, min_length=1, max_length=128)


class CorrectOrWithdrawOutcomeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=1)
    operation: Literal["correct", "withdraw"]
    outcome: Optional[
        Literal["satisfied", "partially_satisfied", "unsatisfied", "prefer_not_to_answer"]
    ] = None
    feedbackNote: Optional[str] = Field(default=None, max_length=500)
    correctionReason: Optional[str] = Field(default=None, max_length=300)


class JourneyEntryView(BaseModel):
    entryId: str
    kind: str
    title: str
    detail: str
    occurredAt: datetime
    lifecycleState: str
    linkedId: Optional[str] = None


class StyleJourneyResponse(BaseModel):
    items: list[JourneyEntryView]
    total: int
    limit: int
    offset: int


class DependencyStatusView(BaseModel):
    domain: str
    status: Literal["available", "empty", "partial", "stale", "unavailable", "unsupported"]
    detail: Optional[str] = None


class DomainProgressMeasuresView(BaseModel):
    activeGoals: int
    pausedGoals: int
    completedGoals: int
    prepTasksCompleted: int
    prepTasksTotal: int
    activeRoutines: int
    pausedRoutines: int
    routinesEligibleToday: int
    routinesCompletedToday: int
    bestCurrentRoutineStreak: int
    activeChallenges: int
    completedChallenges: int
    eligibleChallengeSuggestions: int
    reportedActionsActive: int
    actionsAwaitingReflection: int
    outcomeReflectionsActive: int


class RoadmapGoalItemView(BaseModel):
    goalId: str
    category: str
    title: str
    status: str
    priorityRank: int
    prepCompleted: int
    prepTotal: int
    isAcceptedGoal: bool = True
    isCurrentFocus: bool = False


class RoadmapOptionalDirectionView(BaseModel):
    directionId: str
    title: str
    description: str
    destination: str
    isAcceptedGoal: bool = False


class PersonalRoadmapView(BaseModel):
    currentFocusGoalId: Optional[str] = None
    activeGoals: list[RoadmapGoalItemView]
    pausedGoals: list[RoadmapGoalItemView]
    completedGoals: list[RoadmapGoalItemView]
    optionalDirections: list[RoadmapOptionalDirectionView]
    hasUnfinishedPreparation: bool


class NextUsefulActionView(BaseModel):
    actionKey: str
    priorityTier: int
    kind: str
    title: str
    description: str
    destination: str
    supportingRecordId: Optional[str] = None
    supportingRecordType: Optional[str] = None
    editableDraft: Optional[str] = None
    dismissible: bool = True


class WeeklyReviewMetricView(BaseModel):
    metricKey: str
    label: str
    count: int
    countingUnit: str
    isSelfReported: bool = False
    limitation: Optional[str] = None


class WeeklyReviewReflectionStateView(BaseModel):
    persistenceAvailable: bool
    prompts: list[str]
    statusMessage: str


class WeeklyReviewResponse(BaseModel):
    weekOffset: int
    weekStart: date
    weekEnd: date
    reviewTimezone: str
    timezoneIsFallback: bool = False
    isCurrentWeek: bool
    isIncompleteWeek: bool
    periodLabel: str
    dataStatus: Literal["available", "empty", "partial", "unavailable"]
    metrics: list[WeeklyReviewMetricView]
    limitations: list[str]
    reflection: WeeklyReviewReflectionStateView


class DerivedMilestoneView(BaseModel):
    milestoneId: str
    revision: int
    title: str
    purpose: str
    qualifyingEvidence: str
    scope: Literal["current_state", "historical_achieved"]
    reconciliationRule: str
    safeWording: str
    qualified: bool
    achievedAt: Optional[datetime] = None
    achievedDateKnown: bool
    supportingRecordId: Optional[str] = None


class GrowthMetricView(BaseModel):
    metricKey: str
    title: str
    count: int
    available: bool
    qualifyingEvidence: str
    exclusions: str


class GrowthDomainView(BaseModel):
    domainKey: str
    title: str
    state: Literal["no_data", "starting", "developing", "established"]
    evidence: str


class GrowthAchievementView(BaseModel):
    achievementId: str
    title: str
    qualified: bool
    achievedAt: Optional[datetime] = None
    achievedDateKnown: bool
    supportingRecordId: Optional[str] = None
    reconciliation: str


class StyleGrowthView(BaseModel):
    metrics: list[GrowthMetricView]
    domains: list[GrowthDomainView]
    achievements: list[GrowthAchievementView]


class UnifiedStyleProgressResponse(BaseModel):
    dataStatus: Literal["empty", "available", "partial", "unavailable"]
    customerStateKind: str
    dependencyStatuses: list[DependencyStatusView]
    measures: DomainProgressMeasuresView
    roadmap: PersonalRoadmapView
    nextActions: list[NextUsefulActionView]
    weeklyReview: WeeklyReviewResponse
    milestones: list[DerivedMilestoneView]
    growth: StyleGrowthView
