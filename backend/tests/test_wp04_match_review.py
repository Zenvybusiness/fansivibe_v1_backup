"""WP-04 — Founder Match Review Queue & Identity Governance Tests."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import Column, MetaData, String, Table, Uuid, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(_type, _compiler, **_kw):
    return "JSON"


from app.application.match_candidates import (
    MatchReviewError,
    get_match_candidate_detail,
    list_match_candidates,
    record_match_candidate,
    review_match_candidate,
)
from app.domain.services.fashion_matching import ProductMatchInput, classify_fashion_match
from app.infrastructure.db.models import (
    CatalogueAuditEvent,
    Product,
    ProductMatchCandidate,
    ProductSourceMap,
    ProductVariant,
)


def _make_db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'wp04.sqlite'}")
    meta = MetaData()
    Table("raw_source_records", meta, Column("id", Uuid, primary_key=True))
    for tbl in (Product.__table__, ProductVariant.__table__, ProductSourceMap.__table__, ProductMatchCandidate.__table__, CatalogueAuditEvent.__table__):
        c = tbl.to_metadata(meta)
        for col in c.columns:
            col.server_default = None
        c.constraints = {x for x in c.constraints if not (hasattr(x, "sqltext") and ("char_length" in str(x.sqltext) or "::" in str(x.sqltext) or "btrim" in str(x.sqltext)))}
    meta.create_all(engine)
    return engine, sessionmaker(bind=engine)


def test_match_review_hard_conflict_block_approval_and_audit(tmp_path):
    engine, Session = _make_db(tmp_path)
    try:
        with Session() as db:
            now = datetime.now(timezone.utc)
            prod = Product(
                id=uuid4(), title="Classic Oxford Shirt", brand="H&M", category="Shirts",
                attributes={}, image_urls=[], first_seen_at=now, last_verified_at=now,
                created_at=now, updated_at=now,
            )
            db.add(prod)
            db.commit()

            # 1. Valid POSSIBLE_MATCH (no hard conflicts)
            ev_ok = classify_fashion_match(
                ProductMatchInput("amazon_in", "A-100", "Classic Oxford Shirt", brand="Hennes & Mauritz", category="Shirts"),
                ProductMatchInput("myntra", "M-100", "Classic Oxford Shirt", brand="H&M", category="Shirts"),
            )
            c_ok = record_match_candidate(db, source_name="amazon_in", source_product_id="A-100", candidate_product_id=prod.id, evaluation=ev_ok)

            # 2. Hard CONFLICT (different GTINs)
            ev_bad = classify_fashion_match(
                ProductMatchInput("flipkart", "F-200", "Classic Oxford Shirt", brand="H&M", category="Shirts", gtin="1111111111111"),
                ProductMatchInput("myntra", "M-200", "Classic Oxford Shirt", brand="H&M", category="Shirts", gtin="2222222222222"),
            )
            c_bad = record_match_candidate(db, source_name="flipkart", source_product_id="F-200", candidate_product_id=prod.id, evaluation=ev_bad)

            listing = list_match_candidates(db)
            assert listing["counts"]["pending_review"] == 2

            # Hard conflict MUST block approved_exact!
            with pytest.raises(MatchReviewError) as exc:
                review_match_candidate(db, candidate_id=c_bad.id, decision="approved_exact", reviewer_id="founder")
            assert exc.value.code == "HARD_CONFLICT_BLOCKED"

            # Rejecting conflict keeps products separate & creates audit log
            review_match_candidate(db, candidate_id=c_bad.id, decision="rejected", reviewer_id="founder", notes="Different GTIN")
            assert db.query(ProductSourceMap).count() == 0

            # Approving valid candidate records ProductSourceMap + audit log
            review_match_candidate(db, candidate_id=c_ok.id, decision="approved_exact", reviewer_id="founder", notes="Verified same style")
            assert db.query(ProductSourceMap).count() == 1

            # Concurrent / stale re-review MUST be rejected
            with pytest.raises(ValueError):
                review_match_candidate(db, candidate_id=c_ok.id, decision="rejected", reviewer_id="cofounder")

            det = get_match_candidate_detail(db, candidate_id=c_ok.id)
            assert det["review_status"] == "approved_exact"
            assert det["reviewer_id"] == "founder"
            assert len(det["audit_history"]) == 1
    finally:
        engine.dispose()
