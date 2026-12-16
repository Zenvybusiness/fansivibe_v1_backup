"""Application service for H05.5-D Real-World Actions, Outcomes & Journey."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from app.api.errors import conflict, not_found, validation
from app.domain.ports.repositories import (
    StyleChallengeRepository,
    StyleOutcomeRecordData,
    StyleOutcomeRepository,
    StyleRealWorldActionRecord,
    StyleRealWorldActionRepository,
    StyleRoutineCheckInRepository,
    StyleRoutineRepository,
    UserStateRepository,
    WardrobeItemRepository,
)
from app.domain.style_actions_outcomes import (
    ACTION_SOURCE,
    ACTION_TYPES,
    OUTCOME_CHOICES,
    OUTCOME_PROVENANCE,
    OUTCOME_PURPOSE,
    OutcomeNextAction,
    derive_outcome_next_action,
    validate_action_date_fields,
)
from app.domain.style_progress import find_goal_by_id


@dataclass(frozen=True)
class ActionWithOutcome:
    action: StyleRealWorldActionRecord
    outcome: Optional[StyleOutcomeRecordData]
    next_action: OutcomeNextAction


@dataclass(frozen=True)
class JourneyTimelineEntry:
    entry_id: str
    kind: str  # goal | challenge_accepted | challenge_completed | action_reported | action_corrected | action_withdrawn | outcome_reported | outcome_corrected | outcome_withdrawn | routine_checkin
    title: str
    detail: str
    occurred_at: datetime
    lifecycle_state: str
    linked_id: Optional[str] = None


@dataclass(frozen=True)
class StyleJourneyPage:
    entries: list[JourneyTimelineEntry]
    total: int
    limit: int
    offset: int


class StyleActionOutcomeService:
    """Owner-scoped service for customer-reported real-world actions and outcomes."""

    def __init__(
        self,
        *,
        actions: StyleRealWorldActionRepository,
        outcomes: StyleOutcomeRepository,
        user_state: UserStateRepository,
        challenges: Optional[StyleChallengeRepository] = None,
        wardrobe: Optional[WardrobeItemRepository] = None,
        routines: Optional[StyleRoutineRepository] = None,
        check_ins: Optional[StyleRoutineCheckInRepository] = None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._actions = actions
        self._outcomes = outcomes
        self._user_state = user_state
        self._challenges = challenges
        self._wardrobe = wardrobe
        self._routines = routines
        self._check_ins = check_ins
        self._clock = clock

    def _bundle_action(
        self,
        action: StyleRealWorldActionRecord,
        outcome: Optional[StyleOutcomeRecordData],
    ) -> ActionWithOutcome:
        active_outcome = (
            outcome
            if outcome is not None
            and outcome.lifecycle_state != "withdrawn"
            and action.lifecycle_state != "withdrawn"
            else None
        )
        next_action = derive_outcome_next_action(
            outcome=active_outcome.outcome if active_outcome is not None else None,
            action_title=action.title,
            action_type=action.action_type,
        )
        return ActionWithOutcome(
            action=action,
            outcome=outcome,
            next_action=next_action,
        )

    def list_actions(
        self, *, user_id: UUID, include_withdrawn: bool = True
    ) -> list[ActionWithOutcome]:
        actions = self._actions.list_for_user(
            user_id=user_id, include_withdrawn=include_withdrawn
        )
        outcomes = self._outcomes.list_for_user(user_id=user_id)
        by_action: dict[UUID, StyleOutcomeRecordData] = {}
        for o in outcomes:
            if o.action_id not in by_action or o.lifecycle_state != "withdrawn":
                by_action[o.action_id] = o
        return [self._bundle_action(a, by_action.get(a.id)) for a in actions]

    def report_action(
        self,
        *,
        user_id: UUID,
        action_type: str,
        title: str,
        explicitly_confirmed: bool,
        date_precision: str = "unknown",
        occurred_on: Optional[date] = None,
        approximate_period: Optional[str] = None,
        goal_id: Optional[UUID] = None,
        challenge_id: Optional[UUID] = None,
        decision_id: Optional[str] = None,
        linked_resource_id: Optional[str] = None,
        linked_resource_type: Optional[str] = None,
        linked_resource_revision: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> ActionWithOutcome:
        if action_type not in ACTION_TYPES:
            raise validation([{"field": "actionType", "error": "unsupported action type"}])
        trimmed_title = title.strip()
        if not trimmed_title or len(trimmed_title) > 200:
            raise validation([{"field": "title", "error": "title must be 1..200 characters"}])
        if not explicitly_confirmed:
            raise validation([{"field": "explicitlyConfirmed", "error": "explicit customer confirmation required"}])

        today_utc = self._clock().astimezone(timezone.utc).date()
        try:
            clean_date, clean_period = validate_action_date_fields(
                date_precision=date_precision,
                occurred_on=occurred_on,
                approximate_period=approximate_period,
                today_utc=today_utc,
            )
        except ValueError as exc:
            raise validation([{"field": "datePrecision", "error": str(exc)}]) from exc

        if idempotency_key:
            replay = self._actions.get_by_idempotency_key(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if replay is not None:
                if (
                    replay.action_type != action_type
                    or replay.title != trimmed_title
                    or replay.goal_id != goal_id
                    or replay.challenge_id != challenge_id
                    or replay.occurred_on != clean_date
                    or replay.date_precision != date_precision
                ):
                    raise conflict("idempotency_key_conflict")
                existing_outcome = self._outcomes.get_active_for_action(
                    user_id=user_id, action_id=replay.id
                )
                return self._bundle_action(replay, existing_outcome)

        # Lock profile unconditionally so concurrent account deletion or goal removal serializes cleanly.
        profile = self._user_state.get_profile_for_update(user_id=user_id)
        if profile is None:
            raise not_found()
        if goal_id is not None:
            goals = list(profile.preferences.get("structured_goals") or [])
            if find_goal_by_id(goals, goal_id) is None:
                raise not_found()

        if challenge_id is not None:
            if self._challenges is None:
                raise conflict("challenge_verification_unavailable")
            ch = self._challenges.get_for_user(
                user_id=user_id, challenge_id=challenge_id, for_update=True
            )
            if ch is None:
                raise not_found()

        if linked_resource_type == "selected_appearance":
            raise validation([{"field": "linkedResourceType", "error": "selected_appearance verification is unavailable"}])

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

        record = self._actions.create(
            user_id=user_id,
            action_type=action_type,
            title=trimmed_title,
            goal_id=goal_id,
            challenge_id=challenge_id,
            decision_id=decision_id.strip() if isinstance(decision_id, str) and decision_id.strip() else None,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            occurred_on=clean_date,
            date_precision=date_precision,
            approximate_period=clean_period,
            explicitly_confirmed=True,
            source=ACTION_SOURCE,
            idempotency_key=idempotency_key,
        )
        return self._bundle_action(record, None)

    def correct_or_withdraw_action(
        self,
        *,
        user_id: UUID,
        action_id: UUID,
        expected_version: int,
        operation: str,  # "correct" | "withdraw"
        title: Optional[str] = None,
        date_precision: Optional[str] = None,
        occurred_on: Optional[date] = None,
        approximate_period: Optional[str] = None,
        correction_reason: Optional[str] = None,
    ) -> ActionWithOutcome:
        if operation not in ("correct", "withdraw"):
            raise validation([{"field": "operation", "error": "must be correct or withdraw"}])
        existing = self._actions.get_for_user(
            user_id=user_id, action_id=action_id, for_update=True
        )
        if existing is None:
            raise not_found()
        if existing.version != expected_version:
            raise conflict("stale_action")
        if existing.lifecycle_state == "withdrawn":
            raise conflict("action_already_withdrawn")

        now = self._clock()
        clean_reason = (
            correction_reason.strip()
            if isinstance(correction_reason, str) and correction_reason.strip()
            else None
        )
        if clean_reason is not None and len(clean_reason) > 300:
            raise validation([{"field": "correctionReason", "error": "max length is 300"}])

        if operation == "withdraw":
            updated = self._actions.update(
                user_id=user_id,
                action_id=action_id,
                expected_version=expected_version,
                lifecycle_state="withdrawn",
                correction_reason=clean_reason,
                withdrawn_at=now,
            )
            if updated is None:
                raise conflict("stale_action")
            return self._bundle_action(updated, None)

        new_title = title.strip() if isinstance(title, str) and title.strip() else existing.title
        if len(new_title) > 200:
            raise validation([{"field": "title", "error": "max length is 200"}])

        new_precision = date_precision or existing.date_precision
        target_occurred = occurred_on if date_precision is not None or occurred_on is not None else existing.occurred_on
        if new_precision != "exact":
            target_occurred = None
        target_period = (
            None
            if new_precision != "approximate"
            else (approximate_period if approximate_period is not None else existing.approximate_period)
        )
        today_utc = now.astimezone(timezone.utc).date()
        try:
            clean_date, clean_period = validate_action_date_fields(
                date_precision=new_precision,
                occurred_on=target_occurred,
                approximate_period=target_period,
                today_utc=today_utc,
            )
        except ValueError as exc:
            raise validation([{"field": "datePrecision", "error": str(exc)}]) from exc

        updated = self._actions.update(
            user_id=user_id,
            action_id=action_id,
            expected_version=expected_version,
            title=new_title,
            occurred_on=clean_date,
            date_precision=new_precision,
            approximate_period=clean_period,
            clear_occurred_on=(clean_date is None),
            clear_approximate_period=(clean_period is None),
            lifecycle_state="corrected",
            correction_reason=clean_reason,
            corrected_at=now,
        )
        if updated is None:
            raise conflict("stale_action")
        existing_outcome = self._outcomes.get_active_for_action(
            user_id=user_id, action_id=updated.id
        )
        return self._bundle_action(updated, existing_outcome)

    def report_outcome(
        self,
        *,
        user_id: UUID,
        action_id: UUID,
        outcome: str,
        feedback_note: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> ActionWithOutcome:
        if outcome not in OUTCOME_CHOICES:
            raise validation([{"field": "outcome", "error": "unsupported outcome choice"}])
        clean_note = (
            feedback_note.strip()
            if isinstance(feedback_note, str) and feedback_note.strip()
            else None
        )
        if clean_note is not None and len(clean_note) > 500:
            raise validation([{"field": "feedbackNote", "error": "max length is 500"}])

        if idempotency_key:
            replay = self._outcomes.get_by_idempotency_key(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if replay is not None:
                if (
                    replay.action_id != action_id
                    or replay.outcome != outcome
                    or replay.feedback_note != clean_note
                ):
                    raise conflict("idempotency_key_conflict")
                action = self._actions.get_for_user(user_id=user_id, action_id=action_id)
                if action is None:
                    raise not_found()
                return self._bundle_action(action, replay)

        action = self._actions.get_for_user(
            user_id=user_id, action_id=action_id, for_update=True
        )
        if action is None:
            raise not_found()
        if action.lifecycle_state == "withdrawn":
            raise conflict("action_withdrawn")

        existing = self._outcomes.get_active_for_action(
            user_id=user_id, action_id=action_id
        )
        if existing is not None:
            raise conflict("outcome_already_reported")

        record = self._outcomes.create(
            user_id=user_id,
            action_id=action_id,
            outcome=outcome,
            feedback_note=clean_note,
            purpose=OUTCOME_PURPOSE,
            provenance=OUTCOME_PROVENANCE,
            idempotency_key=idempotency_key,
        )
        return self._bundle_action(action, record)

    def correct_or_withdraw_outcome(
        self,
        *,
        user_id: UUID,
        outcome_id: UUID,
        expected_version: int,
        operation: str,  # "correct" | "withdraw"
        outcome: Optional[str] = None,
        feedback_note: Optional[str] = None,
        correction_reason: Optional[str] = None,
    ) -> ActionWithOutcome:
        if operation not in ("correct", "withdraw"):
            raise validation([{"field": "operation", "error": "must be correct or withdraw"}])
        existing = self._outcomes.get_for_user(
            user_id=user_id, outcome_id=outcome_id, for_update=True
        )
        if existing is None:
            raise not_found()
        if existing.version != expected_version:
            raise conflict("stale_outcome")
        if existing.lifecycle_state == "withdrawn":
            raise conflict("outcome_already_withdrawn")

        action = self._actions.get_for_user(
            user_id=user_id,
            action_id=existing.action_id,
            for_update=(operation == "correct"),
        )
        if action is None:
            raise not_found()

        now = self._clock()
        clean_reason = (
            correction_reason.strip()
            if isinstance(correction_reason, str) and correction_reason.strip()
            else None
        )
        if clean_reason is not None and len(clean_reason) > 300:
            raise validation([{"field": "correctionReason", "error": "max length is 300"}])

        if operation == "withdraw":
            updated = self._outcomes.update(
                user_id=user_id,
                outcome_id=outcome_id,
                expected_version=expected_version,
                lifecycle_state="withdrawn",
                correction_reason=clean_reason,
                withdrawn_at=now,
            )
            if updated is None:
                raise conflict("stale_outcome")
            return self._bundle_action(action, updated)

        if action.lifecycle_state == "withdrawn":
            raise conflict("action_withdrawn")

        next_outcome = outcome or existing.outcome
        if next_outcome not in OUTCOME_CHOICES:
            raise validation([{"field": "outcome", "error": "unsupported outcome choice"}])
        next_note = (
            feedback_note.strip()
            if isinstance(feedback_note, str) and feedback_note.strip()
            else (None if feedback_note == "" else existing.feedback_note)
        )
        if next_note is not None and len(next_note) > 500:
            raise validation([{"field": "feedbackNote", "error": "max length is 500"}])

        updated = self._outcomes.update(
            user_id=user_id,
            outcome_id=outcome_id,
            expected_version=expected_version,
            outcome=next_outcome,
            feedback_note=next_note,
            clear_feedback_note=(next_note is None),
            lifecycle_state="corrected",
            correction_reason=clean_reason,
            corrected_at=now,
        )
        if updated is None:
            raise conflict("stale_outcome")
        return self._bundle_action(action, updated)

    def get_journey(
        self, *, user_id: UUID, limit: int = 50, offset: int = 0
    ) -> StyleJourneyPage:
        profile = self._user_state.get_profile(user_id=user_id)
        if profile is None:
            raise not_found()

        entries: list[JourneyTimelineEntry] = []

        for g in list(profile.preferences.get("structured_goals") or []):
            created_raw = g.get("createdAt")
            if isinstance(created_raw, str):
                try:
                    dt = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
                entries.append(
                    JourneyTimelineEntry(
                        entry_id=f"goal:{g.get('goalId')}",
                        kind="goal",
                        title=str(g.get("desiredOutcome") or "Style goal"),
                        detail=f"Goal ({g.get('status', 'planned')})",
                        occurred_at=dt,
                        lifecycle_state=str(g.get("status") or "planned"),
                        linked_id=str(g.get("goalId")),
                    )
                )

        if self._challenges is not None:
            for ch in self._challenges.list_for_user(user_id=user_id):
                if ch.accepted_at is not None:
                    entries.append(
                        JourneyTimelineEntry(
                            entry_id=f"challenge_accepted:{ch.id}",
                            kind="challenge_accepted",
                            title=ch.title,
                            detail="Challenge accepted",
                            occurred_at=ch.accepted_at,
                            lifecycle_state=ch.status,
                            linked_id=str(ch.id),
                        )
                    )
                if ch.completed_at is not None:
                    entries.append(
                        JourneyTimelineEntry(
                            entry_id=f"challenge_completed:{ch.id}",
                            kind="challenge_completed",
                            title=ch.title,
                            detail="Challenge completed",
                            occurred_at=ch.completed_at,
                            lifecycle_state=ch.status,
                            linked_id=str(ch.id),
                        )
                    )

        actions = self._actions.list_for_user(user_id=user_id, include_withdrawn=True)
        action_by_id = {a.id: a for a in actions}
        for act in actions:
            kind = (
                "action_withdrawn"
                if act.lifecycle_state == "withdrawn"
                else "action_corrected"
                if act.lifecycle_state == "corrected"
                else "action_reported"
            )
            ts = act.withdrawn_at or act.corrected_at or act.recorded_at
            if act.date_precision == "exact" and act.occurred_on is not None:
                date_label = f"occurred {act.occurred_on.isoformat()}"
            elif act.date_precision == "approximate":
                date_label = (
                    f"approx. {act.approximate_period}"
                    if act.approximate_period
                    else "approximate date"
                )
            else:
                date_label = "occurrence date unknown"
            entries.append(
                JourneyTimelineEntry(
                    entry_id=f"action:{act.id}:{act.version}",
                    kind=kind,
                    title=act.title,
                    detail=f"Customer-reported action ({act.action_type.replace('_', ' ')}; {date_label})",
                    occurred_at=ts,
                    lifecycle_state=act.lifecycle_state,
                    linked_id=str(act.id),
                )
            )

        for out in self._outcomes.list_for_user(user_id=user_id):
            parent = action_by_id.get(out.action_id)
            kind = (
                "outcome_withdrawn"
                if out.lifecycle_state == "withdrawn"
                else "outcome_corrected"
                if out.lifecycle_state == "corrected"
                else "outcome_reported"
            )
            ts = out.withdrawn_at or out.corrected_at or out.recorded_at
            entries.append(
                JourneyTimelineEntry(
                    entry_id=f"outcome:{out.id}:{out.version}",
                    kind=kind,
                    title=parent.title if parent is not None else "Reported action",
                    detail=f"Outcome: {out.outcome.replace('_', ' ')}",
                    occurred_at=ts,
                    lifecycle_state=out.lifecycle_state,
                    linked_id=str(out.id),
                )
            )

        if self._routines is not None and self._check_ins is not None:
            routines_by_id = {
                r.id: r for r in self._routines.list_for_user(user_id=user_id, include_archived=True)
            }
            for ci in self._check_ins.list_for_user(user_id=user_id):
                if ci.status != "completed" or ci.completed_at is None:
                    continue
                routine = routines_by_id.get(ci.routine_id)
                entries.append(
                    JourneyTimelineEntry(
                        entry_id=f"checkin:{ci.id}",
                        kind="routine_checkin",
                        title=routine.title if routine is not None else "Style routine",
                        detail=f"Routine check-in ({ci.scheduled_date.isoformat()})",
                        occurred_at=ci.completed_at,
                        lifecycle_state="completed",
                        linked_id=str(ci.routine_id),
                    )
                )

        entries.sort(key=lambda e: (e.occurred_at, e.entry_id), reverse=True)
        total = len(entries)
        bounded_limit = max(1, min(limit, 100))
        bounded_offset = max(0, offset)
        return StyleJourneyPage(
            entries=entries[bounded_offset : bounded_offset + bounded_limit],
            total=total,
            limit=bounded_limit,
            offset=bounded_offset,
        )
