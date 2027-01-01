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
from pathlib import Path
from typing import Any, Optional
from uuid import UUID, uuid4

from PIL import Image, ImageOps

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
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
    Looks,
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


def _validate_target_look_code(db: Session, value: Any) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str) or not value or value != value.strip():
        raise CatalogueError(
            "target_look_code must be an exact existing look code.",
            status_code=422,
            code="INVALID_TARGET_LOOK_CODE",
        )
    if db.execute(select(Looks.code).where(Looks.code == value)).scalar_one_or_none() is None:
        raise CatalogueError(
            "target_look_code does not identify an existing look.",
            status_code=422,
            code="INVALID_TARGET_LOOK_CODE",
        )
    return value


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

    # AFC-03A: Amazon manual affiliate gate on publish (blocks only when ZERO eligible commercial offers remain)
    if for_publish and entry.content_family == "A" and entry.target_product_id is not None:
        o_rows = db.execute(
            select(RetailerOffer, Retailer)
            .join(Retailer, Retailer.id == RetailerOffer.retailer_id)
            .where(RetailerOffer.product_id == entry.target_product_id)
        ).all()
        if o_rows:
            ver_map = (
                (entry.extension_payload or {}).get("amazon_affiliate_verifications")
                if isinstance(entry.extension_payload, dict)
                else None
            ) or {}
            serialized_for_gate = [
                _serialize_offer(
                    off,
                    ret,
                    amazon_verification=ver_map.get(str(off.id)),
                )
                for off, ret in o_rows
                if off.is_active
            ]
            if serialized_for_gate and not any(s["customer_eligible"] for s in serialized_for_gate):
                errors.append({
                    "field": "offers",
                    "message": "No customer-eligible buying offer remains (verify Amazon affiliate link or add an authorized non-Amazon offer).",
                })
    return errors


def _amazon_ver_valid(offer: RetailerOffer, rec: Optional[dict[str, Any]]) -> bool:
    if not isinstance(rec, dict) or not rec.get("founder_confirmed"):
        return False
    return (
        rec.get("product_url") == offer.product_url
        and rec.get("affiliate_url") == offer.affiliate_url
        and (rec.get("variant_id") or None) == (str(offer.variant_id) if offer.variant_id else None)
    )


def _serialize_offer(
    offer: RetailerOffer,
    retailer: Optional[Retailer],
    *,
    recent_hours: int = 24,
    max_days: int = 14,
    amazon_verification: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    from app.config.settings import get_settings
    from app.domain.services.affiliate_verification import (
        is_amazon_retailer,
        verify_amazon_affiliate_link,
    )

    freshness = classify_offer_freshness(
        price=offer.price,
        last_checked_at=offer.last_checked_at,
        recent_hours=recent_hours,
        max_days=max_days,
    )
    slug = (retailer.slug if retailer else "").strip().lower()
    is_amz = is_amazon_retailer(slug, offer.product_url)
    settings = get_settings()
    server_tag = (settings.amazon_associate_tag or "").strip() or None
    mobile_app_approved = bool(
        settings.amazon_mobile_app_approved
        and (settings.amazon_mobile_app_approval_evidence_ref or "").strip()
    )
    if is_amz:
        valid_rec = _amazon_ver_valid(offer, amazon_verification)
        rec = amazon_verification if isinstance(amazon_verification, dict) else {}
        check = verify_amazon_affiliate_link(
            original_product_url=offer.product_url or "",
            affiliate_url=offer.affiliate_url,
            expected_tag=server_tag,
            require_server_tag=True,
            expected_variant_asin=rec.get("expected_variant_asin"),
            expanded_destination_url=rec.get("expanded_destination_url"),
            founder_confirmed=valid_rec,
            independent_destination_verified=bool(rec.get("independent_destination_verified")),
            mobile_app_approved=mobile_app_approved,
        )
        ver_status = check["status"]
        ver_reason = check["reason"]
        cust_eligible = bool(check["customer_eligible"])
        dest_ver_level = check["destination_verification_level"]
        buy_url = offer.affiliate_url if cust_eligible else None
    else:
        ver_status = "STANDARD_HTTPS"
        ver_reason = "Non-Amazon authorized buying link."
        cust_eligible = bool(offer.product_url and str(offer.product_url).startswith("https://"))
        dest_ver_level = "direct_url"
        buy_url = (offer.affiliate_url or offer.product_url) if cust_eligible else None

    return {
        "id": str(offer.id),
        "product_id": str(offer.product_id),
        "variant_id": str(offer.variant_id) if offer.variant_id else None,
        "retailer_id": str(offer.retailer_id),
        "retailer_slug": retailer.slug if retailer else None,
        "retailer_name": retailer.name if retailer else None,
        "product_url": offer.product_url,
        "affiliate_url": offer.affiliate_url,
        "buy_url": buy_url,
        "is_amazon": is_amz,
        "affiliate_verification_status": ver_status,
        "affiliate_verification_reason": ver_reason,
        "customer_eligible": cust_eligible,
        "destination_verification_level": dest_ver_level,
        "mobile_app_approved": mobile_app_approved if is_amz else None,
        "expanded_destination_url": (amazon_verification or {}).get("expanded_destination_url") if isinstance(amazon_verification, dict) else None,
        "founder_confirmed": bool(_amazon_ver_valid(offer, amazon_verification)) if is_amz else False,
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


def _is_provenance_public_eligible(prov: Optional[VisualProvenance]) -> bool:
    if prov is None:
        return False
    status = (prov.rights_status or "").strip().lower()
    if status == "approved_for_public":
        return True
    if status == "approved_for_public_attribution_required":
        return bool((prov.attribution_text or "").strip() and (prov.license_label or "").strip())
    return False


def _is_visual_eligibility_satisfied(entry: CatalogueEntry) -> bool:
    """Mandatory visual assessment gate for autonomous references (never bypassed if GPU unavailable)."""
    ext = entry.extension_payload if isinstance(entry.extension_payload, dict) else {}
    requires_gate = (
        ext.get("source_id") == "wikimedia_commons"
        or ext.get("requires_visual_eligibility") is True
    )
    if not requires_gate:
        return True
    va = ext.get("_visual_assessment")
    if not isinstance(va, dict):
        return False
    return va.get("status") == "passed"


def is_entry_customer_eligible(db: Session, entry: CatalogueEntry) -> bool:
    """Authoritative eligibility check for customer read, media, and new saves."""
    if entry.review_status != "approved" or entry.publication_status != "published":
        return False
    if not _is_visual_eligibility_satisfied(entry):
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
        if not _is_provenance_public_eligible(prov):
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
            or not _is_provenance_public_eligible(prov)
        ):
            continue
        media.append(
            {
                "id": str(a.id),
                "visual_item_id": str(a.visual_item_id),
                "variant_id": str(a.variant_id) if a.variant_id else None,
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
        ver_map = (
            (entry.extension_payload or {}).get("amazon_affiliate_verifications")
            if isinstance(entry.extension_payload, dict)
            else None
        ) or {}
        for off, ret in o_rows:
            ser = _serialize_offer(
                off,
                ret,
                recent_hours=recent_hours,
                max_days=max_days,
                amazon_verification=ver_map.get(str(off.id)),
            )
            if customer_view and (
                not off.is_active
                or ser["freshness_status"] in ("stale", "unverified")
                or not ser["customer_eligible"]
            ):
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
        expose_comp = comp_entry is not None and (
            not customer_view or is_entry_customer_eligible(db, comp_entry)
        )
        look_components.append(
            {
                "id": str(c.id),
                "slot_name": c.slot_name,
                "component_entry_id": str(comp_entry.id) if expose_comp else None,
                "component_collection_code": comp_entry.collection_code if expose_comp else None,
                "component_title": (
                    comp_entry.title
                    if expose_comp
                    else (c.placeholder_label or "Unavailable component")
                ),
                "is_required": c.is_required,
                "sort_order": c.sort_order,
                "placeholder_label": c.placeholder_label,
            }
        )

    # WP-02: deterministic variant-aware gallery projection (never mixes other variants)
    shared_media = [m for m in media if m["variant_id"] is None]
    variant_galleries: dict[str, list[dict[str, Any]]] = {}
    for v in variants:
        vid = v["id"]
        own = [m for m in media if m["variant_id"] == vid]
        variant_galleries[vid] = own if own else shared_media

    snap = _snapshot_entry(entry)
    if customer_view and isinstance(snap.get("extension_payload"), dict):
        internal_keys = {
            "amazon_affiliate_verifications",
            "ocr_evidence",
            "acquired_visual_refs",
            "unverified_observations",
            "admin_notes",
        }
        snap["extension_payload"] = {
            k: v
            for k, v in snap["extension_payload"].items()
            if k not in internal_keys and not str(k).startswith("_")
        }

    return {
        **snap,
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
        "shared_media": shared_media,
        "variant_galleries": variant_galleries,
        "variants": variants,
        "offers": offers,
        "knowledge_mappings": knowledge_mappings,
        "look_components": look_components,
        **(
            {
                "visual_assessment": (
                    entry.extension_payload.get("_visual_assessment")
                    if isinstance(entry.extension_payload, dict)
                    else None
                )
            }
            if not customer_view
            else {}
        ),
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

    target_look_code = _validate_target_look_code(db, payload.get("target_look_code"))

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
        target_look_code=target_look_code,
        import_batch_id=import_batch_id,
        created_by=actor_id,
        updated_by=actor_id,
        created_at=now,
        updated_at=now,
    )
    db.add(entry)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        message = str(exc.orig).lower()
        if "uq_catalogue_entries_collection_code" in message or "catalogue_entries.collection_code" in message:
            raise CatalogueError(
                f"Collection code '{code}' already exists.",
                status_code=409,
                code="DUPLICATE_COLLECTION_CODE",
            ) from exc
        raise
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

    if "target_look_code" in payload:
        target_look_code = _validate_target_look_code(db, payload["target_look_code"])
        if (
            entry.publication_status in {"published", "archived"}
            or entry.published_at is not None
        ) and target_look_code != entry.target_look_code:
            raise CatalogueError("Published target_look_code cannot be reassigned.", status_code=409, code="PUBLISHED_LOOK_IDENTITY_IMMUTABLE")
        if target_look_code != entry.target_look_code:
            entry.target_look_code = target_look_code
            changed = ["target_look_code"]
        else:
            changed = []
    else:
        changed = []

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
    if not _is_visual_eligibility_satisfied(entry):
        raise CatalogueError(
            "Mandatory visual assessment has not passed; publication blocked (GPU unavailability cannot bypass this gate).",
            status_code=422,
            code="VISUAL_ELIGIBILITY_REQUIRED",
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
    from app.domain.services.affiliate_verification import is_amazon_retailer

    if price is not None and not is_amazon_retailer(slug, offer.product_url):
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


def verify_and_save_amazon_offer(
    db: Session,
    *,
    entry_id: UUID,
    offer_id: UUID,
    affiliate_url: Optional[str],
    founder_confirmed: bool,
    actor_id: str,
    expected_tag: Optional[str] = None,
    client_expected_tag: Optional[str] = None,
    expected_variant_asin: Optional[str] = None,
    expanded_destination_url: Optional[str] = None,
    independent_destination_verified: bool = False,
) -> dict[str, Any]:
    """Server-side Amazon affiliate verification & persistence (zero new migrations)."""
    from app.config.settings import get_settings
    from app.domain.services.affiliate_verification import verify_amazon_affiliate_link

    entry = db.get(CatalogueEntry, entry_id)
    if entry is None or entry.target_product_id is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    offer = db.get(RetailerOffer, offer_id)
    if offer is None or offer.product_id != entry.target_product_id:
        raise CatalogueError("Offer does not belong to this entry.", status_code=404, code="NOT_FOUND")
    retailer = db.get(Retailer, offer.retailer_id)

    settings = get_settings()
    authoritative_tag = (settings.amazon_associate_tag or "").strip() or None
    if expected_tag is not None and not authoritative_tag:
        authoritative_tag = None  # Never let caller override missing server config.
    if client_expected_tag and authoritative_tag and client_expected_tag.strip().lower() != authoritative_tag.lower():
        raise CatalogueError(
            "Client-supplied tracking ID does not match server configuration.",
            status_code=422,
            code="TAG_MISMATCH",
        )
    mobile_app_approved = bool(
        settings.amazon_mobile_app_approved
        and (settings.amazon_mobile_app_approval_evidence_ref or "").strip()
    )

    check = verify_amazon_affiliate_link(
        original_product_url=offer.product_url or "",
        affiliate_url=affiliate_url,
        expected_tag=authoritative_tag,
        require_server_tag=True,
        expected_variant_asin=expected_variant_asin,
        expanded_destination_url=expanded_destination_url,
        founder_confirmed=founder_confirmed,
        independent_destination_verified=independent_destination_verified,
        mobile_app_approved=mobile_app_approved,
    )
    allowed_draft_statuses = {"FOUNDER_ATTESTED_UNVERIFIED_DESTINATION", "CHANNEL_NOT_APPROVED"}
    if not check["customer_eligible"] and check["status"] not in allowed_draft_statuses:
        raise CatalogueError(
            check["reason"],
            status_code=422,
            code=check["status"],
            details=check,
        )

    now = _utc_now()
    offer.affiliate_url = str(affiliate_url).strip()
    offer.updated_at = now

    payload = dict(entry.extension_payload) if isinstance(entry.extension_payload, dict) else {}
    ver_map = dict(payload.get("amazon_affiliate_verifications") or {})
    rec = {
        "product_url": offer.product_url,
        "affiliate_url": offer.affiliate_url,
        "variant_id": str(offer.variant_id) if offer.variant_id else None,
        "expected_tag": authoritative_tag,
        "expected_variant_asin": expected_variant_asin,
        "expanded_destination_url": expanded_destination_url,
        "founder_confirmed": True,
        "independent_destination_verified": bool(independent_destination_verified),
        "destination_verification_level": check["destination_verification_level"],
        "mobile_app_approved": mobile_app_approved,
        "verified_by": actor_id,
        "verified_at": now.isoformat(),
        "status": check["status"],
    }
    ver_map[str(offer.id)] = rec
    payload["amazon_affiliate_verifications"] = ver_map
    entry.extension_payload = payload
    entry.updated_by = actor_id
    entry.updated_at = now

    _record_audit(
        db,
        actor_id=actor_id,
        action="verify_amazon_affiliate",
        target_type="retailer_offer",
        target_id=str(offer.id),
        details={"entry_id": str(entry.id), "status": check["status"], "asin": check["affiliate_asin"], "destination_verification_level": check["destination_verification_level"]},
    )
    db.commit()
    db.refresh(offer)
    return _serialize_offer(offer, retailer, amazon_verification=rec)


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
    raw_root = getattr(settings, "catalogue_local_media_root", None)
    local_root = (
        Path(raw_root).expanduser()
        if isinstance(raw_root, str) and raw_root.strip()
        else None
    )
    return ProductionVisualAssetStorage(LocalCatalogueObjectStorage(root=local_root))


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
            or not _is_visual_eligibility_satisfied(entry)
        ):
            raise CatalogueError("Media asset not published.", status_code=404, code="NOT_FOUND")
        prov = db.execute(
            select(VisualProvenance).where(VisualProvenance.visual_item_id == asset.visual_item_id)
        ).scalar_one_or_none()
        if not _is_provenance_public_eligible(prov):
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
    variant_id: Optional[UUID] = None,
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
    if variant_id is not None:
        var_row = db.get(ProductVariant, variant_id)
        if var_row is None or entry.target_product_id is None or var_row.product_id != entry.target_product_id:
            raise CatalogueError(
                "Variant does not belong to this canonical product.",
                status_code=422,
                code="INVALID_VARIANT_OWNERSHIP",
            )

    if view_role is not None and view_role not in APPEARANCE_VIEW_ROLES:
        raise CatalogueError(
            f"Invalid view_role: {view_role}.",
            status_code=422,
            code="VALIDATION_ERROR",
        )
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
        variant_id=variant_id,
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


def assign_media_variant(
    db: Session,
    *,
    entry_id: UUID,
    asset_id: UUID,
    variant_id: Optional[UUID],
    actor_id: str,
) -> VisualAssetRow:
    """Associate a visual asset with a product variant (or None for shared gallery)."""
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    asset = db.get(VisualAssetRow, asset_id)
    if asset is None or asset.catalogue_entry_id != entry_id:
        raise CatalogueError("Media asset not found for this entry.", status_code=404, code="NOT_FOUND")
    if variant_id is not None:
        var_row = db.get(ProductVariant, variant_id)
        if var_row is None or entry.target_product_id is None or var_row.product_id != entry.target_product_id:
            raise CatalogueError(
                "Variant does not belong to this canonical product.",
                status_code=422,
                code="INVALID_VARIANT_OWNERSHIP",
            )
    asset.variant_id = variant_id
    # Explicit founder reassignment clears variant-delete quarantine ONLY if rights are valid
    if asset.storage_status == "removed" and asset.object_key:
        prov = db.execute(
            select(VisualProvenance).where(VisualProvenance.visual_item_id == asset.visual_item_id)
        ).scalar_one_or_none()
        if prov is not None and (prov.rights_status or "").strip().lower() not in BLOCKED_RIGHTS_STATUSES:
            asset.storage_status = "available"
    _record_audit(
        db,
        actor_id=actor_id,
        action="assign_media_variant",
        target_type="catalogue_entry",
        target_id=str(entry.id),
        details={"asset_id": str(asset_id), "variant_id": str(variant_id) if variant_id else None},
    )
    db.commit()
    db.refresh(asset)
    return asset


def delete_product_variant(
    db: Session,
    *,
    entry_id: UUID,
    variant_id: UUID,
    actor_id: str,
) -> int:
    """Safely delete a variant without promoting its exclusive images into shared images.

    Any media exclusively assigned to this variant is quarantined (`storage_status='removed'`,
    `variant_id=None`) so it is excluded from customer galleries until the founder explicitly
    reassigns it. Returns the count of quarantined images.
    """
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    var_row = db.get(ProductVariant, variant_id)
    if var_row is None or entry.target_product_id is None or var_row.product_id != entry.target_product_id:
        raise CatalogueError("Variant not found for this product.", status_code=404, code="NOT_FOUND")
    assets = db.execute(
        select(VisualAssetRow).where(VisualAssetRow.variant_id == variant_id)
    ).scalars().all()
    for a in assets:
        a.variant_id = None
        a.storage_status = "removed"
    quarantined = len(assets)
    db.delete(var_row)
    _record_audit(
        db,
        actor_id=actor_id,
        action="delete_variant_quarantine_media",
        target_type="catalogue_entry",
        target_id=str(entry.id),
        details={"variant_id": str(variant_id), "quarantined_assets": quarantined},
    )
    db.commit()
    return quarantined


def remove_media_asset(
    db: Session,
    *,
    entry_id: UUID,
    asset_id: UUID,
    actor_id: str,
) -> list[VisualAssetRow]:
    """Detach a media asset from an entry without deleting cloud objects."""
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    asset = db.get(VisualAssetRow, asset_id)
    if asset is None or asset.catalogue_entry_id != entry_id:
        raise CatalogueError("Media asset not found for this entry.", status_code=404, code="NOT_FOUND")
    was_primary = asset.asset_role == "primary"
    asset.catalogue_entry_id = None
    db.flush()
    remaining = db.execute(
        select(VisualAssetRow)
        .where(VisualAssetRow.catalogue_entry_id == entry_id)
        .order_by(VisualAssetRow.sort_order.asc(), VisualAssetRow.created_at.asc())
    ).scalars().all()
    if was_primary and remaining:
        remaining[0].asset_role = "primary"
        remaining[0].sort_order = 0
    for idx, item in enumerate(remaining):
        item.sort_order = idx
    _record_audit(
        db,
        actor_id=actor_id,
        action="detach_media",
        target_type="catalogue_entry",
        target_id=str(entry.id),
        details={"asset_id": str(asset_id)},
    )
    db.commit()
    return remaining


def suggest_collection_code(
    db: Session,
    *,
    prefix: str = "FV",
    category: Optional[str] = None,
    subcategory: Optional[str] = None,
    acquire_lock: bool = False,
) -> str:
    """Suggest the next unique collection code for a category."""
    cat_tok = "".join(ch for ch in (category or "GEN").upper() if ch.isalnum())[:3] or "GEN"
    sub_tok = "".join(ch for ch in (subcategory or "IT").upper() if ch.isalnum())[:2] or "IT"
    base = f"{prefix.upper()}-{cat_tok}-{sub_tok}-"
    if acquire_lock and db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_key, 0))"),
            {"lock_key": f"fansivibe:catalogue:{base}"},
        )
    existing = db.execute(
        select(CatalogueEntry.collection_code).where(
            CatalogueEntry.collection_code.like(f"{base}%")
        )
    ).scalars().all()
    max_n = 0
    for code in existing:
        tail = code[len(base):]
        if tail.isdigit():
            max_n = max(max_n, int(tail))
    return f"{base}{max_n + 1:03d}"


async def submit_unified_entry(
    db: Session,
    *,
    payload: dict[str, Any],
    actor_id: str,
    storage: Any = None,
) -> dict[str, Any]:
    """Idempotent unified submission engine (CS-04).

    Handles draft creation/update, staged media upload with SHA-256 dedup,
    variants, manual retailer offers, knowledge mappings, look components,
    validation, and governed publication without exposing incomplete entries.
    """
    import base64

    action = str(payload.get("action") or "draft").strip().lower()
    if action not in ("draft", "submit_publish"):
        raise CatalogueError("Invalid submission action.", status_code=422, code="VALIDATION_ERROR")
    approve_and_publish = bool(payload.get("approve_and_publish", False))

    raw_entry_id = payload.get("entry_id")
    expected_version = payload.get("expected_version")
    collection_code = str(payload.get("collection_code") or "").strip().upper()
    if not collection_code and not raw_entry_id:
        collection_code = suggest_collection_code(
            db,
            category=payload.get("primary_category"),
            subcategory=payload.get("primary_subcategory"),
            acquire_lock=True,
        )

    # 1. Establish or update canonical entry (with duplicate protection)
    if raw_entry_id:
        entry = update_entry(
            db,
            entry_id=UUID(str(raw_entry_id)),
            payload=payload,
            actor_id=actor_id,
            expected_version=int(expected_version) if expected_version is not None else None,
        )
    else:
        existing = db.execute(
            select(CatalogueEntry).where(CatalogueEntry.collection_code == collection_code)
        ).scalar_one_or_none()
        if existing is not None:
            raise CatalogueError(
                f"Entry with collection code '{collection_code}' already exists.",
                status_code=409,
                code="DUPLICATE_ENTRY",
                details={"existing_entry_id": str(existing.id), "collection_code": collection_code},
            )
        create_payload = dict(payload)
        create_payload["collection_code"] = collection_code
        entry = create_draft_entry(db, payload=create_payload, actor_id=actor_id)

    # 2. Associate variants (skipping identical SKU / size+color duplicates)
    existing_variants = db.execute(
        select(ProductVariant).where(ProductVariant.product_id == entry.target_product_id)
    ).scalars().all() if entry.target_product_id else []
    seen_var_keys = {
        ((v.sku or "").strip().lower(), (v.size or "").strip().lower(), (v.color or "").strip().lower())
        for v in existing_variants
    }
    variant_ids: dict[str, str] = {}
    for v_idx, v in enumerate(payload.get("variants") or []):
        if not isinstance(v, dict):
            continue
        size = str(v.get("size") or "").strip()
        color = str(v.get("color") or "").strip()
        sku = (str(v.get("sku") or "").strip() or None)
        if not size and not color and not sku:
            continue
        vk = ((sku or "").lower(), size.lower(), color.lower())
        if vk in seen_var_keys:
            continue
        try:
            created_v = add_variant(db, entry_id=entry.id, payload=v, actor_id=actor_id)
            seen_var_keys.add(vk)
            variant_ids[str(v.get("client_id") or v_idx)] = str(created_v.id)
        except CatalogueError:
            pass

    # 3. Associate retailer offers (skipping exact retailer+URL duplicates)
    existing_offers = db.execute(
        select(RetailerOffer).where(RetailerOffer.product_id == entry.target_product_id)
    ).scalars().all() if entry.target_product_id else []
    seen_offer_urls = {
        (str(o.product_url or "").strip().lower()) for o in existing_offers
    }
    offer_errors: list[dict[str, str]] = []
    for o in payload.get("offers") or []:
        if not isinstance(o, dict):
            continue
        purl = str(o.get("product_url") or "").strip()
        slug = str(o.get("retailer_slug") or "").strip()
        if not purl or not slug:
            continue
        if purl.lower() in seen_offer_urls:
            continue
        offer_payload = dict(o)
        # Resolve client variant ref if provided
        client_var = offer_payload.pop("variant_client_id", None)
        if client_var is not None and str(client_var) in variant_ids:
            offer_payload["variant_id"] = variant_ids[str(client_var)]
        try:
            add_offer(db, entry_id=entry.id, payload=offer_payload, actor_id=actor_id)
            seen_offer_urls.add(purl.lower())
        except CatalogueError as exc:
            offer_errors.append({"retailer_slug": slug, "product_url": purl, "error": exc.message})

    # 4. Associate knowledge mappings (skipping duplicates)
    existing_km = {
        km.canonical_doc_id
        for km in db.execute(
            select(CatalogueKnowledgeMapping).where(CatalogueKnowledgeMapping.entry_id == entry.id)
        ).scalars().all()
    }
    for km in payload.get("knowledge_mappings") or []:
        doc_id = (km.get("canonical_doc_id") if isinstance(km, dict) else str(km or "")).strip()
        if not doc_id or doc_id in existing_km:
            continue
        try:
            add_knowledge_mapping(
                db,
                entry_id=entry.id,
                canonical_doc_id=doc_id,
                mapping_role=(km.get("mapping_role") if isinstance(km, dict) else "primary") or "primary",
                notes=km.get("notes") if isinstance(km, dict) else None,
                actor_id=actor_id,
            )
            existing_km.add(doc_id)
        except CatalogueError:
            pass

    # 5. Look components (Family C)
    if payload.get("look_components") is not None and entry.content_family == "C":
        comps = [c for c in (payload.get("look_components") or []) if isinstance(c, dict)]
        if comps:
            try:
                set_look_components(db, entry_id=entry.id, components=comps, actor_id=actor_id)
            except CatalogueError:
                pass

    # 6. Staged media uploads (SHA-256 dedup skips already-attached duplicates safely)
    uploaded_asset_ids: list[str] = []
    skipped_duplicate_media: list[str] = []
    failed_media: list[dict[str, Any]] = []
    for idx, m in enumerate(payload.get("media") or []):
        if not isinstance(m, dict):
            continue
        if m.get("asset_id") and not m.get("content_base64"):
            uploaded_asset_ids.append(str(m["asset_id"]))
            continue
        raw_b64 = str(m.get("content_base64") or "").strip()
        if not raw_b64:
            continue
        try:
            data = base64.b64decode(raw_b64)
            resolved_vid: Optional[UUID] = None
            raw_m_vid = m.get("variant_id")
            if raw_m_vid:
                resolved_vid = UUID(str(raw_m_vid))
            elif m.get("variant_client_id") is not None and str(m.get("variant_client_id")) in variant_ids:
                resolved_vid = UUID(variant_ids[str(m.get("variant_client_id"))])
            raw_view_role = m.get("view_role")
            if raw_view_role is None:
                view_role: Optional[str] = None
            elif isinstance(raw_view_role, str):
                view_role = raw_view_role.strip().lower() or None
            else:
                view_role = str(raw_view_role)
            asset = await attach_media_asset(
                db,
                entry_id=entry.id,
                data=data,
                content_type=str(m.get("content_type") or ""),
                asset_role=str(m.get("asset_role") or ("primary" if idx == 0 else "detail")),
                sort_order=int(m.get("sort_order", idx)),
                alt_text=m.get("alt_text"),
                variant_id=resolved_vid,
                provider=str(m.get("provider") or "founder_original"),
                source_page_url=str(m.get("source_page_url") or ""),
                license_label=str(m.get("license_label") or ""),
                license_source_url=str(m.get("license_source_url") or ""),
                attribution_text=str(m.get("attribution_text") or ""),
                rights_status=str(m.get("rights_status") or "rights_check_required"),
                view_role=view_role,
                rights_notes=m.get("rights_notes"),
                actor_id=actor_id,
                storage=storage,
            )
            uploaded_asset_ids.append(str(asset.id))
        except CatalogueError as exc:
            if exc.code == "DUPLICATE_MEDIA" and exc.details and exc.details.get("existing_asset_id"):
                existing_aid = str(exc.details["existing_asset_id"])
                uploaded_asset_ids.append(existing_aid)
                skipped_duplicate_media.append(existing_aid)
            else:
                failed_media.append({
                    "index": idx,
                    "filename": m.get("filename"),
                    "code": exc.code,
                    "error": exc.message,
                })
        except Exception as exc:
            failed_media.append({
                "index": idx,
                "filename": m.get("filename"),
                "code": "INVALID_MEDIA",
                "error": str(exc),
            })

    db.refresh(entry)
    validation_errors = validate_entry_payload(db, entry, for_publish=(action == "submit_publish"))

    outcome_status = "draft"
    outcome_message = "Draft saved."
    if action == "submit_publish":
        if failed_media or offer_errors or validation_errors:
            outcome_status = "incomplete"
            outcome_message = "Saved safely as draft. Fix the reported issues before publishing."
        elif entry.review_status == "approved":
            entry = publish_entry(db, entry_id=entry.id, actor_id=actor_id)
            outcome_status = "published"
            outcome_message = f"{entry.collection_code} published to Discover."
        elif approve_and_publish:
            entry = record_review_outcome(
                db,
                entry_id=entry.id,
                decision="approved",
                notes="Approved via Combined Content Studio Submit & Publish",
                actor_id=actor_id,
            )
            entry = publish_entry(db, entry_id=entry.id, actor_id=actor_id)
            outcome_status = "published"
            outcome_message = f"{entry.collection_code} approved and published to Discover."
        else:
            entry = submit_for_review(db, entry_id=entry.id, actor_id=actor_id)
            outcome_status = "pending_review"
            outcome_message = f"{entry.collection_code} submitted and awaiting approval before public release."

    return {
        "status": outcome_status,
        "message": outcome_message,
        "entry": serialize_entry_detail(db, entry, customer_view=False),
        "uploaded_asset_ids": uploaded_asset_ids,
        "skipped_duplicate_media": skipped_duplicate_media,
        "failed_media": failed_media,
        "offer_errors": offer_errors,
        "validation_errors": validation_errors,
    }


def get_dashboard_analytics(db: Session) -> dict[str, Any]:
    entries = db.execute(select(CatalogueEntry)).scalars().all()
    by_family: dict[str, int] = {f: 0 for f in CONTENT_FAMILIES}
    by_pub: dict[str, int] = {}
    by_review: dict[str, int] = {}
    by_subcat: dict[str, int] = {}
    draft_count = 0
    pending_validation_count = 0
    media_rights_issues_count = 0
    for e in entries:
        by_family[e.content_family] = by_family.get(e.content_family, 0) + 1
        by_pub[e.publication_status] = by_pub.get(e.publication_status, 0) + 1
        by_review[e.review_status] = by_review.get(e.review_status, 0) + 1
        by_subcat[e.primary_subcategory] = by_subcat.get(e.primary_subcategory, 0) + 1
        if e.publication_status == "not_published":
            draft_count += 1
        if e.review_status in ("pending_review", "rejected"):
            pending_validation_count += 1
        if e.review_status == "rights_check_required" or has_rights_takedown(db, e):
            media_rights_issues_count += 1

    # Count stale/expired offers using authoritative 14-day freshness policy
    all_offers = db.execute(select(RetailerOffer)).scalars().all()
    stale_offers_count = 0
    for o in all_offers:
        info = classify_offer_freshness(price=o.price, last_checked_at=o.last_checked_at)
        if info.get("freshness_status") in ("stale", "unverified"):
            stale_offers_count += 1

    recent_rows = db.execute(
        select(CatalogueAuditEvent)
        .order_by(CatalogueAuditEvent.created_at.desc())
        .limit(10)
    ).scalars().all()
    recent_activity = [
        {
            "id": str(r.id),
            "actor_id": r.actor_id,
            "action": r.action,
            "target_id": r.target_id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in recent_rows
    ]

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
        "published_count": by_pub.get("published", 0),
        "draft_count": draft_count,
        "pending_validation_count": pending_validation_count,
        "media_rights_issues_count": media_rights_issues_count,
        "stale_offers_count": stale_offers_count,
        "target_final": sum(r["proposed_target"] for r in inv),
        "target_first_100": sum(r["first_100_target"] for r in inv),
        "by_family": by_family,
        "by_publication_status": by_pub,
        "by_review_status": by_review,
        "subcategory_progress": targets,
        "recent_activity": recent_activity,
        "customer_events_count": int(total_discovery_events),
        "feedback_events_count": int(total_feedback_events),
        "audit_events_count": int(total_audit_events),
    }
