"""Focused tests for E6A structured lifestyle and everyday requirements."""

from __future__ import annotations

from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.api.errors import ApiError
from app.application.users import UpdatePreferences
from app.domain.lifestyle import (
    CHOICES,
    FIELDS,
    MAX_NOTE_LENGTH,
    STORAGE_KEY,
    catalog,
    merge_lifestyle,
)

A = uuid4()
B = uuid4()


class FakeUserState:
    def __init__(self) -> None:
        self._rows: dict = {}
        self.calls: list = []

    def seed(
        self,
        user_id,
        *,
        style_profile: dict | None = None,
        preferences: dict | None = None,
    ) -> None:
        self._rows[user_id] = {
            "display_name": "Alex",
            "style_profile": dict(style_profile or {}),
            "preferences": dict(preferences or {}),
            "settings": {},
            "version": 1,
        }

    def get_profile(self, *, user_id):
        from app.domain.ports.repositories import UserProfileRecord

        row = self._rows.get(user_id)
        if row is None:
            return None
        return UserProfileRecord(
            user_id=user_id,
            display_name=row["display_name"],
            style_profile=dict(row["style_profile"]),
            preferences=dict(row["preferences"]),
            settings=dict(row["settings"]),
            flags={},
            version=row["version"],
        )

    def update_profile(
        self,
        *,
        user_id,
        style_profile: dict | None = None,
        preferences: dict | None = None,
        settings: dict | None = None,
        **_: object,
    ) -> bool:
        row = self._rows.get(user_id)
        if row is None:
            return False
        changed = False
        for target, patch in (
            (row["style_profile"], style_profile or {}),
            (row["preferences"], preferences or {}),
            (row["settings"], settings or {}),
        ):
            for key, value in patch.items():
                if value is None:
                    if key in target:
                        target.pop(key)
                        changed = True
                elif target.get(key) != value:
                    target[key] = value
                    changed = True
        self.calls.append(("update_profile", user_id, dict(preferences or {})))
        if changed:
            row["version"] += 1
        return True


def _use_case(state: FakeUserState) -> UpdatePreferences:
    return UpdatePreferences(user_state=state)


def test_catalog_covers_the_five_choice_fields_with_labels():
    options = catalog()
    assert set(options) == set(CHOICES)
    assert set(options["dailyRoutine"]) == set(CHOICES["dailyRoutine"])
    assert options["comfortRequirements"]["freedom_of_movement"] == "Freedom of movement"
    assert options["dressRequirements"]["protective_clothing_required"] == (
        "Protective clothing required"
    )
    assert "lifestyleNote" not in options


def test_merge_normalizes_dedupes_and_preserves_unrelated_values():
    merged = merge_lifestyle(
        {"dailyRoutine": "mixed", "futureKey": {"kept": True}},
        {
            "workEnvironment": [" Office ", "office", "REMOTE"],
            "regularActivities": ["Walking", "walking"],
            "lifestyleNote": "  Commutes by bike  ",
        },
    )
    assert merged == {
        "dailyRoutine": "mixed",
        "workEnvironment": ["office", "remote"],
        "regularActivities": ["walking"],
        "lifestyleNote": "Commutes by bike",
        "futureKey": {"kept": True},
    }


def test_null_and_empty_clear_only_the_named_fields():
    current = {
        "dailyRoutine": "mostly_standing",
        "workEnvironment": ["office"],
        "regularActivities": ["commuting"],
        "lifestyleNote": "Note",
    }
    cleared = merge_lifestyle(
        current,
        {
            "dailyRoutine": None,
            "workEnvironment": None,
            "lifestyleNote": "   ",
        },
    )
    assert "dailyRoutine" not in cleared
    assert "lifestyleNote" not in cleared
    assert cleared["workEnvironment"] == []
    assert cleared["regularActivities"] == ["commuting"]


def test_unknown_and_explicitly_cleared_collections_stay_distinct():
    absent = merge_lifestyle({}, {"regularActivities": ["travel"]})
    assert "comfortRequirements" not in absent
    cleared = merge_lifestyle(absent, {"comfortRequirements": []})
    assert cleared["comfortRequirements"] == []
    assert cleared["regularActivities"] == ["travel"]


@pytest.mark.parametrize(
    "patch",
    [
        {"dailyRoutine": "sometimes"},
        {"dailyRoutine": ["mixed"]},
        {"workEnvironment": "office"},
        {"workEnvironment": [1]},
        {"regularActivities": ["teleporting"]},
        {"unknownField": []},
        {"lifestyleNote": 42},
        {"lifestyleNote": "x" * (MAX_NOTE_LENGTH + 1)},
    ],
)
def test_invalid_patch_is_rejected_without_merging(patch):
    with pytest.raises(ApiError) as excinfo:
        merge_lifestyle({"dailyRoutine": "mixed"}, patch)
    assert excinfo.value.status_code == 422
    assert excinfo.value.code == "VALIDATION_ERROR"


def test_note_accepts_the_existing_five_hundred_code_point_limit():
    note = "é" * MAX_NOTE_LENGTH
    assert merge_lifestyle({}, {"lifestyleNote": note})["lifestyleNote"] == note


def test_use_case_requires_version_and_rejects_stale_updates():
    state = FakeUserState()
    state.seed(A)
    with pytest.raises(ApiError) as missing:
        _use_case(state)(user_id=A, lifestyle={"dailyRoutine": "mixed"})
    assert missing.value.status_code == 422
    with pytest.raises(ApiError) as stale:
        _use_case(state)(
            user_id=A,
            lifestyle={"dailyRoutine": "mixed"},
            expected_version=0,
        )
    assert stale.value.status_code == 409
    assert state.get_profile(user_id=A).preferences == {}


def test_sparse_update_changes_only_the_named_field():
    state = FakeUserState()
    state.seed(
        A,
        preferences={
            STORAGE_KEY: {
                "dailyRoutine": "mixed",
                "workEnvironment": ["office"],
            }
        },
    )
    record = _use_case(state)(
        user_id=A,
        lifestyle={"comfortRequirements": ["warmth"]},
        expected_version=1,
    )
    assert record.preferences[STORAGE_KEY] == {
        "dailyRoutine": "mixed",
        "workEnvironment": ["office"],
        "comfortRequirements": ["warmth"],
    }


def test_explicit_clear_is_persisted_and_other_fields_survive():
    state = FakeUserState()
    state.seed(
        A,
        preferences={
            STORAGE_KEY: {
                "dailyRoutine": "mixed",
                "workEnvironment": ["office"],
                "lifestyleNote": "Note",
            }
        },
    )
    record = _use_case(state)(
        user_id=A,
        lifestyle={"workEnvironment": [], "dailyRoutine": None, "lifestyleNote": None},
        expected_version=1,
    )
    assert record.preferences[STORAGE_KEY] == {"workEnvironment": []}


def test_identical_update_is_a_no_op_and_preserves_version():
    state = FakeUserState()
    state.seed(
        A,
        preferences={
            STORAGE_KEY: {
                "dailyRoutine": "mixed",
                "workEnvironment": ["office", "remote"],
            }
        },
    )
    before = state.get_profile(user_id=A)
    after = _use_case(state)(
        user_id=A,
        lifestyle={
            "dailyRoutine": "Mixed",
            "workEnvironment": ["REMOTE", "office", "remote"],
        },
        expected_version=1,
    )
    assert after.version == before.version
    assert after.preferences == before.preferences


def test_invalid_payload_writes_nothing():
    state = FakeUserState()
    state.seed(A, preferences={STORAGE_KEY: {"dailyRoutine": "mixed"}})
    with pytest.raises(ApiError):
        _use_case(state)(
            user_id=A,
            lifestyle={"workEnvironment": ["moon_base"]},
            expected_version=1,
        )
    assert state.calls == []
    assert state.get_profile(user_id=A).preferences == {
        STORAGE_KEY: {"dailyRoutine": "mixed"}
    }


def test_owner_isolation():
    state = FakeUserState()
    state.seed(A)
    state.seed(B, preferences={STORAGE_KEY: {"dailyRoutine": "mostly_seated"}})
    _use_case(state)(
        user_id=A,
        lifestyle={"dailyRoutine": "physically_active"},
        expected_version=1,
    )
    assert state.get_profile(user_id=B).preferences == {
        STORAGE_KEY: {"dailyRoutine": "mostly_seated"}
    }


def test_use_case_preserves_style_preferences_goals_and_appearance():
    style = {"face_shape": "oval", "_provenance_face_shape": {"source": "user"}}
    state = FakeUserState()
    state.seed(
        A,
        style_profile=style,
        preferences={
            "dislikes": "loud prints",
            "appearance_goals": "Refine silhouette",
            "max_budget": 5000.0,
            "structured_goals": [{"goal_id": "g1"}],
            "preferred_occasions": ["business"],
            "explicit_style_preferences": {"preferredColors": ["black"]},
        },
    )
    record = _use_case(state)(
        user_id=A,
        lifestyle={"dressRequirements": ["smart_casual"]},
        expected_version=1,
    )
    assert record.style_profile == style
    assert record.preferences["dislikes"] == "loud prints"
    assert record.preferences["appearance_goals"] == "Refine silhouette"
    assert record.preferences["max_budget"] == 5000.0
    assert record.preferences["structured_goals"] == [{"goal_id": "g1"}]
    assert record.preferences["preferred_occasions"] == ["business"]
    assert record.preferences["explicit_style_preferences"] == {
        "preferredColors": ["black"]
    }
    assert record.preferences[STORAGE_KEY] == {
        "dressRequirements": ["smart_casual"]
    }


def test_public_projection_exposes_lifestyle_and_options():
    from app.api.routers.users import _record_to_schema

    state = FakeUserState()
    state.seed(
        A,
        preferences={
            STORAGE_KEY: {
                "dailyRoutine": "mixed",
                "workEnvironment": ["office"],
                "lifestyleNote": "Note",
            }
        },
    )
    view = _record_to_schema(state.get_profile(user_id=A))
    assert view.preferences["lifestyle"] == {
        "dailyRoutine": "mixed",
        "workEnvironment": ["office"],
        "lifestyleNote": "Note",
    }
    assert set(view.lifestyleOptions) == set(CHOICES)
    assert view.lifestyleOptions["dailyRoutine"]["mixed"] == "Mixed"


def test_request_schema_is_sparse_and_rejects_unknown_or_wrong_shapes():
    from app.api.schemas.users import UpdatePreferencesRequest

    request = UpdatePreferencesRequest(
        lifestyle={"dailyRoutine": None, "workEnvironment": []}
    )
    assert request.lifestyle.model_dump(exclude_unset=True) == {
        "dailyRoutine": None,
        "workEnvironment": [],
    }
    with pytest.raises(ValidationError):
        UpdatePreferencesRequest(lifestyle={"dailyRoutine": ["mixed"]})
    with pytest.raises(ValidationError):
        UpdatePreferencesRequest(lifestyle={"unknownField": []})


def test_storage_key_and_fields_are_documented_constants():
    assert STORAGE_KEY == "lifestyle"
    assert FIELDS == (
        "dailyRoutine",
        "workEnvironment",
        "regularActivities",
        "comfortRequirements",
        "dressRequirements",
        "climateContext",
        "lifestyleNote",
        "culturalRequirements",
    )


def test_cultural_requirements_are_customer_defined_and_removable() -> None:
    merged = merge_lifestyle(
        {}, {"culturalRequirements": "  No leather at family gatherings  "}
    )
    assert merged["culturalRequirements"] == "No leather at family gatherings"
    assert "culturalRequirements" not in merge_lifestyle(
        merged, {"culturalRequirements": None}
    )
    with pytest.raises(ApiError):
        merge_lifestyle({}, {"culturalRequirements": 42})
    with pytest.raises(ApiError):
        merge_lifestyle({}, {"culturalRequirements": "x" * (MAX_NOTE_LENGTH + 1)})


def test_climate_context_is_validated_and_merged() -> None:
    merged = merge_lifestyle({}, {"climateContext": ["temperate", "cold"]})
    assert merged["climateContext"] == ["cold", "temperate"]
    with pytest.raises(ApiError):
        merge_lifestyle({}, {"climateContext": ["not-a-climate"]})
