from uuid import UUID

import pytest

from tests.test_current_hair_beard import profile_client  # noqa: F401


ROUTE = "/v1/users/me"


def _change(client, version, action, *, goal_id=None, fields=None):
    edit = {"action": action}
    if goal_id is not None:
        edit["goalId"] = goal_id
    if fields is not None:
        edit["fields"] = fields
    return client.patch(ROUTE, json={"expectedVersion": version, "structuredGoalEdit": edit})


def _create(client, version, outcome="Find an everyday hairstyle", **kwargs):
    return _change(client, version, "create", fields={
        "category": "hair", "desiredOutcome": outcome, **kwargs,
    })


def test_structured_goal_collection_lifecycle(profile_client):
    client, identity, owner, other, owners = profile_client
    before = client.patch(ROUTE, json={"appearanceGoals": "Keep the legacy note"}).json()
    assert before["structuredGoals"] == []
    initial = _create(client, before["version"], "  Explore a new cut  ", targetSubject="hairType",
                      targetDate="2020-02-29", priority="high", successCriteria="Easy to style")
    assert initial.status_code == 200, initial.text
    profile = initial.json()
    goal = profile["structuredGoals"][0]
    goal_id = goal["goalId"]
    assert str(UUID(goal_id)) == goal_id
    assert goal["status"] == "planned" and goal["source"] == "user"
    assert goal["createdAt"] == goal["updatedAt"]
    assert goal["desiredOutcome"] == "Explore a new cut"
    assert goal["targetDate"] == "2020-02-29"

    second = _create(client, profile["version"], "Build an occasion outfit", category="occasion").json()
    assert len(second["structuredGoals"]) == 2
    assert second["structuredGoals"][0] == goal
    other_goal = second["structuredGoals"][1]
    assert other_goal["goalId"] != goal_id and other_goal["priority"] is None
    assert _create(client, profile["version"]).status_code == 409

    noop = _change(client, second["version"], "edit", goal_id=goal_id, fields={
        "desiredOutcome": " Explore a new cut ",
    }).json()
    assert noop == second
    progressed = _change(client, second["version"], "edit", goal_id=goal_id, fields={
        "status": "in_progress", "priority": None, "targetDate": None,
        "successCriteria": " ", "targetSubject": None,
    }).json()
    updated = progressed["structuredGoals"][0]
    assert updated["createdAt"] == goal["createdAt"] and updated["goalId"] == goal_id
    assert updated["updatedAt"] != goal["updatedAt"]
    assert all(updated[key] is None for key in ("priority", "targetDate", "successCriteria", "targetSubject"))
    assert updated["status"] == "in_progress"
    for status in ("paused", "completed", "planned"):
        progressed = _change(client, progressed["version"], "edit", goal_id=goal_id,
                             fields={"status": status}).json()
        assert progressed["structuredGoals"][0]["status"] == status
    assert progressed["structuredGoals"][1] == other_goal

    identity.user = other
    assert client.get(ROUTE).json()["structuredGoals"] == []
    assert _change(client, 1, "remove", goal_id=goal_id).status_code == 404
    identity.user = owner
    removed = _change(client, progressed["version"], "remove", goal_id=goal_id).json()
    assert removed["structuredGoals"] == [other_goal]
    assert removed["preferences"] == before["preferences"]
    assert removed["preferences"]["appearanceGoals"] == "Keep the legacy note"
    assert removed["styleProfile"] == before["styleProfile"]
    assert owners[owner].style_profile["facial_profile"]["raw_measurements_snapshot"]["private"]


@pytest.mark.parametrize("fields", [
    {"category": "unsupported"},
    {"targetSubject": "skinTone"},
    {"desiredOutcome": "  "},
    {"desiredOutcome": "👟" * 501},
    {"successCriteria": "👟" * 501},
    {"priority": "urgent"},
    {"targetDate": "2026-02-29"},
    {"targetDate": "2026-12-02T12:00:00"},
    {"status": "done"},
    {"createdAt": "2026-12-02"},
    {"updatedAt": "2026-12-02"},
    {"goalId": "08efe03b-cefd-486c-a42e-e7cc7191b1e4"},
    {"source": "ai"},
])
def test_invalid_structured_goals_are_rejected(profile_client, fields):
    client, _, _, _, _ = profile_client
    result = _change(client, 1, "create", fields={
        "category": "hair", "desiredOutcome": "Try a new cut", **fields,
    })
    assert result.status_code == 422, result.text
    assert client.get(ROUTE).json()["version"] == 1


def test_structured_goals_are_bounded_and_reject_creation_replay(profile_client):
    client, _, _, _, _ = profile_client
    first = _create(client, 1, " 👟" + "👟" * 499 + " ")
    assert first.status_code == 200, first.text
    assert len(first.json()["structuredGoals"][0]["desiredOutcome"]) == 500
    assert _create(client, 1).status_code == 409
    for index in range(2, 21):
        result = _create(client, index, f"Goal {index}")
        assert result.status_code == 200, result.text
    assert _create(client, 21).status_code == 422
    profile = client.get(ROUTE).json()
    assert len({goal["goalId"] for goal in profile["structuredGoals"]}) == 20
    assert profile["version"] == 21


def test_goal_collection_cannot_be_replaced_or_spoofed_at_top_level(profile_client):
    client, _, _, _, _ = profile_client
    assert client.patch(ROUTE, json={"expectedVersion": 1, "structuredGoals": []}).status_code == 422
    edit = {"action": "create", "fields": {"category": "hair", "desiredOutcome": "Try a new cut"}}
    payload = {"expectedVersion": 1, "structuredGoalEdit": edit, "createdAt": "2026-01-01"}
    assert client.patch(ROUTE, json=payload).status_code == 422
    assert client.get(ROUTE).json()["version"] == 1


def test_g4_optional_goal_fields_validate_and_clear(profile_client):
    client, _, _, _, _ = profile_client
    original = _create(client, 1).json()
    goal_id = original["structuredGoals"][0]["goalId"]
    values = {
        "desiredChanges": "  Change the shape  ",
        "preserveCharacteristics": "Keep the length",
        "acceptableTradeoffs": "Longer prep",
    }
    saved = _change(client, original["version"], "edit", goal_id=goal_id, fields=values).json()
    assert {key: saved["structuredGoals"][0][key] for key in values} == {
        key: value.strip() for key, value in values.items()
    }
    version = saved["version"]
    assert _change(client, version, "edit", goal_id=goal_id, fields=values).json() == saved
    for key in values:
        assert _change(client, version, "edit", goal_id=goal_id, fields={
            key: "x" * 501,
        }).status_code == 422
    cleared = _change(client, version, "edit", goal_id=goal_id, fields={
        "desiredChanges": "", "acceptableTradeoffs": None,
    }).json()
    assert cleared["structuredGoals"][0]["desiredChanges"] is None
    assert cleared["structuredGoals"][0]["acceptableTradeoffs"] is None
    assert cleared["structuredGoals"][0]["preserveCharacteristics"] == "Keep the length"
    assert cleared["version"] == version + 1

def test_approved_i04_goal_categories_are_supported() -> None:
    from app.domain.structured_goals import SUBJECTS, apply_goal_edit

    approved = [
        "personal_style",
        "professional_appearance",
        "hair_transformation",
        "grooming",
        "wardrobe_development",
        "clothing_confidence",
        "colour_exploration",
        "occasion_preparation",
    ]
    for category in approved:
        assert category in SUBJECTS
        goals = apply_goal_edit([], {
            "action": "create",
            "fields": {
                "category": category,
                "desiredOutcome": "Approved outcome",
                "status": "planned",
            },
        })
        assert goals[-1]["category"] == category
