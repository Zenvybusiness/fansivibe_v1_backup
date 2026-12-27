from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.deps import get_visual_catalogue_repository
from app.api.routers.visual_catalogue import router
from app.infrastructure.external.visual_catalogue_repository import (
    VisualCatalogueRepository,
)


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_visual_catalogue_repository] = (
        lambda: VisualCatalogueRepository()
    )
    return TestClient(app)


def test_endpoint_returns_approved_validation_records():
    response = _client().get("/dev/validation/visual-catalogue")

    assert response.status_code == 200
    body = response.json()
    assert body["validation_only"] is True
    assert body["count"] == 6
    assert all(item["publication_status"] == "not_published" for item in body["records"])


def test_failed_asset_10195877_is_absent():
    body = _client().get("/dev/validation/visual-catalogue").json()

    assert "10195877" not in {item["asset_id"] for item in body["records"]}


def test_duplicate_5227800_appears_once_with_both_categories():
    body = _client().get("/dev/validation/visual-catalogue").json()
    records = [item for item in body["records"] if item["asset_id"] == "5227800"]

    assert len(records) == 1
    assert records[0]["categories"] == ["accessories", "footwear"]


def test_category_filtering_works():
    response = _client().get(
        "/dev/validation/visual-catalogue", params={"category": "FOOTWEAR"}
    )

    assert response.status_code == 200
    assert {item["asset_id"] for item in response.json()["records"]} == {
        "5227800",
        "8026822",
    }


def test_response_does_not_expose_filesystem_paths():
    body = _client().get("/dev/validation/visual-catalogue").text.lower()

    assert "local_staging_path" not in body
    assert ".tmp" not in body
    assert "visual_assets" not in body
    assert "c:\\users\\" not in body


def test_response_does_not_expose_secret_fields_or_values():
    body = _client().get("/dev/validation/visual-catalogue").text

    assert "PIXABAY_API_KEY" not in body
    assert '"api_key"' not in body.lower()


def test_unsupported_category_returns_empty_records():
    response = _client().get(
        "/dev/validation/visual-catalogue", params={"category": "streetwear"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "validation_only": True,
        "count": 0,
        "records": [],
    }
