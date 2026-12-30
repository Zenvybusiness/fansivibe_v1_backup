"""WP-03 — Unified Retailer Acquisition, Capability Registry & Collection Package Tests.

Isolated SQLite fixture — never touches fansivibe_catalogue_dev or live R2/retailers.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, MetaData, String, Table, Uuid, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(_type, _compiler, **_kw):
    return "JSON"


from app.application.acquisition_service import (
    export_collection_package,
    import_collection_package,
)
from app.domain.services.source_acquisition import (
    COLLECTION_PACKAGE_SCHEMA_VERSION,
    list_source_capabilities,
    validate_collection_package,
    validate_safe_url,
)
from app.infrastructure.db.models import (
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
    ProductMatchCandidate,
    ProductVariant,
    ProductSourceMap,
    Retailer,
    RetailerOffer,
    VisualAssetRow,
    VisualItem,
    VisualProvenance,
)


def _make_db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'wp03.sqlite'}")
    meta = MetaData()
    for nm, tp in (("looks", String), ("raw_source_records", Uuid), ("users", Uuid), ("saved_looks", Uuid)):
        Table(nm, meta, Column("code" if nm == "looks" else "id", tp, primary_key=True))
    for tbl in (
        Product.__table__, ProductVariant.__table__, ProductSourceMap.__table__,
        Retailer.__table__, RetailerOffer.__table__, OfferPriceHistory.__table__,
        VisualItem.__table__, VisualAssetRow.__table__, VisualProvenance.__table__,
        DiscoveryEvent.__table__, FeedbackEvents.__table__,
        CatalogueImportBatch.__table__, CatalogueEntry.__table__,
        CatalogueKnowledgeMapping.__table__, LookComponent.__table__,
        CatalogueRevision.__table__, CatalogueAuditEvent.__table__,
        ProductMatchCandidate.__table__,
    ):
        c = tbl.to_metadata(meta)
        for col in c.columns:
            col.server_default = None
        c.constraints = {x for x in c.constraints if not (hasattr(x, "sqltext") and ("char_length" in str(x.sqltext) or "::" in str(x.sqltext) or "btrim" in str(x.sqltext)))}
    meta.create_all(engine)
    return engine, sessionmaker(bind=engine)


def test_source_registry_fail_closed():
    caps = {s["source_id"]: s for s in list_source_capabilities()}
    assert caps["founder_studio"]["authorized"] is True
    assert caps["research_package"]["authorized"] is True
    for retailer in ("amazon_in", "flipkart", "myntra", "ajio", "meesho", "brand_website", "authorized_supplier"):
        assert caps[retailer]["authorized"] is False
        assert caps[retailer]["rate_limit_rpm"] == 0


def test_ssrf_and_url_security_guards():
    assert validate_safe_url("https://example.invalid/shirt")[0] is True
    assert validate_safe_url("http://example.invalid/shirt")[0] is False
    assert validate_safe_url("https://127.0.0.1/admin")[0] is False
    assert validate_safe_url("https://localhost:8000/secret")[0] is False
    assert validate_safe_url("https://169.254.169.254/latest/meta-data")[0] is False
    assert validate_safe_url("https://10.0.0.5/internal")[0] is False
    assert validate_safe_url("https://evil.example/x", allowed_domains=("amazon.in",))[0] is False


def test_malformed_and_unauthorized_packages_rejected():
    # Unsupported schema version
    r1 = validate_collection_package({"schema_version": "9.9", "source_id": "research_package", "items": [{}]})
    assert r1["valid"] is False
    assert any(e["code"] == "UNSUPPORTED_SCHEMA" for e in r1["errors"])

    # Unauthorized retailer source
    r2 = validate_collection_package({"schema_version": "1.0", "source_id": "amazon_in", "items": [{"source_product_id": "A1", "title": "Shirt", "primary_category": "Clothing", "primary_subcategory": "Shirts", "short_description": "Desc"}]})
    assert r2["valid"] is False
    assert any(e["code"] == "SOURCE_NOT_AUTHORIZED" for e in r2["errors"])


def test_package_dry_run_import_idempotency_and_uncertain_match_guard(tmp_path):
    engine, Session = _make_db(tmp_path)
    try:
        with Session() as db:
            # Seed existing canonical product to trigger POSSIBLE_MATCH (missing GTIN!)
            now = datetime.now(timezone.utc)
            existing = Product(
                id=uuid4(), title="511 Slim Fit Jeans", brand="Levi Strauss & Co",
                category="Clothing", subcategory="Jeans", attributes={}, image_urls=[],
                first_seen_at=now, last_verified_at=now, created_at=now, updated_at=now,
            )
            db.add(existing)
            db.commit()

            pkg = {
                "schema_version": COLLECTION_PACKAGE_SCHEMA_VERSION,
                "source_id": "research_package",
                "items": [
                    {
                        "source_product_id": "RP-OX-001",
                        "title": "Oxford Button-Down Shirt",
                        "brand": "TestBrand",
                        "primary_category": "Clothing",
                        "primary_subcategory": "Shirts",
                        "short_description": "Synthetic valid package item with unverified visual ref.",
                        "variants": [{"color": "White", "size": "M", "sku": "TB-W-M"}],
                        "offers": [{"retailer_slug": "myntra", "product_url": "https://example.invalid/ox", "price": 1299, "currency": "INR", "in_stock": True, "last_checked_at": now.isoformat()}],
                        "visual_refs": [{"source_url": "https://example.invalid/img.jpg", "asset_role": "primary", "rights_status": "rights_check_required"}],
                    },
                    {
                        "source_product_id": "RP-LV-001",
                        "title": "Levi's 511 Slim Fit Jeans",
                        "brand": "Levis",
                        "primary_category": "Clothing",
                        "primary_subcategory": "Jeans",
                        "short_description": "Uncertain match without GTIN should route to review queue.",
                        "offers": [{"retailer_slug": "amazon", "product_url": "https://example.invalid/511", "price": 2499, "currency": "INR"}],
                    },
                ],
            }

            # Dry run makes zero writes
            dry = import_collection_package(db, package=pkg, dry_run=True, actor_id="founder")
            assert dry["status"] == "validated"
            assert db.query(CatalogueEntry).count() == 0
            assert any(w["code"] == "RIGHTS_UNVERIFIED" for w in dry["validation"]["warnings"])

            # Import lands strictly as drafts (NEVER auto-published!)
            imp = import_collection_package(db, package=pkg, dry_run=False, actor_id="founder")
            assert imp["status"] == "imported_as_drafts"
            assert all(r["publication_status"] == "not_published" for r in imp["results"])
            assert imp["results"][0]["visual_refs_downloaded"] is False
            assert imp["results"][1]["match_status"] == "POSSIBLE_MATCH"
            assert imp["results"][1]["match_candidate_recorded"] is True
            assert db.query(ProductMatchCandidate).count() == 1

            # Idempotent retry skips duplicates cleanly
            imp2 = import_collection_package(db, package=pkg, dry_run=False, actor_id="founder")
            assert all(r["action"] == "skipped_duplicate" for r in imp2["results"])
            assert db.query(CatalogueEntry).count() == 2

            # Export produces valid v1.0 JSON package
            first_eid = imp["results"][0]["entry_id"]
            from uuid import UUID
            exported = export_collection_package(db, entry_id=UUID(first_eid))
            assert exported["schema_version"] == "1.0"
            assert exported["items"][0]["title"] == "Oxford Button-Down Shirt"
    finally:
        engine.dispose()
