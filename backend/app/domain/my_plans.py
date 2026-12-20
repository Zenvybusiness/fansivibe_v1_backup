"""Independent personal styling plans stored in UserState preferences.

Plans are separate from goals, events and preparation tasks. They may link to
a look or goal, but they never duplicate those records.
"""

from datetime import date, datetime, timezone
from uuid import uuid4

from app.api.errors import not_found, validation

STORAGE_KEY = "my_plans"
MAX_PLANS = 50
STATUSES = (
    "draft",
    "active",
    "preparing",
    "ready",
    "executed",
    "reviewed",
    "paused",
    "cancelled",
)
VALID_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"draft", "active", "cancelled"}),
    "active": frozenset({"active", "preparing", "paused", "cancelled"}),
    "preparing": frozenset({"preparing", "ready", "paused", "cancelled"}),
    "ready": frozenset({"ready", "executed", "paused", "cancelled"}),
    "executed": frozenset({"executed", "reviewed", "cancelled"}),
    "reviewed": frozenset({"reviewed", "active"}),
    "paused": frozenset({"paused", "active", "cancelled"}),
    "cancelled": frozenset({"cancelled", "draft"}),
}
PRIORITIES = ("low", "medium", "high")
# D09: every executed experience can carry the eight approved dimensions.
OUTCOME_DIMENSIONS = (
    "appearanceSatisfaction",
    "confidence",
    "comfort",
    "maintenanceEffort",
    "practicalDifficulty",
    "contextSuitability",
    "costExperience",
    "futureIntention",
)
OVERALL_OUTCOMES = ("positive", "mixed", "negative", "prefer_not_to_answer")
MAX_EXECUTIONS = 50
EXECUTION_TEXT_LIMITS = {
    "occasion": 200,
    "note": 500,
    "correctionReason": 300,
}
TEXT_LIMITS = {
    "title": 200,
    "objective": 1000,
    "category": 100,
    "linkedLookId": 100,
    "goalId": 100,
    "targetDate": 10,
    "requirements": 1000,
    "currency": 3,
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _validate_string_list(
    value: object, field: str, errors: list[dict[str, str]]
) -> None:
    if value is None:
        return
    if not isinstance(value, list) or len(value) > 20 or any(
        not isinstance(entry, str) or not entry.strip() or len(entry.strip()) > 100
        for entry in value
    ):
        errors.append(
            {
                "field": f"myPlanEdit.fields.{field}",
                "error": "must be up to 20 nonempty strings of at most 100 characters",
            }
        )


def _validate_outcome(outcome: object, prefix: str, errors: list[dict[str, str]]) -> None:
    if outcome is None:
        return
    if not isinstance(outcome, dict):
        errors.append({"field": f"{prefix}.outcome", "error": "must be an object"})
        return
    overall = outcome.get("overall")
    if overall is not None and overall not in OVERALL_OUTCOMES:
        errors.append(
            {"field": f"{prefix}.overall", "error": "unsupported overall outcome"}
        )
    for dimension in OUTCOME_DIMENSIONS:
        value = outcome.get(dimension)
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
            errors.append(
                {
                    "field": f"{prefix}.{dimension}",
                    "error": "must be an integer between 1 and 5",
                }
            )
    for field, limit in EXECUTION_TEXT_LIMITS.items():
        if field == "occasion":
            continue
        value = outcome.get(field)
        if value is None:
            continue
        if not isinstance(value, str) or len(value.strip()) > limit:
            errors.append(
                {"field": f"{prefix}.{field}", "error": f"must be at most {limit} characters"}
            )
    for field in ("recordedAt", "correctedAt", "withdrawnAt"):
        value = outcome.get(field)
        if value is not None and not _timestamp(value):
            errors.append(
                {"field": f"{prefix}.{field}", "error": "must be an ISO timestamp"}
            )


def _validate_executions(value: object, errors: list[dict[str, str]]) -> None:
    if value is None:
        return
    if not isinstance(value, list):
        errors.append({"field": "myPlanEdit.fields.executions", "error": "must be a list"})
        return
    if len(value) > MAX_EXECUTIONS:
        errors.append(
            {
                "field": "myPlanEdit.fields.executions",
                "error": f"at most {MAX_EXECUTIONS} executions are allowed",
            }
        )
        return
    seen: set[str] = set()
    for index, execution in enumerate(value):
        prefix = f"myPlanEdit.fields.executions[{index}]"
        if not isinstance(execution, dict):
            errors.append({"field": prefix, "error": "must be an object"})
            continue
        execution_id = execution.get("executionId")
        if (
            not isinstance(execution_id, str)
            or not execution_id.strip()
            or len(execution_id.strip()) > 100
            or execution_id in seen
        ):
            errors.append(
                {
                    "field": f"{prefix}.executionId",
                    "error": "must be a unique nonempty identifier",
                }
            )
        else:
            seen.add(execution_id)
        executed_on = execution.get("executedOn")
        try:
            date.fromisoformat(str(executed_on))
        except (TypeError, ValueError):
            errors.append(
                {"field": f"{prefix}.executedOn", "error": "must be YYYY-MM-DD"}
            )
        if type(execution.get("isPartial", False)) is not bool:
            errors.append(
                {"field": f"{prefix}.isPartial", "error": "must be a boolean"}
            )
        repeat_of = execution.get("repeatOf")
        if repeat_of is not None and (
            not isinstance(repeat_of, str) or repeat_of not in seen - {execution_id}
        ):
            errors.append(
                {
                    "field": f"{prefix}.repeatOf",
                    "error": "must reference an earlier execution",
                }
            )
        occasion = execution.get("occasion")
        if occasion is not None and (
            not isinstance(occasion, str)
            or len(occasion.strip()) > EXECUTION_TEXT_LIMITS["occasion"]
        ):
            errors.append(
                {
                    "field": f"{prefix}.occasion",
                    "error": f"must be at most {EXECUTION_TEXT_LIMITS['occasion']} characters",
                }
            )
        _validate_string_list(execution.get("components"), f"executions[{index}].components", errors)
        _validate_string_list(execution.get("modifications"), f"executions[{index}].modifications", errors)
        _validate_outcome(execution.get("outcome"), f"{prefix}.outcome", errors)


def _validate(plan: dict) -> None:
    errors: list[dict[str, str]] = []
    title = plan.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append({"field": "myPlanEdit.fields.title", "error": "must be nonempty"})
    for field, limit in TEXT_LIMITS.items():
        value = plan.get(field)
        if value is None:
            continue
        if not isinstance(value, str):
            errors.append({"field": f"myPlanEdit.fields.{field}", "error": "must be a string"})
        elif len(value.strip()) > limit:
            errors.append(
                {"field": f"myPlanEdit.fields.{field}", "error": f"must be at most {limit} characters"}
            )
    if plan.get("priority") is not None and plan["priority"] not in PRIORITIES:
        errors.append({"field": "myPlanEdit.fields.priority", "error": "unsupported priority"})
    if plan.get("status") not in STATUSES:
        errors.append({"field": "myPlanEdit.fields.status", "error": "unsupported status"})
    target_date = plan.get("targetDate")
    if target_date is not None:
        try:
            date.fromisoformat(str(target_date))
        except (TypeError, ValueError):
            errors.append(
                {"field": "myPlanEdit.fields.targetDate", "error": "must be YYYY-MM-DD"}
            )
    budget = plan.get("budget")
    if budget is not None and (
        isinstance(budget, bool)
        or not isinstance(budget, (int, float))
        or budget < 0
        or budget > 1_000_000
    ):
        errors.append(
            {"field": "myPlanEdit.fields.budget", "error": "must be a number between 0 and 1000000"}
        )
    steps = plan.get("steps")
    if steps is not None:
        if not isinstance(steps, list) or any(
            not isinstance(step, dict)
            or not isinstance(step.get("title"), str)
            or not step["title"].strip()
            or type(step.get("isCompleted")) is not bool
            for step in steps
        ):
            errors.append(
                {
                    "field": "myPlanEdit.fields.steps",
                    "error": "each step needs a title and boolean isCompleted",
                }
            )
    _validate_executions(plan.get("executions"), errors)
    if errors:
        raise validation(errors)


def _validate_transition(current: str, next_status: str) -> None:
    if current not in VALID_TRANSITIONS or next_status not in VALID_TRANSITIONS[current]:
        raise validation(
            [
                {
                    "field": "myPlanEdit.fields.status",
                    "error": f"cannot transition from '{current}' to '{next_status}'",
                }
            ]
        )


def apply_plan_edit(plans: list[dict], edit: dict) -> list[dict]:
    action = edit.get("action")
    fields = edit.get("fields") or {}
    if action == "create":
        if len(plans) >= MAX_PLANS:
            raise validation(
                [{"field": "myPlanEdit", "error": f"at most {MAX_PLANS} plans are allowed"}]
            )
        now = _now()
        plan = {
            **fields,
            "planId": str(uuid4()),
            "status": fields.get("status", "draft"),
            "createdAt": now,
            "updatedAt": now,
        }
        _validate(plan)
        return [*plans, plan]

    target_id = edit.get("planId")
    for index, original in enumerate(plans):
        if original.get("planId") != target_id:
            continue
        if action == "remove":
            return [*plans[:index], *plans[index + 1 :]]
        if action != "edit":
            break
        updated = {**original, **fields}
        if "status" in fields:
            _validate_transition(original.get("status", "draft"), updated["status"])
        _validate(updated)
        if updated == original:
            return plans
        updated["updatedAt"] = _now()
        return [*plans[:index], updated, *plans[index + 1 :]]
    raise not_found()
