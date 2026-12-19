"""AS03-R1 — AI Stylist Security, Auth Authority, Bounds & Cleared Profile Tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.domain.ports.repositories import UserProfileRecord
from app.main import _resolve_assistant_face, app
from app.models.schemas import FaceData


def test_invalid_bearer_token_fails_closed_401_not_guest():
    client = TestClient(app)
    res = client.post(
        "/v1/assistant/chat",
        headers={"Authorization": "Bearer expired-or-invalid-token"},
        json={"messages": [{"role": "user", "content": "What should I wear?"}]},
    )
    assert res.status_code == 401


def test_legitimate_guest_without_auth_header_succeeds():
    client = TestClient(app)
    res = client.post(
        "/v1/assistant/chat",
        json={"messages": [{"role": "user", "content": "hello"}]},
    )
    assert res.status_code == 200


def test_assistant_chat_enforces_message_length_and_history_bounds():
    client = TestClient(app)
    too_long_msg = client.post(
        "/v1/assistant/chat",
        json={"messages": [{"role": "user", "content": "x" * 2001}]},
    )
    assert too_long_msg.status_code == 422

    too_many_turns = client.post(
        "/v1/assistant/chat",
        json={
            "messages": [{"role": "user", "content": "hi"} for _ in range(51)]
        },
    )
    assert too_many_turns.status_code == 422


def test_explicitly_cleared_server_face_attribute_not_repopulated_from_client():
    record = UserProfileRecord(
        user_id="00000000-0000-0000-0000-000000000001",
        display_name=None,
        style_profile={
            "face_shape": None,  # explicitly cleared on server
            "skin_tone": "",     # explicitly cleared on server
            # hair_type intentionally absent
        },
        preferences={},
        settings={},
        flags={},
        version=1,
    )
    client_face = FaceData(
        faceShape="oval",
        skinTone="warm",
        hairType="wavy",
    )
    resolved = _resolve_assistant_face(record, client_face)
    assert resolved is not None
    assert resolved.faceShape is None
    assert resolved.skinTone is None
    assert resolved.hairType == "wavy"
