from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.api.deps import get_visual_catalogue_repository
from app.api.routers.visual_catalogue import router
from app.infrastructure.external.visual_catalogue_repository import (
    VisualCatalogueRepository,
)

PNG = b"\x89PNG\r\n\x1a\nendpoint-test-image"


def _row(asset_id: str, category: str, **overrides):
    row = {
        "pixabay_id": asset_id,
        "category": category,
        "provider": "pixabay",
        "creator": "creator",
        "source_page_url": f"https://pixabay.com/photos/item-{asset_id}/",
        "license_metadata": {
            "license_label": "Pixabay Content License",
            "license_source_url": "https://pixabay.com/service/license-summary/",
        },
        "quality_score": 4,
        "approval_basis": "manual_review",
    }
    row.update(overrides)
    return row


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    rows = [
        _row("8254067", "hair", quality_score=3),
        _row("10552935", "hair", quality_score=4),
        _row("5227800", "accessories", quality_score=5),
        _row("188782", "accessories", quality_score=4),
        _row("2450186", "accessories", quality_score=4),
        _row("5227800", "footwear", quality_score=5),
        _row("8026822", "footwear", quality_score=3),
        _row("10195877", "footwear", quality_score=5),
        _row("9000001", "hair", rights_review_status="rights_check_required"),
        _row("9000002", "hair", reviewer_decision="rejected"),
        _row("9000003", "hair", approval_basis=None, reviewer_decision=None),
    ]
    seed_path = tmp_path / "docs/validation/pixabay_approved_seed.json"
    manifest_path = tmp_path / "docs/validation/pixabay_staging_assets.json"
    seed_path.parent.mkdir(parents=True)
    seed_path.write_text(
        json.dumps(
            {
                "seed_type": "local_validation_only_approved_pixabay_records",
                "provider": "pixabay",
                "records": rows,
            }
        ),
        encoding="utf-8",
    )
    staging_rows = []
    for row in rows:
        aid = row["pixabay_id"]
        if aid == "10195877":
            staging_rows.append(
                {
                    "pixabay_id": aid,
                    "category": row["category"],
                    "staging_status": "download_failed",
                    "failure_reason": "invalid PNG signature",
                }
            )
            continue
        payload = PNG + aid.encode("utf-8")
        relative = (
            Path("backend/.tmp/pixabay_staging/visual_assets")
            / "pixabay"
            / f"{aid}.png"
        )
        local_path = tmp_path / relative
        local_path.parent.mkdir(parents=True, exist_ok=True)
        local_path.write_bytes(payload)
        staging_rows.append(
            {
                "pixabay_id": aid,
                "category": row["category"],
                "staging_status": "downloaded",
                "local_staging_path": relative.as_posix(),
                "checksum_sha256": hashlib.sha256(payload).hexdigest(),
                "content_type": "image/png",
            }
        )
    manifest_path.write_text(json.dumps({"records": staging_rows}), encoding="utf-8")

    repo = VisualCatalogueRepository(
        seed_path,
        manifest_path,
        project_root=tmp_path,
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_visual_catalogue_repository] = lambda: repo
    return TestClient(app)


def test_endpoint_returns_approved_validation_records(client):
    response = client.get("/dev/validation/visual-catalogue")

    assert response.status_code == 200
    body = response.json()
    assert body["validation_only"] is True
    assert body["count"] == 6
    ids = {item["asset_id"] for item in body["records"]}
    assert ids == {"8254067", "10552935", "5227800", "188782", "2450186", "8026822"}
    assert {"9000001", "9000002", "9000003"}.isdisjoint(ids)
    assert all(item["publication_status"] == "not_published" for item in body["records"])


def test_failed_asset_10195877_is_absent(client):
    body = client.get("/dev/validation/visual-catalogue").json()

    assert "10195877" not in {item["asset_id"] for item in body["records"]}


def test_duplicate_5227800_appears_once_with_both_categories(client):
    body = client.get("/dev/validation/visual-catalogue").json()
    records = [item for item in body["records"] if item["asset_id"] == "5227800"]

    assert len(records) == 1
    assert records[0]["categories"] == ["accessories", "footwear"]


def test_category_filtering_works(client):
    response = client.get(
        "/dev/validation/visual-catalogue", params={"category": "FOOTWEAR"}
    )

    assert response.status_code == 200
    assert {item["asset_id"] for item in response.json()["records"]} == {
        "5227800",
        "8026822",
    }


def test_response_does_not_expose_filesystem_paths(client):
    body = client.get("/dev/validation/visual-catalogue").text.lower()

    assert "local_staging_path" not in body
    assert ".tmp" not in body
    assert "visual_assets" not in body
    assert "c:\\users\\" not in body


def test_response_does_not_expose_secret_fields_or_values(client):
    body = client.get("/dev/validation/visual-catalogue").text

    assert "PIXABAY_API_KEY" not in body
    assert '"api_key"' not in body.lower()


def test_unsupported_category_returns_empty_records(client):
    response = client.get(
        "/dev/validation/visual-catalogue", params={"category": "streetwear"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "validation_only": True,
        "count": 0,
        "records": [],
    }
