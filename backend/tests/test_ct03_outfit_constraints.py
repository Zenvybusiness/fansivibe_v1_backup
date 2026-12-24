"""Focused CT03 / FA-G10 outfit constraint tests."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from app.application.outfits import (
    EMPTY_WARDROBE,
    MANDATORY_OCCASION_UNSATISFIED,
    MISSING_REQUIRED_CATEGORY,
    GenerateOutfit,
)
from app.domain.services.analysis_rules import (
    _MAX_CANDIDATES,
    _MAX_REPRESENTATIVES_PER_CATEGORY,
    candidate_satisfies_mandatory_occasion,
    filter_candidates_by_mandatory_occasion,
    generate_outfit_candidates,
)
from app.domain.value_objects import OutfitCandidate


class _WardrobeRepo:
    def __init__(self, items):
        self._items = items

    def get_for_user(self, *, user_id, page=1, page_size=100):
        start = (page - 1) * page_size
        batch = self._items[start : start + page_size]
        return list(batch), len(self._items)

    def list_by_user(self, *, user_id):
        return list(self._items)

    def list_for_user(self, user_id):
        return list(self._items)


class _UserStateRepo:
    def __init__(self, preferred_occasions=None):
        self._preferred = preferred_occasions or []

    def get_profile(self, *, user_id):
        return SimpleNamespace(preferences={"preferred_occasions": self._preferred})


def _item(category: str, color: str = "black", material: str = "cotton"):
    return SimpleNamespace(
        id=uuid4(),
        name=f"Sample {category}",
        category=category,
        color=color,
        material=material,
        is_favorite=False,
        fit="regular",
        fit_confidence=None,
    )


def test_ct03_candidate_limits_match_approved_bounds():
    assert _MAX_REPRESENTATIVES_PER_CATEGORY == 3
    assert _MAX_CANDIDATES == 25
    items = [
        SimpleNamespace(id=f"t{i}", category="tops") for i in range(6)
    ] + [
        SimpleNamespace(id=f"b{i}", category="bottoms") for i in range(6)
    ] + [
        SimpleNamespace(id=f"o{i}", category="outerwear") for i in range(6)
    ] + [
        SimpleNamespace(id=f"f{i}", category="footwear") for i in range(6)
    ]
    candidates = generate_outfit_candidates(items)
    assert len(candidates) <= 25


def test_ct03_mandatory_occasion_allows_supported_and_rejects_unsupported():
    items = {
        "top": SimpleNamespace(category="tops"),
        "bottom": SimpleNamespace(category="bottoms"),
        "outer": SimpleNamespace(category="outerwear"),
    }
    base = OutfitCandidate(top_ids=("top",), bottom_ids=("bottom",))
    with_outer = OutfitCandidate(
        top_ids=("top",), bottom_ids=("bottom",), outerwear_ids=("outer",)
    )

    assert candidate_satisfies_mandatory_occasion(base, items, "casual") is True
    assert candidate_satisfies_mandatory_occasion(base, items, "office") is True
    assert candidate_satisfies_mandatory_occasion(with_outer, items, "office") is False
    assert candidate_satisfies_mandatory_occasion(base, items, "travel") is False
    assert candidate_satisfies_mandatory_occasion(base, items, "unknown_code") is False
    assert candidate_satisfies_mandatory_occasion(base, items, "") is False

    filtered = filter_candidates_by_mandatory_occasion([base, with_outer], items, "office")
    assert filtered == [base]


def test_ct03_mandatory_occasion_never_downgrades_to_profile_preference():
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo([_item("tops"), _item("bottoms")]),
        user_state=_UserStateRepo(preferred_occasions=["casual", "office"]),
    )

    record, reason = use_case.derive_with_reason(
        user_id=uuid4(),
        occasion="travel",
        mood="confident",
        fit="regular",
        color_palette="monochrome",
        occasion_requirement="mandatory",
    )
    assert record is None
    assert reason == MANDATORY_OCCASION_UNSATISFIED


def test_ct03_mandatory_occasion_succeeds_when_legal_candidate_exists():
    use_case = GenerateOutfit(
        wardrobe_items=_WardrobeRepo([_item("tops"), _item("bottoms"), _item("outerwear")]),
        user_state=_UserStateRepo(preferred_occasions=["casual"]),
    )

    record, reason = use_case.derive_with_reason(
        user_id=uuid4(),
        occasion="office",
        mood="sharp",
        fit="regular",
        color_palette="monochrome",
        occasion_requirement="mandatory",
    )
    assert reason is None
    assert record is not None
    assert record.selected_occasion == "office"
    assert all(c.category != "outerwear" for c in record.components)


def test_ct03_sparse_and_empty_wardrobe_return_honest_reasons():
    empty_uc = GenerateOutfit(
        wardrobe_items=_WardrobeRepo([]),
        user_state=_UserStateRepo(),
    )
    assert empty_uc.derive_with_reason(
        user_id=uuid4(), occasion="casual", mood="relaxed", fit="regular", color_palette="neutral"
    ) == (None, EMPTY_WARDROBE)

    sparse_uc = GenerateOutfit(
        wardrobe_items=_WardrobeRepo([_item("tops")]),
        user_state=_UserStateRepo(),
    )
    assert sparse_uc.derive_with_reason(
        user_id=uuid4(), occasion="casual", mood="relaxed", fit="regular", color_palette="neutral"
    ) == (None, MISSING_REQUIRED_CATEGORY)
