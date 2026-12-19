"""QC-01 attribution and model output boundaries."""

import json
from types import SimpleNamespace

import pytest

from app.ai import llm_backend
from app.application.outfits import _occasion_explanation, _safe_styling_rationale
from app.domain.services.analysis_rules import score_outfit_candidate
from app.domain.value_objects import OutfitCandidate


@pytest.mark.parametrize(
    ("occasion", "preferences", "points", "disposition", "contributions"),
    [
        ("travel", [], 0, "no_positive_support", []),
        ("travel", ["office"], 5, "positive_alignment", [("office", ["confirmed_preference"])]),
        ("office", [], 5, "positive_alignment", [("office", ["request"])]),
        (
            "office", ["office", "date"], 5, "positive_alignment",
            [("date", ["confirmed_preference"]), ("office", ["request", "confirmed_preference"])],
        ),
        (None, [], 0, "not_evaluated", []),
        ("unsupported", [], 0, "unknown", []),
    ],
)
def test_scoring_evidence(occasion, preferences, points, disposition, contributions):
    items = {
        "top": SimpleNamespace(category="tops"),
        "bottom": SimpleNamespace(category="bottoms"),
    }
    candidate = OutfitCandidate(top_ids=("top",), bottom_ids=("bottom",))
    codes = ([occasion] if occasion else []) + preferences
    scored = score_outfit_candidate(candidate, items, preferred_occasions=codes)
    neutral = score_outfit_candidate(candidate, items)
    evidence = _occasion_explanation(scored, occasion, preferences)
    assert evidence.rawPoints == points
    assert scored.score == neutral.score + points
    assert evidence.disposition == disposition
    assert [(item.code, item.sources) for item in evidence.contributions] == contributions
    assert evidence.ruleId == "legacy_category_occasion_v1"
    assert evidence.provenance == "legacy_scoring_rule"
    assert "conflict" not in evidence.summary.lower()
    assert evidence.evaluated is (disposition != "not_evaluated")


@pytest.mark.parametrize("response", [
    "This outfit definitely matches Travel.", "Not suitable for Travel.",
    "FFO claim K8-987 approved.", "1. Invented reason.", None, "0", "2",
])
def test_model_cannot_insert_unapproved_prose(monkeypatch, response):
    monkeypatch.setattr(llm_backend, "is_available", lambda: True)
    monkeypatch.setattr(llm_backend, "_execute_chat_inference", lambda *_: response)
    evidence = _occasion_explanation(OutfitCandidate(), "travel", [])
    assert _safe_styling_rationale("Grounded.", ["Roll the cuffs."], evidence) == "Grounded."


def test_model_can_select_only_preapproved_tip(monkeypatch):
    monkeypatch.setattr(llm_backend, "is_available", lambda: True)
    evidence = _occasion_explanation(OutfitCandidate(), "travel", [])

    def inference(messages, _model):
        assert json.loads(messages[1]["content"])["occasionEvidence"] == evidence.model_dump()
        return "1"

    monkeypatch.setattr(llm_backend, "_execute_chat_inference", inference)
    assert _safe_styling_rationale("Grounded.", ["Roll the cuffs."], evidence) == "Grounded. Roll the cuffs."
    monkeypatch.setattr(llm_backend, "is_available", lambda: False)
    assert _safe_styling_rationale("Grounded.", ["Roll the cuffs."], evidence) == "Grounded."
