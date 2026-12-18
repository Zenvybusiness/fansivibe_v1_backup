"""D06-C — Discover Publication Readiness & Rejection Gate Tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.application.discover import resolve_look_image_url
from app.domain.ports.external import KnowledgeError
from app.domain.ports.repositories import CatalogProductRecord, ProductFilterCriteria
from app.domain.services.candidate_filters import filter_candidate
from app.infrastructure.external.knowledge import _validate_entry


def test_rejects_missing_or_uncertain_rights():
    for ref in (
        {"url": "https://cdn.example.com/a.jpg"},
        {"publication": "pending", "url": "https://cdn.example.com/a.jpg"},
        {"publication": "unknown", "url": "https://cdn.example.com/a.jpg"},
        {"internal_use": "granted", "publication": "pending", "url": "https://cdn.example.com/a.jpg"},
        {"publication": "granted", "permission": "internal_only", "url": "https://cdn.example.com/a.jpg"},
    ):
        assert resolve_look_image_url(ref, allow_dev_assets=False) is None


def test_rejects_expired_or_malformed_permissions():
    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()

    assert (
        resolve_look_image_url(
            {
                "publication": "granted",
                "url": "https://cdn.example.com/hair/quiff.webp",
                "expires_at": past,
            },
            allow_dev_assets=False,
        )
        is None
    )
    assert (
        resolve_look_image_url(
            {
                "publication": "granted",
                "url": "https://cdn.example.com/hair/quiff.webp",
                "expires_at": "not-a-date",
            },
            allow_dev_assets=False,
        )
        is None
    )
    # Naive timestamp without timezone fails closed
    assert (
        resolve_look_image_url(
            {
                "publication": "granted",
                "url": "https://cdn.example.com/hair/quiff.webp",
                "expires_at": "2030-01-01T00:00:00",
            },
            allow_dev_assets=False,
        )
        is None
    )
    # Future timezone-aware expiry succeeds
    assert (
        resolve_look_image_url(
            {
                "publication": "granted",
                "url": "https://cdn.example.com/hair/quiff.webp",
                "expires_at": future,
            },
            allow_dev_assets=False,
        )
        == "https://cdn.example.com/hair/quiff.webp"
    )


def test_rejects_synthetic_and_fixture_representations():
    assert (
        resolve_look_image_url(
            {"publication": "granted", "is_synthetic": True, "url": "https://cdn.example.com/a.jpg"},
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

    synthetic_product = CatalogProductRecord(
        id=uuid4(),
        title="Synthetic Shirt",
        brand="Test",
        category="tops",
        subcategory="shirt",
        attributes={"fixture": True},
        price=1999.0,
        currency="INR",
        availability=True,
        product_url=None,
        image_urls=(),
    )
    assert (
        filter_candidate(
            synthetic_product,
            ProductFilterCriteria(categories=("tops",), include_synthetic=False),
        )
        is False
    )


def test_rejects_incorrect_category_mappings():
    tops_product = CatalogProductRecord(
        id=uuid4(),
        title="Oxford Shirt",
        brand="Atelier",
        category="tops",
        subcategory="shirt",
        attributes={},
        price=2999.0,
        currency="INR",
        availability=True,
        product_url="https://example.com/p/1",
        image_urls=("https://cdn.example.com/shirt.jpg",),
    )
    assert (
        filter_candidate(
            tops_product,
            ProductFilterCriteria(categories=("footwear",), include_synthetic=False),
        )
        is False
    )


def test_rejects_unsupported_reference_details():
    with pytest.raises(KnowledgeError):
        _validate_entry(
            {
                "id": "broken_look",
                "title": "Broken Look",
                "description": "Missing stylingTips and maintenance.",
                "bestFor": "All",
            }
        )


def test_rejects_unapproved_local_assets_and_insecure_urls():
    for bad_ref in (
        {"publication": "granted", "assetPath": "assets/images/discover_cat_hairstyles.jpg"},
        {"publication": "granted", "url": "http://cdn.example.com/insecure.jpg"},
        {"publication": "granted", "url": "javascript:alert(1)"},
        {"publication": "granted", "url": "data:image/png;base64,AAAA"},
        {"publication": "granted", "url": "file:///etc/passwd"},
        {"publication": "granted", "url": "https://user:pass@cdn.example.com/a.jpg"},
        {"publication": "granted", "url": "https://cdn.example.com/has space.jpg"},
        {"publication": "granted", "url": "https://cdn.example.com/" + "a" * 2000},
    ):
        assert resolve_look_image_url(bad_ref, allow_dev_assets=False) is None
