"""D-01 STEP 1 ephemeral guest analysis tests (DB-free).

Covers the four unauthenticated synchronous endpoints
(`POST /v1/analysis/{hairstyle,outfit,grooming,garment}/ephemeral`):
guest result without sign-in, no Bearer, no `user_id` consumption, zero
database rows (the `get_db` dependency raises if touched), validation
before AI work, per-IP rate limiting, honest provider failures, and
untouched authenticated endpoints + current migration source head.

Vision adapters are stubbed at the router namespace (garment-test
precedent); the knowledge source is the real frozen catalog.
"""

from __future__ import annotations

import uuid
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import app.api.routers.analysis as analysis_router
from app.ai.vision_appearance_adapter import AppearanceAnalysisError, OllamaVisionAppearanceAdapter
from app.ai.vision_garment_adapter import GarmentAnalysisError
from app.application.analysis import (
    EphemeralGarmentAnalysis,
    EphemeralGroomingAnalysis,
    EphemeralHairstyleAnalysis,
)
from app.config.settings import clear_settings_cache
from app.domain.value_objects import AppearanceProfile, GarmentProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import TrustAnchor, sign_bundle_for_tests, verify_receipt_bundle_data

EPH_HAIR = "/v1/analysis/hairstyle/ephemeral"
EPH_OUTFIT = "/v1/analysis/outfit/ephemeral"
EPH_GROOM = "/v1/analysis/grooming/ephemeral"
EPH_GARMENT = "/v1/analysis/garment/ephemeral"

def _valid_jpeg_bytes() -> bytes:
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (120, 140, 160)).save(buf, format="JPEG")
    return buf.getvalue()


_VALID_JPEG_BYTES = _valid_jpeg_bytes()
JPEG = ("face.jpg", _VALID_JPEG_BYTES, "image/jpeg")


# --- stubs ------------------------------------------------------------------


class StubAppearancePort:
    """Recording appearance port. `mode`: ok | typed-failure | crash | no-face."""

    instances: list = []
    mode: str = "ok"

    adapter_id = "ollama-vision-v1"

    def __init__(self, *args, **kwargs) -> None:
        self.calls: list = []
        StubAppearancePort.instances.append(self)

    def analyze(self, *, media_ref, user_id, image_bytes=None):
        self.calls.append(
            {"media_ref": media_ref, "user_id": user_id, "image_bytes": image_bytes}
        )
        if StubAppearancePort.mode == "typed-failure":
            raise AppearanceAnalysisError("vision_unavailable")
        if StubAppearancePort.mode == "crash":
            raise RuntimeError("boom")
        face = "" if StubAppearancePort.mode == "no-face" else "oval"
        return AppearanceProfile(
            faceShape=face,
            skinTone="",
            bodyType="",
            styleType="",
            sourceRunId="",
        )


class StubGarmentPort:
    """Recording garment port. `mode`: ok | no-garment | crash."""

    instances: list = []
    mode: str = "ok"

    adapter_id = "ollama-garment-v1"

    def __init__(self, *args, **kwargs) -> None:
        self.calls: list = []
        StubGarmentPort.instances.append(self)

    def analyze(self, *, media_ref, user_id, image_bytes=None):
        self.calls.append(
            {"media_ref": media_ref, "user_id": user_id, "image_bytes": image_bytes}
        )
        if StubGarmentPort.mode == "no-garment":
            raise GarmentAnalysisError("no_garment_detected")
        if StubGarmentPort.mode == "crash":
            raise RuntimeError("boom")
        return GarmentProfile(
            category="tops",
            subcategory="oxford shirt",
            color="light blue",
            pattern="solid",
            material="cotton",
            style=None,
            fit=None,
            confidence=0.84,
            needs_review=False,
        )

    def validate_result(self, result) -> bool:
        return True


def _no_db():
    raise AssertionError("ephemeral request must never touch the database")


def _client(monkeypatch) -> TestClient:
    from app.main import app
    from app.infrastructure.db.session import get_db

    StubAppearancePort.instances = []
    StubAppearancePort.mode = "ok"
    StubGarmentPort.instances = []
    StubGarmentPort.mode = "ok"

    monkeypatch.setattr(
        analysis_router, "OllamaVisionAppearanceAdapter", StubAppearancePort
    )
    monkeypatch.setattr(
        analysis_router, "OllamaVisionGarmentAdapter", StubGarmentPort
    )
    # Proof of zero DB access: any session resolution explodes the request.
    monkeypatch.setitem(app.dependency_overrides, get_db, _no_db)
    return TestClient(app)


def _auth_client(monkeypatch) -> TestClient:
    """Client without the DB tripwire, for the authenticated endpoints
    (which legitimately resolve `get_db` after their auth dependency —
    unauthenticated calls 401 before ever reaching it)."""
    from app.main import app

    StubAppearancePort.mode = "ok"
    StubGarmentPort.mode = "ok"
    monkeypatch.setattr(
        analysis_router, "OllamaVisionAppearanceAdapter", StubAppearancePort
    )
    monkeypatch.setattr(
        analysis_router, "OllamaVisionGarmentAdapter", StubGarmentPort
    )
    return TestClient(app)


def _post_image(client: TestClient, path: str, files=None, **kwargs):
    return client.post(path, files=files or {"image": JPEG}, **kwargs)


# --- 200 results, no auth ----------------------------------------------------


def test_hairstyle_ephemeral_returns_snapshot_without_bearer(monkeypatch):
    resp = _post_image(_client(monkeypatch), EPH_HAIR)
    assert resp.status_code == 200
    body = resp.json()
    assert body["appearance"]["faceShape"] == "oval"
    assert body["recommendations"]["top"]["id"]
    assert "appearanceGuidance" not in body  # default DI provider is disabled
    assert "run_id" not in body
    assert "user_id" not in body
    # Transient correlation id names no persisted run.
    uuid.UUID(body["appearance"]["sourceRunId"])


def _synthetic_conditional_bundle():
    docs = deepcopy(corpus.load_documents())
    rule_ids = (
        "rule-hairstyle-french-crop-caesar-differentiation",
        "rule-hairstyle-natural-texture-dry-shape",
        "rule-hairstyle-crop-fringe-length-edge-feasibility",
    )
    rules = [doc for doc in docs if doc["doc_id"] in rule_ids]
    assert len(rules) == len(rule_ids)
    for doc in rules:
        doc["status"] = "published"  # isolated approved-equivalent fixture only
        doc["published_at"] = "2026-12-31T00:00:00Z"
        for claim in doc["claims"]:
            claim["review"] = {
                "reviewer": "reviewer-a", "document_version": doc["version"],
                "reviewed_at": "2026-12-31T00:00:00Z",
            }
    by_id = {doc["doc_id"]: doc for doc in docs}
    receipts = []
    for rule in rules:
        digest = corpus.qualitative_rule_digest(rule, by_id, release=False)
        receipt = {
            "receipt_id": f"synthetic-{rule['doc_id']}", "schema_version": 2,
            "doc_id": rule["doc_id"], "version": rule["version"],
            "purpose": "conditional_guidance", "state": "active",
            "corpus_digest": corpus.content_digest(docs),
            "review": {
                "decision": "approved", "digest": digest,
                "claims": [{
                    "claim_id": claim["claim_id"], "k4_reviewer": "reviewer-a",
                    "reviewed_at": "2026-12-31T00:00:00Z",
                    "qualification_ref": "synthetic-k4", "approval_event": "synthetic-review",
                } for claim in rule["claims"]],
            },
            "usage": {
                "decision": "approved", "digest": digest, "actor": "usage-approver-b",
                "decided_at": "2026-12-31T00:00:00Z", "scope": "Synthetic conditional explanation fixture",
                "usage_purpose": "conditional_guidance",
                "sources": sorted({
                    (ref["kind"], ref["doc_id"] if ref["kind"] == "local" else ref["reference"], ref.get("locator"))
                    for claim in rule["claims"] for ref in claim.get("evidence", ())
                }),
                "approval_event": "synthetic-usage",
            },
            "release": {
                "decision": "authorized",
                "digest": corpus.qualitative_rule_digest(rule, by_id, release=True),
                "actor": "release-owner-c", "decided_at": "2026-12-31T00:00:00Z",
                "approval_event": "synthetic-release",
            },
        }
        receipt["usage"]["sources"] = [
            {"kind": kind, "reference": ref, "locator": locator}
            for kind, ref, locator in receipt["usage"]["sources"]
        ]
        receipts.append(receipt)
    secret = b"isolated-synthetic-conditional-guidance-only"
    anchor = TrustAnchor(
        authority_id="synthetic-authority", trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        hmac_secret=secret, require_hmac=True, test_only=True,
    )
    raw = {"format_version": 1, "bundle_id": "synthetic-conditional", "receipts": receipts}
    bundle = verify_receipt_bundle_data(
        sign_bundle_for_tests(raw, authority_id=anchor.authority_id, hmac_secret=secret),
        documents=docs, trust_anchor=anchor,
    )
    assert len(bundle.approvals) == len(rule_ids), bundle.diagnostics
    return bundle, docs


def test_hairstyle_conditional_response_isolated_from_recommendations(monkeypatch):
    from app.main import app

    client = _client(monkeypatch)
    baseline = _post_image(client, EPH_HAIR).json()
    bundle, docs = _synthetic_conditional_bundle()
    app.dependency_overrides[analysis_router.get_hairstyle_conditional_bundle] = lambda: bundle
    app.dependency_overrides[analysis_router.get_hairstyle_conditional_documents] = lambda: docs
    try:
        governed = _post_image(client, EPH_HAIR)
        assert governed.status_code == 200, governed.text
        body = governed.json()
        assert body["recommendations"] == baseline["recommendations"]
        assert body["appearanceGuidance"]["purpose"] == "conditional_guidance"
        assert body["appearanceGuidance"]["customerEligible"] is False
        assert body["appearanceGuidance"]["claims"]
        assert "natural_front_direction" in body["appearanceGuidance"]["unknownInformation"]
    finally:
        app.dependency_overrides.pop(analysis_router.get_hairstyle_conditional_bundle, None)
        app.dependency_overrides.pop(analysis_router.get_hairstyle_conditional_documents, None)


@pytest.mark.parametrize("endpoint", [EPH_HAIR, EPH_OUTFIT])
def test_hair_beard_observations_are_ephemeral(monkeypatch, endpoint):
    client = _client(monkeypatch)
    calls = []

    def chat(**request):
        calls.append(request)
        return {
            "face_shape": "oval", "confidence": 0.9,
            "hair_beard": {"beard_present": {"value": False, "visibility": "clear"}},
        }

    monkeypatch.setattr(analysis_router, "OllamaVisionAppearanceAdapter", lambda: (
        OllamaVisionAppearanceAdapter(chat_fn=chat)
    ))
    response = _post_image(client, endpoint)
    assert response.status_code == 200
    result = response.json()
    evidence = result["hairBeardObservations"]["beardPresent"]
    assert evidence["value"] is False
    assert evidence["source_run_id"] == result["appearance"]["sourceRunId"]
    assert evidence["confidence"] is None
    assert len(calls) == 1


@pytest.mark.parametrize("endpoint", [EPH_HAIR, EPH_OUTFIT])
def test_skin_body_observations_are_ephemeral_and_face_scoped(monkeypatch, endpoint):
    client = _client(monkeypatch)
    monkeypatch.setattr(analysis_router, "OllamaVisionAppearanceAdapter", lambda: (
        OllamaVisionAppearanceAdapter(
            skin_reference={"c02": "Synthetic shade fixture"},
            chat_fn=lambda **_: {
                "face_shape": "oval", "confidence": 0.9,
                "skin_body": {
                    "skin_tone": {
                        "value": "c02", "visibility": "clear",
                        "lighting": "usable", "surface": "unobstructed",
                    },
                    "body_type": {
                        "value": "slim", "visibility": "clear", "framing": "full_body",
                        "silhouette": "clear", "pose": "neutral", "perspective": "undistorted",
                    },
                },
            },
        )
    ))
    response = _post_image(client, endpoint)
    assert response.status_code == 200
    result = response.json()
    batch = result["skinBodyObservations"]
    assert set(batch) == {"skinTone"}
    assert batch["skinTone"]["value"] == "c02"
    assert batch["skinTone"]["source_run_id"] == result["appearance"]["sourceRunId"]
    assert result["appearance"]["skinTone"] == ""


def test_outfit_ephemeral_returns_snapshot_without_bearer(monkeypatch):
    resp = _post_image(_client(monkeypatch), EPH_OUTFIT)
    assert resp.status_code == 200
    body = resp.json()
    assert body["appearance"]["faceShape"] == "oval"
    assert body["recommendations"]["top"]["id"]
    assert body["garment"]["category"] == "tops"
    assert body["garment"]["sourceRunId"] == body["appearance"]["sourceRunId"]
    assert "garment_error" not in body
    assert "appearance_error" not in body
    assert "run_id" not in body
    uuid.UUID(body["appearance"]["sourceRunId"])
    # Both branches receive the same bytes and the same transient identity.
    appearance_call = StubAppearancePort.instances[0].calls[0]
    garment_call = StubGarmentPort.instances[0].calls[0]
    assert garment_call["user_id"] == appearance_call["user_id"]
    assert garment_call["image_bytes"] == appearance_call["image_bytes"]


def test_grooming_ephemeral_returns_snapshot_for_request_profile(monkeypatch):
    resp = _client(monkeypatch).post(
        EPH_GROOM, json={"face_shape": "Oval", "skin_tone": "medium"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["appearance"]["faceShape"] == "Oval"
    assert body["recommendations"]["top"]["id"]
    assert "run_id" not in body
    uuid.UUID(body["appearance"]["sourceRunId"])


@pytest.mark.parametrize("endpoint", [EPH_HAIR, EPH_OUTFIT])
@pytest.mark.parametrize("skin,body,expected", [
    (" W02 ", "athletic", ("w02", "")),
    ("unsupported", " Curvy ", ("", "curvy")),
])
def test_new_scan_observations_use_m1_skin_and_body_values(monkeypatch, endpoint, skin, body, expected):
    client = _client(monkeypatch)
    monkeypatch.setattr(StubAppearancePort, "analyze", lambda self, **kwargs: AppearanceProfile(
        faceShape=" Rectangle ", skinTone=skin, bodyType=body, styleType="invented archetype",
    ))
    response = _post_image(client, endpoint)
    assert response.status_code == 200
    appearance = response.json()["appearance"]
    assert (appearance["skinTone"], appearance["bodyType"]) == expected
    assert appearance["faceShape"] == "rectangular"
    assert appearance["styleType"] == ""


def test_grooming_ephemeral_attaches_facial_profile_from_request(monkeypatch):
    resp = _client(monkeypatch).post(
        EPH_GROOM, json={"face_shape": "Oval", "skin_tone": "medium"}
    )
    assert resp.status_code == 200
    facial = resp.json()["facialProfile"]
    face = facial["subjects"]["face_shape"]
    assert face["value"] == "oval"
    assert face["source"] == "user"
    assert face["status"] == "unknown"
    assert face["confirmed_by_user"] is False
    assert face["confidence"] is None


def test_ephemeral_beard_styles_use_existing_catalog_preference(monkeypatch):
    from app.application import analysis

    original = analysis.recommend_grooming
    seen = []

    def capture(knowledge, appearance, preferences):
        seen.append(preferences.preferredLookIds)
        return original(knowledge, appearance, preferences)

    monkeypatch.setattr(analysis, "recommend_grooming", capture)
    client = _client(monkeypatch)
    for style in (" Goatee ", "", "unrecognized"):
        response = client.post(EPH_GROOM, json={"face_shape": "oval", "beard_style": style})
        assert response.status_code == 200
    assert seen == [{"structured_goatee"}, set(), set()]


def test_garment_ephemeral_returns_observation_without_bearer(monkeypatch):
    resp = _post_image(_client(monkeypatch), EPH_GARMENT)
    assert resp.status_code == 200
    body = resp.json()
    assert body["category"] == "tops"
    assert body["color"] == "light blue"
    assert body["confidence"] == 0.84
    assert "run_id" not in body
    uuid.UUID(body["sourceRunId"])


def test_garbage_bearer_is_ignored_not_required(monkeypatch):
    client = _client(monkeypatch)
    for path, kwargs in (
        (EPH_HAIR, {}),
        (EPH_OUTFIT, {}),
        (EPH_GARMENT, {}),
    ):
        resp = client.post(
            path,
            files={"image": JPEG},
            headers={"Authorization": "Bearer nonsense"},
        )
        assert resp.status_code == 200, path
    resp = client.post(
        EPH_GROOM,
        json={"face_shape": "Oval"},
        headers={"Authorization": "Bearer nonsense"},
    )
    assert resp.status_code == 200


def test_correlation_ids_are_unique_per_request(monkeypatch):
    client = _client(monkeypatch)
    first = _post_image(client, EPH_GARMENT).json()["sourceRunId"]
    second = _post_image(client, EPH_GARMENT).json()["sourceRunId"]
    assert first != second


def test_adapter_receives_transient_key_seed_never_a_user(monkeypatch):
    client = _client(monkeypatch)
    _post_image(client, EPH_HAIR)
    call = StubAppearancePort.instances[0].calls[0]
    assert call["image_bytes"].startswith(b"\xff\xd8\xff")
    assert call["media_ref"]["sizeBytes"] == len(_VALID_JPEG_BYTES)
    # Transient UUID seed: parseable, used for the media key only.
    seed = str(call["user_id"])
    uuid.UUID(seed)
    assert call["media_ref"]["key"].startswith(f"users/{seed}/scans/")
    assert "contentHash" in call["media_ref"]


# --- no user_id accepted ------------------------------------------------------


def test_user_id_query_param_is_ignored(monkeypatch):
    client = _client(monkeypatch)
    ghost = str(uuid.uuid4())
    resp = client.post(f"{EPH_HAIR}?user_id={ghost}", files={"image": JPEG})
    assert resp.status_code == 200
    assert ghost not in resp.text


def test_user_id_json_field_is_ignored(monkeypatch):
    resp = _client(monkeypatch).post(
        EPH_GROOM,
        json={"face_shape": "Oval", "user_id": str(uuid.uuid4())},
    )
    assert resp.status_code == 200
    assert "user_id" not in resp.json()


# --- zero database writes (proven by the raising get_db override) -------------


def test_ephemeral_requests_never_touch_the_database(monkeypatch):
    # Every 200 above already passed through the raising get_db override;
    # this pins the proof explicitly across all four endpoints.
    client = _client(monkeypatch)
    assert _post_image(client, EPH_HAIR).status_code == 200
    assert _post_image(client, EPH_OUTFIT).status_code == 200
    assert _post_image(client, EPH_GARMENT).status_code == 200
    assert (
        client.post(EPH_GROOM, json={"face_shape": "Oval"}).status_code == 200
    )


# --- validation before AI work -------------------------------------------------


def test_invalid_image_type_rejected(monkeypatch):
    client = _client(monkeypatch)
    resp = client.post(
        EPH_HAIR, files={"image": ("face.txt", b"not-an-image", "text/plain")}
    )
    assert resp.status_code == 422
    assert StubAppearancePort.instances == []


def test_missing_image_rejected(monkeypatch):
    assert _client(monkeypatch).post(EPH_HAIR).status_code == 422


def test_empty_image_rejected(monkeypatch):
    client = _client(monkeypatch)
    resp = client.post(EPH_GARMENT, files={"image": ("empty.jpg", b"", "image/jpeg")})
    assert resp.status_code == 422
    # Port may be constructed by the router, but analyze must never run.
    assert sum(len(i.calls) for i in StubGarmentPort.instances) == 0


def test_invalid_grooming_profile_rejected(monkeypatch):
    client = _client(monkeypatch)
    # Missing face_shape (pydantic).
    assert client.post(EPH_GROOM, json={}).status_code == 422
    # Empty / whitespace face_shape (use-case honesty: no invented default).
    assert client.post(EPH_GROOM, json={"face_shape": "   "}).status_code == 422
    # Wrong type (pydantic).
    assert client.post(EPH_GROOM, json={"face_shape": 5}).status_code == 422
    # Overlong input (bounded request contract).
    assert (
        client.post(EPH_GROOM, json={"face_shape": "x" * 201}).status_code == 422
    )


def test_no_face_detected_is_honest_failure(monkeypatch):
    client = _client(monkeypatch)
    StubAppearancePort.mode = "no-face"
    resp = _post_image(client, EPH_HAIR)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


# --- honest provider failures --------------------------------------------------


def test_typed_analyzer_failure_keeps_reason(monkeypatch):
    client = _client(monkeypatch)
    StubAppearancePort.mode = "typed-failure"
    resp = _post_image(client, EPH_HAIR)
    assert resp.status_code == 422
    assert "vision_unavailable" in resp.text


def test_outfit_no_face_keeps_garment_result(monkeypatch):
    client = _client(monkeypatch)
    StubAppearancePort.mode = "no-face"
    resp = _post_image(client, EPH_OUTFIT)
    assert resp.status_code == 200
    body = resp.json()
    assert body["garment"]["category"] == "tops"
    assert body["appearance_error"] == {"reason": "no_face_detected"}
    assert "appearance" not in body
    assert "confidence" not in body
    assert "recommendations" not in body


def test_outfit_garment_failure_keeps_appearance_result(monkeypatch):
    client = _client(monkeypatch)
    StubGarmentPort.mode = "no-garment"
    resp = _post_image(client, EPH_OUTFIT)
    assert resp.status_code == 200
    body = resp.json()
    assert body["appearance"]["faceShape"] == "oval"
    assert body["garment_error"] == {"reason": "no_garment_detected"}
    assert "garment" not in body


def test_outfit_typed_appearance_failure_keeps_garment(monkeypatch):
    client = _client(monkeypatch)
    StubAppearancePort.mode = "typed-failure"
    resp = _post_image(client, EPH_OUTFIT)
    assert resp.status_code == 200
    assert resp.json()["appearance_error"] == {"reason": "vision_unavailable"}


def test_outfit_both_typed_failures_keep_both_reasons(monkeypatch):
    client = _client(monkeypatch)
    StubAppearancePort.mode = "typed-failure"
    StubGarmentPort.mode = "no-garment"
    resp = _post_image(client, EPH_OUTFIT)
    assert resp.status_code == 422
    body = resp.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    reasons = {d["error"] for d in body["details"]["field_errors"]}
    assert reasons == {"vision_unavailable", "no_garment_detected"}


def test_outfit_both_crashes_are_503_never_fake(monkeypatch):
    client = _client(monkeypatch)
    StubAppearancePort.mode = "crash"
    StubGarmentPort.mode = "crash"
    resp = _post_image(client, EPH_OUTFIT)
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "AI_FAILURE"


def test_outfit_one_typed_one_crash_is_503(monkeypatch):
    client = _client(monkeypatch)
    StubAppearancePort.mode = "no-face"
    StubGarmentPort.mode = "crash"
    resp = _post_image(client, EPH_OUTFIT)
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "AI_FAILURE"


def test_no_garment_detected_is_honest_failure(monkeypatch):
    client = _client(monkeypatch)
    StubGarmentPort.mode = "no-garment"
    resp = _post_image(client, EPH_GARMENT)
    assert resp.status_code == 422
    assert "no_garment_detected" in resp.text


def test_garment_crash_is_503_never_fake(monkeypatch):
    client = _client(monkeypatch)
    StubGarmentPort.mode = "crash"
    resp = _post_image(client, EPH_GARMENT)
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "AI_FAILURE"


# --- rate limiting --------------------------------------------------------------


def test_ephemeral_rate_limit_returns_429(monkeypatch):
    from app.api import rate_limit

    monkeypatch.setenv("FANSIVIBE_RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("FANSIVIBE_RATE_LIMIT_EPHEMERAL_PER_MINUTE", "1")
    monkeypatch.setenv("FANSIVIBE_RATE_LIMIT_WINDOW_S", "60")
    clear_settings_cache()
    rate_limit.reset()
    try:
        client = _client(monkeypatch)
        assert _post_image(client, EPH_GARMENT).status_code == 200
        limited = _post_image(client, EPH_GARMENT)
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "RATE_LIMITED"
    finally:
        rate_limit.reset()
        clear_settings_cache()


# --- use-case units --------------------------------------------------------------


def test_hairstyle_use_case_writes_nothing_by_construction():
    import inspect

    # No repository/session port exists on the constructor or call: the
    # use case is incapable of database writes by construction.
    params = inspect.signature(EphemeralHairstyleAnalysis.__init__).parameters
    assert set(params) == {
        "self", "knowledge", "appearance_port", "enrich",
        "conditional_bundle", "conditional_documents",
    }
    call_params = inspect.signature(EphemeralHairstyleAnalysis.__call__).parameters
    assert set(call_params) == {"self", "image"}
    use_case = EphemeralHairstyleAnalysis(
        knowledge=CatalogKnowledgeSource(),
        appearance_port=StubAppearancePort(),
    )
    assert use_case is not None


def test_grooming_engine_failure_is_503():
    class _EmptyKnowledge:
        knowledge_version = "test"

        def lookup_grooming_look(self, look_id):
            return None

    # Empty catalog → no candidates → KnowledgeError → honest 503.
    use_case = EphemeralGroomingAnalysis(knowledge=_EmptyKnowledge())
    with pytest.raises(Exception) as exc_info:
        use_case(face_shape="Oval")
    assert getattr(exc_info.value, "status_code", None) == 503


def test_garment_use_case_takes_no_repositories():
    import inspect

    params = inspect.signature(EphemeralGarmentAnalysis.__init__).parameters
    assert set(params) == {"self", "garment_port"}


# --- authenticated surface + migrations untouched ---------------------------------


def test_authenticated_endpoints_still_require_auth(monkeypatch):
    client = _auth_client(monkeypatch)
    for path, kwargs in (
        ("/v1/analysis/hairstyle", {"data": {}}),
        ("/v1/analysis/outfit", {}),
        ("/v1/analysis/grooming", {"json": {}}),
        ("/v1/analysis/garment", {}),
    ):
        resp = client.post(path, **kwargs)
        assert resp.status_code in (401, 422), (path, resp.status_code)
    # No-auth image submits are 401, never routed to ephemeral logic.
    resp = client.post(
        "/v1/analysis/garment", files={"image": JPEG}
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "AUTHENTICATION_ERROR"


def test_migration_head_is_current():
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config("alembic.ini")
    config.set_main_option("script_location", "alembic")
    script = ScriptDirectory.from_config(config)
    # D2 added 0026 (discovery foundation); D5 added 0027 (observations);
    # 0042 added user attribute history; subsequent migrations (e.g. 0043-0045)
    # extend the same single linear head.
    heads = tuple(script.get_heads())
    assert len(heads) == 1, f"expected single alembic head, found: {heads}"

    chain = [rev.revision for rev in script.walk_revisions(base="0024", head=heads[0])]
    assert "0042" in chain
    assert "0041" in chain
    assert chain.index("0042") < chain.index("0041")
    assert chain[-4:] == ["0027", "0026", "0025", "0024"]

    rev27 = script.get_revision("0027")
    assert rev27 is not None
    assert rev27.down_revision == "0026"
    rev26 = script.get_revision("0026")
    assert rev26 is not None
    assert rev26.down_revision == "0025"
    rev25 = script.get_revision("0025")
    assert rev25 is not None
    assert rev25.down_revision == "0024"


def test_qc04_mounted_guest_photo_dispositions_preserve_independent_evidence(monkeypatch):
    from app.ai.mediapipe_face_adapter import build_raw_mediapipe_output_from_landmarks
    from app.application.facial_profile import FacialProfileService
    from app.domain.facial_interpretation import FacialInterpretationEngine
    from tests.test_wp_m3_4_face_intelligence import _neutral_pose, _symmetric_landmarks

    probe = FacialInterpretationEngine().interpret(
        build_raw_mediapipe_output_from_landmarks(
            landmarks=_symmetric_landmarks(), width=512, height=512,
            pose=_neutral_pose(roll_deg=-45.0), model_version="synthetic",
        )
    ).profile
    monkeypatch.setattr(
        FacialProfileService, "run_mediapipe_safe", lambda self, **_: (probe, None),
    )
    response = _post_image(_client(monkeypatch), EPH_HAIR)
    assert response.status_code == 200
    result = response.json()
    quality = result["suitabilityDiagnostics"]
    assert quality["genericImageValid"] is True
    assert quality["domainSuitability"]["face"]["metadata"]["pose_quality"] == "geometry_eligible"
    assert result["attributeAssessability"]["face_proportions"]["is_experimental_proxy"]
    assert result["attributeAssessability"]["facial_symmetry"]["status"] == "unassessable"
    assert result["observationDispositions"]["facial_symmetry"] == "insufficient_evidence"
    assert result["observationUncertainty"]["facial_symmetry"]["calibrated_probability"] is None
    assert result["appearance"]["faceShape"] == "oval"
    assert result["recaptureGuidance"]["guidance"] == []
    assert result["recaptureGuidance"]["manual_fallback_available"] is True
    assert "raw_measurements_snapshot" not in result["facialProfile"]
    head_pose = result["facialProfile"]["subjects"]["facial_landmarks"]["value"]["head_pose"]
    assert head_pose["recommended_action"] is None
    assert not {"yaw_deg", "pitch_deg", "roll_deg"}.intersection(head_pose)
