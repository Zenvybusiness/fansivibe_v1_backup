"""IMP-07 (H02 Today's Look) regression: fail-closed profile outage & exclusion parity."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace
from uuid import uuid4


@dataclass(frozen=True)
class _FakeProfile:
    style_profile: dict = field(default_factory=dict)
    preferences: dict = field(default_factory=dict)
    settings: dict = field(default_factory=dict)

import pytest

from app.api.errors import ApiError
from app.application.today import GetTodayLook


class _WardrobeRepo:
    def __init__(self, items):
        self._items = items

    def get_for_user(self, *, user_id, page=1, page_size=100):
        start = (page - 1) * page_size
        return list(self._items[start : start + page_size]), len(self._items)


class _EmptyEvents:
    def list_for_user(self, **kwargs):
        return [], 0


class _UserStateRepo:
    def __init__(self, profile=None, raise_error: bool = False):
        self._profile = profile
        self._raise_error = raise_error

    def get_profile(self, *, user_id):
        if self._raise_error:
            raise RuntimeError("profile service unavailable")
        return self._profile


def _item(category: str, color: str = "black"):
    return SimpleNamespace(
        id=uuid4(),
        name=f"{color} {category}",
        category=category,
        color=color,
        material="cotton",
        is_favorite=False,
        fit="regular",
        fit_confidence=None,
        image_url=None,
        storage_key=None,
        season=None,
        occasions=[],
        style_tags=[],
        ffo_concepts=[],
    )


@pytest.mark.anyio
async def test_today_look_fails_closed_on_profile_outage_and_recovers() -> None:
    user_id = uuid4()
    wardrobe = _WardrobeRepo([_item("tops"), _item("bottoms")])
    user_state = _UserStateRepo(raise_error=True)
    uc = GetTodayLook(
        events=_EmptyEvents(),
        event_types=SimpleNamespace(),
        wardrobe_items=wardrobe,
        user_state=user_state,
    )
    with pytest.raises(ApiError) as exc:
        await uc(user_id=user_id)
    assert exc.value.status_code == 503
    assert exc.value.code == "PROFILE_CONTEXT_UNAVAILABLE"

    # Recovery succeeds cleanly once profile service is reachable again.
    user_state._raise_error = False
    user_state._profile = _FakeProfile()
    look = await uc(user_id=user_id)
    assert look is not None


@pytest.mark.anyio
async def test_today_look_enforces_item_exclusions_when_shared_context_disabled() -> None:
    user_id = uuid4()
    blocked_top = _item("tops", color="black")
    allowed_top = _item("tops", color="navy")
    bottom = _item("bottoms", color="black")
    profile = _FakeProfile(
        preferences={
            "privacy_controls": {"allow_shared_context": False},
            "recommendation_exclusions": {"wardrobe_item_ids": [str(blocked_top.id)]},
        }
    )
    uc = GetTodayLook(
        events=_EmptyEvents(),
        event_types=SimpleNamespace(),
        wardrobe_items=_WardrobeRepo([blocked_top, allowed_top, bottom]),
        user_state=_UserStateRepo(profile=profile),
    )
    look = await uc(user_id=user_id)
    assert look is not None
    ids = {c.id for c in look.components}
    assert str(blocked_top.id) not in ids
    assert str(allowed_top.id) in ids
