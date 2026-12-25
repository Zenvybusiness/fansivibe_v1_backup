"""Focused tests for the production Ollama vision appearance adapter.

All provider I/O is faked through the injectable ``chat_fn`` transport
boundary — no network, no paid/external calls. Proves actual-bytes
analysis, canonical output, confidence semantics, honest failures,
privacy (no bytes in logs/errors), non-use of the development adapter,
port injection, and ``CreateHairstyleImageRun`` integration.
"""

from __future__ import annotations

import base64
import io
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx
import pytest

from app.ai.vision_appearance_adapter import (
    ADAPTER_ID,
    LOW_CONFIDENCE_FLOOR,
    AppearanceAnalysisError,
    OllamaVisionAppearanceAdapter,
)
from app.domain.ports.appearance_analysis import AppearanceAnalysisPort
from app.domain.ports.repositories import AnalysisRunRecord

USER = uuid4()
MARKER = b"vision-marker-bytes-9f3c-unique"


def _chat_ok(face_shape="oval", confidence=0.9, **extra):
    def _chat(*, host, model, timeout_s, image_b64, prompt):
        _chat.captured = {
            "host": host,
            "model": model,
            "timeout_s": timeout_s,
            "image_b64": image_b64,
            "prompt": prompt,
        }
        return {"face_shape": face_shape, "confidence": confidence, **extra}

    _chat.captured = {}
    return _chat


def _adapter(chat_fn=None, **kwargs):
    return OllamaVisionAppearanceAdapter(
        host="http://vision-test:11434",
        model="test-vision",
        timeout_s=5.0,
        chat_fn=chat_fn or _chat_ok(),
        **kwargs,
    )


def _media_ref() -> dict:
    return {"key": f"users/{USER}/scans/{uuid4()}/input.jpg"}


# ---------------------------------------------------------------------------
# 1. Actual image bytes reach the analyzer
# ---------------------------------------------------------------------------


def test_actual_image_bytes_supplied_to_provider():
    chat = _chat_ok()
    adapter = _adapter(chat_fn=chat)
    profile = adapter.analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER
    )
    assert base64.b64decode(chat.captured["image_b64"]) == MARKER
    assert profile.faceShape == "oval"


HAIR_BEARD_VALUES = {
    "hair_type": ("hairType", "curly"),
    "hair_density": ("hairDensity", "dense"),
    "hair_length_category": ("hairLengthCategory", "short"),
    "hair_color": ("hairColor", "dark_brown"),
    "hairline_boundary_shape": ("hairlineBoundaryShape", "rounded"),
    "beard_present": ("beardPresent", True),
    "beard_density": ("beardDensity", "medium"),
    "beard_color": ("beardColor", "gray"),
    "beard_length_category": ("beardLengthCategory", "stubble"),
}
SKIN_REFERENCE = {"w02": "Synthetic shade reference used by this transport fixture"}
SKIN_ESTIMATE = {
    "value": "w02", "visibility": "clear", "lighting": "usable", "surface": "unobstructed",
}
BODY_EVIDENCE = {
    "visibility": "clear", "framing": "full_body", "silhouette": "clear",
    "pose": "neutral", "perspective": "undistorted",
}


def test_hair_beard_provider_http_request_and_all_fields(monkeypatch):
    requests = []

    def respond(request):
        requests.append(request)
        payload = {
            "face_shape": "oval", "confidence": 0.9,
            "hair_beard": {
                key: {"value": value, "visibility": "clear", "confidence": 1}
                for key, (_, value) in HAIR_BEARD_VALUES.items()
            },
        }
        return httpx.Response(200, json={"message": {"content": json.dumps(payload)}})

    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client(
        transport=httpx.MockTransport(respond), **kwargs,
    ))
    adapter = OllamaVisionAppearanceAdapter(host="http://vision-test:11434", model="test-vision")
    profile = adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert len(requests) == 1
    request = requests[0]
    assert request.url.path == "/api/chat"
    payload = json.loads(request.content)
    assert payload["format"] == "json"
    assert payload["model"] == "test-vision"
    message = payload["messages"][0]
    assert base64.b64decode(message["images"][0]) == MARKER
    assert all(key in message["content"] for key in HAIR_BEARD_VALUES)
    assert "clearly visible and bare" in message["content"]
    observed = profile.hair_beard_observations.to_wire("run")
    assert {key: item["value"] for key, item in observed.items()} == dict(HAIR_BEARD_VALUES.values())
    for evidence in observed.values():
        assert evidence["confidence"] is None
        assert evidence["model_version"] == "test-vision"
        assert evidence["algorithm_version"] == "hair-beard-vision-v1"
        assert evidence["source_run_id"] == "run"
        assert evidence["analysis_timestamp"]
        assert evidence["capture_timestamp"] is None
        assert evidence["status"] == "estimated"
        assert evidence["confirmed_by_user"] is False


def test_skin_body_provider_request_with_qualified_capture(monkeypatch):
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        result = {
            "face_shape": "oval", "confidence": 0.9,
            "skin_body": {
                "skin_tone": {**SKIN_ESTIMATE, "confidence": 1, "private": "never expose"},
                "body_type": {**BODY_EVIDENCE, "value": "average"},
                "body_shape": {**BODY_EVIDENCE, "value": "triangle"},
                "height_cm": {**BODY_EVIDENCE, "value": 170},
            },
        }
        assert request.url.path == "/api/chat"
        return httpx.Response(200, json={"message": {"content": json.dumps(result)}})

    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client(
        transport=httpx.MockTransport(respond), **kwargs,
    ))
    profile = OllamaVisionAppearanceAdapter(
        model="test-vision", skin_reference=SKIN_REFERENCE,
    ).analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER, capture_scope="full_body",
    )
    assert len(requests) == 1
    message = requests[0]["messages"][0]
    assert base64.b64decode(message["images"][0]) == MARKER
    assert "body_type" in message["content"] and "body_shape" in message["content"]
    assert SKIN_REFERENCE["w02"] in message["content"]
    observed = profile.skin_body_observations.to_wire("owner-run")
    assert {key: value["value"] for key, value in observed.items()} == {
        "skinTone": "w02", "bodyType": "average", "bodyShape": "triangle",
    }
    assert profile.skinTone == profile.bodyType == ""
    assert "never expose" not in json.dumps(observed)
    for evidence in observed.values():
        assert evidence["confidence"] is evidence["capture_timestamp"] is None
        assert evidence["source_run_id"] == "owner-run"
        assert evidence["algorithm_version"] == "skin-body-vision-v1"
        assert evidence["analysis_timestamp"]


def test_configured_skin_reference_enables_face_mode_without_body_estimates(monkeypatch):
    from app.config import settings

    monkeypatch.setenv("FANSIVIBE_VISION_SKIN_REFERENCE", json.dumps(SKIN_REFERENCE))
    configured = settings.Settings()
    monkeypatch.setattr(settings, "get_settings", lambda: configured)
    chat = _chat_ok(skin_body={
        "skin_tone": SKIN_ESTIMATE,
        "body_type": {**BODY_EVIDENCE, "value": "slim"},
    })
    result = _adapter(chat_fn=chat).analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER,
    )
    assert dict(result.skin_body_observations.values) == {"skinTone": "w02"}
    assert SKIN_REFERENCE["w02"] in chat.captured["prompt"]


@pytest.mark.parametrize(("subject", "lighting", "fields", "expected"), [
    ("single", "usable", {"body_type": {**BODY_EVIDENCE, "value": "average"},
                          "body_shape": {**BODY_EVIDENCE, "value": "triangle"}},
     {"bodyType": "average", "bodyShape": "triangle"}),
    ("single", "usable", {"body_shape": {**BODY_EVIDENCE, "value": "oval"}}, {"bodyShape": "oval"}),
    ("single", "usable", {"body_shape": {**BODY_EVIDENCE, "framing": "face_only", "value": "oval"}}, {}),
    ("single", "usable", {"body_shape": {**BODY_EVIDENCE, "silhouette": "obscured", "value": "oval"}}, {}),
    ("ambiguous", "usable", {"body_shape": {**BODY_EVIDENCE, "value": "oval"}}, {}),
    ("single", "poor", {"body_shape": {**BODY_EVIDENCE, "value": "oval"}}, {}),
    ("single", "usable", {}, {}),
    ("transport_failure", "usable", {}, {}),
])
def test_body_endpoint_owner_result_and_abstention(monkeypatch, subject, lighting, fields, expected):
    from fastapi.testclient import TestClient
    from PIL import Image

    from app.api.routers import analysis
    from app.main import app

    png = io.BytesIO()
    Image.new("RGB", (200, 400)).save(png, format="PNG")
    received = []

    def respond(request):
        received.append(json.loads(request.content))
        assert request.url.path == "/api/chat"
        if subject == "transport_failure":
            return httpx.Response(503, json={"private": "provider diagnostic"})
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "subject": subject, "lighting": lighting,
            "skin_body": {**fields, "skin_tone": SKIN_ESTIMATE},
        })}})

    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(
        transport=httpx.MockTransport(respond), **kwargs,
    ))
    owner = SimpleNamespace(current=USER)
    runs = FakeRuns()
    monkeypatch.setitem(app.dependency_overrides, analysis.get_current_user_id, lambda: owner.current)
    monkeypatch.setitem(app.dependency_overrides, analysis.get_db, lambda: object())
    monkeypatch.setattr(analysis, "AnalysisRunRepositorySQL", lambda _: runs)
    monkeypatch.setattr(analysis, "OllamaVisionAppearanceAdapter", lambda: (
        OllamaVisionAppearanceAdapter(model="test-vision", skin_reference=SKIN_REFERENCE)
    ))
    def forbid_profile_access(*args, **kwargs):
        pytest.fail("body analysis must not read or write UserState")
    # Authorized test-only bypass of persistent appearance collection kill-switch.
    monkeypatch.setattr(
        "app.domain.appearance_collection.require_persistent_appearance_collection",
        lambda: None,
    )
    monkeypatch.setattr(analysis, "UserStateRepositorySQL", forbid_profile_access)
    client = TestClient(app)
    path = "/v1/analysis/body-appearance"
    files = {"image": ("body.png", png.getvalue(), "image/png")}
    headers = {"Idempotency-Key": "body-test"}
    response = client.post(path, files=files, headers=headers, data={"capture_scope": "face"})
    assert response.status_code == 202, response.text
    run_id = response.json()["run_id"]
    assert client.post(path, files=files, headers=headers).json()["run_id"] == run_id
    assert len(received) == 1
    message = received[0]["messages"][0]
    assert base64.b64decode(message["images"][0])
    assert "A readable face or exposed skin is unnecessary" in message["content"]
    assert "full_body" in message["content"]
    run_url = f"/v1/analysis/runs/{run_id}"
    run = client.get(run_url).json()
    assert run["input_media"]["captureScope"] == "full_body"
    assert run["engine_version"] == "body-appearance-v1"
    if subject == "transport_failure":
        assert run["status"] == "failed"
        assert run["error"]["details"]["reason"] == "analyzer_unavailable"
        assert "provider diagnostic" not in json.dumps(run)
    else:
        assert run["result"]["observationStatus"] == ("estimated" if expected else "insufficient_evidence")
        evidence = run["result"]["skinBodyObservations"]
        assert {key: item["value"] for key, item in evidence.items()} == expected
        for item in evidence.values():
            assert item["confidence"] is item["capture_timestamp"] is None
            assert item["source_run_id"] == run_id
    assert client.post(path, files={"image": ("bad.png", b"invalid", "image/png")}).status_code == 422
    owner.current = uuid4()
    assert client.get(run_url).status_code == 404


@pytest.mark.parametrize(("scope", "reference", "skin", "body", "expected"), [
    ("face", None, SKIN_ESTIMATE, BODY_EVIDENCE, {}),
    ("face", SKIN_REFERENCE, SKIN_ESTIMATE, BODY_EVIDENCE, {"skinTone": "w02"}),
    ("face", SKIN_REFERENCE, {**SKIN_ESTIMATE, "lighting": "shadow"}, BODY_EVIDENCE, {}),
    ("face", SKIN_REFERENCE, {**SKIN_ESTIMATE, "surface": "makeup"}, BODY_EVIDENCE, {}),
    ("face", SKIN_REFERENCE, {**SKIN_ESTIMATE, "value": "c02"}, {}, {}),
    ("face", SKIN_REFERENCE, {**SKIN_ESTIMATE, "value": "tan"}, {}, {}),
    ("full_body", None, None, {**BODY_EVIDENCE, "framing": "cropped"}, {}),
    ("full_body", None, None, {**BODY_EVIDENCE, "silhouette": "ambiguous"}, {}),
    ("full_body", None, None, {**BODY_EVIDENCE, "perspective": "distorted"}, {}),
    ("full_body", None, None, {**BODY_EVIDENCE, "pose": "distorted"}, {}),
    ("full_body", None, None, BODY_EVIDENCE, {"bodyType": "plus"}),
])
def test_skin_body_abstention_and_partial_response(scope, reference, skin, body, expected):
    profile = _adapter(
        skin_reference=reference or {},
        chat_fn=_chat_ok(skin_body={
            "skin_tone": skin, "body_type": {**body, "value": "plus"},
            "body_shape": {**body, "value": "unsupported"},
        }),
    ).analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER, capture_scope=scope)
    batch = profile.skin_body_observations
    assert (dict(batch.values) if batch is not None else {}) == expected


@pytest.mark.parametrize(("raw", "expected"), [
    (None, {}),
    ({"hair_type": None, "beard_present": False}, {}),
    ({"hair_density": {"value": "dense", "visibility": "covered"},
      "hair_color": {"value": "black", "visibility": "unclear"}}, {}),
    ({"hair_type": {"value": "unsupported", "visibility": "clear"},
      "beard_color": {"value": "gray", "visibility": "clear", "debug": "PRIVATE"}}, {"beardColor": "gray"}),
    ({"beard_present": {"value": "false", "visibility": "clear"}}, {}),
    ({"beard_present": {"value": False, "visibility": "occluded"}}, {}),
    ({"beard_present": {"value": False, "visibility": "clear"}}, {"beardPresent": False}),
    ({"beard_present": {"value": False, "visibility": "clear"},
      "beard_density": {"value": "dense", "visibility": "clear"}}, {}),
])
def test_hair_beard_abstention_and_partial_evidence(raw, expected):
    profile = _adapter(chat_fn=_chat_ok(hair_beard=raw)).analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER,
    )
    batch = profile.hair_beard_observations
    observed = batch.to_wire("run") if batch else {}
    assert {key: item["value"] for key, item in observed.items()} == expected
    assert "PRIVATE" not in json.dumps(observed)


def test_missing_bytes_refused_without_measuring():
    adapter = _adapter()
    with pytest.raises(ValueError):
        adapter.analyze(media_ref=_media_ref(), user_id=USER)


# ---------------------------------------------------------------------------
# 2/3/5. Canonical output, confidence bounds, label normalization
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "label", ["oval", "round", "square", "heart", "diamond", "rectangular"]
)
def test_valid_response_produces_canonical_face_shape(label):
    adapter = _adapter(chat_fn=_chat_ok(face_shape=label, confidence=0.9))
    profile = adapter.analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER
    )
    assert profile.faceShape == label


@pytest.mark.parametrize("label", ["Rectangle", "  OVAL  ", "Heart"])
def test_label_normalization_is_deterministic(label):
    adapter = _adapter(chat_fn=_chat_ok(face_shape=label, confidence=0.9))
    profile = adapter.analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER
    )
    assert profile.faceShape in (
        "rectangular",
        "oval",
        "heart",
    )


def test_unknown_label_rejected_not_guessed():
    adapter = _adapter(chat_fn=_chat_ok(face_shape="triangle", confidence=0.9))
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "invalid_analyzer_response"


@pytest.mark.parametrize("confidence", [1.5, -0.1, "high", True, None])
def test_out_of_range_confidence_rejected(confidence):
    adapter = _adapter(chat_fn=_chat_ok(face_shape="oval", confidence=confidence))
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "invalid_analyzer_response"


def test_low_confidence_fails_rather_than_guessing():
    adapter = _adapter(
        chat_fn=_chat_ok(face_shape="oval", confidence=LOW_CONFIDENCE_FLOOR - 0.01)
    )
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "low_confidence"


def test_floor_confidence_accepted():
    adapter = _adapter(
        chat_fn=_chat_ok(face_shape="oval", confidence=LOW_CONFIDENCE_FLOOR)
    )
    profile = adapter.analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER
    )
    assert profile.faceShape == "oval"


def test_unmeasured_fields_stay_empty():
    adapter = _adapter(chat_fn=_chat_ok(face_shape="oval", confidence=0.9))
    profile = adapter.analyze(
        media_ref=_media_ref(), user_id=USER, image_bytes=MARKER
    )
    assert profile.skinTone == ""
    assert profile.bodyType == ""
    assert profile.styleType == ""


# ---------------------------------------------------------------------------
# 6/7/8/9/10. Failure mapping
# ---------------------------------------------------------------------------


def test_no_face_becomes_no_face_detected():
    adapter = _adapter(chat_fn=_chat_ok(face_shape="no_face", confidence=0))
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "no_face_detected"


def test_ambiguous_subject_rejected():
    adapter = _adapter(chat_fn=_chat_ok(face_shape="ambiguous", confidence=0))
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "ambiguous_subject"


def test_timeout_maps_correctly():
    def _timeout(*, host, model, timeout_s, image_b64, prompt):
        raise httpx.TimeoutException("timed out")

    adapter = _adapter(chat_fn=_timeout)
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "analyzer_timeout"


def test_unavailable_maps_correctly():
    def _down(*, host, model, timeout_s, image_b64, prompt):
        raise httpx.ConnectError("refused")

    adapter = _adapter(chat_fn=_down)
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "analyzer_unavailable"


def test_disabled_vision_maps_to_unavailable(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_DISABLE_VISION", "1")
    adapter = _adapter(chat_fn=_chat_ok())
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "analyzer_unavailable"


def test_typed_disable_vision_setting_maps_to_unavailable(monkeypatch):
    """21.2 (H5): the typed `disable_vision` setting fails closed too."""
    from app.config.settings import clear_settings_cache

    monkeypatch.setenv("FANSIVIBE_DISABLE_VISION", "true")
    clear_settings_cache()
    try:
        adapter = _adapter(chat_fn=_chat_ok())
        assert adapter._disabled is True
        with pytest.raises(AppearanceAnalysisError) as excinfo:
            adapter.analyze(
                media_ref=_media_ref(), user_id=USER, image_bytes=MARKER
            )
        assert excinfo.value.reason == "analyzer_unavailable"
    finally:
        clear_settings_cache()


@pytest.mark.parametrize(
    "bad_response",
    [
        "not-a-dict",
        {"confidence": 0.9},
        {"face_shape": "oval"},
        {"face_shape": 42, "confidence": 0.9},
        {"face_shape": "oval", "confidence": "high"},
    ],
)
def test_invalid_provider_response_rejected(bad_response):
    adapter = _adapter(chat_fn=lambda **kwargs: bad_response)
    with pytest.raises(AppearanceAnalysisError) as excinfo:
        adapter.analyze(media_ref=_media_ref(), user_id=USER, image_bytes=MARKER)
    assert excinfo.value.reason == "invalid_analyzer_response"


# ---------------------------------------------------------------------------
# 11. Privacy: no bytes in logs or errors
# ---------------------------------------------------------------------------


def test_no_image_bytes_in_logs_or_errors(caplog):
    adapter = _adapter(chat_fn=_chat_ok(face_shape="triangle", confidence=0.9))
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(AppearanceAnalysisError) as excinfo:
            adapter.analyze(
                media_ref=_media_ref(), user_id=USER, image_bytes=MARKER
            )
    marker_b64 = base64.b64encode(MARKER).decode("ascii")
    assert MARKER.decode("ascii") not in caplog.text
    assert marker_b64 not in caplog.text
    assert MARKER.decode("ascii") not in str(excinfo.value)
    assert excinfo.value.reason == "invalid_analyzer_response"


# ---------------------------------------------------------------------------
# 12/13. Identity and port injection
# ---------------------------------------------------------------------------


def test_production_identity_distinct_from_development():
    from app.ai.appearance_adapter import DevelopmentAppearanceAnalysisAdapter

    adapter = _adapter()
    assert isinstance(adapter, AppearanceAnalysisPort)
    assert not isinstance(adapter, DevelopmentAppearanceAnalysisAdapter)
    assert adapter.adapter_id == "ollama-vision-v1"
    assert ADAPTER_ID == "ollama-vision-v1"
    for banned in ("development", "hash", "mock", "fallback"):
        assert banned not in adapter.adapter_id


def test_validate_result_contract():
    adapter = _adapter()
    assert adapter.validate_result(
        {
            "faceShape": "oval",
            "skinTone": "",
            "bodyType": "",
            "styleType": "",
            "sourceRunId": "run-1",
            "confidence": 0.8,
            "needs_more_data": True,
        }
    ) is True
    assert adapter.validate_result({"faceShape": "triangle"}) is False


# ---------------------------------------------------------------------------
# 4/14. CreateHairstyleImageRun integration with the production adapter
# ---------------------------------------------------------------------------


@dataclass
class FakeRuns:
    rows: dict[UUID, dict] = field(default_factory=dict)
    next_id: UUID = field(default_factory=uuid4)

    def create(self, *, user_id, run_type, engine_version="rules-v1", input_media=None, knowledge_version=None, idempotency_key=None) -> UUID:
        run_id = self.next_id
        self.next_id = uuid4()
        self.rows[run_id] = {
            "id": run_id,
            "user_id": user_id,
            "run_type": run_type,
            "status": "pending",
            "engine_version": engine_version,
            "created_at": datetime.now(timezone.utc),
            "completed_at": None,
            "input_media": input_media,
            "result": None,
            "error": None,
            "knowledge_version": knowledge_version,
            "idempotency_key": idempotency_key,
        }
        return run_id

    def get_for_user(self, *, user_id, run_id) -> Optional[AnalysisRunRecord]:
        row = self.rows.get(run_id)
        if row is None or row["user_id"] != user_id:
            return None
        return AnalysisRunRecord(**{k: v for k, v in row.items() if k != "user_id"})

    def get_by_idempotency(self, *, user_id: UUID, idempotency_key: str) -> Optional[AnalysisRunRecord]:
        for row in self.rows.values():
            if row["user_id"] == user_id and row.get("idempotency_key") == idempotency_key:
                return AnalysisRunRecord(**{k: v for k, v in row.items() if k != "user_id"})
        return None

    def complete(self, *, run_id, user_id, status, result) -> bool:
        row = self.rows.get(run_id)
        if row is None or row["user_id"] != user_id or row["status"] != "pending":
            return False
        row["status"] = status
        row["result"] = result
        row["completed_at"] = datetime.now(timezone.utc)
        return True

    def fail(self, *, run_id, user_id, error) -> bool:
        row = self.rows.get(run_id)
        if row is None or row["user_id"] != user_id or row["status"] != "pending":
            return False
        row["status"] = "failed"
        row["error"] = error
        row["completed_at"] = datetime.now(timezone.utc)
        return True


class FakeUserState:
    def __init__(self) -> None:
        self._profile = None
        self.face_shape_evidence = None

    def get_style_profile(self, *, user_id: UUID):
        return self._profile

    def update_style_profile(
        self, *, user_id, face_shape, skin_tone, body_type, style_type, source_run_id,
        face_shape_evidence=None,
    ) -> None:
        self.face_shape_evidence = face_shape_evidence
        self._profile = {
            **(self._profile or {}),
            "face_shape": face_shape,
            **({"skin_tone": skin_tone} if skin_tone else {}),
            **({"body_type": body_type} if body_type else {}),
            "style_type": style_type,
            "source_run_id": source_run_id,
        }


class FakeLearningSignal:
    def __init__(self) -> None:
        self.calls: list = []

    def insert_look_saved(self, *, user_id, signal_type="look_saved", label, context):
        self.calls.append({"user_id": user_id, "signal_type": signal_type, "label": label, "context": context})

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass


def _knowledge():
    from app.infrastructure.external.knowledge import CatalogKnowledgeSource

    return CatalogKnowledgeSource()


def _valid_jpeg_bytes() -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (100, 120, 140)).save(buf, format="JPEG")
    return buf.getvalue()


def _image(payload: bytes):
    class MockImage:
        pass

    img = MockImage()
    img.content_type = "image/jpeg"
    img.size = len(payload)
    img.file = io.BytesIO(payload)
    return img


def test_production_adapter_end_to_end_through_use_case():
    """No domain-contract change: the use case consumes the production
    adapter via AppearanceAnalysisPort (bytes passthrough + reason mapping)."""
    from app.application.analysis import CreateHairstyleImageRun

    chat = _chat_ok(face_shape="oval", confidence=0.9)
    runs = FakeRuns()
    user_state = FakeUserState()
    learning_signal = FakeLearningSignal()
    use_case = CreateHairstyleImageRun(
        runs=runs,
        knowledge=_knowledge(),
        appearance_port=_adapter(chat_fn=chat),
        user_state=user_state,
        learning_signal=learning_signal,
    )
    run_id = use_case(user_id=USER, image=_image(_valid_jpeg_bytes()))
    record = runs.get_for_user(user_id=USER, run_id=run_id)
    assert record is not None
    assert record.run_type == "hairstyle"
    assert record.status == "completed"
    assert record.result["appearance"]["faceShape"] == "oval"
    assert record.result["appearance"]["sourceRunId"] == str(run_id)
    # Sparse measured profile → engine honesty flag preserved.
    assert record.result["needs_more_data"] is True
    # Provenance distinguishes the production adapter.
    assert record.input_media["analyzer"] == "ollama-vision-v1"
    assert record.input_media["contentHash"] != "development-hash"
    profile = user_state.get_style_profile(user_id=USER)
    assert profile is not None and profile["face_shape"] == "oval"
    assert user_state.face_shape_evidence.confidence == 0.9
    assert user_state.face_shape_evidence.confirmed_by_user is False
    assert user_state.face_shape_evidence.capture_timestamp is None
    assert user_state.face_shape_evidence.analysis_timestamp is not None
    assert any(c["label"] == "analysis_updated" for c in learning_signal.calls)


@pytest.mark.parametrize("initial_scan", [True, False])
def test_image_estimates_cannot_restore_clears_or_override_manual_values(initial_scan):
    from app.application.analysis import CreateHairstyleImageRun, CreateOutfitRun
    from app.domain.value_objects import GarmentProfile

    runs = FakeRuns()
    owner_state = FakeUserState()
    original = {
        "hair_color": "black", "_provenance_hair_color": {"value": "black", "source": "user"},
        "beard_present": True, "beard_density": "dense", "hair_length_category": "long",
        "skin_tone": "c02", "body_type": "average", "body_shape": "oval",
        "height_cm": 180, "waist_circumference_cm": 80,
        "preferences": {
            "appearance_goals": "Work outfits", "max_budget": 0,
            "preferred_fits_by_category": {"tops": "relaxed"},
        },
    }
    owner_state._profile = dict(original)
    count = 0

    def chat(**kwargs):
        nonlocal count
        count += 1
        # The owner clears the field while the capture is being processed.
        owner_state._profile.pop("hair_length_category")
        owner_state._profile.pop("skin_tone")
        return _chat_ok(skin_body={
            "skin_tone": SKIN_ESTIMATE,
            "body_type": {**BODY_EVIDENCE, "value": "plus"},
            "body_shape": {**BODY_EVIDENCE, "value": "triangle"},
        }, hair_beard={
            "hair_color": {"value": "gray", "visibility": "clear"},
            "hair_length_category": {"value": "short", "visibility": "clear"},
            "beard_present": {"value": False, "visibility": "clear"},
        })(**kwargs)

    args = {
        "runs": runs, "knowledge": _knowledge(),
        "appearance_port": _adapter(chat_fn=chat, skin_reference=SKIN_REFERENCE),
        "user_state": owner_state,
    }
    use_case = (
        CreateOutfitRun(**args, garment_port=SimpleNamespace(
            analyze=lambda **_: GarmentProfile(category="tops"),
        ))
        if initial_scan else CreateHairstyleImageRun(**args)
    )
    run_id = use_case(user_id=USER, image=_image(_valid_jpeg_bytes()))
    record = runs.get_for_user(user_id=USER, run_id=run_id)
    assert record.status == "completed"
    observations = record.result["hairBeardObservations"]
    assert observations["hairColor"]["value"] == "gray"
    assert observations["beardPresent"]["value"] is False
    assert observations["hairLengthCategory"]["source_run_id"] == str(run_id)
    skin = record.result["skinBodyObservations"]
    assert set(skin) == {"skinTone"} and skin["skinTone"]["value"] == "w02"
    assert record.result["appearance"]["skinTone"] == ""
    assert "hair_length_category" not in owner_state._profile
    assert "skin_tone" not in owner_state._profile
    preserved = set(original) - {"hair_length_category", "skin_tone"}
    assert {key: owner_state._profile[key] for key in preserved} == {
        key: original[key] for key in preserved
    }
    assert runs.get_for_user(user_id=uuid4(), run_id=run_id) is None
    assert count == 1


def test_adapter_no_face_fails_run_with_reason():
    from app.application.analysis import CreateHairstyleImageRun

    runs = FakeRuns()
    use_case = CreateHairstyleImageRun(
        runs=runs,
        knowledge=_knowledge(),
        appearance_port=_adapter(chat_fn=_chat_ok(face_shape="no_face", confidence=0)),
        user_state=FakeUserState(),
        learning_signal=None,
    )
    run_id = use_case(user_id=USER, image=_image(_valid_jpeg_bytes()))
    record = runs.get_for_user(user_id=USER, run_id=run_id)
    assert record is not None
    assert record.status == "failed"
    assert record.result is None
    assert record.error["code"] == "PROCESSING_FAILURE"
    assert record.error["details"]["reason"] == "no_face_detected"
    assert MARKER.decode("ascii") not in str(record.error)
