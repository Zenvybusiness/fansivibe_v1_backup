"""Application service for H05.5-E Unified Style Progress Projection & Weekly Review."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from app.api.errors import not_found, validation
from app.domain.ports.repositories import (
    SavedLookRepository,
    StyleChallengeRecord,
    StyleChallengeRepository,
    StyleOutcomeRecordData,
    StyleOutcomeRepository,
    StylePreparationTaskRecord,
    StylePreparationTaskRepository,
    StyleRealWorldActionRecord,
    StyleRealWorldActionRepository,
    StyleRoutineCheckInRecord,
    StyleRoutineCheckInRepository,
    StyleRoutineRecord,
    StyleRoutineRepository,
    UserStateRepository,
    WardrobeItemRepository,
)
from app.domain.style_challenges import evaluate_challenge_catalog
from app.domain.style_routines import PausePeriod, ScheduleRevision, compute_routine_streaks, local_today
from app.domain.style_unified_intelligence import (
    DependencyStatus,
    DerivedMilestone,
    DomainProgressMeasures,
    NextUsefulAction,
    PersonalRoadmap,
    StyleGrowthProjection,
    WeeklyReviewSummary,
    build_style_growth,
    build_personal_roadmap,
    build_weekly_review,
    evaluate_milestones,
    parse_review_timezone,
    parse_review_timezone_with_source,
    resolve_next_useful_actions,
)


@dataclass(frozen=True)
class UnifiedStyleProgressProjection:
    data_status: str  # empty | available | partial | unavailable
    dependency_statuses: list[DependencyStatus]
    measures: DomainProgressMeasures
    roadmap: PersonalRoadmap
    next_actions: list[NextUsefulAction]
    weekly_review: WeeklyReviewSummary
    milestones: list[DerivedMilestone]
    growth: StyleGrowthProjection
    customer_state_kind: str  # new_customer | active_prep | multiple_goals | scheduled_routine | accepted_challenge | awaiting_reflection | completed_goal_or_maintenance | partial_info | unavailable


class StyleUnifiedProgressService:
    """Bounded read projection over existing authoritative Style Progress records."""

    def __init__(
        self,
        *,
        user_state: UserStateRepository,
        tasks: Optional[StylePreparationTaskRepository] = None,
        routines: Optional[StyleRoutineRepository] = None,
        check_ins: Optional[StyleRoutineCheckInRepository] = None,
        challenges: Optional[StyleChallengeRepository] = None,
        actions: Optional[StyleRealWorldActionRepository] = None,
        outcomes: Optional[StyleOutcomeRepository] = None,
        wardrobe: Optional[WardrobeItemRepository] = None,
        saved_looks: Optional[SavedLookRepository] = None,
        events: Optional[Any] = None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._user_state = user_state
        self._tasks = tasks
        self._routines = routines
        self._check_ins = check_ins
        self._challenges = challenges
        self._actions = actions
        self._outcomes = outcomes
        self._wardrobe = wardrobe
        self._saved_looks = saved_looks
        self._events = events
        self._clock = clock

    def _safe_load(
        self,
        domain: str,
        repo: Any,
        loader: Callable[[], Any],
        default: Any,
        statuses: list[DependencyStatus],
        unavailable_domains: set[str],
    ) -> Any:
        if repo is None:
            unavailable_domains.add(domain)
            statuses.append(DependencyStatus(domain=domain, status="unavailable", detail="repository_not_configured"))
            return default
        try:
            data = loader()
            statuses.append(
                DependencyStatus(
                    domain=domain,
                    status="available" if data else "empty",
                )
            )
            return data
        except Exception:
            unavailable_domains.add(domain)
            statuses.append(DependencyStatus(domain=domain, status="unavailable", detail="read_failed"))
            return default

    def get_weekly_review(
        self,
        *,
        user_id: UUID,
        timezone_override: Optional[str] = None,
        week_offset: int = 0,
    ) -> WeeklyReviewSummary:
        profile = self._user_state.get_profile(user_id=user_id)
        if profile is None:
            raise not_found()
        try:
            review_tz, tz_is_fallback = parse_review_timezone_with_source(
                timezone_override, profile.settings
            )
        except ValueError as exc:
            raise validation([{"field": "timezone", "error": str(exc)}]) from exc
        if week_offset < 0 or week_offset > 26:
            raise validation([{"field": "weekOffset", "error": "weekOffset must be between 0 and 26"}])

        statuses: list[DependencyStatus] = []
        unavailable: set[str] = set()
        raw_goals = list(profile.preferences.get("structured_goals") or [])
        tasks: list[StylePreparationTaskRecord] = self._safe_load(
            "preparation", self._tasks, lambda: self._tasks.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )
        routines: list[StyleRoutineRecord] = self._safe_load(
            "routines", self._routines, lambda: self._routines.list_for_user(user_id=user_id, include_archived=True), [], statuses, unavailable  # type: ignore[union-attr]
        )
        check_ins: list[StyleRoutineCheckInRecord] = self._safe_load(
            "routine_check_ins", self._check_ins, lambda: self._check_ins.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )
        challenges: list[StyleChallengeRecord] = self._safe_load(
            "challenges", self._challenges, lambda: self._challenges.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )
        actions: list[StyleRealWorldActionRecord] = self._safe_load(
            "actions", self._actions, lambda: self._actions.list_for_user(user_id=user_id, include_withdrawn=True), [], statuses, unavailable  # type: ignore[union-attr]
        )
        outcomes: list[StyleOutcomeRecordData] = self._safe_load(
            "outcomes", self._outcomes, lambda: self._outcomes.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )

        return build_weekly_review(
            now_utc=self._clock(),
            review_tz=review_tz,
            week_offset=week_offset,
            raw_goals=raw_goals,
            tasks=tasks,
            routines=routines,
            check_ins=check_ins,
            challenges=challenges,
            actions=actions,
            outcomes=outcomes,
            unavailable_domains=unavailable,
            timezone_is_fallback=tz_is_fallback,
        )

    def get_unified_projection(
        self,
        *,
        user_id: UUID,
        timezone_override: Optional[str] = None,
        week_offset: int = 0,
        dismissed_keys: set[str] = frozenset(),
        explicit_intention: Optional[str] = None,
    ) -> UnifiedStyleProgressProjection:
        profile = self._user_state.get_profile(user_id=user_id)
        if profile is None:
            raise not_found()
        try:
            review_tz, tz_is_fallback = parse_review_timezone_with_source(
                timezone_override, profile.settings
            )
        except ValueError as exc:
            raise validation([{"field": "timezone", "error": str(exc)}]) from exc
        if week_offset < 0 or week_offset > 26:
            raise validation([{"field": "weekOffset", "error": "weekOffset must be between 0 and 26"}])

        now_utc = self._clock()
        raw_goals = list(profile.preferences.get("structured_goals") or [])
        statuses: list[DependencyStatus] = [
            DependencyStatus(domain="goals", status="available" if raw_goals else "empty")
        ]
        unavailable: set[str] = set()

        tasks: list[StylePreparationTaskRecord] = self._safe_load(
            "preparation", self._tasks, lambda: self._tasks.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )
        routines: list[StyleRoutineRecord] = self._safe_load(
            "routines", self._routines, lambda: self._routines.list_for_user(user_id=user_id, include_archived=True), [], statuses, unavailable  # type: ignore[union-attr]
        )
        check_ins: list[StyleRoutineCheckInRecord] = self._safe_load(
            "routine_check_ins", self._check_ins, lambda: self._check_ins.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )
        challenges: list[StyleChallengeRecord] = self._safe_load(
            "challenges", self._challenges, lambda: self._challenges.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )
        actions: list[StyleRealWorldActionRecord] = self._safe_load(
            "actions", self._actions, lambda: self._actions.list_for_user(user_id=user_id, include_withdrawn=True), [], statuses, unavailable  # type: ignore[union-attr]
        )
        outcomes: list[StyleOutcomeRecordData] = self._safe_load(
            "outcomes", self._outcomes, lambda: self._outcomes.list_for_user(user_id=user_id), [], statuses, unavailable  # type: ignore[union-attr]
        )

        wardrobe_count = 0
        if self._wardrobe is not None:
            try:
                if hasattr(self._wardrobe, "get_for_user"):
                    _, wardrobe_count = self._wardrobe.get_for_user(user_id=user_id, page=1, page_size=1)
                elif hasattr(self._wardrobe, "list_items"):
                    wardrobe_count = len(self._wardrobe.list_items(user_id=user_id, limit=50))
            except Exception:
                wardrobe_count = 0

        saved_outfit_count: Optional[int] = None
        if self._saved_looks is not None:
            try:
                saved_outfit_count = self._saved_looks.get_outfit_coverage(
                    user_id=user_id
                ).saved_outfit_count
            except Exception:
                saved_outfit_count = None

        urgent_occasion_title: Optional[str] = None
        if self._events is not None and hasattr(self._events, "list_for_user"):
            try:
                today_local = now_utc.astimezone(review_tz).date()
                ev_res = self._events.list_for_user(user_id=user_id, from_date=today_local, page=1, page_size=5)
                ev_items = ev_res[0] if isinstance(ev_res, tuple) else list(ev_res)
                for ev in ev_items:
                    ev_date = getattr(ev, "event_date", None)
                    if ev_date is not None and today_local <= ev_date <= today_local + timedelta(days=7):
                        urgent_occasion_title = getattr(ev, "title", None)
                        break
            except Exception:
                pass

        # Routine measures
        non_archived_routines = [r for r in routines if r.lifecycle_state != "archived"]
        active_routines = [r for r in non_archived_routines if r.lifecycle_state == "active"]
        paused_routines = [r for r in non_archived_routines if r.lifecycle_state == "paused"]
        checkins_by_routine: dict[UUID, set] = {}
        for ci in check_ins:
            if ci.status == "completed":
                checkins_by_routine.setdefault(ci.routine_id, set()).add(ci.scheduled_date)

        routines_today_eligible: list[StyleRoutineRecord] = []
        routines_today_completed_ids: set[str] = set()
        best_current_streak = 0
        for r in active_routines:
            r_today = local_today(now_utc, r.timezone)
            streak = compute_routine_streaks(
                started_on=r.started_on,
                revisions=[ScheduleRevision.from_dict(x) for x in r.schedule_revisions],
                pause_periods=[PausePeriod.from_dict(x) for x in r.pause_periods],
                completed_dates=checkins_by_routine.get(r.id, set()),
                today=r_today,
            )
            if streak.current_streak > best_current_streak:
                best_current_streak = streak.current_streak
            if streak.today_eligible:
                routines_today_eligible.append(r)
                if streak.today_completed:
                    routines_today_completed_ids.add(str(r.id))

        # Challenge eligibility
        active_goal_categories = [
            str(g.get("category") or "")
            for g in raw_goals
            if g.get("status") not in ("completed", "cancelled")
        ]
        latest_ch_by_key: dict[str, str] = {}
        for c in challenges:
            latest_ch_by_key.setdefault(c.challenge_key, c.status)
        evaluated_challenges = evaluate_challenge_catalog(
            wardrobe_count=wardrobe_count,
            active_routine_count=len(active_routines),
            active_goal_categories=active_goal_categories,
            existing_challenge_keys=latest_ch_by_key,
        )
        eligible_suggestions_count = sum(1 for e in evaluated_challenges if e.eligible)

        # Actions & outcomes measures
        active_actions = [a for a in actions if a.lifecycle_state != "withdrawn"]
        active_action_ids = {a.id for a in active_actions}
        all_active_outcomes = [
            o for o in outcomes if o.lifecycle_state != "withdrawn" and o.action_id in active_action_ids
        ]
        substantive_outcomes = [
            o for o in all_active_outcomes if o.outcome != "prefer_not_to_answer"
        ]
        actions_with_outcome = {o.action_id for o in all_active_outcomes}
        actions_awaiting_reflection = [a for a in active_actions if a.id not in actions_with_outcome]

        active_tasks = [t for t in tasks if t.lifecycle_state == "active"]
        prep_done = sum(1 for t in active_tasks if t.is_completed)

        roadmap = build_personal_roadmap(
            raw_goals=raw_goals,
            tasks=tasks,
            eligible_suggestions_count=eligible_suggestions_count,
            active_routines_count=len(active_routines),
        )

        # Completed goal without linked maintenance
        routine_goal_ids = {str(r.goal_id) for r in non_archived_routines if r.goal_id is not None}
        completed_without_maint = next(
            (cg for cg in roadmap.completed_goals if cg.goal_id not in routine_goal_ids),
            None,
        )

        next_actions = resolve_next_useful_actions(
            roadmap=roadmap,
            tasks=tasks,
            challenges=challenges,
            routines_today_eligible=routines_today_eligible,
            routines_today_completed_ids=routines_today_completed_ids,
            actions_awaiting_reflection=actions_awaiting_reflection,
            has_completed_goal_without_maintenance=completed_without_maint,
            urgent_occasion_title=urgent_occasion_title,
            explicit_intention=explicit_intention,
            dismissed_keys=dismissed_keys,
            limit=3,
        )

        weekly_review = build_weekly_review(
            now_utc=now_utc,
            review_tz=review_tz,
            week_offset=week_offset,
            raw_goals=raw_goals,
            tasks=tasks,
            routines=routines,
            check_ins=check_ins,
            challenges=challenges,
            actions=actions,
            outcomes=outcomes,
            unavailable_domains=unavailable,
            timezone_is_fallback=tz_is_fallback,
        )

        milestones = evaluate_milestones(
            raw_goals=raw_goals,
            tasks=tasks,
            routines=routines,
            check_ins=check_ins,
            challenges=challenges,
            actions=actions,
            outcomes=outcomes,
        )

        growth = build_style_growth(
            raw_goals=raw_goals,
            tasks=tasks,
            routines=routines,
            check_ins=check_ins,
            challenges=challenges,
            actions=actions,
            outcomes=outcomes,
            wardrobe_count=wardrobe_count,
            saved_outfit_count=saved_outfit_count,
        )

        measures = DomainProgressMeasures(
            active_goals=len(roadmap.active_goals),
            paused_goals=len(roadmap.paused_goals),
            completed_goals=len(roadmap.completed_goals),
            prep_tasks_completed=prep_done,
            prep_tasks_total=len(active_tasks),
            active_routines=len(active_routines),
            paused_routines=len(paused_routines),
            routines_eligible_today=len(routines_today_eligible),
            routines_completed_today=len(routines_today_completed_ids),
            best_current_routine_streak=best_current_streak,
            active_challenges=sum(1 for c in challenges if c.status == "active"),
            completed_challenges=sum(1 for c in challenges if c.status == "completed"),
            eligible_challenge_suggestions=eligible_suggestions_count,
            reported_actions_active=len(active_actions),
            actions_awaiting_reflection=len(actions_awaiting_reflection),
            outcome_reflections_active=len(substantive_outcomes),
        )

        has_any_data = (
            measures.active_goals > 0
            or measures.paused_goals > 0
            or measures.completed_goals > 0
            or measures.prep_tasks_total > 0
            or len(non_archived_routines) > 0
            or len(challenges) > 0
            or measures.reported_actions_active > 0
        )
        if unavailable and not has_any_data:
            data_status = "unavailable"
        elif unavailable:
            data_status = "partial"
        elif not has_any_data:
            data_status = "empty"
        else:
            data_status = "available"

        if data_status == "unavailable":
            state_kind = "unavailable"
        elif not has_any_data:
            state_kind = "new_customer"
        elif roadmap.has_unfinished_preparation:
            state_kind = "active_prep"
        elif measures.active_goals > 1:
            state_kind = "multiple_goals"
        elif measures.routines_eligible_today > measures.routines_completed_today:
            state_kind = "scheduled_routine"
        elif measures.active_challenges > 0:
            state_kind = "accepted_challenge"
        elif measures.actions_awaiting_reflection > 0:
            state_kind = "awaiting_reflection"
        elif completed_without_maint is not None or measures.completed_goals > 0:
            state_kind = "completed_goal_or_maintenance"
        elif unavailable:
            state_kind = "partial_info"
        else:
            state_kind = "partial_info"

        return UnifiedStyleProgressProjection(
            data_status=data_status,
            dependency_statuses=statuses,
            measures=measures,
            roadmap=roadmap,
            next_actions=next_actions,
            weekly_review=weekly_review,
            milestones=milestones,
            growth=growth,
            customer_state_kind=state_kind,
        )
