"""Focused tests for E5A explicit style preferences."""

from __future__ import annotations

from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.api.errors import ApiError
from app.application.garment_extraction import _CANONICAL_COLORS, _CANONICAL_MATERIALS
from app.application.users import UpdatePreferences
from app.api.schemas.users import RecommendationExclusionsPatch, StylePreferencePatch
from app.domain.ports.repositories import UserProfileRecord
from app.domain.style_preferences import (
    FIELDS,
    STORAGE_KEY,
    catalog,
    merge_preferences,
)

from tests.test_structured_goals import ROUTE, profile_client  # noqa: F401

A = uuid4()
B = uuid4()


class FakeUserState:
    def __init__(self) -> None:
        self._rows: dict[UUID, dict] = {}
        self.calls: list = []

    def seed(
        self,
        user_id: UUID,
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

    def get_profile(self, *, user_id: UUID) -> UserProfileRecord | None:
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
        user_id: UUID,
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


def test_catalog_reuses_existing_color_and_material_taxonomies():
    options = catalog()
    assert set(options["preferredColors"]) == _CANONICAL_COLORS
    assert set(options["dislikedColors"]) == _CANONICAL_COLORS
    assert set(options["excludedColors"]) == _CANONICAL_COLORS
    assert set(options["preferredMaterials"]) == _CANONICAL_MATERIALS
    assert set(options["excludedMaterials"]) == _CANONICAL_MATERIALS
    assert "minimalist" in options["preferredAesthetics"]
    assert "quiet-luxury" in options["dislikedAesthetics"]
    assert set(options) == set(FIELDS)


def test_merge_normalizes_and_preserves_unrelated_fields():
    merged = merge_preferences(
        {"preferredColors": ["black"], "futureKey": ["kept"]},
        {
            "preferredColors": [" Navy ", "navy", "BLACK"],
            "excludedColors": ["Olive"],
            "excludedMaterials": ["Suede"],
        },
    )
    assert merged == {
        "preferredColors": ["black", "navy"],
        "excludedColors": ["olive"],
        "excludedMaterials": ["suede"],
        "futureKey": ["kept"],
    }


def test_excluded_colors_are_a_distinct_supported_hard_preference():
    patch = StylePreferencePatch(excludedColors=["olive"])
    merged = merge_preferences({"dislikedColors": ["red"]}, patch.model_dump(exclude_unset=True))
    assert merged["dislikedColors"] == ["red"]
    assert merged["excludedColors"] == ["olive"]


def test_item_exclusions_require_owned_wardrobe_and_existing_catalog_ids():
    item_id = UUID("00000000-0000-0000-0000-000000000001")
    wire = RecommendationExclusionsPatch.model_validate_json(
        '{"wardrobeItemIds":["00000000-0000-0000-0000-000000000001"]}'
    )
    assert wire.wardrobeItemIds == [item_id]

    class WardrobeIds:
        def get_by_ids(self, *, user_id, item_ids):
            return [object() for item in item_ids if item == item_id]

    class CatalogIds:
        def get_existing_product_ids(self, values):
            return values

    state = FakeUserState()
    state.seed(A)
    case = UpdatePreferences(
        user_state=state, wardrobe_items=WardrobeIds(), catalog_items=CatalogIds(),
    )
    updated = case(
        user_id=A,
        expected_version=1,
        recommendation_exclusions={"wardrobeItemIds": wire.wardrobeItemIds, "catalogItemIds": [item_id]},
    )
    assert updated.preferences["recommendation_exclusions"] == {
        "wardrobe_item_ids": [str(item_id)], "catalog_item_ids": [str(item_id)],
    }
    with pytest.raises(ApiError):
        case(
            user_id=A,
            expected_version=updated.version,
            recommendation_exclusions={"wardrobeItemIds": [UUID("00000000-0000-0000-0000-000000000002")]},
        )


def test_empty_and_null_clear_only_the_named_collection():
    current = {
        "preferredColors": ["black"],
        "dislikedColors": ["beige"],
        "preferredAesthetics": ["classic"],
    }
    assert merge_preferences(current, {"preferredColors": []})["preferredColors"] == []
    cleared = merge_preferences(current, {"preferredColors": None})
    assert cleared["preferredColors"] == []
    assert cleared["dislikedColors"] == ["beige"]
    assert cleared["preferredAesthetics"] == ["classic"]


@pytest.mark.parametrize(
    "patch",
    [
        {"preferredColors": "black"},
        {"preferredColors": [1]},
        {"preferredColors": ["neon"]},
        {"unknownField": []},
        {"preferredColors": [""]},
    ],
)
def test_invalid_patch_is_rejected_without_merging(patch):
    with pytest.raises(ApiError) as excinfo:
        merge_preferences({}, patch)
    assert excinfo.value.status_code == 422
    assert excinfo.value.code == "VALIDATION_ERROR"


def test_contradiction_is_rejected_against_the_merged_state():
    current = {"preferredColors": ["black"]}
    with pytest.raises(ApiError) as excinfo:
        merge_preferences(current, {"dislikedColors": ["black"]})
    assert excinfo.value.status_code == 422
    assert "conflicting" in str(excinfo.value.details)


def test_value_can_move_between_groups_in_one_update():
    current = {"preferredMaterials": ["suede"]}
    merged = merge_preferences(
        current,
        {"preferredMaterials": [], "excludedMaterials": ["suede"]},
    )
    assert merged == {"preferredMaterials": [], "excludedMaterials": ["suede"]}


def test_use_case_requires_version_and_rejects_stale_updates():
    state = FakeUserState()
    state.seed(A)
    with pytest.raises(ApiError) as missing:
        _use_case(state)(user_id=A, style_preferences={"preferredColors": ["black"]})
    assert missing.value.status_code == 422
    with pytest.raises(ApiError) as stale:
        _use_case(state)(
            user_id=A,
            style_preferences={"preferredColors": ["black"]},
            expected_version=0,
        )
    assert stale.value.status_code == 409
    assert state.get_profile(user_id=A).preferences == {}


def test_use_case_preserves_style_goals_and_existing_preferences():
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
        },
    )
    record = _use_case(state)(
        user_id=A,
        style_preferences={"preferredAesthetics": ["minimalist"]},
        expected_version=1,
    )
    assert record.style_profile == style
    assert record.preferences["dislikes"] == "loud prints"
    assert record.preferences["appearance_goals"] == "Refine silhouette"
    assert record.preferences["max_budget"] == 5000.0
    assert record.preferences["structured_goals"] == [{"goal_id": "g1"}]
    assert record.preferences["preferred_occasions"] == ["business"]
    assert record.preferences[STORAGE_KEY] == {
        "preferredAesthetics": ["minimalist"],
    }


def test_identical_update_is_a_no_op_and_preserves_version():
    state = FakeUserState()
    state.seed(
        A,
        preferences={
            STORAGE_KEY: {
                "preferredColors": ["black"],
                "dislikedColors": ["beige"],
            }
        },
    )
    before = state.get_profile(user_id=A)
    after = _use_case(state)(
        user_id=A,
        style_preferences={"preferredColors": ["black"]},
        expected_version=1,
    )
    assert after.version == before.version
    assert after.preferences == before.preferences


def test_contradictory_update_writes_nothing():
    state = FakeUserState()
    state.seed(
        A,
        preferences={STORAGE_KEY: {"preferredColors": ["black"]}},
    )
    with pytest.raises(ApiError):
        _use_case(state)(
            user_id=A,
            style_preferences={"dislikedColors": ["black"]},
            expected_version=1,
        )
    assert state.calls == []
    assert state.get_profile(user_id=A).preferences == {
        STORAGE_KEY: {"preferredColors": ["black"]}
    }


def test_owner_isolation():
    state = FakeUserState()
    state.seed(A)
    state.seed(B, preferences={STORAGE_KEY: {"preferredColors": ["navy"]}})
    _use_case(state)(
        user_id=A,
        style_preferences={"preferredColors": ["black"]},
        expected_version=1,
    )
    assert state.get_profile(user_id=B).preferences == {
        STORAGE_KEY: {"preferredColors": ["navy"]}
    }


def test_public_projection_exposes_structured_preferences_and_options():
    from app.api.routers.users import _record_to_schema

    state = FakeUserState()
    state.seed(
        A,
        preferences={STORAGE_KEY: {"preferredColors": ["black"]}},
    )
    view = _record_to_schema(state.get_profile(user_id=A))
    assert view.preferences["stylePreferences"] == {"preferredColors": ["black"]}
    assert STORAGE_KEY not in view.preferences
    assert set(view.stylePreferenceOptions) == set(FIELDS)


def test_request_schema_is_sparse_and_rejects_unknown_or_wrong_shapes():
    from app.api.schemas.users import UpdatePreferencesRequest

    request = UpdatePreferencesRequest(
        stylePreferences={"preferredColors": None, "dislikedColors": []}
    )
    assert request.stylePreferences.model_dump(exclude_unset=True) == {
        "preferredColors": None,
        "dislikedColors": [],
    }
    with pytest.raises(ValidationError):
        UpdatePreferencesRequest(stylePreferences={"preferredColors": "black"})
    with pytest.raises(ValidationError):
        UpdatePreferencesRequest(stylePreferences={"unknownField": []})


def test_g4_owner_authored_preferences_are_sparse_and_versioned(profile_client):
    client, identity, owner, other, owners = profile_client
    baseline = client.get(ROUTE).json()
    groups = {
        "preferredPatterns": [" STRIPE ", "stripe"],
        "excludedGarmentCategories": ["FOOTWEAR"],
    }
    notes = {
        "appearanceBoundaries": " Keep natural color ",
        "practicalRestrictions": " Avoid dry cleaning ",
    }
    assert client.patch(ROUTE, json={"practicalConstraints": notes}).status_code == 422
    result = client.patch(ROUTE, json={
        "expectedVersion": baseline["version"],
        "stylePreferences": groups, "practicalConstraints": notes,
    })
    assert result.status_code == 200, result.text
    saved = result.json()
    version = saved["version"]
    assert version == baseline["version"] + 1
    assert saved["preferences"]["stylePreferences"] == {
        "preferredPatterns": ["stripe"], "excludedGarmentCategories": ["footwear"],
    }
    assert saved["preferences"]["appearanceBoundaries"] == "Keep natural color"
    assert saved["preferences"]["practicalRestrictions"] == "Avoid dry cleaning"
    assert owners[owner].preferences["appearance_boundaries"] == "Keep natural color"
    identity.user = other
    foreign = client.get(ROUTE).json()
    assert "appearanceBoundaries" not in foreign["preferences"]
    assert "stylePreferences" not in foreign["preferences"]
    identity.user = owner
    assert client.patch(ROUTE, json={
        "expectedVersion": baseline["version"], "practicalConstraints": notes,
    }).status_code == 409
    assert client.patch(ROUTE, json={
        "expectedVersion": version, "stylePreferences": groups, "practicalConstraints": notes,
    }).json() == saved
    for patch in (
        {"stylePreferences": {"dislikedPatterns": ["stripe"]}},
        {"stylePreferences": {"preferredGarmentCategories": ["footwear"]}},
        {"stylePreferences": {"preferredGarmentCategories": ["fake"]}},
        {"stylePreferences": {"preferredPatterns": ["polka dots"]}},
        {"practicalConstraints": {"appearanceBoundaries": "x" * 501}},
        {"practicalConstraints": {"practicalRestrictions": []}},
    ):
        assert client.patch(ROUTE, json={"expectedVersion": version, **patch}).status_code == 422
        assert client.get(ROUTE).json() == saved
    cleared = client.patch(ROUTE, json={
        "expectedVersion": version,
        "stylePreferences": {"preferredPatterns": None, "dislikedPatterns": ["stripe"]},
        "practicalConstraints": {"appearanceBoundaries": "  "},
    }).json()
    assert cleared["version"] == version + 1
    assert cleared["preferences"]["stylePreferences"] == {
        "preferredPatterns": [], "dislikedPatterns": ["stripe"],
        "excludedGarmentCategories": ["footwear"],
    }
    assert "appearanceBoundaries" not in cleared["preferences"]
    assert cleared["preferences"]["practicalRestrictions"] == "Avoid dry cleaning"
