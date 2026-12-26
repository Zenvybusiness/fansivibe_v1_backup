"""Focused tests for Module 4 D1.4C — Outfit & Wardrobe Consumer Integration and Behavioral Parity."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.outfit_consumer import (
    DEFAULT_OUTFIT_QUERIES,
    evaluate_outfit_internal,
)
from app.application.outfits import GenerateOutfit
from app.data.ffo import corpus
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    FeedbackEventRecord,
    SavedLookRecord,
    UserProfileRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.services import analysis_rules
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.services.outfit_consumer import (
    EMPTY_WARDROBE,
    MISSING_REQUIRED_CATEGORY,
    NO_LEGAL_CANDIDATE,
    evaluate_outfit_from_combined_input,
)
from app.domain.value_objects import WeatherContext
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
_CUTOFF = datetime(2026, 4, 15, 0, 0, tzinfo=timezone.utc)
_BEFORE_CUTOFF = datetime(2026, 4, 10, 0, 0, tzinfo=timezone.utc)
_AFTER_CUTOFF = datetime(2026, 4, 20, 0, 0, tzinfo=timezone.utc)

_OWNER_ID = UUID("11111111-1111-1111-1111-111111111111")
_OTHER_OWNER_ID = UUID("22222222-2222-2222-2222-222222222222")

_TOP_A = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa1")
_TOP_B = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa2")
_BOTTOM_A = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb1")
_BOTTOM_B = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb2")
_FOOTWEAR_A = UUID("cccccccc-cccc-cccc-cccc-ccccccccccc1")
_OUTERWEAR_A = UUID("dddddddd-dddd-dddd-dddd-ddddddddddd1")
_ACCESSORY_A = UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeee1")
_SAVED_LOOK_1 = UUID("99999999-9999-9999-9999-999999999991")
_SAVED_LOOK_2 = UUID("99999999-9999-9999-9999-999999999992")
_WEAR_GROUP_1 = UUID("88888888-8888-8888-8888-888888888881")


def _wardrobe_item(
    item_id: UUID,
    *,
    user_id: UUID = _OWNER_ID,
    name: str,
    category: str,
    color: str,
    material: str | None = "cotton",
    is_favorite: bool = False,
    fit: str | None = None,
    fit_confidence: float | None = None,
) -> WardrobeItemRecord:
    return WardrobeItemRecord(
        id=item_id,
        user_id=user_id,
        name=name,
        category=category,
        color=color,
        material=material,
        is_favorite=is_favorite,
        image_ref=None,
        created_at=_NOW,
        updated_at=_NOW,
        fit=fit,
        fit_confidence=fit_confidence,
    )


def _sample_wardrobe(*, user_id: UUID = _OWNER_ID) -> list[WardrobeItemRecord]:
    return [
        _wardrobe_item(
            _TOP_A,
            user_id=user_id,
            name="Navy Oxford Shirt",
            category="tops",
            color="navy",
            material="cotton",
            fit="slim",
            fit_confidence=0.85,
        ),
        _wardrobe_item(
            _TOP_B,
            user_id=user_id,
            name="Olive Linen Tee",
            category="tops",
            color="olive",
            material="linen",
            is_favorite=True,
            fit="relaxed",
            fit_confidence=0.9,
        ),
        _wardrobe_item(
            _BOTTOM_A,
            user_id=user_id,
            name="Charcoal Chinos",
            category="bottoms",
            color="charcoal",
            material="cotton",
            fit="slim",
            fit_confidence=0.8,
        ),
        _wardrobe_item(
            _FOOTWEAR_A,
            user_id=user_id,
            name="Black Loafers",
            category="footwear",
            color="black",
            material="leather",
        ),
        _OUTERWEAR_A,  # placeholder replaced below
    ][:4] + [
        _wardrobe_item(
            _OUTERWEAR_A,
            user_id=user_id,
            name="Navy Wool Coat",
            category="outerwear",
            color="navy",
            material="wool",
        ),
        _wardrobe_item(
            _ACCESSORY_A,
            user_id=user_id,
            name="Black Leather Belt",
            category="accessories",
            color="black",
            material="leather",
        ),
    ]


def _make_weather(*, temp_c: float = 8.0, precip_prob: float = 80.0) -> WeatherContext:
    return WeatherContext(
        temperature_c=temp_c,
        apparent_temperature_c=temp_c - 2.0,
        weather_code=61,
        condition_code="rain",
        condition_text="Light rain",
        forecast_timestamp=_NOW,
        retrieved_at=_NOW,
        precipitation_probability=precip_prob,
        precipitation_mm=2.5,
        wind_speed_kmh=20.0,
    )


class _StubWardrobeRepo:
    def __init__(self, items: list[WardrobeItemRecord]) -> None:
        self._items = items

    def get_for_user(
        self, *, user_id: UUID, page: int = 1, page_size: int = 100, category: str | None = None
    ) -> tuple[list[WardrobeItemRecord], int]:
        rows = [i for i in self._items if i.user_id == user_id]
        if category is not None:
            rows = [i for i in rows if i.category == category]
        start = (page - 1) * page_size
        return rows[start : start + page_size], len(rows)


class _StubUserStateRepo:
    def __init__(self, preferences: dict | None = None, style_profile: dict | None = None) -> None:
        self._profile = SimpleNamespace(
            user_id=_OWNER_ID,
            display_name="Test Owner",
            style_profile=style_profile or {},
            preferences=preferences or {},
            updated_at=_NOW,
        )

    def get_profile(self, *, user_id: UUID) -> SimpleNamespace | None:
        return self._profile if user_id == _OWNER_ID else None


class _StubFeedbackRepo:
    def __init__(self, records: list[FeedbackEventRecord]) -> None:
        self._records = records

    def list_for_user(self, *, user_id: UUID, limit: int = 100) -> list[FeedbackEventRecord]:
        return [r for r in self._records if r.user_id == user_id][:limit]

    def list_for_learning(
        self, *, user_id: UUID, after: datetime | None = None, limit: int = 100
    ) -> list[FeedbackEventRecord]:
        rows = [r for r in self._records if r.user_id == user_id]
        if after is not None:
            rows = [r for r in rows if r.occurred_at > after]
        return rows[:limit]


class _StubSavedLookRepo:
    def __init__(self, records: list[SavedLookRecord]) -> None:
        self._by_id = {r.id: r for r in records}

    def get_for_user(self, *, user_id: UUID, saved_look_id: UUID) -> SavedLookRecord | None:
        return self._by_id.get(saved_look_id)


class _StubWearRepo:
    def __init__(self, records: list[WearEventRecord]) -> None:
        self._records = records

    def list_for_user(
        self, *, user_id: UUID, page: int = 1, page_size: int = 100
    ) -> tuple[list[WearEventRecord], int]:
        rows = [r for r in self._records if r.user_id == user_id]
        start = (page - 1) * page_size
        return rows[start : start + page_size], len(rows)


# ---------------------------------------------------------------------------
# 1. Pure-domain & Integration Boundary Tests
# ---------------------------------------------------------------------------


def test_outfit_consumer_is_pure_domain_ba3() -> None:
    src_path = Path(__file__).resolve().parents[1] / "app" / "domain" / "services" / "outfit_consumer.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"))
    forbidden_prefixes = (
        "app.application",
        "app.infrastructure",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "urllib",
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(forbidden_prefixes), alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(forbidden_prefixes), node.module


def test_integration_preserves_context_trace_and_knowledge() -> None:
    wardrobe = _sample_wardrobe()
    ctx_result = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(_OWNER_ID)),
        preferences={
            "preferred_occasions": ["office"],
            "preferred_fits": ["slim"],
        },
        style_profile={"style_type": "classic"},
        request_context=RequestContext(occasion="office"),
        wardrobe_item_ids=[str(i.id) for i in wardrobe],
    )
    result = evaluate_outfit_internal(
        ctx_result,
        wardrobe_items=wardrobe,
        explicit_occasion="office",
        explicit_fit="slim",
        explicit_color_palette="monochrome",
    )
    cr = result.consumer_result
    assert cr.context_result is ctx_result
    assert cr.trace.original_resolution_trace is ctx_result.trace
    assert cr.knowledge_result.decision_task == "outfit_recommendation"
    assert cr.trace.knowledge_consumed_by_evaluator is False
    assert cr.winner is not None
    assert cr.candidate_count > 0
    assert result.recommendation is not None
    assert result.recommendation.selected_occasion == "office"


# ---------------------------------------------------------------------------
# 2. Wardrobe Ownership, Guest, and Empty/Failure Behavior
# ---------------------------------------------------------------------------


def test_mismatched_owner_wardrobe_rejected() -> None:
    foreign_item = _wardrobe_item(
        _TOP_A,
        user_id=_OTHER_OWNER_ID,
        name="Foreign Shirt",
        category="tops",
        color="navy",
    )
    ctx_result = ContextBuilder.build(owner=OwnerScope.authenticated(str(_OWNER_ID)))
    with pytest.raises(OwnerIsolationError, match="Owner mismatch in wardrobe_items"):
        evaluate_outfit_internal(ctx_result, wardrobe_items=[foreign_item])


def test_guest_allows_ephemeral_items_but_rejects_owner_bound_records() -> None:
    guest_ctx = ContextBuilder.build(owner=OwnerScope.guest())
    ephemeral_items = [
        SimpleNamespace(
            id=str(_TOP_A),
            name="Guest Shirt",
            category="tops",
            color="navy",
            material="cotton",
            is_favorite=False,
        ),
        SimpleNamespace(
            id=str(_BOTTOM_A),
            name="Guest Chinos",
            category="bottoms",
            color="charcoal",
            material="cotton",
            is_favorite=False,
        ),
    ]
    res = evaluate_outfit_internal(guest_ctx, wardrobe_items=ephemeral_items)
    assert res.consumer_result.winner is not None
    assert res.consumer_result.empty_reason is None

    owned_item = _wardrobe_item(
        _TOP_A, user_id=_OWNER_ID, name="Owned", category="tops", color="navy"
    )
    with pytest.raises(OwnerIsolationError, match="Guest context cannot receive owner-bound"):
        evaluate_outfit_internal(guest_ctx, wardrobe_items=[owned_item])


def test_empty_missing_category_and_no_legal_candidate() -> None:
    ctx_result = ContextBuilder.build(owner=OwnerScope.authenticated(str(_OWNER_ID)))

    empty_res = evaluate_outfit_internal(ctx_result, wardrobe_items=[])
    assert empty_res.consumer_result.empty_reason == EMPTY_WARDROBE
    assert empty_res.consumer_result.winner is None
    assert empty_res.recommendation is None

    tops_only = [
        _wardrobe_item(_TOP_A, name="Shirt", category="tops", color="navy")
    ]
    missing_res = evaluate_outfit_internal(ctx_result, wardrobe_items=tops_only)
    assert missing_res.consumer_result.empty_reason == MISSING_REQUIRED_CATEGORY
    assert missing_res.consumer_result.winner is None

    no_legal = evaluate_outfit_internal(
        ctx_result,
        wardrobe_items=_sample_wardrobe(),
        required_ids=frozenset({"00000000-0000-0000-0000-000000000099"}),
    )
    assert no_legal.consumer_result.empty_reason == NO_LEGAL_CANDIDATE
    assert no_legal.consumer_result.winner is None


# ---------------------------------------------------------------------------
# 3. Legacy-vs-Integrated Behavioral Parity
# ---------------------------------------------------------------------------


def test_legacy_vs_integrated_behavioral_parity() -> None:
    wardrobe = _sample_wardrobe()
    weather = _make_weather()
    saved_look = SavedLookRecord(
        id=_SAVED_LOOK_1,
        title="Saved Office",
        look_id="outfit-1",
        source_context="outfit",
        source_run_id=None,
        snapshot={"selectedItemIds": [str(_TOP_A), str(_BOTTOM_A), str(_FOOTWEAR_A)]},
        created_at=_AFTER_CUTOFF,
    )
    fb_record = FeedbackEventRecord(
        id=uuid4(),
        user_id=_OWNER_ID,
        target_look_id=None,
        target_saved_look_id=_SAVED_LOOK_1,
        rating="like",
        reason=None,
        idempotency_key="fb-1",
        occurred_at=_AFTER_CUTOFF,
    )
    wear_records = [
        WearEventRecord(
            id=uuid4(),
            user_id=_OWNER_ID,
            wardrobe_item_id=_TOP_A,
            wear_group_id=_WEAR_GROUP_1,
            worn_at=_AFTER_CUTOFF,
            idempotency_key="wear-1",
            created_at=_AFTER_CUTOFF,
        ),
        WearEventRecord(
            id=uuid4(),
            user_id=_OWNER_ID,
            wardrobe_item_id=_BOTTOM_A,
            wear_group_id=_WEAR_GROUP_1,
            worn_at=_AFTER_CUTOFF,
            idempotency_key="wear-2",
            created_at=_AFTER_CUTOFF,
        ),
    ]

    legacy_uc = GenerateOutfit(
        wardrobe_items=_StubWardrobeRepo(wardrobe),
        user_state=_StubUserStateRepo(preferences={"preferred_occasions": ["office"]}),
        feedback=_StubFeedbackRepo([fb_record]),
        saved_looks=_StubSavedLookRepo([saved_look]),
        wears=_StubWearRepo(wear_records),
    )
    legacy_rec, legacy_err = legacy_uc.derive_with_reason(
        user_id=_OWNER_ID,
        occasion="office",
        mood="classic",
        fit="slim",
        color_palette="monochrome",
        preferred_item_ids=[str(_TOP_A)],
        weather_context=weather,
    )

    ctx_result = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(_OWNER_ID)),
        preferences={"preferred_occasions": ["office"], "preferred_fits": ["slim"]},
        request_context=RequestContext(occasion="office", weather=weather),
    )
    integrated = evaluate_outfit_internal(
        ctx_result,
        wardrobe_items=wardrobe,
        explicit_occasion="office",
        explicit_mood="classic",
        explicit_fit="slim",
        explicit_color_palette="monochrome",
        preferred_item_ids=[str(_TOP_A)],
        feedback_records=[fb_record],
        saved_look_records=[saved_look],
        wear_records=wear_records,
    )

    assert legacy_err is None
    assert legacy_rec is not None
    assert integrated.recommendation is not None
    assert integrated.recommendation == legacy_rec


# ---------------------------------------------------------------------------
# 4. Controlled Information Influence & Represented-but-Unused Attributes
# ---------------------------------------------------------------------------


def test_single_factor_counterfactual_influences_and_unused_attributes() -> None:
    wardrobe = _sample_wardrobe()
    base_ctx = ContextBuilder.build(owner=OwnerScope.authenticated(str(_OWNER_ID)))
    base = evaluate_outfit_internal(base_ctx, wardrobe_items=wardrobe)
    assert base.consumer_result.winner is not None
    base_score = base.consumer_result.winner.score

    # Occasion boost (+5)
    occ_ctx = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(_OWNER_ID)),
        request_context=RequestContext(occasion="casual"),
    )
    occ_res = evaluate_outfit_internal(occ_ctx, wardrobe_items=wardrobe)
    assert occ_res.consumer_result.winner is not None
    assert occ_res.consumer_result.winner.compatibility > base.consumer_result.winner.compatibility

    # Weather influence
    weather_res = evaluate_outfit_internal(
        base_ctx, wardrobe_items=wardrobe, weather_context=_make_weather()
    )
    assert weather_res.consumer_result.winner is not None
    assert weather_res.consumer_result.winner.weather != 0.0

    # Preferred item influence (+5)
    pref_res = evaluate_outfit_internal(
        base_ctx, wardrobe_items=wardrobe, preferred_item_ids=[str(_TOP_A)]
    )
    assert pref_res.consumer_result.winner is not None
    assert pref_res.consumer_result.winner.preference == 5.0

    # Represented-but-unused attributes must NOT alter score or winner
    unused_ctx = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(_OWNER_ID)),
        preferences={
            "explicit_style_preferences": {
                "preferred_colors": ["navy", "charcoal"],
                "disliked_colors": ["olive"],
            }
        },
        style_profile={"skin_tone": "warm", "body_type": "athletic"},
        request_context=RequestContext(request_budget_cap=100.0),
        clothing_sizes=[{"category": "tops", "size": "M"}],
    )
    unused_res = evaluate_outfit_internal(unused_ctx, wardrobe_items=wardrobe)
    assert unused_res.consumer_result.winner == base.consumer_result.winner
    assert unused_res.consumer_result.winner.score == base_score


# ---------------------------------------------------------------------------
# 5. Learning Controls & Cutoff Safeguards (Task H)
# ---------------------------------------------------------------------------


def test_learning_disabled_and_cutoff_safeguards() -> None:
    wardrobe = _sample_wardrobe()
    saved_look = SavedLookRecord(
        id=_SAVED_LOOK_1,
        title="Saved",
        look_id="outfit-1",
        source_context="outfit",
        source_run_id=None,
        snapshot={"selectedItemIds": [str(_TOP_A), str(_BOTTOM_A)]},
        created_at=_BEFORE_CUTOFF,
    )
    fb_before = FeedbackEventRecord(
        id=uuid4(),
        user_id=_OWNER_ID,
        target_look_id=None,
        target_saved_look_id=_SAVED_LOOK_1,
        rating="like",
        reason=None,
        idempotency_key="fb-before",
        occurred_at=_BEFORE_CUTOFF,
    )
    fb_after = FeedbackEventRecord(
        id=uuid4(),
        user_id=_OWNER_ID,
        target_look_id=None,
        target_saved_look_id=_SAVED_LOOK_1,
        rating="like",
        reason=None,
        idempotency_key="fb-after",
        occurred_at=_AFTER_CUTOFF,
    )
    wear_before = WearEventRecord(
        id=uuid4(),
        user_id=_OWNER_ID,
        wardrobe_item_id=_TOP_A,
        wear_group_id=_WEAR_GROUP_1,
        worn_at=_BEFORE_CUTOFF,
        idempotency_key="wear-before-1",
        created_at=_BEFORE_CUTOFF,
    )
    wear_before_2 = WearEventRecord(
        id=uuid4(),
        user_id=_OWNER_ID,
        wardrobe_item_id=_BOTTOM_A,
        wear_group_id=_WEAR_GROUP_1,
        worn_at=_BEFORE_CUTOFF,
        idempotency_key="wear-before-2",
        created_at=_BEFORE_CUTOFF,
    )

    # Disabled learning: favorites, feedback, wear suppressed; explicit preferred_item_ids intact
    disabled_ctx = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(_OWNER_ID)),
        learning_controls=LearningControls(enabled=False),
    )
    disabled_res = evaluate_outfit_internal(
        disabled_ctx,
        wardrobe_items=wardrobe,
        preferred_item_ids=[str(_TOP_A)],
        feedback_records=[fb_after],
        saved_look_records=[saved_look],
        wear_records=[wear_before, wear_before_2],
    )
    assert disabled_res.consumer_result.winner is not None
    assert disabled_res.consumer_result.winner.favorite == 0.0
    assert disabled_res.consumer_result.winner.feedback == 0.0
    assert disabled_res.consumer_result.winner.wear == 0.0
    assert disabled_res.consumer_result.winner.preference == 5.0

    # Active cutoff: undated favorites suppressed, pre-cutoff feedback/wear excluded,
    # post-cutoff feedback allowed, identifier-only saved_look_ids excluded fail-closed
    cutoff_ctx = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(_OWNER_ID)),
        learning_controls=LearningControls(enabled=True, cutoff=_CUTOFF),
        saved_look_ids=["outfit-legacy-1"],
    )
    cutoff_res = evaluate_outfit_internal(
        cutoff_ctx,
        wardrobe_items=wardrobe,
        feedback_records=[fb_before, fb_after],
        saved_look_records=[saved_look],
        wear_records=[wear_before, wear_before_2],
    )
    assert cutoff_res.consumer_result.winner is not None
    assert cutoff_res.consumer_result.winner.favorite == 0.0
    assert cutoff_res.consumer_result.winner.feedback > 0.0
    assert cutoff_res.consumer_result.winner.wear == 0.0
    assert (
        "saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps"
        in cutoff_res.consumer_result.limitations
    )


# ---------------------------------------------------------------------------
# 6. Knowledge Boundaries & Dormancy (Tasks I, J, K)
# ---------------------------------------------------------------------------


def test_knowledge_boundaries_and_dormant_gates() -> None:
    ctx_result = ContextBuilder.build(owner=OwnerScope.authenticated(str(_OWNER_ID)))
    queries = (
        *DEFAULT_OUTFIT_QUERIES,
        KnowledgeQuery(domain="accessory", concept="tote-bag"),  # alias -> canvas-tote
        KnowledgeQuery(domain="garment", concept="nonexistent-garment-xyz"),
    )
    res = evaluate_outfit_internal(
        ctx_result,
        wardrobe_items=_sample_wardrobe(),
        queries=queries,
    )
    kr = res.consumer_result.knowledge_result
    by_req = {item.requested_concept: item for item in kr.items}
    assert by_req["dark-denim-jeans"].identity.resolution_kind == "exact"
    assert by_req["tote-bag"].identity.resolution_kind == "narrower"
    assert by_req["nonexistent-garment-xyz"].identity.resolution_kind == "unknown"

    assert all(
        not item.eligibility.gate_active
        and not item.eligibility.receipt_verified
        and not item.eligibility.customer_eligible
        for item in kr.items
    )
    assert by_req["dark-denim-jeans"].eligibility.reason == "missing_trusted_gate"
    assert not by_req["complete-appearance-look"].eligibility.eligible
    assert res.consumer_result.trace.knowledge_consumed_by_evaluator is False

    docs = corpus.load_documents()
    idx = corpus.build_index(docs)
    digest = corpus.content_digest(docs)

    # Snapshot digest mismatch fails closed
    mismatch_kr = KnowledgeResolver.resolve(
        ctx_result,
        decision_task="outfit_recommendation",
        queries=DEFAULT_OUTFIT_QUERIES,
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=TrustedKnowledgeAuthorization(
            domain="outfit",
            purpose="decision_evaluation",
            gate_active=False,
            expected_corpus_digest="f" * 64,
        ),
        snapshot_digest="0" * 64,
    )
    assert all(
        not item.eligibility.gate_active and not item.eligibility.customer_eligible
        for item in mismatch_kr.items
    )

    # Direct TrustedKnowledgeAuthorization construction fails closed
    forged_auth = TrustedKnowledgeAuthorization(
        domain="outfit",
        purpose="decision_evaluation",
        gate_active=True,
        receipt_bundle=None,
    )
    forged_kr = KnowledgeResolver.resolve(
        ctx_result,
        decision_task="outfit_recommendation",
        queries=DEFAULT_OUTFIT_QUERIES,
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=forged_auth,
        snapshot_digest=digest,
    )
    assert any(
        item.eligibility.reason == "unverified_direct_authorization"
        for item in forged_kr.items
    )
    assert all(
        not item.eligibility.gate_active and not item.eligibility.customer_eligible
        for item in forged_kr.items
    )

    # Missing snapshot binding fails closed
    no_digest_kr = KnowledgeResolver.resolve(
        ctx_result,
        decision_task="outfit_recommendation",
        queries=DEFAULT_OUTFIT_QUERIES,
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=None,
        snapshot_digest=None,
    )
    assert all(
        not item.eligibility.gate_active and not item.eligibility.customer_eligible
        for item in no_digest_kr.items
    )

    # All 7 K8-K14 production gates remain dormant
    gates = inspect_guidance_gate_dormancy()
    assert len(gates) == 7
    assert all(not g.active and g.reason == "dormant_fail_closed" for g in gates)


def test_deterministic_tie_breaking_alternatives_and_explicit_clear() -> None:
    # Two identical-scoring tops -> deterministic lexical tie-break and alternatives
    tied_wardrobe = [
        _wardrobe_item(_TOP_B, name="Top B", category="tops", color="navy", material="cotton"),
        _wardrobe_item(_TOP_A, name="Top A", category="tops", color="navy", material="cotton"),
        _wardrobe_item(_BOTTOM_A, name="Bottom A", category="bottoms", color="charcoal", material="cotton"),
    ]
    ctx = ContextBuilder.build(owner=OwnerScope.authenticated(str(_OWNER_ID)))
    res1 = evaluate_outfit_internal(ctx, wardrobe_items=tied_wardrobe)
    res2 = evaluate_outfit_internal(ctx, wardrobe_items=list(reversed(tied_wardrobe)))
    assert res1.consumer_result.winner is not None
    assert res1.consumer_result.winner == res2.consumer_result.winner
    assert res1.consumer_result.winner.top_ids == (str(_TOP_A),)
    assert len(res1.consumer_result.alternatives) == 1
    assert res1.consumer_result.alternatives[0].top_ids == (str(_TOP_B),)

    # Explicit clear (preferred_fits=[] and preferred_occasions=[]) -> neutral 0, no revival
    cleared_ctx = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(_OWNER_ID)),
        preferences={"preferred_fits": [], "preferred_occasions": []},
        style_profile={},
    )
    cleared_res = evaluate_outfit_internal(cleared_ctx, wardrobe_items=_sample_wardrobe())
    assert cleared_res.consumer_result.resolved_fit is None
    assert cleared_res.consumer_result.resolved_occasion is None
    assert cleared_res.consumer_result.resolved_occasions == ()


def test_mismatched_owner_feedback_and_wear_rejected() -> None:
    ctx = ContextBuilder.build(owner=OwnerScope.authenticated(str(_OWNER_ID)))
    foreign_fb = FeedbackEventRecord(
        id=uuid4(),
        user_id=_OTHER_OWNER_ID,
        target_look_id=None,
        target_saved_look_id=_SAVED_LOOK_1,
        rating="like",
        reason=None,
        idempotency_key="foreign-fb",
        occurred_at=_AFTER_CUTOFF,
    )
    with pytest.raises(OwnerIsolationError, match="Owner mismatch in feedback_records"):
        evaluate_outfit_internal(ctx, wardrobe_items=_sample_wardrobe(), feedback_records=[foreign_fb])

    foreign_wear = WearEventRecord(
        id=uuid4(),
        user_id=_OTHER_OWNER_ID,
        wardrobe_item_id=_TOP_A,
        wear_group_id=_WEAR_GROUP_1,
        worn_at=_AFTER_CUTOFF,
        idempotency_key="foreign-wear",
        created_at=_AFTER_CUTOFF,
    )
    with pytest.raises(OwnerIsolationError, match="Owner mismatch in wear_records"):
        evaluate_outfit_internal(ctx, wardrobe_items=_sample_wardrobe(), wear_records=[foreign_wear])
