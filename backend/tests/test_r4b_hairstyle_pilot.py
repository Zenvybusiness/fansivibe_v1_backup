from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data.ffo import corpus
from scripts import dev_knowledge as dk

ROOT = Path(__file__).resolve().parents[2] / "dev_knowledge"


def test_pilot_consumes_structured_knowledge_only_in_development_overlay():
    result = dk.run_hairstyle_pilot(ROOT)

    assert result["base_documents"] == 489
    assert result["overlay_documents"] == 581
    assert result["merged_documents"] == 1004
    assert result["customer_index_authoritative"] == 54
    assert result["customer_index_combined"] == 49

    scenarios = {s["scenario"]: s for s in result["scenarios"]}
    assert len(scenarios) >= 10
    assert all(not s["consumed_by_evaluator"]["authoritative"] for s in scenarios.values())
    assert sum(s["consumed_by_evaluator"]["development_overlay"] for s in scenarios.values()) >= 10
    assert scenarios["S12_sparse_profile"]["assessment"] == "unchanged"
    assert not scenarios["S12_sparse_profile"]["consumed_by_evaluator"]["development_overlay"]
    assert any(s["ranking_changed"] and s["assessment"] == "improved" for s in scenarios.values())
    assert all(s["assessment"] != "regressed" for s in scenarios.values())

    base, _dev, _docs, _index, _base_ids = dk.merged(ROOT)
    assert len(corpus.customer_canonical_index(corpus.build_index(base))["by_canonical"]) == 54
    assert all(
        e["eligibility_result"] == "isolated_inspection_allowed"
        for s in scenarios.values()
        for e in s["development_overlay"]["knowledge_trace"]
        if e["consumed_by_evaluator"]
    )


def test_pilot_negative_controls_reject_unauthorized_irrelevant_and_unsupported():
    result = dk.run_hairstyle_pilot(ROOT)
    negative = result["negative_controls"]

    assert negative["unauthorized_purpose_no_signals"]["signals"] == 0
    assert not negative["unauthorized_purpose_no_signals"]["consumed_by_evaluator"]
    assert negative["irrelevant_queries_no_signals"]["signals"] == 0
    assert not negative["irrelevant_queries_no_signals"]["consumed_by_evaluator"]
    assert negative["unsupported_claim_ignored"]["signals"] == 0
    assert not negative["unsupported_claim_ignored"]["consumed_by_evaluator"]


def test_pilot_blocked_in_production(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "production")
    with pytest.raises(SystemExit, match="development overlay is disabled in production/staging"):
        dk.run_hairstyle_pilot(ROOT)
