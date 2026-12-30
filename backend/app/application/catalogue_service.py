"""Unified Catalogue V1 application service (VC-03A/B/C).

Reuses existing PostgreSQL ORM models and `ProductionVisualAssetStorage`.
Enforces:
- D1: authoritative M3 knowledge eligibility (never mutates M3 corpus).
- D3: accountable audit trail from authenticated operator actor.
- D4: configurable 14-day manual offer freshness TTL.
- Atomic publish gate: rights, required fields, media readiness, valid refs.
- Optimistic concurrency (`expected_version`) preventing lost updates.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import io
from typing import Any, Optional
from uuid import UUID, uuid4

from PIL import Image, ImageOps

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.catalogue_contract import (
    ASSET_ROLES,
    BLOCKED_RIGHTS_STATUSES,
    CONTENT_FAMILIES,
    classify_offer_freshness,
    load_category_inventory,
    load_knowledge_eligibility_index,
    valid_category_pairs,
)
from app.infrastructure.db.models import (
    CatalogueAuditEvent,
    CatalogueEntry,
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
from app.infrastructure.external.local_visual_asset_storage import (
    _signature_content_type,
)

DEFAULT_MAX_VISUAL_BYTES = 15 * 1024 * 1024
APPEARANCE_VIEW_ROLES = frozenset({"front", "left", "right", "back", "neckline"})


class CatalogueError(Exception):
    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "CATALOGUE_ERROR",
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _record_audit(
    db: Session,
    *,
    actor_id: str,
    action: str,
    target_type: str,
    target_id: str,
    details: Optional[dict[str, Any]] = None,
) -> None:
    db.add(
        CatalogueAuditEvent(
            id=uuid4(),
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details_json=details or {},
            created_at=_utc_now(),
        )
    )


def _snapshot_entry(entry: CatalogueEntry) -> dict[str, Any]:
    return {
        "id": str(entry.id),
        "collection_code": entry.collection_code,
        "content_family": entry.content_family,
        "primary_category": entry.primary_category,
        "primary_subcategory": entry.primary_subcategory,
        "secondary_tags": list(entry.secondary_tags or []),
        "title": entry.title,
        "subtitle": entry.subtitle,
        "short_description": entry.short_description,
        "surface_targets": list(entry.surface_targets or []),
        "source_layer": entry.source_layer,
        "review_status": entry.review_status,
        "publication_status": entry.publication_status,
        "version": entry.version,
        "extension_payload": dict(entry.extension_payload or {}),
    }


def _record_revision(
    db: Session,
    *,
    entry: CatalogueEntry,
    actor_id: str,
    action: str,
    diff_summary: str,
) -> None:
    db.add(
        CatalogueRevision(
            id=uuid4(),
            entry_id=entry.id,
            version=entry.version,
            action=action,
            actor_id=actor_id,
            diff_summary=diff_summary,
            snapshot_json=_snapshot_entry(entry),
            created_at=_utc_now(),
        )
    )


def _check_concurrency(entry: CatalogueEntry, expected_version: Optional[int]) -> None:
    if expected_version is not None and entry.version != expected_version:
        raise CatalogueError(
            f"Version conflict: expected {expected_version}, current {entry.version}.",
            status_code=409,
            code="VERSION_CONFLICT",
            details={"expected_version": expected_version, "current_version": entry.version},
        )


def validate_entry_payload(
    db: Session,
    entry: CatalogueEntry,
    *,
    for_publish: bool = False,
) -> list[dict[str, str]]:
    """Return structured validation errors for Admin Studio & publish gate."""
    errors: list[dict[str, str]] = []
    if entry.content_family not in CONTENT_FAMILIES:
        errors.append({"field": "content_family", "message": "Invalid content family."})
    if (entry.primary_category, entry.primary_subcategory) not in valid_category_pairs():
        errors.append(
            {
                "field": "primary_subcategory",
                "message": f"Invalid pair: {entry.primary_category} / {entry.primary_subcategory}.",
            }
        )
    if not entry.title or len(entry.title.strip()) < 3:
        errors.append({"field": "title", "message": "Title must be at least 3 characters."})
    if not entry.short_description or len(entry.short_description.strip()) < 10:
        errors.append(
            {
                "field": "short_description",
                "message": "Short description must be at least 10 characters.",
            }
        )

    ext = entry.extension_payload or {}
    if entry.content_family == "A":
        if not ext.get("prod_brand") and not entry.target_product_id:
            errors.append({"field": "prod_brand", "message": "Brand is required for Family A products."})
    if entry.content_family == "B" and entry.primary_subcategory == "Color palettes":
        swatches = ext.get("app_palette_hex_swatches") or []
        if not isinstance(swatches, list) or len(swatches) < 3:
            errors.append(
                {"field": "app_palette_hex_swatches", "message": "Color palettes require at least 3 hex swatches."}
            )
    if entry.content_family == "E":
        if not ext.get("trd_scope"):
            errors.append({"field": "trd_scope", "message": "Trend scope is required for Family E."})
        if not ext.get("trd_season_window"):
            errors.append({"field": "trd_season_window", "message": "Season window is required for Family E."})
        citations = ext.get("trd_source_citations") or []
        if not citations:
            errors.append({"field": "trd_source_citations", "message": "At least 1 verifiable source citation is required."})

    # Media rights gate
    assets = db.execute(
        select(VisualAssetRow).where(VisualAssetRow.catalogue_entry_id == entry.id)
    ).scalars().all()
    if for_publish:
        if entry.content_family in ("A", "B", "C") and not assets:
            errors.append({"field": "media", "message": "At least 1 authorized image is required before publishing."})
        for asset in assets:
            prov = db.execute(
                select(VisualProvenance).where(VisualProvenance.visual_item_id == asset.visual_item_id)
            ).scalar_one_or_none()
            if prov is None:
                errors.append({"field": "media_rights", "message": f"Missing provenance record for asset {asset.id}."})
            elif prov.rights_status.strip().lower() != "approved_for_public" or not prov.license_label or not prov.source_page_url:
                errors.append(
                    {
                        "field": "media_rights",
                        "message": f"Asset {asset.id} has unapproved or incomplete rights ({prov.rights_status}).",
                    }
                )
            if asset.storage_status != "available":
                errors.append(
                    {
                        "field": "media_storage",
                        "message": f"Asset {asset.id} storage is not available ({asset.storage_status}).",
                    }
                )

    # Family C component gate
    if for_publish and entry.content_family == "C":
        comps = db.execute(
            select(LookComponent).where(LookComponent.look_entry_id == entry.id)
        ).scalars().all()
        if len(comps) < 2:
            errors.append({"field": "look_components", "message": "Composite looks require at least 2 component slots."})
        for comp in comps:
            if comp.is_required and comp.component_entry_id is None and not comp.placeholder_label:
                errors.append(
                    {"field": "look_components", "message": f"Required slot '{comp.slot_name}' has no component."}
                )
            if comp.component_entry_id is not None:
                linked = db.get(CatalogueEntry, comp.component_entry_id)
                if linked is None or linked.review_status == "rejected":
                    errors.append(
                        {"field": "look_components", "message": f"Slot '{comp.slot_name}' references a missing or rejected entry."}
                    )

    # M3 mapping existence check (D1: never blocks on draft status; only unknown doc_id)
    k_index = load_knowledge_eligibility_index()
    mappings = db.execute(
        select(CatalogueKnowledgeMapping).where(CatalogueKnowledgeMapping.entry_id == entry.id)
    ).scalars().all()
    if k_index:
        for m in mappings:
            if m.canonical_doc_id not in k_index:
                errors.append(
                    {"field": "canonical_doc_ids", "message": f"Unknown M3 doc_id: {m.canonical_doc_id}."}
                )
    return errors


def _serialize_offer(
    offer: RetailerOffer,
    retailer: Optional[Retailer],
    *,
    recent_hours: int = 24,
    max_days: int = 14,
) -> dict[str, Any]:
    freshness = classify_offer_freshness(
        price=offer.price,
        last_checked_at=offer.last_checked_at,
        recent_hours=recent_hours,
        max_days=max_days,
    )
    return {
        "id": str(offer.id),
        "product_id": str(offer.product_id),
        "variant_id": str(offer.variant_id) if offer.variant_id else None,
        "retailer_id": str(offer.retailer_id),
        "retailer_slug": retailer.slug if retailer else None,
        "retailer_name": retailer.name if retailer else None,
        "product_url": offer.product_url,
        "affiliate_url": offer.affiliate_url,
        "price": float(offer.price) if offer.price is not None else None,
        "original_price": float(offer.original_price) if offer.original_price is not None else None,
        "currency": offer.currency,
        "availability": offer.availability,
        "in_stock": offer.in_stock,
        "is_active": offer.is_active,
        "last_checked_at": offer.last_checked_at.isoformat() if offer.last_checked_at else None,
        "live_availability_implied": False,
        **freshness,
    }


def has_rights_takedown(db: Session, entry: CatalogueEntry) -> bool:
    """True if entry or any attached asset provenance is blocked on rights/rejection."""
    if entry.review_status in ("rights_check_required", "rejected"):
        return True
    assets = db.execute(
        select(VisualAssetRow.visual_item_id).where(
            VisualAssetRow.catalogue_entry_id == entry.id
        )
    ).scalars().all()
    if not assets:
        return False
    provs = db.execute(
        select(VisualProvenance.rights_status).where(
            VisualProvenance.visual_item_id.in_(assets)
        )
    ).scalars().all()
    return any((rs or "").strip().lower() in BLOCKED_RIGHTS_STATUSES for rs in provs)


def is_entry_customer_eligible(db: Session, entry: CatalogueEntry) -> bool:
    """Authoritative eligibility check for customer read, media, and new saves."""
    if entry.review_status != "approved" or entry.publication_status != "published":
        return False
    assets = db.execute(
        select(VisualAssetRow).where(VisualAssetRow.catalogue_entry_id == entry.id)
    ).scalars().all()
    for asset in assets:
        if asset.storage_status != "available":
            return False
        prov = db.execute(
            select(VisualProvenance).where(
                VisualProvenance.visual_item_id == asset.visual_item_id
            )
        ).scalar_one_or_none()
        if prov is None or (prov.rights_status or "").strip().lower() != "approved_for_public":
            return False
    return True


def serialize_entry_detail(
    db: Session,
    entry: CatalogueEntry,
    *,
    customer_view: bool = False,
    recent_hours: int = 24,
    max_days: int = 14,
) -> dict[str, Any]:
    # Media assets (1:N ordered)
    asset_rows = db.execute(
        select(VisualAssetRow)
        .where(VisualAssetRow.catalogue_entry_id == entry.id)
        .order_by(VisualAssetRow.sort_order.asc(), VisualAssetRow.created_at.asc())
    ).scalars().all()
    media = []
    for a in asset_rows:
        prov = db.execute(
            select(VisualProvenance).where(VisualProvenance.visual_item_id == a.visual_item_id)
        ).scalar_one_or_none()
        if customer_view and (
            a.storage_status != "available"
            or prov is None
            or (prov.rights_status or "").strip().lower() != "approved_for_public"
        ):
            continue
        media.append(
            {
                "id": str(a.id),
                "visual_item_id": str(a.visual_item_id),
                "asset_role": a.asset_role,
                "view_role": a.view_role,
                "sort_order": a.sort_order,
                "pixel_width": a.pixel_width,
                "pixel_height": a.pixel_height,
                "alt_text": a.alt_text,
                "object_key": a.object_key if not customer_view else None,
                "thumbnail_key": a.thumbnail_key if not customer_view else None,
                "content_type": a.content_type,
                "byte_size": a.byte_size,
                "checksum_sha256": a.checksum_sha256,
                "storage_status": a.storage_status,
                "preview_url": f"/api/media/{a.id}/content?variant=thumbnail" if not customer_view else None,
                "original_url": f"/api/media/{a.id}/content?variant=original" if not customer_view else None,
                "url": f"/v1/catalogue/media/{a.id}/content?variant=original" if customer_view else None,
                "thumbnail_url": f"/v1/catalogue/media/{a.id}/content?variant=thumbnail" if customer_view else None,
                "collected_at": a.collected_at.isoformat() if a.collected_at else None,
                "provenance": (
                    {
                        "provider": prov.provider,
                        "source_page_url": prov.source_page_url if not customer_view else None,
                        "license_label": prov.license_label,
                        "license_source_url": prov.license_source_url if not customer_view else None,
                        "attribution_text": prov.attribution_text,
                        "rights_status": prov.rights_status,
                        "rights_notes": prov.rights_notes if not customer_view else None,
                    }
                    if prov
                    else None
                ),
            }
        )

    # Variants & offers (Family A)
    variants: list[dict[str, Any]] = []
    offers: list[dict[str, Any]] = []
    if entry.target_product_id:
        v_rows = db.execute(
            select(ProductVariant).where(ProductVariant.product_id == entry.target_product_id)
        ).scalars().all()
        variants = [
            {
                "id": str(v.id),
                "sku": v.sku,
                "gtin": v.gtin,
                "size": v.size,
                "color": v.color,
                "attributes": v.attributes or {},
            }
            for v in v_rows
        ]
        o_rows = db.execute(
            select(RetailerOffer, Retailer)
            .join(Retailer, Retailer.id == RetailerOffer.retailer_id)
            .where(RetailerOffer.product_id == entry.target_product_id)
        ).all()
        for off, ret in o_rows:
            ser = _serialize_offer(off, ret, recent_hours=recent_hours, max_days=max_days)
            if customer_view and (not off.is_active or ser["freshness_status"] in ("stale", "unverified")):
                continue
            offers.append(ser)

    # Knowledge mappings with D1 authoritative eligibility
    k_index = load_knowledge_eligibility_index()
    m_rows = db.execute(
        select(CatalogueKnowledgeMapping).where(CatalogueKnowledgeMapping.entry_id == entry.id)
    ).scalars().all()
    knowledge_mappings = []
    for m in m_rows:
        info = k_index.get(m.canonical_doc_id)
        eligible = bool(info.customer_eligible) if info else False
        if customer_view and not eligible:
            # D1: Withhold ineligible/draft knowledge from customer claims without blocking entry
            continue
        knowledge_mappings.append(
            {
                "id": str(m.id),
                "canonical_doc_id": m.canonical_doc_id,
                "mapping_role": m.mapping_role,
                "notes": m.notes if not customer_view else None,
                "label": info.label if info else m.canonical_doc_id,
                "effective_status": info.effective_status if info else "unknown",
                "customer_eligible": eligible,
                "source_layer": info.source_layer if info else "unknown",
            }
        )

    # Look components (Family C)
    c_rows = db.execute(
        select(LookComponent)
        .where(LookComponent.look_entry_id == entry.id)
        .order_by(LookComponent.sort_order.asc())
    ).scalars().all()
    look_components = []
    for c in c_rows:
        comp_entry = db.get(CatalogueEntry, c.component_entry_id) if c.component_entry_id else None
        look_components.append(
            {
                "id": str(c.id),
                "slot_name": c.slot_name,
                "component_entry_id": str(c.component_entry_id) if c.component_entry_id else None,
                "component_collection_code": comp_entry.collection_code if comp_entry else None,
                "component_title": comp_entry.title if comp_entry else c.placeholder_label,
                "is_required": c.is_required,
                "sort_order": c.sort_order,
                "placeholder_label": c.placeholder_label,
            }
        )

    return {
        **_snapshot_entry(entry),
        "target_product_id": str(entry.target_product_id) if entry.target_product_id else None,
        "target_visual_item_id": str(entry.target_visual_item_id) if entry.target_visual_item_id else None,
        "target_look_code": entry.target_look_code,
        "created_by": entry.created_by if not customer_view else None,
        "updated_by": entry.updated_by if not customer_view else None,
        "reviewed_by": entry.reviewed_by if not customer_view else None,
        "reviewed_at": entry.reviewed_at.isoformat() if entry.reviewed_at else None,
        "published_at": entry.published_at.isoformat() if entry.published_at else None,
        "unpublished_at": entry.unpublished_at.isoformat() if entry.unpublished_at else None,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
        "updated_at": entry.updated_at.isoformat() if entry.updated_at else None,
        "media": media,
        "variants": variants,
        "offers": offers,
        "knowledge_mappings": knowledge_mappings,
        "look_components": look_components,
        "personalized_suitability": None,  # Never manually entered; computed by M4 runtime
        "demand_signal_available": False,  # Preserves DEMAND_SIGNAL_AVAILABLE = False
    }


def create_draft_entry(
    db: Session,
    *,
    payload: dict[str, Any],
    actor_id: str,
    import_batch_id: Optional[UUID] = None,
) -> CatalogueEntry:
    code = str(payload.get("collection_code") or "").strip().upper()
    if not code:
        raise CatalogueError("collection_code is required.", status_code=422, code="VALIDATION_ERROR")
    existing = db.execute(
        select(CatalogueEntry).where(CatalogueEntry.collection_code == code)
    ).scalar_one_or_none()
    if existing is not None:
        raise CatalogueError(
            f"Collection code '{code}' already exists.",
            status_code=409,
            code="DUPLICATE_COLLECTION_CODE",
        )

    family = str(payload.get("content_family") or "").strip().upper()
    if family not in CONTENT_FAMILIES:
        raise CatalogueError("content_family must be one of A, B, C, D, E.", status_code=422, code="VALIDATION_ERROR")
    cat = str(payload.get("primary_category") or "").strip()
    subcat = str(payload.get("primary_subcategory") or "").strip()
    if (cat, subcat) not in valid_category_pairs():
        raise CatalogueError(
            f"Invalid category/subcategory pair: {cat} / {subcat}.",
            status_code=422,
            code="VALIDATION_ERROR",
        )

    now = _utc_now()
    ext = dict(payload.get("extension_payload") or {})
    product_id: Optional[UUID] = None
    if family == "A":
        # Create linked reusable Product row; never merge across brands.
        prod = Product(
            id=uuid4(),
            title=str(payload.get("title") or "").strip(),
            brand=str(ext.get("prod_brand") or "Unknown").strip() or "Unknown",
            category=cat,
            subcategory=subcat,
            attributes=dict(ext),
            availability=False,
            image_urls=[],
            first_seen_at=now,
            last_verified_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(prod)
        db.flush()
        product_id = prod.id

    entry = CatalogueEntry(
        id=uuid4(),
        collection_code=code,
        content_family=family,
        primary_category=cat,
        primary_subcategory=subcat,
        secondary_tags=list(dict.fromkeys(str(t).strip().lower() for t in (payload.get("secondary_tags") or []) if str(t).strip())),
        title=str(payload.get("title") or "").strip(),
        subtitle=str(payload.get("subtitle")).strip() if payload.get("subtitle") else None,
        short_description=str(payload.get("short_description") or "").strip(),
        surface_targets=list(payload.get("surface_targets") or ["discover"]),
        source_layer=str(payload.get("source_layer") or "editorial_judgment"),
        review_status="pending_review",
        publication_status="not_published",
        version=1,
        extension_payload=ext,
        target_product_id=product_id,
        import_batch_id=import_batch_id,
        created_by=actor_id,
        updated_by=actor_id,
        created_at=now,
        updated_at=now,
    )
    db.add(entry)
    db.flush()
    _record_revision(db, entry=entry, actor_id=actor_id, action="create_draft", diff_summary="Initial draft created")
    _record_audit(db, actor_id=actor_id, action="create_draft", target_type="catalogue_entry", target_id=str(entry.id), details={"collection_code": code})
    db.commit()
    db.refresh(entry)
    return entry


def update_entry(
    db: Session,
    *,
    entry_id: UUID,
    payload: dict[str, Any],
    actor_id: str,
    expected_version: Optional[int] = None,
) -> CatalogueEntry:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    _check_concurrency(entry, expected_version)

    changed: list[str] = []
    for field in ("title", "subtitle", "short_description", "source_layer", "primary_category", "primary_subcategory"):
        if field in payload and payload[field] != getattr(entry, field):
            setattr(entry, field, payload[field])
            changed.append(field)
    if "secondary_tags" in payload:
        entry.secondary_tags = list(dict.fromkeys(str(t).strip().lower() for t in (payload["secondary_tags"] or []) if str(t).strip()))
        changed.append("secondary_tags")
    if "surface_targets" in payload:
        entry.surface_targets = list(payload["surface_targets"] or ["discover"])
        changed.append("surface_targets")
    if "extension_payload" in payload:
        merged = dict(entry.extension_payload or {})
        merged.update(payload["extension_payload"] or {})
        entry.extension_payload = merged
        changed.append("extension_payload")

    if (entry.primary_category, entry.primary_subcategory) not in valid_category_pairs():
        raise CatalogueError("Invalid category/subcategory pair.", status_code=422, code="VALIDATION_ERROR")

    if entry.target_product_id:
        prod = db.get(Product, entry.target_product_id)
        if prod is not None:
            prod.title = entry.title
            prod.category = entry.primary_category
            prod.subcategory = entry.primary_subcategory
            ext = entry.extension_payload or {}
            if ext.get("prod_brand"):
                prod.brand = str(ext["prod_brand"]).strip()
            prod.attributes = dict(ext)

    entry.version += 1
    entry.updated_by = actor_id
    entry.updated_at = _utc_now()
    _record_revision(db, entry=entry, actor_id=actor_id, action="update", diff_summary=f"Updated: {', '.join(changed) or 'no-op'}")
    _record_audit(db, actor_id=actor_id, action="update", target_type="catalogue_entry", target_id=str(entry.id), details={"fields": changed, "version": entry.version})
    db.commit()
    db.refresh(entry)
    return entry


def submit_for_review(db: Session, *, entry_id: UUID, actor_id: str) -> CatalogueEntry:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    errs = validate_entry_payload(db, entry, for_publish=False)
    if errs:
        raise CatalogueError("Validation failed.", status_code=422, code="VALIDATION_ERROR", details={"errors": errs})
    entry.review_status = "pending_review"
    entry.version += 1
    entry.updated_by = actor_id
    _record_revision(db, entry=entry, actor_id=actor_id, action="submit_review", diff_summary="Submitted for review")
    _record_audit(db, actor_id=actor_id, action="submit_review", target_type="catalogue_entry", target_id=str(entry.id))
    db.commit()
    db.refresh(entry)
    return entry


def record_review_outcome(
    db: Session,
    *,
    entry_id: UUID,
    decision: str,
    notes: Optional[str],
    actor_id: str,
) -> CatalogueEntry:
    if decision not in ("approved", "rejected", "rights_check_required"):
        raise CatalogueError("Invalid review decision.", status_code=422, code="VALIDATION_ERROR")
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    entry.review_status = decision
    entry.reviewed_by = actor_id
    entry.reviewed_at = _utc_now()
    if decision in ("rejected", "rights_check_required") and entry.publication_status == "published":
        entry.publication_status = "unpublished"
        entry.unpublished_at = _utc_now()
    entry.version += 1
    entry.updated_by = actor_id
    _record_revision(db, entry=entry, actor_id=actor_id, action=f"review:{decision}", diff_summary=notes or decision)
    _record_audit(db, actor_id=actor_id, action=f"review:{decision}", target_type="catalogue_entry", target_id=str(entry.id), details={"notes": notes})
    db.commit()
    db.refresh(entry)
    return entry


def publish_entry(db: Session, *, entry_id: UUID, actor_id: str) -> CatalogueEntry:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    if entry.review_status != "approved":
        raise CatalogueError(
            f"Entry must be approved before publishing (current: {entry.review_status}).",
            status_code=409,
            code="INVALID_LIFECYCLE_TRANSITION",
        )
    errs = validate_entry_payload(db, entry, for_publish=True)
    if errs:
        raise CatalogueError(
            "Entry failed atomic publish checks.",
            status_code=422,
            code="PUBLISH_GATE_FAILED",
            details={"errors": errs},
        )
    now = _utc_now()
    entry.publication_status = "published"
    entry.published_at = now
    entry.version += 1
    entry.updated_by = actor_id
    if entry.target_visual_item_id:
        vi = db.get(VisualItem, entry.target_visual_item_id)
        if vi:
            vi.review_status = "approved"
            vi.publication_status = "published"
    _record_revision(db, entry=entry, actor_id=actor_id, action="publish", diff_summary="Published to customer catalogue")
    _record_audit(db, actor_id=actor_id, action="publish", target_type="catalogue_entry", target_id=str(entry.id))
    db.commit()
    db.refresh(entry)
    return entry


def unpublish_entry(db: Session, *, entry_id: UUID, actor_id: str, reason: Optional[str] = None) -> CatalogueEntry:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    entry.publication_status = "unpublished"
    entry.unpublished_at = _utc_now()
    entry.version += 1
    entry.updated_by = actor_id
    if entry.target_visual_item_id:
        vi = db.get(VisualItem, entry.target_visual_item_id)
        if vi:
            vi.publication_status = "unpublished"
    _record_revision(db, entry=entry, actor_id=actor_id, action="unpublish", diff_summary=reason or "Unpublished")
    _record_audit(db, actor_id=actor_id, action="unpublish", target_type="catalogue_entry", target_id=str(entry.id), details={"reason": reason})
    db.commit()
    db.refresh(entry)
    return entry


def archive_entry(db: Session, *, entry_id: UUID, actor_id: str, reason: Optional[str] = None) -> CatalogueEntry:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    entry.publication_status = "archived"
    entry.unpublished_at = _utc_now()
    entry.version += 1
    entry.updated_by = actor_id
    _record_revision(db, entry=entry, actor_id=actor_id, action="archive", diff_summary=reason or "Archived")
    _record_audit(db, actor_id=actor_id, action="archive", target_type="catalogue_entry", target_id=str(entry.id), details={"reason": reason})
    db.commit()
    db.refresh(entry)
    return entry


def add_variant(
    db: Session,
    *,
    entry_id: UUID,
    payload: dict[str, Any],
    actor_id: str,
) -> ProductVariant:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None or entry.target_product_id is None:
        raise CatalogueError("Variants require a Family A product entry.", status_code=422, code="VALIDATION_ERROR")
    now = _utc_now()
    variant = ProductVariant(
        id=uuid4(),
        product_id=entry.target_product_id,
        sku=payload.get("sku"),
        gtin=payload.get("gtin"),
        size=payload.get("size"),
        color=payload.get("color"),
        attributes=dict(payload.get("attributes") or {}),
        created_at=now,
        updated_at=now,
    )
    db.add(variant)
    db.flush()
    _record_audit(db, actor_id=actor_id, action="add_variant", target_type="catalogue_entry", target_id=str(entry.id), details={"variant_id": str(variant.id)})
    db.commit()
    db.refresh(variant)
    return variant


def add_offer(
    db: Session,
    *,
    entry_id: UUID,
    payload: dict[str, Any],
    actor_id: str,
) -> RetailerOffer:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None or entry.target_product_id is None:
        raise CatalogueError("Offers require a Family A product entry.", status_code=422, code="VALIDATION_ERROR")
    slug = str(payload.get("retailer_slug") or "").strip().lower()
    if not slug:
        raise CatalogueError("retailer_slug is required.", status_code=422, code="VALIDATION_ERROR")
    retailer = db.execute(select(Retailer).where(Retailer.slug == slug)).scalar_one_or_none()
    now = _utc_now()
    if retailer is None:
        retailer = Retailer(
            id=uuid4(),
            slug=slug,
            name=str(payload.get("retailer_name") or slug.title()),
            domain=str(payload.get("retailer_domain") or f"{slug}.example"),
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        db.add(retailer)
        db.flush()

    variant_id = UUID(str(payload["variant_id"])) if payload.get("variant_id") else None
    if variant_id is not None:
        var = db.get(ProductVariant, variant_id)
        if var is None or var.product_id != entry.target_product_id:
            raise CatalogueError("variant_id does not belong to this product.", status_code=422, code="VALIDATION_ERROR")

    price = Decimal(str(payload["price"])) if payload.get("price") is not None else None
    orig_price = Decimal(str(payload["original_price"])) if payload.get("original_price") is not None else None
    checked_raw = payload.get("last_checked_at")
    last_checked = (
        datetime.fromisoformat(str(checked_raw).replace("Z", "+00:00"))
        if checked_raw
        else None
    )
    offer = RetailerOffer(
        id=uuid4(),
        product_id=entry.target_product_id,
        retailer_id=retailer.id,
        variant_id=variant_id,
        source_product_id=str(payload.get("source_product_id") or f"{entry.collection_code}:{slug}:{uuid4().hex[:8]}"),
        product_url=str(payload.get("product_url") or ""),
        affiliate_url=payload.get("affiliate_url"),
        price=price,
        original_price=orig_price,
        currency=str(payload.get("currency") or "INR"),
        availability=bool(payload.get("in_stock", True)),
        in_stock=bool(payload.get("in_stock", True)),
        last_checked_at=last_checked,
        is_active=bool(payload.get("is_active", True)),
        created_at=now,
        updated_at=now,
    )
    db.add(offer)
    db.flush()
    if price is not None:
        db.add(
            OfferPriceHistory(
                id=uuid4(),
                offer_id=offer.id,
                price=price,
                currency=offer.currency,
                availability=offer.in_stock,
                observed_at=last_checked or now,
            )
        )
    _record_audit(db, actor_id=actor_id, action="add_offer", target_type="catalogue_entry", target_id=str(entry.id), details={"offer_id": str(offer.id), "retailer": slug})
    db.commit()
    db.refresh(offer)
    return offer


def add_knowledge_mapping(
    db: Session,
    *,
    entry_id: UUID,
    canonical_doc_id: str,
    mapping_role: str = "primary",
    notes: Optional[str] = None,
    actor_id: str,
) -> CatalogueKnowledgeMapping:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    k_index = load_knowledge_eligibility_index()
    if k_index and canonical_doc_id not in k_index:
        raise CatalogueError(f"Unknown M3 doc_id: {canonical_doc_id}", status_code=422, code="UNKNOWN_M3_ENTITY")
    existing = db.execute(
        select(CatalogueKnowledgeMapping).where(
            CatalogueKnowledgeMapping.entry_id == entry_id,
            CatalogueKnowledgeMapping.canonical_doc_id == canonical_doc_id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    mapping = CatalogueKnowledgeMapping(
        id=uuid4(),
        entry_id=entry_id,
        canonical_doc_id=canonical_doc_id,
        mapping_role=mapping_role,
        notes=notes,
        created_by=actor_id,
        created_at=_utc_now(),
    )
    db.add(mapping)
    _record_audit(db, actor_id=actor_id, action="map_knowledge", target_type="catalogue_entry", target_id=str(entry.id), details={"doc_id": canonical_doc_id})
    db.commit()
    db.refresh(mapping)
    return mapping


def set_look_components(
    db: Session,
    *,
    entry_id: UUID,
    components: list[dict[str, Any]],
    actor_id: str,
) -> list[LookComponent]:
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None or entry.content_family != "C":
        raise CatalogueError("Components require a Family C entry.", status_code=422, code="VALIDATION_ERROR")
    db.execute(
        LookComponent.__table__.delete().where(LookComponent.look_entry_id == entry_id)
    )
    created: list[LookComponent] = []
    for idx, comp in enumerate(components):
        comp_id: Optional[UUID] = None
        if comp.get("component_entry_id"):
            comp_id = UUID(str(comp["component_entry_id"]))
        elif comp.get("component_collection_code"):
            found = db.execute(
                select(CatalogueEntry).where(CatalogueEntry.collection_code == comp["component_collection_code"])
            ).scalar_one_or_none()
            if found:
                comp_id = found.id
        lc = LookComponent(
            id=uuid4(),
            look_entry_id=entry_id,
            component_entry_id=comp_id,
            slot_name=str(comp.get("slot_name") or f"slot_{idx+1}"),
            is_required=bool(comp.get("is_required", True)),
            sort_order=int(comp.get("sort_order", idx)),
            placeholder_label=comp.get("placeholder_label"),
            created_at=_utc_now(),
        )
        db.add(lc)
        created.append(lc)
    _record_audit(db, actor_id=actor_id, action="set_look_components", target_type="catalogue_entry", target_id=str(entry.id), details={"count": len(created)})
    db.commit()
    return created


def _generate_thumbnail_webp(data: bytes, max_edge: int = 480) -> Optional[bytes]:
    """Generate a safe aspect-preserving WebP thumbnail matching transcoder limits."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            img.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            img.save(out, format="WEBP", quality=82)
            return out.getvalue()
    except Exception:
        return None


def get_default_catalogue_visual_storage():
    """Return ProductionVisualAssetStorage backed by configured R2 or isolated local storage.

    Reuses `get_default_storage_adapter(settings)` (`CloudflareR2StorageAdapter`)
    when `MEDIA_STORAGE_PROVIDER=r2` and `R2_BUCKET_NAME` is configured; otherwise falls
    back to `LocalCatalogueObjectStorage` strictly for isolated local/dev tests.
    """
    from app.config.settings import get_settings
    from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
    from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage
    from app.infrastructure.external.storage import get_default_storage_adapter

    settings = get_settings()
    provider = (getattr(settings, "media_storage_provider", "") or "").strip().lower()
    if provider == "r2" and getattr(settings, "r2_bucket_name", None):
        return ProductionVisualAssetStorage(get_default_storage_adapter(settings))
    return ProductionVisualAssetStorage(LocalCatalogueObjectStorage())


async def set_primary_media_asset(
    db: Session,
    *,
    entry_id: UUID,
    asset_id: UUID,
    actor_id: str,
) -> list[VisualAssetRow]:
    """Promote one asset to primary (`sort_order=0`, `asset_role='primary'`)."""
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    assets = db.execute(
        select(VisualAssetRow)
        .where(VisualAssetRow.catalogue_entry_id == entry_id)
        .order_by(VisualAssetRow.sort_order.asc(), VisualAssetRow.created_at.asc())
    ).scalars().all()
    target = next((a for a in assets if a.id == asset_id), None)
    if target is None:
        raise CatalogueError("Media asset not found for this entry.", status_code=404, code="NOT_FOUND")

    order = 1
    for a in assets:
        if a.id == asset_id:
            a.asset_role = "primary"
            a.sort_order = 0
        else:
            if a.asset_role == "primary":
                a.asset_role = "detail"
            a.sort_order = order
            order += 1
    _record_audit(
        db,
        actor_id=actor_id,
        action="set_primary_media",
        target_type="catalogue_entry",
        target_id=str(entry.id),
        details={"asset_id": str(asset_id)},
    )
    db.commit()
    return sorted(assets, key=lambda a: a.sort_order)


async def get_media_content(
    db: Session,
    *,
    asset_id: UUID,
    variant: str = "original",
    customer_only: bool = False,
    storage: Any = None,
) -> tuple[bytes, str]:
    """Retrieve stored image bytes (original or thumbnail) with strict publish gate."""
    asset = db.get(VisualAssetRow, asset_id)
    if asset is None or asset.storage_status != "available":
        raise CatalogueError("Media asset not found.", status_code=404, code="NOT_FOUND")
    if customer_only:
        if asset.catalogue_entry_id is None:
            raise CatalogueError("Media asset not published.", status_code=404, code="NOT_FOUND")
        entry = db.get(CatalogueEntry, asset.catalogue_entry_id)
        if (
            entry is None
            or entry.review_status != "approved"
            or entry.publication_status != "published"
        ):
            raise CatalogueError("Media asset not published.", status_code=404, code="NOT_FOUND")
        prov = db.execute(
            select(VisualProvenance).where(VisualProvenance.visual_item_id == asset.visual_item_id)
        ).scalar_one_or_none()
        if prov is None or prov.rights_status.strip().lower() != "approved_for_public":
            raise CatalogueError("Media asset rights not approved.", status_code=404, code="NOT_FOUND")

    key = asset.thumbnail_key if (variant == "thumbnail" and asset.thumbnail_key) else asset.object_key
    ct = "image/webp" if (variant == "thumbnail" and asset.thumbnail_key and key.endswith(".webp")) else asset.content_type
    if not key:
        raise CatalogueError("Media object key missing.", status_code=404, code="NOT_FOUND")
    active_storage = storage or get_default_catalogue_visual_storage()
    try:
        data = await active_storage._storage.read_object(key, max_bytes=DEFAULT_MAX_VISUAL_BYTES)
    except Exception as exc:
        raise CatalogueError(f"Stored media unavailable: {exc}", status_code=404, code="NOT_FOUND")
    return data, ct


async def attach_media_asset(
    db: Session,
    *,
    entry_id: UUID,
    data: bytes,
    content_type: str,
    asset_role: str = "primary",
    sort_order: int = 0,
    alt_text: Optional[str] = None,
    provider: str,
    source_page_url: str,
    license_label: str,
    license_source_url: str,
    attribution_text: str,
    rights_status: str,
    view_role: Optional[str] = None,
    rights_notes: Optional[str] = None,
    actor_id: str,
    storage: Any = None,
) -> VisualAssetRow:
    """Validate, SHA-256 deduplicate, store original + thumbnail via ProductionVisualAssetStorage, and persist."""
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    if asset_role not in ASSET_ROLES:
        raise CatalogueError(f"Invalid asset_role: {asset_role}.", status_code=422, code="VALIDATION_ERROR")
    if view_role is not None and view_role not in APPEARANCE_VIEW_ROLES:
        raise CatalogueError(f"Invalid view_role: {view_role}.", status_code=422, code="VALIDATION_ERROR")
    if not data or len(data) > DEFAULT_MAX_VISUAL_BYTES:
        raise CatalogueError("Image must be non-empty and <= 15 MB.", status_code=422, code="INVALID_MEDIA")
    detected_ct = _signature_content_type(data)
    if detected_ct is None or detected_ct != content_type.strip().lower():
        raise CatalogueError("Unsupported or mismatched image content type/signature.", status_code=422, code="INVALID_MEDIA")
    try:
        with Image.open(io.BytesIO(data)) as image:
            pixel_width, pixel_height = image.size
            image.verify()
    except Exception as exc:
        raise CatalogueError("Image content is corrupt or unsupported.", status_code=422, code="INVALID_MEDIA") from exc

    checksum = hashlib.sha256(data).hexdigest()
    now = _utc_now()
    dup = db.execute(
        select(VisualAssetRow).where(
            VisualAssetRow.catalogue_entry_id == entry.id,
            VisualAssetRow.checksum_sha256 == checksum,
        )
    ).scalar_one_or_none()
    if dup is not None:
        raise CatalogueError(
            "Duplicate image (SHA-256 already attached to this entry).",
            status_code=409,
            code="DUPLICATE_MEDIA",
            details={"checksum_sha256": checksum, "existing_asset_id": str(dup.id)},
        )

    asset_key_id = f"{entry.collection_code.lower()}-{asset_role}-{checksum[:10]}"
    active_storage = storage or get_default_catalogue_visual_storage()
    object_key: Optional[str] = None
    thumbnail_key: Optional[str] = None
    storage_status = "available"
    try:
        uploaded = await active_storage.upload_bytes(
            provider=provider.strip().lower(),
            provider_asset_id=asset_key_id,
            data=data,
            content_type=detected_ct,
            expected_checksum_sha256=checksum,
            variant="original",
        )
        object_key = uploaded.object_key
        thumb_bytes = _generate_thumbnail_webp(data)
        if thumb_bytes:
            thumb_uploaded = await active_storage.upload_bytes(
                provider=provider.strip().lower(),
                provider_asset_id=asset_key_id,
                data=thumb_bytes,
                content_type="image/webp",
                variant="thumbnail",
            )
            thumbnail_key = thumb_uploaded.object_key
    except Exception as exc:
        storage_status = "failed"
        raise CatalogueError(
            f"Media storage failed; refusing to persist broken publishable asset: {exc}",
            status_code=503,
            code="MEDIA_STORAGE_FAILED",
        )

    vi = VisualItem(
        id=uuid4(),
        provider=provider.strip().lower(),
        provider_asset_id=asset_key_id,
        title=entry.title,
        categories=[entry.primary_category.lower()],
        tags=list(entry.secondary_tags or []),
        creator=provider.strip(),
        quality_score=80,
        review_status="approved" if rights_status == "approved_for_public" else "rights_check_required",
        publication_status="not_published",
        created_at=now,
        updated_at=now,
    )
    db.add(vi)
    db.flush()
    if entry.target_visual_item_id is None:
        entry.target_visual_item_id = vi.id

    asset = VisualAssetRow(
        id=uuid4(),
        visual_item_id=vi.id,
        catalogue_entry_id=entry.id,
        asset_role=asset_role,
        sort_order=sort_order,
        alt_text=alt_text,
        view_role=view_role,
        pixel_width=pixel_width,
        pixel_height=pixel_height,
        collected_at=now,
        object_key=object_key,
        thumbnail_key=thumbnail_key,
        content_type=detected_ct,
        byte_size=len(data),
        checksum_sha256=checksum,
        storage_status=storage_status,
        created_at=now,
        updated_at=now,
    )
    db.add(asset)
    db.add(
        VisualProvenance(
            id=uuid4(),
            visual_item_id=vi.id,
            source_page_url=source_page_url,
            provider=provider.strip().lower(),
            license_label=license_label,
            license_source_url=license_source_url,
            attribution_text=attribution_text,
            rights_status=rights_status,
            rights_notes=rights_notes,
            reviewed_at=now if rights_status == "approved_for_public" else None,
            created_at=now,
            updated_at=now,
        )
    )
    _record_audit(db, actor_id=actor_id, action="attach_media", target_type="catalogue_entry", target_id=str(entry.id), details={"asset_role": asset_role, "checksum_sha256": checksum})
    db.commit()
    db.refresh(asset)
    return asset


def get_dashboard_analytics(db: Session) -> dict[str, Any]:
    entries = db.execute(select(CatalogueEntry)).scalars().all()
    by_family: dict[str, int] = {f: 0 for f in CONTENT_FAMILIES}
    by_pub: dict[str, int] = {}
    by_review: dict[str, int] = {}
    by_subcat: dict[str, int] = {}
    for e in entries:
        by_family[e.content_family] = by_family.get(e.content_family, 0) + 1
        by_pub[e.publication_status] = by_pub.get(e.publication_status, 0) + 1
        by_review[e.review_status] = by_review.get(e.review_status, 0) + 1
        by_subcat[e.primary_subcategory] = by_subcat.get(e.primary_subcategory, 0) + 1

    inv = load_category_inventory()
    targets = [
        {
            "domain": r["domain"],
            "primary_subcategory": r["primary_subcategory"],
            "content_family": r["content_family"],
            "proposed_target": r["proposed_target"],
            "first_100_target": r["first_100_target"],
            "collected_count": by_subcat.get(r["primary_subcategory"], 0),
        }
        for r in inv
    ]
    total_discovery_events = db.execute(select(func.count(DiscoveryEvent.id))).scalar() or 0
    total_feedback_events = db.execute(select(func.count(FeedbackEvents.id))).scalar() or 0
    total_audit_events = db.execute(select(func.count(CatalogueAuditEvent.id))).scalar() or 0
    return {
        "total_entries": len(entries),
        "target_final": sum(r["proposed_target"] for r in inv),
        "target_first_100": sum(r["first_100_target"] for r in inv),
        "by_family": by_family,
        "by_publication_status": by_pub,
        "by_review_status": by_review,
        "subcategory_progress": targets,
        "customer_events_count": int(total_discovery_events),
        "feedback_events_count": int(total_feedback_events),
        "audit_events_count": int(total_audit_events),
    }
