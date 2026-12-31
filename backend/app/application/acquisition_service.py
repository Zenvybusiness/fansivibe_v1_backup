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


def prepare_assisted_amazon_draft(
    *,
    original_product_url: str,
    asin: str,
    product_info: Optional[dict[str, Any]] = None,
    screenshot_bytes: Optional[bytes] = None,
    screenshot_ocr_fn: Optional[Any] = None,
    authorized_images: Optional[list[dict[str, Any]]] = None,
    affiliate_short_link: Optional[str] = None,
    expanded_destination_url: Optional[str] = None,
    founder_confirmed: bool = False,
    expected_variant_asin: Optional[str] = None,
    db: Optional[Session] = None,
    queue_uncertain_matches: bool = False,
    actor_id: str = "founder",
) -> dict[str, Any]:
    """AFC-03C.1 — Prepare a single structured Amazon draft from permitted inputs (never auto-publishes).

    Reuses `screenshot_product_extractor` (qwen3-vl:4b-instruct, num_ctx=4096, num_predict=512),
    `visual_acquisition.validate_visual_rights`, `affiliate_verification.verify_amazon_affiliate_link`,
    and `get_settings()`. Unknown attributes remain None. Zero DB or R2 writes.
    """
    from app.ai.screenshot_product_extractor import (
        DEFAULT_MAX_TOKENS,
        DEFAULT_NUM_CTX,
        extract_product_from_screenshot,
    )
    from app.config.settings import get_settings
    from app.domain.services.affiliate_verification import (
        extract_amazon_asin,
        verify_amazon_affiliate_link,
    )
    from app.domain.services.visual_acquisition import validate_visual_rights

    clean_asin = str(asin or "").strip().upper()
    url_asin = extract_amazon_asin(original_product_url)
    if url_asin and clean_asin and url_asin != clean_asin:
        raise CatalogueError(
            f"Provided ASIN '{clean_asin}' does not match URL ASIN '{url_asin}'.",
            status_code=422,
            code="ASIN_MISMATCH",
        )

    ocr_fields: dict[str, Any] = {}
    ocr_meta: dict[str, Any] = {"used": False}
    if screenshot_bytes is not None:
        ocr_fn = screenshot_ocr_fn or extract_product_from_screenshot
        ocr_res = ocr_fn(
            screenshot_bytes,
            num_ctx=DEFAULT_NUM_CTX,
            max_tokens=DEFAULT_MAX_TOKENS,
        )
        if isinstance(ocr_res, dict):
            ocr_fields = dict(ocr_res.get("fields") or {})
            ocr_meta = {
                "used": True,
                "model": ocr_res.get("model"),
                "num_ctx": ocr_res.get("num_ctx", DEFAULT_NUM_CTX),
                "max_tokens": ocr_res.get("max_tokens", DEFAULT_MAX_TOKENS),
                "verification_status": "unverified_ocr",
                "internal_evidence_only": True,
            }

    info = dict(product_info or {})
    def _pick(key: str) -> Any:
        val = info.get(key)
        if val not in (None, ""):
            return val
        return ocr_fields.get(key) or None

    accepted_images: list[dict[str, Any]] = []
    rejected_images: list[dict[str, Any]] = []
    for img in authorized_images or []:
        ok, reason = validate_visual_rights(img, require_r2_upload=False)
        if ok:
            accepted_images.append({
                "source_url": img.get("source_url"),
                "variant_id": img.get("variant_id"),
                "asset_role": img.get("asset_role") or "hero",
                "rights_status": img.get("rights_status"),
                "rights_evidence_ref": img.get("rights_evidence_ref"),
                "r2_upload_eligible": False,  # Live R2 writes remain disabled.
            })
        else:
            rejected_images.append({"source_url": img.get("source_url"), "reason": reason})

    settings = get_settings()
    server_tag = (settings.amazon_associate_tag or "").strip() or None
    mobile_app_approved = bool(
        settings.amazon_mobile_app_approved
        and (settings.amazon_mobile_app_approval_evidence_ref or "").strip()
    )
    aff_check = verify_amazon_affiliate_link(
        original_product_url=original_product_url,
        affiliate_url=affiliate_short_link,
        expected_tag=server_tag,
        require_server_tag=True,
        expected_variant_asin=expected_variant_asin or clean_asin or None,
        expanded_destination_url=expanded_destination_url,
        founder_confirmed=founder_confirmed,
        independent_destination_verified=False,
        mobile_app_approved=mobile_app_approved,
    )

    resolved_asin = clean_asin or url_asin
    identity_resolution: dict[str, Any] = {
        "evaluated": False,
        "status": "NOT_EVALUATED",
        "matched_product_id": None,
        "auto_merge_allowed": False,
        "review_queued": False,
    }
    if db is not None and resolved_asin:
        eval_item = {
            "source_product_id": resolved_asin,
            "title": _pick("title") or "",
            "brand": _pick("brand"),
            "primary_category": info.get("primary_category") or "Clothing",
            "primary_subcategory": info.get("primary_subcategory") or "Shirts",
            "gtin": info.get("gtin"),
            "article_id": info.get("article_id"),
            "material": _pick("material"),
            "color": _pick("color"),
            "size": info.get("size"),
        }
        match_status, matched_pid, match_meta = _evaluate_against_existing_products(
            db, source_id="amazon_in", item=eval_item
        )
        review_queued = False
        if (
            queue_uncertain_matches
            and match_status in (POSSIBLE_MATCH, CONFLICT)
            and matched_pid is not None
        ):
            ev = match_meta.get("evaluation")
            if ev is not None:
                record_match_candidate(
                    db,
                    source_name="amazon_in",
                    source_product_id=resolved_asin,
                    candidate_product_id=matched_pid,
                    evaluation=ev,
                )
                review_queued = True
        identity_resolution = {
            "evaluated": True,
            "status": match_status,
            "matched_product_id": str(matched_pid) if matched_pid else None,
            "auto_merge_allowed": match_status == EXACT_MATCH and bool(matched_pid),
            "review_queued": review_queued,
            "reason": match_meta.get("reason"),
            "conflict_reasons": match_meta.get("conflict_reasons") or [],
        }

    from app.application.catalogue_intelligence import (
        assess_product_quality_and_content,
        enrich_product_fashion_intelligence,
    )

    verified_subset = {k: v for k, v in info.items() if v not in (None, "")}
    unverified_subset = (
        {k: v for k, v in ocr_fields.items() if v not in (None, "")}
        if ocr_meta.get("used")
        else {}
    )
    fashion_enrichment = enrich_product_fashion_intelligence(
        primary_category=str(info.get("primary_category") or "Clothing"),
        primary_subcategory=str(info.get("primary_subcategory") or "Shirts"),
        verified_facts=verified_subset,
        unverified_observations=unverified_subset,
    )
    quality_and_content = assess_product_quality_and_content(
        enrichment=fashion_enrichment,
        identity_resolution=identity_resolution,
        affiliate_verification=aff_check,
        accepted_images_count=len(accepted_images),
        rejected_images_count=len(rejected_images),
        source_governance={
            "source_program_id": "amazon_in_associates",
            "ad_space_authorized": mobile_app_approved,
            "permitted_traffic_types": ["approved_mobile_app_only"],
            "image_modification_restrictions": "no_amazon_image_rehosting",
            "data_retention_policy": "no_amazon_price_history",
            "takedown_required": False,
        },
    )

    return {
        "schema_version": COLLECTION_PACKAGE_SCHEMA_VERSION,
        "source_id": "amazon_in_assisted",
        "publication_status": "not_published",
        "auto_publish_allowed": False,
        "asin": resolved_asin,
        "original_product_url": original_product_url,
        "identity_resolution": identity_resolution,
        "fashion_enrichment": fashion_enrichment,
        "quality_and_content": quality_and_content,
        "draft": {
            "title": _pick("title"),
            "brand": _pick("brand"),
            "color": _pick("color"),
            "material": _pick("material"),
            "fit": _pick("fit"),
            "pattern": _pick("pattern"),
            "price": _pick("price"),
            "currency": _pick("currency"),
            "unknown_fields_preserved": True,
        },
        "ocr_evidence": ocr_meta,
        "images": {"accepted": accepted_images, "rejected": rejected_images},
        "affiliate_verification": aff_check,
        "customer_buy_url": affiliate_short_link if aff_check["customer_eligible"] else None,
        "price_history_allowed": False,
    }


def process_assisted_amazon_batch(
    items: list[dict[str, Any]],
    *,
    screenshot_ocr_fn: Optional[Any] = None,
    db: Optional[Session] = None,
    queue_uncertain_matches: bool = False,
    actor_id: str = "founder",
) -> dict[str, Any]:
    """AFC-03E — Sequential, fault-isolated batch wrapper over `prepare_assisted_amazon_draft()`.

    Zero new migrations, zero DB/R2 writes, zero auto-publish. Per-item failures and duplicates
    never corrupt or abort other items in the batch.
    """
    import base64

    from app.domain.services.affiliate_verification import extract_amazon_asin

    results: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    counts = {"prepared": 0, "duplicate": 0, "failed": 0}

    for idx, raw in enumerate(items):
        if not isinstance(raw, dict):
            counts["failed"] += 1
            results.append({"index": idx, "status": "failed", "error": "Item must be an object."})
            continue
        orig_url = str(raw.get("original_product_url") or "").strip()
        asin = str(raw.get("asin") or extract_amazon_asin(orig_url) or "").strip().upper()
        dedup_key = asin or orig_url.lower()
        if not dedup_key:
            counts["failed"] += 1
            results.append({"index": idx, "status": "failed", "error": "Missing original_product_url and ASIN."})
            continue
        if dedup_key in seen_keys:
            counts["duplicate"] += 1
            results.append({"index": idx, "asin": asin or None, "status": "duplicate", "error": "Duplicate item skipped."})
            continue
        seen_keys.add(dedup_key)

        screenshot_bytes = None
        if raw.get("screenshot_b64"):
            try:
                screenshot_bytes = base64.b64decode(str(raw["screenshot_b64"]), validate=True)
            except Exception:
                counts["failed"] += 1
                results.append({"index": idx, "asin": asin or None, "status": "failed", "error": "Invalid base64 screenshot."})
                continue

        try:
            draft_res = prepare_assisted_amazon_draft(
                original_product_url=orig_url,
                asin=asin,
                product_info=raw.get("product_info") if isinstance(raw.get("product_info"), dict) else None,
                screenshot_bytes=screenshot_bytes,
                screenshot_ocr_fn=screenshot_ocr_fn,
                authorized_images=raw.get("authorized_images") if isinstance(raw.get("authorized_images"), list) else None,
                affiliate_short_link=raw.get("affiliate_short_link"),
                expanded_destination_url=raw.get("expanded_destination_url"),
                founder_confirmed=bool(raw.get("founder_confirmed")),
                expected_variant_asin=raw.get("expected_variant_asin"),
                db=db,
                queue_uncertain_matches=queue_uncertain_matches,
                actor_id=actor_id,
            )
            counts["prepared"] += 1
            results.append({"index": idx, "asin": draft_res.get("asin"), "status": "prepared", "result": draft_res})
        except CatalogueError as exc:
            counts["failed"] += 1
            results.append({"index": idx, "asin": asin or None, "status": "failed", "code": exc.code, "error": exc.message})
        except Exception as exc:
            counts["failed"] += 1
            results.append({"index": idx, "asin": asin or None, "status": "failed", "error": str(exc)})

    return {
        "mode": "sequential_assisted_batch",
        "auto_publish_allowed": False,
        "price_history_allowed": False,
        "counts": counts,
        "total": len(items),
        "results": results,
    }
