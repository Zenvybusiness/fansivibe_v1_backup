"""IMP-06 regression: profile_context_unavailable stays distinct from empty/no-candidate results."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from app.ai.tools import derive_canonical_outfit_recommendation
from app.application.outfits import PROFILE_CONTEXT_UNAVAILABLE


class _FailingUserState:
    def get_profile(self, *, user_id):
        raise RuntimeError("profile service unavailable")


class _WardrobeWithPair:
    def get_for_user(self, *, user_id, page=1, page_size=100):
        return [
            SimpleNamespace(id=uuid4(), name="Black Tee", category="tops", color="black", material="cotton", is_favorite=False, fit="regular", fit_confidence=None),
            SimpleNamespace(id=uuid4(), name="Black Jeans", category="bottoms", color="black", material="denim", is_favorite=False, fit="regular", fit_confidence=None),
        ], 2


def test_ai_stylist_reports_profile_context_unavailable_not_no_legal_candidate() -> None:
    user_id = uuid4()
    cards, oi = derive_canonical_outfit_recommendation(
        occasion="casual",
        user=None,
        mood="relaxed",
        user_id=user_id,
        wardrobe_items=_WardrobeWithPair(),
        user_state=_FailingUserState(),
    )
    assert len(cards) == 1
    assert cards[0].title == "Preferences Unavailable"
    assert cards[0].action == "retry"
    assert oi.status == PROFILE_CONTEXT_UNAVAILABLE
    assert oi.dataAvailability == "unavailable"
    assert oi.selectedItemIds == []
