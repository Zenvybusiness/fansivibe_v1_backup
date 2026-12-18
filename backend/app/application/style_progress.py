"""Application services for H05.5-A/B Style Progress (goals & preparation tasks).

Reuses `UserStateRepository` (`preferences["structured_goals"]`) as the single
authoritative goal store and `StylePreparationTaskRepository` (`style_preparation_tasks`)
for preparation tasks.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.api.errors import conflict, not_found, validation
from app.domain.ports.repositories import (
    StylePreparationTaskRecord,
    StylePreparationTaskRepository,
    UserStateRepository,
)
from app.domain.structured_goals import MAX_GOALS, apply_goal_edit
from app.domain.style_progress import (
    GOAL_STATUSES,
    PreparationProgressSummary,
    TASK_LIFECYCLE_STATES,
    TASK_SOURCES,
    compute_preparation_progress,
    find_goal_by_id,
    sort_goals_by_priority,
    validate_goal_transition,
)


@dataclass(frozen=True)
class StyleProgressGoalItem:
    goal: dict[str, Any]
    preparation_progress: PreparationProgressSummary
    tasks: tuple[StylePreparationTaskRecord, ...]


@dataclass(frozen=True)
class StyleProgressSnapshot:
    profile_version: int
    goals: tuple[StyleProgressGoalItem, ...]


def _group_tasks_by_goal(
    tasks: list[StylePreparationTaskRecord],
) -> dict[str, list[StylePreparationTaskRecord]]:
    grouped: dict[str, list[StylePreparationTaskRecord]] = {}
    for task in tasks:
        grouped.setdefault(str(task.goal_id), []).append(task)
    return grouped


class StyleProgressService:
    """Owner-scoped goal and preparation task application service."""

    def __init__(
        self,
        *,
        user_state: UserStateRepository,
        tasks: StylePreparationTaskRepository,
    ) -> None:
        self._user_state = user_state
        self._tasks = tasks

    def get_snapshot(
        self,
        *,
        user_id: UUID,
        include_archived_tasks: bool = False,
        include_inactive_goals: bool = True,
    ) -> StyleProgressSnapshot:
        profile = self._user_state.get_profile(user_id=user_id)
        if profile is None:
            raise not_found()
        raw_goals = list(profile.preferences.get("structured_goals") or [])
        if not include_inactive_goals:
            raw_goals = [
                g for g in raw_goals if g.get("status") not in ("completed", "cancelled")
            ]
        ordered_goals = sort_goals_by_priority(raw_goals)
        all_tasks = self._tasks.list_for_user(
            user_id=user_id,
            include_archived=include_archived_tasks,
        )
        by_goal = _group_tasks_by_goal(all_tasks)
        items: list[StyleProgressGoalItem] = []
        for goal in ordered_goals:
            goal_tasks = by_goal.get(str(goal.get("goalId")), [])
            items.append(
                StyleProgressGoalItem(
                    goal=goal,
                    preparation_progress=compute_preparation_progress(goal_tasks),
                    tasks=tuple(goal_tasks),
                )
            )
        return StyleProgressSnapshot(
            profile_version=profile.version,
            goals=tuple(items),
        )

    def create_goal(
        self,
        *,
        user_id: UUID,
        expected_version: int,
        fields: dict[str, Any],
        idempotency_key: Optional[str] = None,
    ) -> tuple[int, StyleProgressGoalItem]:
        profile = self._user_state.get_profile(user_id=user_id)
        if profile is None:
            raise not_found()
        existing_goals = list(profile.preferences.get("structured_goals") or [])

        if idempotency_key:
            for existing in existing_goals:
                if existing.get("idempotencyKey") == idempotency_key:
                    expected_status = fields.get("status") or "planned"
                    comparable_keys = (
                        "category",
                        "targetSubject",
                        "desiredOutcome",
                        "desiredChanges",
                        "preserveCharacteristics",
                        "acceptableTradeoffs",
                        "priority",
                        "priorityRank",
                        "targetDate",
                        "successCriteria",
                        "linkedReferenceId",
                        "linkedReferenceDomain",
                        "linkedReferenceRevision",
                    )
                    if existing.get("status", "planned") != expected_status or any(
                        existing.get(k) != fields.get(k) for k in comparable_keys
                    ):
                        raise conflict("idempotency_key_conflict")
                    goal_tasks = self._tasks.list_for_user(
                        user_id=user_id, goal_id=UUID(str(existing["goalId"]))
                    )
                    return profile.version, StyleProgressGoalItem(
                        goal=existing,
                        preparation_progress=compute_preparation_progress(goal_tasks),
                        tasks=tuple(goal_tasks),
                    )

        if profile.version != expected_version:
            raise conflict("stale_profile")
        if len(existing_goals) >= MAX_GOALS:
            raise validation([{"field": "goal", "error": "at most 20 goals are allowed"}])

        status = fields.get("status") or "planned"
        if status not in GOAL_STATUSES:
            raise validation([{"field": "status", "error": "unsupported goal status"}])

        goal_fields = dict(fields)
        goal_fields["status"] = status
        new_goals = apply_goal_edit(existing_goals, {"action": "create", "fields": goal_fields})
        created_goal = dict(new_goals[-1])
        if idempotency_key:
            created_goal["idempotencyKey"] = idempotency_key
            new_goals[-1] = created_goal

        updated = self._user_state.update_profile(
            user_id=user_id,
            style_profile={},
            preferences={"structured_goals": new_goals},
            settings={},
            expected_version=expected_version,
        )
        if not updated:
            raise conflict("stale_profile")
        refreshed = self._user_state.get_profile(user_id=user_id)
        if refreshed is None:
            raise not_found()
        item = StyleProgressGoalItem(
            goal=created_goal,
            preparation_progress=compute_preparation_progress(()),
            tasks=(),
        )
        return refreshed.version, item

    def update_goal(
        self,
        *,
        user_id: UUID,
        goal_id: UUID,
        expected_version: int,
        fields: dict[str, Any],
    ) -> tuple[int, StyleProgressGoalItem]:
        profile = self._user_state.get_profile(user_id=user_id)
        if profile is None:
            raise not_found()
        existing_goals = list(profile.preferences.get("structured_goals") or [])
        target = find_goal_by_id(existing_goals, goal_id)
        if target is None:
            raise not_found()
        if profile.version != expected_version:
            raise conflict("stale_profile")

        next_status = fields.get("status")
        if next_status is not None:
            if next_status not in GOAL_STATUSES:
                raise validation([{"field": "status", "error": "unsupported goal status"}])
            validate_goal_transition(target.get("status", "planned"), next_status)

        # Preserve core StructuredGoal fields via apply_goal_edit, and apply
        # optional H05.5-B priorityRank / linkedReference metadata safely.
        core_keys = {
            "category",
            "targetSubject",
            "desiredOutcome",
            "desiredChanges",
            "preserveCharacteristics",
            "acceptableTradeoffs",
            "priority",
            "targetDate",
            "successCriteria",
            "status",
        }
        core_fields = {k: v for k, v in fields.items() if k in core_keys}
        if core_fields:
            new_goals = apply_goal_edit(
                existing_goals,
                {"action": "edit", "goalId": str(goal_id), "fields": core_fields},
            )
        else:
            new_goals = list(existing_goals)

        extra_keys = {
            "priorityRank",
            "linkedReferenceId",
            "linkedReferenceDomain",
            "linkedReferenceRevision",
        }
        extra_fields = {k: v for k, v in fields.items() if k in extra_keys}
        if extra_fields:
            for idx, g in enumerate(new_goals):
                if str(g.get("goalId")) == str(goal_id):
                    merged = {**g, **extra_fields}
                    if merged != g:
                        merged["updatedAt"] = datetime.now(timezone.utc).isoformat()
                        new_goals[idx] = merged
                    break

        updated = self._user_state.update_profile(
            user_id=user_id,
            style_profile={},
            preferences={"structured_goals": new_goals},
            settings={},
            expected_version=expected_version,
        )
        if not updated:
            raise conflict("stale_profile")
        refreshed = self._user_state.get_profile(user_id=user_id)
        if refreshed is None:
            raise not_found()
        final_goal = find_goal_by_id(
            refreshed.preferences.get("structured_goals") or [], goal_id
        )
        if final_goal is None:
            raise not_found()
        goal_tasks = self._tasks.list_for_user(user_id=user_id, goal_id=goal_id)
        return refreshed.version, StyleProgressGoalItem(
            goal=final_goal,
            preparation_progress=compute_preparation_progress(goal_tasks),
            tasks=tuple(goal_tasks),
        )

    def create_task(
        self,
        *,
        user_id: UUID,
        goal_id: UUID,
        title: str,
        description: Optional[str] = None,
        source: str = "user",
        linked_resource_id: Optional[str] = None,
        linked_resource_type: Optional[str] = None,
        linked_resource_revision: Optional[str] = None,
        sort_order: Optional[int] = None,
        idempotency_key: Optional[str] = None,
    ) -> tuple[StylePreparationTaskRecord, PreparationProgressSummary]:
        if source not in TASK_SOURCES:
            raise validation([{"field": "source", "error": "unsupported task source"}])
        if source == "qualified_template":
            raise validation([
                {
                    "field": "source",
                    "error": "qualified_template requires an authorized template contract",
                }
            ])
        trimmed_title = title.strip()
        if not trimmed_title:
            raise validation([{"field": "title", "error": "title cannot be empty"}])
        normalized_desc = (
            description.strip()
            if isinstance(description, str) and description.strip()
            else None
        )

        # Serialize task creation with concurrent goal removal/cancellation on
        # the owner's UserState row before reading structured_goals.
        lock_profile = getattr(self._user_state, "get_profile_for_update", None)
        profile = (
            lock_profile(user_id=user_id)
            if callable(lock_profile)
            else self._user_state.get_profile(user_id=user_id)
        )
        if profile is None:
            raise not_found()
        goal = find_goal_by_id(profile.preferences.get("structured_goals") or [], goal_id)
        if goal is None:
            raise not_found()
        if goal.get("status") == "cancelled":
            raise validation([{"field": "goalId", "error": "cannot add tasks to a cancelled goal"}])

        def _matches_idempotent_task(existing: StylePreparationTaskRecord) -> bool:
            if (
                existing.goal_id != goal_id
                or existing.title != trimmed_title
                or existing.description != normalized_desc
                or existing.source != source
                or existing.linked_resource_id != linked_resource_id
                or existing.linked_resource_type != linked_resource_type
                or existing.linked_resource_revision != linked_resource_revision
            ):
                return False
            if sort_order is not None and existing.sort_order != sort_order:
                return False
            return True

        if idempotency_key:
            existing = self._tasks.get_by_idempotency_key(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if existing is not None:
                if not _matches_idempotent_task(existing):
                    raise conflict("idempotency_key_conflict")
                goal_tasks = self._tasks.list_for_user(user_id=user_id, goal_id=goal_id)
                return existing, compute_preparation_progress(goal_tasks)

        existing_tasks = self._tasks.list_for_user(
            user_id=user_id, goal_id=goal_id, include_archived=True
        )
        effective_order = (
            sort_order
            if sort_order is not None
            else (max((t.sort_order for t in existing_tasks), default=-1) + 1)
        )
        try:
            created = self._tasks.create(
                user_id=user_id,
                goal_id=goal_id,
                title=trimmed_title,
                description=normalized_desc,
                source=source,
                linked_resource_id=linked_resource_id,
                linked_resource_type=linked_resource_type,
                linked_resource_revision=linked_resource_revision,
                sort_order=effective_order,
                idempotency_key=idempotency_key,
            )
        except IntegrityError:
            if idempotency_key:
                existing = self._tasks.get_by_idempotency_key(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    if not _matches_idempotent_task(existing):
                        raise conflict("idempotency_key_conflict")
                    goal_tasks = self._tasks.list_for_user(user_id=user_id, goal_id=goal_id)
                    return existing, compute_preparation_progress(goal_tasks)
            raise
        goal_tasks = self._tasks.list_for_user(user_id=user_id, goal_id=goal_id)
        return created, compute_preparation_progress(goal_tasks)

    def update_task(
        self,
        *,
        user_id: UUID,
        task_id: UUID,
        expected_version: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        description_set: bool = False,
        lifecycle_state: Optional[str] = None,
        is_completed: Optional[bool] = None,
        sort_order: Optional[int] = None,
    ) -> tuple[StylePreparationTaskRecord, PreparationProgressSummary]:
        existing = self._tasks.get_for_user(user_id=user_id, task_id=task_id)
        if existing is None:
            raise not_found()
        if existing.version != expected_version:
            raise conflict("stale_task")

        if lifecycle_state is not None and lifecycle_state not in TASK_LIFECYCLE_STATES:
            raise validation([{"field": "lifecycleState", "error": "unsupported lifecycleState"}])

        next_title: Optional[str] = None
        if title is not None:
            trimmed = title.strip()
            if not trimmed:
                raise validation([{"field": "title", "error": "title cannot be empty"}])
            next_title = trimmed

        next_desc = description
        if description_set and isinstance(description, str):
            next_desc = description.strip() or None

        completed_at_set = False
        completed_at: Optional[datetime] = None
        if is_completed is not None and is_completed != existing.is_completed:
            completed_at_set = True
            completed_at = datetime.now(timezone.utc) if is_completed else None

        updated = self._tasks.update(
            user_id=user_id,
            task_id=task_id,
            expected_version=expected_version,
            title=next_title,
            description=next_desc,
            description_set=description_set,
            lifecycle_state=lifecycle_state,
            is_completed=is_completed,
            completed_at=completed_at,
            completed_at_set=completed_at_set,
            sort_order=sort_order,
        )
        if updated is None:
            raise conflict("stale_task")
        goal_tasks = self._tasks.list_for_user(user_id=user_id, goal_id=updated.goal_id)
        return updated, compute_preparation_progress(goal_tasks)
