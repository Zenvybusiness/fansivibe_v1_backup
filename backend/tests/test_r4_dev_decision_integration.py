"""R4 development-only Module 4 integration regression checks."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

from app.data.ffo import corpus

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import dev_knowledge as dk  # noqa: E402


@pytest.fixture(scope="module")
def comparison():
    return dk.compare_decisions(dk.DEFAULT_ROOT)


def test_overlay_resolves_expanded_knowledge_without_customer_eligibility(comparison):
    auth = comparison["authoritative"]
    dev = comparison["development_overlay"]
    # Updated overlay count 617 -> 618 after DQ-01 batch import (see ADI_CHECKPOINT.md).
    assert (comparison["base_documents"], comparison["overlay_documents"], comparison["merged_documents"]) == (489, 618, 1011)
    assert len(corpus.customer_canonical_index(corpus.build_index(corpus.load_documents()))["by_canonical"]) == 54
    assert comparison["customer_terms"] < 54

    by_concept = {item["concept"]: item for item in dev["items"]}
    assert {item["domain"] for item in dev["items"]} == {"hair", "grooming", "color", "garment"}
    assert all(item["status"] == "resolved" and item["eligible"] for item in dev["items"])
    assert all(not item["customer_eligible"] and item["reason"] == "isolated_inspection_allowed" for item in dev["items"])
    assert all(item["claims"] == 1 for item in dev["items"])

    auth_by_concept = {item["concept"]: item for item in auth["items"]}
    for concept in ("hair-box-braids", "hair-natural-swept-back", "color-chocolate-brown"):
        assert auth_by_concept[concept]["status"] == "unresolved"
        assert by_concept[concept]["status"] == "resolved"
    for concept in ("grooming-anchor-beard", "shirt", "pleat"):
        assert auth_by_concept[concept]["claims"] == 0
        assert by_concept[concept]["claims"] == 1

    assert dev["missing_information_count"] < auth["missing_information_count"]
    assert dev["snapshot_digest"] != auth["snapshot_digest"]


def test_hairstyle_decision_trace_delta_and_parity(comparison):
    auth = comparison["authoritative"]
    dev = comparison["development_overlay"]
    assert auth["hairstyle_top"] == dev["hairstyle_top"] == "Textured Quiff"
    assert not auth["consumed_by_evaluator"] and not dev["consumed_by_evaluator"]
    assert sum(1 for e in auth["hairstyle_trace"] if e["eligible"]) == 1
    assert sum(1 for e in dev["hairstyle_trace"] if e["eligible"]) == 2
    assert dev["hairstyle_trace"][1]["claim_reference_count"] == 1


def test_production_guard_blocks_development_comparison(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "production")
    with pytest.raises(SystemExit, match="development overlay is disabled in production/staging"):
        dk.compare_decisions(dk.DEFAULT_ROOT)


def test_fashion_consumption_pilot_uses_shared_evaluators_and_stays_isolated():
    result = dk.run_fashion_consumption_pilot(dk.DEFAULT_ROOT)
    # Updated overlay count 617 -> 618 after DQ-01 batch import (see ADI_CHECKPOINT.md).
    assert (result["base_documents"], result["overlay_documents"], result["merged_documents"]) == (489, 618, 1011)
    assert result["customer_boundary_unchanged"] is True
    assert result["face_queries"] == result["trend_queries"] == 0
    assert result["held_ids_present"] == []
    assert len(result["fashion_scenarios"]) == 2
    assert len(result["grooming_scenarios"]) == 2

    office = result["fashion_scenarios"][0]["development"]
    by_id = {candidate["candidate_id"]: candidate for candidate in office["candidates"]}
    assert "rule-color-relationships-and-combinations" in by_id["office-color-pair"]["consumed_doc_ids"]
    assert "rule-k11-outfit-templates.formulas.everyday-separates" in by_id["office-outfit"]["consumed_fields"]
    assert by_id["office-outfit"]["dimensions"]["outfit_formula_evaluation"]["status"] == "supported_compatible"
    assert by_id["office-excluded-leather-jacket"]["dimensions"]["personal_garment_preference_alignment"]["status"] == "supported_incompatible"
    assert all(not candidate["customer_eligible"] for candidate in office["candidates"])

    for scenario in result["grooming_scenarios"]:
        # R9E-1B-C draft beard/maintenance claims are consumed in dev overlay only, with zero ranking influence.
        assert all(".draft-draft-r9e1bc-" in field for field in scenario["development"]["consumed_fields"])
        assert scenario["development"]["score_ranking_explanation_influence"] == [False, False, False]


def test_fashion_consumption_pilot_is_blocked_in_production(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "production")
    with pytest.raises(SystemExit, match="development overlay is disabled in production/staging"):
        dk.run_fashion_consumption_pilot(dk.DEFAULT_ROOT)


def test_d6_d7_development_corpus_cycle_uses_one_verified_snapshot(monkeypatch):
    from dataclasses import replace
    from uuid import UUID

    from app.application.explanation_intelligence import explain_outfits_internal
    from app.application.recommendation_intelligence import recommend_outfits_internal
    from app.domain.ports.repositories import WardrobeItemRecord
    from app.domain.services.decision_context import RequestContext
    from tests.test_recommendation_intelligence import Catalog, NOW, session
    from app.application.candidate_retrieval import RetrieveProductCandidates

    monkeypatch.delenv("FANSIVIBE_ENV", raising=False)
    base_documents, overlay_documents, documents, index, base_ids = dk.merged(dk.DEFAULT_ROOT)
    assert dk.customer_boundary(dk.DEFAULT_ROOT, base_documents, overlay_documents, index, base_ids) is None
    owner = UUID(int=9)
    wardrobe = tuple(WardrobeItemRecord(
        UUID(int=key), owner, name, category, color, material,
        False, None, NOW, NOW,
    ) for key, name, category, color, material in (
        (701, "Navy shirt", "tops", "navy", "cotton"),
        (702, "Beige chinos", "bottoms", "beige", "cotton"),
        (703, "Brown loafers", "footwear", "brown", "leather"),
        (704, "White T-shirt", "tops", "white", "cotton"),
        (705, "White sneakers", "footwear", "white", "canvas"),
        (706, "Leather jacket", "outerwear", "black", "leather"),
    ))
    preferences = {"explicit_style_preferences": {
        "preferredAesthetics": ["smart_casual"],
        "preferredColors": ["navy", "beige"],
        "excludedGarmentCategories": ["outerwear"],
    }}
    baseline = session(preferences)
    development = replace(baseline, development_knowledge_documents=tuple(documents))
    retrieval = RetrieveProductCandidates(Catalog([]))
    request = RequestContext(occasion="office")

    baseline_result = recommend_outfits_internal(
        baseline, retrieval, wardrobe=wardrobe, request_context=request,
        target_aesthetic="smart_casual",
    )
    baseline_explanation = explain_outfits_internal(
        baseline, retrieval, wardrobe=wardrobe, request_context=request,
        target_aesthetic="smart_casual",
    )
    development_explanation = explain_outfits_internal(
        development, retrieval, wardrobe=wardrobe, request_context=request,
        target_aesthetic="smart_casual",
    )
    development_result = recommend_outfits_internal(
        development, retrieval, wardrobe=wardrobe, request_context=request,
        target_aesthetic="smart_casual",
    )
    assert baseline_result.ranked and development_result.ranked
    assert baseline_result.ranked[0].look.look_id == development_result.ranked[0].look.look_id
    assert {slot: item.item_id for slot, item in development_result.ranked[0].look.slots.items()} == {
        "top": UUID(int=701), "bottom": UUID(int=702), "footwear": UUID(int=703),
    }
    assert baseline_explanation.decisions.candidates[0].candidate_id == development_explanation.decisions.candidates[0].candidate_id
    assert development_explanation.decisions.candidates[0].ranking_mechanism == "compatibility_tie_then_component_preference"
    assert all(item.item_id != UUID(int=706) for item in development_result.ranked[0].look.slots.values())
    assert any(item.item_id in {UUID(int=701), UUID(int=702)} for item in development_result.ranked[0].look.slots.values())
    assert development_result.ranked[0].assessment.contextual.knowledge_snapshot_digest != baseline_result.ranked[0].assessment.contextual.knowledge_snapshot_digest
    assert development_explanation.decisions.candidates[0].binding.knowledge_snapshot_digest == development_result.ranked[0].assessment.contextual.knowledge_snapshot_digest
    assert all(not item.customer_eligible for item in development_explanation.decisions.candidates)
    attributed_ids = {ref.document_id for item in development_explanation.decisions.candidates for ref in item.knowledge_attribution}
    assert {"term-aesthetic-ke11-smart-casual", "term-navy", "term-beige", "term-leather"} <= attributed_ids
    jacket = next(item for item in development_explanation.decisions.candidates if item.candidate_id == f"wardrobe:{UUID(int=706)}")
    assert jacket.disposition == "held_before_assembly"
    assert any(
        finding.evaluation.dimension == "exclusions_and_boundaries"
        and finding.evaluation.status == "supported_incompatible"
        and "excluded_garment_category" in finding.evaluation.reasons
        for finding in jacket.findings
    )


def test_development_injection_guard_rejects_production_and_staging(monkeypatch):
    from dataclasses import replace

    _, _, documents, _, _ = dk.merged(dk.DEFAULT_ROOT)
    baseline = __import__("tests.test_recommendation_intelligence", fromlist=["session"]).session()
    for environment in ("production", "staging"):
        monkeypatch.setenv("FANSIVIBE_ENV", environment)
        with pytest.raises(ValueError, match="development knowledge injection is disabled"):
            replace(baseline, development_knowledge_documents=tuple(documents))
