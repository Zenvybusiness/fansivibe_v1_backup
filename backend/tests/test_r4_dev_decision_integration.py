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
    assert (comparison["base_documents"], comparison["overlay_documents"], comparison["merged_documents"]) == (489, 581, 1004)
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
