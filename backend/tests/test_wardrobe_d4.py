from datetime import date
from types import SimpleNamespace
from uuid import UUID
from unittest.mock import patch

import pytest

from app.api.errors import ApiError
from app.application.wardrobe_composition import (
    evaluate_wardrobe_draft, match_reference, recorded_outfit_usage,
)


def garment(n, category, owner=1, color="navy", material="cotton"):
    return SimpleNamespace(id=UUID(int=n), user_id=owner, name=f"Piece {n}",
                           category=category, color=color, material=material,
                           fit=None, fit_confidence=None, is_favorite=False)


class Wardrobe:
    def __init__(self, *rows):
        self.rows = rows

    def get_by_id(self, *, user_id, item_id):
        return next((r for r in self.rows if r.user_id == user_id and r.id == item_id), None)


class Profiles:
    def get_profile(self, *, user_id):
        return SimpleNamespace(preferences={"privacy_controls": {"shared_context": False},
                                            "preferred_occasions": ["party"]})


def evaluate(rows, ids, **kwargs):
    return evaluate_wardrobe_draft(user_id=1, item_ids=ids, occasion="interview",
                                   weather=None, wardrobe=Wardrobe(*rows),
                                   profiles=Profiles(), **kwargs)


def test_partial_complete_and_event_snapshot():
    top, bottom = garment(2, "tops"), garment(3, "bottoms")
    partial = evaluate([top, bottom], [top.id])
    assert partial["status"] == "incomplete"
    assert partial["missing"] == ["bottoms"] and partial["snapshot"] is None
    event = SimpleNamespace(id=UUID(int=9), event_type="business", event_date=date(2026, 12, 22))
    complete = evaluate([top, bottom], [top.id, bottom.id], event=event)
    assert complete["status"] == "evaluated" and complete["complete"]
    assert complete["snapshot"]["selectedItemIds"] == [str(top.id), str(bottom.id)]
    assert complete["snapshot"]["selectedOccasion"] == "interview"
    assert complete["snapshot"]["eventContext"]["id"] == str(event.id)
    assert "Recorded colors meet" in " ".join(complete["reasons"])


def test_ownership_duplicate_and_slot_validation():
    top, second, foreign = garment(2, "tops"), garment(3, "tops"), garment(4, "bottoms", owner=2)
    for ids, status in (([foreign.id], 404), ([top.id, top.id], 422),
                        ([top.id, second.id], 422)):
        with pytest.raises(ApiError) as error:
            evaluate([top, second, foreign], ids)
        assert error.value.status_code == status


def test_reference_distinguishes_recorded_matches_alternatives_and_missing():
    snapshot = {"components": [
        {"id": "old", "name": "Top", "category": "tops", "color": "navy", "material": "cotton"},
        {"id": "old2", "name": "Shoes", "category": "footwear", "color": "black"},
    ]}
    result = match_reference(snapshot, [garment(1, "tops"), garment(2, "tops", color="white")])
    assert [m["kind"] for m in result[0]["matches"]] == ["recorded_match", "alternative"]
    assert result[1]["matches"] == []
    assert snapshot["components"][0]["id"] == "old"
    unknown = {"components": [{"category": "tops", "color": "navy", "material": None}]}
    assert match_reference(unknown, [garment(1, "tops", material=None)])[0]["matches"][0]["kind"] == "alternative"


def test_disabled_learning_and_private_preferences_do_not_enter_scoring():
    top = garment(2, "tops")
    with patch("app.application.wardrobe_composition.score_outfit_candidate",
               wraps=__import__("app.domain.services.analysis_rules", fromlist=["score_outfit_candidate"]).score_outfit_candidate) as score:
        evaluate([top], [top.id])
    occasions = score.call_args.args[3]
    assert "party" not in occasions


def test_reference_preserves_duplicate_and_unsupported_requirements():
    snapshot = {"components": [
        {"category": "accessories", "name": "First"},
        {"category": "accessories", "name": "Second"},
        {"category": "unknown", "name": "Other"},
    ]}
    result = match_reference(snapshot, [garment(1, "accessories")])
    assert len(result) == 3
    assert result[0]["supported"] and result[1]["supported"]
    assert not result[2]["supported"] and result[2]["matches"] == []


def test_outfit_usage_counts_groups_not_individual_rows():
    class Wears:
        def list_for_user(self, *, user_id, page, page_size):
            assert user_id == 1
            rows = [SimpleNamespace(wear_group_id=g, wardrobe_item_id=i)
                    for g, i in [(1, 10), (1, 11), (2, 10), (3, 12), (3, 13)]]
            return rows, len(rows)
    assert recorded_outfit_usage(user_id=1, wears=Wears()) == {
        "outfitWearGroups": 2, "complete": True,
    }


def test_foreign_event_and_reference_are_rejected_before_evaluation():
    from app.api.routers import outfits
    from app.api.schemas.outfits import WardrobeDraftRequest

    with patch.object(outfits, "UserEventRepositorySQL") as events:
        events.return_value.get_for_user.return_value = None
        with pytest.raises(ApiError) as error:
            outfits.evaluate_wardrobe_draft(
                WardrobeDraftRequest(eventId=UUID(int=8)), user_id=UUID(int=1), db=object())
        assert error.value.status_code == 404
        events.return_value.get_for_user.assert_called_once_with(
            user_id=UUID(int=1), event_id=UUID(int=8))
    with patch.object(outfits, "SavedLookRepositorySQL") as saved:
        saved.return_value.get_for_user.return_value = None
        with pytest.raises(ApiError) as error:
            outfits.wardrobe_reference_matches(UUID(int=8), user_id=UUID(int=1), db=object())
        assert error.value.status_code == 404
