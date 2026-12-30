"""Persistence and governance helpers for cross-retailer match review (WP-01 + WP-04).

Hard invariants:
- Never auto-merges or deletes canonical Product records.
- Blocks `approved_exact` whenever hard conflict reasons are present.
- Rejects stale/duplicate review decisions (`CANDIDATE_ALREADY_REVIEWED`).
- Logs accountable `CatalogueAuditEvent` for every founder review decision.
- Never auto-publishes matched products.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.services.fashion_matching import MatchEvaluation
from app.infrastructure.db.models import (
    CatalogueAuditEvent,
    Product,
    ProductMatchCandidate,
    ProductSourceMap,
)

_VALID_DECISIONS = {"approved_exact", "approved_similar", "rejected"}


class MatchReviewError(Exception):
    def __init__(self, message: str, *, status_code: int = 400, code: str = "MATCH_REVIEW_ERROR"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _serialize_candidate(row: ProductMatchCandidate, product: Optional[Product]) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "source_name": row.source_name,
        "source_product_id": row.source_product_id,
        "candidate_product_id": str(row.candidate_product_id),
        "candidate_variant_id": str(row.candidate_variant_id) if row.candidate_variant_id else None,
        "match_status": row.match_status,
        "similarity_score": float(row.similarity_score),
        "evidence": row.evidence_json or {},
        "normalized_fields": row.normalized_fields_json or {},
        "conflict_reasons": list(row.conflict_reasons_json or []),
        "has_hard_conflicts": bool(row.conflict_reasons_json),
        "review_status": row.review_status,
        "reviewer_id": row.reviewer_id,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        "canonical_product": (
            {
                "id": str(product.id),
                "title": product.title,
                "brand": product.brand,
                "category": product.category,
                "subcategory": product.subcategory,
                "attributes": product.attributes or {},
            }
            if product is not None
            else None
        ),
    }


def record_match_candidate(
    db: Session,
    *,
    source_name: str,
    source_product_id: str,
    candidate_product_id: UUID,
    candidate_variant_id: Optional[UUID] = None,
    evaluation: MatchEvaluation,
) -> ProductMatchCandidate:
    """Persist or refresh a pending review candidate (prevents duplicate pending pairs)."""
    existing = db.execute(
        select(ProductMatchCandidate).where(
            ProductMatchCandidate.source_name == source_name,
            ProductMatchCandidate.source_product_id == source_product_id,
            ProductMatchCandidate.candidate_product_id == candidate_product_id,
            ProductMatchCandidate.review_status == "pending_review",
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.match_status = evaluation.status
        existing.similarity_score = Decimal(str(round(evaluation.score, 4)))
        existing.evidence_json = dict(evaluation.evidence)
        existing.normalized_fields_json = dict(evaluation.normalized_fields)
        existing.conflict_reasons_json = list(evaluation.conflict_reasons)
        existing.candidate_variant_id = candidate_variant_id
        db.commit()
        db.refresh(existing)
        return existing

    now = datetime.now(timezone.utc)
    row = ProductMatchCandidate(
        source_name=source_name,
        source_product_id=source_product_id,
        candidate_product_id=candidate_product_id,
        candidate_variant_id=candidate_variant_id,
        match_status=evaluation.status,
        similarity_score=Decimal(str(round(evaluation.score, 4))),
        evidence_json=dict(evaluation.evidence),
        normalized_fields_json=dict(evaluation.normalized_fields),
        conflict_reasons_json=list(evaluation.conflict_reasons),
        review_status="pending_review",
        created_at=now,
        updated_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_match_candidates(
    db: Session,
    *,
    review_status: Optional[str] = None,
    match_status: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    stmt = select(ProductMatchCandidate)
    if review_status:
        stmt = stmt.where(ProductMatchCandidate.review_status == review_status)
    if match_status:
        stmt = stmt.where(ProductMatchCandidate.match_status == match_status)
    rows = db.execute(
        stmt.order_by(ProductMatchCandidate.created_at.desc()).limit(limit).offset(offset)
    ).scalars().all()
    items = []
    needle = (q or "").strip().lower()
    for r in rows:
        prod = db.get(Product, r.candidate_product_id)
        ser = _serialize_candidate(r, prod)
        if needle:
            hay = f"{r.source_name} {r.source_product_id} {prod.title if prod else ''} {prod.brand if prod else ''}".lower()
            if needle not in hay:
                continue
        items.append(ser)

    # Real status counts
    counts = {
        k: 0
        for k in ("pending_review", "approved_exact", "approved_similar", "rejected")
    }
    for st, cnt in db.execute(
        select(ProductMatchCandidate.review_status, func.count(ProductMatchCandidate.id))
        .group_by(ProductMatchCandidate.review_status)
    ).all():
        counts[st] = int(cnt)
    return {"items": items, "counts": counts}


def get_match_candidate_detail(db: Session, *, candidate_id: UUID) -> dict[str, Any]:
    row = db.get(ProductMatchCandidate, candidate_id)
    if row is None:
        raise MatchReviewError("Match candidate not found.", status_code=404, code="NOT_FOUND")
    prod = db.get(Product, row.candidate_product_id)
    data = _serialize_candidate(row, prod)
    audits = db.execute(
        select(CatalogueAuditEvent)
        .where(
            CatalogueAuditEvent.target_type == "product_match_candidate",
            CatalogueAuditEvent.target_id == str(row.id),
        )
        .order_by(CatalogueAuditEvent.created_at.desc())
        .limit(20)
    ).scalars().all()
    data["audit_history"] = [
        {
            "actor_id": a.actor_id,
            "action": a.action,
            "details": a.details_json,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in audits
    ]
    return data


def review_match_candidate(
    db: Session,
    *,
    candidate_id: UUID,
    decision: str,
    reviewer_id: str,
    notes: Optional[str] = None,
) -> ProductMatchCandidate:
    """Transition a pending candidate to an explicit governed founder decision."""
    if decision not in _VALID_DECISIONS:
        raise ValueError(f"Invalid review decision: {decision!r}")
    row = db.get(ProductMatchCandidate, candidate_id)
    if row is None:
        raise LookupError("Match candidate not found.")
    if row.review_status != "pending_review":
        raise ValueError(f"Candidate already reviewed ({row.review_status}).")
    if decision == "approved_exact" and row.conflict_reasons_json:
        raise MatchReviewError(
            "Cannot approve exact match while hard identity conflicts exist.",
            status_code=409,
            code="HARD_CONFLICT_BLOCKED",
        )

    now = datetime.now(timezone.utc)
    row.review_status = decision
    row.reviewer_id = reviewer_id
    row.reviewed_at = now
    row.updated_at = now

    # On approved_exact (zero conflicts), idempotently associate retailer listing in ProductSourceMap
    # without deleting/merging canonical products or auto-publishing.
    if decision == "approved_exact":
        existing_map = db.execute(
            select(ProductSourceMap).where(
                ProductSourceMap.source == row.source_name,
                ProductSourceMap.source_product_id == row.source_product_id,
            )
        ).scalar_one_or_none()
        if existing_map is None:
            db.add(
                ProductSourceMap(
                    id=uuid4(),
                    product_id=row.candidate_product_id,
                    source=row.source_name,
                    source_product_id=row.source_product_id,
                    observed_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )

    db.add(
        CatalogueAuditEvent(
            id=uuid4(),
            actor_id=reviewer_id,
            action=f"match_review:{decision}",
            target_type="product_match_candidate",
            target_id=str(row.id),
            details_json={
                "source_name": row.source_name,
                "source_product_id": row.source_product_id,
                "candidate_product_id": str(row.candidate_product_id),
                "notes": (notes or "").strip() or None,
            },
            created_at=now,
        )
    )
    db.commit()
    db.refresh(row)
    return row
