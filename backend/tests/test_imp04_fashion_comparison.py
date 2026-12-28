"""Focused IMP-04 (M3) tests for reusable fashion comparison, FC-02 queries, and gate dormancy."""

from __future__ import annotations

from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.fashion_evaluation import FashionCandidateInput


def test_fashion_evaluation_compare_is_non_scored_and_handles_missing_candidates() -> None:
    context = ContextBuilder.build(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "excludedColors": ["burgundy"],
                "neverRecommendAesthetics": ["grunge"],
            }
        }
    )
    candidates = (
        FashionCandidateInput(
            candidate_id="cand-navy",
            fashion_category="garment",
            color="navy",
            aesthetic="minimalist",
        ),
        FashionCandidateInput(
            candidate_id="cand-burgundy",
            fashion_category="garment",
            color="burgundy",
            aesthetic="grunge",
        ),
    )
    result = evaluate_fashion_candidates_internal(context, candidates)

    # FC-02 hard exclusion concepts must be queried in M3.03 trace.
    queried_concepts = {
        entry.requested_knowledge
        for entry in result.knowledge_trace_entries
        if entry.requested_knowledge
    }
    assert any("burgundy" in q for q in queried_concepts)
    assert any("grunge" in q for q in queried_concepts)

    cmp = result.compare("cand-navy", "cand-burgundy")
    assert cmp.status in {"compared", "identical_dimension_statuses"}
    assert cmp.first_id == "cand-navy"
    assert cmp.second_id == "cand-burgundy"
    assert cmp.first_customer_eligible is False
    assert cmp.second_customer_eligible is False
    assert set(cmp.shared_dimensions) | set(cmp.differing_dimensions) == {
        "aesthetic_compatibility",
        "physical_feasibility",
        "personal_preference_alignment",
        "practical_suitability",
        "evidence_and_uncertainty",
        "knowledge_eligibility",
    }

    missing = result.compare("cand-navy", "does-not-exist")
    assert missing.status == "candidate_missing"
    assert missing.second_customer_eligible is None
    assert any("does-not-exist" in msg for msg in missing.limitations)


def test_all_seven_guidance_gates_remain_dormant_fail_closed() -> None:
    statuses = inspect_guidance_gate_dormancy()
    assert len(statuses) == 7
    assert all(not s.active and s.reason == "dormant_fail_closed" for s in statuses)
