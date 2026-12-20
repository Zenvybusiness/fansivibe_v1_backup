"""AS03-R2 — Guest & Authentication Contract Tests for Chat & Image-Chat."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID

from fastapi.testclient import TestClient

import app.api.deps as deps_module
import app.api.routers.assistant as assistant_router
from app.domain.value_objects import GarmentProfile
from app.infrastructure.db.session import get_db
from app.main import app


class _StubGarmentPort:
    adapter_id = "stub-garment-v1"

    def analyze(self, *, media_ref, user_id, image_bytes=None):
        return GarmentProfile(
            category="tops",
            subcategory="oxford shirt",
            color="light blue",
            pattern="solid",
            material="cotton",
            style="casual",
            fit="regular",
            confidence=0.9,
            needs_review=False,
            sourceRunId="",
        )


def _no_db():
    raise AssertionError("guest image-chat must never touch the database")


def test_guest_image_chat_without_authorization_succeeds_and_skips_db(monkeypatch):
    monkeypatch.setattr(
        assistant_router, "OllamaVisionGarmentAdapter", _StubGarmentPort
    )
    monkeypatch.setitem(app.dependency_overrides, get_db, _no_db)
    client = TestClient(app)

    res = client.post(
        "/v1/assistant/chat-with-image",
        files={"image": ("outfit.jpg", b"jpeg-bytes", "image/jpeg")},
        data={"message": "What shoes work?"},
    )
    assert res.status_code == 200
    assert res.json()["intent"] == "outfit_image"


def test_image_chat_malformed_or_expired_bearer_fails_closed_401(monkeypatch):
    monkeypatch.setattr(
        assistant_router, "OllamaVisionGarmentAdapter", _StubGarmentPort
    )
    client = TestClient(app)

    malformed = client.post(
        "/v1/assistant/chat-with-image",
        headers={"Authorization": "Basic abc"},
        files={"image": ("outfit.jpg", b"jpeg-bytes", "image/jpeg")},
        data={"message": "What shoes work?"},
    )
    assert malformed.status_code == 401

    expired = client.post(
        "/v1/assistant/chat-with-image",
        headers={"Authorization": "Bearer expired-or-invalid-token"},
        files={"image": ("outfit.jpg", b"jpeg-bytes", "image/jpeg")},
        data={"message": "What shoes work?"},
    )
    assert expired.status_code == 401


def test_production_allow_dev_token_false_rejects_bearer_dev_on_chat_and_image(
    monkeypatch,
):
    monkeypatch.setattr(
        assistant_router, "OllamaVisionGarmentAdapter", _StubGarmentPort
    )
    monkeypatch.setattr(
        deps_module,
        "get_settings",
        lambda: SimpleNamespace(
            auth_secret="test-secret",
            allow_dev_token=False,
            dev_token="dev",
        ),
    )
    client = TestClient(app)

    chat_res = client.post(
        "/v1/assistant/chat",
        headers={"Authorization": "Bearer dev"},
        json={"messages": [{"role": "user", "content": "hello"}]},
    )
    assert chat_res.status_code == 401

    img_res = client.post(
        "/v1/assistant/chat-with-image",
        headers={"Authorization": "Bearer dev"},
        files={"image": ("outfit.jpg", b"jpeg-bytes", "image/jpeg")},
        data={"message": "What shoes work?"},
    )
    assert img_res.status_code == 401


def test_valid_authenticated_image_chat_succeeds(monkeypatch):
    monkeypatch.setattr(
        assistant_router, "OllamaVisionGarmentAdapter", _StubGarmentPort
    )
    monkeypatch.setattr(
        assistant_router,
        "get_current_user_id",
        lambda auth, db: UUID("00000000-0000-0000-0000-000000000042"),
    )
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())
    client = TestClient(app)

    res = client.post(
        "/v1/assistant/chat-with-image",
        headers={"Authorization": "Bearer valid-jwt-token"},
        files={"image": ("outfit.jpg", b"jpeg-bytes", "image/jpeg")},
        data={"message": "What shoes work?"},
    )
    assert res.status_code == 200
    assert res.json()["intent"] == "outfit_image"
