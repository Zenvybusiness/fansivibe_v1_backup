"""H05.5-A/B Style Progress domain rules: goal lifecycle & derived preparation progress.

Customer goals remain authoritatively stored in `UserState.preferences["structured_goals"]`.
Preparation tasks are persisted separately in `style_preparation_tasks` and linked by
`(user_id, goal_id)`.

Invariants:
- Preparation completion is strictly derived from qualifying `active` preparation tasks.
- Completing all preparation tasks NEVER automatically marks a goal `completed`, nor does it
  fabricate a real-world action or positive outcome.
- Suggested goals remain suggestions until explicitly accepted by the customer.
- Disabling or resetting behavioural learning never deletes explicit customer goals or tasks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Optional
from uuid import UUID

from app.api.errors import validation

GOAL_STATUSES = ("planned", "in_progress", "paused", "completed", "cancelled")
TASK_LIFECYCLE_STATES = ("active", "archived")
TASK_SOURCES = ("user", "qualified_template")

# Allowed explicit lifecycle transitions for Style Progress goals.
VALID_GOAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "planned": frozenset({"planned", "in_progress", "paused", "completed", "cancelled"}),
    "in_progress": frozenset({"planned", "in_progress", "paused", "completed", "cancelled"}),
    "paused": frozenset({"planned", "in_progress", "paused", "completed", "cancelled"}),
    "completed": frozenset({"completed", "in_progress", "planned"}),
    "cancelled": frozenset({"cancelled", "planned"}),
}

_PRIORITY_RANK_MAP = {"high": 0, "medium": 1, "low": 2}


@dataclass(frozen=True)
class PreparationProgressSummary:
    """Derived preparation progress for a single goal (never manually incremented)."""

    total_active_tasks: int
    completed_tasks: int
    ratio: float
    all_tasks_completed: bool


def validate_goal_transition(current_status: str, next_status: str) -> None:
    """Reject invalid goal lifecycle transitions with 422 VALIDATION_ERROR."""
    if current_status not in VALID_GOAL_TRANSITIONS:
        raise validation([{"field": "status", "error": f"unsupported current status '{current_status}'"}])
    if next_status not in VALID_GOAL_TRANSITIONS[current_status]:
        raise validation([
            {
                "field": "status",
                "error": f"cannot transition goal from '{current_status}' to '{next_status}'",
            }
        ])


def compute_preparation_progress(tasks: Iterable[Mapping[str, object] | object]) -> PreparationProgressSummary:
    """Compute preparation progress strictly from qualifying `active` tasks."""
    total_active = 0
    completed = 0
    for task in tasks:
        lifecycle = (
            task.get("lifecycle_state")
            if isinstance(task, Mapping)
            else getattr(task, "lifecycle_state", "active")
        )
        if lifecycle != "active":
            continue
        total_active += 1
        is_done = (
            bool(task.get("is_completed"))
            if isinstance(task, Mapping)
            else bool(getattr(task, "is_completed", False))
        )
        if is_done:
            completed += 1
    ratio = (completed / total_active) if total_active > 0 else 0.0
    return PreparationProgressSummary(
        total_active_tasks=total_active,
        completed_tasks=completed,
        ratio=round(ratio, 4),
        all_tasks_completed=(total_active > 0 and completed == total_active),
    )


def sort_goals_by_priority(goals: Iterable[dict]) -> list[dict]:
    """Order goals deterministically by priorityRank (if set), priority tier, and recency."""
    def _key(g: dict) -> tuple[int, int, int, str]:
        status = g.get("status", "planned")
        # Active/planned/paused goals before completed/cancelled.
        status_bucket = 0 if status in ("in_progress", "planned", "paused") else 1
        rank = g.get("priorityRank")
        has_explicit_rank = 0 if isinstance(rank, int) else 1
        explicit_rank = rank if isinstance(rank, int) else 9999
        tier = _PRIORITY_RANK_MAP.get(g.get("priority") or "", 3)
        created = str(g.get("createdAt") or "")
        return (status_bucket, has_explicit_rank, explicit_rank if has_explicit_rank == 0 else tier, created)

    return sorted(goals, key=_key)


def find_goal_by_id(goals: Iterable[dict], goal_id: UUID | str) -> Optional[dict]:
    target = str(goal_id)
    for goal in goals:
        if str(goal.get("goalId")) == target:
            return goal
    return None
