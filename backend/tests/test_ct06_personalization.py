"""Focused CT06 / FA-G09 personalization tests."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from app.application.outfits import (
    MISSING_REQUIRED_CATEGORY,
    PROFILE_CONTEXT_UNAVAILABLE,
    GenerateOutfit,
)


class _WardrobeRepo:
    def __init__(self, by_user):
        self._by_user = by_user

    def get_for_user(self, *, user_id, page=1, page_size=100):
        items = self._by_user.get(user_id, [])
        start = (page - 1) * page_size
        return list(items[start : start + page_size]), len(items)


class _UserStateRepo:
    def __init__(self, profiles=None, raise_error: bool = False):
        self._profiles = profiles or {}
        self._raise_error = raise_error

    def get_profile(self, *, user_id):
        if self._raise_error:
            raise RuntimeError("profile service unavailable")
        return self._profiles.get(user_id)


def _item(category: str, color: str = "black", material: str = "cotton", favorite: bool = False):
    return SimpleNamespace(
        id=uuid4(),
        name=f"{color} {material} {category}",
        category=category,
        color=color,
        material=material,
        is_favorite=favorite,
        fit="regular",
        fit_confidence=None,
    )


def test_ct06_new_user_with_minimal_profile():
    user_id = uuid4()
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo({user_id: [_item("tops"), _item("bottoms")]}),
        user_state=_UserStateRepo({user_id: SimpleNamespace(preferences={})}),
    )
    rec, reason = use_case.derive_with_reason(
        user_id=user_id, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert reason is None
    assert rec is not None
    assert len(rec.components) == 2


def test_ct06_established_user_explicit_exclusions_enforced():
    user_id = uuid4()
    red_top = _item("tops", color="red", material="cotton", favorite=True)
    green_top = _item("tops", color="green", material="cotton")
    black_top = _item("tops", color="black", material="cotton")
    leather_bottom = _item("bottoms", color="black", material="leather")
    cotton_bottom = _item("bottoms", color="navy", material="cotton")
    prefs = {
        "explicit_style_preferences": {
            "dislikedColors": ["red"],
            "excludedColors": ["green"],
            "excludedMaterials": ["leather"],
            "excludedGarmentCategories": ["outerwear"],
        }
    }
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo(
            {user_id: [red_top, green_top, black_top, leather_bottom, cotton_bottom, _item("outerwear")]}
        ),
        user_state=_UserStateRepo({user_id: SimpleNamespace(preferences=prefs)}),
    )
    rec, reason = use_case.derive_with_reason(
        user_id=user_id, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert reason is None
    assert rec is not None
    ids = {c.id for c in rec.components}
    # FC-02 / DEC-068: ordinary dislike is soft (not hard-excluded); explicit excludedColors is hard.
    assert str(green_top.id) not in ids
    assert str(leather_bottom.id) not in ids
    assert str(cotton_bottom.id) in ids
    assert all(c.category != "outerwear" for c in rec.components)


def test_ct06_missing_context_falls_back_deterministically():
    # IMP-05 M4.04: when get_profile() raises, mandatory exclusions are
    # unavailable and derivation MUST fail closed instead of bypassing them.
    user_id = uuid4()
    repo = _UserStateRepo(raise_error=True)
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo({user_id: [_item("tops"), _item("bottoms")]}),
        user_state=repo,
    )
    rec, reason = use_case.derive_with_reason(
        user_id=user_id, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert rec is None
    assert reason == PROFILE_CONTEXT_UNAVAILABLE

    # Recovery after profile retrieval succeeds: same use case derives normally.
    repo._raise_error = False
    rec_after, reason_after = use_case.derive_with_reason(
        user_id=user_id, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert reason_after is None
    assert rec_after is not None


def test_ct06_malformed_preferences_fail_closed():
    user_id = uuid4()
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo({user_id: [_item("tops"), _item("bottoms")]}),
        user_state=_UserStateRepo({user_id: SimpleNamespace(preferences="corrupt")}),
    )
    rec, reason = use_case.derive_with_reason(
        user_id=user_id, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert rec is None
    assert reason == PROFILE_CONTEXT_UNAVAILABLE


def test_ct06_request_scoped_exclusions_do_not_mutate_profile():
    user_id = uuid4()
    blocked_top = _item("tops", color="black")
    allowed_top = _item("tops", color="navy")
    bottom = _item("bottoms", color="black")
    prefs = {"explicit_style_preferences": {"preferredColors": ["black"]}}
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo({user_id: [blocked_top, allowed_top, bottom]}),
        user_state=_UserStateRepo({user_id: SimpleNamespace(preferences=prefs)}),
    )
    rec, reason = use_case.derive_with_reason(
        user_id=user_id,
        occasion="casual",
        mood="relaxed",
        fit="regular",
        color_palette="monochrome",
        excluded_item_ids=[str(blocked_top.id)],
    )
    assert reason is None
    assert rec is not None
    ids = {c.id for c in rec.components}
    assert str(blocked_top.id) not in ids
    assert str(allowed_top.id) in ids
    assert "recommendation_exclusions" not in prefs


def test_ct06_optional_feedback_error_still_derives_when_profile_valid():
    user_id = uuid4()

    class _FailingFeedback:
        def list_for_user(self, **kwargs):
            raise RuntimeError("feedback store temporarily unavailable")

    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo({user_id: [_item("tops"), _item("bottoms")]}),
        user_state=_UserStateRepo({user_id: SimpleNamespace(preferences={})}),
        feedback=_FailingFeedback(),
    )
    rec, reason = use_case.derive_with_reason(
        user_id=user_id, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert reason is None
    assert rec is not None


def test_ct06_account_switch_isolates_explicit_preferences():
    user_a = uuid4()
    user_b = uuid4()
    wardrobe = {
        user_a: [_item("tops", color="red"), _item("bottoms", color="black")],
        user_b: [_item("tops", color="red"), _item("bottoms", color="black")],
    }
    profiles = {
        user_a: SimpleNamespace(
            preferences={"explicit_style_preferences": {"excludedColors": ["red"]}}
        ),
        user_b: SimpleNamespace(preferences={}),
    }
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo(wardrobe),
        user_state=_UserStateRepo(profiles),
    )
    rec_a, reason_a = use_case.derive_with_reason(
        user_id=user_a, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    rec_b, reason_b = use_case.derive_with_reason(
        user_id=user_b, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert rec_a is None and reason_a == MISSING_REQUIRED_CATEGORY
    assert rec_b is not None and reason_b is None


def test_ct06_item_exclusions_enforced_when_shared_context_disabled():
    user_id = uuid4()
    blocked_top = _item("tops", color="black")
    allowed_top = _item("tops", color="navy")
    bottom = _item("bottoms", color="black")
    profiles = {
        user_id: SimpleNamespace(
            preferences={
                "privacy_controls": {"allow_shared_context": False},
                "recommendation_exclusions": {"wardrobe_item_ids": [str(blocked_top.id)]},
            }
        )
    }
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo({user_id: [blocked_top, allowed_top, bottom]}),
        user_state=_UserStateRepo(profiles),
    )
    rec, reason = use_case.derive_with_reason(
        user_id=user_id, occasion="casual", mood="relaxed", fit="regular", color_palette="monochrome"
    )
    assert reason is None
    assert rec is not None
    ids = {c.id for c in rec.components}
    assert str(blocked_top.id) not in ids
    assert str(allowed_top.id) in ids
