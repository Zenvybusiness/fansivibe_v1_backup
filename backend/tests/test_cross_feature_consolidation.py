"""Focused tests for Module 4 D1.4E — Cross-Feature Context Integration and Consolidation."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.ai import engine as ai_engine
from app.ai import tools as ai_tools
from app.models.schemas import (
    FaceData,
    ProfilePreferences,
    UserContext,
    WardrobeItem,
)
from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.decision_composition import (
    SharedDecisionSession,
    build_ai_stylist_context_summary,
    build_shared_decision_session,
    evaluate_home_today_look_internal,
    evaluate_outfit_with_provenance,
    recommend_grooming_cards_internal,
    recommend_hairstyle_cards_internal,
    recommend_outfit_cards_internal,
    summarize_consumer_trace,
)
from app.application.discover import GetForYouFeed
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.today import GetTodayLook
from app.application.outfits import _filter_by_explicit_exclusions
from app.data.ffo import corpus
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    CatalogProductRecord,
    SavedLookRecord,
    UserProfileRecord,
    WardrobeItemRecord,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.value_objects import WeatherContext
from app.domain.owner_context import OwnerContext
from app.domain.value_objects import AppearanceProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
_CUTOFF = datetime(2026, 4, 15, 0, 0, tzinfo=timezone.utc)
_BEFORE_CUTOFF = datetime(2026, 4, 10, 0, 0, tzinfo=timezone.utc)
_AFTER_CUTOFF = datetime(2026, 4, 20, 0, 0, tzinfo=timezone.utc)

_OWNER_A = UUID("11111111-1111-1111-1111-111111111111")
_OWNER_B = UUID("22222222-2222-2222-2222-222222222222")


def _wardrobe_item(
    uid: UUID,
    *,
    owner_id: UUID = _OWNER_A,
    name: str,
    category: str,
    color: str,
    material: str = "cotton",
    fit: str = "regular",
    is_favorite: bool = False,
) -> WardrobeItemRecord:
    return WardrobeItemRecord(
        id=uid,
        user_id=owner_id,
        name=name,
        category=category,
        color=color,
        material=material,
        fit=fit,
        is_favorite=is_favorite,
        image_ref=None,
        created_at=_BEFORE_CUTOFF,
        updated_at=_BEFORE_CUTOFF,
    )


def _sample_wardrobe(owner_id: UUID = _OWNER_A) -> list[WardrobeItemRecord]:
    return [
        _wardrobe_item(
            UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa1"),
            owner_id=owner_id,
            name="White Oxford Shirt",
            category="tops",
            color="white",
            fit="slim",
        ),
        _wardrobe_item(
            UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb1"),
            owner_id=owner_id,
            name="Navy Chinos",
            category="bottoms",
            color="navy",
            fit="slim",
        ),
        _wardrobe_item(
            UUID("cccccccc-cccc-cccc-cccc-ccccccccccc1"),
            owner_id=owner_id,
            name="Brown Loafers",
            category="footwear",
            color="brown",
            material="leather",
        ),
    ]


class _FakeWardrobeRepo:
    def __init__(self, items: list[WardrobeItemRecord]) -> None:
        self._items = items

    def get_for_user(self, *, user_id: UUID, page: int = 1, page_size: int = 100, **_kw):
        owned = [i for i in self._items if i.user_id == user_id]
        return owned, len(owned)


class _FakeSavedLookRepo:
    def __init__(self, records: list[SavedLookRecord]) -> None:
        self._records = records

    def list_for_user(self, *, user_id: UUID, page: int = 1, page_size: int = 100):
        return self._records, len(self._records)


class _FakeUserStateRepo:
    def __init__(self, profile: UserProfileRecord | None) -> None:
        self._profile = profile

    def get_profile(self, *, user_id: UUID) -> UserProfileRecord | None:
        if self._profile and self._profile.user_id == user_id:
            return self._profile
        return None


class _FakeEventRepo:
    def list_for_user(self, *, user_id: UUID, **_kw):
        return [], 0


class _FakeEventTypeRepo:
    def get_by_code(self, *, code: str):
        return SimpleNamespace(code=code, label=code.title())


class _FakeProductRepo:
    def __init__(self, records: list[CatalogProductRecord]) -> None:
        self._records = records

    def count_candidates(self, criteria=None) -> int:
        return len(self._records)

    def get_candidates(self, criteria=None, *, sort_order="newest", offset=0, limit=20):
        return tuple(self._records[offset : offset + limit])


def _sample_product_records() -> list[CatalogProductRecord]:
    return [
        CatalogProductRecord(
            id=UUID("33333333-3333-3333-3333-333333333331"),
            title="Classic Navy Blazer",
            brand="Atelier",
            category="outerwear",
            subcategory="blazer",
            price=4500.0,
            currency="INR",
            availability="in_stock",
            image_urls=("https://example.com/blazer.jpg",),
            attributes={
                "color": "navy",
                "material": "wool",
                "fit": "slim",
                "silhouette": "tailored",
                "style_tags": ["classic"],
                "synthetic": True,
            },
            created_at=_NOW,
        ),
        CatalogProductRecord(
            id=UUID("33333333-3333-3333-3333-333333333332"),
            title="Streetwear Oversized Tee",
            brand="Urban",
            category="tops",
            subcategory="t-shirt",
            price=1200.0,
            currency="INR",
            availability="in_stock",
            image_urls=("https://example.com/tee.jpg",),
            attributes={
                "color": "neon green",
                "material": "polyester",
                "fit": "oversized",
                "silhouette": "boxy",
                "style_tags": ["streetwear"],
                "synthetic": True,
            },
            created_at=_NOW,
        ),
    ]


# ---------------------------------------------------------------------------
# Scenario 1 & 2: Cross-feature appearance & preference consistency
# ---------------------------------------------------------------------------


def test_scenario_1_and_2_appearance_and_preference_consistency() -> None:
    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        style_profile={
            "face_shape": "oval",
            "skin_tone": "warm",
            "body_type": "athletic",
            "style_type": "classic",
            "facial_profile": {
                "face_shape": {
                    "value": "oval",
                    "confidence": 0.95,
                    "source": "user",
                    "confirmed": True,
                }
            },
        },
        observations={
            "face_shape": {
                "value": "square",
                "confidence": 0.65,
                "source": "ai",
                "confirmed": False,
            }
        },
        preferences={
            "preferred_occasions": ["office"],
            "preferred_fits": ["slim"],
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "preferredAesthetics": ["classic"],
                "preferredMaterials": ["wool"],
            },
        },
        evaluation_time=_NOW,
    )

    hair_res = session.evaluate_hairstyle()
    groom_res = session.evaluate_grooming(journey="beard")
    prod_repo = _FakeProductRepo(_sample_product_records())
    prod_res = session.evaluate_products(
        RetrieveProductCandidates(prod_repo),
        wardrobe_items=_sample_wardrobe(),
    )
    outfit_res = session.evaluate_outfit(wardrobe_items=_sample_wardrobe())
    summary = build_ai_stylist_context_summary(
        session.base_context_result.context,
        wardrobe_names=[i.name for i in _sample_wardrobe()],
    )

    # Scenario 1: Confirmed face shape 'oval' beats contradictory unconfirmed 'square'
    assert hair_res.legacy_context.appearance.faceShape == "oval"
    assert groom_res.legacy_context.appearance.faceShape == "oval"

    # Scenario 2: Style type & explicit preferences propagate consistently
    assert prod_res.consumer_result.applied_context.style_profile.get("style_type") == "classic"
    assert "navy" in prod_res.consumer_result.applied_context.preferences.preferred_colors
    assert outfit_res.consumer_result.resolved_fit == "slim"
    assert "Preferred colors: Navy." in summary
    assert "Preferred aesthetics: Classic." in summary


# ---------------------------------------------------------------------------
# Scenario 3 & 4: Explicit correction & explicit preference clear
# ---------------------------------------------------------------------------


def test_scenario_3_and_4_explicit_correction_and_clear_propagation() -> None:
    before_session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        style_profile={"face_shape": "round", "style_type": "classic"},
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "preferredAesthetics": ["classic"],
            }
        },
        evaluation_time=_NOW,
    )
    after_session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        style_profile={
            "face_shape": "oval",
            "style_type": "classic",
            "facial_profile": {
                "face_shape": {
                    "value": "oval",
                    "source": "manual_correction",
                    "confirmed": True,
                }
            },
        },
        preferences={
            # Legacy field still present, but structured preference explicitly cleared
            "preferredColors": ["red"],
            "explicit_style_preferences": {
                "preferredColors": [],
                "cleared_fields": ["preferredColors"],
            },
        },
        evaluation_time=_NOW,
    )

    # Old immutable context remains unchanged
    assert before_session.base_context_result.context.appearance.face.face_shape == "round"
    assert before_session.base_context_result.context.preferences.explicit_style_preferences.preferred_colors == ("navy",)

    # New context reflects correction & clear across hairstyle, grooming, AI Stylist
    assert after_session.evaluate_hairstyle().legacy_context.appearance.faceShape == "oval"
    assert after_session.evaluate_grooming().legacy_context.appearance.faceShape == "oval"
    assert after_session.base_context_result.context.preferences.explicit_style_preferences.preferred_colors == ()
    summary = build_ai_stylist_context_summary(after_session.base_context_result.context)
    assert "Preferred colors" not in summary


# ---------------------------------------------------------------------------
# Home Today's Look parity (Task C)
# ---------------------------------------------------------------------------


def test_home_today_look_internal_parity() -> None:
    wardrobe = _sample_wardrobe()
    profile = UserProfileRecord(
        user_id=_OWNER_A,
        display_name="Alex",
        style_profile={"styleType": "classic"},
        preferences={"preferred_occasions": ["office"], "preferredFits": ["slim"]},
        settings={},
        flags={},
        version=1,
    )
    legacy_today = asyncio.run(
        GetTodayLook(
            events=_FakeEventRepo(),
            event_types=_FakeEventTypeRepo(),
            wardrobe_items=_FakeWardrobeRepo(wardrobe),
            user_state=_FakeUserStateRepo(profile),
        )(user_id=_OWNER_A)
    )
    assert legacy_today is not None

    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        style_profile={"style_type": "classic"},
        preferences=profile.preferences,
        evaluation_time=_NOW,
    )
    integrated = evaluate_home_today_look_internal(
        session.base_context_result,
        wardrobe_items=wardrobe,
    )
    assert integrated.recommendation is not None
    assert [c.id for c in integrated.recommendation.components] == [
        c.id for c in legacy_today.components
    ]
    assert integrated.consumer_result.resolved_occasion == legacy_today.occasion


def test_home_today_look_consumes_explicit_color_preference_and_exclusions() -> None:
    wardrobe = [
        _wardrobe_item(UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa2"), name="Navy Shirt", category="tops", color="navy"),
        _wardrobe_item(UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa3"), name="White Shirt", category="tops", color="white"),
        _wardrobe_item(UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb2"), name="Beige Chinos", category="bottoms", color="beige"),
        _wardrobe_item(UUID("cccccccc-cccc-cccc-cccc-ccccccccccc2"), name="Canvas Sneakers", category="footwear", color="white", material="canvas"),
        _wardrobe_item(UUID("dddddddd-dddd-dddd-dddd-ddddddddddd2"), name="Denim Jacket", category="outerwear", color="blue", material="denim"),
    ]

    def recommend(style_preferences: dict):
        profile = UserProfileRecord(
            user_id=_OWNER_A, display_name="Alex", style_profile={},
            preferences={"explicit_style_preferences": style_preferences},
            settings={}, flags={}, version=1,
        )
        return asyncio.run(GetTodayLook(
            events=_FakeEventRepo(), event_types=_FakeEventTypeRepo(),
            wardrobe_items=_FakeWardrobeRepo(wardrobe),
            user_state=_FakeUserStateRepo(profile),
        )(user_id=_OWNER_A))

    navy = recommend({"preferredColors": ["navy"], "excludedGarmentCategories": ["outerwear"]})
    white = recommend({"preferredColors": ["white"], "excludedGarmentCategories": ["outerwear"]})
    baseline = recommend({"excludedGarmentCategories": ["outerwear"]})
    disliked_navy = recommend({"dislikedColors": ["navy"], "excludedGarmentCategories": ["outerwear"]})
    assert navy is not None and white is not None
    assert "Navy Shirt" in {item.name for item in navy.components}
    assert "White Shirt" in {item.name for item in white.components}
    assert "Denim Jacket" not in {item.name for item in navy.components + white.components}
    assert baseline is not None and disliked_navy is not None
    assert [item.id for item in baseline.components] == [item.id for item in disliked_navy.components]


def test_owned_outfit_filter_keeps_disliked_color_but_enforces_explicit_exclusions() -> None:
    from app.domain.style_preferences import ExplicitStylePreferences

    items = [
        SimpleNamespace(id="disliked-red", category="tops", material="cotton", color="red"),
        SimpleNamespace(id="excluded-category", category="outerwear", material="cotton", color="white"),
        SimpleNamespace(id="excluded-material", category="footwear", material="leather", color="brown"),
        SimpleNamespace(id="excluded-color", category="tops", material="cotton", color="olive"),
    ]
    explicit = ExplicitStylePreferences.from_preferences({"explicit_style_preferences": {
        "dislikedColors": ["red"],
        "excludedColors": ["olive"],
        "excludedGarmentCategories": ["outerwear"],
        "excludedMaterials": ["leather"],
    }})
    filtered = _filter_by_explicit_exclusions(items, explicit)
    assert [item.id for item in filtered] == ["disliked-red"]
    assert _filter_by_explicit_exclusions(items, explicit, excluded_item_ids=("disliked-red",)) == []


# ---------------------------------------------------------------------------
# Discovery Look Feed parity & Learning / Cutoff / Owner isolation (Tasks D, K, N)
# ---------------------------------------------------------------------------


def test_discovery_look_feed_parity_and_learning_cutoff() -> None:
    ks = CatalogKnowledgeSource()
    saved = [
        SavedLookRecord(
            id=uuid4(),
            look_id="textured_quiff",
            title="Textured Quiff",
            snapshot={},
            source_run_id=None,
            created_at=_AFTER_CUTOFF,
            source_context="hairstyle",
        ),
        SavedLookRecord(
            id=uuid4(),
            look_id="classic_stubble",
            title="Classic Stubble",
            snapshot={},
            source_run_id=None,
            created_at=_BEFORE_CUTOFF,
            source_context="grooming",
        ),
    ]
    profile = UserProfileRecord(
        user_id=_OWNER_A,
        display_name="Alex",
        style_profile={},
        preferences={
            "behavioral_learning": {
                "enabled": True,
                "cutoff_at": _CUTOFF.isoformat(),
            }
        },
        settings={},
        flags={},
        version=1,
    )
    legacy_items, legacy_cursor, legacy_more, legacy_pers = GetForYouFeed(
        knowledge=ks,
        saved_looks=_FakeSavedLookRepo(saved),
        user_state=_FakeUserStateRepo(profile),
    )(user_id=_OWNER_A)

    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        learning_controls=LearningControls(enabled=True, cutoff=_CUTOFF),
        evaluation_time=_NOW,
    )
    integrated = session.evaluate_look_feed(saved_look_records=saved)

    assert integrated.personalized is legacy_pers is True
    assert list(integrated.items) == legacy_items
    assert integrated.next_cursor == legacy_cursor
    assert integrated.has_more == legacy_more
    assert integrated.consumer_result.preferred_codes == frozenset({"textured_quiff"})

    # Scenario 5: Learning disabled -> no personalization boost, explicit prefs preserved
    disabled_session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        learning_controls=LearningControls(enabled=False),
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
        evaluation_time=_NOW,
    )
    disabled_feed = disabled_session.evaluate_look_feed(saved_look_records=saved)
    assert disabled_feed.personalized is False
    assert disabled_session.base_context_result.context.preferences.explicit_style_preferences.preferred_colors == ("navy",)


# ---------------------------------------------------------------------------
# AI Stylist Context Summary & Deterministic Tool Parity (Tasks E & F)
# ---------------------------------------------------------------------------


def test_ai_stylist_context_summary_and_tool_parity() -> None:
    user_ctx = UserContext(
        face=FaceData(
            faceShape="oval",
            skinTone="warm",
            bodyType="athletic",
            styleType="classic",
        ),
        profilePreferences=ProfilePreferences(
            preferredAesthetics=["classic"],
            preferredColors=["navy"],
        ),
        wardrobe=[
            WardrobeItem(id="1", name="White Oxford Shirt", category="tops", color="white"),
            WardrobeItem(id="2", name="Navy Chinos", category="bottoms", color="navy"),
        ],
        savedLooks=["textured_quiff"],
        _owner_context=OwnerContext(
            min_budget=1000.0,
            max_budget=5000.0,
            budget_currency="INR",
            daily_styling_minutes=10,
        ),
    )
    legacy_summary = ai_engine._context_summary(user_ctx)
    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        legacy_appearance=AppearanceProfile(
            faceShape="oval",
            skinTone="warm",
            bodyType="athletic",
            styleType="classic",
        ),
        preferences={
            "explicit_style_preferences": {
                "preferredAesthetics": ["classic"],
                "preferredColors": ["navy"],
            },
            "min_budget": 1000.0,
            "max_budget": 5000.0,
            "budget_currency": "INR",
            "daily_styling_minutes": 10,
        },
        saved_look_ids=["textured_quiff"],
        evaluation_time=_NOW,
    )
    integrated_summary = build_ai_stylist_context_summary(
        session.base_context_result.context,
        wardrobe_names=[w.name for w in user_ctx.wardrobe],
        saved_looks=user_ctx.savedLooks,
    )
    assert "Face/analysis: oval, classic." in integrated_summary
    assert "Preferred aesthetics: Classic. Preferred colors: Navy." in integrated_summary
    assert "Wardrobe: White Oxford Shirt, Navy Chinos." in integrated_summary
    assert "Saved looks: textured_quiff." in integrated_summary
    assert "Daily styling: 10 minutes per day." in integrated_summary
    assert "Preferred aesthetics: Classic. Preferred colors: Navy." in legacy_summary

    # Deterministic tool parity: hairstyle & grooming cards
    ks = CatalogKnowledgeSource()
    legacy_hair_cards = ai_tools.recommend_hairstyle(user_ctx, knowledge=ks)
    int_hair_cards, _ = recommend_hairstyle_cards_internal(
        session.base_context_result, operational_source=ks
    )
    assert [(c.title, c.score) for c in int_hair_cards] == [
        (c.title, c.score) for c in legacy_hair_cards
    ]

    legacy_groom_cards = ai_tools.recommend_grooming(user_ctx, knowledge=ks)
    int_groom_cards, _ = recommend_grooming_cards_internal(
        session.base_context_result, operational_source=ks
    )
    assert [(c.title, c.score) for c in int_groom_cards] == [
        (c.title, c.score) for c in legacy_groom_cards
    ]

    legacy_outfit_cards, legacy_oi = ai_tools.derive_canonical_outfit_recommendation(
        "office",
        UserContext(
            face=FaceData(
                faceShape="oval",
                skinTone="warm",
                bodyType="athletic",
                styleType="classic",
            ),
            wardrobe=[
                WardrobeItem(
                    id=str(w.id),
                    name=w.name,
                    category=w.category,
                    color=w.color,
                    fit=w.fit,
                    material=w.material,
                    season=w.seasons[0] if getattr(w, "seasons", None) else None,
                    formality=getattr(w, "formality_level", None),
                )
                for w in _sample_wardrobe()
            ],
        ),
    )
    outfit_cards, oi, _ = recommend_outfit_cards_internal(
        session.base_context_result,
        wardrobe_items=_sample_wardrobe(),
        explicit_occasion="office",
        operational_source=ks,
    )
    assert len(outfit_cards) == len(legacy_outfit_cards) == 1
    assert outfit_cards[0].title == legacy_outfit_cards[0].title
    assert outfit_cards[0].score == legacy_outfit_cards[0].score
    assert outfit_cards[0].items == legacy_outfit_cards[0].items
    assert oi is not None and legacy_oi is not None
    assert oi.selectedItemIds == legacy_oi.selectedItemIds
    assert oi.matchScore == legacy_oi.matchScore
    assert oi.occasion == legacy_oi.occasion
    assert oi.status == legacy_oi.status == "success"


# ---------------------------------------------------------------------------
# Scenario 6: Provenance safeguard on preferred_item_ids (Task K)
# ---------------------------------------------------------------------------


def test_scenario_6_preferred_item_ids_provenance_safeguard() -> None:
    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        learning_controls=LearningControls(enabled=True, cutoff=_CUTOFF),
        evaluation_time=_NOW,
    )
    # Caller claims source="explicit" without verified user_request provenance -> restricted under cutoff
    res = evaluate_outfit_with_provenance(
        session.base_context_result,
        wardrobe_items=_sample_wardrobe(),
        preferred_item_ids=["aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa1"],
        preferred_item_ids_source="explicit",
        preferred_item_ids_provenance="unverified",
    )
    assert (
        "saved_outfit_preferred_item_ids_excluded_under_active_e7c_cutoff_without_timestamps"
        in res.consumer_result.limitations
    )


# ---------------------------------------------------------------------------
# Scenario 7 & 8: Temporary occasion isolation & Budget discrepancy (Tasks J & L)
# ---------------------------------------------------------------------------


def test_scenario_7_and_8_temporary_context_isolation_and_budget() -> None:
    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        preferences={
            "preferred_occasions": ["office"],
            "min_budget": 1000.0,
            "max_budget": 5000.0,
            "budget_currency": "INR",
        },
        evaluation_time=_NOW,
    )
    req_date = RequestContext(occasion="date", request_budget_cap=2000.0)
    req_casual = RequestContext(occasion="casual")

    res_date = session.evaluate_outfit(
        wardrobe_items=_sample_wardrobe(), request_context=req_date
    )
    res_casual = session.evaluate_outfit(
        wardrobe_items=_sample_wardrobe(), request_context=req_casual
    )

    assert res_date.consumer_result.resolved_occasion == "date"
    assert res_casual.consumer_result.resolved_occasion == "casual"
    # Persistent profile unchanged
    assert session.base_context_result.context.preferences.preferred_occasions == ("office",)
    assert session.base_context_result.context.request.occasion is None
    assert session.base_context_result.context.lifestyle.owner_context.max_budget == 5000.0


# ---------------------------------------------------------------------------
# Scenario 9, 10, 11, 12: Owner isolation, Knowledge restrictions, Sparse, Reproducibility
# ---------------------------------------------------------------------------


def test_scenario_9_10_11_12_isolation_knowledge_sparse_reproducibility() -> None:
    # Scenario 9: Owner B records rejected in Owner A session; Guest rejects persisted records
    session_a = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        evaluation_time=_NOW,
    )
    foreign_saved = [
        SimpleNamespace(
            id=uuid4(),
            user_id=_OWNER_B,
            look_id="textured_quiff",
            title="Textured Quiff",
            snapshot={},
            source_run_id=None,
            created_at=_AFTER_CUTOFF,
            source_context="hairstyle",
        )
    ]
    with pytest.raises(OwnerIsolationError):
        session_a.evaluate_look_feed(saved_look_records=foreign_saved)

    guest_session = build_shared_decision_session(
        owner=OwnerScope.guest(session_id="guest-1"),
        evaluation_time=_NOW,
    )
    with pytest.raises(OwnerIsolationError):
        guest_session.evaluate_look_feed(saved_look_records=foreign_saved)

    # Scenario 10: Draft FFO knowledge remains ineligible & unconsumed; K8-K14 gates dormant
    hair_res = session_a.evaluate_hairstyle()
    assert not any(e.consumed_by_evaluator for e in hair_res.trace.knowledge_entries)
    assert not any(
        e.eligible and e.source == "ffo_corpus" for e in hair_res.knowledge_result.trace
    )
    gates = inspect_guidance_gate_dormancy()
    assert len(gates) == 7
    assert all(not g.active for g in gates)

    # Scenario 11: Sparse profile does not fabricate appearance or preference facts
    sparse_summary = build_ai_stylist_context_summary(
        guest_session.base_context_result.context
    )
    assert "Face/analysis" not in sparse_summary
    assert "Wardrobe: empty." in sparse_summary

    # Scenario 12: Reproducibility & Cross-feature trace consolidation (Task O)
    trace_hair = summarize_consumer_trace("AI Stylist", session_a.base_context_result, hair_res)
    feed_res = session_a.evaluate_look_feed()
    trace_feed = summarize_consumer_trace(
        "Discovery", session_a.base_context_result, feed_res.consumer_result
    )
    assert trace_hair.knowledge_consumed_by_evaluator is False
    assert trace_feed.knowledge_consumed_by_evaluator is False
    assert trace_hair.resolution_trace_field_count == trace_feed.resolution_trace_field_count

    # Authoritative corpus integrity
    assert len(corpus.load_documents()) == 489


def test_task_request_trace_reisolation_and_weather_freshness() -> None:
    """D1.5 Task D: for_task_request strips stale request.* traces and recomputes weather freshness."""
    stale_weather = WeatherContext(
        temperature_c=18.0,
        apparent_temperature_c=17.0,
        weather_code=61,
        condition_code="rain",
        condition_text="Light rain",
        retrieved_at=_NOW - timedelta(hours=3),
        forecast_timestamp=_NOW - timedelta(hours=3),
    )
    fresh_weather = WeatherContext(
        temperature_c=22.0,
        apparent_temperature_c=22.0,
        weather_code=0,
        condition_code="clear",
        condition_text="Clear sky",
        retrieved_at=_NOW - timedelta(minutes=5),
        forecast_timestamp=_NOW - timedelta(minutes=5),
    )
    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(_OWNER_A)),
        request_context=RequestContext(
            occasion="office",
            weather=stale_weather,
            activity="commute",
        ),
        evaluation_time=_NOW,
        weather_max_age_seconds=1800,
    )
    assert session.base_context_result.trace.fields["request.weather"].is_stale is True
    assert session.base_context_result.trace.fields["request.occasion"].selected_value == "office"
    assert session.base_context_result.trace.fields["request.activity"].selected_value == "commute"

    # Switch to a new task request with fresh weather and different occasion/budget
    rebound = session.for_task_request(
        RequestContext(
            occasion="date",
            weather=fresh_weather,
            request_budget_cap=2000.0,
        )
    )
    assert rebound.trace.fields["request.weather"].is_stale is False
    assert rebound.trace.fields["request.weather"].selected_value == "clear"
    assert rebound.trace.fields["request.occasion"].selected_value == "date"
    assert rebound.trace.fields["request.request_budget_cap"].selected_value == 2000.0
    assert "request.activity" not in rebound.trace.fields

    # Switch to a task request with no weather at all -> old request.weather must not leak
    no_weather_rebound = session.for_task_request(RequestContext(occasion="casual"))
    assert "request.weather" not in no_weather_rebound.trace.fields
    assert no_weather_rebound.trace.fields["request.occasion"].selected_value == "casual"

    # Base session remains untouched
    assert session.base_context_result.trace.fields["request.weather"].is_stale is True
    assert session.base_context_result.trace.fields["request.occasion"].selected_value == "office"
