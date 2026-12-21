"""WD-CLOSE-02A focused offline checks.

Covers the one-piece taxonomy, explicit brown support and the owner-scoped
deletion-impact preview. No database is required.
"""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from app.application.garment_extraction import normalize_wardrobe_vocab
from app.application.wardrobe import GetWardrobeDeletionImpact
from app.domain.services.analysis_rules import (
    _has_core_garment,
    _skeleton_compatible,
    generate_outfit_candidates,
)


# --- colour and category normalization -------------------------------------


def test_brown_and_tan_remain_distinct():
    _, brown, _ = normalize_wardrobe_vocab(category="tops", color="Brown", material=None)
    _, tan, _ = normalize_wardrobe_vocab(category="tops", color="Tan", material=None)
    _, dark, _ = normalize_wardrobe_vocab(
        category="tops", color="Dark Brown", material=None
    )
    assert brown == "brown"
    assert tan == "tan"
    assert dark == "brown"
    assert brown != tan


def test_unknown_colour_is_not_silently_substituted():
    _, color, _ = normalize_wardrobe_vocab(
        category="tops", color="Chartreuse", material=None
    )
    assert color == "chartreuse"


def test_one_piece_category_is_canonical():
    category, _, _ = normalize_wardrobe_vocab(
        category="Dress", color="Black", material=None
    )
    assert category == "one_piece"
    assert (
        normalize_wardrobe_vocab(category="Jumpsuit", color="Black", material=None)[0]
        == "one_piece"
    )


def test_vision_adapter_normalizes_brown_and_one_piece():
    from app.ai.vision_garment_adapter import _normalize_category, _normalize_color

    assert _normalize_color("brown") == "brown"
    assert _normalize_color("brown leather") == "brown"
    assert _normalize_color("tan") == "tan"
    assert _normalize_category("dress") == "one_piece"
    assert _normalize_category("jumpsuit") == "one_piece"


# --- composition sufficiency ------------------------------------------------


def test_core_is_satisfied_by_separates_or_one_piece():
    assert _has_core_garment({"tops": ["t"], "bottoms": ["b"]})
    assert _has_core_garment({"one_piece": ["d"]})
    assert not _has_core_garment({"tops": ["t"]})
    assert not _has_core_garment({"bottoms": ["b"]})


def test_one_piece_skeletons_are_legal():
    assert _skeleton_compatible(("one_piece",))
    assert _skeleton_compatible(("one_piece", "footwear"))
    assert _skeleton_compatible(("one_piece", "outerwear", "footwear"))
    assert _skeleton_compatible(("tops", "bottoms"))


def _item(item_id: str, category: str) -> SimpleNamespace:
    return SimpleNamespace(id=item_id, category=category)


def test_generation_supports_one_piece_without_top_and_bottom():
    candidates = generate_outfit_candidates(
        [_item("dress-1", "one_piece"), _item("shoe-1", "footwear")]
    )
    assert candidates
    assert any(candidate.one_piece_ids == ("dress-1",) for candidate in candidates)


def test_generation_still_requires_a_complete_core():
    assert generate_outfit_candidates([_item("top-1", "tops")]) == []


def test_separates_generation_regression():
    candidates = generate_outfit_candidates(
        [_item("top-1", "tops"), _item("bottom-1", "bottoms")]
    )
    assert candidates
    assert candidates[0].top_ids == ("top-1",)
    assert candidates[0].bottom_ids == ("bottom-1",)
    assert candidates[0].one_piece_ids == ()


# --- deletion impact --------------------------------------------------------


class _Wardrobe:
    def __init__(self, item):
        self.item = item

    def get_by_id(self, *, user_id, item_id):
        return self.item if self.item is not None and self.item.id == item_id else None


class _SavedLooks:
    def __init__(self, rows):
        self.rows = rows

    def list_for_user(self, *, user_id, page, page_size):
        return self.rows, len(self.rows)


class _Wears:
    def __init__(self, total):
        self.total = total

    def list_for_user(self, *, user_id, page, page_size, item_id=None):
        return [], self.total


def test_deletion_impact_counts_saved_references_and_wears():
    item_id = uuid4()
    item = SimpleNamespace(id=item_id, name="Linen Dress")
    rows = [
        SimpleNamespace(
            id=uuid4(),
            title="Summer look",
            snapshot={"components": [{"id": str(item_id)}], "selectedItemIds": []},
        ),
        SimpleNamespace(
            id=uuid4(),
            title="Other look",
            snapshot={"components": [{"id": str(uuid4())}], "selectedItemIds": []},
        ),
    ]
    impact = GetWardrobeDeletionImpact(
        wardrobe=_Wardrobe(item), saved_looks=_SavedLooks(rows), wears=_Wears(3)
    ).execute(user_id=uuid4(), item_id=item_id)
    assert impact["savedOutfitCount"] == 1
    assert impact["savedOutfitsAvailable"] is True
    assert [reference["title"] for reference in impact["savedOutfitReferences"]] == [
        "Summer look"
    ]
    assert impact["wearRecordCount"] == 3
    assert impact["wearHistoryAvailable"] is True


def test_deletion_impact_distinguishes_unavailable_from_zero():
    item_id = uuid4()
    item = SimpleNamespace(id=item_id, name="Linen Dress")
    rows = [
        SimpleNamespace(id=uuid4(), title="Look", snapshot={"components": []}),
    ]
    impact = GetWardrobeDeletionImpact(
        wardrobe=_Wardrobe(item), saved_looks=_SavedLooks(rows)
    ).execute(user_id=uuid4(), item_id=item_id)
    assert impact["savedOutfitCount"] == 0
    assert impact["savedOutfitsAvailable"] is True
    assert impact["wearRecordCount"] is None
    assert impact["wearHistoryAvailable"] is False


def test_deletion_impact_is_owner_scoped():
    item_id = uuid4()
    impact = GetWardrobeDeletionImpact(wardrobe=_Wardrobe(None))
    try:
        impact.execute(user_id=uuid4(), item_id=item_id)
    except Exception as exc:  # noqa: BLE001 - typed ApiError
        assert getattr(exc, "status_code", None) == 404
    else:
        raise AssertionError("a foreign or missing item must 404")
