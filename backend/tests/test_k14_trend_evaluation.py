"""K14.2 specialized trend evaluation and personal relevance tests (offline, DB-free).

Covers all A-X test requirements with fixed evaluation times and deterministic
fixtures. No real provider calls or database connections are used.
"""

from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import math
from uuid import uuid4

import pytest

from app.application.trend_intelligence import (
    EVALUATION_VERSION,
    LIFECYCLE_DECLINING,
    LIFECYCLE_EMERGING,
    LIFECYCLE_ESTABLISHED,
    LIFECYCLE_INSUFFICIENT,
    LIFECYCLE_RISING,
    POLICY_STATUS_PROVISIONAL,
    PersonalTrendContext,
    TrendObservationInput,
    TrendSubjectAttributes,
    evaluate_trend_concept,
    prepare_observations,
)
from app.data.ffo import corpus
from app.domain.services.search_interest import (
    STATUS_MISSING,
    STATUS_PRESENT,
    STATUS_SUPPRESSED,
    SearchInterestObservation,
)
from app.domain.services.trends import (
    CATALOG_OPERATIONAL,
    DEMAND_SIGNAL_AVAILABLE,
    ENGAGEMENT,
    INDIVIDUAL_PREFERENCE,
    OBSERVED_ADOPTION,
    SEARCH_INTEREST,
    WARDROBE_OWNERSHIP,
    ObservationEvidence,
    compute_trend_candidates,
)
from app.trending.domain import TEST_ADAPTER_OBSERVED_AT, build_trends, load_test_adapter

EVAL_TIME = datetime(2026, 9, 24, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def index():
    return corpus.build_index(corpus.load_documents())


def _obs(
    *,
    term: str = "burgundy",
    source: str = "google_trends_in",
    underlying_source: str | None = None,
    signal_kind: str = SEARCH_INTEREST,
    days_ago: float = 1.0,
    value: float | None = 50.0,
    value_status: str = STATUS_PRESENT,
    unit: str = "relative_index",
    interval: str = "weekly",
    geo: str = "IN",
    retrieved_at: datetime | None = None,
    synthetic: bool = False,
    season: str | None = None,
    source_identifier: str | None = None,
) -> TrendObservationInput:
    obs_at = EVAL_TIME - timedelta(days=days_ago)
    return TrendObservationInput(
        term=term,
        source=source,
        underlying_source=underlying_source or source,
        source_identifier=source_identifier or f"{source}-{days_ago}",
        signal_kind=signal_kind,
        observed_at=obs_at,
        period_start=obs_at - timedelta(days=7),
        period_end=obs_at,
        aggregation_interval=interval,
        unit=unit,
        value=value,
        value_status=value_status,
        is_relative=(unit == "relative_index"),
        geo_scope=geo,
        geo_scope_type="country" if geo not in {"unknown", "global", "worldwide"} else geo,
        retrieved_at=retrieved_at,
        synthetic=synthetic,
        season=season,
    )


# --- A/B/C: Increasing, decreasing, stable comparable observations -----------


def test_A_increasing_comparable_observations(index):
    # Out-of-order inputs should still sort deterministically and evaluate rising
    obs = [
        _obs(days_ago=0.5, value=80.0, source="src_a"),
        _obs(days_ago=14.0, value=40.0, source="src_a"),
        _obs(days_ago=7.0, value=60.0, source="src_a"),
        _obs(days_ago=14.0, value=42.0, source="src_b"),
        _obs(days_ago=7.0, value=62.0, source="src_b"),
        _obs(days_ago=0.5, value=82.0, source="src_b"),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.evaluation_version == EVALUATION_VERSION
    assert res.policy_status == POLICY_STATUS_PROVISIONAL
    assert res.concept_resolution.classification == "exact"
    assert res.lifecycle.stage == LIFECYCLE_RISING
    assert res.signal_assessments[0].growth_ratio > 0.1
    assert res.evidence_agreement.agreement_status == "corroborated"


def test_B_decreasing_observations(index):
    obs = [
        _obs(days_ago=14.0, value=90.0),
        _obs(days_ago=7.0, value=60.0),
        _obs(days_ago=0.5, value=30.0),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.lifecycle.stage == LIFECYCLE_DECLINING
    assert res.signal_assessments[0].is_declining is True
    assert res.signal_assessments[0].growth_ratio < -0.1


def test_C_stable_observations(index):
    obs = [
        _obs(days_ago=14.0, value=50.0),
        _obs(days_ago=7.0, value=51.0),
        _obs(days_ago=0.5, value=50.0),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.lifecycle.stage == LIFECYCLE_ESTABLISHED
    assert res.signal_assessments[0].is_declining is False
    assert abs(res.signal_assessments[0].growth_ratio) <= 0.1


# --- D/E/F: Acceleration/deceleration, spike vs sustained, insufficient ------


def test_D_accelerating_and_decelerating_momentum(index):
    accel_obs = [
        _obs(days_ago=14.0, value=20.0),
        _obs(days_ago=7.0, value=25.0),  # +25%
        _obs(days_ago=0.5, value=50.0),  # +100%
    ]
    res_acc = evaluate_trend_concept(term="burgundy", observations=accel_obs, evaluation_time=EVAL_TIME, index=index)
    assert res_acc.signal_assessments[0].acceleration_state == "accelerating"
    assert res_acc.signal_assessments[0].momentum_delta > 0

    decel_obs = [
        _obs(days_ago=14.0, value=20.0),
        _obs(days_ago=7.0, value=40.0),  # +100%
        _obs(days_ago=0.5, value=45.0),  # +12.5%
    ]
    res_dec = evaluate_trend_concept(term="burgundy", observations=decel_obs, evaluation_time=EVAL_TIME, index=index)
    assert res_dec.signal_assessments[0].acceleration_state == "decelerating"
    assert res_dec.signal_assessments[0].momentum_delta < 0


def test_E_temporary_spike_versus_sustained_growth(index):
    spike_obs = [
        _obs(days_ago=21.0, value=20.0),
        _obs(days_ago=14.0, value=20.0),
        _obs(days_ago=7.0, value=21.0),
        _obs(days_ago=0.5, value=80.0),
    ]
    res_spike = evaluate_trend_concept(term="burgundy", observations=spike_obs, evaluation_time=EVAL_TIME, index=index)
    assert res_spike.signal_assessments[0].is_temporary_spike is True
    assert res_spike.lifecycle.stage != LIFECYCLE_ESTABLISHED
    assert res_spike.lifecycle.stage == LIFECYCLE_EMERGING

    sustained_obs = [
        _obs(days_ago=21.0, value=20.0),
        _obs(days_ago=14.0, value=30.0),
        _obs(days_ago=7.0, value=45.0),
        _obs(days_ago=0.5, value=65.0),
    ]
    res_sustained = evaluate_trend_concept(term="burgundy", observations=sustained_obs, evaluation_time=EVAL_TIME, index=index)
    assert res_sustained.signal_assessments[0].is_temporary_spike is False
    assert res_sustained.lifecycle.stage == LIFECYCLE_RISING


def test_F_insufficient_observation_history(index):
    obs = [_obs(days_ago=1.0, value=50.0)]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.lifecycle.stage == LIFECYCLE_INSUFFICIENT
    assert res.evidence_agreement.sufficiency == "insufficient"


# --- G/H: Missing vs explicit zero; invalid, infinite, NaN -------------------


def test_G_missing_value_versus_explicit_zero(index):
    obs = [
        _obs(days_ago=14.0, value=0.0, value_status=STATUS_PRESENT),
        _obs(days_ago=7.0, value=None, value_status=STATUS_MISSING),
        _obs(days_ago=0.5, value=25.0, value_status=STATUS_PRESENT),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    series = res.signal_assessments[0]
    assert series.explicit_zero_count == 1
    assert series.missing_count == 1
    assert series.growth_status == "zero_baseline"
    assert series.growth_ratio is None
    assert series.absolute_change == 25.0


def test_H_invalid_infinite_nan_and_future_dated_values(index):
    obs = [
        _obs(days_ago=1.0, value=math.nan, source_identifier="nan-1"),
        _obs(days_ago=2.0, value=math.inf, source_identifier="inf-1"),
        _obs(days_ago=-2.0, value=50.0, source_identifier="future-1"),  # future-dated
        _obs(days_ago=1.0, value=None, value_status=STATUS_SUPPRESSED, source_identifier="sup-1"),
    ]
    report = prepare_observations(obs, index=index, evaluation_time=EVAL_TIME)
    assert len(report.rejected) == 3
    assert report.future_dated_count == 1
    assert len(report.prepared) == 1
    assert report.prepared[0].value is None
    assert report.prepared[0].value_status == STATUS_SUPPRESSED

    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.lifecycle.stage == LIFECYCLE_INSUFFICIENT


# --- I/J: Duplicates, duplicate sources, incompatible units/periods ----------


def test_I_duplicate_observations_and_duplicate_underlying_sources(index):
    dup1 = _obs(days_ago=1.0, value=50.0, source="google_trends", underlying_source="google_trends", source_identifier="id-1")
    dup2 = _obs(days_ago=1.0, value=50.0, source="google_trends", underlying_source="google_trends", source_identifier="id-1")
    # Different source alias but same underlying_source must NOT count as independent corroboration
    same_provider_a = _obs(days_ago=7.0, value=40.0, source="google_trends_a", underlying_source="google_trends", source_identifier="id-2")
    same_provider_b = _obs(days_ago=0.5, value=60.0, source="google_trends_b", underlying_source="google_trends", source_identifier="id-3")

    report = prepare_observations([dup1, dup2, same_provider_a, same_provider_b], index=index, evaluation_time=EVAL_TIME)
    assert report.duplicate_count == 1
    assert len(report.prepared) == 3

    res = evaluate_trend_concept(
        term="burgundy",
        observations=[dup1, dup2, same_provider_a, same_provider_b],
        evaluation_time=EVAL_TIME,
        index=index,
    )
    assert res.evidence_agreement.independent_underlying_sources == 1
    assert res.evidence_agreement.agreement_status == "single_source"


def test_J_incompatible_units_and_periods_kept_separate(index):
    obs = [
        _obs(days_ago=7.0, value=40.0, unit="relative_index", interval="weekly"),
        _obs(days_ago=0.5, value=80.0, unit="relative_index", interval="weekly"),
        _obs(days_ago=7.0, value=100.0, unit="views", interval="daily", signal_kind="media_attention"),
        _obs(days_ago=0.5, value=200.0, unit="views", interval="daily", signal_kind="media_attention"),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert len(res.signal_assessments) == 2
    assert {s.unit for s in res.signal_assessments} == {"relative_index", "views"}
    assert {s.aggregation_interval for s in res.signal_assessments} == {"weekly", "daily"}


# --- K/L/M: Stale evidence, unknown/conflicting geo, source disagreement -----


def test_K_stale_evidence_retrieved_recently_stays_stale(index):
    obs = [
        _obs(days_ago=30.0, value=40.0, retrieved_at=EVAL_TIME - timedelta(minutes=5)),
        _obs(days_ago=25.0, value=60.0, retrieved_at=EVAL_TIME - timedelta(minutes=5)),
        _obs(days_ago=20.0, value=80.0, retrieved_at=EVAL_TIME - timedelta(minutes=5)),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.freshness.status == "stale"
    assert res.freshness.retrieval_time_ignored is True
    assert res.evidence_agreement.sufficiency == "insufficient"


def test_L_unknown_and_conflicting_geography(index):
    unknown_geo = [_obs(days_ago=1.0, value=50.0, geo="unknown")]
    res_unk = evaluate_trend_concept(
        term="burgundy",
        observations=unknown_geo,
        evaluation_time=EVAL_TIME,
        index=index,
        requested_geography="IN",
    )
    assert res_unk.geographic_applicability.status == "unknown"
    assert res_unk.geographic_applicability.observed_geographies == ("unknown",)

    regional_only = [_obs(days_ago=1.0, value=50.0, geo="IN")]
    res_reg = evaluate_trend_concept(
        term="burgundy",
        observations=regional_only,
        evaluation_time=EVAL_TIME,
        index=index,
        requested_geography="global",
    )
    assert res_reg.geographic_applicability.status == "regional_only"

    conflicting_geo = [
        _obs(days_ago=1.0, value=50.0, geo="IN", source="s1"),
        _obs(days_ago=1.0, value=60.0, geo="US", source="s2"),
    ]
    res_conf = evaluate_trend_concept(term="burgundy", observations=conflicting_geo, evaluation_time=EVAL_TIME, index=index)
    assert res_conf.geographic_applicability.status == "conflicting"


def test_M_source_agreement_and_disagreement(index):
    disagreeing = [
        _obs(days_ago=7.0, value=40.0, source="src_up"),
        _obs(days_ago=0.5, value=80.0, source="src_up"),
        _obs(days_ago=7.0, value=80.0, source="src_down"),
        _obs(days_ago=0.5, value=30.0, source="src_down"),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=disagreeing, evaluation_time=EVAL_TIME, index=index)
    assert res.evidence_agreement.agreement_status == "conflicting"
    assert any("directional_conflict" in d for d in res.evidence_agreement.disagreements)


# --- N/O: Synthetic exclusion & ambiguous/unresolved concepts ----------------


def test_N_synthetic_observations_excluded_from_customer_eligibility(index):
    obs = [
        _obs(days_ago=14.0, value=40.0, synthetic=True, source="s1"),
        _obs(days_ago=7.0, value=60.0, synthetic=True, source="s1"),
        _obs(days_ago=0.5, value=80.0, synthetic=True, source="s1"),
        _obs(days_ago=7.0, value=65.0, synthetic=True, source="s2"),
        _obs(days_ago=0.5, value=85.0, synthetic=True, source="s2"),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.evidence_agreement.synthetic_excluded_count == 5
    assert res.lifecycle.stage == LIFECYCLE_INSUFFICIENT
    assert res.eligibility.customer_eligible is False

    # Isolated test mode may inspect synthetic data, but customer_eligible stays False
    res_iso = evaluate_trend_concept(
        term="burgundy",
        observations=obs,
        evaluation_time=EVAL_TIME,
        index=index,
        include_synthetic_for_isolated_test=True,
    )
    assert res_iso.lifecycle.stage == LIFECYCLE_RISING
    assert res_iso.eligibility.customer_eligible is False


def test_O_ambiguous_and_unresolved_concepts(index):
    obs_amb = [_obs(term="relaxed", days_ago=1.0, value=60.0)]
    res_amb = evaluate_trend_concept(term="relaxed", observations=obs_amb, evaluation_time=EVAL_TIME, index=index)
    assert res_amb.concept_resolution.classification == "ambiguous"
    assert res_amb.lifecycle.stage == LIFECYCLE_INSUFFICIENT

    obs_unres = [_obs(term="wide-leg trousers", days_ago=1.0, value=60.0)]
    res_unres = evaluate_trend_concept(term="wide-leg trousers", observations=obs_unres, evaluation_time=EVAL_TIME, index=index)
    assert res_unres.concept_resolution.classification == "unresolved"
    assert res_unres.lifecycle.stage == LIFECYCLE_INSUFFICIENT


# --- P/Q/R/S/T: Personal relevance & User Model invariants -------------------


def test_P_strong_trend_with_low_personal_relevance(index):
    obs = [
        _obs(days_ago=14.0, value=20.0, source="s1"),
        _obs(days_ago=7.0, value=50.0, source="s1"),
        _obs(days_ago=0.5, value=90.0, source="s1"),
        _obs(days_ago=7.0, value=55.0, source="s2"),
        _obs(days_ago=0.5, value=88.0, source="s2"),
    ]
    user_ctx = PersonalTrendContext(
        preferred_colors=("navy",),
        preferred_aesthetics=("minimalist",),
        preferred_categories=("outerwear",),
        max_budget=2000.0,
    )
    attrs = TrendSubjectAttributes(colors=("burgundy",), aesthetics=("bohemian",), categories=("dress",))
    res = evaluate_trend_concept(
        term="burgundy",
        observations=obs,
        evaluation_time=EVAL_TIME,
        index=index,
        user_context=user_ctx,
        subject_attributes=attrs,
    )
    assert res.lifecycle.stage == LIFECYCLE_RISING
    assert res.trend_strength is not None and res.trend_strength > 0.5
    assert res.personal_relevance.relevance_status == "low"


def test_Q_weak_or_unproven_trend_with_high_personal_relevance(index):
    obs = [_obs(days_ago=1.0, value=40.0)]
    user_ctx = PersonalTrendContext(
        preferred_colors=("burgundy",),
        preferred_aesthetics=("classic",),
        goals=("burgundy",),
    )
    attrs = TrendSubjectAttributes(colors=("burgundy",), aesthetics=("classic",))
    res = evaluate_trend_concept(
        term="burgundy",
        observations=obs,
        evaluation_time=EVAL_TIME,
        index=index,
        user_context=user_ctx,
        subject_attributes=attrs,
    )
    assert res.lifecycle.stage == LIFECYCLE_INSUFFICIENT
    assert res.personal_relevance.relevance_status == "high"


def test_R_missing_user_model_information_not_penalized(index):
    obs = [_obs(days_ago=14.0, value=40.0), _obs(days_ago=7.0, value=50.0), _obs(days_ago=0.5, value=60.0)]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index, user_context=None)
    assert res.personal_relevance.relevance_status == "unknown"
    assert res.personal_relevance.hard_exclusions == ()
    assert "user_model_context_missing" in res.personal_relevance.missing_information


def test_S_explicit_user_exclusions_and_practical_constraints(index):
    obs = [
        _obs(days_ago=14.0, value=30.0, source="s1"),
        _obs(days_ago=7.0, value=60.0, source="s1"),
        _obs(days_ago=0.5, value=95.0, source="s2"),
    ]
    user_ctx = PersonalTrendContext(
        excluded_colors=("burgundy",),
        max_budget=1000.0,
        budget_currency="INR",
    )
    attrs = TrendSubjectAttributes(colors=("burgundy",), estimated_price=5000.0, price_currency="INR")
    res = evaluate_trend_concept(
        term="burgundy",
        observations=obs,
        evaluation_time=EVAL_TIME,
        index=index,
        user_context=user_ctx,
        subject_attributes=attrs,
    )
    assert res.personal_relevance.relevance_status == "excluded"
    assert res.personal_relevance.practical_feasibility == "infeasible"
    assert res.personal_relevance.hard_exclusions


def test_ordinary_disliked_color_is_not_a_hard_trend_exclusion(index):
    obs = [_obs(days_ago=14.0, value=30.0), _obs(days_ago=7.0, value=60.0), _obs(days_ago=0.5, value=95.0)]
    res = evaluate_trend_concept(
        term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index,
        user_context=PersonalTrendContext(disliked_colors=("burgundy",)),
        subject_attributes=TrendSubjectAttributes(colors=("burgundy",)),
    )
    assert res.personal_relevance.hard_exclusions == ()


def test_T_no_user_model_mutations(index):
    profile = {
        "preferences": {
            "explicit_style_preferences": {
                "preferredColors": ["burgundy"],
                "dislikedColors": ["neon_green"],
            },
            "max_budget": 3000.0,
            "budget_currency": "INR",
        }
    }
    snapshot = copy.deepcopy(profile)
    user_ctx = PersonalTrendContext.from_owner(profile)
    evaluate_trend_concept(
        term="burgundy",
        observations=[_obs(days_ago=1.0, value=50.0)],
        evaluation_time=EVAL_TIME,
        index=index,
        user_context=user_ctx,
    )
    assert profile == snapshot


# --- U/V/W/X: Eligibility, demand boundary, compatibility, corpus integrity --


def test_U_draft_knowledge_and_release_eligibility_preserved(index):
    obs = [
        _obs(days_ago=14.0, value=40.0, source="s1"),
        _obs(days_ago=7.0, value=60.0, source="s1"),
        _obs(days_ago=0.5, value=80.0, source="s2"),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.eligibility.static_knowledge_customer_eligible is False
    assert res.eligibility.customer_eligible is False
    assert res.eligibility.release_authorized is False
    assert res.knowledge_refs
    assert all(not r["customer_eligible"] for r in res.knowledge_refs)


def test_V_no_demand_claim_from_non_demand_signals(index):
    assert DEMAND_SIGNAL_AVAILABLE is False
    obs = [
        _obs(days_ago=7.0, value=40.0, signal_kind=SEARCH_INTEREST, source="s1"),
        _obs(days_ago=0.5, value=80.0, signal_kind=SEARCH_INTEREST, source="s1"),
        _obs(days_ago=7.0, value=20.0, signal_kind=ENGAGEMENT, source="s2"),
        _obs(days_ago=0.5, value=60.0, signal_kind=ENGAGEMENT, source="s2"),
        _obs(days_ago=7.0, value=5.0, signal_kind=CATALOG_OPERATIONAL, source="s3"),
        _obs(days_ago=0.5, value=15.0, signal_kind=CATALOG_OPERATIONAL, source="s3"),
        _obs(days_ago=7.0, value=1.0, signal_kind=WARDROBE_OWNERSHIP, source="s4"),
        _obs(days_ago=0.5, value=2.0, signal_kind=INDIVIDUAL_PREFERENCE, source="s5"),
        _obs(days_ago=0.5, value=10.0, signal_kind=OBSERVED_ADOPTION, source="s6"),
    ]
    res = evaluate_trend_concept(term="burgundy", observations=obs, evaluation_time=EVAL_TIME, index=index)
    assert res.availability_and_adoption.demand_signal_available is False
    assert all(not s.is_demand_claim for s in res.signal_assessments)


def test_W_existing_m14_and_d6_compatibility():
    # M14 isolated fixture still works as before
    signals, products = load_test_adapter(EVAL_TIME)
    assert all(s.observed_at == TEST_ADAPTER_OBSERVED_AT for s in signals)
    m14_trends = build_trends(signals, products, TEST_ADAPTER_OBSERVED_AT + timedelta(hours=1))
    assert len(m14_trends) == 1

    # D6 engine still runs and keeps DEMAND_SIGNAL_AVAILABLE = False
    d6 = compute_trend_candidates(
        (
            ObservationEvidence(product_id=uuid4(), category="burgundy", source="s1", observed_at=EVAL_TIME - timedelta(days=5)),
            ObservationEvidence(product_id=uuid4(), category="burgundy", source="s2", observed_at=EVAL_TIME - timedelta(days=1)),
            ObservationEvidence(product_id=uuid4(), category="burgundy", source="s2", observed_at=EVAL_TIME - timedelta(hours=6)),
        ),
        window_start=EVAL_TIME - timedelta(days=7),
        window_end=EVAL_TIME,
    )
    assert d6.demand_trend_status == "insufficient_evidence"
    assert len(d6.candidates) == 1


def test_X_published_corpus_digest_preserved():
    documents = corpus.load_documents()
    published = [d for d in documents if d["status"] == "published"]
    assert corpus.content_digest(published) == (
        "ebc7d76e9810cf9ba137ed3db65872e7db2afa4aac8ea6802baeca6a6ab06bc9"
    )
    assert corpus.content_digest(documents) == (
        "69c81623e0ad23a0069962e56220a6f41f3151ad0319f8ea53e956e194704e09"
    )
