"""Application service for H05.5-D Style Challenges."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from app.api.errors import conflict, not_found, validation
from app.domain.ports.repositories import (
    StyleChallengeRecord,
    StyleChallengeRepository,
    StyleRoutineRepository,
    UserStateRepository,
    WardrobeItemRepository,
)
from app.domain.style_challenges import (
    ALLOWED_CHALLENGE_TRANSITIONS,
    CHALLENGE_CATALOG_BY_KEY,
    MAX_ACTIVE_CHALLENGES_PER_USER,
    ChallengeDefinition,
    ChallengeEligibility,
    build_initial_activities_state,
    compute_challenge_progress,
    evaluate_challenge_catalog,
)
from app.domain.style_progress import find_goal_by_id


@dataclass(frozen=True)
class StyleChallengesOverview:
    eligible_suggestions: list[ChallengeEligibility]
    unavailable_suggestions: list[ChallengeEligibility]
    challenges: list[StyleChallengeRecord]


class StyleChallengeService:
    """Owner-scoped style challenge suggestion, acceptance, progress, and lifecycle."""

    def __init__(
        self,
        *,
        challenges: StyleChallengeRepository,
        user_state: UserStateRepository,
        wardrobe: Optional[WardrobeItemRepository] = None,
        routines: Optional[StyleRoutineRepository] = None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._challenges = challenges
        self._user_state = user_state
        self._wardrobe = wardrobe
        self._routines = routines
        self._clock = clock

    def _resource_counts(self, user_id: UUID) -> tuple[int, int]:
        wardrobe_count = 0
        if self._wardrobe is not None:
            if hasattr(self._wardrobe, "get_for_user"):
                _, wardrobe_count = self._wardrobe.get_for_user(
                    user_id=user_id, page=1, page_size=1
                )
            elif hasattr(self._wardrobe, "list_items"):
                wardrobe_count = len(self._wardrobe.list_items(user_id=user_id, limit=50))
        active_routine_count = 0
        if self._routines is not None:
            active_routine_count = sum(
                1
                for r in self._routines.list_for_user(user_id=user_id, include_archived=False)
                if r.lifecycle_state == "active"
            )
        return wardrobe_count, active_routine_count

    def list_challenges(self, *, user_id: UUID) -> StyleChallengesOverview:
        profile = self._user_state.get_profile(user_id=user_id)
        if profile is None:
            raise not_found()

        goals = list(profile.preferences.get("structured_goals") or [])
        active_goal_categories = [
            str(g.get("category") or "")
            for g in goals
            if g.get("status") not in ("completed", "cancelled")
        ]
        existing = self._challenges.list_for_user(user_id=user_id)
        latest_by_key: dict[str, str] = {}
        for item in existing:
            latest_by_key.setdefault(item.challenge_key, item.status)

        wardrobe_count, active_routine_count = self._resource_counts(user_id)
        evaluated = evaluate_challenge_catalog(
            wardrobe_count=wardrobe_count,
            active_routine_count=active_routine_count,
            active_goal_categories=active_goal_categories,
            existing_challenge_keys=latest_by_key,
        )
        eligible = [e for e in evaluated if e.eligible]
        unavailable = [
            e
            for e in evaluated
            if not e.eligible
            and e.ineligible_reason not in ("already_active_or_paused", "dismissed_or_withdrawn")
        ]
        return StyleChallengesOverview(
            eligible_suggestions=eligible,
            unavailable_suggestions=unavailable,
            challenges=existing,
        )

    def accept_or_dismiss(
        self,
        *,
        user_id: UUID,
        challenge_key: str,
        action: str,  # "accept" | "dismiss"
        explicitly_accepted: bool,
        goal_id: Optional[UUID] = None,
        linked_resource_id: Optional[str] = None,
        linked_resource_type: Optional[str] = None,
        linked_resource_revision: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> StyleChallengeRecord:
        if action not in ("accept", "dismiss"):
            raise validation([{"field": "action", "error": "must be accept or dismiss"}])
        definition: Optional[ChallengeDefinition] = CHALLENGE_CATALOG_BY_KEY.get(challenge_key)
        if definition is None:
            raise validation([{"field": "challengeKey", "error": "unknown challenge key"}])

        if action == "accept" and not explicitly_accepted:
            raise validation([{"field": "explicitlyAccepted", "error": "challenge acceptance must be explicit"}])

        profile = self._user_state.get_profile_for_update(user_id=user_id)
        if profile is None:
            raise not_found()

        if idempotency_key:
            replay = self._challenges.get_by_idempotency_key(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if replay is not None:
                expected_status = "active" if action == "accept" else "withdrawn"
                if (
                    replay.challenge_key != challenge_key
                    or replay.status != expected_status
                    or replay.goal_id != goal_id
                    or replay.linked_resource_id != linked_resource_id
                ):
                    raise conflict("idempotency_key_conflict")
                return replay

        if goal_id is not None:
            goals = list(profile.preferences.get("structured_goals") or [])
            if find_goal_by_id(goals, goal_id) is None:
                raise not_found()

        existing = self._challenges.list_for_user(user_id=user_id)
        active_count = sum(1 for c in existing if c.status in ("active", "paused"))
        if action == "accept":
            if active_count >= MAX_ACTIVE_CHALLENGES_PER_USER:
                raise validation([{"field": "challengeKey", "error": "maximum active challenges reached"}])
            if any(c.challenge_key == challenge_key and c.status in ("active", "paused") for c in existing):
                raise conflict("challenge_already_active")

            # Verify required resources through authoritative repositories.
            wardrobe_count, active_routine_count = self._resource_counts(user_id)
            if "wardrobe_item" in definition.required_resources and wardrobe_count <= 0:
                raise conflict("required_wardrobe_resource_unavailable")
            if "active_routine" in definition.required_resources and active_routine_count <= 0:
                raise conflict("required_routine_unavailable")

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
            elif linked_resource_type in ("active_routine", "routine"):
                if not linked_resource_id:
                    raise validation([{"field": "linkedResourceId", "error": "linkedResourceId is required for routine"}])
                if self._routines is None:
                    raise conflict("routine_verification_unavailable")
                try:
                    routine_uuid = UUID(linked_resource_id)
                except ValueError as exc:
                    raise validation([{"field": "linkedResourceId", "error": "must be a valid UUID"}]) from exc
                routine = self._routines.get_for_user(user_id=user_id, routine_id=routine_uuid)
                if routine is None or routine.lifecycle_state != "active":
                    raise not_found()

        now = self._clock()
        activities = build_initial_activities_state(definition)
        done, total = compute_challenge_progress(activities)
        return self._challenges.create(
            user_id=user_id,
            challenge_key=definition.challenge_key,
            challenge_revision=definition.revision,
            title=definition.title,
            domain=definition.domain,
            status="active" if action == "accept" else "withdrawn",
            explicitly_accepted=(action == "accept"),
            goal_id=goal_id,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            activities_state=activities,
            progress_completed=done,
            progress_total=total,
            accepted_at=now if action == "accept" else None,
            withdrawn_at=now if action == "dismiss" else None,
            idempotency_key=idempotency_key,
        )

    def update_challenge(
        self,
        *,
        user_id: UUID,
        challenge_id: UUID,
        expected_version: int,
        action: Optional[str] = None,  # pause | resume | complete | withdraw
        step_id: Optional[str] = None,
        step_completed: Optional[bool] = None,
        evidence_confirmed: Optional[bool] = None,
        customer_confirmation_note: Optional[str] = None,
    ) -> StyleChallengeRecord:
        existing = self._challenges.get_for_user(
            user_id=user_id, challenge_id=challenge_id, for_update=True
        )
        if existing is None:
            raise not_found()
        if existing.version != expected_version:
            raise conflict("stale_challenge")

        now = self._clock()
        activities = [dict(item) for item in existing.activities_state]
        next_status = existing.status
        paused_at = existing.paused_at
        completed_at = existing.completed_at
        withdrawn_at = existing.withdrawn_at

        if step_id is not None:
            if existing.status not in ("active",):
                raise conflict("challenge_not_active")
            found_step = False
            for item in activities:
                if item.get("stepId") == step_id:
                    found_step = True
                    want_done = bool(step_completed) if step_completed is not None else not bool(item.get("completed"))
                    if want_done and item.get("requiresConfirmation", True) and evidence_confirmed is False:
                        raise validation([{"field": "evidenceConfirmed", "error": "explicit confirmation required"}])
                    item["completed"] = want_done
                    item["completedAt"] = now.isoformat() if want_done else None
                    item["evidenceConfirmed"] = bool(want_done and (evidence_confirmed is not False))
                    break
            if not found_step:
                raise validation([{"field": "stepId", "error": "unknown challenge step"}])

        done, total = compute_challenge_progress(activities)

        if action is not None:
            action_to_status = {
                "pause": "paused",
                "resume": "active",
                "complete": "completed",
                "withdraw": "withdrawn",
            }
            if action not in action_to_status:
                raise validation([{"field": "action", "error": "unsupported challenge action"}])
            target_status = action_to_status[action]
            if target_status not in ALLOWED_CHALLENGE_TRANSITIONS.get(existing.status, frozenset()):
                raise validation([{"field": "action", "error": f"cannot transition challenge from {existing.status} to {target_status}"}])
            if target_status == "completed":
                if total > 0 and done < total:
                    raise conflict("challenge_criteria_incomplete")
                if evidence_confirmed is False:
                    raise validation([{"field": "evidenceConfirmed", "error": "explicit completion confirmation required"}])
                completed_at = now
            elif target_status == "paused":
                paused_at = now
            elif target_status == "withdrawn":
                withdrawn_at = now
            next_status = target_status

        cleaned_note = (
            customer_confirmation_note.strip()
            if isinstance(customer_confirmation_note, str) and customer_confirmation_note.strip()
            else None
        )
        if cleaned_note is not None and len(cleaned_note) > 300:
            raise validation([{"field": "customerConfirmationNote", "error": "max length is 300"}])

        updated = self._challenges.update(
            user_id=user_id,
            challenge_id=challenge_id,
            expected_version=expected_version,
            status=next_status,
            activities_state=activities,
            progress_completed=done,
            customer_confirmation_note=cleaned_note,
            paused_at=paused_at,
            completed_at=completed_at,
            withdrawn_at=withdrawn_at,
        )
        if updated is None:
            raise conflict("stale_challenge")
        return updated
