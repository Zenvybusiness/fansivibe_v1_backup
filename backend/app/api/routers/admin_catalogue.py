"""Private Admin Catalogue API (`/v1/admin/catalogue`).

Security (D3):
- Protected by existing `require_operator_auth` (`X-Operator-Key`, fails closed).
- Authenticated actor identity is derived from HMAC-verified proxy headers
  (`X-Admin-Actor` + `X-Admin-Actor-Sig` signed with `FANSIVIBE_ADMIN_ACTOR_SECRET`)
  or falls back to `"operator"` — NEVER trusts an arbitrary unverified `X-Actor-Id`.
"""

from __future__ import annotations

import base64
import collections
import hashlib
import hmac
import time
from typing import Any, Optional
from uuid import UUID

_SEEN_ACTOR_NONCES: dict[str, int] = {}
_NONCE_TTL_SECONDS = 300
_NONCE_MAX_ENTRIES = 4096

from fastapi import APIRouter, Body, Depends, File, Form, Header, Query, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_operator_auth
from app.api.errors import ApiError
from app.application.catalogue_service import (
    CatalogueError,
    add_knowledge_mapping,
    add_offer,
    add_variant,
    archive_entry,
    assign_media_variant,
    attach_media_asset,
    create_draft_entry,
    get_dashboard_analytics,
    get_media_content,
    publish_entry,
    record_review_outcome,
    remove_media_asset,
    serialize_entry_detail,
    set_look_components,
    set_primary_media_asset,
    submit_for_review,
    submit_unified_entry,
    suggest_collection_code,
    unpublish_entry,
    update_entry,
    validate_entry_payload,
)
from app.application.acquisition_service import (
    export_collection_package,
    import_collection_package,
)
from app.application.match_candidates import (
    MatchReviewError,
    get_match_candidate_detail,
    list_match_candidates,
    review_match_candidate,
)
from app.domain.services.source_acquisition import (
    list_source_capabilities,
)
from app.application.catalogue_workbook import (
    generate_xlsx_bytes,
    run_workbook_import,
)
from app.config.settings import get_settings
from app.domain.catalogue_contract import (
    load_category_inventory,
    load_field_dictionary,
    load_knowledge_eligibility_index,
)
from app.infrastructure.db.models import (
    CatalogueAuditEvent,
    CatalogueEntry,
    CatalogueRevision,
)

router = APIRouter(
    prefix="/v1/admin/catalogue",
    tags=["admin-catalogue"],
    dependencies=[Depends(require_operator_auth)],
)


def _resolve_verified_actor(
    request: Request,
    x_admin_actor: Optional[str] = Header(default=None, alias="X-Admin-Actor"),
    x_admin_actor_ts: Optional[str] = Header(default=None, alias="X-Admin-Actor-Ts"),
    x_admin_actor_nonce: Optional[str] = Header(default=None, alias="X-Admin-Actor-Nonce"),
    x_admin_actor_sig: Optional[str] = Header(default=None, alias="X-Admin-Actor-Sig"),
) -> str:
    """Derive auditable actor identity strictly from authenticated proxy context.

    When `X-Admin-Actor-Ts` is supplied (Admin Studio proxy), verifies HMAC
    bound to `actor|ts|nonce|METHOD|path` (or `actor|ts|METHOD|path` when nonce
    omitted) within a 300s replay window and rejects reused nonces.
    """
    settings = get_settings()
    secret = settings.admin_actor_hmac_secret or settings.operator_api_key
    if x_admin_actor and x_admin_actor_sig and secret:
        clean_actor = x_admin_actor.strip()
        clean_nonce = (x_admin_actor_nonce or "").strip()
        if x_admin_actor_ts:
            try:
                ts_val = int(x_admin_actor_ts.strip())
            except ValueError:
                raise ApiError(status_code=403, code="INVALID_ACTOR_TIMESTAMP", message="Invalid actor timestamp.")
            now_s = int(time.time())
            if abs(now_s - ts_val) > _NONCE_TTL_SECONDS:
                raise ApiError(status_code=403, code="ACTOR_ASSERTION_EXPIRED", message="Signed actor assertion expired.")
            if clean_nonce:
                signed_msg = f"{clean_actor}|{ts_val}|{clean_nonce}|{request.method.upper()}|{request.url.path}"
            else:
                signed_msg = f"{clean_actor}|{ts_val}|{request.method.upper()}|{request.url.path}"
        else:
            signed_msg = clean_actor
        expected = hmac.new(
            secret.encode("utf-8"),
            signed_msg.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, x_admin_actor_sig.strip()):
            raise ApiError(
                status_code=403,
                code="INVALID_ACTOR_SIGNATURE",
                message="Authenticated actor signature verification failed.",
            )
        if clean_nonce and x_admin_actor_ts:
            now_s = int(time.time())
            if len(_SEEN_ACTOR_NONCES) >= _NONCE_MAX_ENTRIES:
                expired = [k for k, exp in _SEEN_ACTOR_NONCES.items() if exp < now_s]
                for k in expired:
                    _SEEN_ACTOR_NONCES.pop(k, None)
            if clean_nonce in _SEEN_ACTOR_NONCES and _SEEN_ACTOR_NONCES[clean_nonce] >= now_s:
                raise ApiError(
                    status_code=403,
                    code="ACTOR_NONCE_REPLAYED",
                    message="Signed actor nonce has already been used.",
                )
            _SEEN_ACTOR_NONCES[clean_nonce] = now_s + _NONCE_TTL_SECONDS
        return clean_actor
    return "operator"


def _handle_catalogue_error(exc: CatalogueError) -> ApiError:
    return ApiError(
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


@router.get("/meta/schema")
def get_catalogue_schema() -> dict[str, Any]:
    """Single source of truth for Admin Studio dynamic forms & vocabulary."""
    return {
        "categories": load_category_inventory(),
        "fields": load_field_dictionary(),
        "families": ["A", "B", "C", "D", "E"],
    }


@router.get("/meta/next-code")
def get_next_collection_code(
    category: Optional[str] = Query(default=None),
    subcategory: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Suggest the next unique collection code for a category."""
    return {"collection_code": suggest_collection_code(db, category=category, subcategory=subcategory)}


@router.post("/entries/submit")
async def submit_unified_entry_endpoint(
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Unified CS-04 submission endpoint (draft or governed submit & publish)."""
    try:
        return await submit_unified_entry(db, payload=payload, actor_id=actor_id)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.get("/analytics")
def get_admin_analytics(db: Session = Depends(get_db)) -> dict[str, Any]:
    return get_dashboard_analytics(db)


@router.get("/audit-events")
def list_audit_events(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = db.execute(
        select(CatalogueAuditEvent)
        .order_by(CatalogueAuditEvent.created_at.desc())
        .limit(limit)
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "actor_id": r.actor_id,
                "action": r.action,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "details": r.details_json,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.get("/knowledge/search")
def search_knowledge_entities(
    q: str = Query(default=""),
    limit: int = Query(default=25, ge=1, le=100),
) -> dict[str, Any]:
    """Read-only search across M3 corpus enforcing D1 authoritative eligibility."""
    idx = load_knowledge_eligibility_index()
    needle = q.strip().lower()
    results = []
    for item in idx.values():
        if needle and needle not in item.doc_id.lower() and needle not in item.label.lower():
            continue
        results.append(
            {
                "doc_id": item.doc_id,
                "doc_type": item.doc_type,
                "entity_kind": item.entity_kind,
                "label": item.label,
                "authoritative_status": item.authoritative_status,
                "overlay_status": item.overlay_status,
                "effective_status": item.effective_status,
                "customer_eligible": item.customer_eligible,
                "source_layer": item.source_layer,
            }
        )
        if len(results) >= limit:
            break
    return {"total_indexed": len(idx), "items": results}


@router.get("/acquisition/sources")
def get_acquisition_sources() -> dict[str, Any]:
    """Fail-closed source capability and permission registry (WP03-A)."""
    return {"sources": list_source_capabilities()}


@router.post("/acquisition/package/import")
def import_acquisition_package_endpoint(
    payload: dict[str, Any] = Body(...),
    dry_run: bool = Query(default=True),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Validate/import a v1.0 JSON collection package as drafts only (WP03-F)."""
    try:
        return import_collection_package(db, package=payload, dry_run=dry_run, actor_id=actor_id)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.get("/acquisition/package/export/{entry_id}")
def export_acquisition_package_endpoint(
    entry_id: UUID,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Export an existing CatalogueEntry as a v1.0 JSON collection package (WP03-F)."""
    try:
        return export_collection_package(db, entry_id=entry_id)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.get("/match-candidates")
def list_match_candidates_endpoint(
    review_status: Optional[str] = Query(default=None),
    match_status: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """List uncertain cross-retailer match candidates for founder review (WP-04)."""
    return list_match_candidates(
        db, review_status=review_status, match_status=match_status, q=q, limit=limit, offset=offset
    )


@router.get("/match-candidates/{candidate_id}")
def get_match_candidate_endpoint(
    candidate_id: UUID,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return get_match_candidate_detail(db, candidate_id=candidate_id)
    except MatchReviewError as exc:
        raise ApiError(status_code=exc.status_code, code=exc.code, message=exc.message)


@router.post("/match-candidates/{candidate_id}/review")
def review_match_candidate_endpoint(
    candidate_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Governed founder review decision with hard-conflict & stale-review guards (WP-04)."""
    try:
        review_match_candidate(
            db,
            candidate_id=candidate_id,
            decision=str(payload.get("decision") or "").strip(),
            reviewer_id=actor_id,
            notes=payload.get("notes"),
        )
        return get_match_candidate_detail(db, candidate_id=candidate_id)
    except MatchReviewError as exc:
        raise ApiError(status_code=exc.status_code, code=exc.code, message=exc.message)
    except LookupError as exc:
        raise ApiError(status_code=404, code="NOT_FOUND", message=str(exc))
    except ValueError as exc:
        raise ApiError(status_code=409, code="CANDIDATE_ALREADY_REVIEWED", message=str(exc))


@router.get("/workbook/template")
def download_master_workbook_template() -> Response:
    xlsx = generate_xlsx_bytes()
    return Response(
        content=xlsx,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="FANSIVIBE_MASTER_COLLECTION_WORKBOOK_V1.xlsx"'
        },
    )


@router.post("/workbook/import")
async def import_workbook(
    file: UploadFile = File(...),
    dry_run: bool = Query(default=True),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    raw = await file.read()
    try:
        return run_workbook_import(
            db,
            raw_bytes=raw,
            source_filename=file.filename or "upload.xlsx",
            actor_id=actor_id,
            dry_run=dry_run,
        )
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


async def _hydrate_media_signed_urls(
    items: list[dict[str, Any]],
    *,
    expires_in_s: int = 300,
) -> None:
    """Attach short-lived presigned R2 GET URLs for admin previews without persisting them."""
    from app.application.catalogue_service import get_default_catalogue_visual_storage

    try:
        storage = get_default_catalogue_visual_storage()
        adapter = getattr(storage, "_storage", None)
        if adapter is None or not hasattr(adapter, "generate_presigned_get_url"):
            return
    except Exception:
        return
    for entry in items:
        for m in entry.get("media") or []:
            key = m.get("thumbnail_key") or m.get("object_key")
            if not key or m.get("storage_status") != "available":
                continue
            try:
                url = await adapter.generate_presigned_get_url(key=key, expires_in_s=expires_in_s)
                if isinstance(url, str) and url.startswith(("https://", "http://")):
                    m["signed_url"] = url
                    m["preview_url"] = url
                    m["signed_url_expires_in_s"] = expires_in_s
            except Exception:
                # Leave authenticated /api/media/{id}/content fallback intact.
                continue


@router.get("/entries")
async def list_entries(
    family: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    subcategory: Optional[str] = Query(default=None),
    review_status: Optional[str] = Query(default=None),
    publication_status: Optional[str] = Query(default=None),
    visual_assessment_status: Optional[str] = Query(default=None),
    include_signed_urls: bool = Query(default=False),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _actor: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(CatalogueEntry)
    if family:
        stmt = stmt.where(CatalogueEntry.content_family == family.upper())
    if category:
        stmt = stmt.where(CatalogueEntry.primary_category == category)
    if subcategory:
        stmt = stmt.where(CatalogueEntry.primary_subcategory == subcategory)
    if review_status:
        stmt = stmt.where(CatalogueEntry.review_status == review_status)
    if publication_status:
        stmt = stmt.where(CatalogueEntry.publication_status == publication_status)
    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                CatalogueEntry.title.ilike(like),
                CatalogueEntry.collection_code.ilike(like),
                CatalogueEntry.short_description.ilike(like),
            )
        )
    rows = db.execute(
        stmt.order_by(CatalogueEntry.updated_at.desc()).limit(limit).offset(offset)
    ).scalars().all()
    if visual_assessment_status:
        want = visual_assessment_status.strip().lower()
        rows = [
            r
            for r in rows
            if str(
                ((r.extension_payload or {}).get("_visual_assessment") or {}).get("status")
                or "missing"
            ).lower()
            == want
        ]
    settings = get_settings()
    items = [
        serialize_entry_detail(
            db,
            r,
            customer_view=False,
            recent_hours=settings.catalogue_offer_freshness_recent_hours,
            max_days=settings.catalogue_offer_freshness_days,
        )
        for r in rows
    ]
    if include_signed_urls and items:
        await _hydrate_media_signed_urls(items, expires_in_s=300)
    return {"items": items, "count": len(items)}


@router.post("/entries", status_code=201)
def create_entry_endpoint(
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        entry = create_draft_entry(db, payload=payload, actor_id=actor_id)
        return serialize_entry_detail(db, entry, customer_view=False)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.get("/entries/{entry_id}")
async def get_entry_endpoint(
    entry_id: UUID,
    include_signed_urls: bool = Query(default=True),
    _actor: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise ApiError(status_code=404, code="NOT_FOUND", message="Catalogue entry not found.")
    settings = get_settings()
    detail = serialize_entry_detail(
        db,
        entry,
        customer_view=False,
        recent_hours=settings.catalogue_offer_freshness_recent_hours,
        max_days=settings.catalogue_offer_freshness_days,
    )
    if include_signed_urls:
        await _hydrate_media_signed_urls([detail], expires_in_s=300)
    return detail


@router.patch("/entries/{entry_id}")
def update_entry_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        expected_version = payload.get("expected_version")
        entry = update_entry(
            db,
            entry_id=entry_id,
            payload=payload,
            actor_id=actor_id,
            expected_version=int(expected_version) if expected_version is not None else None,
        )
        return serialize_entry_detail(db, entry, customer_view=False)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/entries/{entry_id}/validate")
def validate_entry_endpoint(
    entry_id: UUID,
    for_publish: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise ApiError(status_code=404, code="NOT_FOUND", message="Catalogue entry not found.")
    errs = validate_entry_payload(db, entry, for_publish=for_publish)
    return {"valid": len(errs) == 0, "errors": errs}


@router.post("/entries/{entry_id}/submit-review")
def submit_review_endpoint(
    entry_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        entry = submit_for_review(db, entry_id=entry_id, actor_id=actor_id)
        return serialize_entry_detail(db, entry, customer_view=False)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/entries/{entry_id}/review")
def review_entry_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        entry = record_review_outcome(
            db,
            entry_id=entry_id,
            decision=str(payload.get("decision") or ""),
            notes=payload.get("notes"),
            actor_id=actor_id,
        )
        return serialize_entry_detail(db, entry, customer_view=False)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.get("/entries/{entry_id}/preview")
def preview_entry_endpoint(
    entry_id: UUID,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise ApiError(status_code=404, code="NOT_FOUND", message="Catalogue entry not found.")
    settings = get_settings()
    return serialize_entry_detail(
        db,
        entry,
        customer_view=True,
        recent_hours=settings.catalogue_offer_freshness_recent_hours,
        max_days=settings.catalogue_offer_freshness_days,
    )


@router.post("/entries/{entry_id}/publish")
def publish_entry_endpoint(
    entry_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        entry = publish_entry(db, entry_id=entry_id, actor_id=actor_id)
        return serialize_entry_detail(db, entry, customer_view=False)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/entries/{entry_id}/unpublish")
def unpublish_entry_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(default={}),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        entry = unpublish_entry(db, entry_id=entry_id, actor_id=actor_id, reason=payload.get("reason"))
        return serialize_entry_detail(db, entry, customer_view=False)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/entries/{entry_id}/archive")
def archive_entry_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(default={}),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        entry = archive_entry(db, entry_id=entry_id, actor_id=actor_id, reason=payload.get("reason"))
        return serialize_entry_detail(db, entry, customer_view=False)
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.get("/entries/{entry_id}/revisions")
def get_revisions_endpoint(
    entry_id: UUID,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = db.execute(
        select(CatalogueRevision)
        .where(CatalogueRevision.entry_id == entry_id)
        .order_by(CatalogueRevision.version.desc())
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "version": r.version,
                "action": r.action,
                "actor_id": r.actor_id,
                "diff_summary": r.diff_summary,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.post("/entries/{entry_id}/variants", status_code=201)
def add_variant_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        v = add_variant(db, entry_id=entry_id, payload=payload, actor_id=actor_id)
        return {"id": str(v.id), "sku": v.sku, "gtin": v.gtin, "size": v.size, "color": v.color}
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/entries/{entry_id}/offers", status_code=201)
def add_offer_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        o = add_offer(db, entry_id=entry_id, payload=payload, actor_id=actor_id)
        return {"id": str(o.id), "product_url": o.product_url, "price": float(o.price) if o.price is not None else None}
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/assisted-amazon-draft")
def prepare_assisted_amazon_draft_endpoint(
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """AFC-03C.2 — Prepare a draft from founder-supplied Amazon evidence (zero DB/R2 writes, never publishes)."""
    import base64
    from app.application.acquisition_service import prepare_assisted_amazon_draft

    screenshot_bytes = None
    raw_b64 = payload.get("screenshot_b64")
    if raw_b64:
        try:
            screenshot_bytes = base64.b64decode(str(raw_b64), validate=True)
        except Exception:
            raise _handle_catalogue_error(
                CatalogueError("Invalid base64 screenshot payload.", status_code=422, code="INVALID_SCREENSHOT")
            )
    try:
        res = prepare_assisted_amazon_draft(
            original_product_url=str(payload.get("original_product_url") or ""),
            asin=str(payload.get("asin") or ""),
            product_info=payload.get("product_info") if isinstance(payload.get("product_info"), dict) else None,
            raw_product_text=payload.get("raw_product_text"),
            observed_at=payload.get("observed_at"),
            source_permission_note=payload.get("source_permission_note"),
            intended_use=str(payload.get("intended_use") or "internal_review"),
            persist_draft=bool(payload.get("persist_draft")),
            storage_authorized=bool(payload.get("storage_authorized")),
            screenshot_bytes=screenshot_bytes,
            authorized_images=payload.get("authorized_images") if isinstance(payload.get("authorized_images"), list) else None,
            affiliate_short_link=payload.get("affiliate_short_link"),
            expanded_destination_url=payload.get("expanded_destination_url"),
            founder_confirmed=bool(payload.get("founder_confirmed")),
            expected_variant_asin=payload.get("expected_variant_asin"),
            db=db,
            queue_uncertain_matches=False,  # Read-only lookup by default; zero unsolicited writes.
            actor_id=actor_id,
        )
        res["requested_by"] = actor_id
        return res
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/assisted-amazon-batch")
def process_assisted_amazon_batch_endpoint(
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """AFC-03E / AFC-06 — Sequential batch assisted Amazon draft preparation with read-only identity check."""
    from app.application.acquisition_service import process_assisted_amazon_batch

    items = payload.get("items")
    if not isinstance(items, list):
        raise _handle_catalogue_error(
            CatalogueError("'items' must be a list of product evidence objects.", status_code=422, code="VALIDATION_ERROR")
        )
    res = process_assisted_amazon_batch(items, db=db, queue_uncertain_matches=False, actor_id=actor_id)
    res["requested_by"] = actor_id
    return res


@router.get("/campaigns")
def list_campaigns_endpoint(
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import list_campaigns_with_counts

    return {"items": list_campaigns_with_counts(db), "requested_by": actor_id}


@router.post("/campaigns", status_code=201)
def create_campaign_endpoint(
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import create_campaign, enqueue_job, serialize_campaign

    src_id = str(payload.get("source_id") or "amazon_in_assisted")
    try:
        c = create_campaign(
            db,
            campaign_code=str(payload.get("campaign_code") or "").strip(),
            primary_category=str(payload.get("primary_category") or "Clothing"),
            primary_subcategory=payload.get("primary_subcategory"),
            target_quantity=int(payload.get("target_quantity") or 1),
            source_id=src_id,
            source_authorization_ref=payload.get("source_authorization_ref"),
            budget_min=payload.get("budget_min"),
            budget_max=payload.get("budget_max"),
            content_family=str(payload.get("content_family") or ("B" if src_id == "wikimedia_commons" else "A")),
            automation_mode=str(payload.get("automation_mode") or "mode_2"),
            constraints=payload.get("constraints") if isinstance(payload.get("constraints"), dict) else None,
            priority=int(payload.get("priority") or 100),
            actor_id=actor_id,
        )
        job_counts: dict[str, int] = {}
        if src_id == "wikimedia_commons" and payload.get("auto_enqueue") is True:
            job, _ = enqueue_job(
                db,
                campaign_id=c.id,
                idempotency_key=f"{c.campaign_code}:discover:{c.primary_category}:{c.primary_subcategory or 'default'}",
                source_id=src_id,
                payload={
                    "primary_category": c.primary_category,
                    "primary_subcategory": c.primary_subcategory or "",
                    "wiki_category": payload.get("wiki_category") or "",
                    "target_limit": c.target_quantity,
                },
            )
            job_counts[job.status] = 1
        return serialize_campaign(c, job_counts)
    except (ValueError, CatalogueError) as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=422, code="VALIDATION_ERROR"))


@router.post("/campaigns/{campaign_id}/pause")
def pause_campaign_endpoint(
    campaign_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import pause_campaign, serialize_campaign

    try:
        return serialize_campaign(pause_campaign(db, campaign_id=campaign_id))
    except LookupError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=404, code="NOT_FOUND"))


@router.post("/campaigns/{campaign_id}/resume")
def resume_campaign_endpoint(
    campaign_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import resume_campaign, serialize_campaign

    try:
        return serialize_campaign(resume_campaign(db, campaign_id=campaign_id))
    except LookupError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=404, code="NOT_FOUND"))
    except ValueError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=422, code="INVALID_STATE"))


@router.post("/jobs/{job_id}/cancel")
def cancel_job_endpoint(
    job_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import cancel_job, serialize_job

    try:
        return serialize_job(cancel_job(db, job_id=job_id))
    except LookupError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=404, code="NOT_FOUND"))


@router.post("/jobs/{job_id}/retry")
def retry_job_endpoint(
    job_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import retry_job, serialize_job

    try:
        return serialize_job(retry_job(db, job_id=job_id))
    except LookupError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=404, code="NOT_FOUND"))
    except ValueError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=422, code="INVALID_STATE"))


@router.get("/campaigns/{campaign_id}")
def get_campaign_detail_endpoint(
    campaign_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import get_campaign_detail

    try:
        return get_campaign_detail(db, campaign_id=campaign_id)
    except LookupError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=404, code="NOT_FOUND"))


@router.post("/campaigns/{campaign_id}/jobs", status_code=201)
def enqueue_campaign_job_endpoint(
    campaign_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import enqueue_job, serialize_job

    try:
        job, created = enqueue_job(
            db,
            campaign_id=campaign_id,
            idempotency_key=str(payload.get("idempotency_key") or "").strip(),
            source_id=str(payload.get("source_id") or "amazon_in_assisted"),
            source_product_id=payload.get("source_product_id"),
            payload=payload.get("payload") if isinstance(payload.get("payload"), dict) else payload,
            max_attempts=int(payload.get("max_attempts") or 3),
        )
        return {"job": serialize_job(job), "created": created}
    except LookupError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=404, code="NOT_FOUND"))


@router.post("/campaigns/{campaign_id}/run-next")
def run_next_campaign_job_endpoint(
    campaign_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.orchestration_service import execute_next_job

    res = execute_next_job(db, worker_id=actor_id)
    return {"executed": res is not None, "result": res}


@router.post("/sources/{source_id}/revoke-and-delete")
def revoke_and_delete_source_endpoint(
    source_id: str,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """AFC-11G — Immediate withdrawal + source-specific deletion (requires explicit confirm=true)."""
    from app.application.orchestration_service import revoke_and_delete_source_data

    if payload.get("confirm") is not True:
        raise _handle_catalogue_error(
            CatalogueError("Explicit confirm=true required for source revocation and deletion.", status_code=422, code="CONFIRMATION_REQUIRED")
        )
    try:
        return revoke_and_delete_source_data(db, source_id=source_id, actor_id=actor_id)
    except ValueError as exc:
        raise _handle_catalogue_error(CatalogueError(str(exc), status_code=422, code="VALIDATION_ERROR"))


@router.post("/entries/{entry_id}/offers/{offer_id}/verify-amazon")
def verify_amazon_offer_endpoint(
    entry_id: UUID,
    offer_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from app.application.catalogue_service import verify_and_save_amazon_offer

    try:
        return verify_and_save_amazon_offer(
            db,
            entry_id=entry_id,
            offer_id=offer_id,
            affiliate_url=payload.get("affiliate_url"),
            founder_confirmed=bool(payload.get("founder_confirmed")),
            actor_id=actor_id,
            expected_variant_asin=payload.get("expected_variant_asin"),
            expanded_destination_url=payload.get("expanded_destination_url"),
            client_expected_tag=payload.get("expected_tag"),
        )
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/entries/{entry_id}/knowledge-mappings", status_code=201)
def add_knowledge_mapping_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        m = add_knowledge_mapping(
            db,
            entry_id=entry_id,
            canonical_doc_id=str(payload.get("canonical_doc_id") or "").strip(),
            mapping_role=str(payload.get("mapping_role") or "primary"),
            notes=payload.get("notes"),
            actor_id=actor_id,
        )
        return {"id": str(m.id), "canonical_doc_id": m.canonical_doc_id, "mapping_role": m.mapping_role}
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.put("/entries/{entry_id}/look-components")
def set_look_components_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        comps = set_look_components(
            db,
            entry_id=entry_id,
            components=list(payload.get("components") or []),
            actor_id=actor_id,
        )
        return {"count": len(comps)}
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.post("/entries/{entry_id}/media", status_code=201)
async def attach_media_endpoint(
    entry_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Attach validated authorized media (base64 payload for isolated/admin upload)."""
    try:
        raw_b64 = str(payload.get("content_base64") or "")
        data = base64.b64decode(raw_b64)
        raw_vid = payload.get("variant_id")
        asset = await attach_media_asset(
            db,
            entry_id=entry_id,
            data=data,
            content_type=str(payload.get("content_type") or ""),
            asset_role=str(payload.get("asset_role") or "primary"),
            sort_order=int(payload.get("sort_order") or 0),
            alt_text=payload.get("alt_text"),
            variant_id=UUID(str(raw_vid)) if raw_vid else None,
            view_role=payload.get("view_role"),
            provider=str(payload.get("provider") or ""),
            source_page_url=str(payload.get("source_page_url") or ""),
            license_label=str(payload.get("license_label") or ""),
            license_source_url=str(payload.get("license_source_url") or ""),
            attribution_text=str(payload.get("attribution_text") or ""),
            rights_status=str(payload.get("rights_status") or "rights_check_required"),
            rights_notes=payload.get("rights_notes"),
            actor_id=actor_id,
        )
        return {
            "id": str(asset.id),
            "asset_role": asset.asset_role,
            "view_role": asset.view_role,
            "pixel_width": asset.pixel_width,
            "pixel_height": asset.pixel_height,
            "checksum_sha256": asset.checksum_sha256,
            "storage_status": asset.storage_status,
            "object_key": asset.object_key,
            "thumbnail_key": asset.thumbnail_key,
            "preview_url": f"/api/media/{asset.id}/content?variant=thumbnail",
        }
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)
    except Exception as exc:
        raise ApiError(status_code=422, code="INVALID_MEDIA", message=f"Media upload failed: {exc}")


@router.get("/media/{asset_id}/signed-url")
async def get_admin_media_signed_url(
    asset_id: UUID,
    variant: str = Query(default="original"),
    _actor: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> Response:
    from app.application.catalogue_service import get_default_catalogue_visual_storage
    from app.infrastructure.db.models import VisualAssetRow

    asset = db.get(VisualAssetRow, asset_id)
    if asset is None or asset.storage_status != "available":
        raise ApiError(status_code=404, code="NOT_FOUND", message="Media asset not found.")
    key = asset.thumbnail_key if (variant == "thumbnail" and asset.thumbnail_key) else asset.object_key
    if not key:
        raise ApiError(status_code=404, code="NOT_FOUND", message="Media object key missing.")
    try:
        storage = get_default_catalogue_visual_storage()
        url = await storage.get_signed_url(key, expires_in_s=300)
    except Exception as exc:
        raise ApiError(status_code=404, code="NOT_FOUND", message=f"Signed URL unavailable: {exc}")
    import json as _json

    return Response(
        content=_json.dumps({"asset_id": str(asset.id), "url": url, "expires_in_s": 300}),
        media_type="application/json",
        headers={"Cache-Control": "private, no-store"},
    )


@router.get("/media/{asset_id}/content")
async def get_admin_media_content(
    asset_id: UUID,
    variant: str = Query(default="original"),
    _actor: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> Response:
    try:
        data, content_type = await get_media_content(
            db, asset_id=asset_id, variant=variant, customer_only=False
        )
        return Response(
            content=data,
            media_type=content_type,
            headers={"Cache-Control": "private, no-store"},
        )
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.patch("/entries/{entry_id}/media/{asset_id}/primary")
async def set_primary_media_endpoint(
    entry_id: UUID,
    asset_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        assets = await set_primary_media_asset(
            db, entry_id=entry_id, asset_id=asset_id, actor_id=actor_id
        )
        return {
            "media": [
                {"id": str(a.id), "asset_role": a.asset_role, "sort_order": a.sort_order}
                for a in assets
            ]
        }
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.patch("/entries/{entry_id}/media/{asset_id}/variant")
def assign_media_variant_endpoint(
    entry_id: UUID,
    asset_id: UUID,
    payload: dict[str, Any] = Body(...),
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        raw_vid = payload.get("variant_id")
        asset = assign_media_variant(
            db,
            entry_id=entry_id,
            asset_id=asset_id,
            variant_id=UUID(str(raw_vid)) if raw_vid else None,
            actor_id=actor_id,
        )
        return {"id": str(asset.id), "variant_id": str(asset.variant_id) if asset.variant_id else None}
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)


@router.delete("/entries/{entry_id}/media/{asset_id}")
def remove_media_endpoint(
    entry_id: UUID,
    asset_id: UUID,
    actor_id: str = Depends(_resolve_verified_actor),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        assets = remove_media_asset(db, entry_id=entry_id, asset_id=asset_id, actor_id=actor_id)
        return {
            "media": [
                {"id": str(a.id), "asset_role": a.asset_role, "sort_order": a.sort_order}
                for a in assets
            ]
        }
    except CatalogueError as exc:
        raise _handle_catalogue_error(exc)
