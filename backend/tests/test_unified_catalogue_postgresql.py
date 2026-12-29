"""VC-03 Real PostgreSQL 16 Catalogue Integration Tests.

Requirements:
- Requires `FANSIVIBE_TEST_DATABASE_URL` pointing to an isolated Alembic-migrated
  PostgreSQL test database (e.g. `fansivibe_vc03_test` at head `0053`).
- Never falls back to SQLite and never calls `Base.metadata.create_all()`.
- Uses isolated `LocalCatalogueObjectStorage(tmp_path)` for image-upload tests
  (zero additional R2 writes).
- Reuses existing authorized R2 objects ONLY read-only in the dedicated R2 route
  authorization test when `MEDIA_STORAGE_PROVIDER=r2` is active.
"""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_user_id, get_db
from app.application import catalogue_service
from app.config.settings import get_settings
from app.infrastructure.db.models import (
    CatalogueAuditEvent,
    CatalogueEntry,
    CatalogueKnowledgeMapping,
    CatalogueRevision,
    SavedLooks,
    Users,
    UserState,
    VisualAssetRow,
    VisualItem,
    VisualProvenance,
)
from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage
from app.main import app
from tests.conftest import make_session

pytestmark = pytest.mark.usefixtures("db")

OP_KEY = "test-operator-key-vc03-postgresql-minimum-len"
ACTOR_SECRET = "test-actor-hmac-secret-vc03-postgresql"
_PNG_1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
_PNG_2 = _PNG_1 + b"\x00"


def _h(actor: str = "founder_pg") -> dict[str, str]:
    sig = hmac.new(ACTOR_SECRET.encode(), actor.encode(), hashlib.sha256).hexdigest()
    return {
        "X-Operator-Key": OP_KEY,
        "X-Admin-Actor": actor,
        "X-Admin-Actor-Sig": sig,
    }


def _create_user(Session, label: str):
    with Session() as session:
        user = Users(
            auth_provider="local",
            auth_subject=f"{label}-{uuid4().hex[:8]}",
            display_name=label,
        )
        session.add(user)
        session.flush()
        session.add(UserState(user_id=user.id))
        session.commit()
        return user.id


@pytest.fixture()
def pg_env(monkeypatch, tmp_path):
    url = os.environ.get("FANSIVIBE_TEST_DATABASE_URL", "")
    assert url, "FANSIVIBE_TEST_DATABASE_URL must be set for PostgreSQL tests"
    monkeypatch.setenv("FANSIVIBE_OPERATOR_API_KEY", OP_KEY)
    monkeypatch.setenv("FANSIVIBE_ADMIN_ACTOR_SECRET", ACTOR_SECRET)
    get_settings.cache_clear()

    local_store = ProductionVisualAssetStorage(
        LocalCatalogueObjectStorage(root=tmp_path / "catalogue_media")
    )
    monkeypatch.setattr(
        catalogue_service, "get_default_catalogue_visual_storage", lambda: local_store
    )

    Session = make_session(url)
    with Session() as session:
        dialect = session.bind.dialect.name
        assert dialect == "postgresql", f"Expected postgresql, got {dialect}"
        version = session.execute(text("SHOW server_version")).scalar_one()
        dbname = session.execute(text("SELECT current_database()")).scalar_one()
        assert dbname != "postgres" and "test" in dbname.lower(), (
            f"Refusing non-test database: {dbname}"
        )
        assert version.startswith("16"), f"Expected PG 16, got {version}"

    def _override_db():
        with Session() as s:
            yield s

    app.dependency_overrides[get_db] = _override_db
    client = TestClient(app)
    yield client, Session
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user_id, None)
    get_settings.cache_clear()


def test_pg_all_five_families_constraints_lifecycle_and_concurrency(pg_env):
    client, Session = pg_env
    h = _h("founder_pg")
    now = datetime.now(timezone.utc)

    fixtures = [
        ("PG-A1", "A", "Clothing", "Shirts", "PG Oxford Shirt", "PostgreSQL Family A shirt fixture.", {"prod_brand": "BrandA", "prod_colors": ["white"], "prod_fit": "regular"}),
        ("PG-B1", "B", "Hairstyles", "Short", "PG Textured Crop", "PostgreSQL Family B hairstyle fixture.", {"app_length_band": "short", "app_barber_instructions": ["Low taper"]}),
        ("PG-B2", "B", "Beard and grooming", "Beard styles", "PG Short Stubble", "PostgreSQL Family B beard fixture.", {"app_length_band": "stubble"}),
        ("PG-C1", "C", "Complete outfits", "Office and interview", "PG Interview Look", "PostgreSQL Family C composite look fixture.", {"look_occasion_context": "interview"}),
        ("PG-D1", "D", "Appearance education and trends", "Practical styling guides", "PG Fit Guide", "PostgreSQL Family D educational guide fixture.", {"edu_guide_format": "explainer"}),
        ("PG-E1", "E", "Appearance education and trends", "Trend references", "PG Relaxed Tailoring", "PostgreSQL Family E trend observation fixture.", {"trd_scope": "india_metro", "trd_season_window": "2026-W", "trd_source_citations": ["https://example.invalid/t"]}),
    ]

    ids: dict[str, str] = {}
    for code, fam, cat, subcat, title, desc, ext in fixtures:
        r = client.post("/v1/admin/catalogue/entries", headers=h, json={
            "collection_code": code, "content_family": fam, "primary_category": cat,
            "primary_subcategory": subcat, "title": title, "short_description": desc,
            "secondary_tags": ["pg_test"], "extension_payload": ext,
        })
        assert r.status_code == 201, r.text
        ids[code] = r.json()["id"]

        if fam in ("A", "B", "C"):
            m = client.post(f"/v1/admin/catalogue/entries/{ids[code]}/media", headers=h, json={
                "content_base64": base64.b64encode(_PNG_1).decode(), "content_type": "image/png",
                "asset_role": "primary", "sort_order": 0, "provider": "founder_original",
                "source_page_url": "https://example.invalid/s", "license_label": "Test Only",
                "license_source_url": "https://example.invalid/l", "attribution_text": "pg test",
                "rights_status": "approved_for_public",
            })
            assert m.status_code == 201, m.text

    # Duplicate collection_code rejected (409)
    dup_code = client.post("/v1/admin/catalogue/entries", headers=h, json={
        "collection_code": "PG-A1", "content_family": "A", "primary_category": "Clothing",
        "primary_subcategory": "Shirts", "title": "Dup", "short_description": "Duplicate code check.",
        "extension_payload": {"prod_brand": "BrandA"},
    })
    assert dup_code.status_code == 409

    # Multi-image + primary switch on PG-A1 + SHA-256 dup reject
    a1 = ids["PG-A1"]
    m2 = client.post(f"/v1/admin/catalogue/entries/{a1}/media", headers=h, json={
        "content_base64": base64.b64encode(_PNG_2).decode(), "content_type": "image/png",
        "asset_role": "side", "sort_order": 1, "provider": "founder_original",
        "source_page_url": "https://example.invalid/s2", "license_label": "Test Only",
        "license_source_url": "https://example.invalid/l2", "attribution_text": "pg test side",
        "rights_status": "approved_for_public",
    })
    assert m2.status_code == 201
    assert client.patch(f"/v1/admin/catalogue/entries/{a1}/media/{m2.json()['id']}/primary", headers=h).status_code == 200

    # Variants, fresh + stale offers, knowledge mapping (idempotent dup)
    assert client.post(f"/v1/admin/catalogue/entries/{a1}/variants", headers=h, json={"sku": "PG-OX-M", "size": "M", "color": "White"}).status_code == 201
    assert client.post(f"/v1/admin/catalogue/entries/{a1}/offers", headers=h, json={"retailer_slug": "pg-fresh", "product_url": "https://example.invalid/f", "price": 1299, "currency": "INR", "last_checked_at": now.isoformat()}).status_code == 201
    assert client.post(f"/v1/admin/catalogue/entries/{a1}/offers", headers=h, json={"retailer_slug": "pg-stale", "product_url": "https://example.invalid/st", "price": 999, "currency": "INR", "last_checked_at": (now - timedelta(days=20)).isoformat()}).status_code == 201
    assert client.post(f"/v1/admin/catalogue/entries/{a1}/knowledge-mappings", headers=h, json={"canonical_doc_id": "term-oxford-shirt"}).status_code == 201
    assert client.post(f"/v1/admin/catalogue/entries/{a1}/knowledge-mappings", headers=h, json={"canonical_doc_id": "term-oxford-shirt"}).status_code == 201

    # Family C components (required + optional, ordered)
    assert client.put(f"/v1/admin/catalogue/entries/{ids['PG-C1']}/look-components", headers=h, json={
        "components": [
            {"slot_name": "top", "component_collection_code": "PG-A1", "is_required": True, "sort_order": 0},
            {"slot_name": "hair", "component_collection_code": "PG-B1", "is_required": False, "sort_order": 1},
        ]
    }).status_code == 200

    # Review, publish, draft-exclusion, stale-offer exclusion, honest trend
    for code, eid in ids.items():
        assert client.post(f"/v1/admin/catalogue/entries/{eid}/publish", headers=h).status_code == 409
        assert client.post(f"/v1/admin/catalogue/entries/{eid}/review", headers=h, json={"decision": "approved"}).status_code == 200
        assert client.post(f"/v1/admin/catalogue/entries/{eid}/publish", headers=h).status_code == 200
        pub_resp = client.get(f"/v1/catalogue/{code}")
        assert pub_resp.status_code == 200
        assert pub_resp.json()["demand_signal_available"] is False

    a1_pub = client.get("/v1/catalogue/PG-A1").json()
    assert len(a1_pub["media"]) == 2
    assert a1_pub["media"][0]["id"] == m2.json()["id"]
    assert len(a1_pub["offers"]) == 1 and a1_pub["offers"][0]["retailer_slug"] == "pg-fresh"

    # Optimistic concurrency conflict (409)
    assert client.patch(f"/v1/admin/catalogue/entries/{a1}", headers=h, json={"expected_version": 1, "title": "Stale"}).status_code == 409

    # Persistence across independent DB session + uniqueness constraint check
    with Session() as s:
        assert s.execute(select(CatalogueEntry)).scalars().all()
        assert len(s.execute(select(CatalogueKnowledgeMapping)).scalars().all()) == 1
        assert len(s.execute(select(CatalogueRevision)).scalars().all()) >= 12
        assert len(s.execute(select(CatalogueAuditEvent)).scalars().all()) >= 12
        # Raw DB rollback test on duplicate collection_code
        s.add(CatalogueEntry(
            id=uuid4(), collection_code="PG-A1", content_family="A",
            primary_category="Clothing", primary_subcategory="Shirts",
            title="Bad", short_description="Should fail unique constraint.",
            created_by="t", updated_by="t",
        ))
        with pytest.raises(IntegrityError):
            s.commit()
        s.rollback()

    # Unpublish + archive hide from customer API
    assert client.post(f"/v1/admin/catalogue/entries/{a1}/unpublish", headers=h, json={"reason": "test"}).status_code == 200
    assert client.get("/v1/catalogue/PG-A1").status_code == 404
    assert client.post(f"/v1/admin/catalogue/entries/{ids['PG-D1']}/archive", headers=h, json={"reason": "test"}).status_code == 200
    assert client.get("/v1/catalogue/PG-D1").status_code == 404


def test_pg_unified_catalogue_save_compatibility_and_isolation(pg_env):
    client, Session = pg_env
    h = _h("founder_pg_save")
    user_a = _create_user(Session, "vc03-user-a")
    user_b = _create_user(Session, "vc03-user-b")

    # Create a draft (unpublished) and a published catalogue entry
    draft_r = client.post("/v1/admin/catalogue/entries", headers=h, json={
        "collection_code": "PG-SAVE-DRAFT", "content_family": "D",
        "primary_category": "Appearance education and trends",
        "primary_subcategory": "Practical styling guides",
        "title": "Draft Guide", "short_description": "Unpublished draft guide fixture.",
        "extension_payload": {"edu_guide_format": "explainer"},
    })
    assert draft_r.status_code == 201, draft_r.text

    pub_r = client.post("/v1/admin/catalogue/entries", headers=h, json={
        "collection_code": "PG-SAVE-PUB", "content_family": "D",
        "primary_category": "Appearance education and trends",
        "primary_subcategory": "Practical styling guides",
        "title": "Authoritative Guide Title", "short_description": "Published guide for save test.",
        "extension_payload": {"edu_guide_format": "explainer"},
    })
    assert pub_r.status_code == 201, pub_r.text
    pub_id = pub_r.json()["id"]
    assert client.post(f"/v1/admin/catalogue/entries/{pub_id}/review", headers=h, json={"decision": "approved"}).status_code == 200
    assert client.post(f"/v1/admin/catalogue/entries/{pub_id}/publish", headers=h).status_code == 200

    # Unauthenticated save rejected (401)
    app.dependency_overrides.pop(get_current_user_id, None)
    unauth = client.post("/v1/looks/saved", json={
        "lookId": "catalogue:PG-SAVE-PUB", "title": "x", "sourceContext": "outfit", "snapshot": {},
    }, headers={"Idempotency-Key": "pg-cat-unauth"})
    assert unauth.status_code == 401

    app.dependency_overrides[get_current_user_id] = lambda: user_a

    # Nonexistent & unpublished draft rejected (404)
    assert client.post("/v1/looks/saved", json={
        "lookId": "catalogue:DOES-NOT-EXIST", "title": "x", "sourceContext": "outfit", "snapshot": {},
    }, headers={"Idempotency-Key": "pg-cat-missing"}).status_code == 404
    assert client.post("/v1/looks/saved", json={
        "lookId": "catalogue:PG-SAVE-DRAFT", "title": "x", "sourceContext": "outfit", "snapshot": {},
    }, headers={"Idempotency-Key": "pg-cat-draft"}).status_code == 404

    # Published entry saves with authoritative backend title (ignores spoofed client title)
    payload = {
        "lookId": "catalogue:PG-SAVE-PUB",
        "title": "Spoofed Client Title",
        "sourceContext": "outfit",
        "snapshot": {"kind": "unified_catalogue"},
    }
    r1 = client.post("/v1/looks/saved", json=payload, headers={"Idempotency-Key": "pg-cat-save-1"})
    assert r1.status_code in (200, 201), r1.text
    saved_id = r1.json()["id"]
    assert r1.json()["lookId"] is None
    assert r1.json()["snapshot"]["look_id"] == "catalogue:PG-SAVE-PUB"
    assert r1.json()["snapshot"]["collection_code"] == "PG-SAVE-PUB"
    assert r1.json()["title"] == "Authoritative Guide Title"

    # Reload returns persisted entry
    reloaded = client.get(f"/v1/looks/saved/{saved_id}")
    assert reloaded.status_code == 200
    assert reloaded.json()["snapshot"]["look_id"] == "catalogue:PG-SAVE-PUB"

    # Idempotent replay returns same saved row
    r2 = client.post("/v1/looks/saved", json=payload, headers={"Idempotency-Key": "pg-cat-save-1"})
    assert r2.status_code in (200, 201)
    assert r2.json()["id"] == saved_id

    # Owner isolation: user_b cannot view or delete user_a's save
    app.dependency_overrides[get_current_user_id] = lambda: user_b
    assert client.get(f"/v1/looks/saved/{saved_id}").status_code == 404
    assert client.delete(f"/v1/looks/saved/{saved_id}").status_code == 404

    # Independent save by user_b creates a distinct record with same canonical identity
    rb = client.post("/v1/looks/saved", json=payload, headers={"Idempotency-Key": "pg-cat-save-b1"})
    assert rb.status_code in (200, 201), rb.text
    assert rb.json()["id"] != saved_id
    assert rb.json()["snapshot"]["look_id"] == "catalogue:PG-SAVE-PUB"

    # Revision on published entry preserves previously saved snapshot identity
    cur_v = client.get(f"/v1/admin/catalogue/entries/{pub_id}", headers=h).json()["version"]
    assert client.patch(f"/v1/admin/catalogue/entries/{pub_id}", headers=h, json={"expected_version": cur_v, "title": "Revised Guide Title"}).status_code == 200
    app.dependency_overrides[get_current_user_id] = lambda: user_a
    after_rev = client.get(f"/v1/looks/saved/{saved_id}").json()
    assert after_rev["snapshot"]["look_id"] == "catalogue:PG-SAVE-PUB"

    # Archive rejects NEW saves (404), retains owner-scoped saved reference marked unavailable
    assert client.post(f"/v1/admin/catalogue/entries/{pub_id}/archive", headers=h, json={"reason": "acc"}).status_code == 200
    assert client.post("/v1/looks/saved", json=payload, headers={"Idempotency-Key": "pg-cat-after-archive"}).status_code == 404
    archived_view = client.get(f"/v1/looks/saved/{saved_id}")
    assert archived_view.status_code == 200
    assert archived_view.json()["availabilityStatus"] == "unavailable"
    assert archived_view.json()["unavailableReason"] == "archived"

    # Republish restores availability once approved & published
    assert client.post(f"/v1/admin/catalogue/entries/{pub_id}/publish", headers=h).status_code == 200
    repub_view = client.get(f"/v1/looks/saved/{saved_id}")
    assert repub_view.status_code == 200
    assert repub_view.json()["availabilityStatus"] == "available"

    # Rights takedown suppresses restricted title & content in saved snapshot and blocks new saves
    assert client.post(f"/v1/admin/catalogue/entries/{pub_id}/review", headers=h, json={"decision": "rights_check_required", "notes": "takedown"}).status_code == 200
    assert client.post("/v1/looks/saved", json=payload, headers={"Idempotency-Key": "pg-cat-after-rights"}).status_code == 404
    takedown_view = client.get(f"/v1/looks/saved/{saved_id}")
    assert takedown_view.status_code == 200
    assert takedown_view.json()["availabilityStatus"] == "unavailable"
    assert takedown_view.json()["unavailableReason"] == "rights_takedown"
    assert takedown_view.json()["title"] == "Removed due to rights review"
    assert takedown_view.json()["snapshot"]["content_suppressed"] is True

    # Owner can unsave an unavailable/rights-removed reference cleanly
    assert client.delete(f"/v1/looks/saved/{saved_id}").status_code == 204
    with Session() as s:
        assert s.get(SavedLooks, saved_id) is None


def test_pg_concurrent_duplicate_save_prevention(pg_env):
    """Prove concurrent duplicate saves serialize on pg_advisory_xact_lock + unique constraint."""
    from concurrent.futures import ThreadPoolExecutor
    import threading

    from app.api.errors import ApiError
    from app.application.saved_looks import SaveRecommendation
    from app.infrastructure.db.models import LearningSignals
    from app.infrastructure.db.repositories import (
        ActivityDayRepositorySQL,
        LearningSignalRepositorySQL,
        SavedLookRepositorySQL,
        WardrobeItemRepositorySQL,
    )
    from app.infrastructure.external.knowledge import CatalogKnowledgeSource

    client, Session = pg_env
    h = _h("founder_pg_conc")
    user_id = _create_user(Session, "vc03-conc-user")

    pub_r = client.post("/v1/admin/catalogue/entries", headers=h, json={
        "collection_code": "PG-CONC-1", "content_family": "D",
        "primary_category": "Appearance education and trends",
        "primary_subcategory": "Practical styling guides",
        "title": "Concurrent Guide", "short_description": "Concurrent duplicate save test guide.",
        "extension_payload": {"edu_guide_format": "explainer"},
    })
    assert pub_r.status_code == 201, pub_r.text
    pub_id = pub_r.json()["id"]
    assert client.post(f"/v1/admin/catalogue/entries/{pub_id}/review", headers=h, json={"decision": "approved"}).status_code == 200
    assert client.post(f"/v1/admin/catalogue/entries/{pub_id}/publish", headers=h).status_code == 200

    # 1. Identical concurrent saves with same (user_id, idempotency_key)
    barrier = threading.Barrier(4)
    idem_key = f"pg-conc-dup-{uuid4().hex[:8]}"

    def _run_save(_i: int, title_override: str = "ignored"):
        with Session() as s:
            def _resolve(code: str):
                e = s.execute(
                    select(CatalogueEntry).where(
                        CatalogueEntry.collection_code == code,
                        CatalogueEntry.review_status == "approved",
                        CatalogueEntry.publication_status == "published",
                    )
                ).scalar_one_or_none()
                if e is None:
                    return None
                return {
                    "id": str(e.id),
                    "collection_code": e.collection_code,
                    "content_family": e.content_family,
                    "primary_category": e.primary_category,
                    "primary_subcategory": e.primary_subcategory,
                    "title": e.title,
                }

            uc = SaveRecommendation(
                saved_looks=SavedLookRepositorySQL(s),
                signals=LearningSignalRepositorySQL(s),
                knowledge=CatalogKnowledgeSource(),
                wardrobe_items=WardrobeItemRepositorySQL(s),
                activity_days=ActivityDayRepositorySQL(s),
                catalogue_resolver=_resolve,
            )
            barrier.wait(timeout=10)
            rec, created = uc(
                user_id=user_id,
                look_id="catalogue:PG-CONC-1",
                title=title_override,
                snapshot={"kind": "unified_catalogue"},
                source_context="outfit",
                idempotency_key=idem_key,
            )
            return rec.id, created

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_run_save, range(4)))

    saved_ids = {r[0] for r in results}
    created_flags = [r[1] for r in results]
    assert len(saved_ids) == 1, f"Expected 1 saved row id, got {saved_ids}"
    assert created_flags.count(True) == 1
    assert created_flags.count(False) == 3

    with Session() as s:
        rows = s.execute(
            select(SavedLooks).where(
                SavedLooks.user_id == user_id,
                SavedLooks.idempotency_key == idem_key,
            )
        ).scalars().all()
        assert len(rows) == 1
        sigs = s.execute(
            select(LearningSignals).where(
                LearningSignals.user_id == user_id,
                LearningSignals.signal_type == "look_saved",
            )
        ).scalars().all()
        assert len(sigs) == 1

    # 2. Conflicting concurrent saves (same key, different sourceContext) -> 1 success, 1 HTTP 409
    conflict_key = f"pg-conc-conflict-{uuid4().hex[:8]}"
    barrier2 = threading.Barrier(2)

    def _run_conflict(source_context: str):
        with Session() as s:
            def _resolve(code: str):
                e = s.execute(
                    select(CatalogueEntry).where(
                        CatalogueEntry.collection_code == code,
                        CatalogueEntry.review_status == "approved",
                        CatalogueEntry.publication_status == "published",
                    )
                ).scalar_one_or_none()
                if e is None:
                    return None
                return {
                    "id": str(e.id),
                    "collection_code": e.collection_code,
                    "content_family": e.content_family,
                    "primary_category": e.primary_category,
                    "primary_subcategory": e.primary_subcategory,
                    "title": e.title,
                }

            uc = SaveRecommendation(
                saved_looks=SavedLookRepositorySQL(s),
                signals=LearningSignalRepositorySQL(s),
                knowledge=CatalogKnowledgeSource(),
                wardrobe_items=WardrobeItemRepositorySQL(s),
                activity_days=ActivityDayRepositorySQL(s),
                catalogue_resolver=_resolve,
            )
            barrier2.wait(timeout=10)
            try:
                rec, _ = uc(
                    user_id=user_id,
                    look_id="catalogue:PG-CONC-1",
                    title="Concurrent Guide",
                    snapshot={"kind": "unified_catalogue"},
                    source_context=source_context,
                    idempotency_key=conflict_key,
                )
                return ("ok", str(rec.id))
            except ApiError as exc:
                return ("err", exc.status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(_run_conflict, ["outfit", "daily"]))

    assert sorted(o[0] for o in outcomes) == ["err", "ok"], outcomes
    assert next(o[1] for o in outcomes if o[0] == "err") == 409
    with Session() as s:
        c_rows = s.execute(
            select(SavedLooks).where(
                SavedLooks.user_id == user_id,
                SavedLooks.idempotency_key == conflict_key,
            )
        ).scalars().all()
        assert len(c_rows) == 1
