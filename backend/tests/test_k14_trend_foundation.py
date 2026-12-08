"""K14.1 trend foundation tests (offline, DB-free).

Covers: canonical subject resolution classes (A-D), concept != popularity
(E), explicit-zero vs missing + non-finite rejection (F/G), synthetic
timestamp/provenance integrity (H/I/O/Q), unknown geography (J), catalog/
media/search non-implication semantics (K/L/M), unit distinguishability
(N), D6 fail-closed demand (R), draft ineligibility (S), published digest
preserved (T), 16-subject coverage (U). Default-endpoint fail-closed
behavior (P) is covered in test_m14_trending.py.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from app.data.ffo import corpus
from app.data.ffo import trend_access
from app.domain.services.search_interest import normalize_search_interest
from app.domain.services.trends import (
    CATALOG_OPERATIONAL,
    DEMAND_KINDS,
    DEMAND_SIGNAL_AVAILABLE,
    DIRECT_DEMAND,
    ENGAGEMENT,
    SEARCH_INTEREST,
    SIGNAL_KINDS,
    ObservationEvidence,
    Signal,
    compute_trend_candidates,
)
from app.domain.ports.source_adapter import RawSourceRecord
from app.infrastructure.external.synthetic_search_interest_source import (
    SYNTHETIC_SEARCH_INTEREST_SOURCE_ID,
    synthetic_search_interest_payload,
)
from app.trending.domain import (
    TEST_ADAPTER_OBSERVED_AT,
    TrendSignal,
    build_trends,
    is_synthetic_signal,
    load_test_adapter,
    real_signals,
    score_trend,
)

NOW = datetime(2026, 9, 23, 2, 0, tzinfo=timezone.utc)
WEEK = (
    datetime(2026, 9, 7, tzinfo=timezone.utc),
    datetime(2026, 9, 14, tzinfo=timezone.utc),
)


@pytest.fixture(scope="module")
def index():
    return corpus.build_index(corpus.load_documents())


def _signal(term="oversized denim jacket", source="youtube_in", growth=0.5, at=None, region="IN"):
    return TrendSignal(
        source=source,
        source_identifier=f"{source}-1",
        observed_term=term,
        category="outerwear",
        region=region,
        observed_at=at or NOW,
        growth=growth,
        volume=10.0,
    )


# --- A/B/C/D: canonical subject resolution ---------------------------------


def test_exact_canonical_resolution(index):
    resolution = trend_access.resolve_trend_subject(index, "burgundy")
    assert resolution.classification == "exact"
    assert resolution.canonical_ids == ("burgundy",)


def test_supported_alias_resolution(index):
    resolution = trend_access.resolve_trend_subject(index, "textured quiff")
    assert resolution.classification == "alias"
    assert resolution.canonical_ids == ("hair-textured-quiff",)


def test_ambiguous_and_unresolved_handling(index):
    ambiguous = trend_access.resolve_trend_subject(index, "relaxed")
    assert ambiguous.classification == "ambiguous"
    assert set(ambiguous.canonical_ids) == {"relaxed", "relaxed-fit"}

    unresolved = trend_access.resolve_trend_subject(index, "wide-leg trousers")
    assert unresolved.classification == "unresolved"
    assert unresolved.canonical_ids == ()
    assert unresolved.raw_term == "wide-leg trousers"  # original preserved


def test_related_concepts_are_not_equivalent(index):
    assert corpus.concept_relationship(index, "denim", "cotton") == "related"
    denim = trend_access.resolve_trend_subject(index, "denim")
    cotton = trend_access.resolve_trend_subject(index, "cotton")
    assert denim.canonical_ids != cotton.canonical_ids


def test_concept_resolution_does_not_imply_popularity(index):
    # E: an exact fashion concept is not a current trend claim.
    resolution = trend_access.resolve_trend_subject(index, "burgundy")
    assert resolution.classification == "exact"
    coverage = trend_access.subject_coverage(index)
    assert all(not v["customer_eligible"] for v in coverage.values())


# --- F/G: explicit zero vs missing, non-finite rejection --------------------


def test_trend_signal_rejects_non_finite_metrics():
    with pytest.raises(ValueError):
        _signal(growth=float("inf"))
    with pytest.raises(ValueError):
        TrendSignal(
            source="s", source_identifier="1", observed_term="t", category="c",
            region="IN", observed_at=NOW, volume=math.nan,
        )
    zero = _signal(growth=0.0)  # explicit zero is legitimate and preserved
    assert zero.growth == 0.0
    assert _signal(growth=None).growth is None


def _raw(payload):
    return RawSourceRecord(source=SYNTHETIC_SEARCH_INTEREST_SOURCE_ID, source_record_id="R-1", payload=payload)


def test_search_interest_zero_distinct_from_missing():
    present_zero = synthetic_search_interest_payload(
        query_display="burgundy garments", period_start=WEEK[0], period_end=WEEK[1], value=0.0,
    )
    result = normalize_search_interest(_raw(present_zero))
    assert result.ok and result.observation.value == 0.0
    assert result.observation.value_status == "present"

    missing = synthetic_search_interest_payload(
        query_display="burgundy garments", period_start=WEEK[0], period_end=WEEK[1],
    )
    missing.pop("value", None)
    missing["value_status"] = "missing"
    result = normalize_search_interest(_raw(missing))
    assert result.ok and result.observation.value is None
    assert result.observation.value_status == "missing"

    infinite = synthetic_search_interest_payload(
        query_display="burgundy garments", period_start=WEEK[0], period_end=WEEK[1], value=1.0,
    )
    infinite["value"] = float("inf")
    assert not normalize_search_interest(_raw(infinite)).ok


# --- H/I/O/Q: synthetic integrity + isolated fixture evaluation -------------


def test_synthetic_timestamps_are_fixed_not_regenerated():
    signals, _products = load_test_adapter(NOW + timedelta(days=30))
    assert all(s.observed_at == TEST_ADAPTER_OBSERVED_AT for s in signals)
    assert all(is_synthetic_signal(s) for s in signals)


def test_retrieval_time_does_not_refresh_old_evidence():
    old = _signal(at=NOW - timedelta(days=30))
    _v_old, conf_old = score_trend([old], NOW)
    _v_fresh, conf_fresh = score_trend([_signal(at=NOW)], NOW)
    assert conf_old < conf_fresh


def test_synthetic_provenance_survives_build_and_partition():
    signals, products = load_test_adapter(NOW)
    trends = build_trends(signals, products, TEST_ADAPTER_OBSERVED_AT)
    assert len(trends) == 1  # Q: isolated fixture evaluation still works
    assert all(p["synthetic"] is True for p in trends[0].provenance)
    assert real_signals(signals) == []  # O: excluded from customer evidence


# --- J: unknown geography stays unknown -------------------------------------


def test_unknown_geography_is_preserved():
    signal = _signal(region="")
    trends = build_trends(
        [signal, _signal(source="google_trends_in", region="")], [], NOW, min_score=0.0
    )
    assert trends and trends[0].region == ""


# --- K/L/M/N: signal semantics ----------------------------------------------


def test_demand_kinds_are_explicit_and_narrow():
    assert DEMAND_SIGNAL_AVAILABLE is False
    assert DEMAND_KINDS == frozenset({DIRECT_DEMAND})
    assert SEARCH_INTEREST not in DEMAND_KINDS  # M: search interest != purchases
    assert ENGAGEMENT not in DEMAND_KINDS
    for kind in (CATALOG_OPERATIONAL, "media_attention", SEARCH_INTEREST):
        assert kind in SIGNAL_KINDS
        assert kind not in DEMAND_KINDS  # K/L: catalog/media are not demand


def test_signal_units_remain_distinguishable():
    signals = (
        Signal(name="observation_count", kind=CATALOG_OPERATIONAL, available=True, value=3.0, unit="count", detail="x"),
        Signal(name="search_index", kind=SEARCH_INTEREST, available=True, value=42.0, unit="relative_index", detail="x"),
    )
    assert signals[0].unit != signals[1].unit
    assert signals[0].kind != signals[1].kind


def test_d6_catalog_evidence_never_publishable_as_demand():
    evidence = tuple(
        ObservationEvidence(
            product_id=uuid4(), category="tops", source="fixture_catalog",
            observed_at=NOW - timedelta(days=i), is_fixture=True,
        )
        for i in range(5)
    )
    analysis = compute_trend_candidates(
        evidence, window_start=NOW - timedelta(days=30), window_end=NOW
    )
    assert analysis.demand_trend_status == "insufficient_evidence"
    assert DEMAND_SIGNAL_AVAILABLE is False
    assert all(not c.publishable for c in analysis.candidates)


# --- S/T/U: knowledge eligibility, digest, coverage --------------------------


def test_new_knowledge_remains_draft_and_ineligible(index):
    docs = [d for d in corpus.load_documents() if str(d.get("doc_id", "")).startswith("rule-k14-")]
    assert len(docs) == 6
    assert all(d["status"] == "draft" for d in docs)
    assert all(corpus.validate_document(d) == [] for d in docs)


def test_published_corpus_digest_unchanged():
    docs = corpus.load_documents()
    published = [d for d in docs if d["status"] == "published"]
    assert corpus.content_digest(published) == (
        "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )


def test_all_sixteen_subjects_have_coverage(index):
    coverage = trend_access.subject_coverage(index)
    assert set(coverage) == set(trend_access.K14_SUBJECTS)
    assert len(coverage) == 16
    assert all(v["claim_count"] >= 1 for v in coverage.values())
    # U: honest classification — knowledge exists, none customer-eligible yet.
    assert all(v["customer_eligible"] is False for v in coverage.values())
