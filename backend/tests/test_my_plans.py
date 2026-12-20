"""Pure tests for the independent My Plans JSONB contract."""

from __future__ import annotations

import pytest

from app.api.errors import ApiError
from app.domain.my_plans import apply_plan_edit


def test_create_edit_and_remove_plan() -> None:
    plans = apply_plan_edit(
        [],
        {"action": "create", "fields": {"title": "Wedding prep"}},
    )
    plan_id = plans[0]["planId"]
    assert plans[0]["status"] == "draft"

    plans = apply_plan_edit(
        plans,
        {
            "action": "edit",
            "planId": plan_id,
            "fields": {"status": "active", "priority": "high", "budget": 250.0},
        },
    )
    assert plans[0]["status"] == "active"
    assert plans[0]["priority"] == "high"

    plans = apply_plan_edit(plans, {"action": "remove", "planId": plan_id})
    assert plans == []


def test_invalid_status_transition_is_rejected() -> None:
    plans = apply_plan_edit(
        [], {"action": "create", "fields": {"title": "Plan"}}
    )
    with pytest.raises(ApiError):
        apply_plan_edit(
            plans,
            {
                "action": "edit",
                "planId": plans[0]["planId"],
                "fields": {"status": "reviewed"},
            },
        )


def test_steps_require_titles_and_boolean_completion() -> None:
    with pytest.raises(ApiError):
        apply_plan_edit(
            [],
            {
                "action": "create",
                "fields": {
                    "title": "Plan",
                    "steps": [{"title": "Step", "isCompleted": "yes"}],
                },
            },
        )
    plans = apply_plan_edit(
        [],
        {
            "action": "create",
            "fields": {
                "title": "Plan",
                "steps": [{"title": "Step", "isCompleted": False}],
            },
        },
    )
    assert plans[0]["steps"][0]["isCompleted"] is False


def test_passed_target_date_does_not_execute_the_plan() -> None:
    plans = apply_plan_edit(
        [],
        {
            "action": "create",
            "fields": {"title": "Plan", "targetDate": "2020-01-01"},
        },
    )
    assert plans[0]["status"] == "draft"


def _execution(**overrides: object) -> dict:
    execution = {
        "executionId": "exec-1",
        "executedOn": "2026-02-01",
        "components": ["navy blazer", "white shirt"],
        "modifications": ["rolled sleeves"],
        "isPartial": False,
    }
    execution.update(overrides)
    return execution


def test_executions_accept_partial_repeat_and_all_eight_dimensions() -> None:
    outcome = {
        "overall": "mixed",
        "appearanceSatisfaction": 4,
        "confidence": 5,
        "comfort": 3,
        "maintenanceEffort": 4,
        "practicalDifficulty": 2,
        "contextSuitability": 4,
        "costExperience": 3,
        "futureIntention": 5,
        "note": "Good fit, warm for the venue.",
        "recordedAt": "2026-02-01T10:00:00+00:00",
    }
    plans = apply_plan_edit(
        [],
        {
            "action": "create",
            "fields": {
                "title": "Wedding prep",
                "executions": [
                    _execution(),
                    _execution(
                        executionId="exec-2",
                        executedOn="2026-02-08",
                        isPartial=True,
                        repeatOf="exec-1",
                        outcome=outcome,
                    ),
                ],
            },
        },
    )
    executions = plans[0]["executions"]
    assert executions[1]["repeatOf"] == "exec-1"
    assert executions[1]["isPartial"] is True
    assert executions[1]["outcome"]["confidence"] == 5


def test_withdrawn_outcome_marker_is_preserved_not_dropped() -> None:
    plans = apply_plan_edit(
        [],
        {
            "action": "create",
            "fields": {
                "title": "Plan",
                "executions": [
                    _execution(
                        outcome={
                            "overall": "positive",
                            "withdrawnAt": "2026-02-02T09:00:00+00:00",
                        }
                    )
                ],
            },
        },
    )
    assert plans[0]["executions"][0]["outcome"]["withdrawnAt"] is not None


@pytest.mark.parametrize(
    "execution",
    [
        _execution(executionId=""),
        _execution(executedOn="yesterday"),
        _execution(isPartial="yes"),
        _execution(repeatOf="exec-1"),
        _execution(components=[""]),
        _execution(outcome={"confidence": 6}),
        _execution(outcome={"confidence": True}),
        _execution(outcome={"overall": "amazing"}),
        _execution(outcome={"withdrawnAt": "not-a-date"}),
    ],
)
def test_invalid_execution_evidence_is_rejected(execution: dict) -> None:
    with pytest.raises(ApiError):
        apply_plan_edit(
            [],
            {
                "action": "create",
                "fields": {"title": "Plan", "executions": [execution]},
            },
        )


def test_duplicate_execution_ids_are_rejected() -> None:
    with pytest.raises(ApiError):
        apply_plan_edit(
            [],
            {
                "action": "create",
                "fields": {
                    "title": "Plan",
                    "executions": [_execution(), _execution()],
                },
            },
        )

