"""H05.5-E Unified Style Progress, Roadmap, Next-Action, Weekly Review & Milestone Intelligence.

Pure deterministic domain rules operating strictly on existing authoritative records.
No synthetic engagement, no appearance-improvement percentages, no fabricated dates,
and no auto-creation of goals, routines, challenges, actions, or outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Iterable, Mapping, Optional, Sequence
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.domain.ports.repositories import (
    StyleChallengeRecord,
    StyleOutcomeRecordData,
    StylePreparationTaskRecord,
    StyleRealWorldActionRecord,
    StyleRoutineCheckInRecord,
    StyleRoutineRecord,
)
from app.domain.style_routines import (
    PausePeriod,
    ScheduleRevision,
    compute_routine_streaks,
    is_eligible_on,
    local_today,
)

# ---------------------------------------------------------------------------
# Week & Timezone Helpers (Monday..Sunday ISO calendar semantics)
# ---------------------------------------------------------------------------


def parse_review_timezone_with_source(
    explicit_tz: Optional[str], profile_settings: Mapping[str, Any]
) -> tuple[ZoneInfo, bool]:
    """Resolve review timezone and whether UTC fallback was used.

    Returns `(zone, timezone_is_fallback)`.
    """
    if explicit_tz is not None and explicit_tz.strip():
        candidate = explicit_tz.strip()
        try:
            return ZoneInfo(candidate), False
        except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
            raise ValueError("must be a valid IANA timezone") from exc

    saved_tz = profile_settings.get("timezone") if isinstance(profile_settings, Mapping) else None
    if isinstance(saved_tz, str) and saved_tz.strip():
        try:
            return ZoneInfo(saved_tz.strip()), False
        except (ZoneInfoNotFoundError, KeyError, ValueError):
            pass
    return ZoneInfo("UTC"), True


def parse_review_timezone(explicit_tz: Optional[str], profile_settings: Mapping[str, Any]) -> ZoneInfo:
    """Resolve review timezone: explicit override > profile.settings['timezone'] > UTC."""
    tz, _ = parse_review_timezone_with_source(explicit_tz, profile_settings)
    return tz


def monday_sunday_bounds(local_day: date) -> tuple[date, date]:
    """Return ISO Monday..Sunday `(week_start, week_end)` for `local_day`."""
    week_start = local_day - timedelta(days=local_day.weekday())
    return week_start, week_start + timedelta(days=6)


def week_utc_window(week_start: date, tz: ZoneInfo) -> tuple[datetime, datetime]:
    """Return `[start_utc, end_utc)` covering `[week_start, week_start + 6]` in `tz`."""
    start_local = datetime.combine(week_start, time.min, tzinfo=tz)
    end_local = datetime.combine(week_start + timedelta(days=7), time.min, tzinfo=tz)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_iso_datetime(raw: Any) -> Optional[datetime]:
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        return _as_utc(dt)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# E2 — Domain-Specific Progress Measures & Data Status
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DependencyStatus:
    domain: str
    status: str  # available | empty | partial | stale | unavailable | unsupported
    detail: Optional[str] = None


@dataclass(frozen=True)
class DomainProgressMeasures:
    active_goals: int
    paused_goals: int
    completed_goals: int
    prep_tasks_completed: int
    prep_tasks_total: int
    active_routines: int
    paused_routines: int
    routines_eligible_today: int
    routines_completed_today: int
    best_current_routine_streak: int
    active_challenges: int
    completed_challenges: int
    eligible_challenge_suggestions: int
    reported_actions_active: int
    actions_awaiting_reflection: int
    outcome_reflections_active: int


# ---------------------------------------------------------------------------
# E3 — Personal Roadmap
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RoadmapGoalItem:
    goal_id: str
    category: str
    title: str
    status: str  # active | planned | paused | completed | cancelled
    priority_rank: int
    prep_completed: int
    prep_total: int
    is_accepted_goal: bool = True
    is_current_focus: bool = False


@dataclass(frozen=True)
class RoadmapOptionalDirection:
    direction_id: str
    title: str
    description: str
    destination: str
    is_accepted_goal: bool = False


@dataclass(frozen=True)
class PersonalRoadmap:
    current_focus_goal_id: Optional[str]
    active_goals: list[RoadmapGoalItem]
    paused_goals: list[RoadmapGoalItem]
    completed_goals: list[RoadmapGoalItem]
    optional_directions: list[RoadmapOptionalDirection]
    has_unfinished_preparation: bool


def build_personal_roadmap(
    *,
    raw_goals: Sequence[Mapping[str, Any]],
    tasks: Sequence[StylePreparationTaskRecord],
    eligible_suggestions_count: int,
    active_routines_count: int,
) -> PersonalRoadmap:
    active_tasks_by_goal: dict[str, list[StylePreparationTaskRecord]] = {}
    for t in tasks:
        if t.lifecycle_state == "active":
            active_tasks_by_goal.setdefault(str(t.goal_id), []).append(t)

    active_items: list[RoadmapGoalItem] = []
    paused_items: list[RoadmapGoalItem] = []
    completed_items: list[RoadmapGoalItem] = []

    for idx, g in enumerate(raw_goals):
        gid = str(g.get("goalId") or "")
        if not gid:
            continue
        status = str(g.get("status") or "planned")
        if status == "cancelled":
            continue
        rank_raw = g.get("priorityRank")
        rank = int(rank_raw) if isinstance(rank_raw, int) else (idx + 1)
        g_tasks = active_tasks_by_goal.get(gid, [])
        done_count = sum(1 for t in g_tasks if t.is_completed)
        item = RoadmapGoalItem(
            goal_id=gid,
            category=str(g.get("category") or "personal_style"),
            title=str(g.get("desiredOutcome") or "Style goal"),
            status=status,
            priority_rank=rank,
            prep_completed=done_count,
            prep_total=len(g_tasks),
            is_accepted_goal=True,
            is_current_focus=False,
        )
        if status in ("active", "planned"):
            active_items.append(item)
        elif status == "paused":
            paused_items.append(item)
        elif status == "completed":
            completed_items.append(item)

    active_items.sort(key=lambda x: (0 if x.status == "active" else 1, x.priority_rank, x.goal_id))
    paused_items.sort(key=lambda x: (x.priority_rank, x.goal_id))
    completed_items.sort(key=lambda x: (x.priority_rank, x.goal_id))

    focus_id = active_items[0].goal_id if active_items else None
    if focus_id is not None:
        first = active_items[0]
        active_items[0] = RoadmapGoalItem(
            goal_id=first.goal_id,
            category=first.category,
            title=first.title,
            status=first.status,
            priority_rank=first.priority_rank,
            prep_completed=first.prep_completed,
            prep_total=first.prep_total,
            is_accepted_goal=True,
            is_current_focus=True,
        )

    optional_directions: list[RoadmapOptionalDirection] = []
    if eligible_suggestions_count > 0:
        optional_directions.append(
            RoadmapOptionalDirection(
                direction_id="explore_challenges",
                title="Optional style challenges available",
                description="Browse optional, dismissible challenges matched to your wardrobe or goals.",
                destination="style_progress_goals",
            )
        )
    if active_routines_count == 0 and (active_items or completed_items):
        optional_directions.append(
            RoadmapOptionalDirection(
                direction_id="optional_maintenance",
                title="Consider a lightweight maintenance routine",
                description="Set a voluntary schedule only if you want recurring upkeep reminders.",
                destination="style_progress_habits",
            )
        )

    has_unfinished_prep = any(
        item.prep_total > 0 and item.prep_completed < item.prep_total
        for item in active_items
    )

    return PersonalRoadmap(
        current_focus_goal_id=focus_id,
        active_goals=active_items,
        paused_goals=paused_items,
        completed_goals=completed_items,
        optional_directions=optional_directions,
        has_unfinished_preparation=has_unfinished_prep,
    )


# ---------------------------------------------------------------------------
# E4 — Next Useful Action Resolver
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class NextUsefulAction:
    action_key: str
    priority_tier: int  # 1..7
    kind: str
    title: str
    description: str
    destination: str  # style_progress_goals | style_progress_habits | style_progress_journey | stylist | discover
    supporting_record_id: Optional[str] = None
    supporting_record_type: Optional[str] = None
    editable_draft: Optional[str] = None
    dismissible: bool = True


def resolve_next_useful_actions(
    *,
    roadmap: PersonalRoadmap,
    tasks: Sequence[StylePreparationTaskRecord],
    challenges: Sequence[StyleChallengeRecord],
    routines_today_eligible: Sequence[StyleRoutineRecord],
    routines_today_completed_ids: set[str],
    actions_awaiting_reflection: Sequence[StyleRealWorldActionRecord],
    has_completed_goal_without_maintenance: Optional[RoadmapGoalItem] = None,
    urgent_occasion_title: Optional[str] = None,
    explicit_intention: Optional[str] = None,
    dismissed_keys: set[str] = frozenset(),
    limit: int = 3,
) -> list[NextUsefulAction]:
    """Resolve deterministic next useful actions in strict priority order 1..7."""
    candidates: list[NextUsefulAction] = []

    # Tier 1: Explicit current customer intention
    if explicit_intention and explicit_intention.strip():
        candidates.append(
            NextUsefulAction(
                action_key="explicit_intention",
                priority_tier=1,
                kind="continue_explicit_intention",
                title="Continue your current style focus",
                description=f"Grounded in your stated focus: {explicit_intention.strip()[:120]}",
                destination="stylist",
                editable_draft=explicit_intention.strip(),
                dismissible=False,
            )
        )

    # Tier 2: Applicable urgent occasion or preparation requirement
    if urgent_occasion_title and urgent_occasion_title.strip():
        candidates.append(
            NextUsefulAction(
                action_key=f"urgent_occasion:{urgent_occasion_title.strip()[:40]}",
                priority_tier=2,
                kind="urgent_occasion_prep",
                title=f"Prepare for {urgent_occasion_title.strip()}",
                description="Review your outfit or grooming preparation for this upcoming occasion.",
                destination="style_progress_goals",
                supporting_record_type="occasion",
            )
        )

    # Tier 3: Existing customer-selected active focus (goal or incomplete prep on focus goal)
    if roadmap.active_goals:
        focus_goal = roadmap.active_goals[0]
        incomplete_focus_tasks = [
            t
            for t in tasks
            if str(t.goal_id) == focus_goal.goal_id
            and t.lifecycle_state == "active"
            and not t.is_completed
        ]
        if incomplete_focus_tasks:
            first_task = incomplete_focus_tasks[0]
            candidates.append(
                NextUsefulAction(
                    action_key=f"prep_task:{first_task.id}",
                    priority_tier=3,
                    kind="complete_preparation_task",
                    title=f"Next prep step: {first_task.title}",
                    description=f"Part of your active goal '{focus_goal.title}'.",
                    destination="style_progress_goals",
                    supporting_record_id=str(first_task.id),
                    supporting_record_type="preparation_task",
                )
            )
        else:
            candidates.append(
                NextUsefulAction(
                    action_key=f"active_goal:{focus_goal.goal_id}",
                    priority_tier=3,
                    kind="continue_active_goal",
                    title=f"Continue goal: {focus_goal.title}",
                    description="Add preparation steps or report a real-world action when ready.",
                    destination="style_progress_goals",
                    supporting_record_id=focus_goal.goal_id,
                    supporting_record_type="structured_goal",
                )
            )

    # Tier 4: Relevant unfinished progress activity (accepted active challenge)
    active_challenges = [c for c in challenges if c.status == "active"]
    if active_challenges:
        ch = active_challenges[0]
        candidates.append(
            NextUsefulAction(
                action_key=f"challenge:{ch.id}",
                priority_tier=4,
                kind="continue_challenge",
                title=f"Continue challenge: {ch.title}",
                description=f"{ch.progress_completed} of {ch.progress_total} steps confirmed.",
                destination="style_progress_goals",
                supporting_record_id=str(ch.id),
                supporting_record_type="style_challenge",
            )
        )

    # Tier 5: Qualified maintenance and routine opportunities
    pending_today_routines = [
        r for r in routines_today_eligible if str(r.id) not in routines_today_completed_ids
    ]
    if pending_today_routines:
        r = pending_today_routines[0]
        candidates.append(
            NextUsefulAction(
                action_key=f"routine_today:{r.id}",
                priority_tier=5,
                kind="complete_routine_checkin",
                title=f"Scheduled today: {r.title}",
                description="Mark your scheduled check-in when completed.",
                destination="style_progress_habits",
                supporting_record_id=str(r.id),
                supporting_record_type="style_routine",
            )
        )
    elif has_completed_goal_without_maintenance is not None:
        cg = has_completed_goal_without_maintenance
        candidates.append(
            NextUsefulAction(
                action_key=f"maintenance_for_goal:{cg.goal_id}",
                priority_tier=5,
                kind="configure_maintenance",
                title=f"Optional upkeep for '{cg.title}'",
                description="Set a voluntary maintenance schedule in Habits if helpful.",
                destination="style_progress_habits",
                supporting_record_id=cg.goal_id,
                supporting_record_type="structured_goal",
            )
        )

    # Tier 6: Optional reflection or development suggestions
    if actions_awaiting_reflection:
        act = actions_awaiting_reflection[0]
        candidates.append(
            NextUsefulAction(
                action_key=f"reflect_action:{act.id}",
                priority_tier=6,
                kind="optional_outcome_reflection",
                title=f"Optional reflection: {act.title}",
                description="Share how it worked out—or skip anytime.",
                destination="style_progress_goals",
                supporting_record_id=str(act.id),
                supporting_record_type="reported_action",
            )
        )
    elif roadmap.optional_directions:
        d = roadmap.optional_directions[0]
        candidates.append(
            NextUsefulAction(
                action_key=f"direction:{d.direction_id}",
                priority_tier=6,
                kind="explore_direction",
                title=d.title,
                description=d.description,
                destination=d.destination,
            )
        )

    # Tier 7: Honest general assistance fallback
    candidates.append(
        NextUsefulAction(
            action_key="honest_fallback",
            priority_tier=7,
            kind="general_assistance",
            title="Explore at your own pace",
            description="Browse looks in Discover or ask AI Stylist when you have a specific question.",
            destination="discover",
            dismissible=False,
        )
    )

    filtered: list[NextUsefulAction] = []
    seen_keys: set[str] = set()
    for c in candidates:
        if c.action_key in seen_keys:
            continue
        if c.dismissible and c.action_key in dismissed_keys:
            continue
        seen_keys.add(c.action_key)
        filtered.append(c)
        if len(filtered) >= max(1, limit):
            break

    return filtered


# ---------------------------------------------------------------------------
# E5 — Weekly Review Intelligence
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class WeeklyReviewMetric:
    metric_key: str
    label: str
    count: int
    counting_unit: str
    is_self_reported: bool = False
    limitation: Optional[str] = None


@dataclass(frozen=True)
class WeeklyReviewReflectionState:
    persistence_available: bool
    prompts: tuple[str, ...]
    status_message: str


@dataclass(frozen=True)
class WeeklyReviewSummary:
    week_offset: int
    week_start: date
    week_end: date
    review_timezone: str
    is_current_week: bool
    is_incomplete_week: bool
    period_label: str
    data_status: str  # available | empty | partial | unavailable
    metrics: list[WeeklyReviewMetric]
    limitations: list[str]
    reflection: WeeklyReviewReflectionState
    timezone_is_fallback: bool = False


def build_weekly_review(
    *,
    now_utc: datetime,
    review_tz: ZoneInfo,
    week_offset: int,
    raw_goals: Sequence[Mapping[str, Any]],
    tasks: Sequence[StylePreparationTaskRecord],
    routines: Sequence[StyleRoutineRecord],
    check_ins: Sequence[StyleRoutineCheckInRecord],
    challenges: Sequence[StyleChallengeRecord],
    actions: Sequence[StyleRealWorldActionRecord],
    outcomes: Sequence[StyleOutcomeRecordData],
    unavailable_domains: set[str] = frozenset(),
    timezone_is_fallback: bool = False,
) -> WeeklyReviewSummary:
    """Derive an accurate Monday..Sunday weekly review without double counting or fabrication."""
    if week_offset < 0 or week_offset > 26:
        raise ValueError("weekOffset must be between 0 and 26")

    current_local_day = _as_utc(now_utc).astimezone(review_tz).date()
    current_start, _ = monday_sunday_bounds(current_local_day)
    target_start = current_start - timedelta(days=7 * week_offset)
    target_end = target_start + timedelta(days=6)
    start_utc, end_utc = week_utc_window(target_start, review_tz)
    is_current = week_offset == 0

    limitations: list[str] = []

    # 1. Preparation tasks completed during [start_utc, end_utc)
    prep_completed = sum(
        1
        for t in tasks
        if t.lifecycle_state == "active"
        and t.is_completed
        and t.completed_at is not None
        and start_utc <= _as_utc(t.completed_at) < end_utc
    )

    # 2. Routine scheduled periods & qualifying completed check-ins (preserving each routine's own timezone!)
    checkins_by_routine: dict[UUID, set[date]] = {}
    for ci in check_ins:
        if ci.status == "completed":
            checkins_by_routine.setdefault(ci.routine_id, set()).add(ci.scheduled_date)

    eligible_routine_periods = 0
    completed_routine_checkins = 0
    for r in routines:
        if r.lifecycle_state == "archived":
            continue
        revs = [ScheduleRevision.from_dict(item) for item in r.schedule_revisions]
        pauses = [PausePeriod.from_dict(item) for item in r.pause_periods]
        r_today = local_today(now_utc, r.timezone)
        r_completed = checkins_by_routine.get(r.id, set())
        for day_idx in range(7):
            d = target_start + timedelta(days=day_idx)
            if d > r_today:
                continue
            if is_eligible_on(
                day=d,
                started_on=r.started_on,
                revisions=revs,
                pause_periods=pauses,
            ):
                eligible_routine_periods += 1
                if d in r_completed:
                    completed_routine_checkins += 1

    # 3. Customer-reported real-world actions (exact occurrence date vs unknown date recorded in week)
    actions_occurred_exact = 0
    actions_unknown_recorded = 0
    active_action_ids: set[UUID] = set()
    for a in actions:
        if a.lifecycle_state == "withdrawn":
            continue
        active_action_ids.add(a.id)
        if a.date_precision == "exact" and a.occurred_on is not None:
            if target_start <= a.occurred_on <= target_end:
                actions_occurred_exact += 1
        else:
            rec_utc = _as_utc(a.recorded_at)
            if start_utc <= rec_utc < end_utc:
                actions_unknown_recorded += 1

    if actions_unknown_recorded > 0:
        limitations.append(
            f"{actions_unknown_recorded} reported action(s) had an approximate or unknown occurrence date and are listed separately by report date."
        )

    # 4. Challenge completions in [start_utc, end_utc)
    challenges_completed = sum(
        1
        for ch in challenges
        if ch.status == "completed"
        and ch.completed_at is not None
        and start_utc <= _as_utc(ch.completed_at) < end_utc
    )

    # 5. Substantive voluntary outcome reflections in [start_utc, end_utc)
    outcomes_reported = sum(
        1
        for o in outcomes
        if o.lifecycle_state != "withdrawn"
        and o.outcome != "prefer_not_to_answer"
        and o.action_id in active_action_ids
        and start_utc <= _as_utc(o.recorded_at) < end_utc
    )

    # 6. Goal achievements in [start_utc, end_utc)
    # Never infer completion time from updatedAt, which changes on unrelated edits.
    goals_achieved = 0
    missing_goal_ts = False
    for g in raw_goals:
        if g.get("status") != "completed":
            continue
        completed_dt = parse_iso_datetime(g.get("completedAt"))
        if completed_dt is None:
            missing_goal_ts = True
            continue
        if start_utc <= completed_dt < end_utc:
            goals_achieved += 1
    if missing_goal_ts:
        limitations.append(
            "One or more completed goals lack a dedicated completion timestamp and are excluded from weekly counts rather than inferred."
        )

    if timezone_is_fallback:
        limitations.append(
            "No local timezone is configured; weekly boundaries use UTC as a fallback."
        )

    if unavailable_domains:
        limitations.append(
            f"Unavailable data sources during this review: {', '.join(sorted(unavailable_domains))}."
        )

    metrics = [
        WeeklyReviewMetric(
            metric_key="prep_tasks_completed",
            label="Preparation tasks completed",
            count=prep_completed,
            counting_unit="tasks",
        ),
        WeeklyReviewMetric(
            metric_key="routine_checkins_completed",
            label="Routine check-ins completed",
            count=completed_routine_checkins,
            counting_unit="scheduled periods",
            is_self_reported=True,
        ),
        WeeklyReviewMetric(
            metric_key="routine_periods_eligible",
            label="Eligible scheduled routine periods",
            count=eligible_routine_periods,
            counting_unit="scheduled periods",
        ),
        WeeklyReviewMetric(
            metric_key="actions_occurred_in_week",
            label="Real-world actions (exact date in week)",
            count=actions_occurred_exact,
            counting_unit="self-reported actions",
            is_self_reported=True,
        ),
        WeeklyReviewMetric(
            metric_key="actions_recorded_unknown_date",
            label="Actions logged this week (date unknown/approx.)",
            count=actions_unknown_recorded,
            counting_unit="self-reported actions",
            is_self_reported=True,
            limitation="Occurrence date not established as falling in this week.",
        ),
        WeeklyReviewMetric(
            metric_key="challenges_completed",
            label="Style challenges completed",
            count=challenges_completed,
            counting_unit="challenges",
            is_self_reported=True,
        ),
        WeeklyReviewMetric(
            metric_key="outcome_reflections_reported",
            label="Outcome reflections shared",
            count=outcomes_reported,
            counting_unit="reflections",
            is_self_reported=True,
        ),
        WeeklyReviewMetric(
            metric_key="goals_achieved",
            label="Style goals completed",
            count=goals_achieved,
            counting_unit="goals",
            limitation="Requires recorded goal completion timestamp." if missing_goal_ts else None,
        ),
    ]

    total_activity = (
        prep_completed
        + completed_routine_checkins
        + eligible_routine_periods
        + actions_occurred_exact
        + actions_unknown_recorded
        + challenges_completed
        + outcomes_reported
        + goals_achieved
    )
    if unavailable_domains and total_activity == 0:
        data_status = "unavailable"
    elif unavailable_domains:
        data_status = "partial"
    elif total_activity == 0:
        data_status = "empty"
    else:
        data_status = "available"

    period_label = (
        f"Current week (in progress) · {target_start.isoformat()} to {target_end.isoformat()}"
        if is_current
        else f"Week of {target_start.isoformat()} to {target_end.isoformat()}"
    )

    return WeeklyReviewSummary(
        week_offset=week_offset,
        week_start=target_start,
        week_end=target_end,
        review_timezone=review_tz.key,
        timezone_is_fallback=timezone_is_fallback,
        is_current_week=is_current,
        is_incomplete_week=is_current,
        period_label=period_label,
        data_status=data_status,
        metrics=metrics,
        limitations=limitations,
        reflection=WeeklyReviewReflectionState(
            persistence_available=False,
            prompts=(
                "What worked well?",
                "What needs adjustment?",
                "What matters next?",
            ),
            status_message=(
                "Weekly reflection storage is not yet enabled; action-specific reflections can be saved on reported actions."
            ),
        ),
    )


# ---------------------------------------------------------------------------
# E6 — Derived Milestone Intelligence
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MilestoneDefinition:
    milestone_id: str
    revision: int
    title: str
    purpose: str
    qualifying_evidence: str
    scope: str  # current_state | historical_achieved
    reconciliation_rule: str
    safe_wording: str


MILESTONE_REGISTRY: tuple[MilestoneDefinition, ...] = (
    MilestoneDefinition(
        milestone_id="first_explicit_goal",
        revision=1,
        title="First explicit style goal",
        purpose="Marks your first customer-chosen style direction.",
        qualifying_evidence="At least one non-cancelled StructuredGoal.",
        scope="current_state",
        reconciliation_rule="Reconciles immediately if all goals are cancelled or removed.",
        safe_wording="You set a clear personal style goal.",
    ),
    MilestoneDefinition(
        milestone_id="first_fully_prepared_goal",
        revision=1,
        title="First fully prepared goal",
        purpose="Recognizes completing all preparation steps for a goal.",
        qualifying_evidence="A non-cancelled goal with >= 1 active preparation task and all active tasks completed.",
        scope="current_state",
        reconciliation_rule="Reconciles if a task is undone, added, or archived.",
        safe_wording="You completed every preparation step for a style goal.",
    ),
    MilestoneDefinition(
        milestone_id="first_reported_action",
        revision=1,
        title="First real-world style action",
        purpose="Acknowledges taking an actual real-world step at your own pace.",
        qualifying_evidence="At least one non-withdrawn customer-reported StyleRealWorldAction.",
        scope="historical_achieved",
        reconciliation_rule="Reconciles if the supporting action is withdrawn.",
        safe_wording="You logged a real-world style action.",
    ),
    MilestoneDefinition(
        milestone_id="first_voluntary_reflection",
        revision=1,
        title="First voluntary outcome reflection",
        purpose="Values honest self-reflection regardless of whether the result was satisfactory or not.",
        qualifying_evidence="At least one non-withdrawn StyleOutcomeRecord on an active action.",
        scope="historical_achieved",
        reconciliation_rule="Reconciles if the outcome or parent action is withdrawn.",
        safe_wording="You reflected honestly on how a real-world action worked out.",
    ),
    MilestoneDefinition(
        milestone_id="routine_consistency_3_periods",
        revision=1,
        title="Steady routine consistency",
        purpose="Recognizes 3 completed scheduled check-ins on a chosen routine.",
        qualifying_evidence="A non-archived StyleRoutine with >= 3 completed StyleRoutineCheckIn periods.",
        scope="current_state",
        reconciliation_rule="Reconciles if check-ins are undone or the routine is archived.",
        safe_wording="You completed 3 scheduled periods on a personal routine.",
    ),
    MilestoneDefinition(
        milestone_id="first_completed_challenge",
        revision=1,
        title="First completed style challenge",
        purpose="Recognizes finishing an explicitly accepted style challenge.",
        qualifying_evidence="At least one StyleChallenge with status == 'completed'.",
        scope="historical_achieved",
        reconciliation_rule="Reconciles if no completed challenge remains.",
        safe_wording="You completed a self-chosen style challenge.",
    ),
)


@dataclass(frozen=True)
class DerivedMilestone:
    definition: MilestoneDefinition
    qualified: bool
    achieved_at: Optional[datetime]
    achieved_date_known: bool
    supporting_record_id: Optional[str]


def evaluate_milestones(
    *,
    raw_goals: Sequence[Mapping[str, Any]],
    tasks: Sequence[StylePreparationTaskRecord],
    routines: Sequence[StyleRoutineRecord],
    check_ins: Sequence[StyleRoutineCheckInRecord],
    challenges: Sequence[StyleChallengeRecord],
    actions: Sequence[StyleRealWorldActionRecord],
    outcomes: Sequence[StyleOutcomeRecordData],
) -> list[DerivedMilestone]:
    """Deterministically evaluate bounded milestone definitions from authoritative records."""
    results: list[DerivedMilestone] = []

    non_cancelled_goals = [
        g for g in raw_goals if g.get("status") != "cancelled" and g.get("goalId")
    ]

    # 1. first_explicit_goal
    if non_cancelled_goals:
        dated = [
            (parse_iso_datetime(g.get("createdAt")), str(g.get("goalId")))
            for g in non_cancelled_goals
        ]
        valid_dates = [(dt, gid) for dt, gid in dated if dt is not None]
        if valid_dates:
            earliest_dt, earliest_gid = min(valid_dates, key=lambda x: (x[0], x[1]))
            m1 = DerivedMilestone(
                definition=MILESTONE_REGISTRY[0],
                qualified=True,
                achieved_at=earliest_dt,
                achieved_date_known=True,
                supporting_record_id=earliest_gid,
            )
        else:
            m1 = DerivedMilestone(
                definition=MILESTONE_REGISTRY[0],
                qualified=True,
                achieved_at=None,
                achieved_date_known=False,
                supporting_record_id=str(non_cancelled_goals[0].get("goalId")),
            )
    else:
        m1 = DerivedMilestone(MILESTONE_REGISTRY[0], False, None, False, None)
    results.append(m1)

    # 2. first_fully_prepared_goal
    non_cancelled_ids = {str(g.get("goalId")) for g in non_cancelled_goals}
    active_tasks_by_goal: dict[str, list[StylePreparationTaskRecord]] = {}
    for t in tasks:
        if t.lifecycle_state == "active" and str(t.goal_id) in non_cancelled_ids:
            active_tasks_by_goal.setdefault(str(t.goal_id), []).append(t)

    prepared_candidates: list[tuple[Optional[datetime], str]] = []
    for gid, g_tasks in active_tasks_by_goal.items():
        if g_tasks and all(t.is_completed for t in g_tasks):
            comp_dts = [_as_utc(t.completed_at) for t in g_tasks if t.completed_at is not None]
            latest_dt = max(comp_dts) if len(comp_dts) == len(g_tasks) else None
            prepared_candidates.append((latest_dt, gid))
    if prepared_candidates:
        with_dt = [(dt, gid) for dt, gid in prepared_candidates if dt is not None]
        if with_dt:
            dt, gid = min(with_dt, key=lambda x: (x[0], x[1]))
            m2 = DerivedMilestone(MILESTONE_REGISTRY[1], True, dt, True, gid)
        else:
            m2 = DerivedMilestone(MILESTONE_REGISTRY[1], True, None, False, prepared_candidates[0][1])
    else:
        m2 = DerivedMilestone(MILESTONE_REGISTRY[1], False, None, False, None)
    results.append(m2)

    # 3. first_reported_action
    active_actions = [a for a in actions if a.lifecycle_state != "withdrawn"]
    active_action_ids = {a.id for a in active_actions}
    if active_actions:
        earliest_act = min(active_actions, key=lambda a: (_as_utc(a.recorded_at), str(a.id)))
        m3 = DerivedMilestone(
            definition=MILESTONE_REGISTRY[2],
            qualified=True,
            achieved_at=_as_utc(earliest_act.recorded_at),
            achieved_date_known=True,
            supporting_record_id=str(earliest_act.id),
        )
    else:
        m3 = DerivedMilestone(MILESTONE_REGISTRY[2], False, None, False, None)
    results.append(m3)

    # 4. first_voluntary_reflection (neutral to outcome sentiment; excludes prefer_not_to_answer)
    active_outcomes = [
        o
        for o in outcomes
        if o.lifecycle_state != "withdrawn"
        and o.outcome != "prefer_not_to_answer"
        and o.action_id in active_action_ids
    ]
    if active_outcomes:
        earliest_out = min(active_outcomes, key=lambda o: (_as_utc(o.recorded_at), str(o.id)))
        m4 = DerivedMilestone(
            definition=MILESTONE_REGISTRY[3],
            qualified=True,
            achieved_at=_as_utc(earliest_out.recorded_at),
            achieved_date_known=True,
            supporting_record_id=str(earliest_out.id),
        )
    else:
        m4 = DerivedMilestone(MILESTONE_REGISTRY[3], False, None, False, None)
    results.append(m4)

    # 5. routine_consistency_3_periods
    non_archived_routine_ids = {r.id for r in routines if r.lifecycle_state != "archived"}
    completed_by_routine: dict[UUID, list[StyleRoutineCheckInRecord]] = {}
    for ci in check_ins:
        if ci.status == "completed" and ci.routine_id in non_archived_routine_ids:
            completed_by_routine.setdefault(ci.routine_id, []).append(ci)

    routine_candidates: list[tuple[Optional[datetime], str]] = []
    for rid, cis in completed_by_routine.items():
        unique_dates: dict[date, Optional[datetime]] = {}
        for ci in cis:
            if ci.scheduled_date not in unique_dates:
                unique_dates[ci.scheduled_date] = _as_utc(ci.completed_at) if ci.completed_at else None
        if len(unique_dates) >= 3:
            ordered_dates = sorted(unique_dates.keys())
            third_dt = unique_dates[ordered_dates[2]]
            routine_candidates.append((third_dt, str(rid)))
    if routine_candidates:
        with_dt = [(dt, rid) for dt, rid in routine_candidates if dt is not None]
        if with_dt:
            dt, rid = min(with_dt, key=lambda x: (x[0], x[1]))
            m5 = DerivedMilestone(MILESTONE_REGISTRY[4], True, dt, True, rid)
        else:
            m5 = DerivedMilestone(MILESTONE_REGISTRY[4], True, None, False, routine_candidates[0][1])
    else:
        m5 = DerivedMilestone(MILESTONE_REGISTRY[4], False, None, False, None)
    results.append(m5)

    # 6. first_completed_challenge
    completed_challenges = [ch for ch in challenges if ch.status == "completed"]
    if completed_challenges:
        with_dt = [ch for ch in completed_challenges if ch.completed_at is not None]
        if with_dt:
            earliest_ch = min(with_dt, key=lambda ch: (_as_utc(ch.completed_at), str(ch.id)))  # type: ignore[arg-type]
            m6 = DerivedMilestone(
                MILESTONE_REGISTRY[5],
                True,
                _as_utc(earliest_ch.completed_at),  # type: ignore[arg-type]
                True,
                str(earliest_ch.id),
            )
        else:
            m6 = DerivedMilestone(
                MILESTONE_REGISTRY[5],
                True,
                None,
                False,
                str(completed_challenges[0].id),
            )
    else:
        m6 = DerivedMilestone(MILESTONE_REGISTRY[5], False, None, False, None)
    results.append(m6)

    return results


# ---------------------------------------------------------------------------
# E7 - Style growth: four approved metrics, eight domains, six achievements
# ---------------------------------------------------------------------------

# Evidence bands describe what the records support. They are not scores,
# rankings or comparisons between customers.
GROWTH_BANDS = ((0, "no_data"), (1, "starting"), (3, "developing"), (5, "established"))
WARDROBE_EXPLORER_MIN = 5


def _growth_state(count: int) -> str:
    state = "no_data"
    for threshold, label in GROWTH_BANDS:
        if count >= threshold:
            state = label
    return state


@dataclass(frozen=True)
class GrowthMetric:
    metric_key: str
    title: str
    count: int
    available: bool
    qualifying_evidence: str
    exclusions: str


@dataclass(frozen=True)
class GrowthDomainSummary:
    domain_key: str
    title: str
    state: str
    evidence: str


@dataclass(frozen=True)
class GrowthAchievement:
    achievement_id: str
    title: str
    qualified: bool
    achieved_at: Optional[datetime]
    achieved_date_known: bool
    supporting_record_id: Optional[str]
    reconciliation: str


@dataclass(frozen=True)
class StyleGrowthProjection:
    metrics: tuple[GrowthMetric, ...]
    domains: tuple[GrowthDomainSummary, ...]
    achievements: tuple[GrowthAchievement, ...]


def _first_utc(values: Sequence[tuple[datetime, str]]) -> Optional[tuple[datetime, str]]:
    dated = [entry for entry in values if entry[0] is not None]
    return min(dated, key=lambda entry: (entry[0], entry[1])) if dated else None


def build_style_growth(
    *,
    raw_goals: Sequence[Mapping[str, Any]],
    tasks: Sequence[StylePreparationTaskRecord],
    routines: Sequence[StyleRoutineRecord],
    check_ins: Sequence[StyleRoutineCheckInRecord],
    challenges: Sequence[StyleChallengeRecord],
    actions: Sequence[StyleRealWorldActionRecord],
    outcomes: Sequence[StyleOutcomeRecordData],
    wardrobe_count: int,
    saved_outfit_count: Optional[int],
) -> StyleGrowthProjection:
    """Derive growth facts only from authoritative, non-withdrawn records."""
    active_actions = [a for a in actions if a.lifecycle_state != "withdrawn"]
    active_action_ids = {a.id for a in active_actions}
    active_outcomes = [
        o
        for o in outcomes
        if o.lifecycle_state != "withdrawn" and o.action_id in active_action_ids
    ]
    substantive = [o for o in active_outcomes if o.outcome != "prefer_not_to_answer"]
    positive = [o for o in substantive if o.outcome == "satisfied"]
    non_cancelled_goals = [
        g for g in raw_goals if g.get("status") != "cancelled" and g.get("goalId")
    ]
    completed_goals = [g for g in non_cancelled_goals if g.get("status") == "completed"]
    completed_challenges = [c for c in challenges if c.status == "completed"]
    active_tasks = [t for t in tasks if t.lifecycle_state == "active"]
    completed_tasks = [t for t in active_tasks if t.is_completed]
    non_archived_routines = [r for r in routines if r.lifecycle_state != "archived"]

    metrics = (
        GrowthMetric(
            metric_key="looks_tried",
            title="Looks tried",
            count=len(active_actions),
            available=True,
            qualifying_evidence=(
                "Distinct customer-confirmed real-world execution records. A repeated "
                "experience is its own record and counts once more."
            ),
            exclusions="Withdrawn actions never count.",
        ),
        GrowthMetric(
            metric_key="goals_completed",
            title="Goals completed",
            count=len(completed_goals),
            available=True,
            qualifying_evidence="Structured goals with customer-confirmed status completed.",
            exclusions="Cancelled, paused and active goals never count.",
        ),
        GrowthMetric(
            metric_key="outfits_created",
            title="Outfits created",
            count=saved_outfit_count or 0,
            available=saved_outfit_count is not None,
            qualifying_evidence=(
                "Owner-scoped saved looks whose source context is an outfit. Saving is "
                "the customer's acceptance of the combination."
            ),
            exclusions="Drafts, unsaved AI suggestions and non-outfit saves never count.",
        ),
        GrowthMetric(
            metric_key="positive_outcomes",
            title="Positive outcomes",
            count=len(positive),
            available=True,
            qualifying_evidence=(
                "Distinct active outcome reflections with an explicit positive overall rating."
            ),
            exclusions=(
                "Mixed, negative, prefer-not-to-answer, corrected-to-non-positive and "
                "withdrawn outcomes never count."
            ),
        ),
    )

    domains = (
        GrowthDomainSummary(
            domain_key="appearance_understanding",
            title="Appearance understanding",
            state=_growth_state(len(substantive)),
            evidence=f"{len(substantive)} active outcome reflections on executed actions.",
        ),
        GrowthDomainSummary(
            domain_key="decision_making",
            title="Decision-making",
            state=_growth_state(len(completed_challenges) + len(completed_goals)),
            evidence=(
                f"{len(completed_challenges)} completed challenges and "
                f"{len(completed_goals)} completed goals."
            ),
        ),
        GrowthDomainSummary(
            domain_key="goal_progress",
            title="Goal progress",
            state=_growth_state(len(completed_goals)),
            evidence=f"{len(completed_goals)} of {len(non_cancelled_goals)} non-cancelled goals completed.",
        ),
        GrowthDomainSummary(
            domain_key="practical_execution",
            title="Practical execution",
            state=_growth_state(len(active_actions) + len(completed_tasks)),
            evidence=(
                f"{len(active_actions)} executed actions and "
                f"{len(completed_tasks)} completed preparation steps."
            ),
        ),
        GrowthDomainSummary(
            domain_key="wardrobe_utilization",
            title="Wardrobe utilization",
            state=_growth_state(wardrobe_count),
            evidence=f"{wardrobe_count} wardrobe items recorded.",
        ),
        GrowthDomainSummary(
            domain_key="routine_development",
            title="Routine development",
            state=_growth_state(len(non_archived_routines)),
            evidence=f"{len(non_archived_routines)} non-archived routines.",
        ),
        GrowthDomainSummary(
            domain_key="outcome_improvement",
            title="Outcome improvement",
            state=_growth_state(len(positive)),
            evidence=(
                f"{len(positive)} positive among {len(substantive)} substantive outcome reflections."
            ),
        ),
        GrowthDomainSummary(
            domain_key="decision_confidence",
            title="Decision confidence",
            state=_growth_state(len(active_outcomes)),
            evidence=f"{len(active_outcomes)} reflected decisions with a recorded overall outcome.",
        ),
    )

    goal_dates = _first_utc(
        [
            (dt, str(g.get("goalId")))
            for g in completed_goals
            if (dt := parse_iso_datetime(g.get("completedAt"))) is not None
        ]
    )
    action_dates = _first_utc([(_as_utc(a.recorded_at), str(a.id)) for a in active_actions])
    goal_created_dates = _first_utc(
        [
            (dt, str(g.get("goalId")))
            for g in non_cancelled_goals
            if (dt := parse_iso_datetime(g.get("createdAt"))) is not None
        ]
    )
    outcome_dates = _first_utc([(_as_utc(o.recorded_at), str(o.id)) for o in substantive])
    completed_checkins = sorted(
        (ci for ci in check_ins if ci.status == "completed"),
        key=lambda ci: (ci.scheduled_date, str(ci.id)),
    )
    checkins_by_routine: dict[str, list[StyleRoutineCheckInRecord]] = {}
    for check_in in completed_checkins:
        checkins_by_routine.setdefault(str(check_in.routine_id), []).append(check_in)
    established_routine = next(
        (
            (routine_id, entries[2])
            for routine_id, entries in checkins_by_routine.items()
            if len(entries) >= 3
        ),
        None,
    )

    achievements = (
        GrowthAchievement(
            achievement_id="first_appearance_decision",
            title="First appearance decision",
            qualified=bool(non_cancelled_goals) or bool(active_actions),
            achieved_at=(goal_created_dates or action_dates or (None, None))[0],
            achieved_date_known=(goal_created_dates or action_dates) is not None,
            supporting_record_id=(goal_created_dates or action_dates or (None, None))[1],
            reconciliation="Re-evaluated on every read; cancelling the only goal and withdrawing every action removes it.",
        ),
        GrowthAchievement(
            achievement_id="first_look_tried",
            title="First look tried",
            qualified=bool(active_actions),
            achieved_at=action_dates[0] if action_dates else None,
            achieved_date_known=action_dates is not None,
            supporting_record_id=action_dates[1] if action_dates else None,
            reconciliation="Reconciles immediately when the supporting action is withdrawn.",
        ),
        GrowthAchievement(
            achievement_id="wardrobe_explorer",
            title="Wardrobe explorer",
            qualified=wardrobe_count >= WARDROBE_EXPLORER_MIN,
            achieved_at=None,
            achieved_date_known=False,
            supporting_record_id=None,
            reconciliation=(
                f"Requires at least {WARDROBE_EXPLORER_MIN} current wardrobe items; reconciled when items are deleted."
            ),
        ),
        GrowthAchievement(
            achievement_id="personal_style_discovery",
            title="Personal style discovery",
            qualified=bool(completed_goals) or len(substantive) >= 3,
            achieved_at=goal_dates[0] if goal_dates else (outcome_dates[0] if outcome_dates else None),
            achieved_date_known=goal_dates is not None or outcome_dates is not None,
            supporting_record_id=goal_dates[1] if goal_dates else (outcome_dates[1] if outcome_dates else None),
            reconciliation="Requires a completed goal or three substantive reflections; withdrawing them reconciles it.",
        ),
        GrowthAchievement(
            achievement_id="goal_completed",
            title="Goal completed",
            qualified=bool(completed_goals),
            achieved_at=goal_dates[0] if goal_dates else None,
            achieved_date_known=goal_dates is not None,
            supporting_record_id=goal_dates[1] if goal_dates else None,
            reconciliation="Reconciles when the goal is reopened or cancelled.",
        ),
        GrowthAchievement(
            achievement_id="routine_established",
            title="Routine established",
            qualified=established_routine is not None,
            achieved_at=None,
            achieved_date_known=False,
            supporting_record_id=established_routine[0] if established_routine else None,
            reconciliation="Requires three completed check-ins on one routine; undoing one reconciles it.",
        ),
    )

    return StyleGrowthProjection(
        metrics=metrics, domains=domains, achievements=achievements
    )
