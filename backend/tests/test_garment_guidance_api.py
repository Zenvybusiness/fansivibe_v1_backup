"""Focused K10.3 tests for garment guidance API and cross-feature seams."""

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import garment_guidance as guidance
from app.application import garment_guidance as adapter
from app.application import garment_intelligence as gi
from app.data.ffo import corpus
from app.domain.ports.repositories import UserProfileRecord, WardrobeItemRecord
from app.infrastructure.db.session import get_db
from app.main import app

INDEX = gi.default_index()
GATE = gi.GarmentKnowledgeGate.internal(INDEX)
OWNER = "/v1/analysis/garment/guidance/v1"
GUEST = OWNER + "/ephemeral"
VERSION = "k10.3.v1"
ALICE = UUID(int=1)
BOB = UUID(int=2)


def test_versioned_item_measurement_metadata_maps_from_existing_json_attributes():
    item = adapter.garment_item({
        "id": "variant-shirt",
        "category": "tops",
        "attributes": {"measurements": [{
            "point": "chest", "value": 102, "unit": "cm",
            "definition": "circumference", "kind": "garment",
            "source": "manufacturer_specification", "confirmed": True,
            "verification_status": "manufacturer_specification",
            "measured_at": "2026-12-01", "variant_id": "size-m-blue",
        }]},
    })
    measured, = item.measurements
    assert measured.verification_status == "manufacturer_specification"
    assert measured.measured_at == "2026-12-01"
    assert measured.variant_id == "size-m-blue"
    with pytest.raises(ValueError, match="verification status"):
        adapter.measurement_from_wire({"point": "chest", "value": 102, "verification_status": "guaranteed"})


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


def wardrobe_item(
    category="bottoms", fit="relaxed", item_id=None, user_id=ALICE, **kwargs
) -> WardrobeItemRecord:
    now = datetime.now(timezone.utc)
    return WardrobeItemRecord(
        id=item_id or uuid4(),
        user_id=user_id,
        name=kwargs.pop("name", f"{category} item"),
        category=category,
        color=kwargs.pop("color", "navy"),
        material=kwargs.pop("material", "cotton"),
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
        fit=fit,
        fit_confidence=kwargs.pop("fit_confidence", 0.9),
    )


def item(**kwargs):
    values = {
        "category": "bottoms",
        "subcategory": "trousers",
        "fit": "relaxed",
        "material": "cotton",
    }
    values.update(kwargs)
    return values


def evaluate(**kwargs):
    return {"operation": "evaluate", "contract_version": VERSION, **kwargs}


def answer(token, key, value, initial, answers=()):
    return {
        "operation": "answer",
        "contract_version": VERSION,
        "continuation": token,
        "initial": initial,
        "answers": list(answers),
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
        "writes": [],
    }

    class Owners:
        def get_profile(self, *, user_id):
            state["reads"].append(user_id)
            return state["profile"] if user_id == state["owner"] else None

    class Wardrobe:
        def get_for_user(self, *, user_id, page, page_size):
            state["wardrobe_reads"].append(user_id)
            items = list(state["wardrobe"])
            start = (page - 1) * page_size
            return items[start : start + page_size], len(items)

        def get_by_ids(self, *, user_id, item_ids):
            wanted = {str(item_id) for item_id in item_ids}
            return [
                record for record in state["wardrobe"]
                if record.user_id == user_id and str(record.id) in wanted
            ]

        def __getattr__(self, name):
            if name in {"create", "update", "delete", "commit", "rollback"}:
                state["writes"].append(name)
                raise AssertionError(f"temporary garment guidance must not call {name}")
            raise AttributeError(name)

    def no_db():
        pytest.fail("garment guidance must not access a database in isolated tests")

    overrides = {
        get_db: no_db,
        get_current_user_id: lambda: state["owner"],
        guidance.get_garment_guidance_owner_repository: Owners,
        guidance.get_garment_guidance_wardrobe_repository: Wardrobe,
        guidance.get_garment_guidance_gate: lambda: GATE,
        ephemeral_rate_limit: lambda: None,
    }
    for dependency, provider in overrides.items():
        monkeypatch.setitem(app.dependency_overrides, dependency, provider)
    return TestClient(app), state


def test_guest_general_guidance_never_reads_owner(isolated):
    client, state = isolated
    response = client.post(GUEST, json=evaluate(items=[item()]))
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "supported_with_conditions"
    assert body["customer_eligible"] is False
    assert body["authorization"] == "synthetic_internal"
    assert "no-store" in response.headers["cache-control"]
    assert state["reads"] == [] and state["wardrobe_reads"] == []


def test_owner_category_fit_changes_guidance_and_general_does_not_override(isolated):
    client, state = isolated
    state["profile"] = profile({
        "preferred_fits": ["slim"],
        "preferred_fits_by_category": {"bottoms": "relaxed"},
    })
    body = client.post(OWNER, json=evaluate(items=[item(category="bottoms")])).json()
    assert body["information"]["user_model"]["effective_fit"]["effective_fit"] == "relaxed"
    assert body["information"]["user_model"]["effective_fit"]["source"] == "category_specific"
    assert state["reads"] == [ALICE]


def test_actual_wardrobe_record_reaches_evaluator_and_owned_only_filters(isolated):
    client, state = isolated
    owned = wardrobe_item(item_id=uuid4())
    state["wardrobe"] = (owned,)
    body = evaluate(
        items=[item(item_id=str(owned.id), owned=True)],
        wants_alternatives=True,
        owned_only=True,
        candidate_items=[item(item_id="product-1", owned=False, price=20, currency="USD")],
    )
    response = client.post(OWNER, json=body)
    assert response.status_code == 200
    data = response.json()
    assert data["resolved_items"][0]["item"]["fit"] == "relaxed"
    assert all(alt["kind"] != "product" for alt in data["alternatives"])


def test_cross_owner_owned_reference_is_rejected(isolated):
    client, state = isolated
    foreign = wardrobe_item(item_id=uuid4(), user_id=BOB)
    state["wardrobe"] = (foreign,)
    response = client.post(
        OWNER,
        json=evaluate(items=[item(item_id=str(foreign.id), owned=True)]),
    )
    assert response.status_code == 404
    assert state["writes"] == []


def test_stored_size_label_does_not_establish_physical_fit(isolated):
    client, _ = isolated
    response = client.post(
        GUEST,
        json=evaluate(
            items=[item(size_label="M")],
            physical_fit_requested=True,
        ),
    )
    assert response.status_code == 200
    assert response.json()["physical_fit"]["status"] == "needs_information"


def test_compatible_measurements_are_descriptive_and_incompatible_are_withheld(isolated):
    client, _ = isolated
    body = evaluate(
        items=[item(measurements=[{
            "point": "waist", "value": 92, "kind": "garment",
        }])],
        physical_fit_requested=True,
    )
    # Guest has no body measurement, so the garment-only case is an honest gap.
    assert client.post(GUEST, json=body).json()["physical_fit"]["status"] == "needs_information"

    owner = isolated[0]
    # Owner body measurement is supplied through the profile style fields.
    # The API has no owner-body override; compatible comparison is covered by the service test below.


def test_vto_evidence_does_not_establish_physical_fit(isolated):
    client, _ = isolated
    data = client.post(
        GUEST,
        json=evaluate(items=[item()], virtual_tryon=True, physical_fit_requested=True),
    ).json()
    assert data["physical_fit"]["status"] == "evidence_insufficient"
    assert data["status"] != "knowledge_unavailable"


def test_continuation_answer_and_correction_do_not_persist(isolated):
    client, state = isolated
    initial = evaluate(items=[item()], wants_alternatives=True)
    first = client.post(GUEST, json=initial)
    assert first.status_code == 200
    token = first.headers.get("Garment-Continuation")
    if token:
        answered = client.post(
            GUEST,
            json=answer(
                token, first.json()["questions"][0]["question_id"],
                "owned_only", initial,
            ),
        )
        assert answered.status_code == 200
        assert answered.json()["learning"]["temporary_answers_applied"] is True
    corrected = client.post(GUEST, json=evaluate(items=[item(fit="slim")]))
    assert corrected.status_code == 200
    assert state["writes"] == []


def test_invalid_tampered_and_cross_owner_continuations_are_rejected(isolated, monkeypatch):
    client, state = isolated
    initial = evaluate(items=[item()])
    token = client.post(GUEST, json=initial).headers.get(
        "Garment-Continuation", ""
    )
    if token:
        assert client.post(
            GUEST, json=answer(token, "not-offered", "x", initial)
        ).status_code == 422
    assert client.post(
        GUEST, json=answer("fabricated", "x", "y", initial)
    ).status_code == 409

    owner_initial = evaluate(items=[item()])
    owner_token = client.post(OWNER, json=owner_initial).headers.get(
        "Garment-Continuation", ""
    )
    if owner_token:
        state["owner"] = BOB
        assert client.post(
            OWNER, json=answer(owner_token, "x", "y", owner_initial)
        ).status_code == 409


def test_expired_and_stale_eligibility_continuations_fail_closed(isolated, monkeypatch):
    client, state = isolated
    initial = evaluate(purpose="fit_direction")
    token = client.post(
        GUEST, json=initial
    ).headers.get("Garment-Continuation", "")
    assert token

    def expired(*args, **kwargs):
        raise jwt.ExpiredSignatureError("expired")

    monkeypatch.setattr(guidance.jwt, "decode", expired)
    assert client.post(
        GUEST, json=answer(token, "x", "y", initial)
    ).status_code == 409
    stale_gate = gi.GarmentKnowledgeGate(
        index=INDEX,
        unavailable_doc_ids=frozenset({gi.SUBJECT_RULES["fit"]}),
    )
    monkeypatch.setitem(app.dependency_overrides, guidance.get_garment_guidance_gate, lambda: stale_gate)
    response = client.post(GUEST, json=evaluate(items=[item()]))
    assert response.status_code == 503
    assert response.json()["status"] == "knowledge_unavailable"


def test_alternatives_respect_no_purchase_unknown_price_and_unavailable(isolated):
    client, _ = isolated
    data = client.post(
        GUEST,
        json=evaluate(
            items=[item()],
            wants_alternatives=True,
            no_purchase=True,
            candidate_items=[
                item(item_id="p1", owned=False, price=None, currency=None, available=True),
                item(item_id="p2", owned=False, price=10, currency="USD", available=False),
            ],
        ),
    ).json()
    assert all(alt["kind"] != "product" for alt in data["alternatives"])
    assert data["status"] in {"no_alternative", "supported_with_conditions"}


def test_guest_fit_direction_comparison(isolated):
    client, _ = isolated
    data = client.post(
        GUEST,
        json=evaluate(
            purpose="comparison",
            items=[item(item_id="a", fit="slim"), item(item_id="b", fit="relaxed")],
        ),
    ).json()
    assert data["dimensions"]["fit"]["status"] == "supported"
    assert data["resolved_items"][0]["fit"]["canonical_ids"] == ["slim-fit"]


def test_guest_clarification_answer_resolves_identity_without_persistence(isolated):
    client, state = isolated
    initial = evaluate(purpose="fit_direction")
    first = client.post(GUEST, json=initial)
    assert first.status_code == 200
    token = first.headers["Garment-Continuation"]
    question = first.json()["questions"][0]
    assert question["question_id"] == "garment_subtype"
    answered = client.post(
        GUEST, json=answer(token, question["question_id"], "trousers", initial)
    )
    assert answered.status_code == 200
    body = answered.json()
    assert body["resolved_items"][0]["subcategory"]["canonical_ids"] == ["trousers"]
    assert body["learning"]["temporary_answers_applied"] is True
    assert body["learning"]["persisted"] is False
    assert state["writes"] == []


def test_incompatible_measurement_definitions_are_not_compared():
    context = adapter.owner_context(
        profile(style_profile={"waist_circumference_cm": 80}), ()
    )
    result = adapter.evaluate_items(
        [item(measurements=[{
            "point": "waist", "value": 46, "kind": "garment",
            "definition": "flat_width",
        }])],
        context=context,
        gate=GATE,
        physical_fit_requested=True,
    )
    assert result is not None
    assert result.physical_fit["status"] == "evidence_insufficient"
    assert any(
        "incompatible" in finding["statement"]
        for finding in result.physical_fit["findings"]
    )


def test_incomplete_wardrobe_retrieval_is_exposed(isolated, monkeypatch):
    client, state = isolated
    state["wardrobe"] = (wardrobe_item(),)
    # Simulate a repository that reports more rows than it returns.
    class IncompleteWardrobe:
        def get_for_user(self, *, user_id, page, page_size):
            state["wardrobe_reads"].append(user_id)
            if page == 1:
                return list(state["wardrobe"]), 2
            return [], 2

        def get_by_ids(self, *, user_id, item_ids):
            return list(state["wardrobe"])

    monkeypatch.setitem(
        app.dependency_overrides,
        guidance.get_garment_guidance_wardrobe_repository,
        IncompleteWardrobe,
    )
    data = client.post(
        OWNER,
        json=evaluate(items=[item(category="tops")], wants_alternatives=True),
    ).json()
    assert data["information"]["retrieval"]["wardrobe_complete"] is False
    assert data["status"] == "evidence_insufficient"
    assert any(
        "retrieval was incomplete" in line for line in data["limitations"]
    )


def test_continuation_token_does_not_embed_initial_payload(isolated):
    client, _ = isolated
    response = client.post(GUEST, json=evaluate(purpose="fit_direction"))
    token = response.headers.get("Garment-Continuation", "")
    assert token
    state = jwt.decode(token, options={"verify_signature": False})["state"]
    assert set(state) == {"evaluation_digest", "answer_count"}
    assert state["answer_count"] == 0
    serialized = str(state)
    assert "measurements" not in serialized
    assert "profile" not in serialized
    assert "trousers" not in serialized


def test_continuation_binds_the_resubmitted_evaluation(isolated):
    client, _ = isolated
    initial = evaluate(purpose="fit_direction")
    token = client.post(
        GUEST, json=initial
    ).headers.get("Garment-Continuation", "")
    assert token
    question = client.post(GUEST, json=initial).json()["questions"][0]["question_id"]

    for substituted in (
        evaluate(purpose="comparison"),
        evaluate(purpose="fit_direction", items=[item()]),
        evaluate(purpose="fit_direction", desired_fit="slim"),
        evaluate(
            purpose="fit_direction",
            items=[item(measurements=[{
                "point": "waist", "value": 92, "kind": "garment",
            }])],
        ),
    ):
        response = client.post(
            GUEST, json=answer(token, question, "trousers", substituted)
        )
        assert response.status_code == 409
        assert response.json()["error"]["details"]["kind"] == (
            "garment_continuation_binding_mismatch"
        )
        assert client.post(GUEST, json=substituted).status_code == 200

    response = client.post(
        GUEST,
        json=answer(
            token, question, "trousers", initial,
            answers=({"key": "garment_subtype", "value": "trousers"},),
        ),
    )
    assert response.status_code == 409
    assert response.json()["error"]["details"]["kind"] == (
        "garment_continuation_history_mismatch"
    )


def test_unrelated_answer_is_rejected_when_a_question_exists(isolated):
    client, _ = isolated
    initial = evaluate(purpose="fit_direction")
    token = client.post(
        GUEST, json=initial
    ).headers["Garment-Continuation"]
    response = client.post(
        GUEST, json=answer(token, "not-offered", "x", initial)
    )
    assert response.status_code == 422


def test_default_route_fails_closed_without_gate(isolated, monkeypatch):
    client, state = isolated
    monkeypatch.delitem(app.dependency_overrides, guidance.get_garment_guidance_gate)
    for route in (GUEST, OWNER):
        response = client.post(route, json=evaluate(items=[item()]))
        assert response.status_code == 503
        assert response.json()["status"] == "knowledge_unavailable"
        assert response.json()["customer_eligible"] is False
    assert state["reads"] == [] and state["wardrobe_reads"] == []


def test_cross_feature_callable_seams(isolated):
    _, state = isolated
    owned = wardrobe_item(item_id=uuid4())
    state["wardrobe"] = (owned,)
    context = adapter.owner_context(state["profile"], state["wardrobe"])
    today = adapter.evaluate_today(
        SimpleNamespace(
            occasion="work",
            components=[SimpleNamespace(id=str(owned.id), name="Trousers", category="bottoms", color="navy", material="cotton")],
        ),
        profile=state["profile"], wardrobe=state["wardrobe"], gate=GATE,
    )
    assert today is not None and today.resolved_items[0]["item"]["fit"] == "relaxed"

    product = SimpleNamespace(
        id=uuid4(), title="Product trousers", category="bottoms", subcategory="trousers",
        attributes={"fit": "slim", "material": "cotton", "color": "navy"},
        price=20.0, currency="USD", availability=True,
    )
    discovery = adapter.evaluate_discovery_product(
        product, profile=state["profile"], wardrobe=state["wardrobe"], gate=GATE
    )
    assert discovery is not None and discovery.resolved_items[0]["fit"]["canonical_ids"] == ("slim-fit",)

    look = SimpleNamespace(slots={"bottom": {"itemId": str(owned.id), "source": "wardrobe", "title": "Trousers", "category": "bottoms"}})
    complete = adapter.evaluate_complete_look(
        look, profile=state["profile"], wardrobe=state["wardrobe"], gate=GATE
    )
    assert complete is not None

    outfit = SimpleNamespace(selected_occasion="work", components=[SimpleNamespace(id=str(owned.id), name="Trousers", category="bottoms", color="navy", material="cotton")])
    assert adapter.evaluate_outfit(outfit, profile=state["profile"], wardrobe=state["wardrobe"], gate=GATE) is not None
    assert adapter.evaluate_wardrobe_item(owned, profile=state["profile"], wardrobe=state["wardrobe"], gate=GATE) is not None
    vto = adapter.evaluate_vto(SimpleNamespace(garment_ids=[str(owned.id)]), profile=state["profile"], wardrobe=state["wardrobe"], gate=GATE)
    assert vto is not None and vto.physical_fit["status"] == "evidence_insufficient"
    assert context.source == "returning_owner"


def test_service_owner_measurement_comparison_is_descriptive_only():
    context = adapter.owner_context(
        profile(style_profile={"waist_circumference_cm": 80}),
        (),
    )
    result = adapter.evaluate_items(
        [item(measurements=[{"point": "waist", "value": 92, "kind": "garment"}])],
        context=context,
        gate=GATE,
        physical_fit_requested=True,
    )
    assert result is not None
    assert result.physical_fit["status"] in {"conditional", "evidence_insufficient"}
    assert "12.0 cm" in " ".join(
        finding["statement"] for finding in result.physical_fit["findings"]
    )


def test_guest_and_owner_are_consistent_without_owner_information(isolated):
    client, _ = isolated
    body = evaluate(items=[item()])
    guest = client.post(GUEST, json=body).json()
    owner = client.post(OWNER, json=body).json()
    for key in ("status", "coverage", "resolved_items"):
        assert guest[key] == owner[key]
    assert guest["information"]["user_model"]["source"] == "guest"
    assert owner["information"]["user_model"]["source"] == "returning_owner"
