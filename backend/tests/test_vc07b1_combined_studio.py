"""VC-07B.1 Combined Content Studio backend tests (CS-01..CS-04).

Uses an isolated temporary SQLite database and LocalCatalogueObjectStorage.
Never touches fansivibe_catalogue_dev or live Cloudflare R2.
"""

from __future__ import annotations

import asyncio
import base64
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
from uuid import UUID
import pytest
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(_type, _compiler, **_kw):
    return "JSON"

from app.application.catalogue_service import (
    CatalogueError,
    get_dashboard_analytics,
    is_entry_customer_eligible,
    remove_media_asset,
    submit_unified_entry,
    suggest_collection_code,
    unpublish_entry,
)
from app.infrastructure.db.models import (
    Base,
    CatalogueAuditEvent,
    CatalogueEntry,
    CatalogueImportBatch,
    CatalogueKnowledgeMapping,
    CatalogueRevision,
    DiscoveryEvent,
    FeedbackEvents,
    LookComponent,
    OfferPriceHistory,
    Product,
    ProductVariant,
    Retailer,
    RetailerOffer,
    VisualAssetRow,
    VisualItem,
    VisualProvenance,
)
from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage


def _make_png_b64(color: tuple[int, int, int]) -> str:
    img = Image.new("RGB", (64, 64), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


@pytest.fixture()
def isolated_env(tmp_path: Path):
    from sqlalchemy import Column, MetaData, String, Table, Uuid

    engine = create_engine(f"sqlite:///{tmp_path / 'vc07b1_test.sqlite'}")
    tables = [
        Product.__table__,
        ProductVariant.__table__,
        Retailer.__table__,
        RetailerOffer.__table__,
        OfferPriceHistory.__table__,
        VisualItem.__table__,
        VisualAssetRow.__table__,
        VisualProvenance.__table__,
        CatalogueImportBatch.__table__,
        CatalogueEntry.__table__,
        CatalogueKnowledgeMapping.__table__,
        LookComponent.__table__,
        CatalogueRevision.__table__,
        CatalogueAuditEvent.__table__,
        DiscoveryEvent.__table__,
        FeedbackEvents.__table__,
    ]
    test_meta = MetaData()
    Table("looks", test_meta, Column("code", String, primary_key=True))
    Table("raw_source_records", test_meta, Column("id", Uuid, primary_key=True))
    Table("users", test_meta, Column("id", Uuid, primary_key=True))
    Table("saved_looks", test_meta, Column("id", Uuid, primary_key=True))
    for tbl in tables:
        copied = tbl.to_metadata(test_meta)
        for col in copied.columns:
            col.server_default = None
        copied.constraints = {
            c for c in copied.constraints
            if not (hasattr(c, "sqltext") and ("char_length" in str(c.sqltext) or "::" in str(c.sqltext) or "btrim" in str(c.sqltext)))
        }
    test_meta.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    storage = ProductionVisualAssetStorage(LocalCatalogueObjectStorage(tmp_path / "media"))
    try:
        yield db, storage
    finally:
        db.close()
        engine.dispose()


def test_unified_product_submit_multi_image_variants_offers_and_retry(isolated_env):
    db, storage = isolated_env
    code = suggest_collection_code(db, category="Clothing", subcategory="Shirts")
    assert code == "FV-CLO-SH-001"

    img1 = _make_png_b64((240, 240, 245))
    img2 = _make_png_b64((210, 220, 235))
    now_iso = datetime.now(timezone.utc).isoformat()
    stale_iso = (datetime.now(timezone.utc) - timedelta(days=20)).isoformat()

    payload = {
        "collection_code": code,
        "content_family": "A",
        "primary_category": "Clothing",
        "primary_subcategory": "Shirts",
        "title": "Synthetic Oxford Shirt Test",
        "subtitle": "Isolated CS-04 verification fixture",
        "short_description": "A synthetic oxford shirt entry for automated acceptance testing.",
        "secondary_tags": ["oxford", "smart-casual"],
        "source_layer": "verified_fact",
        "extension_payload": {
            "prod_brand": "TestBrand",
            "prod_colors": ["white"],
            "prod_fit": "regular",
            "prod_materials": ["cotton"],
            "prod_formality": "smart_casual",
        },
        "variants": [
            {"client_id": "v1", "size": "M", "color": "White", "sku": "SYN-M-WHT"},
            {"client_id": "v2", "size": "L", "color": "White", "sku": "SYN-L-WHT"},
        ],
        "offers": [
            {
                "retailer_slug": "myntra",
                "product_url": "https://example.invalid/shirt-m",
                "price": 1299,
                "currency": "INR",
                "in_stock": True,
                "last_checked_at": now_iso,
                "variant_client_id": "v1",
            },
            {
                "retailer_slug": "amazon",
                "product_url": "https://example.invalid/shirt-stale",
                "price": 1399,
                "currency": "INR",
                "in_stock": True,
                "last_checked_at": stale_iso,
            },
        ],
        "knowledge_mappings": [{"canonical_doc_id": "term-oxford-shirt", "mapping_role": "primary"}],
        "media": [
            {
                "filename": "front.png",
                "content_type": "image/png",
                "content_base64": img1,
                "asset_role": "primary",
                "provider": "founder_original",
                "rights_status": "approved_for_public",
                "source_page_url": "https://example.invalid/src1",
                "license_label": "Founder Original",
                "license_source_url": "https://example.invalid/lic1",
                "attribution_text": "Synthetic test image",
            },
            {
                "filename": "detail.png",
                "content_type": "image/png",
                "content_base64": img2,
                "asset_role": "detail",
                "provider": "founder_original",
                "rights_status": "approved_for_public",
                "source_page_url": "https://example.invalid/src2",
                "license_label": "Founder Original",
                "license_source_url": "https://example.invalid/lic2",
                "attribution_text": "Synthetic detail image",
            },
        ],
        "action": "submit_publish",
        "approve_and_publish": False,
    }

    res = asyncio.run(submit_unified_entry(db, payload=payload, actor_id="founder", storage=storage))
    assert res["status"] == "pending_review"
    assert len(res["uploaded_asset_ids"]) == 2
    assert res["entry"]["publication_status"] == "not_published"
    assert len(res["entry"]["variants"]) == 2
    assert len(res["entry"]["offers"]) == 2
    assert len(res["entry"]["media"]) == 2

    # Duplicate collection_code without entry_id must return 409 DUPLICATE_ENTRY
    with pytest.raises(CatalogueError) as exc:
        asyncio.run(submit_unified_entry(db, payload=payload, actor_id="founder", storage=storage))
    assert exc.value.code == "DUPLICATE_ENTRY"

    # Retry with entry_id and duplicate image bytes deduplicates cleanly & publishes when authorized
    retry_payload = dict(payload)
    retry_payload["entry_id"] = res["entry"]["id"]
    retry_payload["expected_version"] = res["entry"]["version"]
    retry_payload["approve_and_publish"] = True
    res2 = asyncio.run(submit_unified_entry(db, payload=retry_payload, actor_id="founder", storage=storage))
    assert res2["status"] == "published"
    assert len(res2["skipped_duplicate_media"]) == 2
    assert len(res2["entry"]["media"]) == 2
    assert len(res2["entry"]["variants"]) == 2
    assert len(res2["entry"]["offers"]) == 2

    # Detaching primary image promotes the remaining image to primary
    first_asset_id = res2["entry"]["media"][0]["id"]
    remaining = remove_media_asset(
        db,
        entry_id=UUID(res2["entry"]["id"]),
        asset_id=UUID(first_asset_id),
        actor_id="founder",
    )
    assert len(remaining) == 1
    assert remaining[0].asset_role == "primary"

    # Analytics reflects real DB counts (incl. 1 stale offer)
    analytics = get_dashboard_analytics(db)
    assert analytics["total_entries"] == 1
    assert analytics["published_count"] == 1
    assert analytics["stale_offers_count"] == 1
    assert len(analytics["recent_activity"]) >= 1

    # Unpublish removes customer eligibility immediately
    entry = unpublish_entry(db, entry_id=UUID(res2["entry"]["id"]), actor_id="founder")
    assert is_entry_customer_eligible(db, entry) is False


def test_partial_media_failure_never_publishes_incomplete_entry(isolated_env):
    db, storage = isolated_env
    res = asyncio.run(submit_unified_entry(
        db,
        payload={
            "content_family": "A",
            "primary_category": "Clothing",
            "primary_subcategory": "Shirts",
            "title": "Incomplete Upload Test",
            "short_description": "Testing safe partial failure handling without publishing.",
            "media": [
                {
                    "filename": "corrupt.png",
                    "content_type": "image/png",
                    "content_base64": base64.b64encode(b"not-a-png").decode("ascii"),
                    "asset_role": "primary",
                    "provider": "founder_original",
                    "rights_status": "approved_for_public",
                    "source_page_url": "https://example.invalid/s",
                    "license_label": "Founder Original",
                    "license_source_url": "https://example.invalid/l",
                }
            ],
            "action": "submit_publish",
            "approve_and_publish": True,
        },
        actor_id="founder",
        storage=storage,
    ))
    assert res["status"] == "incomplete"
    assert len(res["failed_media"]) == 1
    assert res["entry"]["publication_status"] == "not_published"


def test_hairstyle_and_beard_publish_without_retailer_offers(isolated_env):
    db, storage = isolated_env
    img = _make_png_b64((180, 160, 150))
    for cat, sub, title in (
        ("Hairstyles", "Short", "Synthetic Textured Crop"),
        ("Beard and grooming", "Beard styles", "Synthetic Short Stubble"),
    ):
        res = asyncio.run(submit_unified_entry(
            db,
            payload={
                "content_family": "B",
                "primary_category": cat,
                "primary_subcategory": sub,
                "title": title,
                "short_description": f"Synthetic reference fixture for {title} without retailer offers.",
                "media": [
                    {
                        "filename": "ref.png",
                        "content_type": "image/png",
                        "content_base64": img,
                        "asset_role": "primary",
                        "provider": "founder_original",
                        "rights_status": "approved_for_public",
                        "source_page_url": "https://example.invalid/s",
                        "license_label": "Founder Original",
                        "license_source_url": "https://example.invalid/l",
                    }
                ],
                "action": "submit_publish",
                "approve_and_publish": True,
            },
            actor_id="founder",
            storage=storage,
        ))
        assert res["status"] == "published", res
        assert res["entry"]["offers"] == []
