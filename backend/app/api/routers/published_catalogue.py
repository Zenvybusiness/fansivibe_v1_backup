"""Read-only published catalogue adapter (`/v1/catalogue`).

Returns ONLY approved, published entries (`review_status == 'approved'` AND
`publication_status == 'published'`). Preserves:
- D1: ineligible/draft M3 knowledge claims are withheld.
- D4: stale (>14d) and unverified retailer offers are excluded from customer offers.
- DEMAND_SIGNAL_AVAILABLE = False.
"""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id, get_db
from app.api.errors import ApiError
from app.application.catalogue_intelligence import (
    UserDecisionContext,
    build_stylist_context_from_entry,
    get_related_published_entries,
    recreate_look_against_wardrobe,
    retrieve_published_candidates,
)
from app.application.catalogue_service import (
    CatalogueError,
    get_media_content,
    is_entry_customer_eligible,
    serialize_entry_detail,
)
from app.application.appearance_references import get_customer_appearance_reference
from app.config.settings import get_settings
from app.infrastructure.db.models import CatalogueEntry

router = APIRouter(prefix="/v1/catalogue", tags=["catalogue"])


@router.get("/appearance/{canonical_id}")
def get_published_appearance_reference(
    canonical_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Resolve one exact FFO identity to its eligible ordered reference gallery."""
    reference = get_customer_appearance_reference(db, canonical_id)
    if reference is None:
        raise ApiError(
            status_code=404,
            code="NOT_FOUND",
            message="Eligible appearance reference not found.",
        )
    return reference


@router.get("")
def list_published_catalogue(
    family: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    subcategory: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(CatalogueEntry).where(
        CatalogueEntry.review_status == "approved",
        CatalogueEntry.publication_status == "published",
    )
    if family:
        stmt = stmt.where(CatalogueEntry.content_family == family.upper())
    if category:
        stmt = stmt.where(CatalogueEntry.primary_category == category)
    if subcategory:
        stmt = stmt.where(CatalogueEntry.primary_subcategory == subcategory)
    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                CatalogueEntry.title.ilike(like),
                CatalogueEntry.short_description.ilike(like),
            )
        )
    # Filter eligibility before slicing so pages do not shrink when
    # ineligible rows precede eligible entries.
    all_rows = db.execute(
        stmt.order_by(CatalogueEntry.published_at.desc())
    ).scalars().all()
    eligible_rows = [r for r in all_rows if is_entry_customer_eligible(db, r)]
    rows = eligible_rows[offset : offset + limit]
    settings = get_settings()
    return {
        "items": [
            serialize_entry_detail(
                db,
                r,
                customer_view=True,
                recent_hours=settings.catalogue_offer_freshness_recent_hours,
                max_days=settings.catalogue_offer_freshness_days,
            )
            for r in rows
        ],
        "count": len(rows),
        "limit": limit,
        "offset": offset,
    }


@router.get("/media/{asset_id}/content")
async def get_published_media_content(
    asset_id: UUID,
    variant: str = Query(default="original"),
    db: Session = Depends(get_db),
) -> Response:
    """Serve ONLY media attached to approved, published, rights-cleared entries."""
    try:
        data, content_type = await get_media_content(
            db, asset_id=asset_id, variant=variant, customer_only=True
        )
        return Response(
            content=data,
            media_type=content_type,
            headers={"Cache-Control": "public, max-age=300"},
        )
    except CatalogueError as exc:
        raise ApiError(status_code=exc.status_code, code=exc.code, message=exc.message)


def _find_published_entry(db: Session, entry_id_or_code: str) -> CatalogueEntry:
    entry: Optional[CatalogueEntry] = None
    try:
        uid = UUID(entry_id_or_code)
        entry = db.get(CatalogueEntry, uid)
    except ValueError:
        entry = db.execute(
            select(CatalogueEntry).where(
                CatalogueEntry.collection_code == entry_id_or_code.upper()
            )
        ).scalar_one_or_none()
    if entry is None or not is_entry_customer_eligible(db, entry):
        raise ApiError(
            status_code=404,
            code="NOT_FOUND",
            message="Published catalogue entry not found.",
        )
    return entry


@router.get("/candidates")
def get_published_candidates(
    families: Optional[str] = Query(default=None, description="Comma-separated families A-E"),
    category: Optional[str] = Query(default=None),
    surface: Optional[str] = Query(default=None),
    budget_max: Optional[float] = Query(default=None, ge=0),
    excluded_colors: Optional[str] = Query(default=None),
    excluded_categories: Optional[str] = Query(default=None),
    preferred_colors: Optional[str] = Query(default=None),
    hair_texture: Optional[str] = Query(default=None),
    beard_coverage: Optional[str] = Query(default=None),
    maintenance_max: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """VC-06B family-aware candidate retrieval preserving D1, D4, and POL-14."""
    settings = get_settings()
    fam_list = [f.strip().upper() for f in families.split(",") if f.strip()] if families else None
    exc_cols = frozenset(c.strip().lower() for c in (excluded_colors or "").split(",") if c.strip())
    exc_cats = frozenset(c.strip().lower() for c in (excluded_categories or "").split(",") if c.strip())
    pref_cols = frozenset(c.strip().lower() for c in (preferred_colors or "").split(",") if c.strip())
    ctx = UserDecisionContext(
        budget_max=budget_max,
        excluded_colors=exc_cols,
        excluded_categories=exc_cats,
        preferred_colors=pref_cols,
        hair_texture=hair_texture,
        beard_coverage=beard_coverage,
        maintenance_max=maintenance_max,
    )
    return retrieve_published_candidates(
        db,
        families=fam_list,
        category=category,
        surface=surface,
        ctx=ctx,
        limit=limit,
        recent_hours=settings.catalogue_offer_freshness_recent_hours,
        max_days=settings.catalogue_offer_freshness_days,
    )


@router.post("/{entry_id_or_code}/stylist-context")
def resolve_stylist_context(
    entry_id_or_code: str,
    payload: dict[str, Any] = Body(default={}),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Resolve authoritative current entry data for Ask AI Stylist handoff."""
    entry = _find_published_entry(db, entry_id_or_code)
    settings = get_settings()
    return build_stylist_context_from_entry(
        db,
        entry=entry,
        user_question=str(payload.get("question") or ""),
        selected_variant_id=payload.get("selected_variant_id"),
        recent_hours=settings.catalogue_offer_freshness_recent_hours,
        max_days=settings.catalogue_offer_freshness_days,
    )


@router.get("/{entry_id_or_code}/wardrobe-match")
def get_wardrobe_match(
    entry_id_or_code: str,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Owner-scoped (OW-1) wardrobe recreation check for Family C looks."""
    entry = _find_published_entry(db, entry_id_or_code)
    if entry.content_family != "C":
        raise ApiError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Wardrobe recreation requires a Family C composite look.",
        )
    return recreate_look_against_wardrobe(db, look_entry=entry, user_id=user_id)


@router.get("/{entry_id_or_code}/related")
def get_related_entries(
    entry_id_or_code: str,
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    entry = _find_published_entry(db, entry_id_or_code)
    settings = get_settings()
    items = get_related_published_entries(
        db,
        entry=entry,
        limit=limit,
        recent_hours=settings.catalogue_offer_freshness_recent_hours,
        max_days=settings.catalogue_offer_freshness_days,
    )
    return {"items": items, "count": len(items)}


@router.get("/{entry_id_or_code}")
def get_published_catalogue_entry(
    entry_id_or_code: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    entry = _find_published_entry(db, entry_id_or_code)
    settings = get_settings()
    return serialize_entry_detail(
        db,
        entry,
        customer_view=True,
        recent_hours=settings.catalogue_offer_freshness_recent_hours,
        max_days=settings.catalogue_offer_freshness_days,
    )
