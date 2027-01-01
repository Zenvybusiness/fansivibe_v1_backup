"""Matched real-corpus D2.4 consumption for R9E-1B-C."""
import json
from pathlib import Path

import pytest

from app.application.grooming_evaluation import evaluate_grooming_intelligence_internal
from app.domain.services.context_builder import ContextBuilder
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from scripts import dev_knowledge as dk

OUT = Path(__file__).resolve().parents[2] / "docs/validation/knowledge_expansion/ke7/r9e1bc"
CLAIMS = {f"draft-draft-r9e1bc-{n:02d}" for n in range(1, 5)}


@pytest.fixture(scope="module")
def corpus_snapshot():
    base, overlay, docs, index, base_ids = dk.merged(dk.DEFAULT_ROOT)
    dk.customer_boundary(dk.DEFAULT_ROOT, base, overlay, index, base_ids)
    updated = {"rule-grooming-beard-construction", "rule-grooming-maintenance-routine"}
    original = {d["doc_id"]: d for d in base}
    before = [original[d["doc_id"]] if d["doc_id"] in updated else d for d in docs]
    return base, before, docs, index, len(overlay)


def run(profile, docs, requested, daily_minutes=None, isolated=True):
    context = ContextBuilder.build(style_profile=profile)
    return evaluate_grooming_intelligence_internal(
        context,
        requested_beard_style=requested,
        available_daily_minutes=daily_minutes,
        operational_source=CatalogKnowledgeSource(),
        corpus_documents=docs,
        isolated_inspection=isolated,
        usage_purpose="internal_inspection" if isolated else "decision_evaluation",
    )


def candidate(result, candidate_id):
    return next(item for item in result.candidate_evaluations if item.candidate_id == candidate_id)


def summary(result, candidate_id):
    item = candidate(result, candidate_id)
    return {
        "candidate_id": item.candidate_id,
        "overall_outcome": item.overall_outcome,
        "dimensions": {
            dim.dimension: {
                "status": dim.status,
                "reasons": list(dim.reasons),
                "consumed_personal_fields": list(dim.consumed_personal_fields),
                "consumed_knowledge_fields": list(dim.consumed_knowledge_fields),
                "missing_personal_fields": list(dim.missing_personal_fields),
            }
            for dim in item.dimensions
        },
        "retrieved_rule_ids": [x["doc_id"] for x in item.trace.knowledge_docs_and_revisions
                               if x["doc_id"] in ("rule-grooming-beard-construction", "rule-grooming-maintenance-routine")],
        "consumed_claims": sorted({field.split(".")[1] for field in item.trace.consumed_knowledge_fields
                                   if field.split(".")[1] in CLAIMS}),
        "knowledge_eligibility": [dict(value) for value in item.trace.knowledge_eligibility],
        "customer_eligible": item.customer_eligible,
        "score_ranking_explanation_influence": [item.trace.score_influence, item.trace.ranking_influence,
                                                 item.trace.explanation_influence],
        "limitations": list(item.evaluation_limitations),
    }


def test_four_matched_scenarios_consume_only_internal_draft_claims(corpus_snapshot, tmp_path):
    base, before, docs, _index, overlay_count = corpus_snapshot
    cases = (
        ("uneven_growth_full_beard", {
            "beard_present": True, "beard_coverage_pattern": "cheeks_less_dense",
            "beard_density": "medium", "beard_length_category": "medium", "beard_length_cm": 4.0,
        }, "full_beard", None, "full_beard"),
        ("short_beard_defined_stubble", {
            "beard_present": True, "beard_coverage_pattern": "even", "beard_density": "medium",
            "beard_length_category": "short", "beard_length_cm": 1.2,
            "beard_growth_direction": "downward",
        }, "classic_stubble", None, "classic_stubble"),
        ("low_maintenance", {
            "beard_present": True, "beard_coverage_pattern": "even", "beard_density": "medium",
            "beard_length_category": "short", "beard_length_cm": 1.2,
        }, "classic_stubble", 3, "classic_stubble"),
        ("unknown_coverage_and_length", {"beard_present": True}, "full_beard", None, "full_beard"),
    )
    output = []
    for name, profile, requested, daily_minutes, selected_candidate in cases:
        results = [run(profile, corpus, requested, daily_minutes) for corpus in (base, before, docs)]
        baseline, prior_dev, development = results
        target = candidate(development, selected_candidate)
        prior = candidate(prior_dev, selected_candidate)
        assert not any(field.split(".")[1] in CLAIMS for field in candidate(baseline, selected_candidate).trace.consumed_knowledge_fields)
        assert not any(field.split(".")[1] in CLAIMS for field in prior.trace.consumed_knowledge_fields)
        assert any(field.split(".")[1] in CLAIMS for field in target.trace.consumed_knowledge_fields)
        assert any("Conditional draft guidance:" in reason
                   for dim in target.dimensions for reason in dim.reasons)
        assert target.trace.score_influence is False
        assert target.trace.ranking_influence is False
        assert target.customer_eligible is False
        assert target.overall_outcome == prior.overall_outcome
        assert target.trace.dimension_outcomes == prior.trace.dimension_outcomes
        if name == "uneven_growth_full_beard":
            assert "draft-draft-r9e1bc-01" in summary(development, selected_candidate)["consumed_claims"]
        elif name == "short_beard_defined_stubble":
            assert "draft-draft-r9e1bc-02" in summary(development, selected_candidate)["consumed_claims"]
        elif name == "low_maintenance":
            assert "draft-draft-r9e1bc-03" in summary(development, selected_candidate)["consumed_claims"]
            assert target.maintenance_feasibility.status == "policy_blocked"
        elif name == "unknown_coverage_and_length":
            assert target.beard_input.fields["beard_coverage_pattern"].is_missing
            assert target.beard_input.fields["beard_length_cm"].is_missing
            assert target.coverage_and_connectedness_feasibility.status != "supported_feasible"
        output.append({
            "scenario": name,
            "inputs": {"beard": profile, "requested_style": requested, "available_daily_minutes": daily_minutes},
            "authoritative": summary(baseline, selected_candidate),
            "development_before_batch": summary(prior_dev, selected_candidate),
            "development": summary(development, selected_candidate),
            "legacy_recommendation_ids": [baseline.legacy_consumer_result.recommendation.top.id,
                *[look.id for look in baseline.legacy_consumer_result.recommendation.alternatives]],
            "development_legacy_recommendation_ids": [development.legacy_consumer_result.recommendation.top.id,
                *[look.id for look in development.legacy_consumer_result.recommendation.alternatives]],
        })
    (tmp_path / "scenario_results.json").write_text(json.dumps({
        "overlay_before": overlay_count - 2, "overlay_after": overlay_count,
        "merged_documents": len(docs), "scenarios": output,
    }, indent=2) + "\n", encoding="utf-8")


def test_draft_rules_do_not_enter_nonisolated_evaluation(corpus_snapshot):
    _base, _before, docs, _index, _overlay_count = corpus_snapshot
    result = run({"beard_present": True, "beard_coverage_pattern": "cheeks_less_dense"}, docs,
                 "full_beard", isolated=False)
    assert not any(field.split(".")[1] in CLAIMS
                   for item in result.candidate_evaluations
                   for field in item.trace.consumed_knowledge_fields)
