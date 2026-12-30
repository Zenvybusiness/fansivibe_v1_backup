"""CS-06 B — PostgreSQL 16 Unified Submission Engine Reliability Test.

Runs strictly against isolated `fansivibe_vc03_test` (PostgreSQL 16.16, rev 0053)
using LocalCatalogueObjectStorage in a temp directory. Never touches
`fansivibe_catalogue_dev` or live Cloudflare R2.
"""

from __future__ import annotations

import asyncio
import base64
from datetime import datetime, timedelta, timezone
import io
import os
from pathlib import Path
import tempfile
from uuid import UUID

from PIL import Image
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import sessionmaker

from app.application.catalogue_service import (
    CatalogueError,
    is_entry_customer_eligible,
    record_review_outcome,
    submit_unified_entry,
    unpublish_entry,
    update_entry,
)
from app.infrastructure.db.models import (
    CatalogueAuditEvent,
    CatalogueEntry,
    CatalogueKnowledgeMapping,
    CatalogueRevision,
    Product,
    ProductVariant,
    RetailerOffer,
    VisualAssetRow,
    VisualItem,
    VisualProvenance,
)
from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage


def _png_b64(color: tuple[int, int, int]) -> str:
    img = Image.new("RGB", (48, 48), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _cleanup(db, codes: list[str]):
    entries = db.execute(select(CatalogueEntry).where(CatalogueEntry.collection_code.in_(codes))).scalars().all()
    for e in entries:
        db.execute(delete(CatalogueAuditEvent).where(CatalogueAuditEvent.target_id == str(e.id)))
        db.execute(delete(CatalogueRevision).where(CatalogueRevision.entry_id == e.id))
        db.execute(delete(CatalogueKnowledgeMapping).where(CatalogueKnowledgeMapping.entry_id == e.id))
        assets = db.execute(select(VisualAssetRow).where(VisualAssetRow.catalogue_entry_id == e.id)).scalars().all()
        vi_ids = [a.visual_item_id for a in assets if a.visual_item_id]
        db.execute(delete(VisualAssetRow).where(VisualAssetRow.catalogue_entry_id == e.id))
        for vid in vi_ids:
            db.execute(delete(VisualProvenance).where(VisualProvenance.visual_item_id == vid))
            db.execute(delete(VisualItem).where(VisualItem.id == vid))
        pid = e.target_product_id
        db.delete(e)
        db.flush()
        if pid:
            db.execute(delete(RetailerOffer).where(RetailerOffer.product_id == pid))
            db.execute(delete(ProductVariant).where(ProductVariant.product_id == pid))
            db.execute(delete(Product).where(Product.id == pid))
    db.commit()


def main() -> None:
    dsn = os.environ["CS06_PG_TEST_URL"]
    assert "fansivibe_vc03_test" in dsn and "fansivibe_catalogue_dev" not in dsn
    engine = create_engine(dsn)
    Session = sessionmaker(bind=engine)
    codes = ["CS06-PG-PROD-1", "CS06-PG-PARTIAL-1"]

    with tempfile.TemporaryDirectory(prefix="cs06-pg-media-") as td:
        storage = ProductionVisualAssetStorage(LocalCatalogueObjectStorage(Path(td)))
        db = Session()
        try:
            _cleanup(db, codes)
            now_iso = datetime.now(timezone.utc).isoformat()
            stale_iso = (datetime.now(timezone.utc) - timedelta(days=20)).isoformat()
            img1, img2, img3 = _png_b64((230, 235, 245)), _png_b64((180, 200, 225)), _png_b64((120, 150, 190))

            # 1. Full product submission: 3 images, 2 variants, 3 offers
            payload = {
                "collection_code": codes[0],
                "content_family": "A",
                "primary_category": "Clothing",
                "primary_subcategory": "Shirts",
                "title": "PG16 Oxford Acceptance Shirt",
                "short_description": "Synthetic PostgreSQL 16 verification fixture.",
                "extension_payload": {"prod_brand": "PGTest", "prod_colors": ["blue"], "prod_fit": "regular"},
                "variants": [
                    {"client_id": "v1", "size": "M", "color": "Light blue", "sku": "CS06-M"},
                    {"client_id": "v2", "size": "L", "color": "Light blue", "sku": "CS06-L"},
                ],
                "offers": [
                    {"retailer_slug": "amazon", "product_url": "https://example.invalid/pg-amz", "price": 899, "currency": "INR", "in_stock": True, "last_checked_at": now_iso, "variant_client_id": "v1"},
                    {"retailer_slug": "myntra", "product_url": "https://example.invalid/pg-myn", "price": 999, "currency": "INR", "in_stock": True, "last_checked_at": now_iso, "variant_client_id": "v2"},
                    {"retailer_slug": "flipkart", "product_url": "https://example.invalid/pg-flp", "price": 1099, "currency": "INR", "in_stock": False, "last_checked_at": stale_iso},
                ],
                "knowledge_mappings": [{"canonical_doc_id": "term-oxford-shirt", "mapping_role": "primary"}],
                "media": [
                    {"filename": "1.png", "content_type": "image/png", "content_base64": img1, "asset_role": "primary", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s1", "license_label": "Founder Original", "license_source_url": "https://example.invalid/l1"},
                    {"filename": "2.png", "content_type": "image/png", "content_base64": img2, "asset_role": "front", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s2", "license_label": "Founder Original", "license_source_url": "https://example.invalid/l2"},
                    {"filename": "3.png", "content_type": "image/png", "content_base64": img3, "asset_role": "detail", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s3", "license_label": "Founder Original", "license_source_url": "https://example.invalid/l3"},
                ],
                "action": "submit_publish",
                "approve_and_publish": True,
            }
            r1 = asyncio.run(submit_unified_entry(db, payload=payload, actor_id="founder", storage=storage))
            assert r1["status"] == "published", r1
            eid = UUID(r1["entry"]["id"])
            assert len(r1["entry"]["media"]) == 3
            assert len(r1["entry"]["variants"]) == 2
            assert len(r1["entry"]["offers"]) == 3
            print("PG16_PERSISTENCE=PASS (media=3, variants=2, offers=3)")

            # 2. Duplicate prevention (same code without entry_id)
            try:
                asyncio.run(submit_unified_entry(db, payload=payload, actor_id="founder", storage=storage))
                raise AssertionError("Expected DUPLICATE_ENTRY")
            except CatalogueError as exc:
                assert exc.code == "DUPLICATE_ENTRY" and exc.status_code == 409
                print("PG16_DUPLICATE_PREVENTION=PASS (409 DUPLICATE_ENTRY)")

            # 3. Idempotent retry with entry_id (SHA-256 media dedup, zero duplicates)
            retry = dict(payload, entry_id=str(eid), expected_version=r1["entry"]["version"])
            r2 = asyncio.run(submit_unified_entry(db, payload=retry, actor_id="founder", storage=storage))
            assert len(r2["skipped_duplicate_media"]) == 3
            assert len(r2["entry"]["media"]) == 3
            assert len(r2["entry"]["variants"]) == 2
            assert len(r2["entry"]["offers"]) == 3
            print("PG16_IDEMPOTENT_RETRY=PASS (dedup=3)")

            # 4. Concurrent edit protection (stale expected_version -> 409)
            try:
                update_entry(db, entry_id=eid, payload={"title": "Stale Edit"}, actor_id="cofounder", expected_version=1)
                raise AssertionError("Expected VERSION_CONFLICT")
            except CatalogueError as exc:
                assert exc.status_code == 409
                print("PG16_CONCURRENCY_GUARD=PASS (409)")

            # 5. Restart persistence (fresh session/engine read)
            db.close()
            engine2 = create_engine(dsn)
            with sessionmaker(bind=engine2)() as db2:
                reloaded = db2.get(CatalogueEntry, eid)
                assert reloaded is not None and reloaded.publication_status == "published"
                print("PG16_RESTART_PERSISTENCE=PASS")
                # 6. Unpublish & rights takedown exclusion
                unpub = unpublish_entry(db2, entry_id=eid, actor_id="founder", reason="CS-06 check")
                assert is_entry_customer_eligible(db2, unpub) is False
                revoked = record_review_outcome(db2, entry_id=eid, decision="rights_check_required", notes="Takedown check", actor_id="founder")
                assert is_entry_customer_eligible(db2, revoked) is False
                print("PG16_UNPUBLISH_AND_TAKEDOWN=PASS")
            engine2.dispose()

            # 7. Partial media failure recovery (keeps entry unpublished)
            db = Session()
            r_fail = asyncio.run(submit_unified_entry(
                db,
                payload={
                    "collection_code": codes[1],
                    "content_family": "A",
                    "primary_category": "Clothing",
                    "primary_subcategory": "Shirts",
                    "title": "Partial Fail PG Check",
                    "short_description": "Testing partial media failure recovery on PG16.",
                    "media": [{"filename": "bad.png", "content_type": "image/png", "content_base64": base64.b64encode(b"bad").decode(), "asset_role": "primary", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s", "license_label": "Founder Original", "license_source_url": "https://example.invalid/l"}],
                    "action": "submit_publish",
                    "approve_and_publish": True,
                },
                actor_id="founder",
                storage=storage,
            ))
            assert r_fail["status"] == "incomplete" and r_fail["entry"]["publication_status"] == "not_published"
            print("PG16_PARTIAL_FAILURE_RECOVERY=PASS")
        finally:
            _cleanup(db, codes)
            db.close()
            engine.dispose()
    print("CS06_PG16_ALL=PASSED")


if __name__ == "__main__":
    main()
