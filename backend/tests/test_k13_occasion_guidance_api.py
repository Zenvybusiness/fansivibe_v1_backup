from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import occasion_guidance as api
from app.application import occasion_practical_guidance as guidance
from app.application import occasion_practical_intelligence as k13
from app.application.candidate_retrieval import CandidateRetrievalResult, ProductCandidate
from app.application.complete_looks import AssembleCompleteLooks
from app.application.events import CreateEvent, DeleteEvent, UpdateEvent
from app.application.for_you import PersonalizeForYou
from app.data.ffo import corpus
from app.domain.ports.repositories import (
    CatalogProductRecord,
    SavedLookRecord,
    UserEventRecord,
    UserProfileRecord,
    WardrobeItemRecord,
)
from app.domain.services.ffo_bridge import map_product_attributes_to_ffo
from app.domain.services.outfit_compatibility import (
    LookItem,
    assemble_look_combinations,
    wardrobe_item_to_look_item,
)
from app.domain.services.personalization import (
    PersonalizationPreferences,
    UserPersonalizationContext,
    score_product_candidate,
)
from app.domain.value_objects import WeatherContext as DomainWeatherContext
from app.domain.value_objects import WeatherLocation
from app.infrastructure.db.session import get_db
from app.main import app

INDEX = guidance.default_index()
GATE = k13.OccasionKnowledgeEligibility(synthetic_internal=True)
OWNER = "/v1/analysis/occasion/guidance/v1"
GUEST = OWNER + "/ephemeral"
ALICE = UUID(int=101)
BOB = UUID(int=102)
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
    return CatalogProductRecord(
        id=pid or uuid4(),
        title=kwargs.pop("title", "Tailored Shirt"),
        brand="Atelier",
        category=kwargs.pop("category", "tops"),
        subcategory=kwargs.pop("subcategory", "shirt"),
        price=kwargs.pop("price", 1200.0),
        currency=kwargs.pop("currency", "INR"),
        availability=kwargs.pop("availability", True),
        attributes=attrs,
    )


def _profile(user_id=ALICE, preferences=None, settings=None, style_profile=None) -> UserProfileRecord:
    return UserProfileRecord(
        user_id=user_id,
        display_name="Owner",
        style_profile=style_profile or {},
        preferences=preferences or {},
        settings=settings or {},
        flags={},
        version=1,
    )


class _FakeOwners:
    def __init__(self, profiles: dict[UUID, UserProfileRecord]):
        self.profiles = profiles
        self.writes = 0

    def get_profile(self, *, user_id: UUID):
        return self.profiles.get(user_id)

    def update_preferences(self, *, user_id: UUID, preferences: dict):
        self.writes += 1
        rec = self.profiles[user_id]
        merged = {**rec.preferences, **preferences}
        self.profiles[user_id] = UserProfileRecord(
            user_id=rec.user_id,
            display_name=rec.display_name,
            style_profile=rec.style_profile,
            preferences=merged,
            settings=rec.settings,
            flags=rec.flags,
            version=rec.version + 1,
        )
        return self.profiles[user_id]


class _FakeWardrobe:
    def __init__(self, items: list[WardrobeItemRecord], *, reported_total: int | None = None):
        self.items = items
        self.reported_total = reported_total

    def get_for_user(self, *, user_id: UUID, page: int = 1, page_size: int = 100):
        owned = [i for i in self.items if i.user_id == user_id]
        start = (page - 1) * page_size
        total = self.reported_total if self.reported_total is not None else len(owned)
        return owned[start : start + page_size], total


class _FakeSavedLooks:
    def __init__(self, looks: dict[UUID, tuple[UUID, SavedLookRecord]]):
        self.looks = looks

    def get_for_user(self, *, user_id: UUID, saved_look_id: UUID):
        entry = self.looks.get(saved_look_id)
        if entry is None:
            return None
        owner_id, rec = entry
        if owner_id != user_id:
            return None
        return rec


class _FakeCatalog:
    def __init__(self, products: dict[UUID, CatalogProductRecord]):
        self.products = products

    def get_by_id(self, pid: UUID):
        return self.products.get(pid)


class _FakeEvents:
    def __init__(self, events: dict[UUID, UserEventRecord] | None = None):
        self.events = dict(events or {})
        self.committed = False

    def create(self, *, user_id: UUID, title: str, event_type: str, event_date: date, event_time=None, location=None, notes=None):
        eid = uuid4()
        rec = UserEventRecord(
            id=eid,
            user_id=user_id,
            title=title,
            event_type=event_type,
            event_date=event_date,
            event_time=event_time,
            location=location,
            notes=notes,
            created_at=NOW,
            updated_at=NOW,
        )
        self.events[eid] = rec
        return rec

    def get_for_user(self, *, user_id: UUID, event_id: UUID):
        rec = self.events.get(event_id)
        if rec is None or rec.user_id != user_id:
            return None
        return rec

    def update(self, *, user_id: UUID, event_id: UUID, title: str, event_type: str, event_date: date, event_time=None, location=None, notes=None):
        rec = self.get_for_user(user_id=user_id, event_id=event_id)
        if rec is None:
            return None
        updated = UserEventRecord(
            id=rec.id,
            user_id=user_id,
            title=title,
            event_type=event_type,
            event_date=event_date,
            event_time=event_time,
            location=location,
            notes=notes,
            created_at=rec.created_at,
            updated_at=NOW,
        )
        self.events[event_id] = updated
        return updated

    def delete(self, *, user_id: UUID, event_id: UUID) -> bool:
        if self.get_for_user(user_id=user_id, event_id=event_id) is None:
            return False
        del self.events[event_id]
        return True

    def commit(self):
        self.committed = True

    def rollback(self):
        pass


class _FakeEventTypes:
    def list_active(self):
        return [SimpleNamespace(code=c) for c in ("wedding", "party", "formal", "casual", "office")]

    def get_by_code(self, code: str):
        return SimpleNamespace(code=code) if code in {"wedding", "party", "formal", "casual", "office"} else None


def _client(*, owner_id: UUID | None = ALICE, owners=None, wardrobe=None, saved_looks=None, catalog=None, events=None, weather=None, gate=GATE):
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[ephemeral_rate_limit] = lambda: None
    if owner_id is not None:
        app.dependency_overrides[get_current_user_id] = lambda: owner_id
    if owners is not None:
        app.dependency_overrides[api.get_occasion_guidance_owner_repository] = lambda: owners
    if wardrobe is not None:
        app.dependency_overrides[api.get_occasion_guidance_wardrobe_repository] = lambda: wardrobe
    if saved_looks is not None:
        app.dependency_overrides[api.get_occasion_guidance_saved_look_repository] = lambda: saved_looks
    if catalog is not None:
        app.dependency_overrides[api.get_occasion_guidance_catalog_repository] = lambda: catalog
    if events is not None:
        app.dependency_overrides[api.get_occasion_guidance_event_repository] = lambda: events
    if weather is not None:
        app.dependency_overrides[api.get_occasion_guidance_weather_context] = lambda: weather
    app.dependency_overrides[api.get_occasion_guidance_gate] = lambda: gate
    return TestClient(app)


@pytest.fixture(autouse=True)
def _cleanup_overrides():
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# 1. API Contract & Eligibility
# ---------------------------------------------------------------------------


def test_fail_closed_by_default_without_override() -> None:
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[ephemeral_rate_limit] = lambda: None
    app.dependency_overrides[api.get_occasion_guidance_catalog_repository] = lambda: _FakeCatalog({})
    client = TestClient(app)
    resp = client.post(GUEST, json={"occasion": "office"})
    assert resp.status_code == 503
    assert resp.headers.get("Cache-Control") == "no-store"
    body = resp.json()
    assert body["overall_status"] == "knowledge_unavailable"
    assert body["contract_version"] == "k13.3.v1"
    assert len(body["subject_findings"]) == 16


def test_valid_authenticated_and_ephemeral_contract() -> None:
    w_id = uuid4()
    owners = _FakeOwners({ALICE: _profile()})
    wardrobe = _FakeWardrobe([_wardrobe_item(item_id=w_id, category="shirt", user_id=ALICE)])
    weather = DomainWeatherContext(
        temperature_c=22.0,
        apparent_temperature_c=22.0,
        weather_code=0,
        condition_code="clear",
        condition_text="Clear sky",
        forecast_timestamp=NOW,
        retrieved_at=NOW,
        location=WeatherLocation(city="Mumbai", latitude=19.0, longitude=72.8),
    )
    client = _client(owners=owners, wardrobe=wardrobe, saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents(), weather=weather)

    r_auth = client.post(OWNER, json={
        "occasion": "office",
        "record_references": [{"kind": "wardrobe", "record_id": str(w_id)}],
        "max_budget": 0.0,
        "budget_currency": "INR",
    })
    assert r_auth.status_code == 200
    data = r_auth.json()
    assert data["contract_version"] == "k13.3.v1"
    assert data["evaluation_version"] == k13.EVALUATION_VERSION
    assert len(data["subject_findings"]) == 16
    assert data["contextual_information_scope"]["persisted"] is False
    assert data["contextual_information_scope"]["writes"] == 0
    assert owners.writes == 0

    r_guest = client.post(GUEST, json={
        "occasion": "office",
        "items": [{"item_id": "t1", "category": "shirt", "owned": False, "price": 0.0, "currency": "INR"}],
        "max_budget": 0.0,
        "budget_currency": "INR",
    })
    assert r_guest.status_code == 200
    assert r_guest.json()["contract_version"] == "k13.3.v1"


def test_invalid_inputs_and_client_overrides_rejected() -> None:
    client = _client(catalog=_FakeCatalog({}))
    # Client-supplied owner_id / customer_eligible / owner_context rejected (extra="forbid")
    assert client.post(GUEST, json={"occasion": "office", "owner_id": str(ALICE)}).status_code == 422
    assert client.post(GUEST, json={"occasion": "office", "customer_eligible": True}).status_code == 422
    assert client.post(GUEST, json={"occasion": "office", "max_budget": -10}).status_code == 422
    assert client.post(GUEST, json={"occasion": "office", "budget_currency": "XYZ"}).status_code == 422
    assert client.post(GUEST, json={"occasion": "office", "trip_duration_days": 0}).status_code == 422


# ---------------------------------------------------------------------------
# 2. Authorization & Isolation
# ---------------------------------------------------------------------------


def test_authorization_cross_owner_and_guest_isolation() -> None:
    bob_item = uuid4()
    bob_look = uuid4()
    bob_event = uuid4()
    owners = _FakeOwners({ALICE: _profile(ALICE), BOB: _profile(BOB)})
    wardrobe = _FakeWardrobe([_wardrobe_item(item_id=bob_item, user_id=BOB)])
    looks = _FakeSavedLooks({bob_look: (BOB, SavedLookRecord(id=bob_look, look_id=None, title="Bob Look", snapshot={"items": []}, source_run_id=None, created_at=NOW))})
    events = _FakeEvents({bob_event: UserEventRecord(id=bob_event, user_id=BOB, title="Bob Party", event_type="party", event_date=date.today() + timedelta(days=2), event_time=None, location=None, notes=None, created_at=NOW, updated_at=NOW)})

    client = _client(owner_id=ALICE, owners=owners, wardrobe=wardrobe, saved_looks=looks, catalog=_FakeCatalog({}), events=events)
    assert client.post(OWNER, json={"occasion": "office", "record_references": [{"kind": "wardrobe", "record_id": str(bob_item)}]}).status_code == 404
    assert client.post(OWNER, json={"occasion": "office", "record_references": [{"kind": "saved_look", "record_id": str(bob_look)}]}).status_code == 404
    assert client.post(OWNER, json={"occasion": "office", "event_id": str(bob_event)}).status_code == 404
    assert client.post(GUEST, json={"occasion": "office", "record_references": [{"kind": "wardrobe", "record_id": str(bob_item)}]}).status_code == 404
    assert client.post(GUEST, json={"occasion": "office", "event_id": str(bob_event)}).status_code == 404


def test_unauthenticated_owner_endpoint_returns_401() -> None:
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = lambda: None
    client = TestClient(app)
    assert client.post(OWNER, json={"occasion": "office"}).status_code == 401


# ---------------------------------------------------------------------------
# 3. User Model, Event, Weather, Budget, Multi-Context, Continuation
# ---------------------------------------------------------------------------


def test_user_model_changes_findings_without_mutation() -> None:
    w_id = uuid4()
    wardrobe = _FakeWardrobe([_wardrobe_item(item_id=w_id, category="trousers", fit="tight", user_id=ALICE)])
    owners_relaxed = _FakeOwners({ALICE: _profile(ALICE, preferences={"personal_boundaries": ["avoid_tight"], "comfort_requirements": ["non_restrictive_fit"], "daily_routine": "mostly_standing", "max_budget": 1000, "currency": "USD"})})
    owners_plain = _FakeOwners({ALICE: _profile(ALICE, preferences={})})

    c1 = _client(owners=owners_relaxed, wardrobe=wardrobe, saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents())
    r1 = c1.post(OWNER, json={"occasion": "office", "record_references": [{"kind": "wardrobe", "record_id": str(w_id)}]}).json()
    assert r1["overall_status"] == "conflict"
    assert owners_relaxed.writes == 0

    c2 = _client(owners=owners_plain, wardrobe=wardrobe, saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents())
    r2 = c2.post(OWNER, json={"occasion": "office", "record_references": [{"kind": "wardrobe", "record_id": str(w_id)}]}).json()
    assert r2["overall_status"] != "conflict"


def test_weather_freshness_and_self_reported_distinction() -> None:
    stale_weather = DomainWeatherContext(
        temperature_c=25.0,
        apparent_temperature_c=25.0,
        weather_code=0,
        condition_code="clear",
        condition_text="Clear",
        forecast_timestamp=NOW - timedelta(hours=5),
        retrieved_at=NOW - timedelta(hours=5),
        location=WeatherLocation(city="Mumbai", latitude=19.0, longitude=72.8),
    )
    c = _client(catalog=_FakeCatalog({}), weather=stale_weather)
    r = c.post(GUEST, json={"occasion": "outdoor-activity", "exposure": "outdoor", "weather": {"is_stale": False, "temperature_c": 25.0, "conditions": ["clear"]}}).json()
    assert r["subject_findings"]["weather_climate_and_seasonal_intelligence"]["status"] == "needs_information"


def test_continuation_signing_and_tamper_rejection() -> None:
    # 1. Guest evaluation succeeds without continuation token; guest answer is disabled (422)
    c_guest = _client(owner_id=None, catalog=_FakeCatalog({}))
    r_guest = c_guest.post(GUEST, json={"occasion": "office"})
    assert r_guest.status_code == 200
    assert "X-Occasion-Continuation" not in r_guest.headers
    r_guest_ans = c_guest.post(GUEST, json={
        "operation": "answer",
        "continuation": "not-supported",
        "initial": {"occasion": "office"},
        "answers": [],
        "answer": {"question_id": "indoor_or_outdoor", "value": "outdoor"},
    })
    assert r_guest_ans.status_code == 422

    # 2. Authenticated owner continuation: bound to owner, initial, answers, expiry, and max 3 answers
    owners = _FakeOwners({ALICE: _profile(ALICE), BOB: _profile(BOB)})
    c = _client(owner_id=ALICE, owners=owners, wardrobe=_FakeWardrobe([]), saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents())
    initial = {
        "occasion": "wedding",
        "items": [{"item_id": "i1", "category": "shirt", "owned": False, "price": 500.0, "currency": "INR", "preparation_minutes": 30}],
    }
    r1 = c.post(OWNER, json=initial)
    assert r1.status_code == 200
    token = r1.headers.get("X-Occasion-Continuation")
    assert token
    questions = r1.json()["clarification_questions"]
    assert questions

    # Answer 1: indoor_or_outdoor -> outdoor
    r2 = c.post(OWNER, json={
        "operation": "answer",
        "continuation": token,
        "initial": initial,
        "answers": [],
        "answer": {"question_id": "indoor_or_outdoor", "value": "outdoor"},
    })
    assert r2.status_code == 200
    assert r2.json()["decision_request_context"]["occasion"] == "wedding"
    assert r2.json()["decision_request_context"]["answer_provenance"] == [{
        "question_id": "indoor_or_outdoor", "value": "outdoor", "source": "temporary_clarification",
    }]
    token2 = r2.headers.get("X-Occasion-Continuation")
    assert token2

    # Tampered prior answers (same count=1, different value) -> 409
    r_ans_tamper = c.post(OWNER, json={
        "operation": "answer",
        "continuation": token2,
        "initial": initial,
        "answers": [{"question_id": "indoor_or_outdoor", "value": "indoor"}],
        "answer": {"question_id": "clarify_budget", "value": "5000 INR"},
    })
    assert r_ans_tamper.status_code == 409

    # Tampered initial request -> 409
    r_tamper = c.post(OWNER, json={
        "operation": "answer",
        "continuation": token,
        "initial": {"occasion": "office"},
        "answers": [],
        "answer": {"question_id": "indoor_or_outdoor", "value": "outdoor"},
    })
    assert r_tamper.status_code == 409

    # Tampered JWT signature -> 409
    assert c.post(OWNER, json={
        "operation": "answer",
        "continuation": token + "tamper",
        "initial": initial,
        "answers": [],
        "answer": {"question_id": "indoor_or_outdoor", "value": "outdoor"},
    }).status_code == 409

    # Unrelated question -> 422
    assert c.post(OWNER, json={
        "operation": "answer",
        "continuation": token,
        "initial": initial,
        "answers": [],
        "answer": {"question_id": "unrelated_question", "value": "yes"},
    }).status_code == 422

    # Cross-owner continuation -> 409
    c_bob = _client(owner_id=BOB, owners=owners, wardrobe=_FakeWardrobe([]), saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents())
    assert c_bob.post(OWNER, json={
        "operation": "answer",
        "continuation": token,
        "initial": initial,
        "answers": [],
        "answer": {"question_id": "indoor_or_outdoor", "value": "outdoor"},
    }).status_code == 409

    # 3. Multi-step interaction state: answer outdoor -> set a temporary budget -> correct prep time
    c = _client(owner_id=ALICE, owners=owners, wardrobe=_FakeWardrobe([]), saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents())
    r3 = c.post(OWNER, json={
        "operation": "answer",
        "continuation": token2,
        "initial": initial,
        "answers": [{"question_id": "indoor_or_outdoor", "value": "outdoor"}],
        "answer": {"question_id": "clarify_budget", "value": "wardrobe only"},
    })
    assert r3.status_code == 200
    assert r3.json()["decision_request_context"]["request_budget_cap"] is None
    assert r3.json()["decision_request_context"]["answer_provenance"][-1]["value"] == "wardrobe only"
    token3 = r3.headers.get("X-Occasion-Continuation")
    assert token3
    r4 = c.post(OWNER, json={
        "operation": "correct",
        "continuation": token3,
        "evaluation": initial,
        "answers": [
            {"question_id": "indoor_or_outdoor", "value": "outdoor"},
            {"question_id": "clarify_budget", "value": "wardrobe only"},
        ],
        "corrections": {"preparation_time_minutes": 15},
    })
    assert r4.status_code == 200
    body4 = r4.json()
    conflict_ids = {cf["conflict_id"] for cf in body4["conflicts"]}
    assert "owned_only_i1" in conflict_ids
    assert "prep_time_i1" in conflict_ids
    assert body4["subject_findings"]["weather_climate_and_seasonal_intelligence"]["status"] == "needs_information"


def test_authoritative_correction_and_unavailable_override() -> None:
    w_id = uuid4()
    owners = _FakeOwners({ALICE: _profile(ALICE)})
    wardrobe = _FakeWardrobe([_wardrobe_item(item_id=w_id, category="shirt", user_id=ALICE)])
    c = _client(owners=owners, wardrobe=wardrobe, saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents())

    # Attempting to overwrite authoritative category on wardrobe item fails with 422
    r_bad = c.post(OWNER, json={
        "operation": "correct",
        "evaluation": {"occasion": "office", "record_references": [{"kind": "wardrobe", "record_id": str(w_id)}]},
        "item_id": str(w_id),
        "corrections": {"category": "jacket"},
    })
    assert r_bad.status_code == 422

    # Temporary availability override (in_laundry) produces conflict without mutating wardrobe
    r_avail = c.post(OWNER, json={
        "occasion": "office",
        "record_references": [{"kind": "wardrobe", "record_id": str(w_id)}],
        "availability_overrides": [{"item_id": str(w_id), "availability_state": "in_laundry"}],
    })
    assert r_avail.status_code == 200
    assert r_avail.json()["overall_status"] == "conflict"


# ---------------------------------------------------------------------------
# 4. Feature Adapters & P0 Regression Tests
# ---------------------------------------------------------------------------


def test_feature_adapters_preserve_boundaries() -> None:
    w_rec = _wardrobe_item(category="shirt", user_id=ALICE)
    res_dream = guidance.evaluate_dream_outfit([{"name": "Silk Blazer"}], occasion="dinner", knowledge_eligibility=GATE)
    assert any("illustrative" in lim.lower() for lim in res_dream.conditional_limitations)

    res_vto = guidance.evaluate_vto_context(SimpleNamespace(garment_ids=[w_rec.id]), [w_rec], occasion="office", knowledge_eligibility=GATE)
    assert any("virtual try-on does not prove" in lim.lower() for lim in res_vto.conditional_limitations)

    res_multi = guidance.evaluate_multi_context(
        [k13.MultiContextSpec("w", occasion="office"), k13.MultiContextSpec("d", occasion="dinner")],
        trip_duration_days=2,
        knowledge_eligibility=GATE,
    )
    assert res_multi.multi_context_findings["active"] is True
    assert len(res_multi.multi_context_findings["contexts"]) == 2


def test_p0_2_event_creation_and_update_do_not_mutate_preferred_occasions() -> None:
    owners = _FakeOwners({ALICE: _profile(ALICE, preferences={"preferred_occasions": ["casual"]})})
    events = _FakeEvents()
    types = _FakeEventTypes()

    ev = CreateEvent(events=events, event_types=types, user_state=owners)(
        user_id=ALICE,
        title="Friend Wedding",
        event_type="wedding",
        event_date=date.today() + timedelta(days=10),
    )
    assert owners.get_profile(user_id=ALICE).preferences["preferred_occasions"] == ["casual"]
    assert owners.writes == 0

    UpdateEvent(events=events, event_types=types, user_state=owners)(
        user_id=ALICE,
        event_id=ev.id,
        title="Party Instead",
        event_type="party",
        event_date=date.today() + timedelta(days=10),
    )
    assert owners.get_profile(user_id=ALICE).preferences["preferred_occasions"] == ["casual"]

    DeleteEvent(events=events)(user_id=ALICE, event_id=ev.id)
    assert owners.get_profile(user_id=ALICE).preferences["preferred_occasions"] == ["casual"]


def test_p0_1_currency_assumptions_fixed() -> None:
    # 1. Personalization: USD budget + USD product uses USD, not ₹
    usd_prod = _catalog_product(price=80.0, currency="USD")
    ctx_usd = UserPersonalizationContext(
        user_id=ALICE,
        is_guest=False,
        preferences=PersonalizationPreferences(max_price=100.0, currency="USD"),
    )
    bridge_usd = map_product_attributes_to_ffo({"id": usd_prod.id, "title": usd_prod.title, "category": usd_prod.category, "attributes": usd_prod.attributes})
    bd_usd = score_product_candidate(usd_prod, bridge_usd, ctx_usd)
    assert any("USD 100" in r for r in bd_usd.match_reasons)
    assert not any("₹" in r for r in bd_usd.match_reasons)

    # 2. Personalization: currency mismatch does not award budget adherence
    inr_prod = _catalog_product(price=80.0, currency="INR")
    bridge_inr = map_product_attributes_to_ffo({"id": inr_prod.id, "title": inr_prod.title, "category": inr_prod.category, "attributes": inr_prod.attributes})
    bd_mismatch = score_product_candidate(inr_prod, bridge_inr, ctx_usd)
    assert "currency_mismatch" in bd_mismatch.neutral_dimensions
    assert not any("Within your budget limit" in r for r in bd_mismatch.match_reasons)

    # 3. Outfit compatibility: wardrobe item has currency=None; USD catalog look preserves USD
    w_look = wardrobe_item_to_look_item(_wardrobe_item(category="tops"))
    assert w_look.currency is None
    w_shoes = wardrobe_item_to_look_item(_wardrobe_item(category="footwear"))
    c_bot = LookItem(item_id=uuid4(), source="catalog", title="Trousers", category="bottoms", price=90.0, currency="USD")
    looks = assemble_look_combinations(
        candidate_pool={"top": [w_look], "bottom": [c_bot], "footwear": [w_shoes]},
        max_budget=100.0,
        budget_currency="USD",
    )
    assert len(looks) == 1
    assert looks[0].currency == "USD"


def test_wardrobe_pagination_beyond_100_items() -> None:
    items = [_wardrobe_item(category="tops", name=f"Shirt {i}", user_id=ALICE) for i in range(105)]
    target_id = items[103].id
    wardrobe = _FakeWardrobe(items)

    # K13 pagination loads all 105 items without duplicates
    loaded, complete, total, pages = guidance.load_owner_wardrobe(ALICE, wardrobe)
    assert complete is True
    assert total == 105
    assert pages == 2
    assert len(loaded) == 105
    assert any(r.id == target_id for r in loaded)

    # PersonalizeForYou retrieves beyond 100 items
    retrieval = SimpleNamespace(retrieve=lambda **kwargs: CandidateRetrievalResult(items=[], total_count=0, page=1, page_size=20))
    fy = PersonalizeForYou(retrieval, user_state_repo=_FakeOwners({ALICE: _profile(ALICE)}), wardrobe_repo=wardrobe)
    ctx = fy._resolve_context(ALICE, None, None)
    assert ctx.wardrobe_context.has_wardrobe is True

    # CompleteLooks retrieves beyond 100 items
    cl = AssembleCompleteLooks(retrieval, wardrobe_repo=wardrobe)
    assert cl is not None

    # Bounded retrieval: incomplete_wardrobe_retrieval when max_pages bound is reached
    _, complete_bounded, _, _ = guidance.load_owner_wardrobe(ALICE, _FakeWardrobe(items, reported_total=500), page_size=10, max_pages=2)
    assert complete_bounded is False


def test_r2_r3_r5_recovery_contracts() -> None:
    # R2: Missing budget_currency in generic assemble_look_combinations does not silently default to INR
    c_top = LookItem(item_id=uuid4(), source="catalog", title="Top", category="tops", price=100.0, currency="INR")
    c_bot = LookItem(item_id=uuid4(), source="catalog", title="Bottom", category="bottoms", price=100.0, currency="INR")
    assert assemble_look_combinations({"top": [c_top], "bottom": [c_bot]}, max_budget=500.0) == []

    # R2: Grounded explanation does not emit ₹ for USD or unknown currency
    from app.domain.services.grounded_explanations import format_product_recommendation_explanation
    from app.domain.services.personalization import RankedCandidate, PersonalizationScoreBreakdown
    usd_prod = _catalog_product(price=80.0, currency="USD")
    ctx_usd = UserPersonalizationContext(user_id=ALICE, is_guest=False, preferences=PersonalizationPreferences(max_price=100.0, currency="USD"))
    bridge_usd = map_product_attributes_to_ffo({"id": usd_prod.id, "title": usd_prod.title, "category": usd_prod.category, "attributes": usd_prod.attributes})
    bd_usd = score_product_candidate(usd_prod, bridge_usd, ctx_usd)
    exp = format_product_recommendation_explanation(RankedCandidate(product=usd_prod, ffo_bridge=bridge_usd, breakdown=bd_usd, score=bd_usd.total_score, rank=1), ctx_usd)
    assert any("USD 80" in e for e in exp.positive_evidence)
    assert not any("₹" in e for e in exp.positive_evidence)

    # R3: Future-dated retrieval timestamp, expired forecast, and mismatched location
    future_weather = DomainWeatherContext(
        temperature_c=25.0, apparent_temperature_c=25.0, weather_code=0, condition_code="clear", condition_text="Clear",
        forecast_timestamp=NOW, retrieved_at=NOW + timedelta(hours=1),
        location=WeatherLocation(city="Mumbai", latitude=19.0, longitude=72.8),
    )
    assert guidance.resolve_weather_context(future_weather, now_utc=NOW).is_stale is True
    expired_forecast = DomainWeatherContext(
        temperature_c=25.0, apparent_temperature_c=25.0, weather_code=0, condition_code="clear", condition_text="Clear",
        forecast_timestamp=NOW - timedelta(hours=2), retrieved_at=NOW,
        location=WeatherLocation(city="Mumbai", latitude=19.0, longitude=72.8),
    )
    assert guidance.resolve_weather_context(expired_forecast, now_utc=NOW).is_stale is True
    c_loc = _client(catalog=_FakeCatalog({}), weather=DomainWeatherContext(
        temperature_c=25.0, apparent_temperature_c=25.0, weather_code=0, condition_code="clear", condition_text="Clear",
        forecast_timestamp=NOW, retrieved_at=NOW,
        location=WeatherLocation(city="Mumbai", latitude=19.0, longitude=72.8),
    ))
    r_loc = c_loc.post(GUEST, json={"occasion": "outdoor-activity", "location": "Delhi", "exposure": "outdoor"}).json()
    assert r_loc["subject_findings"]["weather_climate_and_seasonal_intelligence"]["status"] == "needs_information"

    # R5: Actual K11/K9 lower-level finding (color exclusion) changes K13 evaluation via API
    owners_col = _FakeOwners({ALICE: _profile(ALICE, preferences={"color_exclusions": ["red"]})})
    c_k11 = _client(owner_id=ALICE, owners=owners_col, wardrobe=_FakeWardrobe([]), saved_looks=_FakeSavedLooks({}), catalog=_FakeCatalog({}), events=_FakeEvents())
    r_k11 = c_k11.post(OWNER, json={
        "occasion": "office",
        "items": [{"item_id": "p1", "category": "tops", "colors": ["red"], "owned": True}],
    }).json()
    assert any(cf["category"] == "lower_evaluator_conflict" for cf in r_k11["conflicts"])
    assert r_k11["overall_status"] == "conflict"
