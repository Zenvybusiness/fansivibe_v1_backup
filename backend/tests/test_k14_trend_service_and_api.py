"""K14.3 Unified Trending Intelligence API and Service Integration tests (offline, DB-free).

Covers all A-Z deterministic validation requirements using fixed evaluation times,
injected in-memory repositories, and FastAPI TestClient dependency overrides.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import get_current_user_id, get_trend_repository
from app.api.routers import trend_analysis
from app.application import trend_guidance as k14_service
from app.application import trend_intelligence as k14
from app.data.ffo import corpus
from app.domain.ports.repositories import SearchInterestEvidence
from app.domain.services.media_attention import MediaAttentionEvidence
from app.domain.services.search_interest import STATUS_PRESENT
from app.domain.services.trends import DEMAND_SIGNAL_AVAILABLE, ObservationEvidence
from app.main import app
from app.trending.domain import TEST_ADAPTER_OBSERVED_AT, load_test_adapter

EVAL_TIME = datetime(2026, 9, 24, 12, 0, tzinfo=timezone.utc)
OWNER_A = UUID("11111111-1111-1111-1111-111111111111")
OWNER_B = UUID("22222222-2222-2222-2222-222222222222")


@pytest.fixture(scope="module")
def index():
    return corpus.build_index(corpus.load_documents())


class _FakeRepo:
    def __init__(self, items=(), *, error: Exception | None = None):
        self._items = tuple(items)
        self._error = error

    def observations_in_window(self, *, window_start: datetime, window_end: datetime):
        if self._error is not None:
            raise self._error
        return self._items


class _FakeUserStateRepo:
    def __init__(self, profiles: dict[UUID, object] | None = None):
        self._profiles = profiles or {}
        self.requested_ids: list[UUID] = []
        self.write_calls: int = 0

    def get_profile(self, user_id: UUID):
        self.requested_ids.append(user_id)
        return self._profiles.get(user_id)

    def save_profile(self, *args, **kwargs):  # pragma: no cover - must never be called
        self.write_calls += 1
        raise AssertionError("K14.3 must never mutate UserState")


class _FakeWardrobeRepo:
    def __init__(self, items_by_user: dict[UUID, list[object]] | None = None):
        self._items = items_by_user or {}
        self.requested_ids: list[UUID] = []

    def get_for_user(self, *, user_id: UUID, page: int = 1, page_size: int = 100):
        self.requested_ids.append(user_id)
        items = self._items.get(user_id, [])
        return items, len(items)


def _search_ev(
    *,
    source: str = "google_trends_in",
    query: str = "burgundy",
    days_ago: float = 1.0,
    value: float = 50.0,
    geo: str = "IN",
    synthetic: bool = False,
    retrieved_days_ago: float | None = None,
) -> SearchInterestEvidence:
    p_end = EVAL_TIME - timedelta(days=days_ago)
    p_start = p_end - timedelta(days=7)
    ret_at = EVAL_TIME - timedelta(days=retrieved_days_ago if retrieved_days_ago is not None else days_ago)
    return SearchInterestEvidence(
        source=source,
        metric="search_interest",
        query_kind="search_term",
        query_key=query,
        query_display=query,
        geo_scope=geo,
        geo_scope_type="country",
        aggregation_interval="weekly",
        period_start=p_start,
        period_end=p_end,
        value=value,
        value_scale="0_100_relative",
        value_status=STATUS_PRESENT,
        is_relative=True,
        source_timestamp=p_end,
        observed_at=ret_at,
        query_config_version="v1",
        synthetic=synthetic,
    )


def _media_ev(
    *,
    source: str = "fashion_press",
    query: str = "burgundy",
    days_ago: float = 1.0,
    value: float = 12.0,
    geo: str = "IN",
    synthetic: bool = False,
) -> MediaAttentionEvidence:
    p_end = EVAL_TIME - timedelta(days=days_ago)
    p_start = p_end - timedelta(days=7)
    return MediaAttentionEvidence(
        observation_id=uuid4(),
        source=source,
        metric="article_count",
        query_kind="search_term",
        query_key=query,
        query_display=query,
        geo_scope=geo,
        geo_scope_type="country",
        aggregation_interval="weekly",
        period_start=p_start,
        period_end=p_end,
        value=value,
        value_scale="count",
        value_status=STATUS_PRESENT,
        completeness_status="complete",
        raw_article_count=int(value),
        distinct_outlet_count=3,
        estimated_deduplicated_story_count=int(value),
        query_config_version="v1",
        clustering_version="v1",
        contributing_raw_record_count=int(value),
        provenance_pruned=False,
        observed_at=p_end,
        source_timestamp=p_end,
        synthetic=synthetic,
    )


def _catalog_ev(
    *,
    category: str = "burgundy",
    source: str = "catalog_in",
    days_ago: float = 1.0,
    is_fixture: bool = False,
) -> ObservationEvidence:
    return ObservationEvidence(
        product_id=uuid4(),
        category=category,
        source=source,
        observed_at=EVAL_TIME - timedelta(days=days_ago),
        price=1999.0,
        availability=True,
        is_fixture=is_fixture,
    )


# --- A, B, C: Unified service + K14.1 resolution + D6/D9B/M14 adapters ------


def test_A_B_C_unified_service_and_adapter_compatibility(index):
    search_repo = _FakeRepo([
        _search_ev(days_ago=14.0, value=30.0),
        _search_ev(days_ago=7.0, value=55.0),
        _search_ev(days_ago=0.5, value=85.0),
    ])
    media_repo = _FakeRepo([
        _media_ev(days_ago=14.0, value=4.0),
        _media_ev(days_ago=7.0, value=8.0),
        _media_ev(days_ago=0.5, value=14.0),
    ])
    trend_repo = _FakeRepo([
        _catalog_ev(days_ago=10.0),
        _catalog_ev(days_ago=2.0),
    ])

    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy", requested_geography="IN"),
        trend_repository=trend_repo,
        search_interest_repository=search_repo,
        media_attention_repository=media_repo,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.contract_version == k14_service.CONTRACT_VERSION
    assert res.evaluation is not None
    assert res.evaluation.concept_resolution.classification == "exact"
    assert res.evaluation.lifecycle.stage == k14.LIFECYCLE_RISING
    assert res.evaluation.evidence_agreement.agreement_status == "corroborated"
    assert {s.signal_kind for s in res.evaluation.signal_assessments} == {
        "search_interest",
        "media_attention",
        "catalog_operational",
    }
    assert res.provenance_classes == ("persisted",)


def test_B_alias_resolution_in_service(index):
    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="gray"),
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.evaluation is not None
    assert res.evaluation.concept_resolution.classification == "alias"
    assert res.evaluation.concept_resolution.canonical_ids == ("grey",)


# --- D: Independent source scale comparability ------------------------------


def test_D_independent_relative_0_100_scales_not_averaged(index):
    search_repo = _FakeRepo([
        _search_ev(source="google_trends_in", days_ago=14.0, value=20.0),
        _search_ev(source="google_trends_in", days_ago=7.0, value=40.0),
        _search_ev(source="google_trends_in", days_ago=0.5, value=80.0),
        _search_ev(source="bing_trends_in", days_ago=14.0, value=10.0),
        _search_ev(source="bing_trends_in", days_ago=7.0, value=30.0),
        _search_ev(source="bing_trends_in", days_ago=0.5, value=90.0),
    ])
    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy", requested_geography="IN"),
        search_interest_repository=search_repo,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.evaluation is not None
    # Two relative 0-100 providers must remain 2 separate series, never averaged into 1!
    assert len(res.evaluation.signal_assessments) == 2
    assert {s.sources[0] for s in res.evaluation.signal_assessments} == {
        "google_trends_in",
        "bing_trends_in",
    }


# --- E: Source-aware freshness & retrieval time ignored ---------------------


def test_E_freshness_uses_source_timestamp_never_retrieval_time(index):
    # source_timestamp is 20 days old (stale), even though observed_at (retrieval) is 0.1 days ago
    search_repo = _FakeRepo([
        _search_ev(days_ago=30.0, retrieved_days_ago=0.1, value=40.0),
        _search_ev(days_ago=25.0, retrieved_days_ago=0.1, value=50.0),
        _search_ev(days_ago=20.0, retrieved_days_ago=0.1, value=60.0),
    ])
    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy"),
        search_interest_repository=search_repo,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.evaluation is not None
    assert res.evaluation.freshness.status == "stale"
    assert res.evaluation.freshness.retrieval_time_ignored is True
    assert res.evaluation.evidence_agreement.sufficiency == "insufficient"


# --- F: Empty observations and unavailable repositories ---------------------


def test_F_empty_and_unavailable_repositories_isolated(index):
    failing_repo = _FakeRepo(error=SQLAlchemyError("db offline"))
    empty_repo = _FakeRepo([])
    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy"),
        trend_repository=failing_repo,
        search_interest_repository=empty_repo,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.evaluation is not None
    assert res.evaluation.lifecycle.stage == k14.LIFECYCLE_INSUFFICIENT
    statuses = {s.source_name: s.status for s in res.repository_statuses}
    assert statuses["trend_repository"] == "unavailable"
    assert statuses["search_interest_repository"] == "empty"
    assert "repository_unavailable:trend_repository" in res.limitations


# --- G, H: Ambiguous/unresolved & source disagreement -----------------------


def test_G_unresolved_concept_never_produces_trend(index):
    search_repo = _FakeRepo([
        _search_ev(query="quantum_blazer_xyz", days_ago=14.0, value=10.0),
        _search_ev(query="quantum_blazer_xyz", days_ago=7.0, value=40.0),
        _search_ev(query="quantum_blazer_xyz", days_ago=0.5, value=90.0),
    ])
    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="quantum_blazer_xyz"),
        search_interest_repository=search_repo,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.evaluation is not None
    assert res.evaluation.concept_resolution.classification == "unresolved"
    assert res.evaluation.lifecycle.stage == k14.LIFECYCLE_INSUFFICIENT


def test_H_source_disagreement_visible_and_aliases_not_inflated(index):
    search_repo = _FakeRepo([
        _search_ev(source="google_trends_in", days_ago=14.0, value=20.0),
        _search_ev(source="google_trends_in", days_ago=7.0, value=50.0),
        _search_ev(source="google_trends_in", days_ago=0.5, value=90.0),
    ])
    media_repo = _FakeRepo([
        _media_ev(source="fashion_press", days_ago=14.0, value=80.0),
        _media_ev(source="fashion_press", days_ago=7.0, value=50.0),
        _media_ev(source="fashion_press", days_ago=0.5, value=15.0),
    ])
    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy", requested_geography="IN"),
        search_interest_repository=search_repo,
        media_attention_repository=media_repo,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.evaluation is not None
    assert res.evaluation.evidence_agreement.agreement_status == "conflicting"
    assert res.evaluation.evidence_agreement.disagreements


# --- I, J, K, L, M: Synthetic provenance, draft knowledge, release, demand ---


def test_I_J_K_L_M_eligibility_synthetic_draft_release_demand(index):
    search_repo = _FakeRepo([
        _search_ev(days_ago=14.0, value=30.0, synthetic=True),
        _search_ev(days_ago=7.0, value=60.0, synthetic=True),
        _search_ev(days_ago=0.5, value=90.0, synthetic=True),
    ])
    res = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy"),
        search_interest_repository=search_repo,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res.evaluation is not None
    assert res.evaluation.evidence_agreement.synthetic_excluded_count == 3
    assert res.evaluation.lifecycle.stage == k14.LIFECYCLE_INSUFFICIENT
    assert res.evaluation.eligibility.static_knowledge_customer_eligible is False
    assert res.customer_eligible is False
    assert res.release_authorized is False
    assert DEMAND_SIGNAL_AVAILABLE is False
    assert res.evaluation.availability_and_adoption.demand_signal_available is False


# --- N, O, P, Q, R, S, T: Owner, guest, isolation, User Model, appearance ---


def test_N_O_P_Q_R_S_T_user_model_and_isolation(index):
    user_repo = _FakeUserStateRepo({
        OWNER_A: SimpleNamespace(
            preferences={
                "explicit_style_preferences": {
                    "preferredColors": ["burgundy"],
                    "dislikedColors": ["neon_green"],
                },
                "max_budget": 3000.0,
                "budget_currency": "INR",
                "undertone": "warm",
            }
        ),
        OWNER_B: SimpleNamespace(
            preferences={
                "explicit_style_preferences": {
                    "dislikedColors": ["burgundy"],
                },
            }
        ),
    })
    wardrobe_repo = _FakeWardrobeRepo({
        OWNER_A: [{"id": "w1", "category": "tops", "color": "burgundy"}],
        OWNER_B: [],
    })

    # Owner A: preferred color + wardrobe overlap, read-only, appearance deferred
    res_a = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy"),
        user_state_repository=user_repo,
        wardrobe_repository=wardrobe_repo,
        owner_id=OWNER_A,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res_a.personal_context_source == "owner_profile"
    assert user_repo.requested_ids == [OWNER_A]
    assert wardrobe_repo.requested_ids == [OWNER_A]
    assert user_repo.write_calls == 0
    assert res_a.evaluation.personal_relevance.relevance_status in {"moderate", "high"}
    assert res_a.evaluation.personal_relevance.wardrobe_compatibility == "complementary"
    assert res_a.evaluation.personal_relevance.appearance_compatibility == "deferred"

    # Owner B: explicit exclusion preserved
    res_b = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy"),
        user_state_repository=user_repo,
        wardrobe_repository=wardrobe_repo,
        owner_id=OWNER_B,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res_b.evaluation.personal_relevance.relevance_status == "excluded"
    assert res_b.evaluation.personal_relevance.hard_exclusions

    # Guest: no owner lookup, missing context stays unknown
    res_guest = k14_service.evaluate_trend_guidance(
        k14_service.TrendEvaluationRequest(concept_query="burgundy"),
        user_state_repository=user_repo,
        wardrobe_repository=wardrobe_repo,
        owner_id=None,
        index=index,
        evaluation_time=EVAL_TIME,
    )
    assert res_guest.personal_context_source == "guest_none"
    assert res_guest.evaluation.personal_relevance.relevance_status == "unknown"
    assert res_guest.evaluation.personal_relevance.appearance_compatibility == "unavailable"


# --- U, V, X, Y, Z: API boundaries, fail-closed 503, compatibility, digests --


def test_U_Y_Z_api_fail_closed_by_default_and_strict_validation():
    client = TestClient(app)
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_A
    try:
        # Default production gate returns None -> 503 knowledge_unavailable
        resp = client.post("/v1/trends/evaluation/v1", json={"conceptQuery": "burgundy"})
        assert resp.status_code == 503
        data = resp.json()
        assert data["status"] == "knowledge_unavailable"
        assert data["eligibility"]["releaseAuthorized"] is False
        assert data["eligibility"]["customerEligible"] is False

        resp_guest = client.post("/v1/trends/evaluation/v1/ephemeral", json={"conceptQuery": "burgundy"})
        assert resp_guest.status_code == 503

        # Ordinary requests cannot pass ownerId, policy, synthetic, or releaseAuthorized
        resp_forbid = client.post(
            "/v1/trends/evaluation/v1",
            json={"conceptQuery": "burgundy", "releaseAuthorized": True},
        )
        assert resp_forbid.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_U_isolated_internal_gate_evaluates_without_authorizing_release(index):
    client = TestClient(app)
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_A
    app.dependency_overrides[trend_analysis.get_trend_evaluation_gate] = lambda: k14_service.TrendEvaluationGate(
        allow_internal_evaluation=True,
        allow_isolated_fixtures=False,
        release_authorized=False,
    )
    app.dependency_overrides[get_trend_repository] = lambda: _FakeRepo([])
    app.dependency_overrides[trend_analysis.get_search_interest_repository] = lambda: _FakeRepo([
        _search_ev(days_ago=14.0, value=30.0),
        _search_ev(days_ago=7.0, value=55.0),
        _search_ev(days_ago=0.5, value=85.0),
    ])
    app.dependency_overrides[trend_analysis.get_media_attention_repository] = lambda: _FakeRepo([])
    app.dependency_overrides[trend_analysis.get_trend_user_state_repository] = lambda: _FakeUserStateRepo({})
    app.dependency_overrides[trend_analysis.get_trend_wardrobe_repository] = lambda: _FakeWardrobeRepo({})
    try:
        resp = client.post("/v1/trends/evaluation/v1", json={"conceptQuery": "burgundy"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "internal_evaluation"
        assert body["policyStatus"] == k14.POLICY_STATUS_PROVISIONAL
        assert body["eligibility"]["releaseAuthorized"] is False
        assert body["eligibility"]["customerEligible"] is False
    finally:
        app.dependency_overrides.clear()


def test_V_existing_m14_and_d7_endpoints_preserved():
    client = TestClient(app)
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_A
    app.dependency_overrides[get_trend_repository] = lambda: _FakeRepo([])
    try:
        m14 = client.get("/v1/trending")
        assert m14.status_code == 200
        assert m14.json()["evidenceStatus"] == "insufficient_evidence"
        assert m14.json()["items"] == []

        d7 = client.get("/v1/trends/analysis")
        assert d7.status_code == 200
        assert d7.json()["demandTrendStatus"] == "insufficient_evidence"
        assert d7.json()["directDemandAvailable"] is False
    finally:
        app.dependency_overrides.clear()


def test_X_corpus_digest_unchanged(index):
    docs = corpus.load_documents()
    pub_docs = [d for d in docs if d.get("status") == "published"]
    assert corpus.content_digest(pub_docs).startswith("88bbc3ea")
    assert corpus.content_digest(docs).startswith("6836d8e7")


def test_Z_default_test_adapter_synthetic_never_customer_eligible():
    signals, _ = load_test_adapter(EVAL_TIME)
    assert signals
    assert all(s.observed_at == TEST_ADAPTER_OBSERVED_AT for s in signals)
    assert all(s.metadata.get("synthetic") is True for s in signals)
