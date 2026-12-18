"""Application service for H05.5-C persistent habits, routines & check-ins."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from app.api.errors import conflict, not_found, validation
from app.domain.ports.repositories import (
    StyleRealWorldActionRepository,
    StyleRoutineCheckInRecord,
    StyleRoutineCheckInRepository,
    StyleRoutineRecord,
    StyleRoutineRepository,
    UserStateRepository,
    WardrobeItemRepository,
)
from app.domain.style_progress import find_goal_by_id
from app.domain.style_routines import (
    MAX_ROUTINES_PER_USER,
    ROUTINE_DOMAINS,
    ROUTINE_SOURCES,
    PausePeriod,
    RoutineStreakSummary,
    ScheduleRevision,
    compute_routine_streaks,
    is_eligible_on,
    local_today,
    next_schedule_revisions,
    normalize_schedule,
    validate_routine_transition,
    validate_timezone,
)


@dataclass(frozen=True)
class StyleRoutineBundle:
    routine: StyleRoutineRecord
    streak: RoutineStreakSummary
    recent_check_ins: list[StyleRoutineCheckInRecord]
    linked_resource_status: Optional[str] = None


@dataclass(frozen=True)
class StyleRoutineHistoryPage:
    routine: StyleRoutineRecord
    items: list[StyleRoutineCheckInRecord]
    limit: int
    offset: int


def _parse_revisions(raw: list[dict[str, Any]]) -> list[ScheduleRevision]:
    return [ScheduleRevision.from_dict(item) for item in raw]


def _parse_pauses(raw: list[dict[str, Any]]) -> list[PausePeriod]:
    return [PausePeriod.from_dict(item) for item in raw]


class StyleRoutineService:
    """Owner-scoped routine, schedule, check-in, and streak orchestration."""

    def __init__(
        self,
        *,
        routines: StyleRoutineRepository,
        check_ins: StyleRoutineCheckInRepository,
        user_state: Optional[UserStateRepository] = None,
        wardrobe: Optional[WardrobeItemRepository] = None,
        actions: Optional[StyleRealWorldActionRepository] = None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._routines = routines
        self._check_ins = check_ins
        self._user_state = user_state
        self._wardrobe = wardrobe
        self._actions = actions
        self._clock = clock

    def _build_bundle(
        self,
        routine: StyleRoutineRecord,
        check_ins: list[StyleRoutineCheckInRecord],
        *,
        linked_resource_status: Optional[str] = None,
    ) -> StyleRoutineBundle:
        today = local_today(self._clock(), routine.timezone)
        completed_dates = {
            c.scheduled_date for c in check_ins if c.status == "completed"
        }
        streak = compute_routine_streaks(
            started_on=routine.started_on,
            revisions=_parse_revisions(routine.schedule_revisions),
            pause_periods=_parse_pauses(routine.pause_periods),
            completed_dates=completed_dates,
            today=today,
        )
        return StyleRoutineBundle(
            routine=routine,
            streak=streak,
            recent_check_ins=check_ins[:14],
            linked_resource_status=linked_resource_status,
        )

    def _resolve_linked_resource_statuses(
        self,
        *,
        user_id: UUID,
        routines: list[StyleRoutineRecord],
    ) -> dict[UUID, Optional[str]]:
        if self._actions is None:
            return {}
        has_action_links = any(
            r.linked_resource_type == "reported_action" and r.linked_resource_id
            for r in routines
        )
        if not has_action_links:
            return {}
        actions_by_id = {
            str(a.id): a.lifecycle_state
            for a in self._actions.list_for_user(user_id=user_id, include_withdrawn=True)
        }
        result: dict[UUID, Optional[str]] = {}
        for r in routines:
            if r.linked_resource_type == "reported_action" and r.linked_resource_id:
                result[r.id] = actions_by_id.get(r.linked_resource_id, "withdrawn")
        return result

    def list_routines(
        self,
        *,
        user_id: UUID,
        include_archived: bool = False,
    ) -> list[StyleRoutineBundle]:
        routines = self._routines.list_for_user(
            user_id=user_id, include_archived=include_archived
        )
        all_check_ins = self._check_ins.list_for_user(user_id=user_id)
        by_routine: dict[UUID, list[StyleRoutineCheckInRecord]] = {}
        for item in all_check_ins:
            by_routine.setdefault(item.routine_id, []).append(item)
        linked_statuses = self._resolve_linked_resource_statuses(
            user_id=user_id, routines=routines
        )
        return [
            self._build_bundle(
                r,
                by_routine.get(r.id, []),
                linked_resource_status=linked_statuses.get(r.id),
            )
            for r in routines
        ]

    def create_routine(
        self,
        *,
        user_id: UUID,
        title: str,
        description: Optional[str] = None,
        domain: str = "general",
        schedule_kind: str = "daily",
        weekdays: Optional[list[int]] = None,
        timezone_name: str = "UTC",
        goal_id: Optional[UUID] = None,
        linked_resource_id: Optional[str] = None,
        linked_resource_type: Optional[str] = None,
        linked_resource_revision: Optional[str] = None,
        source: str = "user",
        explicitly_accepted: bool = True,
        idempotency_key: Optional[str] = None,
    ) -> StyleRoutineBundle:
        trimmed_title = title.strip()
        if not trimmed_title or len(trimmed_title) > 200:
            raise validation([{"field": "title", "error": "title must be 1..200 characters"}])
        normalized_desc = (
            description.strip()
            if isinstance(description, str) and description.strip()
            else None
        )
        if normalized_desc is not None and len(normalized_desc) > 500:
            raise validation([{"field": "description", "error": "description max length is 500"}])
        if domain not in ROUTINE_DOMAINS:
            raise validation([{"field": "domain", "error": "unsupported routine domain"}])
        if source not in ROUTINE_SOURCES:
            raise validation([{"field": "source", "error": "unsupported routine source"}])
        if not explicitly_accepted:
            raise validation([{"field": "explicitlyAccepted", "error": "routine must be explicitly accepted"}])
        try:
            tz_valid = validate_timezone(timezone_name)
            norm_kind, norm_weekdays = normalize_schedule(schedule_kind, weekdays)
        except ValueError as exc:
            raise validation([{"field": "schedule", "error": str(exc)}]) from exc

        # Validate optional goal link and serialize against concurrent account deletion under UserState row lock first.
        if self._user_state is not None:
            lock_profile = getattr(self._user_state, "get_profile_for_update", None)
            profile = (
                lock_profile(user_id=user_id)
                if callable(lock_profile)
                else self._user_state.get_profile(user_id=user_id)
            )
            if profile is None:
                raise not_found()
            raw_goals = profile.preferences.get("structured_goals") or []
            if goal_id is not None and find_goal_by_id(raw_goals, goal_id) is None:
                raise not_found()
            if linked_resource_type == "goal":
                if not linked_resource_id:
                    raise validation([{"field": "linkedResourceId", "error": "linkedResourceId is required for goal link"}])
                try:
                    linked_goal_uuid = UUID(linked_resource_id)
                except ValueError as exc:
                    raise validation([{"field": "linkedResourceId", "error": "must be a valid UUID"}]) from exc
                if find_goal_by_id(raw_goals, linked_goal_uuid) is None:
                    raise not_found()

        if linked_resource_type is not None:
            allowed_resource_types = {
                "wardrobe_item",
                "goal",
                "grooming_guide",
                "grooming_activity",
                "reported_action",
            }
            if linked_resource_type not in allowed_resource_types:
                raise validation([{"field": "linkedResourceType", "error": "unsupported linked resource type"}])
            if linked_resource_type == "wardrobe_item":
                if not linked_resource_id:
                    raise validation([{"field": "linkedResourceId", "error": "linkedResourceId is required for wardrobe_item"}])
                if self._wardrobe is None:
                    raise conflict("wardrobe_verification_unavailable")
                try:
                    item_uuid = UUID(linked_resource_id)
                except ValueError as exc:
                    raise validation([{"field": "linkedResourceId", "error": "must be a valid UUID"}]) from exc
                wardrobe_getter = getattr(self._wardrobe, "get_by_id", None) or getattr(self._wardrobe, "get_item", None)
                if wardrobe_getter is None or wardrobe_getter(user_id=user_id, item_id=item_uuid) is None:
                    raise not_found()
            elif linked_resource_type == "reported_action":
                if not linked_resource_id:
                    raise validation([{"field": "linkedResourceId", "error": "linkedResourceId is required for reported_action"}])
                if self._actions is None:
                    raise conflict("action_verification_unavailable")
                try:
                    act_uuid = UUID(linked_resource_id)
                except ValueError as exc:
                    raise validation([{"field": "linkedResourceId", "error": "must be a valid UUID"}]) from exc
                act = self._actions.get_for_user(
                    user_id=user_id, action_id=act_uuid, for_update=True
                )
                if act is None or act.lifecycle_state == "withdrawn":
                    raise not_found()

        if idempotency_key is not None:
            existing = self._routines.get_by_idempotency_key(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if existing is not None:
                existing_revs = _parse_revisions(existing.schedule_revisions)
                first_rev = existing_revs[0] if existing_revs else None
                matches = (
                    existing.title == trimmed_title
                    and existing.description == normalized_desc
                    and existing.domain == domain
                    and existing.timezone == tz_valid
                    and existing.goal_id == goal_id
                    and first_rev is not None
                    and first_rev.kind == norm_kind
                    and first_rev.weekdays == norm_weekdays
                )
                if not matches:
                    raise conflict("idempotency_key_conflict")
                check_ins = self._check_ins.list_for_routine(
                    user_id=user_id, routine_id=existing.id
                )
                return self._build_bundle(existing, check_ins)

        active_routines = self._routines.list_for_user(
            user_id=user_id, include_archived=False
        )
        if len(active_routines) >= MAX_ROUTINES_PER_USER:
            raise validation([{"field": "routines", "error": f"maximum {MAX_ROUTINES_PER_USER} active routines"}])

        now_utc = self._clock()
        started_on = local_today(now_utc, tz_valid)
        rev1 = ScheduleRevision(
            revision=1,
            kind=norm_kind,
            weekdays=norm_weekdays,
            effective_from=started_on,
            created_at=now_utc.isoformat(),
        )
        created = self._routines.create(
            user_id=user_id,
            goal_id=goal_id,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            title=trimmed_title,
            description=normalized_desc,
            domain=domain,
            source=source,
            explicitly_accepted=True,
            timezone_name=tz_valid,
            schedule_revisions=[rev1.to_dict()],
            started_on=started_on,
            idempotency_key=idempotency_key,
        )
        return self._build_bundle(created, [])

    def update_routine(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        expected_version: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        description_set: bool = False,
        domain: Optional[str] = None,
        lifecycle_state: Optional[str] = None,
        schedule_kind: Optional[str] = None,
        weekdays: Optional[list[int]] = None,
        timezone_name: Optional[str] = None,
    ) -> StyleRoutineBundle:
        current = self._routines.get_for_update(user_id=user_id, routine_id=routine_id)
        if current is None:
            raise not_found()
        if current.version != expected_version:
            raise conflict("stale_routine_version")

        trimmed_title: Optional[str] = None
        if title is not None:
            trimmed_title = title.strip()
            if not trimmed_title or len(trimmed_title) > 200:
                raise validation([{"field": "title", "error": "title must be 1..200 characters"}])

        normalized_desc: Optional[str] = None
        if description_set:
            normalized_desc = (
                description.strip()
                if isinstance(description, str) and description.strip()
                else None
            )
            if normalized_desc is not None and len(normalized_desc) > 500:
                raise validation([{"field": "description", "error": "description max length is 500"}])

        if domain is not None and domain not in ROUTINE_DOMAINS:
            raise validation([{"field": "domain", "error": "unsupported routine domain"}])

        next_tz = current.timezone
        if timezone_name is not None:
            try:
                next_tz = validate_timezone(timezone_name)
            except ValueError as exc:
                raise validation([{"field": "timezone", "error": str(exc)}]) from exc

        now_utc = self._clock()
        today = local_today(now_utc, next_tz)

        next_lifecycle: Optional[str] = None
        next_pauses: Optional[list[dict[str, Any]]] = None
        if lifecycle_state is not None and lifecycle_state != current.lifecycle_state:
            try:
                validate_routine_transition(current.lifecycle_state, lifecycle_state)
            except ValueError as exc:
                raise validation([{"field": "lifecycleState", "error": str(exc)}]) from exc
            next_lifecycle = lifecycle_state
            pauses = _parse_pauses(current.pause_periods)
            if lifecycle_state == "paused":
                today_ci = self._check_ins.get_for_date(
                    user_id=user_id, routine_id=routine_id, scheduled_date=today
                )
                paused_on = (
                    today + timedelta(days=1)
                    if today_ci is not None and today_ci.status == "completed"
                    else today
                )
                pauses.append(PausePeriod(paused_on=paused_on, resumed_on=None))
            elif lifecycle_state == "active" and current.lifecycle_state == "paused":
                if pauses and pauses[-1].resumed_on is None:
                    last = pauses[-1]
                    if last.paused_on > today:
                        pauses.pop()
                    else:
                        pauses[-1] = PausePeriod(paused_on=last.paused_on, resumed_on=today)
            next_pauses = [p.to_dict() for p in pauses]

        next_sched_rev_num: Optional[int] = None
        next_sched_revs: Optional[list[dict[str, Any]]] = None
        if schedule_kind is not None:
            try:
                norm_kind, norm_weekdays = normalize_schedule(schedule_kind, weekdays)
            except ValueError as exc:
                raise validation([{"field": "schedule", "error": str(exc)}]) from exc
            existing_revs = _parse_revisions(current.schedule_revisions)
            today_ci = self._check_ins.get_for_date(
                user_id=user_id, routine_id=routine_id, scheduled_date=today
            )
            has_completed_today = today_ci is not None and today_ci.status == "completed"
            next_sched_rev_num = current.current_schedule_revision + 1
            updated_revs = next_schedule_revisions(
                existing_revs,
                today=today,
                has_completed_today=has_completed_today,
                kind=norm_kind,
                weekdays=norm_weekdays,
                new_revision_number=next_sched_rev_num,
                now_iso=now_utc.isoformat(),
            )
            next_sched_revs = [r.to_dict() for r in updated_revs]

        updated = self._routines.update(
            user_id=user_id,
            routine_id=routine_id,
            expected_version=expected_version,
            title=trimmed_title,
            description=normalized_desc,
            description_set=description_set,
            domain=domain,
            lifecycle_state=next_lifecycle,
            timezone_name=next_tz if timezone_name is not None else None,
            current_schedule_revision=next_sched_rev_num,
            schedule_revisions=next_sched_revs,
            pause_periods=next_pauses,
        )
        if updated is None:
            raise conflict("stale_routine_version")

        check_ins = self._check_ins.list_for_routine(
            user_id=user_id, routine_id=routine_id
        )
        return self._build_bundle(updated, check_ins)

    def record_check_in(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        action: str = "complete",
        scheduled_date: Optional[date] = None,
        correction_reason: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> tuple[StyleRoutineCheckInRecord, StyleRoutineBundle]:
        if action not in ("complete", "undo", "correct_complete", "correct_undo"):
            raise validation([{"field": "action", "error": "unsupported check-in action"}])

        routine = self._routines.get_for_update(user_id=user_id, routine_id=routine_id)
        if routine is None:
            raise not_found()
        if routine.lifecycle_state != "active":
            raise conflict(f"routine_is_{routine.lifecycle_state}")

        now_utc = self._clock()
        today = local_today(now_utc, routine.timezone)
        target_date = scheduled_date or today

        if target_date > today:
            raise validation([{"field": "scheduledDate", "error": "cannot check in for a future date"}])
        if target_date < routine.started_on:
            raise validation([{"field": "scheduledDate", "error": "date precedes routine start"}])

        is_correction = action in ("correct_complete", "correct_undo")
        if target_date < today:
            if not is_correction and action != "undo":
                raise validation([{"field": "scheduledDate", "error": "historical check-in requires correction action"}])

        target_status = "completed" if action in ("complete", "correct_complete") else "undone"

        if idempotency_key is not None:
            existing_idem = self._check_ins.get_by_idempotency_key(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if existing_idem is not None:
                if (
                    existing_idem.routine_id != routine_id
                    or existing_idem.scheduled_date != target_date
                    or existing_idem.status != target_status
                ):
                    raise conflict("idempotency_key_conflict")
                all_ci = self._check_ins.list_for_routine(
                    user_id=user_id, routine_id=routine_id
                )
                return existing_idem, self._build_bundle(routine, all_ci)

        revisions = _parse_revisions(routine.schedule_revisions)
        pauses = _parse_pauses(routine.pause_periods)
        eligible, active_rev = is_eligible_on(
            day=target_date,
            started_on=routine.started_on,
            revisions=revisions,
            pause_periods=pauses,
        )
        if not eligible or active_rev is None:
            raise validation([{"field": "scheduledDate", "error": "date is not scheduled or was paused"}])

        norm_reason = (
            correction_reason.strip()
            if isinstance(correction_reason, str) and correction_reason.strip()
            else None
        )
        if norm_reason is not None and len(norm_reason) > 300:
            raise validation([{"field": "correctionReason", "error": "correctionReason max length is 300"}])

        record = self._check_ins.upsert_check_in(
            user_id=user_id,
            routine_id=routine_id,
            scheduled_date=target_date,
            schedule_revision=active_rev.revision,
            status=target_status,
            completed_at=now_utc if target_status == "completed" else None,
            corrected_at=now_utc if is_correction else None,
            correction_reason=norm_reason if is_correction else None,
            idempotency_key=idempotency_key,
        )
        all_ci = self._check_ins.list_for_routine(
            user_id=user_id, routine_id=routine_id
        )
        return record, self._build_bundle(routine, all_ci)

    def get_history(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        limit: int = 30,
        offset: int = 0,
    ) -> StyleRoutineHistoryPage:
        routine = self._routines.get_for_user(user_id=user_id, routine_id=routine_id)
        if routine is None:
            raise not_found()
        bounded_limit = max(1, min(limit, 90))
        bounded_offset = max(0, offset)
        items = self._check_ins.list_for_routine(
            user_id=user_id,
            routine_id=routine_id,
            limit=bounded_limit,
            offset=bounded_offset,
        )
        return StyleRoutineHistoryPage(
            routine=routine,
            items=items,
            limit=bounded_limit,
            offset=bounded_offset,
        )
