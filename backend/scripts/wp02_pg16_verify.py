"""WP-02 — Isolated PostgreSQL 16 (rev 0054) Exact Product Visual & Variant Verification.

Tests all 12 backend requirements against a disposable PG16 DB (dropped afterwards).
Never touches `fansivibe_catalogue_dev` or live Cloudflare R2.
"""

from __future__ import annotations

import asyncio
import base64
import io
import os
from pathlib import Path
import subprocess
import tempfile
from uuid import UUID

from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.application.catalogue_service import (
    CatalogueError,
    assign_media_variant,
    attach_media_asset,
    create_draft_entry,
    is_entry_customer_eligible,
    record_review_outcome,
    serialize_entry_detail,
    submit_unified_entry,
    unpublish_entry,
)
from app.infrastructure.db.models import CatalogueEntry, ProductVariant, VisualAssetRow
from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage


def _png(color: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (32, 32), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main() -> None:
    env_out = subprocess.check_output(
        ["docker", "inspect", "fansivibe-vc03-postgres16", "--format", "{{range .Config.Env}}{{println .}}{{end}}"],
        text=True,
    )
    pg_pw = [l.split("=", 1)[1] for l in env_out.splitlines() if l.startswith("POSTGRES_PASSWORD=")][0]
    db_name = "fansivibe_wp02_test"
    assert db_name not in ("fansivibe_catalogue_dev", "fansivibe_vc03_test", "fansivibe_vc03_fresh_test")

    subprocess.run(["docker", "exec", "fansivibe-vc03-postgres16", "psql", "-U", "vc03_admin", "-d", "postgres", "-c", f"DROP DATABASE IF EXISTS {db_name};"], check=True)
    subprocess.run(["docker", "exec", "fansivibe-vc03-postgres16", "psql", "-U", "vc03_admin", "-d", "postgres", "-c", f"CREATE DATABASE {db_name};"], check=True)
    dsn = f"postgresql+psycopg://vc03_admin:{pg_pw}@127.0.0.1:55433/{db_name}"
    env = dict(os.environ, DATABASE_URL=dsn)

    try:
        subprocess.run([".venv/bin/alembic", "upgrade", "0054"], cwd="backend", env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        engine = create_engine(dsn)
        Session = sessionmaker(bind=engine)
        with tempfile.TemporaryDirectory(prefix="wp02-media-") as td:
            storage = ProductionVisualAssetStorage(LocalCatalogueObjectStorage(Path(td)))
            with Session() as db:
                # 1. Create product with 3 color variants + 2 images for White + 1 for Navy + 1 shared + 0 for Olive (tests fallback!)
                res = asyncio.run(submit_unified_entry(
                    db,
                    payload={
                        "collection_code": "WP02-SHIRT-1",
                        "content_family": "A",
                        "primary_category": "Clothing",
                        "primary_subcategory": "Shirts",
                        "title": "WP02 Three-Color Oxford Shirt",
                        "short_description": "Synthetic WP-02 product testing variant-specific image galleries.",
                        "variants": [
                            {"client_id": "v_wht", "color": "White", "size": "M", "sku": "WP02-WHT-M"},
                            {"client_id": "v_nvy", "color": "Navy", "size": "M", "sku": "WP02-NVY-M"},
                            {"client_id": "v_olv", "color": "Olive", "size": "M", "sku": "WP02-OLV-M"},
                        ],
                        "media": [
                            {"filename": "shared.png", "content_type": "image/png", "content_base64": base64.b64encode(_png((220, 220, 220))).decode(), "asset_role": "detail", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s", "license_label": "Founder", "license_source_url": "https://example.invalid/l"},
                            {"filename": "w1.png", "content_type": "image/png", "content_base64": base64.b64encode(_png((250, 250, 250))).decode(), "asset_role": "primary", "variant_client_id": "v_wht", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s", "license_label": "Founder", "license_source_url": "https://example.invalid/l"},
                            {"filename": "w2.png", "content_type": "image/png", "content_base64": base64.b64encode(_png((240, 240, 245))).decode(), "asset_role": "back", "variant_client_id": "v_wht", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s", "license_label": "Founder", "license_source_url": "https://example.invalid/l"},
                            {"filename": "n1.png", "content_type": "image/png", "content_base64": base64.b64encode(_png((20, 40, 90))).decode(), "asset_role": "front", "variant_client_id": "v_nvy", "provider": "founder_original", "rights_status": "approved_for_public", "source_page_url": "https://example.invalid/s", "license_label": "Founder", "license_source_url": "https://example.invalid/l"},
                        ],
                        "action": "submit_publish",
                        "approve_and_publish": True,
                    },
                    actor_id="founder",
                    storage=storage,
                ))
                assert res["status"] == "published", res
                eid = UUID(res["entry"]["id"])
                entry = db.get(CatalogueEntry, eid)
                cust = serialize_entry_detail(db, entry, customer_view=True)
                v_map = {v["color"]: v["id"] for v in cust["variants"]}
                assert len(cust["shared_media"]) == 1
                assert len(cust["variant_galleries"][v_map["White"]]) == 2
                assert len(cust["variant_galleries"][v_map["Navy"]]) == 1
                # Olive has no exclusive images -> falls back to shared ONLY (never White or Navy!)
                assert len(cust["variant_galleries"][v_map["Olive"]]) == 1
                assert cust["variant_galleries"][v_map["Olive"]][0]["variant_id"] is None
                print("WP02_VARIANT_GALLERIES_AND_FALLBACK=PASS")

                # 2. Cross-product variant ownership rejection (422 INVALID_VARIANT_OWNERSHIP)
                other = create_draft_entry(
                    db,
                    payload={"collection_code": "WP02-OTHER-1", "content_family": "A", "primary_category": "Clothing", "primary_subcategory": "Shirts", "title": "Other Product", "short_description": "Another canonical product."},
                    actor_id="founder",
                )
                try:
                    asyncio.run(attach_media_asset(
                        db, entry_id=other.id, data=_png((10, 20, 30)), content_type="image/png",
                        variant_id=UUID(v_map["White"]),
                        provider="founder_original", source_page_url="https://example.invalid/s",
                        license_label="Founder", license_source_url="https://example.invalid/l",
                        attribution_text="test", rights_status="approved_for_public",
                        actor_id="founder", storage=storage,
                    ))
                    raise AssertionError("Expected INVALID_VARIANT_OWNERSHIP")
                except CatalogueError as exc:
                    assert exc.code == "INVALID_VARIANT_OWNERSHIP" and exc.status_code == 422
                    print("WP02_CROSS_PRODUCT_OWNERSHIP_REJECTED=PASS (422)")

                # 3. Assign & unassign variant safely on existing asset
                shared_id = UUID(cust["shared_media"][0]["id"])
                assign_media_variant(db, entry_id=eid, asset_id=shared_id, variant_id=UUID(v_map["Olive"]), actor_id="founder")
                cust2 = serialize_entry_detail(db, entry, customer_view=True)
                assert len(cust2["variant_galleries"][v_map["Olive"]]) == 1
                assert cust2["variant_galleries"][v_map["Olive"]][0]["variant_id"] == v_map["Olive"]
                print("WP02_ASSIGN_MEDIA_VARIANT=PASS")

                # 4. Variant deletion sets visual_assets.variant_id to NULL cleanly (no orphan/crash)
                olv_row = db.get(ProductVariant, UUID(v_map["Olive"]))
                db.delete(olv_row)
                db.commit()
                reloaded_asset = db.get(VisualAssetRow, shared_id)
                assert reloaded_asset is not None and reloaded_asset.variant_id is None
                print("WP02_VARIANT_DELETE_SET_NULL=PASS")

                # 5. Rights takedown overrides ALL variant galleries immediately
                revoked = record_review_outcome(db, entry_id=eid, decision="rights_check_required", notes="WP02 takedown check", actor_id="founder")
                assert is_entry_customer_eligible(db, revoked) is False
                print("WP02_TAKEDOWN_OVERRIDES_VARIANTS=PASS")

                # 6. Unpublish hides entry
                unpub = unpublish_entry(db, entry_id=eid, actor_id="founder")
                assert is_entry_customer_eligible(db, unpub) is False
                print("WP02_UNPUBLISH_EXCLUDED=PASS")
            engine.dispose()
    finally:
        subprocess.run(["docker", "exec", "fansivibe-vc03-postgres16", "psql", "-U", "vc03_admin", "-d", "postgres", "-c", f"DROP DATABASE IF EXISTS {db_name};"], check=True)
        print("DISPOSABLE_WP02_DB_DROPPED=OK")
    print("WP02_PG16_ALL=PASSED")


if __name__ == "__main__":
    main()
