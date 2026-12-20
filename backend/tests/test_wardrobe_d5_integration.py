from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

import pytest

from app.api.errors import ApiError
from app.application.wardrobe_composition import (
    evaluate_wardrobe_draft, resolve_discovery_reference,
)
from app.api.schemas.outfits import WardrobeDraftRequest

def garment(n, category):
    return SimpleNamespace(id=UUID(int=n), user_id=1, name=f"Piece {n}",
                           category=category, color="navy", material="cotton",
                           fit=None, fit_confidence=None, is_favorite=False)


def evaluate(rows, ids, **kwargs):
    wardrobe = SimpleNamespace(get_by_id=lambda *, user_id, item_id: next(
        (r for r in rows if r.user_id == user_id and r.id == item_id), None))
    profiles = SimpleNamespace(get_profile=lambda **_: SimpleNamespace(preferences={}))
    return evaluate_wardrobe_draft(user_id=1, item_ids=ids, occasion="interview",
                                   weather=None, wardrobe=wardrobe, profiles=profiles, **kwargs)


def test_discovery_resolution_rejects_synthetic_and_preserves_catalog_provenance():
    item = SimpleNamespace(item_id=UUID(int=9), title="Catalog top", category="tops",
                           color="navy", material="cotton", source="catalog",
                           is_synthetic=False, is_fixture=False)
    look = SimpleNamespace(look_id="look_0123456789abcdef", slots={"top": item},
                           contains_synthetic_fixtures=False)
    with patch("app.application.complete_looks.AssembleCompleteLooks") as assemble, \
         patch("app.application.candidate_retrieval.RetrieveProductCandidates"):
        assemble.return_value.return_value = SimpleNamespace(looks=[look])
        ref = resolve_discovery_reference(look_id=look.look_id, user_id=1,
                                          candidates=object(), wardrobe=object())
        assert ref["source"] == "discovery_complete_look"
        assert ref["components"][0]["source"] == "catalog"
        assert assemble.return_value.call_args.kwargs["include_synthetic"] is False
        item.is_synthetic = True
        with pytest.raises(ApiError) as error:
            resolve_discovery_reference(look_id=look.look_id, user_id=1,
                                        candidates=object(), wardrobe=object())
        assert error.value.status_code == 404


def test_reference_and_goal_are_separate_from_owned_snapshot_ids():
    top, bottom = garment(1, "tops"), garment(2, "bottoms")
    reference = {"id": "look_0123456789abcdef", "source": "discovery_complete_look",
                 "components": [{"id": "catalog-product", "source": "catalog"}]}
    result = evaluate([top, bottom], [top.id, bottom.id], reference=reference, goal="Keep it simple")
    assert result["snapshot"]["inspirationReference"] == reference
    assert result["snapshot"]["selectedItemIds"] == [str(top.id), str(bottom.id)]
    assert result["snapshot"]["stylingGoal"] == "Keep it simple"
    assert WardrobeDraftRequest(discoveryLookId=reference["id"]).discoveryLookId == reference["id"]


def test_private_preferences_are_excluded_from_draft_evaluation():
    top, bottom = garment(1, "tops"), garment(2, "bottoms")
    wardrobe = SimpleNamespace(get_by_id=lambda *, user_id, item_id:
                               next((r for r in (top, bottom) if r.id == item_id), None))
    preferences = {"explicit_style_preferences": {"preferredColors": ["navy"]},
                   "privacy_controls": {"persistentPersonalization": False,
                                        "crossTabPersonalization": True}}
    profiles = SimpleNamespace(get_profile=lambda **_: SimpleNamespace(preferences=preferences))
    result = evaluate_wardrobe_draft(user_id=1, item_ids=[top.id, bottom.id],
                                    occasion="casual", weather=None, wardrobe=wardrobe,
                                    profiles=profiles)
    assert not any("explicitly prefer" in reason for reason in result["reasons"])
    preferences["privacy_controls"]["persistentPersonalization"] = True
    result = evaluate_wardrobe_draft(user_id=1, item_ids=[top.id, bottom.id],
                                    occasion="casual", weather=None, wardrobe=wardrobe,
                                    profiles=profiles)
    assert any("explicitly prefer" in reason for reason in result["reasons"])


def test_recognized_goal_palette_reaches_existing_scorer():
    top, bottom = garment(1, "tops"), garment(2, "bottoms")
    with patch("app.application.wardrobe_composition.score_outfit_candidate",
               wraps=__import__("app.domain.services.analysis_rules", fromlist=["score_outfit_candidate"]).score_outfit_candidate) as scorer:
        evaluate([top, bottom], [top.id, bottom.id], goal="A monochrome outfit")
    assert scorer.call_args.kwargs["preferred_palette"] == "monochrome"
