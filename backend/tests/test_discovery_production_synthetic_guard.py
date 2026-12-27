"""Verify production Discovery routes never return synthetic/fixture products."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.api.deps import (
    get_candidate_repository,
    get_optional_user_id,
    get_user_state_repository,
    get_wardrobe_repository,
)
from app.api.routers.discovery import _resolve_include_synthetic, router
from app.config.settings import clear_settings_cache
from app.domain.ports.repositories import CatalogProductRecord


def _product(*, name: str, is_synthetic: bool = False, is_fixture: bool = False) -> CatalogProductRecord:
    now = datetime.now(timezone.utc)
    attrs: dict = {"color": "navy", "material": "cotton", "fit": "regular"}
    if is_synthetic:
        attrs["synthetic"] = True
    if is_fixture:
        attrs["fixture"] = True
    return CatalogProductRecord(
        id=uuid4(),
        title=name,
        brand="TestBrand",
        category="tops",
        subcategory="shirt",
        attributes=attrs,
        price=1999.0,
        currency="INR",
        availability=True,
        product_url="https://example.com/item",
        image_urls=("https://example.com/item.jpg",),
        created_at=now,
        updated_at=now,
    )


class _StubCandidateRepo:
    def __init__(self, products: list[CatalogProductRecord]) -> None:
        self._products = products
        self.last_include_synthetic: bool | None = None

    def _filter(self, criteria):
        self.last_include_synthetic = criteria.include_synthetic
        if criteria.include_synthetic:
            return list(self._products)
        return [p for p in self._products if not (p.is_synthetic or p.is_fixture)]

    def count_candidates(self, criteria) -> int:
        return len(self._filter(criteria))

    def get_candidates(self, criteria, *, sort_order="newest", offset=0, limit=20):
        return self._filter(criteria)[offset : offset + limit]


class _EmptyUserStateRepo:
    def get_by_user_id(self, _user_id):
        return None


class _EmptyWardrobeRepo:
    def list_by_user(self, _user_id):
        return []


def _make_client(repo: _StubCandidateRepo) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_candidate_repository] = lambda: repo
    app.dependency_overrides[get_user_state_repository] = lambda: _EmptyUserStateRepo()
    app.dependency_overrides[get_wardrobe_repository] = lambda: _EmptyWardrobeRepo()
    app.dependency_overrides[get_optional_user_id] = lambda: None
    return TestClient(app)


def _set_prod_env(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "production")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://prod_user:prod_pw@db.internal:5432/prod_db"
    )
    monkeypatch.setenv("FANSIVIBE_AUTH_SECRET", "s" * 40)
    monkeypatch.setenv("FANSIVIBE_ALLOW_DEV_TOKEN", "false")
    monkeypatch.setenv("MEDIA_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("R2_BUCKET_NAME", "fansivibe-prod")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "fake-access-key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "fake-secret-key")
    monkeypatch.setenv("R2_ENDPOINT_URL", "https://acct.r2.cloudflarestorage.com")
    monkeypatch.setenv("MEDIA_UPLOAD_HMAC_SECRET", "h" * 40)
    clear_settings_cache()


@pytest.fixture(autouse=True)
def _reset_settings():
    clear_settings_cache()
    yield
    clear_settings_cache()


def _set_staging_env(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "staging")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://stg_user:stg_pw@db.internal:5432/stg_db"
    )
    monkeypatch.setenv("FANSIVIBE_AUTH_SECRET", "t" * 40)
    monkeypatch.setenv("FANSIVIBE_ALLOW_DEV_TOKEN", "false")
    monkeypatch.setenv("MEDIA_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("R2_BUCKET_NAME", "fansivibe-staging")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "fake-access-key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "fake-secret-key")
    monkeypatch.setenv("R2_ENDPOINT_URL", "https://acct.r2.cloudflarestorage.com")
    monkeypatch.setenv("MEDIA_UPLOAD_HMAC_SECRET", "k" * 40)
    clear_settings_cache()


def test_resolve_include_synthetic_policy(monkeypatch):
    _set_prod_env(monkeypatch)
    assert _resolve_include_synthetic(None) is False
    assert _resolve_include_synthetic(True) is False
    assert _resolve_include_synthetic(False) is False

    _set_staging_env(monkeypatch)
    assert _resolve_include_synthetic(None) is False
    assert _resolve_include_synthetic(True) is False
    assert _resolve_include_synthetic(False) is False

    monkeypatch.setenv("FANSIVIBE_ENV", "development")
    clear_settings_cache()
    assert _resolve_include_synthetic(None) is True
    assert _resolve_include_synthetic(True) is True
    assert _resolve_include_synthetic(False) is False


def test_production_for_you_blocks_synthetic_by_default_and_override(monkeypatch):
    _set_prod_env(monkeypatch)
    repo = _StubCandidateRepo(
        [
            _product(name="Real Shirt"),
            _product(name="Synthetic Shirt", is_synthetic=True),
            _product(name="Fixture Shirt", is_fixture=True),
        ]
    )
    client = _make_client(repo)

    for params in ({}, {"include_synthetic": "true"}, {"include_synthetic": "false"}):
        resp = client.get("/v1/discovery/for-you", params=params)
        assert resp.status_code == 200
        assert repo.last_include_synthetic is False
        titles = [item["title"] for item in resp.json()["items"]]
        assert titles == ["Real Shirt"]


def test_staging_for_you_and_complete_looks_block_synthetic(monkeypatch):
    _set_staging_env(monkeypatch)
    repo = _StubCandidateRepo(
        [
            _product(name="Real Shirt"),
            _product(name="Synthetic Shirt", is_synthetic=True),
            _product(name="Fixture Shirt", is_fixture=True),
        ]
    )
    client = _make_client(repo)

    for params in ({}, {"include_synthetic": "true"}, {"include_synthetic": "false"}):
        resp = client.get("/v1/discovery/for-you", params=params)
        assert resp.status_code == 200
        assert repo.last_include_synthetic is False
        assert [item["title"] for item in resp.json()["items"]] == ["Real Shirt"]

    for params in ({}, {"include_synthetic": "true"}):
        resp = client.get("/v1/discovery/looks/complete", params=params)
        assert resp.status_code == 200
        assert repo.last_include_synthetic is False


def test_production_complete_looks_blocks_synthetic_override(monkeypatch):
    _set_prod_env(monkeypatch)
    repo = _StubCandidateRepo([_product(name="Synthetic Shirt", is_synthetic=True)])
    client = _make_client(repo)

    for params in ({}, {"include_synthetic": "true"}):
        resp = client.get("/v1/discovery/looks/complete", params=params)
        assert resp.status_code == 200
        assert repo.last_include_synthetic is False


def test_development_preserves_default_opt_out_and_opt_in(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "development")
    clear_settings_cache()
    repo = _StubCandidateRepo(
        [
            _product(name="Real Shirt"),
            _product(name="Synthetic Shirt", is_synthetic=True),
        ]
    )
    client = _make_client(repo)

    default_resp = client.get("/v1/discovery/for-you")
    assert default_resp.status_code == 200
    assert repo.last_include_synthetic is True
    assert {item["title"] for item in default_resp.json()["items"]} == {
        "Real Shirt",
        "Synthetic Shirt",
    }

    opt_out_resp = client.get(
        "/v1/discovery/for-you", params={"include_synthetic": "false"}
    )
    assert opt_out_resp.status_code == 200
    assert repo.last_include_synthetic is False
    assert [item["title"] for item in opt_out_resp.json()["items"]] == ["Real Shirt"]

    opt_in_resp = client.get(
        "/v1/discovery/for-you", params={"include_synthetic": "true"}
    )
    assert opt_in_resp.status_code == 200
    assert repo.last_include_synthetic is True
    assert {item["title"] for item in opt_in_resp.json()["items"]} == {
        "Real Shirt",
        "Synthetic Shirt",
    }
