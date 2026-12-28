"""Focused tests for visual-catalogue bookmark persistence via `/v1/looks/saved`.

Reuses the existing user-scoped `saved_looks` table and `Idempotency-Key`
contract without adding migrations or duplicate tables.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.deps import get_current_user_id
from app.infrastructure.db.models import SavedLooks, Users, UserState
from tests.conftest import make_session

pytestmark = pytest.mark.usefixtures("db")

from app.main import app  # noqa: E402

client = TestClient(app)


def _create_user(label: str):
    Session = make_session()
    with Session() as session:
        user = Users(
            auth_provider="local",
            auth_subject=f"{label}-{uuid4().hex[:8]}",
            display_name=label,
        )
        session.add(user)
        session.flush()
        session.add(UserState(user_id=user.id))
        session.commit()
        return user.id


def _as_user(user_id):
    app.dependency_overrides[get_current_user_id] = lambda: user_id


def _visual_payload(asset_id: str, category: str = "hair") -> dict:
    return {
        "lookId": None,
        "title": "Barber, Men, Beard (Pixabay #8254067)",
        "sourceContext": "hairstyle" if category == "hair" else "grooming",
        "snapshot": {
            "kind": "visual_catalogue",
            "visualAssetId": asset_id,
            "provider": "pixabay",
            "category": category,
            "categories": [category],
            "creator": "Macroodry",
            "sourcePageUrl": "https://pixabay.com/photos/barber-men-beard-barbershop-style-8254067/",
            "licenseLabel": "Free for use under the Pixabay Content License",
            "attributionText": "Photo by Macroodry on Pixabay",
        },
    }


def test_visual_save_idempotent_reload_and_unsave():
    user_id = _create_user("vis-owner")
    asset_id = str(uuid4())
    key = f"visual-save:{asset_id}"
    payload = _visual_payload(asset_id)

    _as_user(user_id)
    try:
        first = client.post(
            "/v1/looks/saved",
            json=payload,
            headers={"Idempotency-Key": key},
        )
        assert first.status_code == 201, first.text
        saved_id = first.json()["id"]
        assert first.json()["lookId"] is None
        assert first.json()["snapshot"]["kind"] == "visual_catalogue"
        assert first.json()["snapshot"]["provider"] == "pixabay"
        assert first.json()["snapshot"]["category"] == "hair"
        assert first.json()["snapshot"]["visualAssetId"] == asset_id

        # Duplicate save with the same Idempotency-Key returns the same row.
        replay = client.post(
            "/v1/looks/saved",
            json=payload,
            headers={"Idempotency-Key": key},
        )
        assert replay.status_code == 201, replay.text
        assert replay.json()["id"] == saved_id

        # Reload returns exactly one saved visual with preserved metadata.
        listed = client.get("/v1/looks/saved?include_items=false")
        assert listed.status_code == 200, listed.text
        items = [
            i
            for i in listed.json()["items"]
            if i["snapshot"].get("visualAssetId") == asset_id
        ]
        assert len(items) == 1
        assert items[0]["id"] == saved_id
        assert items[0]["snapshot"]["sourcePageUrl"].startswith("https://pixabay.com/")

        # Unsave removes the row.
        deleted = client.delete(f"/v1/looks/saved/{saved_id}")
        assert deleted.status_code == 204

        after = client.get("/v1/looks/saved?include_items=false")
        assert after.status_code == 200
        assert all(i["id"] != saved_id for i in after.json()["items"])
    finally:
        app.dependency_overrides.pop(get_current_user_id, None)


def test_visual_save_requires_auth_and_enforces_account_isolation():
    asset_id = str(uuid4())
    payload = _visual_payload(asset_id, category="accessories")
    key = f"visual-save:{asset_id}"

    # Unauthenticated save denied.
    app.dependency_overrides.pop(get_current_user_id, None)
    unauth = client.post(
        "/v1/looks/saved",
        json=payload,
        headers={"Idempotency-Key": key},
    )
    assert unauth.status_code == 401

    owner_id = _create_user("vis-a")
    other_id = _create_user("vis-b")

    try:
        _as_user(owner_id)
        saved = client.post(
            "/v1/looks/saved",
            json=payload,
            headers={"Idempotency-Key": key},
        )
        assert saved.status_code == 201, saved.text
        saved_id = saved.json()["id"]

        # Other user cannot see owner's save.
        _as_user(other_id)
        other_list = client.get("/v1/looks/saved?include_items=false")
        assert other_list.status_code == 200
        assert all(i["id"] != saved_id for i in other_list.json()["items"])

        # Other user cannot delete owner's save (404, row intact).
        other_del = client.delete(f"/v1/looks/saved/{saved_id}")
        assert other_del.status_code == 404

        Session = make_session()
        with Session() as session:
            row = session.execute(
                select(SavedLooks).where(SavedLooks.user_id == owner_id)
            ).scalar_one_or_none()
            assert row is not None
            assert str(row.id) == saved_id
    finally:
        app.dependency_overrides.pop(get_current_user_id, None)
