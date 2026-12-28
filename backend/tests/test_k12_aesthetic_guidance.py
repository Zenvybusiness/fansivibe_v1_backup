from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import aesthetic_guidance as api
from app.application import aesthetic_guidance as guidance
from app.application import aesthetic_intelligence as k12
from app.application.candidate_retrieval import CandidateRetrievalResult, ProductCandidate
from app.domain.services.ffo_bridge import ProductFfoBridgeResult
from app.application.for_you import PersonalizeForYou
from app.data.ffo import corpus
from app.domain.ports.repositories import (
    CatalogProductRecord,
    SavedLookRecord,
    UserProfileRecord,
    WardrobeItemRecord,
)
from app.domain.services.vibe_mapping import resolve_effective_fit, resolve_effective_occasions, resolve_vibe_attributes
from app.infrastructure.db.session import get_db
from app.main import app

INDEX = corpus.build_index(corpus.load_documents())
GATE = k12.AestheticKnowledgeEligibility(synthetic_internal=True)
OWNER = "/v1/analysis/aesthetic/guidance/v1"
GUEST = OWNER + "/ephemeral"
ALICE = UUID(int=1)
BOB = UUID(int=2)
NOW = datetime.now(timezone.utc)


def _wardrobe_item(item_id=None, category="tops", user_id=ALICE, **kwargs) -> WardrobeItemRecord:
    return WardrobeItemRecord(
        id=item_id or uuid4(),
        user_id=user_id,
        name=kwargs.pop("name", f"{category} item"),
        category=category,
        color=kwargs.pop("color", "white"),
        material=kwargs.pop("material", "cotton"),
        is_favorite=False,
        image_ref=None,
        created_at=NOW,
        updated_at=NOW,
        fit=kwargs.pop("fit", None),
        fit_confidence=kwargs.pop("fit_confidence", None),
    )


def _catalog_product(pid=None, **kwargs) -> CatalogProductRecord:
    attrs = dict(kwargs.pop("attributes", {"construction": "tailored"}))
    if "style_tags" in kwargs:
        attrs["style_tags"] = list(kwargs.pop("style_tags"))
    else:
        attrs.setdefault("style_tags", ["classic"])
    for k in ("color", "material", "fit", "silhouette"):
        if k in kwargs:
            attrs[k] = kwargs.pop(k)
    return CatalogProductRecord(
        id=pid or uuid4(),
        title=kwargs.pop("title", "Tailored Wool Blazer"),
        brand="Atelier",
        category=kwargs.pop("category", "outerwear"),
        subcategory=kwargs.pop("subcategory", "blazer"),
        price=kwargs.pop("price", 120.0),
        currency=kwargs.pop("currency", "USD"),
        availability=kwargs.pop("availability", True),
        attributes=attrs,
    )


def _profile(user_id=ALICE, preferences=None, style_profile=None) -> UserProfileRecord:
    return UserProfileRecord(
        user_id=user_id,
        display_name="Owner",
        style_profile=style_profile or {},
        preferences=preferences or {},
        settings={},
        flags={},
        version=1,
    )


class _FakeOwners:
    def __init__(self, profiles: dict[UUID, UserProfileRecord]):
        self.profiles = profiles
        self.writes = 0

    def get_profile(self, *, user_id: UUID):
        return self.profiles.get(user_id)


class _FakeWardrobe:
    def __init__(self, items: list[WardrobeItemRecord], total: int | None = None):
        self.items = items
        self.total = total

    def get_for_user(self, *, user_id: UUID, page: int = 1, page_size: int = 100):
        owned = [i for i in self.items if i.user_id == user_id]
        return owned, (self.total if self.total is not None else len(owned))


class _FakeSavedLooks:
    def __init__(self, looks: dict[UUID, tuple[UUID, SavedLookRecord]]):
        self.looks = looks

    def get_by_id(self, *, look_id: UUID, user_id: UUID):
        entry = self.looks.get(look_id)
        if entry and entry[0] == user_id:
            return entry[1]
        return None


class _FakeCatalog:
    def __init__(self, products: dict[UUID, CatalogProductRecord]):
        self.products = products

    def get_by_id(self, product_id: UUID):
        return self.products.get(product_id)

    def get_products_by_ids(self, ids: list[UUID]):
        return [self.products[i] for i in ids if i in self.products]


@pytest.fixture
def api_env():
    alice_top = _wardrobe_item(category="tops", name="White Shirt", color="white", fit="relaxed")
    alice_bot = _wardrobe_item(category="bottoms", name="Charcoal Trousers", color="charcoal", fit="relaxed")
    bob_top = _wardrobe_item(category="tops", user_id=BOB, name="Bob Shirt", color="black")
    cat_blazer = _catalog_product(title="Navy Blazer", category="outerwear", subcategory="blazer", color="navy", price=180.0, currency="USD")
    alice_look_id = uuid4()
    bob_look_id = uuid4()
    alice_look = SavedLookRecord(
        id=alice_look_id,
        look_id="look-alice-1",
        title="Saved Minimalist Look",
        snapshot={
            "items": [
                {"item_id": str(alice_top.id), "source": "wardrobe", "role": "top", "title": "White Shirt", "category": "tops", "color": "white"},
                {"item_id": str(cat_blazer.id), "source": "catalog", "role": "outer_layer", "title": "Navy Blazer", "category": "outerwear", "color": "navy", "price": 180.0, "currency": "USD"},
            ],
        },
        source_run_id=None,
        created_at=NOW,
    )
    bob_look = SavedLookRecord(id=bob_look_id, look_id="look-bob-1", title="Bob Look", snapshot={"items": []}, source_run_id=None, created_at=NOW)

    owners = _FakeOwners({
        ALICE: _profile(ALICE, preferences={
            "explicit_style_preferences": {
                "preferredAesthetics": ["minimalist", "classic"],
                "dislikedAesthetics": ["punk"],
            },
            "preferredFits": ["relaxed"],
        }),
        BOB: _profile(BOB, preferences={"explicit_style_preferences": {"preferredAesthetics": ["grunge"]}}),
    })
    wardrobe = _FakeWardrobe([alice_top, alice_bot, bob_top])
    saved_looks = _FakeSavedLooks({alice_look_id: (ALICE, alice_look), bob_look_id: (BOB, bob_look)})
    catalog = _FakeCatalog({cat_blazer.id: cat_blazer})

    state = {"user": ALICE, "gate": GATE}
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_current_user_id] = lambda: state["user"]
    app.dependency_overrides[ephemeral_rate_limit] = lambda: None
    app.dependency_overrides[api.get_aesthetic_guidance_gate] = lambda: state["gate"]
    app.dependency_overrides[api.get_aesthetic_guidance_owner_repository] = lambda: owners
    app.dependency_overrides[api.get_aesthetic_guidance_wardrobe_repository] = lambda: wardrobe
    app.dependency_overrides[api.get_aesthetic_guidance_saved_look_repository] = lambda: saved_looks
    app.dependency_overrides[api.get_aesthetic_guidance_catalog_repository] = lambda: catalog
    yield SimpleNamespace(
        client=TestClient(app),
        state=state,
        alice_top=alice_top,
        alice_bot=alice_bot,
        bob_top=bob_top,
        cat_blazer=cat_blazer,
        alice_look=alice_look,
        bob_look=bob_look,
        owners=owners,
        wardrobe=wardrobe,
    )
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# 1. Eligibility & API Security / Authoritative Resolution
# ---------------------------------------------------------------------------


def test_default_knowledge_unavailable_503_and_request_flags_rejected(api_env) -> None:
    api_env.state["gate"] = None
    res_owner = api_env.client.post(OWNER, json={
        "operation": "evaluate",
        "purpose": "outfit_evaluation",
        "items": [{"item_id": "t1", "category": "tops", "color": "white"}],
    })
    assert res_owner.status_code == 503
    assert res_owner.headers.get("cache-control") == "no-store"
    body = res_owner.json()
    assert body["overall_status"] == "knowledge_unavailable"
    assert body["eligibility_state"]["customer_eligible"] is False

    res_guest = api_env.client.post(GUEST, json={
        "operation": "evaluate",
        "purpose": "outfit_evaluation",
        "items": [{"item_id": "t1", "category": "tops", "color": "white"}],
    })
    assert res_guest.status_code == 503

    # Request flags cannot activate internal eligibility or override owner_id
    api_env.state["gate"] = GATE
    for bad_payload in (
        {"operation": "evaluate", "customer_eligible": True},
        {"operation": "evaluate", "synthetic_internal": True},
        {"operation": "evaluate", "owner_id": str(BOB)},
        {"operation": "evaluate", "items": [{"item_id": "x", "source": "wardrobe"}]},
    ):
        r = api_env.client.post(OWNER, json=bad_payload)
        assert r.status_code == 422


def test_authenticated_and_guest_evaluation_and_cross_owner_isolation(api_env) -> None:
    # Authenticated owner with wardrobe + catalog reference
    r_auth = api_env.client.post(OWNER, json={
        "operation": "evaluate",
        "purpose": "outfit_evaluation",
        "record_references": [
            {"kind": "wardrobe", "record_id": str(api_env.alice_top.id)},
            {"kind": "wardrobe", "record_id": str(api_env.alice_bot.id)},
            {"kind": "catalog", "record_id": str(api_env.cat_blazer.id)},
        ],
    })
    assert r_auth.status_code == 200
    data = r_auth.json()
    assert data["contract_version"] == "k12.3.v1"
    assert data["evaluation_version"] == "k12.2.v1"
    assert data["overall_status"] == "supported_with_conditions"
    identities = {i["item_id"]: i for i in data["evaluated_item_identities"]}
    assert identities[str(api_env.alice_top.id)]["ownership_state"] == "verified_owned"
    assert identities[str(api_env.alice_top.id)]["price"] is None
    assert identities[str(api_env.cat_blazer.id)]["ownership_state"] == "catalog"
    assert identities[str(api_env.cat_blazer.id)]["price"] == 180.0
    assert data["learning_and_persistence_boundaries"]["writes"] == 0
    assert api_env.owners.writes == 0

    # Saved look reference does not impose owned_only
    r_look = api_env.client.post(OWNER, json={
        "operation": "evaluate",
        "purpose": "outfit_evaluation",
        "record_references": [{"kind": "saved_look", "record_id": str(api_env.alice_look.id)}],
    })
    assert r_look.status_code == 200
    assert r_look.json()["overall_status"] in {"supported_with_conditions", "needs_information"}

    # Cross-owner wardrobe & saved-look rejected with 404
    assert api_env.client.post(OWNER, json={
        "operation": "evaluate",
        "record_references": [{"kind": "wardrobe", "record_id": str(api_env.bob_top.id)}],
    }).status_code == 404
    assert api_env.client.post(OWNER, json={
        "operation": "evaluate",
        "record_references": [{"kind": "saved_look", "record_id": str(api_env.bob_look.id)}],
    }).status_code == 404

    # Guest evaluation with catalog + temporary items works
    r_guest = api_env.client.post(GUEST, json={
        "operation": "evaluate",
        "purpose": "outfit_evaluation",
        "record_references": [{"kind": "catalog", "record_id": str(api_env.cat_blazer.id)}],
        "items": [{"item_id": "g1", "category": "bottoms", "subcategory": "trousers", "role": "bottom", "color": "charcoal", "owned": True, "source": "temporary"}],
        "temporary_preferences": {"preferred_aesthetics": ["classic"], "desired_expression": "polished"},
    })
    assert r_guest.status_code == 200
    g_data = r_guest.json()
    g_ids = {i["item_id"]: i for i in g_data["evaluated_item_identities"]}
    assert g_ids["g1"]["ownership_state"] == "self_reported_owned"

    # Guest private reference rejected with 404
    assert api_env.client.post(GUEST, json={
        "operation": "evaluate",
        "record_references": [{"kind": "wardrobe", "record_id": str(api_env.alice_top.id)}],
    }).status_code == 404
    assert api_env.client.post(GUEST, json={
        "operation": "evaluate",
        "record_references": [{"kind": "saved_look", "record_id": str(api_env.alice_look.id)}],
    }).status_code == 404


# ---------------------------------------------------------------------------
# 2. Alternatives, Practical Boundaries, and Temporary Interactions
# ---------------------------------------------------------------------------


def test_alternatives_pinned_budget_and_interaction_operations(api_env) -> None:
    base_eval = {
        "operation": "evaluate",
        "purpose": "alternative_comparison",
        "record_references": [
            {"kind": "wardrobe", "record_id": str(api_env.alice_top.id)},
            {"kind": "wardrobe", "record_id": str(api_env.alice_bot.id)},
        ],
        "pinned_item_ids": [str(api_env.alice_top.id)],
        "transformation_direction": "more-polished",
    }

    # Pinned garment protection
    r_pin = api_env.client.post(OWNER, json={
        "operation": "alternative",
        "evaluation": base_eval,
        "alternatives": [{
            "alternative_id": "rm-pin",
            "kind": "replace",
            "replaces_item_id": str(api_env.alice_top.id),
            "item": {"item_id": "new-top", "category": "tops", "role": "top", "color": "navy", "owned": True},
        }],
    })
    assert r_pin.status_code == 200
    assert r_pin.json()["overall_status"] == "no_alternative"
    assert r_pin.json()["actual_alternative_evaluations"][0]["status"] == "conflict"

    # No-purchase & zero-budget block catalog purchase
    r_nobuy = api_env.client.post(OWNER, json={
        "operation": "alternative",
        "evaluation": {**base_eval, "no_purchase": True},
        "alternatives": [{
            "alternative_id": "buy-blazer",
            "kind": "add",
            "record_reference": {"kind": "catalog", "record_id": str(api_env.cat_blazer.id)},
            "requires_purchase": True,
        }],
    })
    assert r_nobuy.status_code == 200
    assert r_nobuy.json()["actual_alternative_evaluations"][0]["status"] == "blocked"

    r_zero = api_env.client.post(OWNER, json={
        "operation": "alternative",
        "evaluation": {**base_eval, "max_budget": 0.0, "budget_currency": "USD"},
        "alternatives": [{
            "alternative_id": "buy-blazer",
            "kind": "add",
            "record_reference": {"kind": "catalog", "record_id": str(api_env.cat_blazer.id)},
            "requires_purchase": True,
        }],
    })
    assert r_zero.status_code == 200
    assert r_zero.json()["actual_alternative_evaluations"][0]["status"] == "blocked"

    # Currency mismatch
    r_curr = api_env.client.post(OWNER, json={
        "operation": "alternative",
        "evaluation": {**base_eval, "max_budget": 500.0, "budget_currency": "INR"},
        "alternatives": [{
            "alternative_id": "buy-blazer",
            "kind": "add",
            "record_reference": {"kind": "catalog", "record_id": str(api_env.cat_blazer.id)},
            "requires_purchase": True,
        }],
    })
    assert r_curr.status_code == 200
    assert r_curr.json()["actual_alternative_evaluations"][0]["status"] == "conflict"

    # Temporary answer & invalid answer
    eval_with_q = {
        "operation": "evaluate",
        "purpose": "desired_expression",
        "items": [{"item_id": "t1", "category": "tops", "role": "top", "color": "black"}],
        "desired_expression": "relaxed",
    }
    r_q = api_env.client.post(OWNER, json=eval_with_q)
    assert r_q.status_code == 200
    q_ids = [q["question_id"] for q in r_q.json()["clarification_questions"]]
    assert q_ids

    q0 = next(q for q in r_q.json()["clarification_questions"] if q["options"])
    r_ans = api_env.client.post(OWNER, json={
        "operation": "answer",
        "evaluation": eval_with_q,
        "question_id": q0["question_id"],
        "answer": q0["options"][0],
    })
    assert r_ans.status_code == 200

    r_bad_ans = api_env.client.post(OWNER, json={
        "operation": "answer",
        "evaluation": eval_with_q,
        "question_id": q0["question_id"],
        "answer": "invalid_option_xyz",
    })
    assert r_bad_ans.status_code == 422

    # Temporary correction & protected-field rejection
    r_corr = api_env.client.post(OWNER, json={
        "operation": "correct",
        "evaluation": eval_with_q,
        "item_id": "t1",
        "corrections": {"material": "linen", "fit": "relaxed"},
    })
    assert r_corr.status_code == 200
    assert r_corr.json()["evaluated_item_identities"][0]["material"] == "linen"

    r_bad_corr = api_env.client.post(OWNER, json={
        "operation": "correct",
        "evaluation": eval_with_q,
        "item_id": "t1",
        "corrections": {"owned": True},
    })
    assert r_bad_corr.status_code == 422


# ---------------------------------------------------------------------------
# 3. Feature Adapters & Semantic Intent Resolution
# ---------------------------------------------------------------------------


def test_all_feature_adapters_and_intent_distinctions() -> None:
    w_top = _wardrobe_item(category="tops", name="White Shirt", color="white", fit="relaxed")
    w_bot = _wardrobe_item(category="bottoms", name="Wide Trousers", color="charcoal", fit="relaxed")
    prof = _profile(preferences={"preferredAesthetics": ["minimalist"], "dislikedAesthetics": ["punk"]})
    wardrobe = [w_top, w_bot]

    # 1. Today's Look
    r_today = guidance.evaluate_today(
        SimpleNamespace(components=[SimpleNamespace(id=w_top.id), SimpleNamespace(id=w_bot.id)], occasion="daily", pinned_item_ids=[str(w_top.id)]),
        wardrobe=wardrobe, profile=prof, knowledge_eligibility=GATE, evaluation_index=INDEX,
    )
    assert r_today.overall_status == "supported_with_conditions"

    # 2. Discovery
    r_disc = guidance.evaluate_discovery([w_top], profile=prof, wardrobe=wardrobe, knowledge_eligibility=GATE, evaluation_index=INDEX)
    assert r_disc.evaluation_purpose == "garment_evaluation"

    # 3. Complete Looks
    r_cl = guidance.evaluate_complete_look(
        SimpleNamespace(slots={"top": {"item_id": "c1", "source": "catalog", "category": "tops", "color": "white", "price": 40.0, "currency": "USD"}}, target_aesthetic="minimalist"),
        profile=prof, wardrobe=wardrobe, knowledge_eligibility=GATE, evaluation_index=INDEX,
    )
    assert r_cl.overall_status in {"supported_with_conditions", "needs_information"}

    # 4. Dream Outfit (illustrative only)
    r_dream = guidance.evaluate_dream_outfit(
        [{"item_id": "d1", "category": "tops", "role": "top", "color": "ivory", "owned": True, "price": 999.0}],
        profile=prof, knowledge_eligibility=GATE, evaluation_index=INDEX,
    )
    assert r_dream.evaluated_item_identities[0]["ownership_state"] == "illustrative"
    assert r_dream.evaluated_item_identities[0]["price"] is None

    # 5. AI Stylist
    r_ai = guidance.evaluate_ai_stylist(
        SimpleNamespace(components=[{"item_id": "s1", "category": "tops", "role": "top", "color": "navy"}], selected_occasion="work"),
        structured_intent={"desired_expression": "polished"}, profile=prof, wardrobe=wardrobe, knowledge_eligibility=GATE, evaluation_index=INDEX,
    )
    assert r_ai.desired_expression_findings

    # 6. Outfit Builder
    r_ob = guidance.evaluate_outfit_builder(
        SimpleNamespace(components=[{"item_id": "o1", "category": "tops", "role": "top", "color": "white"}]),
        profile=prof, wardrobe=wardrobe, knowledge_eligibility=GATE, evaluation_index=INDEX,
    )
    assert r_ob.overall_status in {"supported_with_conditions", "needs_information"}

    # 7. Wardrobe item
    r_ward = guidance.evaluate_wardrobe_item(w_top, profile=prof, wardrobe=wardrobe, knowledge_eligibility=GATE, evaluation_index=INDEX)
    assert r_ward.evaluated_item_identities[0]["ownership_state"] == "verified_owned"

    # 8. Saved look
    r_saved = guidance.evaluate_saved_look(
        [guidance.item_from_wardrobe(w_top)], saved_look_id="look-1", profile=prof, wardrobe=wardrobe, knowledge_eligibility=GATE, evaluation_index=INDEX,
    )
    assert r_saved.overall_status in {"supported_with_conditions", "needs_information"}

    # 9. Profile
    r_prof = guidance.evaluate_profile(prof, items=[w_top, w_bot], wardrobe=wardrobe, knowledge_eligibility=GATE, evaluation_index=INDEX)
    assert r_prof.user_model_consumption

    # 10. VTO (bounded visual simulation limitation)
    r_vto = guidance.evaluate_vto(
        SimpleNamespace(garment_ids=[w_top.id]), wardrobe=wardrobe, profile=prof, knowledge_eligibility=GATE, evaluation_index=INDEX,
    )
    assert any("Visual simulation does not establish" in lim for lim in r_vto.limitations)

    # Structured intent resolution distinctions
    intent = guidance.resolve_structured_aesthetic_intent(
        INDEX,
        aesthetics=["indian fashion", "old-money-inspired"],
        desired_expression="polished",
        fit="relaxed",
        occasion="weekend",
        free_text="something cool for dinner",
    )
    assert intent["free_text_interpreted"] is False
    assert intent["uninterpreted_free_text"] == "something cool for dinner"
    assert intent["explicit_fit"] == "relaxed"
    assert intent["explicit_occasion"] == "weekend"
    assert intent["aesthetic_identities"][0]["canonical_id"] != "minimalist"
    assert intent["aesthetic_identities"][1].get("match_type") != "exact"


# ---------------------------------------------------------------------------
# 4. Operational Correctness: Discovery Dislikes & Vibe Conflation
# ---------------------------------------------------------------------------


def test_discovery_disliked_aesthetic_propagation_and_explicit_clear() -> None:
    prod_street = _catalog_product(title="Oversized Streetwear Hoodie", style_tags=("streetwear",), attributes={})
    prod_classic = _catalog_product(title="Classic Blazer", style_tags=("classic",), attributes={})

    class _Ret:
        def __call__(self, **kwargs):
            c1 = ProductCandidate(product=prod_street, ffo_bridge=ProductFfoBridgeResult(product_id=prod_street.id, concepts=()))
            c2 = ProductCandidate(product=prod_classic, ffo_bridge=ProductFfoBridgeResult(product_id=prod_classic.id, concepts=()))
            return CandidateRetrievalResult(items=(c1, c2), total_count=2, page=1, page_size=100, total_pages=1, has_next=False, has_prev=False)

    svc = PersonalizeForYou(
        candidate_retrieval=_Ret(),
        user_state_repo=_FakeOwners({
            ALICE: _profile(ALICE, preferences={"explicit_style_preferences": {"dislikedAesthetics": ["streetwear"]}}),
        }),
    )

    # 1. Stored dislike reaches decision path with DEC-058 dev soft penalty (-10.0) without hard exclusion
    res = svc(user_id=ALICE)
    street_item = next(c for c in res.items if c.id == prod_street.id)
    classic_item = next(c for c in res.items if c.id == prod_classic.id)
    assert any("ordinary disliked aesthetic 'streetwear'" in r.lower() for r in street_item.breakdown.match_reasons)
    assert street_item.score == classic_item.score - 10.0

    # 2. Explicit clear (dislikedAesthetics: []) does NOT fall back to stored dislikes
    res_cleared = svc(user_id=ALICE, preferences={"explicit_style_preferences": {"dislikedAesthetics": []}})
    street_cleared = next(c for c in res_cleared.items if c.id == prod_street.id)
    assert not any("disliked aesthetic" in r.lower() for r in street_cleared.breakdown.match_reasons)

    # 3. Guest context stays isolated from Alice's dislikes
    res_guest = svc(user_id=ALICE, is_guest=True)
    street_guest = next(c for c in res_guest.items if c.id == prod_street.id)
    assert not any("disliked aesthetic" in r.lower() for r in street_guest.breakdown.match_reasons)


def test_vibe_conflation_fixes_confirmed_fit_and_explicit_occasion() -> None:
    minimalist_vibe = resolve_vibe_attributes("minimalist")
    assert minimalist_vibe is not None
    # Confirmed fit 'relaxed' must NOT be overridden by minimalist legacy default 'slim'
    assert resolve_effective_fit(confirmed_fits=("relaxed",), vibe_attrs=minimalist_vibe) == "relaxed"
    # Legacy fallback applies only when confirmed/explicit fit is absent
    assert resolve_effective_fit(confirmed_fits=(), vibe_attrs=minimalist_vibe) == "slim"
    # Explicit occasion must NOT be overwritten by vibe default_occasion
    occ, _ = resolve_effective_occasions(explicit_occasion="party", vibe_attrs=minimalist_vibe)
    assert occ == "party"
    # Relaxed expression does not resolve to casual occasion
    assert resolve_vibe_attributes("relaxed") is None
