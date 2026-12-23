"""P0-2 — DB-free router tests for the outfit production vision wiring.

`POST /v1/analysis/outfit` must reach `CreateOutfitRun` with the production
`OllamaVisionAppearanceAdapter` (never the development/hash adapter),
return `202 {run_id}`, deliver the actual bytes to the analyzer, persist the
run, and surface analyzer failure as a terminal `failed` run per the existing
error contract (PROCESSING_FAILURE + details.run_id + reason).

Runs entirely on in-memory fakes (SQL repos + auth + adapter are patched in
the router namespace), so these execute with no PostgreSQL. Mirrors
`test_hairstyle_image_router.py` (the established production adapter pattern).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi.testclient import TestClient

import app.api.routers.analysis as analysis_router
from app.ai.vision_appearance_adapter import AppearanceAnalysisError
from app.ai.vision_garment_adapter import GarmentAnalysisError
from app.domain.ports.repositories import AnalysisRunRecord
from app.domain.value_objects import AppearanceProfile, GarmentProfile

USER = uuid.uuid4()
OTHER = uuid.uuid4()


class FakeRuns:
    """Shared in-memory run store (class-level so submit + poll share rows)."""

    rows: dict[UUID, dict] = {}

    def __init__(self, db=None) -> None:
        pass

    def create(self, *, user_id, run_type, engine_version="rules-v1", input_media=None, knowledge_version=None, idempotency_key=None) -> UUID:
        run_id = uuid.uuid4()
        FakeRuns.rows[run_id] = {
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
        row = FakeRuns.rows.get(run_id)
        if row is None or row["user_id"] != user_id:
            return None
        return AnalysisRunRecord(**{k: v for k, v in row.items() if k != "user_id"})

    def get_by_idempotency(self, *, user_id: UUID, idempotency_key: str) -> Optional[AnalysisRunRecord]:
        for row in FakeRuns.rows.values():
            if row["user_id"] == user_id and row.get("idempotency_key") == idempotency_key:
                return AnalysisRunRecord(**{k: v for k, v in row.items() if k != "user_id"})
        return None

    def list_for_user(self, *, user_id, page, page_size):
        items = [r for r in FakeRuns.rows.values() if r["user_id"] == user_id]
        return [], len(items)

    def complete(self, *, run_id, user_id, status, result) -> bool:
        row = FakeRuns.rows.get(run_id)
        if row is None or row["user_id"] != user_id or row["status"] != "pending":
            return False
        row["status"] = status
        row["result"] = result
        row["completed_at"] = datetime.now(timezone.utc)
        return True

    def fail(self, *, run_id, user_id, error) -> bool:
        row = FakeRuns.rows.get(run_id)
        if row is None or row["user_id"] != user_id or row["status"] != "pending":
            return False
        row["status"] = "failed"
        row["error"] = error
        row["completed_at"] = datetime.now(timezone.utc)
        return True


class FakeUserState:
    profile: dict | None = {"face_shape": "Oval"}

    def __init__(self, db=None) -> None:
        pass

    def get_style_profile(self, *, user_id: UUID):
        return FakeUserState.profile

    def update_style_profile(
        self, *, user_id, face_shape, skin_tone, body_type, style_type, source_run_id
    ) -> None:
        FakeUserState.profile = {
            "face_shape": face_shape,
            "skin_tone": skin_tone,
            "body_type": body_type,
            "style_type": style_type,
            "source_run_id": source_run_id,
        }


class FakeLearningSignal:
    calls: list = []

    def __init__(self, db=None) -> None:
        pass

    def insert_look_saved(self, *, user_id, signal_type="look_saved", label, context):
        FakeLearningSignal.calls.append({"user_id": user_id, "signal_type": signal_type, "label": label, "context": context})

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass


class RecordingOutfitVisionPort:
    """Production-adapter stand-in: records construction + calls."""

    instances: list = []
    mode: str = "ok"  # "ok" | "no_face" | "boom"

    adapter_id = "ollama-vision-v1"

    def __init__(self, *args, **kwargs) -> None:
        self.calls: list = []
        RecordingOutfitVisionPort.instances.append(self)

    def analyze(self, *, media_ref, user_id, image_bytes=None):
        self.calls.append({"media_ref": media_ref, "user_id": user_id, "image_bytes": image_bytes})
        if RecordingOutfitVisionPort.mode == "no_face":
            raise AppearanceAnalysisError("no_face_detected")
        if RecordingOutfitVisionPort.mode == "boom":
            raise RuntimeError("vision transport down")
        return AppearanceProfile(
            faceShape="oval", skinTone="", bodyType="", styleType="", sourceRunId=""
        )

    def validate_result(self, result) -> bool:
        return True


class RecordingGarmentPort:
    """Production garment-adapter stand-in: records construction + calls."""

    instances: list = []
    mode: str = "ok"  # "ok" | "no_garment" | "boom"

    adapter_id = "ollama-garment-v1"

    def __init__(self, *args, **kwargs) -> None:
        self.calls: list = []
        RecordingGarmentPort.instances.append(self)

    def analyze(self, *, media_ref, user_id, image_bytes=None):
        self.calls.append({"media_ref": media_ref, "user_id": user_id, "image_bytes": image_bytes})
        if RecordingGarmentPort.mode == "no_garment":
            raise GarmentAnalysisError("no_garment_detected")
        if RecordingGarmentPort.mode == "boom":
            raise RuntimeError("garment transport down")
        return GarmentProfile(
            category="tops",
            subcategory="shirt",
            color="navy",
            confidence=0.82,
            needs_review=False,
        )

    def validate_result(self, result) -> bool:
        return True


def _boom_dev(*args, **kwargs):
    raise AssertionError("DevelopmentAppearanceAnalysisAdapter must not be used for outfit production path")


def _boom_hairstyle_image(*args, **kwargs):
    raise AssertionError("outfit must not route through CreateHairstyleImageRun")


class FakeActivityDays:
    calls: list = []

    def __init__(self, db=None) -> None:
        pass

    def upsert_styled_day(self, *, user_id, day) -> None:
        FakeActivityDays.calls.append({"user_id": user_id, "day": day})


def _client(monkeypatch, user: UUID = USER) -> TestClient:
    from app.main import app

    FakeRuns.rows = {}
    FakeUserState.profile = {"face_shape": "Oval"}
    FakeLearningSignal.calls = []
    FakeActivityDays.calls = []
    RecordingOutfitVisionPort.instances = []
    RecordingOutfitVisionPort.mode = "ok"
    RecordingGarmentPort.instances = []
    RecordingGarmentPort.mode = "ok"

    monkeypatch.setattr(analysis_router, "AnalysisRunRepositorySQL", FakeRuns)
    monkeypatch.setattr(analysis_router, "UserStateRepositorySQL", FakeUserState)
    monkeypatch.setattr(analysis_router, "LearningSignalRepositorySQL", FakeLearningSignal)
    monkeypatch.setattr(analysis_router, "ActivityDayRepositorySQL", FakeActivityDays)
    monkeypatch.setattr(analysis_router, "OllamaVisionAppearanceAdapter", RecordingOutfitVisionPort)
    monkeypatch.setattr(analysis_router, "OllamaVisionGarmentAdapter", RecordingGarmentPort)
    monkeypatch.setattr(
        analysis_router, "DevelopmentAppearanceAnalysisAdapter", _boom_dev
    )
    monkeypatch.setattr(analysis_router, "CreateHairstyleImageRun", _boom_hairstyle_image)

    from app.api.deps import get_current_user_id, get_storage_adapter
    from app.infrastructure.db.session import get_db
    from app.infrastructure.db import scan_jobs
    from app.application.analysis import CreateOutfitRun
    from io import BytesIO
    from types import SimpleNamespace

    class Storage:
        async def put_object(self, *args, **kwargs): pass
        async def delete_object(self, *args, **kwargs): pass

    def process(run_id, user_id, content, content_type, media):
        CreateOutfitRun(
            runs=FakeRuns(), knowledge=analysis_router.CatalogKnowledgeSource(),
            appearance_port=RecordingOutfitVisionPort(), garment_port=RecordingGarmentPort(),
            persist_observations=False,
        )(user_id=user_id, image=SimpleNamespace(file=BytesIO(content), content_type=content_type,
                                                  size=len(content)),
          prepared_run_id=run_id, prepared_media_ref=media)

    monkeypatch.setattr(scan_jobs, "process_scan", process)
    monkeypatch.setitem(app.dependency_overrides, get_storage_adapter, lambda: Storage())

    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())
    monkeypatch.setitem(app.dependency_overrides, get_current_user_id, lambda: user)
    return TestClient(app)


def _valid_jpeg_bytes() -> bytes:
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (120, 140, 160)).save(buf, format="JPEG")
    return buf.getvalue()


_VALID_JPEG_BYTES = _valid_jpeg_bytes()


def _post_image(client: TestClient, payload: bytes = _VALID_JPEG_BYTES):
    return client.post(
        "/v1/analysis/outfit",
        files={"image": ("outfit.jpg", payload, "image/jpeg")},
    )


# --- P0-2 production wiring -------------------------------------------------


def test_outfit_returns_202_with_run_id(monkeypatch):
    client = _client(monkeypatch)
    resp = _post_image(client)
    assert resp.status_code == 202
    assert resp.json()["run_id"]
    assert len(FakeRuns.rows) == 1


def test_production_adapter_injected_not_development(monkeypatch):
    client = _client(monkeypatch)
    resp = _post_image(client)
    assert resp.status_code == 202
    # Exactly one production adapter constructed for each branch.
    assert len(RecordingOutfitVisionPort.instances) == 1
    assert len(RecordingGarmentPort.instances) == 1
    run_id = resp.json()["run_id"]
    row = FakeRuns.rows[UUID(run_id)]
    assert row["run_type"] == "outfit"
    assert row["input_media"]["analyzer"] == "ollama-vision-v1"
    assert row["result"]["garment"]["category"] == "tops"


def test_image_bytes_reach_analyzer(monkeypatch):
    client = _client(monkeypatch)
    payload = _VALID_JPEG_BYTES
    resp = _post_image(client, payload)
    assert resp.status_code == 202
    calls = RecordingOutfitVisionPort.instances[0].calls
    assert len(calls) == 1
    assert calls[0]["image_bytes"].startswith(b"\xff\xd8\xff")
    assert calls[0]["user_id"] == USER
    garment_calls = RecordingGarmentPort.instances[0].calls
    assert len(garment_calls) == 1
    assert garment_calls[0]["image_bytes"].startswith(b"\xff\xd8\xff")
    assert garment_calls[0]["user_id"] == USER


def test_completed_run_persisted_with_result(monkeypatch):
    client = _client(monkeypatch)
    run_id = _post_image(client).json()["run_id"]
    got = client.get(f"/v1/analysis/runs/{run_id}")
    assert got.status_code == 200
    body = got.json()
    assert body["run_id"] == run_id
    assert body["run_type"] == "outfit"
    assert body["status"] == "completed"
    assert body["result"] is not None


def test_failed_analyzer_produces_terminal_failed_run(monkeypatch):
    client = _client(monkeypatch)
    RecordingOutfitVisionPort.mode = "no_face"
    RecordingGarmentPort.mode = "no_garment"
    payload = _VALID_JPEG_BYTES
    run_id = _post_image(client, payload).json()["run_id"]
    got = client.get(f"/v1/analysis/runs/{run_id}")
    assert got.status_code == 200
    body = got.json()
    assert body["status"] == "failed"
    assert body["result"] is None
    assert body["error"]["code"] == "PROCESSING_FAILURE"
    assert body["error"]["details"]["run_id"] == run_id
    assert body["error"]["details"]["reason"] == "no_face_detected"
    assert body["error"]["details"]["garment_reason"] == "no_garment_detected"
    # No image bytes leak into the persisted error payload.
    assert payload not in str(body["error"]).encode()


def test_no_face_keeps_valid_garment_result(monkeypatch):
    client = _client(monkeypatch)
    RecordingOutfitVisionPort.mode = "no_face"
    run_id = _post_image(client).json()["run_id"]
    body = client.get(f"/v1/analysis/runs/{run_id}").json()
    assert body["status"] == "completed"
    result = body["result"]
    assert result["garment"]["category"] == "tops"
    assert result["appearance_error"] == {"reason": "no_face_detected"}
    assert "appearance" not in result
    assert "confidence" not in result


def test_garment_failure_keeps_valid_appearance_result(monkeypatch):
    client = _client(monkeypatch)
    RecordingGarmentPort.mode = "no_garment"
    run_id = _post_image(client).json()["run_id"]
    body = client.get(f"/v1/analysis/runs/{run_id}").json()
    assert body["status"] == "completed"
    result = body["result"]
    assert result["appearance"]["faceShape"] == "oval"
    assert result["garment_error"] == {"reason": "no_garment_detected"}
    assert "garment" not in result


def test_unexpected_adapter_error_still_terminal_failed_run(monkeypatch):
    client = _client(monkeypatch)
    RecordingOutfitVisionPort.mode = "boom"
    RecordingGarmentPort.mode = "boom"
    run_id = _post_image(client).json()["run_id"]
    got = client.get(f"/v1/analysis/runs/{run_id}")
    assert got.status_code == 200
    body = got.json()
    assert body["status"] == "failed"
    assert body["result"] is None
    assert body["error"]["code"] == "PROCESSING_FAILURE"
    assert body["error"]["details"]["run_id"] == run_id
    assert body["error"]["details"]["reason"] == "analysis_failed"


def test_run_owner_isolation(monkeypatch):
    owner_client = _client(monkeypatch, USER)
    run_id = _post_image(owner_client).json()["run_id"]
    other_client = _client(monkeypatch, OTHER)
    got = other_client.get(f"/v1/analysis/runs/{run_id}")
    assert got.status_code == 404


# --- unchanged behavior -----------------------------------------------------


def test_unsupported_media_type_rejected_before_adapter(monkeypatch):
    client = _client(monkeypatch)
    resp = client.post(
        "/v1/analysis/outfit",
        files={"image": ("outfit.gif", b"bytes", "image/gif")},
    )
    assert resp.status_code == 422
    assert RecordingOutfitVisionPort.instances == []
    assert RecordingGarmentPort.instances == []
    assert FakeRuns.rows == {}


def test_obsolete_face_profile_ref_ignored_for_outfit(monkeypatch):
    # Phase 28: obsolete faceProfileRef is no longer part of the contract —
    # extra field is ignored; image branch still returns 202.
    client = _client(monkeypatch)
    resp = client.post(
        "/v1/analysis/outfit",
        data={"faceProfileRef": str(uuid.uuid4())},
        files={"image": ("outfit.jpg", _VALID_JPEG_BYTES, "image/jpeg")},
    )
    assert resp.status_code == 202
    assert resp.json()["run_id"]
