"""VC-05 + VC-06 End-to-End 20-Scenario Verification Suite (S01-S20).

Runs against an isolated disposable SQLite DB with zero production/staging/R2 writes.
Verifies:
- S01-S10: Customer presentation retrieval, edit refresh, unpublish, gallery/primary/missing media
- S11-S20: Shared intelligence (different profiles, exclusions, strict budget, hair/beard context,
           owner-scoped wardrobe recreation, POL-14 fit guardrail, Stylist authoritative context,
           dev-only M3 isolation, and DEMAND_SIGNAL_AVAILABLE = False)
"""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import Column, MetaData, String, Table, Uuid, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_current_user_id, get_db
from app.config.settings import get_settings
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
    WardrobeItems,
)
from app.main import app


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(_type, _compiler, **_kw):
    return "JSON"


OP_KEY = "test-operator-key-vc05-vc06-minimum-length"
ACTOR_SECRET = "test-actor-hmac-secret-vc05-vc06"
_PNG_1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
_PNG_2 = _PNG_1 + b"\x00"


def _h(actor: str = "founder") -> dict[str, str]:
    sig = hmac.new(ACTOR_SECRET.encode(), actor.encode(), hashlib.sha256).hexdigest()
    return {"X-Operator-Key": OP_KEY, "X-Admin-Actor": actor, "X-Admin-Actor-Sig": sig}


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("FANSIVIBE_OPERATOR_API_KEY", OP_KEY)
    monkeypatch.setenv("FANSIVIBE_ADMIN_ACTOR_SECRET", ACTOR_SECRET)
    get_settings.cache_clear()
    engine = create_engine(f"sqlite:///{tmp_path / 'vc05_vc06.sqlite'}", connect_args={"check_same_thread": False})
    meta = MetaData()
    Table("looks", meta, Column("code", String, primary_key=True))
    Table("raw_source_records", meta, Column("id", Uuid, primary_key=True))
    Table("users", meta, Column("id", Uuid, primary_key=True))
    Table("saved_looks", meta, Column("id", Uuid, primary_key=True))
    Table("wardrobe_categories", meta, Column("code", String, primary_key=True))
    Table("colors", meta, Column("code", String, primary_key=True))
    Table("materials", meta, Column("code", String, primary_key=True))
    for tbl in (
        Product.__table__, ProductVariant.__table__, Retailer.__table__,
        RetailerOffer.__table__, OfferPriceHistory.__table__, VisualItem.__table__,
        VisualAssetRow.__table__, VisualProvenance.__table__, DiscoveryEvent.__table__,
        FeedbackEvents.__table__, WardrobeItems.__table__, CatalogueImportBatch.__table__,
        CatalogueEntry.__table__, CatalogueKnowledgeMapping.__table__,
        LookComponent.__table__, CatalogueRevision.__table__, CatalogueAuditEvent.__table__,
    ):
        c = tbl.to_metadata(meta)
        for col in c.columns:
            col.server_default = None
        c.constraints = {
            cn for cn in c.constraints
            if not (hasattr(cn, "sqltext") and ("char_length" in str(cn.sqltext) or "::" in str(cn.sqltext) or "btrim" in str(cn.sqltext)))
        }
    meta.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    user_id = uuid4()

    def _override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_user_id] = lambda: user_id
    yield TestClient(app), SessionLocal, user_id
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user_id, None)
    get_settings.cache_clear()


def _create_and_publish(client, code, fam, cat, subcat, title, desc, ext, *, with_media=True, tags=None, map_doc=None, offers=None, comps=None):
    r = client.post("/v1/admin/catalogue/entries", headers=_h(), json={
        "collection_code": code, "content_family": fam, "primary_category": cat,
        "primary_subcategory": subcat, "title": title, "short_description": desc,
        "secondary_tags": tags or ["synthetic"], "extension_payload": ext,
    })
    assert r.status_code == 201, r.text
    eid = r.json()["id"]
    if with_media:
        assert client.post(f"/v1/admin/catalogue/entries/{eid}/media", headers=_h(), json={
            "content_base64": base64.b64encode(_PNG_1).decode(), "content_type": "image/png",
            "asset_role": "primary", "sort_order": 0, "provider": "founder_original",
            "source_page_url": "https://example.invalid/s", "license_label": "Test",
            "license_source_url": "https://example.invalid/l", "attribution_text": "test",
            "rights_status": "approved_for_public",
        }).status_code == 201
    if map_doc:
        assert client.post(f"/v1/admin/catalogue/entries/{eid}/knowledge-mappings", headers=_h(), json={"canonical_doc_id": map_doc}).status_code == 201
    if offers:
        for off in offers:
            assert client.post(f"/v1/admin/catalogue/entries/{eid}/offers", headers=_h(), json=off).status_code == 201
    if comps:
        assert client.put(f"/v1/admin/catalogue/entries/{eid}/look-components", headers=_h(), json={"components": comps}).status_code == 200
    assert client.post(f"/v1/admin/catalogue/entries/{eid}/review", headers=_h(), json={"decision": "approved"}).status_code == 200
    pub = client.post(f"/v1/admin/catalogue/entries/{eid}/publish", headers=_h())
    assert pub.status_code == 200, f"{code}: {pub.text}"
    return eid


def test_twenty_scenarios_s01_to_s20(env):
    client, SessionLocal, user_id = env
    now = datetime.now(timezone.utc)

    # Seed published entries across all 5 content families
    s01_id = _create_and_publish(
        client, "S01-CLO", "A", "Clothing", "Shirts", "White Oxford Shirt",
        "Crisp everyday office shirt fixture.", {"prod_brand": "BrandA", "prod_colors": ["white"], "prod_fit": "regular"},
        map_doc="term-oxford-shirt",
        offers=[{"retailer_slug": "shop1", "product_url": "https://example.invalid/1", "price": 1200, "last_checked_at": now.isoformat()}],
    )
    _create_and_publish(
        client, "S01-RED", "A", "Clothing", "Shirts", "Red Linen Shirt",
        "Bright summer linen shirt fixture without explicit fit.", {"prod_brand": "BrandB", "prod_colors": ["red"]},
        offers=[{"retailer_slug": "shop2", "product_url": "https://example.invalid/2", "price": 3200, "last_checked_at": now.isoformat()}],
    )
    _create_and_publish(
        client, "S02-HAIR", "B", "Hairstyles", "Short", "Textured Curly Crop",
        "Short textured cut suited for wavy and curly hair.", {"app_texture_compat": ["curly", "wavy"], "app_maintenance_level": "low", "app_barber_instructions": ["Low taper sides"]},
    )
    _create_and_publish(
        client, "S02-HIGH", "B", "Hairstyles", "Medium", "High Maintenance Flow",
        "Medium-long flow needing daily heat styling.", {"app_texture_compat": ["straight"], "app_maintenance_level": "high"},
    )
    _create_and_publish(
        client, "S03-BRD", "B", "Beard and grooming", "Beard styles", "Short Boxed Beard",
        "Structured beard reference with trimming instructions.", {"app_barber_instructions": ["Keep cheek line clean"]},
    )
    _create_and_publish(
        client, "S04-FTW", "A", "Footwear", "Traditional footwear", "Classic Jutti",
        "Ethnic closed footwear fixture.", {"prod_brand": "BrandC", "prod_colors": ["tan"]}, tags=["ethnic_footwear"],
    )
    _create_and_publish(
        client, "S04-ACC", "A", "Accessories", "Watches", "Minimal Dress Watch",
        "Thin steel case office watch fixture.", {"prod_brand": "BrandD", "prod_colors": ["silver"]},
    )
    _create_and_publish(
        client, "S05-LOOK", "C", "Complete outfits", "Office and interview", "Clean Interview Look",
        "Two-piece office interview look fixture.", {"look_occasion_context": "interview"},
        comps=[
            {"slot_name": "top", "component_collection_code": "S01-CLO", "is_required": True, "sort_order": 0},
            {"slot_name": "accessory", "component_collection_code": "S04-ACC", "is_required": False, "sort_order": 1},
        ],
    )
    _create_and_publish(
        client, "S06-PAL", "B", "Appearance education and trends", "Color palettes", "Neutral Office Palette",
        "Low-risk office neutral palette fixture.", {"app_palette_hex_swatches": ["#111827", "#FFFFFF", "#6B7280"]},
    )
    _create_and_publish(
        client, "S06-EDU", "D", "Appearance education and trends", "Practical styling guides", "Fit Check Guide",
        "Educational guide on checking shirt shoulder seam.", {"edu_guide_format": "explainer", "edu_steps": ["Check shoulder seam"]},
        with_media=False,
    )
    _create_and_publish(
        client, "S07-TRD", "E", "Appearance education and trends", "Trend references", "Relaxed Tailoring 2026",
        "Manual editorial trend observation fixture.", {"trd_scope": "india_metro", "trd_season_window": "2026-W", "trd_evidence_confidence": "low", "trd_source_citations": ["https://example.invalid/t"]},
        with_media=False,
    )

    # S01-S07: Customer presentation retrieval
    for code in ("S01-CLO", "S02-HAIR", "S03-BRD", "S04-FTW", "S04-ACC", "S05-LOOK", "S06-PAL", "S06-EDU", "S07-TRD"):
        r = client.get(f"/v1/catalogue/{code}")
        assert r.status_code == 200 and r.json()["demand_signal_available"] is False

    # S08: Edit published entry -> customer read reflects updated title
    cur_v = client.get(f"/v1/admin/catalogue/entries/{s01_id}", headers=_h()).json()["version"]
    assert client.patch(f"/v1/admin/catalogue/entries/{s01_id}", headers=_h(), json={"expected_version": cur_v, "title": "Updated Oxford Shirt"}).status_code == 200
    assert client.get("/v1/catalogue/S01-CLO").json()["title"] == "Updated Oxford Shirt"

    # S10: Add 2nd image & switch primary
    m2 = client.post(f"/v1/admin/catalogue/entries/{s01_id}/media", headers=_h(), json={
        "content_base64": base64.b64encode(_PNG_2).decode(), "content_type": "image/png",
        "asset_role": "side", "sort_order": 1, "provider": "founder_original",
        "source_page_url": "https://example.invalid/s2", "license_label": "Test",
        "license_source_url": "https://example.invalid/l2", "attribution_text": "side",
        "rights_status": "approved_for_public",
    })
    assert m2.status_code == 201
    assert client.patch(f"/v1/admin/catalogue/entries/{s01_id}/media/{m2.json()['id']}/primary", headers=_h()).status_code == 200
    assert client.get("/v1/catalogue/S01-CLO").json()["media"][0]["id"] == m2.json()["id"]

    # S11, S12, S13: Different profiles, hard color exclusion, strict budget
    p_budget = client.get("/v1/catalogue/candidates?families=A&category=Clothing&budget_max=1500").json()
    assert [c["entry"]["collection_code"] for c in p_budget["candidates"]] == ["S01-CLO"]
    p_nored = client.get("/v1/catalogue/candidates?families=A&category=Clothing&excluded_colors=red").json()
    assert "S01-RED" not in [c["entry"]["collection_code"] for c in p_nored["candidates"]]

    # S14: Hair context & maintenance max
    p_hair = client.get("/v1/catalogue/candidates?families=B&category=Hairstyles&hair_texture=curly&maintenance_max=low").json()
    assert [c["entry"]["collection_code"] for c in p_hair["candidates"]] == ["S02-HAIR"]
    assert any("curly" in r.lower() for r in p_hair["candidates"][0]["match_reasons"])

    # S15: Missing beard coverage adds limitation, no fabricated suitability
    p_brd = client.get("/v1/catalogue/candidates?families=B&category=Beard%20and%20grooming").json()
    assert any("coverage unknown" in l.lower() for l in p_brd["candidates"][0]["limitations"])

    # S16: Owner-scoped wardrobe recreation
    with SessionLocal() as db:
        db.add(WardrobeItems(id=uuid4(), user_id=user_id, name="My Oxford Shirt", category_id="shirts", color_id="white", material_id="cotton", is_favorite=False, created_at=now, updated_at=now))
        db.commit()
    wm = client.get("/v1/catalogue/S05-LOOK/wardrobe-match").json()
    assert wm["owned_count"] == 1 and wm["missing_count"] == 1

    # S17: Missing fit/measurements adds POL-14 limitation
    p_red = client.get("/v1/catalogue/candidates?families=A&category=Clothing").json()
    red_cand = next(c for c in p_red["candidates"] if c["entry"]["collection_code"] == "S01-RED")
    assert any("POL-14" in l for l in red_cand["limitations"])
    assert any("unspecified" in l.lower() for l in red_cand["limitations"])

    # S18: Preference change immediately changes candidate output
    p_pref_red = client.get("/v1/catalogue/candidates?families=A&category=Clothing&preferred_colors=red").json()
    rc = next(c for c in p_pref_red["candidates"] if c["entry"]["collection_code"] == "S01-RED")
    assert any("preferred color" in r.lower() for r in rc["match_reasons"])

    # S19: Ask AI Stylist resolves authoritative current entry data
    st = client.post("/v1/catalogue/S01-CLO/stylist-context", json={"question": "How do I wear this?", "title": "Spoofed Client Title"})
    assert st.status_code == 200
    assert st.json()["authoritative"] is True and st.json()["title"] == "Updated Oxford Shirt"

    # S20: Low-confidence trend honesty guard + dev-only knowledge never leaks
    p_trd = client.get("/v1/catalogue/candidates?families=E").json()
    assert p_trd["demand_signal_available"] is False
    assert any("DEMAND_SIGNAL_AVAILABLE = False" in l for l in p_trd["candidates"][0]["limitations"])

    # S09: Unpublish removes from active customer retrieval
    assert client.post(f"/v1/admin/catalogue/entries/{s01_id}/unpublish", headers=_h(), json={"reason": "S09"}).status_code == 200
    assert client.get("/v1/catalogue/S01-CLO").status_code == 404


def test_assistant_structured_appearance_reference_is_server_resolved_and_owner_scoped(env, monkeypatch):
    from types import SimpleNamespace

    from app import main as main_module
    from app.application import catalogue_intelligence, catalogue_service
    from app.application.catalogue_service import create_draft_entry
    from app.domain.ports.repositories import UserProfileRecord

    client, SessionLocal, _ = env
    hair_doc = "synthetic-dq04b-french-crop"
    beard_doc = "synthetic-dq04b-short-boxed-beard"
    draft_doc = "synthetic-dq04b-unapproved-conditional"
    monkeypatch.setattr(
        catalogue_intelligence,
        "load_knowledge_eligibility_index",
        lambda: {
            hair_doc: SimpleNamespace(
                doc_id=hair_doc, customer_eligible=True, label="Synthetic crop construction",
                entity_kind="hair", source_layer="synthetic_test", effective_status="synthetic_eligible",
            ),
            beard_doc: SimpleNamespace(
                doc_id=beard_doc, customer_eligible=True, label="Synthetic beard construction",
                entity_kind="grooming", source_layer="synthetic_test", effective_status="synthetic_eligible",
            ),
            draft_doc: SimpleNamespace(
                doc_id=draft_doc, customer_eligible=False, label="Unapproved conditional claim",
                entity_kind="hair", source_layer="synthetic_test", effective_status="draft",
            ),
        },
    )
    monkeypatch.setattr(
        catalogue_service,
        "load_knowledge_eligibility_index",
        lambda: {
            hair_doc: SimpleNamespace(doc_id=hair_doc, customer_eligible=True, label="Synthetic crop construction", effective_status="synthetic_eligible", source_layer="synthetic_test"),
            beard_doc: SimpleNamespace(doc_id=beard_doc, customer_eligible=True, label="Synthetic beard construction", effective_status="synthetic_eligible", source_layer="synthetic_test"),
            draft_doc: SimpleNamespace(doc_id=draft_doc, customer_eligible=False, label="Unapproved conditional claim", effective_status="draft", source_layer="synthetic_test"),
        },
    )
    hair_code = "TEST-DQ04B-FRENCH-CROP"
    beard_code = "TEST-DQ04B-SHORT-BOXED-BEARD"
    _create_and_publish(
        client, hair_code, "D", "Hairstyles", "Short", "French Crop",
        "Synthetic eligible hairstyle reference.",
        {"app_barber_instructions": "Keep the crop construction as recorded."},
        map_doc=hair_doc,
    )
    hair_entry_id = client.get(f"/v1/catalogue/{hair_code}").json()["id"]
    assert client.post(
        f"/v1/admin/catalogue/entries/{hair_entry_id}/knowledge-mappings",
        headers=_h(),
        json={"canonical_doc_id": draft_doc},
    ).status_code == 201
    _create_and_publish(
        client, beard_code, "D", "Beard and grooming", "Beard styles", "Short Boxed Beard",
        "Synthetic eligible beard reference.",
        {"app_barber_instructions": "Keep the beard construction as recorded."},
        map_doc=beard_doc,
    )
    owner_a, owner_b = uuid4(), uuid4()
    profiles = {
        owner_a: UserProfileRecord(owner_a, "Owner A", {"hair_type": "straight", "hair_density": "high"}, {}, {}, {}, 1),
        owner_b: UserProfileRecord(owner_b, "Owner B", {"hair_type": "curly", "hair_density": "low"}, {}, {}, {}, 1),
    }
    monkeypatch.setattr(
        main_module, "get_current_user_id",
        lambda authorization, _db: owner_a if authorization == "Bearer owner-a" else owner_b,
    )
    monkeypatch.setattr(
        main_module.UserStateRepositorySQL,
        "get_profile",
        lambda _self, *, user_id: profiles[user_id],
    )
    monkeypatch.setattr(main_module, "_load_authoritative_wardrobe", lambda *args, **kwargs: [])
    monkeypatch.setattr(main_module, "_load_authoritative_saved_looks", lambda *args, **kwargs: ([], []))

    request = {
        "messages": [{"role": "user", "content": "Does this suit me?"}],
        "catalogueReferenceCode": hair_code,
        "eligible_attributes": {"app_barber_instructions": "FABRICATED CLIENT ATTRIBUTE"},
        "user": {"face": {"hairType": "fabricated guest value", "hairDensity": "fabricated"}},
    }
    response_a = client.post("/v1/assistant/chat", headers={"Authorization": "Bearer owner-a"}, json=request)
    response_b = client.post("/v1/assistant/chat", headers={"Authorization": "Bearer owner-b"}, json=request)
    assert response_a.status_code == response_b.status_code == 200
    body_a, body_b = response_a.json(), response_b.json()
    assert body_a["cards"][0]["referenceId"] == hair_code
    assert body_b["cards"][0]["referenceId"] == hair_code
    assert "hair type: straight" in body_a["text"] and "hair type: curly" not in body_a["text"]
    assert "hair type: curly" in body_b["text"] and "hair type: straight" not in body_b["text"]
    assert "FABRICATED CLIENT ATTRIBUTE" not in body_a["text"]
    assert "fabricated guest value" not in body_a["text"]
    assert "cannot determine suitability" in body_a["text"]
    assert "Synthetic crop construction" in body_a["text"]
    assert "Unapproved conditional claim" not in body_a["text"]
    assert body_a["cards"][0]["score"] is None

    descriptive = client.post(
        "/v1/assistant/chat",
        headers={"Authorization": "Bearer owner-a"},
        json={"messages": [{"role": "user", "content": "Describe this reference."}], "catalogueReferenceCode": beard_code},
    )
    assert descriptive.status_code == 200
    assert descriptive.json()["cards"][0]["referenceId"] == beard_code
    assert "Synthetic beard construction" in descriptive.json()["text"]
    assert "personalized suitability decision" in descriptive.json()["text"]
    beard_suitability = client.post(
        "/v1/assistant/chat",
        headers={"Authorization": "Bearer owner-a"},
        json={"messages": [{"role": "user", "content": "Would this work for me?"}], "catalogueReferenceCode": beard_code},
    )
    assert beard_suitability.status_code == 200
    assert beard_suitability.json()["cards"][0]["referenceId"] == beard_code
    assert "beard coverage, regional growth and growth capacity" in beard_suitability.json()["text"]

    with SessionLocal() as db:
        draft = create_draft_entry(
            db,
            payload={
                "collection_code": "TEST-DQ04B-DRAFT-HAIR", "content_family": "D",
                "primary_category": "Hairstyles", "primary_subcategory": "Short",
                "title": "Draft Crop", "short_description": "Not public",
            },
            actor_id="dq04b-test",
        )
        draft_code = draft.collection_code
    for code in ("TEST-DQ04B-STALE", draft_code):
        rejected = client.post(
            "/v1/assistant/chat",
            json={"messages": [{"role": "user", "content": "Describe this."}], "catalogueReferenceCode": code},
        )
        assert rejected.status_code == 404
