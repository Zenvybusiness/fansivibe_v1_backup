"""End-to-end tests for controlled visual import, publish workflow, and /v1 API."""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import (
    get_production_visual_storage,
    get_visual_catalogue_sql_repository,
)
from app.api.errors import register_error_handlers
from app.api.routers.production_visual_catalogue import router
from app.application.visual_catalogue_import import VisualCatalogueImporter
from app.config.settings import clear_settings_cache
from app.infrastructure.db.models import VisualAssetRow, VisualItem, VisualProvenance
from app.infrastructure.db.session import Base
from app.infrastructure.db.visual_catalogue_sql import VisualCatalogueSQLRepository
from app.infrastructure.external.production_visual_asset_storage import (
    ProductionVisualAssetStorage,
)
from tests.fakes.fake_storage import FakeStorageAdapter

_OP_KEY = "test-operator-key-for-visual-catalogue-012345"


def _make_jpeg(tag: str) -> bytes:
    return b"\xff\xd8\xff\xe0\x00\x10JFIF-" + tag.encode("utf-8")


@pytest.fixture()
def env_setup(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("FANSIVIBE_OPERATOR_API_KEY", _OP_KEY)
    clear_settings_cache()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(
        engine,
        tables=[
            VisualItem.__table__,
            VisualAssetRow.__table__,
            VisualProvenance.__table__,
        ],
    )
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    fake_storage = FakeStorageAdapter()
    visual_storage = ProductionVisualAssetStorage(fake_storage)

    # Create synthetic staging fixture mirroring real Pixabay records.
    staging_dir = tmp_path / "backend" / ".tmp" / "pixabay_staging"
    docs_dir = tmp_path / "docs" / "validation"
    staging_dir.mkdir(parents=True)
    docs_dir.mkdir(parents=True)

    def _write_img(filename: str, data: bytes) -> tuple[str, str]:
        p = staging_dir / filename
        p.write_bytes(data)
        return f"backend/.tmp/pixabay_staging/{filename}", hashlib.sha256(data).hexdigest()

    img_8254067, sha_8254067 = _write_img("pixabay_8254067.jpg", _make_jpeg("hair-1"))
    img_5227800, sha_5227800 = _write_img("pixabay_5227800.jpg", _make_jpeg("shared-acc-foot"))
    img_8026822, sha_8026822 = _write_img("pixabay_8026822.jpg", _make_jpeg("foot-2"))

    def _seed_row(aid: str, cat: str, **extra):
        row = {
            "pixabay_id": aid,
            "provider": "pixabay",
            "category": cat,
            "tags": ["men", cat],
            "creator": f"creator-{aid}",
            "source_page_url": f"https://pixabay.com/photos/{aid}/",
            "quality_score": 4,
            "license_metadata": {
                "license_label": "Free for use under the Pixabay Content License",
                "license_source_url": "https://pixabay.com/service/license-summary/",
            },
            "approval_basis": "manual_review",
            "rights_review_status": "reviewed_no_obvious_issue",
            "rights_review_notes": "No obvious issue",
            "reviewed_at": "2026-12-27",
        }
        row.update(extra)
        return row

    seed_records = [
        _seed_row("8254067", "hair", quality_score=3),
        _seed_row("5227800", "accessories", quality_score=5),
        _seed_row("5227800", "footwear", quality_score=5),
        _seed_row("8026822", "footwear", quality_score=4),
        # Excluded: failed image signature in staging
        _seed_row("10195877", "footwear", quality_score=5),
        # Excluded: rights_check_required
        _seed_row("9000001", "hair", rights_review_status="rights_check_required"),
        # Excluded: rejected
        _seed_row("9000002", "hair", reviewer_decision="rejected"),
        # Excluded: undecided
        _seed_row("9000003", "hair", approval_basis=None, reviewer_decision=None),
    ]
    staging_records = [
        {
            "pixabay_id": "8254067",
            "category": "hair",
            "staging_status": "downloaded",
            "local_staging_path": img_8254067,
            "checksum_sha256": sha_8254067,
            "content_type": "image/jpeg",
        },
        {
            "pixabay_id": "5227800",
            "category": "accessories",
            "staging_status": "downloaded",
            "local_staging_path": img_5227800,
            "checksum_sha256": sha_5227800,
            "content_type": "image/jpeg",
        },
        {
            "pixabay_id": "5227800",
            "category": "footwear",
            "staging_status": "downloaded",
            "local_staging_path": img_5227800,
            "checksum_sha256": sha_5227800,
            "content_type": "image/jpeg",
        },
        {
            "pixabay_id": "8026822",
            "category": "footwear",
            "staging_status": "downloaded",
            "local_staging_path": img_8026822,
            "checksum_sha256": sha_8026822,
            "content_type": "image/jpeg",
        },
        {
            "pixabay_id": "10195877",
            "category": "footwear",
            "staging_status": "download_failed",
            "failure_reason": "invalid PNG signature",
        },
    ]
    (docs_dir / "pixabay_approved_seed.json").write_text(
        json.dumps(
            {
                "seed_type": "local_validation_only_approved_pixabay_records",
                "provider": "pixabay",
                "records": seed_records,
            }
        ),
        encoding="utf-8",
    )
    (docs_dir / "pixabay_staging_assets.json").write_text(
        json.dumps({"records": staging_records}), encoding="utf-8"
    )

    session = SessionLocal()
    repo = VisualCatalogueSQLRepository(session)
    importer = VisualCatalogueImporter(
        repository=repo,
        storage=visual_storage,
        project_root=tmp_path,
    )

    app = FastAPI()
    register_error_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_visual_catalogue_sql_repository] = lambda: repo
    app.dependency_overrides[get_production_visual_storage] = lambda: visual_storage
    client = TestClient(app)

    try:
        yield {
            "client": client,
            "importer": importer,
            "repo": repo,
            "storage": fake_storage,
            "session": session,
        }
    finally:
        session.close()
        engine.dispose()
        clear_settings_cache()


def test_import_dry_run_makes_no_writes(env_setup):
    report = asyncio.run(env_setup["importer"].run(dry_run=True))
    assert report.dry_run is True
    assert report.imported_count == 3
    assert env_setup["session"].query(VisualItem).count() == 0
    assert env_setup["storage"]._objects == {}


def test_import_filters_excludes_idempotent_and_api_publish_lifecycle(env_setup):
    importer = env_setup["importer"]
    repo = env_setup["repo"]
    client = env_setup["client"]

    report1 = asyncio.run(importer.run())
    assert report1.imported_count == 3
    assert set(report1.imported_asset_ids) == {
        "pixabay:8254067",
        "pixabay:5227800",
        "pixabay:8026822",
    }
    excluded_ids = {e.provider_asset_id for e in report1.excluded}
    assert {"10195877", "9000001", "9000002", "9000003"} == excluded_ids

    # Running twice is idempotent and reuses existing storage objects.
    report2 = asyncio.run(importer.run())
    assert report2.imported_count == 3
    assert report2.already_existed_in_storage_count == 3
    assert env_setup["session"].query(VisualItem).count() == 3

    # Duplicate 5227800 is stored once with both categories.
    dup = repo.get_by_provider_asset("pixabay", "5227800")
    assert dup is not None
    assert dup.item.categories == ["accessories", "footwear"]
    assert dup.item.publication_status == "not_published"
    assert dup.asset.storage_status == "available"

    # Nothing visible before explicit publish.
    before = client.get("/v1/visual-catalogue")
    assert before.status_code == 200
    assert before.json()["total"] == 0
    assert before.json()["records"] == []

    # Publish requires operator auth.
    unauth = client.post(f"/v1/visual-catalogue/{dup.item.id}/publish")
    assert unauth.status_code == 401

    # Explicit publish succeeds for approved, stored, complete record.
    pub = client.post(
        f"/v1/visual-catalogue/{dup.item.id}/publish",
        headers={"X-Operator-Key": _OP_KEY},
    )
    assert pub.status_code == 200
    assert pub.json()["publication_status"] == "published"

    # Visible via category filter; no local paths, CDN URLs, or secrets leaked.
    listed = client.get("/v1/visual-catalogue", params={"category": "FOOTWEAR"})
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] == 1
    assert body["records"][0]["asset_id"] == str(dup.item.id)
    assert body["records"][0]["provenance"]["provider"] == "pixabay"
    raw_text = listed.text.lower()
    assert ".tmp" not in raw_text
    assert "local_staging_path" not in raw_text
    assert "cdn.pixabay.com" not in raw_text
    assert _OP_KEY.lower() not in raw_text

    # Unpublish + delete from storage removes visibility and deletes object.
    unpub = client.post(
        f"/v1/visual-catalogue/{dup.item.id}/unpublish",
        params={"delete_from_storage": "true"},
        headers={"X-Operator-Key": _OP_KEY},
    )
    assert unpub.status_code == 200
    assert unpub.json()["publication_status"] == "unpublished"
    assert unpub.json()["storage_status"] == "removed"
    assert "visuals/pixabay/5227800/original.jpg" not in env_setup["storage"]._objects

    after = client.get("/v1/visual-catalogue")
    assert after.status_code == 200
    assert after.json()["total"] == 0


def test_publish_rejects_unapproved_or_failed_storage(env_setup):
    repo = env_setup["repo"]
    client = env_setup["client"]
    bad = repo.upsert_imported(
        provider="pixabay",
        provider_asset_id="777777",
        title="Bad item",
        categories=["hair"],
        tags=[],
        creator="C",
        quality_score=2,
        review_status="rights_check_required",
        object_key="visuals/pixabay/777777/original.jpg",
        thumbnail_key=None,
        content_type="image/jpeg",
        byte_size=10,
        checksum_sha256="b" * 64,
        storage_status="failed",
        source_page_url="https://pixabay.com/photos/777777/",
        license_label="License",
        license_source_url="https://pixabay.com/service/license-summary/",
        attribution_text="Attr",
        rights_status="rights_check_required",
        rights_notes=None,
        reviewed_at=None,
    )
    resp = client.post(
        f"/v1/visual-catalogue/{bad.item.id}/publish",
        headers={"X-Operator-Key": _OP_KEY},
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "VISUAL_NOT_APPROVED"
    # Verify UUID path param is well-formed
    assert UUID(str(bad.item.id)) == bad.item.id
