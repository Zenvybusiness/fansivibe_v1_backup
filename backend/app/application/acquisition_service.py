"""WP-03 Application Service — Acquisition Package Import/Export + WP-01 Matching Integration.

Strictly preserves governance:
- NEVER auto-publishes acquired products (all land as draft / not_published).
- NEVER auto-merges fuzzy/visual matches (routes uncertain matches to `product_match_candidates`).
- NEVER auto-downloads or rehosts restricted retailer images.
- Reuses `Product`, `ProductSourceMap`, `ProductObservation`, `CatalogueEntry`, `fashion_matching.py`.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.catalogue_service import (
    CatalogueError,
    add_offer,
    add_variant,
    create_draft_entry,
    serialize_entry_detail,
    suggest_collection_code,
)
from app.application.match_candidates import record_match_candidate
from app.domain.services.fashion_matching import (
    EXACT_MATCH,
    POSSIBLE_MATCH,
    CONFLICT,
    ProductMatchInput,
    classify_fashion_match,
)
from app.domain.services.source_acquisition import (
    COLLECTION_PACKAGE_SCHEMA_VERSION,
    get_source_capability,
    validate_collection_package,
)
from app.infrastructure.db.models import (
    CatalogueEntry,
    Product,
    ProductObservation,
    ProductSourceMap,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _evaluate_against_existing_products(
    db: Session,
    *,
    source_id: str,
    item: dict[str, Any],
) -> tuple[str, Optional[UUID], dict[str, Any]]:
    """Run conservative WP-01 matching against existing ProductSourceMap & Product rows."""
    src_pid = str(item.get("source_product_id") or "").strip()
    existing_map = db.execute(
        select(ProductSourceMap).where(
            ProductSourceMap.source == source_id,
            ProductSourceMap.source_product_id == src_pid,
        )
    ).scalar_one_or_none()
    if existing_map is not None:
        return EXACT_MATCH, existing_map.product_id, {"reason": "exact_source_identity"}

    specs = item.get("specifications") or {}
    cand_input = ProductMatchInput(
        source_name=source_id,
        source_product_id=src_pid,
        title=str(item.get("title") or ""),
        brand=item.get("brand") or specs.get("brand"),
        category=item.get("primary_category"),
        subcategory=item.get("primary_subcategory"),
        gtin=item.get("gtin") or specs.get("gtin"),
        article_id=item.get("article_id") or specs.get("article_id"),
        material=item.get("material") or specs.get("material"),
        color=item.get("color") or specs.get("color"),
        size=item.get("size") or specs.get("size"),
    )

    best_eval = None
    best_pid: Optional[UUID] = None
    products = db.execute(select(Product).limit(200)).scalars().all()
    for p in products:
        attrs = p.attributes or {}
        targ_input = ProductMatchInput(
            source_name="canonical",
            source_product_id=str(p.id),
            title=p.title,
            brand=p.brand,
            category=p.category,
            subcategory=p.subcategory,
            gtin=attrs.get("gtin"),
            article_id=attrs.get("article_id"),
            material=attrs.get("material"),
            color=attrs.get("color"),
            size=attrs.get("size"),
        )
        ev = classify_fashion_match(cand_input, targ_input)
        if ev.status == EXACT_MATCH and ev.auto_merge_allowed:
            return EXACT_MATCH, p.id, ev.evidence
        if ev.status == POSSIBLE_MATCH or (ev.status == CONFLICT and ev.score >= 0.45):
            if best_eval is None or ev.score > best_eval.score:
                best_eval = ev
                best_pid = p.id

    if best_eval is not None and best_pid is not None:
        return best_eval.status, best_pid, {
            "score": best_eval.score,
            "conflict_reasons": list(best_eval.conflict_reasons),
            "evaluation": best_eval,
        }
    return "NO_MATCH", None, {"reason": "no_existing_match"}


def import_collection_package(
    db: Session,
    *,
    package: dict[str, Any],
    dry_run: bool = True,
    actor_id: str,
) -> dict[str, Any]:
    """Validate and optionally import a v1.0 JSON collection package as DRAFTS only."""
    validation = validate_collection_package(package)
    if not validation["valid"]:
        return {
            "status": "rejected",
            "dry_run": dry_run,
            "validation": validation,
            "results": [],
        }

    source_id = validation["source_id"]
    cap = get_source_capability(source_id)
    if cap is None or not cap.authorized:
        raise CatalogueError(
            f"Source '{source_id}' is not authorized for collection.",
            status_code=403,
            code="SOURCE_NOT_AUTHORIZED",
        )

    results: list[dict[str, Any]] = []
    now = _utc_now()
    for idx, item in enumerate(package.get("items") or []):
        src_pid = str(item["source_product_id"]).strip()
        match_status, matched_pid, match_meta = _evaluate_against_existing_products(
            db, source_id=source_id, item=item
        )
        entry_summary: dict[str, Any] = {
            "item_index": idx,
            "source_product_id": src_pid,
            "title": item["title"],
            "match_status": match_status,
            "matched_product_id": str(matched_pid) if matched_pid else None,
            "visual_refs_count": len(item.get("visual_refs") or []),
            "visual_refs_downloaded": False,  # Never auto-download/rehost!
            "publication_status": "not_published",
            "action": "dry_run_preview" if dry_run else "pending",
        }
        if dry_run:
            results.append(entry_summary)
            continue

        # Duplicate / idempotency guard on ProductSourceMap
        existing_map = db.execute(
            select(ProductSourceMap).where(
                ProductSourceMap.source == source_id,
                ProductSourceMap.source_product_id == src_pid,
            )
        ).scalar_one_or_none()
        if existing_map is not None:
            entry_summary["action"] = "skipped_duplicate"
            entry_summary["product_id"] = str(existing_map.product_id)
            results.append(entry_summary)
            continue

        # Create draft CatalogueEntry (never auto-published!)
        col_code = str(item.get("collection_code") or "").strip().upper() or suggest_collection_code(
            db,
            category=item["primary_category"],
            subcategory=item["primary_subcategory"],
        )
        # Ensure unique collection code if caller provided duplicate
        existing_code = db.execute(
            select(CatalogueEntry).where(CatalogueEntry.collection_code == col_code)
        ).scalar_one_or_none()
        if existing_code is not None:
            entry_summary["action"] = "skipped_duplicate_code"
            entry_summary["entry_id"] = str(existing_code.id)
            results.append(entry_summary)
            continue

        specs = dict(item.get("specifications") or {})
        if item.get("brand"):
            specs.setdefault("prod_brand", item["brand"])
        if item.get("article_id"):
            specs.setdefault("prod_model_code", item["article_id"])
        # Preserve original acquired visual refs & evidence safely in extension_payload (NOT published media!)
        if item.get("visual_refs"):
            specs["acquired_visual_refs"] = [
                {
                    "source_url": vr.get("source_url"),
                    "asset_role": vr.get("asset_role", "detail"),
                    "rights_status": vr.get("rights_status", "rights_check_required"),
                    "attribution_text": vr.get("attribution_text"),
                    "downloaded": False,
                }
                for vr in (item.get("visual_refs") or [])
                if isinstance(vr, dict)
            ]

        entry = create_draft_entry(
            db,
            payload={
                "collection_code": col_code,
                "content_family": str(item.get("content_family") or "A").upper(),
                "primary_category": item["primary_category"],
                "primary_subcategory": item["primary_subcategory"],
                "title": item["title"],
                "subtitle": item.get("subtitle"),
                "short_description": item["short_description"],
                "secondary_tags": list(item.get("secondary_tags") or []),
                "source_layer": "verified_fact",
                "extension_payload": specs,
            },
            actor_id=actor_id,
        )

        # Record ProductSourceMap for idempotency if product exists
        if entry.target_product_id:
            db.add(
                ProductSourceMap(
                    id=uuid4(),
                    product_id=entry.target_product_id,
                    source=source_id,
                    source_product_id=src_pid,
                    observed_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )
            db.flush()

        # Persist variants & offers (only when NOT an uncertain/conflicting match!)
        if match_status not in (POSSIBLE_MATCH, CONFLICT):
            for v in item.get("variants") or []:
                if isinstance(v, dict):
                    try:
                        add_variant(db, entry_id=entry.id, payload=v, actor_id=actor_id)
                    except CatalogueError:
                        pass
            for o in item.get("offers") or []:
                if isinstance(o, dict) and o.get("product_url"):
                    try:
                        add_offer(db, entry_id=entry.id, payload=o, actor_id=actor_id)
                    except CatalogueError:
                        pass
        else:
            # Record uncertain/conflicting match candidate for founder review (WP-04)
            ev = match_meta.get("evaluation")
            if ev is not None and matched_pid is not None:
                record_match_candidate(
                    db,
                    source_name=source_id,
                    source_product_id=src_pid,
                    candidate_product_id=matched_pid,
                    evaluation=ev,
                )
            entry_summary["match_candidate_recorded"] = True

        db.commit()
        entry_summary["action"] = "created_draft"
        entry_summary["entry_id"] = str(entry.id)
        entry_summary["collection_code"] = entry.collection_code
        results.append(entry_summary)

    return {
        "status": "validated" if dry_run else "imported_as_drafts",
        "dry_run": dry_run,
        "validation": validation,
        "results": results,
    }


def export_collection_package(db: Session, *, entry_id: UUID) -> dict[str, Any]:
    """Export an existing CatalogueEntry as a downloadable v1.0 JSON collection package."""
    entry = db.get(CatalogueEntry, entry_id)
    if entry is None:
        raise CatalogueError("Catalogue entry not found.", status_code=404, code="NOT_FOUND")
    detail = serialize_entry_detail(db, entry, customer_view=False)
    return {
        "schema_version": COLLECTION_PACKAGE_SCHEMA_VERSION,
        "source_id": "research_package",
        "exported_at": _utc_now().isoformat(),
        "items": [
            {
                "source_product_id": detail["collection_code"],
                "collection_code": detail["collection_code"],
                "content_family": detail["content_family"],
                "primary_category": detail["primary_category"],
                "primary_subcategory": detail["primary_subcategory"],
                "title": detail["title"],
                "subtitle": detail.get("subtitle"),
                "short_description": detail["short_description"],
                "secondary_tags": detail.get("secondary_tags") or [],
                "brand": (detail.get("extension_payload") or {}).get("prod_brand"),
                "article_id": (detail.get("extension_payload") or {}).get("prod_model_code"),
                "specifications": detail.get("extension_payload") or {},
                "variants": [
                    {"sku": v.get("sku"), "gtin": v.get("gtin"), "size": v.get("size"), "color": v.get("color")}
                    for v in (detail.get("variants") or [])
                ],
                "offers": [
                    {
                        "retailer_slug": o.get("retailer_slug"),
                        "product_url": o.get("product_url"),
                        "price": o.get("price"),
                        "currency": o.get("currency", "INR"),
                        "in_stock": o.get("in_stock"),
                        "last_checked_at": o.get("last_checked_at"),
                    }
                    for o in (detail.get("offers") or [])
                ],
                "visual_refs": [
                    {
                        "source_url": (m.get("provenance") or {}).get("source_page_url"),
                        "asset_role": m.get("asset_role"),
                        "variant_id": m.get("variant_id"),
                        "rights_status": (m.get("provenance") or {}).get("rights_status"),
                        "attribution_text": (m.get("provenance") or {}).get("attribution_text"),
                    }
                    for m in (detail.get("media") or [])
                ],
            }
        ],
    }
