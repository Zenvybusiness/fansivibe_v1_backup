"""Database persistence tests for visual_items, visual_assets, visual_provenance."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.infrastructure.db.models import VisualAssetRow, VisualItem, VisualProvenance
from app.infrastructure.db.session import Base
from app.infrastructure.db.visual_catalogue_sql import VisualCatalogueSQLRepository


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    from sqlalchemy import Column, MetaData, Table, Uuid
    stub_meta = MetaData()
    Table("product_variants", stub_meta, Column("id", Uuid, primary_key=True))
    Table("catalogue_entries", stub_meta, Column("id", Uuid, primary_key=True))
    stub_meta.create_all(engine)

    Base.metadata.create_all(
        engine,
        tables=[
            VisualItem.__table__,
            VisualAssetRow.__table__,
            VisualProvenance.__table__,
        ],
    )
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with SessionLocal() as session:
        yield session
    engine.dispose()


def _upsert(
    repo: VisualCatalogueSQLRepository,
    *,
    asset_id: str,
    categories: list[str] | None = None,
    review_status: str = "approved",
    storage_status: str = "available",
    rights_status: str = "reviewed_no_obvious_issue",
    quality_score: int = 4,
    object_key: str | None = None,
):
    key = object_key or f"visuals/pixabay/{asset_id}/original.jpg"
    return repo.upsert_imported(
        provider="pixabay",
        provider_asset_id=asset_id,
        title=f"Title {asset_id}",
        categories=categories or ["hair"],
        tags=["men", "style"],
        creator="Creator",
        quality_score=quality_score,
        review_status=review_status,
        object_key=key,
        thumbnail_key=None,
        content_type="image/jpeg",
        byte_size=1234,
        checksum_sha256="a" * 64,
        storage_status=storage_status,
        source_page_url=f"https://pixabay.com/photos/{asset_id}/",
        license_label="Free for use under the Pixabay Content License",
        license_source_url="https://pixabay.com/service/license-summary/",
        attribution_text="Photo by Creator via Pixabay",
        rights_status=rights_status,
        rights_notes=None,
        reviewed_at=datetime(2026, 12, 27, tzinfo=timezone.utc),
    )


def test_upsert_defaults_to_not_published_and_deduplicates(db_session):
    repo = VisualCatalogueSQLRepository(db_session)
    first = _upsert(repo, asset_id="5227800", categories=["accessories"])
    assert first.item.publication_status == "not_published"

    second = _upsert(
        repo, asset_id="5227800", categories=["accessories", "footwear"]
    )
    assert second.item.id == first.item.id
    assert second.item.categories == ["accessories", "footwear"]
    assert db_session.query(VisualItem).count() == 1


def test_status_check_constraint_rejects_invalid_review_status(db_session):
    repo = VisualCatalogueSQLRepository(db_session)
    with pytest.raises(IntegrityError):
        _upsert(repo, asset_id="999", review_status="invalid_status")
    db_session.rollback()


def test_list_published_enforces_all_visibility_gates(db_session):
    repo = VisualCatalogueSQLRepository(db_session)

    good = _upsert(repo, asset_id="1001", categories=["hair"], quality_score=5)
    repo.set_publication_status(good.item.id, publication_status="published")

    # Approved but not published
    _upsert(repo, asset_id="1002", categories=["hair"])

    # Pending review even if published
    pending = _upsert(repo, asset_id="1003", review_status="pending_review")
    repo.set_publication_status(pending.item.id, publication_status="published")

    # Rejected even if published
    rejected = _upsert(repo, asset_id="1004", review_status="rejected")
    repo.set_publication_status(rejected.item.id, publication_status="published")

    # Rights check required even if published
    rights = _upsert(repo, asset_id="1005", review_status="rights_check_required")
    repo.set_publication_status(rights.item.id, publication_status="published")

    # Failed storage even if published
    failed = _upsert(repo, asset_id="1006", storage_status="failed")
    repo.set_publication_status(failed.item.id, publication_status="published")

    # Removed storage even if published
    removed = _upsert(repo, asset_id="1007", storage_status="removed")
    repo.set_publication_status(removed.item.id, publication_status="published")

    # Unpublished
    unpub = _upsert(repo, asset_id="1008")
    repo.set_publication_status(unpub.item.id, publication_status="unpublished")

    rows, total = repo.list_published()
    assert total == 1
    assert [r.item.provider_asset_id for r in rows] == ["1001"]


def test_category_filter_and_pagination(db_session):
    repo = VisualCatalogueSQLRepository(db_session)
    for aid, cats, score in [
        ("2001", ["accessories", "footwear"], 5),
        ("2002", ["footwear"], 4),
        ("2003", ["hair"], 3),
    ]:
        rec = _upsert(repo, asset_id=aid, categories=cats, quality_score=score)
        repo.set_publication_status(rec.item.id, publication_status="published")

    rows, total = repo.list_published(category="FOOTWEAR", limit=1, offset=0)
    assert total == 2
    assert len(rows) == 1
    assert rows[0].item.provider_asset_id == "2001"

    page2, total2 = repo.list_published(category="footwear", limit=1, offset=1)
    assert total2 == 2
    assert page2[0].item.provider_asset_id == "2002"
