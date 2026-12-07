"""Focused K9.3 tests for color guidance API and cross-feature seams."""

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import color_guidance as guidance
from app.application import color_guidance as adapter
from app.application import color_intelligence as ci
from app.data.ffo import corpus
from app.domain.ports.repositories import UserProfileRecord, WardrobeItemRecord
from app.infrastructure.db.session import get_db
from app.main import app

INDEX = ci.default_index()
GATE = ci.ColorKnowledgeGate.internal(INDEX)
OWNER = "/v1/analysis/color/guidance/v1"
GUEST = OWNER + "/ephemeral"
VERSION = "k9.3.v1"
ALICE = UUID(int=1)
BOB = UUID(int=2)


def profile(preferences=None, style_profile=None, user_id=ALICE) -> UserProfileRecord:
    return UserProfileRecord(
        user_id=user_id,
        display_name="Owner",
        style_profile=style_profile or {},
        preferences=preferences or {},
        settings={},
        flags={},
        version=1,
    )


def wardrobe_item(color, category="tops", item_id=None, user_id=ALICE) -> WardrobeItemRecord:
    now = datetime.now(timezone.utc)
    return WardrobeItemRecord(
        id=item_id or uuid4(),
        user_id=user_id,
        name=f"{color} item",
        category=category,
        color=color,
        material=None,
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
    )


def item(color, role="base", **kwargs):
    return {"color": color, "role": role, **kwargs}


def evaluate(**kwargs):
    return {"operation": "evaluate", "contract_version": VERSION, **kwargs}


def answer(token, key, value):
    return {
        "operation": "answer",
        "contract_version": VERSION,
        "continuation": token,
        "answer": {"key": key, "value": value},
    }


@pytest.fixture
def isolated(monkeypatch):
    state = {
        "owner": ALICE,
        "reads": [],
        "wardrobe_reads": [],
        "profile": profile(),
        "wardrobe": (),
    }

    class Owners:
        def get_profile(self, *, user_id):
            state["reads"].append(user_id)
            if user_id != state["owner"]:
                return None
            return state["profile"]

    class Wardrobe:
        def get_for_user(self, *, user_id, page, page_size):
            state["wardrobe_reads"].append(user_id)
            items = list(state["wardrobe"])
            start = (page - 1) * page_size
            return items[start : start + page_size], len(items)

        def __getattr__(self, name):
            if name in {"create", "update", "delete", "commit", "rollback"}:
                raise AssertionError(f"temporary color guidance must not call {name}")
            raise AttributeError(name)

    def no_db():
        pytest.fail("color guidance must not access a database in isolated tests")

    overrides = {
        get_db: no_db,
        get_current_user_id: lambda: state["owner"],
        guidance.get_color_guidance_owner_repository: Owners,
        guidance.get_color_guidance_wardrobe_repository: Wardrobe,
        guidance.get_color_guidance_gate: lambda: GATE,
        ephemeral_rate_limit: lambda: None,
    }
    for dependency, provider in overrides.items():
        monkeypatch.setitem(app.dependency_overrides, dependency, provider)
    return TestClient(app), state


def test_guest_evaluation_never_reads_owner(isolated):
    client, state = isolated
    response = client.post(GUEST, json=evaluate(items=[item("navy"), item("beige")]))
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "supported_with_conditions"
    assert body["customer_eligible"] is False
    assert body["authorization"] == "synthetic_internal"
    assert "no-store" in response.headers["cache-control"]
    assert state["reads"] == [] and state["wardrobe_reads"] == []


def test_owner_evaluation_uses_authenticated_profile_and_wardrobe(isolated):
    client, state = isolated
    state["profile"] = profile(
        {"explicit_style_preferences": {"preferredColors": ["navy"]}}
    )
    state["wardrobe"] = (wardrobe_item("navy"),)
    response = client.post(OWNER, json=evaluate(items=[item("navy"), item("beige")]))
    assert response.status_code == 200
    assert state["reads"] == [ALICE]
    assert state["wardrobe_reads"] == [ALICE]
    user_model = response.json()["information"]["user_model"]
    assert user_model["preferred_colors"]["values"] == ["navy"]
    assert user_model["source"] == "returning_owner"


def test_owner_wardrobe_is_read_beyond_the_first_hundred(isolated):
    client, state = isolated
    state["wardrobe"] = tuple(wardrobe_item("navy") for _ in range(150))
    response = client.post(OWNER, json=evaluate(items=[item("navy"), item("beige")]))
    assert response.status_code == 200
    assert response.json()["information"]["user_model"]["wardrobe_count"] == 150
    assert state["wardrobe_reads"] == [ALICE, ALICE]


def test_guest_and_owner_without_relevant_information_are_consistent(isolated):
    client, state = isolated
    body = evaluate(items=[item("navy"), item("beige")])
    guest = client.post(GUEST, json=body).json()
    owner = client.post(OWNER, json=body).json()
    for key in ("status", "coverage", "resolved_items", "palette"):
        assert guest[key] == owner[key]
    assert guest["information"]["user_model"]["source"] == "guest"
    assert owner["information"]["user_model"]["source"] == "returning_owner"


def test_returning_owner_preferences_change_relevant_result(isolated):
    client, state = isolated
    state["profile"] = profile(
        {"explicit_style_preferences": {"dislikedColors": ["burgundy"]}}
    )
    body = evaluate(items=[item("burgundy"), item("beige")])
    guest = client.post(GUEST, json=body).json()
    owner = client.post(OWNER, json=body).json()
    assert guest["dimensions"]["preferences"]["status"] == "supported"
    assert owner["dimensions"]["preferences"]["status"] == "supported_with_conditions"
    assert any(
        finding["status"] == "avoid"
        for finding in owner["dimensions"]["preferences"]["findings"]
    )


def test_appearance_is_projected_but_personal_suitability_stays_withheld(isolated):
    client, state = isolated
    state["profile"] = profile(style_profile={"skin_tone": "w04", "skin_undertone": "warm"})
    body = client.post(
        OWNER, json=evaluate(items=[item("navy"), item("beige")])
    ).json()
    assert body["dimensions"]["personal_harmony"]["status"] == "withheld"
    assert body["information"]["user_model"]["personal_suitability_used"] is False
    assert body["information"]["user_model"]["appearance"]["skin_tone"]["value"] == "w04"
    assert "suitability" in " ".join(body["limitations"]).casefold()


def test_clarification_answer_correction_and_replay_do_not_persist(isolated):
    client, state = isolated
    first = client.post(
        GUEST, json=evaluate(items=[item("chartreuse", item_id="top"), item("navy")])
    )
    assert first.status_code == 200
    assert first.json()["status"] == "needs_information"
    question = first.json()["questions"][0]
    assert question["kind"] == "color"
    token = first.headers["Color-Continuation"]
    payload = answer(token, question["question_id"], "navy")
    answered = client.post(GUEST, json=payload)
    assert answered.status_code == 200
    assert answered.json()["status"] != "needs_information"
    assert answered.json()["learning"]["temporary_answers_applied"] is True
    assert answered.json()["learning"]["persisted"] is False
    assert answered.json() == client.post(GUEST, json=payload).json()

    corrected = client.post(GUEST, json=evaluate(items=[item("navy"), item("beige")]))
    assert corrected.json()["status"] == "supported_with_conditions"
    assert state["reads"] == [] and state["wardrobe_reads"] == []


def test_invalid_answers_and_unauthorized_owner_access(isolated, monkeypatch):
    client, state = isolated
    token = client.post(GUEST, json=evaluate(items=[item("chartreuse")])).headers[
        "Color-Continuation"
    ]
    invalid = client.post(GUEST, json=answer(token, "not-offered", "navy"))
    assert invalid.status_code == 422
    assert client.post(GUEST, json=answer("fabricated", "x", "navy")).status_code == 409

    owner_token = client.post(
        OWNER, json=evaluate(items=[item("chartreuse")])
    ).headers["Color-Continuation"]
    state["owner"] = BOB
    cross_owner = client.post(OWNER, json=answer(owner_token, "x", "navy"))
    assert cross_owner.status_code == 409
    assert cross_owner.json()["error"]["details"]["kind"] == "invalid_color_continuation"
    assert state["reads"] == [ALICE]
    assert client.post(OWNER, json=evaluate(items=[item("navy")])).status_code == 404

    monkeypatch.delitem(app.dependency_overrides, get_current_user_id)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())
    assert client.post(OWNER, json=evaluate(items=[item("navy")])).status_code == 401


def test_default_is_withheld_and_partial_results_stay_understandable(isolated, monkeypatch):
    client, state = isolated
    monkeypatch.delitem(app.dependency_overrides, guidance.get_color_guidance_gate)
    for route in (GUEST, OWNER):
        response = client.post(route, json=evaluate(items=[item("navy"), item("beige")]))
        assert response.status_code == 503
        body = response.json()
        assert body["status"] == "knowledge_unavailable"
        assert set(body["coverage"].values()) == {"knowledge_unavailable"}
        assert body["customer_eligible"] is False
    assert state["reads"] == [] and state["wardrobe_reads"] == []


def test_synthetic_results_and_adapters_do_not_claim_customer_eligibility(isolated):
    client, _ = isolated
    body = client.post(
        GUEST, json=evaluate(items=[item("olive", item_id="trousers")], wants_alternatives=True)
    ).json()
    assert body["customer_eligible"] is False
    assert body["authorization"] == "synthetic_internal"
    assert body["eligibility"]["customer_eligible"] is False
    assert adapter.evaluate_today(SimpleNamespace(components=()), gate=None) is None


def test_feature_seams_cover_today_discovery_stylist_and_wardrobe():
    today = SimpleNamespace(
        occasion="office",
        components=(
            SimpleNamespace(id="top", name="Navy top", category="tops", color="navy", material=None),
            SimpleNamespace(id="bottom", name="Beige trousers", category="bottoms", color="beige", material=None),
        ),
    )
    today_eval = adapter.evaluate_today(today, gate=GATE)
    assert today_eval is not None
    assert today_eval.dimensions["relationships"].status == "supported"
    assert {row["item"]["color"] for row in today_eval.resolved_items} == {"navy", "beige"}

    candidates = (
        SimpleNamespace(product=SimpleNamespace(id=uuid4(), title="Navy shirt", color="navy", category="tops", material=None, price=10.0, currency="USD")),
        SimpleNamespace(product=SimpleNamespace(id=uuid4(), title="Light blue shirt", color="light_blue", category="tops", material=None, price=12.0, currency="USD")),
    )
    discovery = adapter.evaluate_discovery(candidates, gate=GATE, palette="cool")
    assert discovery is not None
    assert discovery.palette["status"] == "supported"

    look = SimpleNamespace(
        slots={
            "top": SimpleNamespace(item_id=uuid4(), title="Navy top", category="tops", color="navy", material=None, price=10.0, currency="USD"),
            "bottom": SimpleNamespace(item_id=uuid4(), title="Beige trousers", category="bottoms", color="beige", material=None, price=20.0, currency="USD"),
        }
    )
    stylist = adapter.evaluate_complete_look(look, gate=GATE)
    assert stylist is not None
    assert stylist.dimensions["composition"].status == "supported_with_conditions"

    olive = wardrobe_item("olive", item_id=UUID(int=11))
    khaki = wardrobe_item("khaki", item_id=UUID(int=10))
    wardrobe_eval = adapter.evaluate_wardrobe_item(
        olive,
        profile=profile(),
        wardrobe=(khaki,),
        gate=GATE,
        temporary_disliked_colors=("olive",),
    )
    assert wardrobe_eval is not None
    assert wardrobe_eval.alternatives
    assert wardrobe_eval.alternatives[0].alternative_canonical_id == "khaki"
    assert wardrobe_eval.alternatives[0].owned is True


def test_existing_feature_contracts_and_no_write_boundary(isolated):
    client, state = isolated
    paths = set(app.openapi()["paths"])
    assert "/v1/analysis/hairstyle" in paths
    assert "/v1/analysis/grooming/guidance/v1" in paths
    assert OWNER in paths and GUEST in paths

    response = client.post(GUEST, json=evaluate(items=[item("navy"), item("beige")]))
    body = response.json()
    assert body["information"]["persistence"] == {
        "writes": 0,
        "temporary_answers_persisted": False,
    }
    assert body["learning"]["persisted"] is False
    assert state["reads"] == [] and state["wardrobe_reads"] == []


def test_knowledge_digests_match_current_baseline():
    documents = corpus.load_documents()
    published = [document for document in documents if document["status"] == "published"]
    assert corpus.content_digest(documents) == (
        "24008fa69bbed2563fed2b72a6e01d7f6002115e65fdeaf8163dfc426d7d67c5"
    )
    assert corpus.content_digest(published) == (
        "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )
