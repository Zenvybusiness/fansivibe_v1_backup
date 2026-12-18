"""D06-D — Discover Authorized Visual Staging & Integration Tests."""

from __future__ import annotations

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.application.discover import resolve_look_image_url
from app.config.settings import Settings
from app.domain.ports.storage import StorageConfigurationError
from app.infrastructure.db.models import Looks
from app.infrastructure.external.storage import CloudflareR2StorageAdapter
from app.main import app
from tests.db_safety import validate_isolated_test_url

_TEST_DB_URL = os.environ.get("FANSIVIBE_TEST_DATABASE_URL", "")
_HAS_TEST_DB = bool(_TEST_DB_URL)
_MANIFEST_PATH = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "validation"
    / "D06_D_ASSET_CLEARANCE_MANIFEST.json"
)


def test_d06_d_asset_clearance_manifest_integrity():
    data = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    assert data["milestone"] == "D06-D"
    assert data["summary"]["production_cleared_assets"] == 0
    for entry in data["entries"]:
        if entry["rights_holder"] == "unknown-not-recorded":
            assert entry["publication_eligibility"] == "blocked"
            assert entry["internal_staging_eligibility"] == "blocked"
        assert entry["publication_eligibility"] != "granted"


def test_r2_adapter_fails_closed_when_unconfigured():
    with pytest.raises((ValidationError, StorageConfigurationError)):
        settings = Settings(
            MEDIA_STORAGE_PROVIDER="r2",
            R2_ACCOUNT_ID=None,
            R2_ACCESS_KEY_ID=None,
            R2_SECRET_ACCESS_KEY=None,
            R2_BUCKET_NAME=None,
        )
        CloudflareR2StorageAdapter(settings)


def test_production_gate_blocks_all_staged_internal_and_fixture_assets():
    manifest = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    for entry in manifest["entries"]:
        ref = {
            "internal_use": "granted"
            if entry["internal_staging_eligibility"] == "granted"
            else "pending",
            "publication": "pending",
            "assetPath": entry["asset_path"],
        }
        assert resolve_look_image_url(ref, allow_dev_assets=False) is None


@pytest.mark.skipif(not _HAS_TEST_DB, reason="FANSIVIBE_TEST_DATABASE_URL not set")
def test_isolated_db_staging_and_cleanup_for_hair_beard_and_fallback():
    validate_isolated_test_url(_TEST_DB_URL)

    from app.api.deps import get_current_user_id
    from app.infrastructure.db.session import SessionLocal
    from sqlalchemy import null, update

    test_user_id = uuid4()
    app.dependency_overrides[get_current_user_id] = lambda: test_user_id
    client = TestClient(app)

    codes = ("textured_quiff", "classic_stubble")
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
                        "assetPath": "assets/images/wp1_city_layers_v1_768.webp",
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
                        "assetPath": "assets/images/wp1_soft_contrast_v2_768.webp",
                    }
                )
            )
            db.commit()

        res = client.get("/v1/looks")
        assert res.status_code == 200
        by_id = {item["id"]: item for item in res.json()["items"]}
        assert by_id["textured_quiff"]["imageUrl"] == "assets/images/wp1_city_layers_v1_768.webp"
        assert by_id["classic_stubble"]["imageUrl"] == "assets/images/wp1_soft_contrast_v2_768.webp"
        assert "imageUrl" not in by_id["side_part"]
    finally:
        app.dependency_overrides.clear()
        with SessionLocal() as db:
            db.execute(
                update(Looks).where(Looks.code.in_(list(codes))).values(image_ref=null())
            )
            db.commit()
            assert db.query(Looks).filter(Looks.image_ref.is_not(None)).count() == 0
