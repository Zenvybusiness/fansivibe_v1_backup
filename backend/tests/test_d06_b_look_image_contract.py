"""D06-B — Discover Backend Image Contract & Isolated Integration Tests."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.application.discover import resolve_look_image_url
from app.infrastructure.db.models import Looks
from app.main import app
from tests.db_safety import validate_isolated_test_url

_TEST_DB_URL = os.environ.get("FANSIVIBE_TEST_DATABASE_URL", "")
_HAS_TEST_DB = bool(_TEST_DB_URL)


# ---------------------------------------------------------------------------
# Unit tests: resolve_look_image_url fail-closed & environment gating
# ---------------------------------------------------------------------------


def test_resolve_look_image_url_rejects_missing_and_invalid():
    assert resolve_look_image_url(None, allow_dev_assets=True) is None
    assert resolve_look_image_url("not-a-dict", allow_dev_assets=True) is None  # type: ignore[arg-type]
    assert resolve_look_image_url({}, allow_dev_assets=True) is None
    assert (
        resolve_look_image_url(
            {"internal_use": "granted", "url": "https://cdn.example.com/a.jpg", "deprecated": True},
            allow_dev_assets=True,
        )
        is None
    )
    assert (
        resolve_look_image_url(
            {"publication": "granted", "url": "https://cdn.example.com/a.jpg", "status": "withdrawn"},
            allow_dev_assets=False,
        )
        is None
    )
    assert (
        resolve_look_image_url(
            {"internal_use": "granted", "url": "javascript:alert(1)"},
            allow_dev_assets=True,
        )
        is None
    )
    assert (
        resolve_look_image_url(
            {"internal_use": "granted", "assetPath": "assets/images/../../etc/passwd.jpg"},
            allow_dev_assets=True,
        )
        is None
    )


def test_resolve_look_image_url_production_gate_strict():
    # internal_only / dev asset paths are rejected in production
    assert (
        resolve_look_image_url(
            {"internal_use": "granted", "assetPath": "assets/images/discover_cat_hairstyles.jpg"},
            allow_dev_assets=False,
        )
        is None
    )
    assert (
        resolve_look_image_url(
            {"publication": "granted", "permission": "internal_only", "url": "https://cdn.example.com/a.jpg"},
            allow_dev_assets=False,
        )
        is None
    )
    assert (
        resolve_look_image_url(
            {"publication": "granted", "is_fixture": True, "url": "https://cdn.example.com/a.jpg"},
            allow_dev_assets=False,
        )
        is None
    )
    # Valid publication-granted https URL passes in production
    assert (
        resolve_look_image_url(
            {"publication": "granted", "url": "https://cdn.example.com/hair/quiff.webp"},
            allow_dev_assets=False,
        )
        == "https://cdn.example.com/hair/quiff.webp"
    )


def test_resolve_look_image_url_dev_gate_allows_safe_internal_assets():
    assert (
        resolve_look_image_url(
            {"internal_use": "granted", "assetPath": "assets/images/discover_cat_hairstyles.jpg"},
            allow_dev_assets=True,
        )
        == "assets/images/discover_cat_hairstyles.jpg"
    )
    assert (
        resolve_look_image_url(
            {"internal_use": "granted", "url": "http://127.0.0.1:8080/test.png"},
            allow_dev_assets=True,
        )
        == "http://127.0.0.1:8080/test.png"
    )


# ---------------------------------------------------------------------------
# Isolated PostgreSQL real-HTTP integration test
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not _HAS_TEST_DB, reason="FANSIVIBE_TEST_DATABASE_URL not set")
def test_looks_endpoints_project_and_cleanup_isolated_image_refs():
    validate_isolated_test_url(_TEST_DB_URL)

    from app.api.deps import get_current_user_id
    from app.infrastructure.db.session import SessionLocal
    from sqlalchemy import null, update

    test_user_id = uuid4()
    app.dependency_overrides[get_current_user_id] = lambda: test_user_id
    client = TestClient(app)

    target_codes = ("textured_quiff", "classic_stubble", "brushed_up_undercut")
    try:
        with SessionLocal() as db:
            db.execute(
                update(Looks)
                .where(Looks.code == "textured_quiff")
                .values(
                    image_ref={
                        "internal_use": "granted",
                        "publication": "pending",
                        "permission": "internal_only",
                        "assetPath": "assets/images/discover_cat_hairstyles.jpg",
                    }
                )
            )
            db.execute(
                update(Looks)
                .where(Looks.code == "classic_stubble")
                .values(
                    image_ref={
                        "internal_use": "granted",
                        "publication": "pending",
                        "permission": "internal_only",
                        "assetPath": "assets/images/discover_cat_beards.jpg",
                    }
                )
            )
            db.execute(
                update(Looks)
                .where(Looks.code == "brushed_up_undercut")
                .values(
                    image_ref={
                        "internal_use": "granted",
                        "status": "rejected",
                        "assetPath": "assets/images/discover_cat_hairstyles.jpg",
                    }
                )
            )
            db.commit()

        # 1. GET /v1/looks
        feed_res = client.get("/v1/looks")
        assert feed_res.status_code == 200
        by_id = {item["id"]: item for item in feed_res.json()["items"]}
        assert by_id["textured_quiff"]["imageUrl"] == "assets/images/discover_cat_hairstyles.jpg"
        assert by_id["classic_stubble"]["imageUrl"] == "assets/images/discover_cat_beards.jpg"
        assert "imageUrl" not in by_id["side_part"]
        assert "imageUrl" not in by_id["brushed_up_undercut"]

        # 2. GET /v1/looks/for-you
        fy_res = client.get("/v1/looks/for-you")
        assert fy_res.status_code == 200
        fy_by_id = {item["id"]: item for item in fy_res.json()["items"]}
        assert fy_by_id["textured_quiff"]["imageUrl"] == "assets/images/discover_cat_hairstyles.jpg"
        assert "imageUrl" not in fy_by_id["side_part"]

        # 3. GET /v1/looks/{look_id}
        d_quiff = client.get("/v1/looks/textured_quiff")
        assert d_quiff.status_code == 200
        assert d_quiff.json()["imageUrl"] == "assets/images/discover_cat_hairstyles.jpg"

        d_side = client.get("/v1/looks/side_part")
        assert d_side.status_code == 200
        assert "imageUrl" not in d_side.json()
    finally:
        app.dependency_overrides.clear()
        with SessionLocal() as db:
            db.execute(
                update(Looks)
                .where(Looks.code.in_(list(target_codes)))
                .values(image_ref=null())
            )
            db.commit()
            remaining = db.query(Looks).filter(Looks.image_ref.is_not(None)).count()
            assert remaining == 0
