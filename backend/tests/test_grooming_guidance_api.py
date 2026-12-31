"""Versioned grooming guidance with isolated synthetic admission and owner fixtures."""

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID

import jwt
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.errors import ApiError
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import grooming_guidance as guidance
from app.api.routers.analysis import _run_record_to_schema
from app.application.grooming_eligible import GroomingAdmission
from app.application.grooming_pilot import COMFORT, REVERSIBLE
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.data.ffo.eligibility import Withdrawals
from app.domain.ports.repositories import AnalysisRunRecord
from app.infrastructure.db.session import get_db
from app.main import app
from tests.test_grooming_interaction import owner
from tests.test_grooming_pilot import FULL, regions
from tests.test_grooming_shared_eligible import BROW, release, terms  # noqa: F401
from tests.test_saved_looks_use_case import _make

OWNER = "/v1/analysis/grooming/guidance/v1"
GUEST = OWNER + "/ephemeral"
VERSION = "k8r4.v1"
ALICE = UUID(int=1)
BOB = UUID(int=2)


def initial(*objectives, journey="grooming", profiles=(), **context):
    return {"operation": "evaluate", "contract_version": VERSION, "journey": journey,
            "selection": {"profiles": list(profiles), "general": list(objectives), "context": context}}


def brow(**extra):
    return initial(("eyebrow_refinement", "brows"), regions={"brows": {"clear_view": True}}, **extra)


def answer(token, key="tools", value=("comb",)):
    return {"operation": "answer", "contract_version": VERSION, "continuation": token,
            "answer": {"key": key, "value": value}}


@pytest.fixture(scope="module")
def synthetic(terms):
    fixture, grants, pins = release(terms)
    return fixture.boundary(), grants, pins


@pytest.fixture
def isolated(monkeypatch, synthetic):
    boundary, grants, pins = synthetic
    state = {"withdrawals": Withdrawals(1), "owner": ALICE,
             "record": owner({"beard_color": "PRIVATE-OWNER-SNAPSHOT"}, {"max_budget": 0}), "reads": []}
    admission = GroomingAdmission(boundary, grants, lambda: state["withdrawals"])

    def no_db():
        pytest.fail("Guidance must not access a database through an isolated request")

    class Owners:
        def get_profile(self, *, user_id):
            state["reads"].append(user_id)
            return state["record"]

    overrides = {
        get_db: no_db,
        get_current_user_id: lambda: state["owner"],
        guidance.get_grooming_owner_repository: Owners,
        guidance.get_grooming_admission: lambda: admission,
        ephemeral_rate_limit: lambda: None,
    }
    for dependency, provider in overrides.items():
        monkeypatch.setitem(app.dependency_overrides, dependency, provider)
    return TestClient(app), state, pins


def test_default_disabled_for_both_routes_and_no_profile_reads(isolated, monkeypatch):
    client, state, _ = isolated
    monkeypatch.delitem(app.dependency_overrides, guidance.get_grooming_admission)
    for route in (GUEST, OWNER):
        response = client.post(route, json=brow(tools=["comb"]))
        assert response.status_code == 503 and response.json()["status"] == "knowledge_unavailable"
        assert response.json()["assessments"] == [] and response.json()["customer_eligible"] is False
        assert "Grooming-Continuation" not in response.headers
    assert state["reads"] == []


def test_conditional_sidecar_does_not_change_k8_assessment(isolated, monkeypatch):
    client, _, _ = isolated
    payload = initial(journey="beard", profiles=["grooming-short-boxed-beard"], regions={})
    baseline = client.post(GUEST, json=payload)
    assert baseline.status_code == 200
    bundle = ReceiptBundleResult(
        bundle_status="verified", bundle_digest="synthetic", approvals={}, diagnostics=(),
        is_trusted=True, test_only=True,
    )
    monkeypatch.setitem(app.dependency_overrides, guidance.get_conditional_grooming_bundle, lambda: bundle)
    monkeypatch.setitem(app.dependency_overrides, guidance.get_conditional_grooming_documents, lambda: [])
    monkeypatch.setattr(guidance, "resolve_conditional_guidance", lambda *args, **kwargs: ({
        "claim_id": "synthetic-beard-guidance", "receipt_purpose": "conditional_guidance",
        "support": "limited", "conditions": {"coverage": "observed"},
        "limitations": ("Synthetic fixture only",),
    },))
    governed = client.post(GUEST, json=payload)
    assert governed.status_code == 200
    body = governed.json()
    assert body["status"] == baseline.json()["status"]
    assert body["assessments"] == baseline.json()["assessments"]
    assert body["authorization"] == "synthetic_only" and body["customer_eligible"] is False
    assert body["conditional_guidance"][0]["receipt_purpose"] == "conditional_guidance"


@pytest.mark.parametrize("bad", [
    {"contract_version": "k8e4.v1"},
    {"owner_id": "some-other-owner"},
    {"authorization": "synthetic_only"},
    {"release": {"grant": True}},
    {"selection": {"general": [["invalid-objective", None]]}},
    {"selection": {"general": [["eyebrow_refinement", "chin"]]}},
    {"journey": "beard", "selection": {"profiles": ["grooming-unknown"]}},
    {"selection": {"general": [["eyebrow_refinement", "brows"]] * 4}},
    {"selection": {"general": [["eyebrow_refinement", "brows"]], "context": {"immediate_minutes": 1441}}},
    {"selection": {"general": [["eyebrow_refinement", "brows"]],
                   "context": {"regions": {"brows": {"clear_view": "true"}}}}},
    {"selection": {"general": [["eyebrow_refinement", "brows"]], "context": {"tools": ["comb"] * 13}}},
    {"selection": {"general": [["eyebrow_refinement", "brows"]],
                   "context": {"boundary_confirmations": {"boundary:brows": True}}}},
])
def test_request_cannot_supply_unbounded_invalid_or_authority_fields(isolated, bad):
    client, state, _ = isolated
    response = client.post(GUEST, json={**brow(), **bad})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert state["reads"] == []


def test_guest_questions_answers_corrections_and_replay_do_not_read_owner(isolated):
    client, state, _ = isolated
    first = client.post(GUEST, json=brow())
    assert first.status_code == 200
    assert "no-store" in first.headers["Cache-Control"]
    assert first.json()["questions"][0]["key"] == "tools"
    token = first.headers["Grooming-Continuation"]
    payload = answer(token)
    answered = client.post(GUEST, json=payload)
    assert answered.status_code == 200 and answered.json()["assessments"][0]["actions"]
    assert answered.json() == client.post(GUEST, json=payload).json()
    corrected = client.post(GUEST, json=answer(answered.headers["Grooming-Continuation"], value=[]))
    assert corrected.status_code == 200
    assert corrected.json()["status"] == "unavailable_prerequisite"
    assert state["reads"] == []


def test_owner_context_is_trusted_fresh_and_excluded_from_response(isolated):
    client, state, _ = isolated
    first = client.post(OWNER, json=brow())
    state["record"] = replace(state["record"], preferences={"max_budget": 10})
    updated = client.post(OWNER, json=answer(first.headers["Grooming-Continuation"]))
    guest = client.post(GUEST, json=brow(tools=["comb"]))
    assert updated.json() == guest.json()
    assert "PRIVATE-OWNER-SNAPSHOT" not in updated.text
    assert state["reads"] == [ALICE, ALICE]


def test_principal_binding_rejects_cross_owner_and_cross_journey_before_profile_read(isolated):
    client, state, _ = isolated
    owner_token = client.post(OWNER, json=brow()).headers["Grooming-Continuation"]
    guest_token = client.post(GUEST, json=brow()).headers["Grooming-Continuation"]
    state["owner"] = BOB
    for route, token in ((OWNER, owner_token), (GUEST, owner_token), (OWNER, guest_token)):
        response = client.post(route, json=answer(token))
        assert response.status_code == 409
        assert response.json()["error"]["details"]["kind"] == "invalid_grooming_continuation"
    assert state["reads"] == [ALICE]
    assert client.post(OWNER, json=brow()).status_code == 404
    assert state["reads"] == [ALICE, BOB]


def test_authentication_is_required_for_owner_even_when_guest_is_usable(isolated, monkeypatch):
    client, _, _ = isolated
    monkeypatch.delitem(app.dependency_overrides, get_current_user_id)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())
    assert client.post(OWNER, json=brow()).status_code == 401
    assert client.post(GUEST, json=brow()).status_code == 200


def test_invalid_unrelated_fabricated_expired_and_oversized_continuation(isolated):
    client, _, _ = isolated
    token = client.post(GUEST, json=brow()).headers["Grooming-Continuation"]
    assert client.post(GUEST, json=answer(token, value=["raw-invalid-tool"])).status_code == 422
    assert client.post(GUEST, json=answer(token, key="cadence", value="daily")).status_code == 422
    assert client.post(GUEST, json=answer("fabricated")).status_code == 409
    assert client.post(GUEST, json=answer("x" * 16385)).status_code == 422
    key = guidance._continuation_key(None)
    claims = jwt.decode(token, key, algorithms=["HS256"], audience=guidance._AUDIENCE)
    expired = jwt.encode({**claims, "exp": claims["iat"] - 1}, key, algorithm="HS256")
    assert client.post(GUEST, json=answer(expired)).status_code == 409


def test_recheck_optional_then_essential_withdrawal_before_answer(isolated):
    client, state, pins = isolated
    token = client.post(GUEST, json=brow()).headers["Grooming-Continuation"]
    pin = pins[BROW, REVERSIBLE]
    state["withdrawals"] = Withdrawals(1, claims=frozenset({(pin.document_id, pin.revision, pin.claim_id)}))
    result = client.post(GUEST, json=answer(token))
    assert result.status_code == 200 and result.json()["assessments"][0]["actions"]
    assert all(note["dimension"] != "alternative" for note in result.json()["assessments"][0]["findings"])
    pin = pins[BROW, COMFORT]
    state["withdrawals"] = Withdrawals(1, claims=frozenset({(pin.document_id, pin.revision, pin.claim_id)}))
    result = client.post(GUEST, json=answer(token))
    assert result.status_code == 503 and result.json()["status"] == "knowledge_unavailable"
    assert all(not item["actions"] for item in result.json()["assessments"])


def test_representative_typed_beard_composition_support_and_hold(isolated):
    client, _, _ = isolated
    cases = [
        (initial(journey="beard", profiles=[FULL], regions=regions(length="medium")),
         "beard_profile", "conditional_guidance"),
        (initial(("combined_minimal", None), journey="composed",
                 activities=["eyebrow_refinement", "neckline_refinement"],
                 regions={"brows": {"clear_view": True}}, tools=["comb"]),
         "composed_activities", "partial_guidance"),
        (initial(("tools", None), journey="supporting", requested_activity="eyebrow_refinement", tools=["comb"]),
         "supporting_information", "conditional_guidance"),
        (brow(tools=["comb"], reported_discomfort="recurring"), "general_guidance", "comfort_hold"),
    ]
    for request, result_type, status in cases:
        result = client.post(GUEST, json=request)
        assert result.status_code == 200
        item, = result.json()["assessments"]
        assert item["result_type"] == result_type and item["status"] == status
        assert "recommendations" not in result.json()


def test_processing_exception_is_typed_and_sanitized(isolated, monkeypatch):
    client, _, _ = isolated

    def fail(_owner_id):
        raise RuntimeError("PRIVATE-BACKEND-FAILURE")

    monkeypatch.setattr(guidance, "_continuation_key", fail)
    result = client.post(GUEST, json=brow())
    assert result.status_code == 503 and result.json()["status"] == "processing_failure"
    assert "PRIVATE-BACKEND-FAILURE" not in result.text


def test_typed_snapshot_passes_backend_read_projection_but_save_is_rejected_without_writes(isolated):
    client, state, _ = isolated
    snapshot = client.post(GUEST, json=brow(tools=["comb"])).json()
    record = AnalysisRunRecord(
        id=UUID(int=3), run_type="grooming", status="completed", engine_version="fixture",
        created_at=datetime.now(timezone.utc), completed_at=None, input_media=None,
        result=snapshot, error=None,
    )
    assert _run_record_to_schema(record).result == snapshot
    save, rows, signals = _make()
    with pytest.raises(ApiError) as error:
        save(user_id=ALICE, look_id=None, title="Synthetic guidance",
             snapshot=snapshot, source_context="grooming", idempotency_key="typed-guidance")
    assert error.value.status_code == 422
    assert not rows.rows and not signals.signals and rows.commits == 0
    assert state["reads"] == []
