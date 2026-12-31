"""Comprehensive VC-03 + VC-04 test suite (isolated disposable DB, zero live R2/prod).

Covers:
- D1: authoritative M3 eligibility (5 preserved term-* docs stay eligible; dev-only stay withheld)
- D3: operator auth + HMAC-signed actor identity (no spoofed X-Actor-Id)
- D4: 14-day manual offer freshness TTL (fresh, aging, stale, unverified)
- D5: ethnic footwear category allocation (Footwear=80, Total=1,000)
- Media validation (signature check, SHA-256 dedup, 1:N images, rights blocking)
- Workbook generator & importer (25 sheets, formula rejection, dry-run, idempotent retry, lands as draft)
- Full 10-entry representative vertical slice across Families A-E
- Optimistic concurrency, revision history, and admin audit events
"""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import io
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(_type, _compiler, **_kw):
    return "JSON"

from app.api.deps import get_db
from app.application.catalogue_workbook import (
    WORKBOOK_SHEETS,
    generate_xlsx_bytes,
    parse_xlsx_safely,
)
from app.config.settings import get_settings
from app.domain.catalogue_contract import (
    AUTHORITATIVE_PRESERVED_DOCS,
    classify_offer_freshness,
    load_category_inventory,
    load_knowledge_eligibility_index,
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
from app.main import app

OP_KEY = "test-operator-key-vc03-vc04-minimum-length"
ACTOR_SECRET = "test-actor-hmac-secret-vc03-vc04"

# Valid 1x1 PNG bytes
_TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
_TINY_PNG_ALT = _TINY_PNG + b"\x00"  # distinct SHA-256, valid PNG header


def _admin_headers(actor: str = "founder", key: str = OP_KEY, sig_override: str | None = None) -> dict[str, str]:
    sig = sig_override or hmac.new(ACTOR_SECRET.encode(), actor.encode(), hashlib.sha256).hexdigest()
    return {
        "X-Operator-Key": key,
        "X-Admin-Actor": actor,
        "X-Admin-Actor-Sig": sig,
    }


@pytest.fixture()
def isolated_client(monkeypatch, tmp_path):
    monkeypatch.setenv("FANSIVIBE_OPERATOR_API_KEY", OP_KEY)
    monkeypatch.setenv("FANSIVIBE_ADMIN_ACTOR_SECRET", ACTOR_SECRET)
    get_settings.cache_clear()

    db_path = tmp_path / "vc03_test.sqlite"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    tables = [
        Product.__table__,
        ProductVariant.__table__,
        Retailer.__table__,
        RetailerOffer.__table__,
        OfferPriceHistory.__table__,
        VisualItem.__table__,
        VisualAssetRow.__table__,
        VisualProvenance.__table__,
        DiscoveryEvent.__table__,
        FeedbackEvents.__table__,
        CatalogueImportBatch.__table__,
        CatalogueEntry.__table__,
        CatalogueKnowledgeMapping.__table__,
        LookComponent.__table__,
        CatalogueRevision.__table__,
        CatalogueAuditEvent.__table__,
    ]
    from sqlalchemy import Column, MetaData, String, Table, Uuid
    test_meta = MetaData()
    # Stub tables for external FKs referenced by pre-existing ORM models
    Table("looks", test_meta, Column("code", String, primary_key=True))
    Table("raw_source_records", test_meta, Column("id", Uuid, primary_key=True))
    Table("users", test_meta, Column("id", Uuid, primary_key=True))
    Table("saved_looks", test_meta, Column("id", Uuid, primary_key=True))
    # Build SQLite-compatible copies of tables (PostgreSQL ::jsonb/gen_random_uuid defaults stripped in test fixture only)
    for tbl in tables:
        copied = tbl.to_metadata(test_meta)
        for col in copied.columns:
            col.server_default = None
        copied.constraints = {
            c for c in copied.constraints
            if not (hasattr(c, "sqltext") and ("char_length" in str(c.sqltext) or "::" in str(c.sqltext) or "btrim" in str(c.sqltext)))
        }
    test_meta.create_all(engine)

    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def _override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    client = TestClient(app)
    yield client, SessionLocal
    app.dependency_overrides.pop(get_db, None)
    get_settings.cache_clear()


def test_d5_category_inventory_totals():
    inv = load_category_inventory()
    total = sum(r["proposed_target"] for r in inv)
    footwear = sum(r["proposed_target"] for r in inv if r["domain"] == "Footwear")
    assert total == 1000
    assert footwear == 80
    subcats = {r["primary_subcategory"] for r in inv}
    assert "Traditional footwear" in subcats
    assert "Sandals and slides" in subcats


def test_d1_authoritative_knowledge_eligibility():
    idx = load_knowledge_eligibility_index()
    assert len(idx) == 1013
    for doc_id in AUTHORITATIVE_PRESERVED_DOCS:
        entry = idx[doc_id]
        assert entry.authoritative_status == "published"
        assert entry.effective_status == "published"
        assert entry.customer_eligible is True
        assert entry.source_layer == "authoritative"
    dev_only = [e for e in idx.values() if e.source_layer == "dev_overlay"]
    assert dev_only
    assert all(not e.customer_eligible for e in dev_only)


def test_adi03c_pilot_assets_persist_locally_and_stay_hidden(isolated_client, tmp_path):
    """The two real pilot sets persist through the production storage wrapper without publication."""
    import asyncio
    from pathlib import Path

    from app.application.catalogue_service import attach_media_asset, get_media_content
    from app.application.appearance_references import get_customer_appearance_reference
    from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
    from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage

    _client, SessionLocal = isolated_client
    root = Path(__file__).resolve().parents[2]
    asset_root = root / "docs/validation/appearance_data/adi03a_assets"
    storage = ProductionVisualAssetStorage(LocalCatalogueObjectStorage(tmp_path / "pilot-media"))
    views_by_style = {
        "hair-french-crop": ("hair-french-crop", ("front", "left", "right", "back")),
        "grooming-short-boxed-beard": (
            "grooming-short-boxed-beard", ("front", "left", "right", "neckline")
        ),
    }
    with SessionLocal() as db:
        entries = {}
        for canonical, (folder, views) in views_by_style.items():
            entry = CatalogueEntry(
                id=__import__("uuid").uuid4(),
                collection_code=f"TEST-ONLY-{canonical.upper()}",
                content_family="D", primary_category="Appearance",
                primary_subcategory="Practical styling guides", secondary_tags=[],
                title=f"Test fixture {canonical}", short_description="Isolated pilot fixture",
                surface_targets=["discover"], source_layer="editorial_judgment",
                review_status="rights_check_required", publication_status="not_published",
                version=1, extension_payload={"app_barber_instructions": "test fixture only"},
                created_by="adi03c-test", updated_by="adi03c-test",
                created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc),
            )
            db.add(entry)
            db.flush()
            entries[canonical] = entry
            db.add(CatalogueKnowledgeMapping(
                entry_id=entry.id, canonical_doc_id=f"term-{canonical}",
                mapping_role="primary", created_by="adi03c-test", created_at=datetime.now(timezone.utc),
            ))
            for order, view in enumerate(views):
                image = (asset_root / folder / "v2" / "originals" / f"{view}.png").read_bytes()
                asset = asyncio.run(attach_media_asset(
                    db, entry_id=entry.id, data=image, content_type="image/png",
                    asset_role="primary" if order == 0 else "detail", sort_order=order,
                    view_role=view, alt_text=f"{canonical} {view} view",
                    provider="codex_builtin_image_gen", source_page_url="internal://generated",
                    license_label="Generated; rights review pending", license_source_url="internal://pending",
                    attribution_text="Generated candidate; not cleared for publication",
                    rights_status="rights_check_required", actor_id="adi03c-test", storage=storage,
                ))
                if order == 0:
                    assert asset.asset_role == "primary"
                if order == 1:
                    with pytest.raises(Exception) as duplicate:
                        asyncio.run(attach_media_asset(
                            db, entry_id=entry.id, data=image, content_type="image/png",
                            asset_role="detail", sort_order=order, view_role=view,
                            provider="codex_builtin_image_gen", source_page_url="internal://generated",
                            license_label="Generated; rights review pending", license_source_url="internal://pending",
                            attribution_text="Generated candidate; not cleared for publication",
                            rights_status="rights_check_required", actor_id="adi03c-test", storage=storage,
                        ))
                    assert getattr(duplicate.value, "code", None) == "DUPLICATE_MEDIA"
        db.commit()
        ids = {key: value.id for key, value in entries.items()}
        assert get_customer_appearance_reference(db, "hair-french-crop") is None

    # Reopen the same SQLite DB and local store to verify durable associations and bytes.
    with SessionLocal() as db:
        for canonical, (folder, views) in views_by_style.items():
            entry = db.get(CatalogueEntry, ids[canonical])
            assets = db.execute(
                __import__("sqlalchemy").select(VisualAssetRow)
                .where(VisualAssetRow.catalogue_entry_id == entry.id)
                .order_by(VisualAssetRow.sort_order)
            ).scalars().all()
            assert [asset.view_role for asset in assets] == list(views)
            assert [asset.asset_role for asset in assets] == ["primary", "detail", "detail", "detail"]
            assert all(asset.pixel_width == 1254 and asset.pixel_height == 1254 for asset in assets)
            data, content_type = asyncio.run(get_media_content(
                db, asset_id=assets[0].id, customer_only=False, storage=storage,
            ))
            assert data.startswith(bytes((137,)) + b"PNG") and content_type == "image/png"


def test_adi03c_synthetic_eligible_reference_serializes_and_expands_without_code_changes(isolated_client, tmp_path, monkeypatch):
    """Test-only fixtures prove retrieval and ingestion-based expansion without promoting pilot knowledge."""
    import asyncio
    import io
    from pathlib import Path
    from types import SimpleNamespace
    from uuid import uuid4

    from PIL import Image

    from app.application import appearance_references
    from app.application.catalogue_service import attach_media_asset, create_draft_entry
    from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
    from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage

    client, SessionLocal = isolated_client
    test_doc = "test-only-adi03c-french-crop"
    canonical_id = "test-only-french-crop"
    extra_doc = "test-only-adi03d-textured-quiff"
    extra_canonical = "test-only-textured-quiff"
    monkeypatch.setattr(appearance_references.corpus, "load_documents", lambda: [])
    monkeypatch.setattr(appearance_references.corpus, "build_index", lambda _docs: {
        "by_canonical": {
            ("term", canonical_id): {"entity_kind": "hair", "doc_id": test_doc},
            ("term", extra_canonical): {"entity_kind": "hair", "doc_id": extra_doc},
        }
    })
    eligibility = {
        test_doc: SimpleNamespace(customer_eligible=True, label="Test-only term", effective_status="published"),
        extra_doc: SimpleNamespace(customer_eligible=True, label="Test-only expansion", effective_status="published"),
    }
    monkeypatch.setattr(appearance_references, "load_knowledge_eligibility_index", lambda: eligibility)
    storage = ProductionVisualAssetStorage(LocalCatalogueObjectStorage(tmp_path / "eligible-media"))
    with SessionLocal() as db:
        entry = CatalogueEntry(
            id=uuid4(), collection_code="TEST-ONLY-ELIGIBLE-HAIR", content_family="D",
            primary_category="Appearance", primary_subcategory="Practical styling guides",
            secondary_tags=[], title="Test French Crop", short_description="Synthetic acceptance fixture",
            surface_targets=["discover", "stylist"], source_layer="editorial_judgment",
            review_status="approved", publication_status="published", version=1,
            extension_payload={"app_barber_instructions": "Test fixture instruction"},
            target_look_code="TEST-ONLY-M4-LOOK", created_by="adi03c-test", updated_by="adi03c-test",
            created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc),
        )
        db.add(entry)
        db.flush()
        db.execute(text("INSERT INTO looks(code) VALUES ('TEST-ONLY-M4-LOOK')"))
        db.add(CatalogueKnowledgeMapping(
            entry_id=entry.id, canonical_doc_id=test_doc, mapping_role="primary", created_by="adi03c-test",
            created_at=datetime.now(timezone.utc),
        ))
        for order, view in enumerate(("front", "left", "right", "back")):
            stream = io.BytesIO()
            Image.new("RGB", (8, 8), color=(order * 40, 80, 120)).save(stream, format="PNG")
            asyncio.run(attach_media_asset(
                db, entry_id=entry.id, data=stream.getvalue(), content_type="image/png",
                asset_role="primary" if order == 0 else "detail", sort_order=order,
                view_role=view, provider="adi03c-test", source_page_url="test://fixture",
                license_label="Test-only fixture", license_source_url="test://fixture",
                attribution_text="Synthetic test image", rights_status="approved_for_public",
                actor_id="adi03c-test", storage=storage,
            ))
        db.commit()
        entry_id = str(entry.id)
        result = appearance_references.get_customer_appearance_reference(db, canonical_id)
        assert result is not None
        assert [item["view_role"] for item in result["gallery"]] == ["front", "left", "right", "back"]
        assert result["primary_image"]["asset_role"] == "primary"
        assert result["practical_information"]["barber_instructions"] == "Test fixture instruction"
        assert db.get(CatalogueEntry, entry.id).target_look_code == "TEST-ONLY-M4-LOOK"
        assert db.execute(text("SELECT count(*) FROM catalogue_entries WHERE target_look_code='TEST-ONLY-M4-LOOK' AND review_status='approved' AND publication_status='published'")).scalar_one() == 1
        assert appearance_references.get_customer_appearance_reference_for_recommendation(
            db, "TEST-ONLY-M4-LOOK"
        )["catalogue_entry_id"] == entry_id
        assert appearance_references.get_customer_appearance_reference_for_recommendation(
            db, "related-name-only"
        ) is None
        mapping = db.execute(
            __import__("sqlalchemy").select(CatalogueKnowledgeMapping).where(
                CatalogueKnowledgeMapping.entry_id == entry.id
            )
        ).scalar_one()
        mapping.mapping_role = "related"
        db.flush()
        assert appearance_references.get_customer_appearance_reference(db, canonical_id) is None
        mapping.mapping_role = "primary"
        db.flush()
        eligibility[test_doc].customer_eligible = False
        assert appearance_references.get_customer_appearance_reference(db, canonical_id) is None
        eligibility[test_doc].customer_eligible = True
        front = db.execute(
            __import__("sqlalchemy").select(VisualAssetRow).where(
                VisualAssetRow.catalogue_entry_id == entry.id,
                VisualAssetRow.sort_order == 0,
            )
        ).scalar_one()
        front.view_role = None
        db.flush()
        assert appearance_references.get_customer_appearance_reference(db, canonical_id) is None
        front.view_role = "front"
        front.storage_status = "removed"
        db.flush()
        assert appearance_references.get_customer_appearance_reference(db, canonical_id) is None
        front.storage_status = "available"
        db.flush()

        added = create_draft_entry(
            db,
            payload={
                "collection_code": "TEST-ONLY-ADI03D-QUIFF",
                "content_family": "D",
                "primary_category": "Hairstyles",
                "primary_subcategory": "Short",
                "title": "Synthetic Textured Quiff",
                "short_description": "Test-only incremental fixture",
                "extension_payload": {"app_barber_instructions": "Synthetic test instruction"},
            },
            actor_id="adi03d-test",
        )
        added.review_status = "approved"
        added.publication_status = "published"
        db.add(CatalogueKnowledgeMapping(
            entry_id=added.id, canonical_doc_id=extra_doc, mapping_role="primary",
            created_by="adi03d-test", created_at=datetime.now(timezone.utc),
        ))
        for order, view in enumerate(("front", "left", "right", "back")):
            stream = io.BytesIO()
            Image.new("RGB", (8, 8), color=(20, order * 50, 90)).save(stream, format="PNG")
            asyncio.run(attach_media_asset(
                db, entry_id=added.id, data=stream.getvalue(), content_type="image/png",
                asset_role="primary" if order == 0 else "detail", sort_order=order,
                view_role=view, provider="adi03d-test", source_page_url="test://fixture",
                license_label="Test-only fixture", license_source_url="test://fixture",
                attribution_text="Synthetic test image", rights_status="approved_for_public",
                actor_id="adi03d-test", storage=storage,
            ))
        db.commit()
        expansion = appearance_references.get_customer_appearance_reference(db, extra_canonical)
        assert expansion is not None
        assert expansion["name"] == "Synthetic Textured Quiff"
        assert [item["view_role"] for item in expansion["gallery"]] == ["front", "left", "right", "back"]
        from app.application.catalogue_service import CatalogueError, get_media_content
        storage._storage._resolve(front.object_key).unlink()
        with pytest.raises(CatalogueError) as unavailable:
            asyncio.run(get_media_content(
                db, asset_id=front.id, customer_only=True, storage=storage,
            ))
        assert unavailable.value.status_code == 404

    response = client.get(f"/v1/catalogue/appearance/{canonical_id}")
    assert response.status_code == 200
    assert [media["view_role"] for media in response.json()["gallery"]] == ["front", "left", "right", "back"]
    expanded = client.get(f"/v1/catalogue/appearance/{extra_canonical}")
    assert expanded.status_code == 200
    assert expanded.json()["name"] == "Synthetic Textured Quiff"
    assert client.get("/v1/catalogue/appearance/unresolved-style").status_code == 404


def test_d4_offer_freshness_ttl():
    now = datetime(2026, 12, 29, 0, 0, tzinfo=timezone.utc)
    assert classify_offer_freshness(price=1200, last_checked_at=now - timedelta(hours=2), now=now)["freshness_status"] == "fresh"
    aging = classify_offer_freshness(price=1200, last_checked_at=now - timedelta(days=5), now=now)
    assert aging["freshness_status"] == "aging" and aging["include_in_price_comparison"] is True and aging["freshness_warning"]
    stale = classify_offer_freshness(price=1200, last_checked_at=now - timedelta(days=15), now=now)
    assert stale["freshness_status"] == "stale" and stale["include_in_price_comparison"] is False
    unv = classify_offer_freshness(price=None, last_checked_at=now, now=now)
    assert unv["freshness_status"] == "unverified" and unv["include_in_price_comparison"] is False


def test_content_studio_allocates_stable_unique_collection_codes(isolated_client):
    import asyncio
    from app.application.catalogue_service import submit_unified_entry

    _, SessionLocal = isolated_client
    payload = {
        "content_family": "D",
        "primary_category": "Hairstyles",
        "primary_subcategory": "Short",
        "title": "Synthetic appearance reference",
        "short_description": "Isolated allocation test",
    }
    with SessionLocal() as db:
        first = asyncio.run(submit_unified_entry(db, payload=payload, actor_id="allocation-test"))
        second = asyncio.run(submit_unified_entry(db, payload=payload, actor_id="allocation-test"))
        assert first["entry"]["collection_code"] == "FV-HAI-SH-001"
        assert second["entry"]["collection_code"] == "FV-HAI-SH-002"
        assert first["entry"]["collection_code"] != second["entry"]["collection_code"]


def test_target_look_code_persists_exactly_and_rejects_invalid_or_published_reassignment(isolated_client):
    from app.application.catalogue_service import CatalogueError, create_draft_entry, update_entry

    _, SessionLocal = isolated_client
    with SessionLocal() as db:
        db.execute(text("INSERT INTO looks(code) VALUES ('LOOK-Exact-Ref'), ('LOOK-Other-Ref')"))
        db.commit()
        payload = {
            "collection_code": "TEST-LOOK-EXACT-PERSIST",
            "content_family": "D",
            "primary_category": "Hairstyles",
            "primary_subcategory": "Short",
            "title": "Exact identity test",
            "short_description": "Draft reference identity",
            "target_look_code": "LOOK-Exact-Ref",
        }
        with pytest.raises(CatalogueError, match="existing look"):
            create_draft_entry(
                db,
                payload={**payload, "collection_code": "TEST-LOOK-INVALID", "target_look_code": "LOOK-Approximate"},
                actor_id="look-test",
            )
        entry = create_draft_entry(db, payload=payload, actor_id="look-test")
        assert entry.target_look_code == "LOOK-Exact-Ref"
        entry = update_entry(db, entry_id=entry.id, payload={"title": "Unrelated edit"}, actor_id="look-test")
        assert entry.target_look_code == "LOOK-Exact-Ref"
        with pytest.raises(CatalogueError, match="existing look"):
            update_entry(db, entry_id=entry.id, payload={"target_look_code": "LOOK-Approximate"}, actor_id="look-test")
        entry.publication_status = "published"
        db.commit()
        with pytest.raises(CatalogueError, match="cannot be reassigned"):
            update_entry(db, entry_id=entry.id, payload={"target_look_code": "LOOK-Other-Ref"}, actor_id="look-test")


def test_d3_auth_and_actor_signature(isolated_client):
    client, _ = isolated_client
    assert client.get("/v1/admin/catalogue/entries").status_code == 401
    assert client.get("/v1/admin/catalogue/entries", headers={"X-Operator-Key": "wrong"}).status_code == 403
    bad_sig = _admin_headers(actor="founder", sig_override="deadbeef")
    assert client.post("/v1/admin/catalogue/entries", headers=bad_sig, json={}).status_code == 403
    assert client.get("/v1/admin/catalogue/entries", headers=_admin_headers()).status_code == 200


def test_workbook_generation_formula_rejection_and_idempotent_import(isolated_client):
    client, _ = isolated_client
    tpl = generate_xlsx_bytes()
    parsed = parse_xlsx_safely(tpl)
    assert len(parsed) == len(WORKBOOK_SHEETS) == 25

    # Inject synthetic test row
    wb = generate_xlsx_bytes({
        "03_Clothing": [[
            "TEST-WB-001", "A", "Clothing", "Shirts", "Synthetic Workbook Shirt", "Test subtitle",
            "A synthetic test shirt created strictly for automated importer checks.", "cotton,test",
            "TestBrand", "regular", "cotton", "white", "solid", "casual", "summer", "verified_fact",
        ]],
        "22_Knowledge_Mappings": [["TEST-WB-001", "term-oxford-shirt", "primary", "test mapping"]],
    })
    h = _admin_headers("founder_wb")
    dry = client.post("/v1/admin/catalogue/workbook/import?dry_run=true", headers=h, files={"file": ("test.xlsx", wb, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert dry.status_code == 200
    assert dry.json()["counts"] == {"create": 1, "update": 0, "noop": 0}
    assert dry.json()["errors"] == []

    imp1 = client.post("/v1/admin/catalogue/workbook/import?dry_run=false", headers=h, files={"file": ("test.xlsx", wb, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert imp1.status_code == 200
    assert imp1.json()["counts"]["create"] == 1

    # Duplicate retry is idempotent (noop)
    imp2 = client.post("/v1/admin/catalogue/workbook/import?dry_run=false", headers=h, files={"file": ("test.xlsx", wb, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert imp2.status_code == 200
    assert imp2.json()["counts"] == {"create": 0, "update": 0, "noop": 1}

    # Draft is NOT exposed publicly
    assert client.get("/v1/catalogue/TEST-WB-001").status_code == 404

    # Formula rejection check
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        zf.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="03_Clothing" sheetId="1" r:id="rId1"/></sheets></workbook>')
        zf.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        zf.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>collection_code</t></is></c></row><row r="2"><c r="A2"><f>1+1</f><v>2</v></c></row></sheetData></worksheet>')
    bad = client.post("/v1/admin/catalogue/workbook/import?dry_run=true", headers=h, files={"file": ("bad.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert bad.status_code == 422


def test_ten_entry_vertical_slice_full_lifecycle(isolated_client):
    client, _ = isolated_client
    h = _admin_headers("founder_slice")
    now = datetime.now(timezone.utc)

    fixtures = [
        ("VS-01", "A", "Clothing", "Shirts", "Synthetic Oxford Shirt", "A synthetic office shirt fixture for vertical slice testing.", {"prod_brand": "TestBrandA"}),
        ("VS-02", "A", "Footwear", "Traditional footwear", "Synthetic Jutti Pair", "A synthetic traditional footwear fixture tagged ethnic_footwear.", {"prod_brand": "TestBrandB"}),
        ("VS-03", "A", "Accessories", "Watches", "Synthetic Field Watch", "A synthetic watch fixture for vertical slice verification.", {"prod_brand": "TestBrandC"}),
        ("VS-04", "A", "Beard and grooming", "Grooming products and tools", "Synthetic Beard Trimmer", "A synthetic grooming tool fixture for vertical slice testing.", {"prod_brand": "TestBrandD"}),
        ("VS-05", "B", "Hairstyles", "Short", "Synthetic Textured Crop", "A synthetic short haircut reference fixture for testing.", {"app_length_band": "short"}),
        ("VS-06", "B", "Beard and grooming", "Beard styles", "Synthetic Short Stubble", "A synthetic stubble beard reference fixture for testing.", {"app_length_band": "stubble"}),
        ("VS-07", "C", "Complete outfits", "Office and interview", "Synthetic Interview Look", "A synthetic composite outfit referencing VS-01 and VS-02.", {"look_occasion_context": "interview"}),
        ("VS-08", "B", "Appearance education and trends", "Color palettes", "Synthetic Neutral Palette", "A synthetic office color palette swatch fixture for testing.", {"app_palette_hex_swatches": ["#111827", "#FFFFFF", "#4B5563"]}),
        ("VS-09", "D", "Appearance education and trends", "Practical styling guides", "Synthetic Fit Check Guide", "A synthetic educational guide fixture with zero personal verdicts.", {"edu_guide_format": "explainer"}),
        ("VS-10", "E", "Appearance education and trends", "Trend references", "Synthetic Relaxed Tailoring", "A synthetic manual trend observation fixture for testing.", {"trd_scope": "india_metro", "trd_season_window": "2026-W", "trd_source_citations": ["https://example.invalid/source"]}),
    ]

    created_ids: dict[str, str] = {}
    for code, fam, cat, subcat, title, desc, ext in fixtures:
        r = client.post("/v1/admin/catalogue/entries", headers=h, json={
            "collection_code": code,
            "content_family": fam,
            "primary_category": cat,
            "primary_subcategory": subcat,
            "title": title,
            "short_description": desc,
            "secondary_tags": ["ethnic_footwear"] if code == "VS-02" else ["synthetic"],
            "extension_payload": ext,
        })
        assert r.status_code == 201, r.text
        eid = r.json()["id"]
        created_ids[code] = eid

        # Attach authorized test image for Families A/B/C
        if fam in ("A", "B", "C"):
            m = client.post(f"/v1/admin/catalogue/entries/{eid}/media", headers=h, json={
                "content_base64": base64.b64encode(_TINY_PNG).decode(),
                "content_type": "image/png",
                "asset_role": "primary",
                "sort_order": 0,
                "provider": "founder_original",
                "source_page_url": "https://example.invalid/src",
                "license_label": "Test Only",
                "license_source_url": "https://example.invalid/lic",
                "attribution_text": "Synthetic test asset",
                "rights_status": "approved_for_public",
            })
            assert m.status_code == 201, m.text

    # Extra media, SHA-256 duplicate rejection, variants & D4 offers on VS-01
    vs01 = created_ids["VS-01"]
    dup = client.post(f"/v1/admin/catalogue/entries/{vs01}/media", headers=h, json={
        "content_base64": base64.b64encode(_TINY_PNG).decode(),
        "content_type": "image/png",
        "asset_role": "side",
        "provider": "founder_original",
        "source_page_url": "https://example.invalid/src",
        "license_label": "Test Only",
        "license_source_url": "https://example.invalid/lic",
        "attribution_text": "dup",
        "rights_status": "approved_for_public",
    })
    assert dup.status_code == 409
    second_img = client.post(f"/v1/admin/catalogue/entries/{vs01}/media", headers=h, json={
        "content_base64": base64.b64encode(_TINY_PNG_ALT).decode(),
        "content_type": "image/png",
        "asset_role": "side",
        "sort_order": 1,
        "provider": "founder_original",
        "source_page_url": "https://example.invalid/src",
        "license_label": "Test Only",
        "license_source_url": "https://example.invalid/lic",
        "attribution_text": "side view",
        "rights_status": "approved_for_public",
    })
    assert second_img.status_code == 201

    assert client.post(f"/v1/admin/catalogue/entries/{vs01}/variants", headers=h, json={"sku": "OX-M-W", "size": "M", "color": "White"}).status_code == 201
    assert client.post(f"/v1/admin/catalogue/entries/{vs01}/variants", headers=h, json={"sku": "OX-L-W", "size": "L", "color": "White"}).status_code == 201
    assert client.post(f"/v1/admin/catalogue/entries/{vs01}/offers", headers=h, json={"retailer_slug": "shop-fresh", "product_url": "https://example.invalid/fresh", "price": 1299, "last_checked_at": now.isoformat()}).status_code == 201
    assert client.post(f"/v1/admin/catalogue/entries/{vs01}/offers", headers=h, json={"retailer_slug": "shop-stale", "product_url": "https://example.invalid/stale", "price": 999, "last_checked_at": (now - timedelta(days=20)).isoformat()}).status_code == 201

    # D1 knowledge mapping on VS-01: preserved authoritative term-oxford-shirt
    assert client.post(f"/v1/admin/catalogue/entries/{vs01}/knowledge-mappings", headers=h, json={"canonical_doc_id": "term-oxford-shirt", "mapping_role": "primary"}).status_code == 201

    # Family C look components on VS-07
    assert client.put(f"/v1/admin/catalogue/entries/{created_ids['VS-07']}/look-components", headers=h, json={
        "components": [
            {"slot_name": "top", "component_collection_code": "VS-01", "is_required": True, "sort_order": 0},
            {"slot_name": "footwear", "component_collection_code": "VS-02", "is_required": True, "sort_order": 1},
        ]
    }).status_code == 200

    # Approve & publish all 10 entries; verify customer read + D4 stale offer filtered
    for code, eid in created_ids.items():
        # Cannot publish before approval
        assert client.post(f"/v1/admin/catalogue/entries/{eid}/publish", headers=h).status_code == 409
        assert client.post(f"/v1/admin/catalogue/entries/{eid}/review", headers=h, json={"decision": "approved"}).status_code == 200
        pub = client.post(f"/v1/admin/catalogue/entries/{eid}/publish", headers=h)
        assert pub.status_code == 200, f"{code}: {pub.text}"
        cust = client.get(f"/v1/catalogue/{code}")
        assert cust.status_code == 200
        assert cust.json()["demand_signal_available"] is False

    # Stale offer excluded from VS-01 customer read; 2 media assets preserved; D1 mapping eligible
    vs01_cust = client.get("/v1/catalogue/VS-01").json()
    assert len(vs01_cust["media"]) == 2
    assert len(vs01_cust["offers"]) == 1 and vs01_cust["offers"][0]["retailer_slug"] == "shop-fresh"
    assert vs01_cust["knowledge_mappings"][0]["customer_eligible"] is True

    # Optimistic concurrency conflict check
    bad_edit = client.patch(f"/v1/admin/catalogue/entries/{vs01}", headers=h, json={"expected_version": 1, "title": "Stale Edit"})
    assert bad_edit.status_code == 409

    # Revision history & unpublish hides from customer read
    assert len(client.get(f"/v1/admin/catalogue/entries/{vs01}/revisions", headers=h).json()["items"]) >= 3
    assert client.post(f"/v1/admin/catalogue/entries/{vs01}/unpublish", headers=h, json={"reason": "test"}).status_code == 200
    assert client.get("/v1/catalogue/VS-01").status_code == 404

    # Audit trail records authenticated actor
    audit = client.get("/v1/admin/catalogue/audit-events", headers=h).json()["items"]
    assert audit and all(a["actor_id"] == "founder_slice" for a in audit)

    # Rights check blocks publication on a new entry
    r_bad = client.post("/v1/admin/catalogue/entries", headers=h, json={
        "collection_code": "VS-BAD-RIGHTS", "content_family": "A", "primary_category": "Clothing",
        "primary_subcategory": "Shirts", "title": "Unapproved Rights Shirt",
        "short_description": "Fixture verifying missing/unapproved media rights block publishing.",
        "extension_payload": {"prod_brand": "TestBrand"},
    })
    bad_id = r_bad.json()["id"]
    client.post(f"/v1/admin/catalogue/entries/{bad_id}/media", headers=h, json={
        "content_base64": base64.b64encode(_TINY_PNG).decode(), "content_type": "image/png",
        "provider": "unknown", "source_page_url": "https://example.invalid/s",
        "license_label": "Unknown", "license_source_url": "https://example.invalid/l",
        "attribution_text": "unknown", "rights_status": "rights_check_required",
    })
    client.post(f"/v1/admin/catalogue/entries/{bad_id}/review", headers=h, json={"decision": "approved"})
    assert client.post(f"/v1/admin/catalogue/entries/{bad_id}/publish", headers=h).status_code == 422


def test_real_media_storage_thumbnail_primary_and_publish_gate(isolated_client):
    client, _ = isolated_client
    h = _admin_headers("founder_media")
    e = client.post("/v1/admin/catalogue/entries", headers=h, json={
        "collection_code": "MED-01", "content_family": "A", "primary_category": "Clothing",
        "primary_subcategory": "Shirts", "title": "Media Storage Verification Shirt",
        "short_description": "Verifies real image byte storage, WebP thumbnails, and publish gating.",
        "extension_payload": {"prod_brand": "TestBrand"},
    })
    eid = e.json()["id"]

    # Upload 2 distinct PNGs
    m1 = client.post(f"/v1/admin/catalogue/entries/{eid}/media", headers=h, json={
        "content_base64": base64.b64encode(_TINY_PNG).decode(), "content_type": "image/png",
        "asset_role": "primary", "sort_order": 0, "provider": "founder_original",
        "source_page_url": "https://example.invalid/s1", "license_label": "Test",
        "license_source_url": "https://example.invalid/l1", "attribution_text": "test",
        "rights_status": "approved_for_public",
    })
    assert m1.status_code == 201 and m1.json()["thumbnail_key"]
    a1 = m1.json()["id"]

    m2 = client.post(f"/v1/admin/catalogue/entries/{eid}/media", headers=h, json={
        "content_base64": base64.b64encode(_TINY_PNG_ALT).decode(), "content_type": "image/png",
        "asset_role": "side", "sort_order": 1, "provider": "founder_original",
        "source_page_url": "https://example.invalid/s2", "license_label": "Test",
        "license_source_url": "https://example.invalid/l2", "attribution_text": "test",
        "rights_status": "approved_for_public",
    })
    assert m2.status_code == 201
    a2 = m2.json()["id"]

    # Admin can fetch stored bytes & WebP thumbnail on draft
    orig_resp = client.get(f"/v1/admin/catalogue/media/{a1}/content?variant=original", headers=h)
    assert orig_resp.status_code == 200 and orig_resp.content == _TINY_PNG
    thumb_resp = client.get(f"/v1/admin/catalogue/media/{a1}/content?variant=thumbnail", headers=h)
    assert thumb_resp.status_code == 200 and thumb_resp.headers["content-type"] == "image/webp"

    # Draft media is BLOCKED (404) on public customer route
    assert client.get(f"/v1/catalogue/media/{a1}/content").status_code == 404

    # Promote a2 to primary
    sw = client.patch(f"/v1/admin/catalogue/entries/{eid}/media/{a2}/primary", headers=h)
    assert sw.status_code == 200
    assert sw.json()["media"][0]["id"] == a2 and sw.json()["media"][0]["asset_role"] == "primary"

    # Approve & publish -> public route serves stored bytes
    assert client.post(f"/v1/admin/catalogue/entries/{eid}/review", headers=h, json={"decision": "approved"}).status_code == 200
    assert client.post(f"/v1/admin/catalogue/entries/{eid}/publish", headers=h).status_code == 200
    pub_img = client.get(f"/v1/catalogue/media/{a2}/content?variant=original")
    assert pub_img.status_code == 200 and pub_img.content == _TINY_PNG_ALT

    # Unpublish immediately revokes public media access
    assert client.post(f"/v1/admin/catalogue/entries/{eid}/unpublish", headers=h, json={}).status_code == 200
    assert client.get(f"/v1/catalogue/media/{a2}/content").status_code == 404


def test_replay_bound_actor_assertion_and_storage_isolation(isolated_client):
    import asyncio, time
    from app.domain.ports.storage import StoragePayloadError
    from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage

    client, _ = isolated_client
    path = "/v1/admin/catalogue/entries"
    now_ts = int(time.time())
    # Valid replay-bound assertion
    msg = f"founder|{now_ts}|GET|{path}"
    sig = hmac.new(ACTOR_SECRET.encode(), msg.encode(), hashlib.sha256).hexdigest()
    assert client.get(path, headers={"X-Operator-Key": OP_KEY, "X-Admin-Actor": "founder", "X-Admin-Actor-Ts": str(now_ts), "X-Admin-Actor-Sig": sig}).status_code == 200
    # Expired timestamp rejected
    old_ts = now_ts - 600
    old_sig = hmac.new(ACTOR_SECRET.encode(), f"founder|{old_ts}|GET|{path}".encode(), hashlib.sha256).hexdigest()
    assert client.get(path, headers={"X-Operator-Key": OP_KEY, "X-Admin-Actor": "founder", "X-Admin-Actor-Ts": str(old_ts), "X-Admin-Actor-Sig": old_sig}).status_code == 403
    # Wrong method rejected
    assert client.post(path, headers={"X-Operator-Key": OP_KEY, "X-Admin-Actor": "founder", "X-Admin-Actor-Ts": str(now_ts), "X-Admin-Actor-Sig": sig}, json={}).status_code == 403

    # Intra-window replay nonce protection
    nonce = "nonce-unique-vc04v-001"
    n_msg = f"founder|{now_ts}|{nonce}|GET|{path}"
    n_sig = hmac.new(ACTOR_SECRET.encode(), n_msg.encode(), hashlib.sha256).hexdigest()
    n_headers = {"X-Operator-Key": OP_KEY, "X-Admin-Actor": "founder", "X-Admin-Actor-Ts": str(now_ts), "X-Admin-Actor-Nonce": nonce, "X-Admin-Actor-Sig": n_sig}
    assert client.get(path, headers=n_headers).status_code == 200
    assert client.get(path, headers=n_headers).status_code == 403

    # Storage namespace isolation
    store = LocalCatalogueObjectStorage()
    with pytest.raises(StoragePayloadError):
        asyncio.run(store.put_object("users/private/photo.jpg", b"secret"))
    with pytest.raises(StoragePayloadError):
        asyncio.run(store.put_object("visuals/../escape.jpg", b"bad"))


def test_r2_storage_selection_reuses_default_adapter(monkeypatch):
    from app.application import catalogue_service
    from app.infrastructure.external import storage as storage_mod
    from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage

    sentinel = object()
    called = {"count": 0}

    def _fake_adapter(_settings):
        called["count"] += 1
        return sentinel

    class _FakeR2Settings:
        media_storage_provider = "r2"
        r2_bucket_name = "fansivibe-test-bucket"

    monkeypatch.setattr(storage_mod, "get_default_storage_adapter", _fake_adapter)
    monkeypatch.setattr("app.config.settings.get_settings", lambda: _FakeR2Settings())
    vis = catalogue_service.get_default_catalogue_visual_storage()
    assert called["count"] == 1
    assert vis._storage is sentinel

    class _FakeLocalSettings:
        media_storage_provider = "fake"
        r2_bucket_name = None

    monkeypatch.setattr("app.config.settings.get_settings", lambda: _FakeLocalSettings())
    local_vis = catalogue_service.get_default_catalogue_visual_storage()
    assert isinstance(local_vis._storage, LocalCatalogueObjectStorage)


def test_saved_content_lifecycle_and_rights_takedown(isolated_client, monkeypatch, tmp_path):
    """Decision 1: saved-content lifecycle, media denial, rights suppression, republish."""
    from types import SimpleNamespace
    from uuid import uuid4

    from app.api.routers.looks import _record_to_schema, _resolve_published_catalogue
    from app.application import catalogue_service
    from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
    from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage

    client, SessionLocal = isolated_client
    h = _admin_headers("founder_lifecycle")
    local_store = ProductionVisualAssetStorage(
        LocalCatalogueObjectStorage(root=tmp_path / "lifecycle_media")
    )
    monkeypatch.setattr(
        catalogue_service, "get_default_catalogue_visual_storage", lambda: local_store
    )

    # Create & publish a Family A entry with an approved image
    created = client.post(
        "/v1/admin/catalogue/entries",
        headers=h,
        json={
            "collection_code": "LC-A1",
            "content_family": "A",
            "primary_category": "Clothing",
            "primary_subcategory": "Shirts",
            "title": "Restricted Title Check",
            "short_description": "Lifecycle policy verification shirt entry.",
            "extension_payload": {"prod_brand": "BrandLC"},
        },
    )
    assert created.status_code == 201, created.text
    entry_id = created.json()["id"]

    media = client.post(
        f"/v1/admin/catalogue/entries/{entry_id}/media",
        headers=h,
        json={
            "content_base64": base64.b64encode(_TINY_PNG).decode(),
            "content_type": "image/png",
            "asset_role": "primary",
            "sort_order": 0,
            "provider": "founder_original",
            "source_page_url": "https://example.invalid/lc",
            "license_label": "Test License",
            "license_source_url": "https://example.invalid/lic",
            "attribution_text": "lc test",
            "rights_status": "approved_for_public",
        },
    )
    assert media.status_code == 201, media.text
    asset_id = media.json()["id"]

    # Draft cannot be saved or served publicly
    with SessionLocal() as db:
        assert _resolve_published_catalogue(db, "LC-A1") is None
    assert client.get(f"/v1/catalogue/media/{asset_id}/content").status_code == 404

    # Cannot publish before approval
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/publish", headers=h).status_code == 409

    # Approve & publish
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/review", headers=h, json={"decision": "approved"}).status_code == 200
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/publish", headers=h).status_code == 200
    assert client.get(f"/v1/catalogue/media/{asset_id}/content").status_code == 200

    saved_rec = SimpleNamespace(
        id=uuid4(),
        look_id=None,
        title="Restricted Title Check",
        source_context="outfit",
        snapshot={
            "kind": "unified_catalogue",
            "look_id": "catalogue:LC-A1",
            "catalogue_id": entry_id,
            "collection_code": "LC-A1",
            "content_family": "A",
            "image_url": f"/v1/catalogue/media/{asset_id}/content",
            "thumbnail_url": f"/v1/catalogue/media/{asset_id}/content?variant=thumbnail",
            "links": ["https://example.invalid/offer"],
            "description": "Sensitive description",
        },
        source_run_id=None,
        created_at=datetime.now(timezone.utc),
    )

    # 1. Published & approved -> available
    with SessionLocal() as db:
        assert _resolve_published_catalogue(db, "LC-A1") is not None
        out = _record_to_schema(saved_rec, db=db)
        assert out.availabilityStatus == "available"
        assert out.unavailableReason is None
        assert out.snapshot["availability_status"] == "available"

    # 2. Unpublish -> unavailable, strips image/links, blocks new save & public media
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/unpublish", headers=h, json={"reason": "pause"}).status_code == 200
    assert client.get("/v1/catalogue/LC-A1").status_code == 404
    assert client.get(f"/v1/catalogue/media/{asset_id}/content").status_code == 404
    with SessionLocal() as db:
        assert _resolve_published_catalogue(db, "LC-A1") is None
        out = _record_to_schema(saved_rec, db=db)
        assert out.availabilityStatus == "unavailable"
        assert out.unavailableReason == "unpublished"
        assert "image_url" not in out.snapshot
        assert "thumbnail_url" not in out.snapshot
        assert "links" not in out.snapshot

    # 3. Archive -> unavailable ("archived")
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/archive", headers=h, json={"reason": "sunset"}).status_code == 200
    with SessionLocal() as db:
        out = _record_to_schema(saved_rec, db=db)
        assert out.availabilityStatus == "unavailable"
        assert out.unavailableReason == "archived"

    # 4. Republish restores availability once eligible
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/publish", headers=h).status_code == 200
    with SessionLocal() as db:
        assert _resolve_published_catalogue(db, "LC-A1") is not None
        out = _record_to_schema(saved_rec, db=db)
        assert out.availabilityStatus == "available"

    # 5. Rights-related takedown suppresses title, images, links, description, content
    assert client.post(
        f"/v1/admin/catalogue/entries/{entry_id}/review",
        headers=h,
        json={"decision": "rights_check_required", "notes": "rights dispute"},
    ).status_code == 200
    assert client.get("/v1/catalogue/LC-A1").status_code == 404
    assert client.get(f"/v1/catalogue/media/{asset_id}/content").status_code == 404
    with SessionLocal() as db:
        assert _resolve_published_catalogue(db, "LC-A1") is None
        out = _record_to_schema(saved_rec, db=db)
        assert out.availabilityStatus == "unavailable"
        assert out.unavailableReason == "rights_takedown"
        assert out.title == "Removed due to rights review"
        assert out.snapshot["content_suppressed"] is True
        assert "Restricted Title Check" not in str(out.model_dump())
        assert "image_url" not in out.snapshot
        assert "links" not in out.snapshot
        assert "description" not in out.snapshot
        assert out.snapshot["collection_code"] == "LC-A1"
        assert out.snapshot["look_id"] == "catalogue:LC-A1"

    # Cannot republish while rights_check_required
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/publish", headers=h).status_code == 409

    # 6. Asset-level provenance rights block on an otherwise approved/published entry
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/review", headers=h, json={"decision": "approved"}).status_code == 200
    assert client.post(f"/v1/admin/catalogue/entries/{entry_id}/publish", headers=h).status_code == 200
    with SessionLocal() as db:
        prov = db.query(VisualProvenance).first()
        assert prov is not None
        prov.rights_status = "rights_check_required"
        db.commit()
    assert client.get("/v1/catalogue/LC-A1").status_code == 404
    assert client.get("/v1/catalogue/LC-A1").status_code == 404
    list_items = client.get("/v1/catalogue").json()["items"]
    assert all(i["collection_code"] != "LC-A1" for i in list_items)
    assert client.get(f"/v1/catalogue/media/{asset_id}/content").status_code == 404
    with SessionLocal() as db:
        assert _resolve_published_catalogue(db, "LC-A1") is None
        out = _record_to_schema(saved_rec, db=db)
        assert out.availabilityStatus == "unavailable"
        assert out.unavailableReason == "rights_takedown"
        assert out.snapshot["content_suppressed"] is True

    # 7. Missing/deleted catalogue row -> unavailable ("not_found")
    missing_rec = SimpleNamespace(
        **{
            **saved_rec.__dict__,
            "snapshot": {
                "kind": "unified_catalogue",
                "look_id": "catalogue:LC-GONE",
                "catalogue_id": str(uuid4()),
                "collection_code": "LC-GONE",
                "image_url": "https://example.invalid/old.png",
            },
        }
    )
    with SessionLocal() as db:
        out = _record_to_schema(missing_rec, db=db)
        assert out.availabilityStatus == "unavailable"
        assert out.unavailableReason == "not_found"
        assert "image_url" not in out.snapshot
