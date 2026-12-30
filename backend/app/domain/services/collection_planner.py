"""AFC-02 — Autonomous Collection Planning Engine (no migrations, read-only DB analysis).

Reuses:
- `app.domain.catalogue_contract` (47 authoritative category pairs + 1,013 M3 knowledge index)
- `app.domain.services.source_acquisition` (WP-03 fail-closed SOURCE_REGISTRY)
- Existing ORM models (`CatalogueEntry`, `RetailerOffer`, `CatalogueKnowledgeMapping`)

Never activates unavailable sources, never auto-publishes, never fabricates discovered products.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.catalogue_contract import (
    load_knowledge_eligibility_index,
    valid_category_pairs,
)
from app.domain.services.source_acquisition import (
    SOURCE_REGISTRY,
    get_source_capability,
)

PLAN_SCHEMA_VERSION = "1.0"
DISCOVERY_TASK_SCHEMA_VERSION = "1.0"
DEFAULT_MARKET = "IN"
DEFAULT_CURRENCY = "INR"
MAX_CAMPAIGN_TARGET = 500
DEFAULT_BUDGET_SEGMENTS: tuple[tuple[str, Optional[int], Optional[int]], ...] = (
    ("budget", 0, 999),
    ("mid_range", 1000, 2499),
    ("premium", 2500, None),
)
DEFAULT_STYLES: tuple[str, ...] = ("smart_casual", "formal", "casual")
DEFAULT_OCCASIONS: tuple[str, ...] = ("office", "smart_casual", "weekend")
DEFAULT_COLORS: tuple[str, ...] = ("white", "light_blue", "navy", "beige", "olive")
DEFAULT_FITS: tuple[str, ...] = ("regular", "slim")
DEFAULT_REQUIRED_FIELDS: tuple[str, ...] = (
    "brand",
    "title",
    "primary_category",
    "primary_subcategory",
    "short_description",
    "material",
    "fit",
    "color",
)
# Autonomous discovery requires authorized external modes (never founder_studio/research_package alone).
_AUTONOMOUS_MODES = frozenset({"authorized_api", "approved_feed", "permitted_extract"})


class CollectionPlannerError(ValueError):
    """Raised when a collection objective violates authoritative taxonomy or safety rules."""


@dataclass(frozen=True)
class CollectionObjective:
    name: str
    target_count: int
    categories: tuple[tuple[str, str], ...]
    budget_min_inr: Optional[int] = None
    budget_max_inr: Optional[int] = None
    styles: tuple[str, ...] = DEFAULT_STYLES
    occasions: tuple[str, ...] = DEFAULT_OCCASIONS
    colors: tuple[str, ...] = DEFAULT_COLORS
    fits: tuple[str, ...] = DEFAULT_FITS
    market: str = DEFAULT_MARKET
    approved_source_ids: tuple[str, ...] = ()
    knowledge_doc_ids: tuple[str, ...] = ()
    required_fields: tuple[str, ...] = DEFAULT_REQUIRED_FIELDS
    require_approved_primary_image: bool = True
    require_https_offer: bool = True
    max_offer_age_days: int = 14
    max_attempts_per_task: int = 3
    existing_slot_keys: tuple[str, ...] = ()


def validate_collection_objective(obj: CollectionObjective) -> dict[str, Any]:
    """Validate objective against authoritative taxonomy, budget bounds, and M3 index."""
    if not obj.name or not obj.name.strip():
        raise CollectionPlannerError("Objective name is required.")
    if not isinstance(obj.target_count, int) or obj.target_count < 1 or obj.target_count > MAX_CAMPAIGN_TARGET:
        raise CollectionPlannerError(f"target_count must be an integer between 1 and {MAX_CAMPAIGN_TARGET}.")
    if not obj.categories:
        raise CollectionPlannerError("At least one (primary_category, primary_subcategory) pair is required.")
    if obj.budget_min_inr is not None and obj.budget_min_inr < 0:
        raise CollectionPlannerError("budget_min_inr cannot be negative.")
    if obj.budget_max_inr is not None and obj.budget_max_inr < 0:
        raise CollectionPlannerError("budget_max_inr cannot be negative.")
    if (
        obj.budget_min_inr is not None
        and obj.budget_max_inr is not None
        and obj.budget_min_inr > obj.budget_max_inr
    ):
        raise CollectionPlannerError("budget_min_inr cannot exceed budget_max_inr.")
    if obj.max_offer_age_days < 1:
        raise CollectionPlannerError("max_offer_age_days must be >= 1.")

    valid_pairs = valid_category_pairs()
    for cat, sub in obj.categories:
        if (cat, sub) not in valid_pairs:
            raise CollectionPlannerError(f"Invalid category pair: ({cat!r}, {sub!r}).")

    unknown_sources = [s for s in obj.approved_source_ids if get_source_capability(s) is None]
    if unknown_sources:
        raise CollectionPlannerError(f"Unknown source_id(s): {unknown_sources}.")

    knowledge_idx = load_knowledge_eligibility_index()
    valid_docs: list[str] = []
    invalid_docs: list[str] = []
    drift_docs: list[str] = []
    for doc_id in obj.knowledge_doc_ids:
        entry = knowledge_idx.get(doc_id)
        if entry is None:
            invalid_docs.append(doc_id)
        else:
            valid_docs.append(doc_id)
            if entry.authoritative_status != (entry.overlay_status or entry.authoritative_status):
                drift_docs.append(doc_id)
    if invalid_docs:
        raise CollectionPlannerError(f"Unknown M3 knowledge doc_id(s): {invalid_docs}.")

    return {
        "valid": True,
        "valid_knowledge_doc_ids": valid_docs,
        "knowledge_drift_doc_ids": drift_docs,
    }


def _budget_bucket(price: Optional[float]) -> str:
    if price is None:
        return "unknown"
    if price < 1000:
        return "budget"
    if price < 2500:
        return "mid_range"
    return "premium"


def _classify_sources(approved_source_ids: tuple[str, ...]) -> dict[str, Any]:
    pool = (
        [SOURCE_REGISTRY[s] for s in approved_source_ids]
        if approved_source_ids
        else list(SOURCE_REGISTRY.values())
    )
    enabled_autonomous = [
        c.source_id for c in pool if c.authorized and any(m in _AUTONOMOUS_MODES for m in c.supported_modes)
    ]
    assisted_fallback = [
        c.source_id for c in pool if c.authorized and c.source_id in ("founder_studio", "research_package")
    ]
    blocked = [c.source_id for c in pool if c.status == "BLOCKED_AUTH"]
    unconfigured = [c.source_id for c in pool if c.status == "NOT_CONFIGURED"]
    return {
        "enabled_autonomous_sources": sorted(enabled_autonomous),
        "assisted_fallback_sources": sorted(assisted_fallback),
        "blocked_sources": sorted(blocked),
        "unconfigured_sources": sorted(unconfigured),
        "autonomous_discovery_ready": len(enabled_autonomous) > 0,
    }


def analyze_catalogue_coverage(
    db: Session,
    objective: Optional[CollectionObjective] = None,
) -> dict[str, Any]:
    """Read-only coverage analysis keeping published, draft, and unavailable strictly separate."""
    from app.infrastructure.db.models import (
        CatalogueEntry,
        CatalogueKnowledgeMapping,
        RetailerOffer,
    )

    entries = db.execute(select(CatalogueEntry)).scalars().all()
    offers = db.execute(select(RetailerOffer)).scalars().all()
    mappings = db.execute(select(CatalogueKnowledgeMapping)).scalars().all()

    offers_by_product: dict[str, list[Any]] = {}
    for off in offers:
        offers_by_product.setdefault(str(off.product_id), []).append(off)
    mapped_entry_ids = {str(m.entry_id) for m in mappings}

    counts = {"published": 0, "draft": 0, "unavailable": 0}
    pub_by_pair: dict[str, int] = {}
    draft_by_pair: dict[str, int] = {}
    budget_dist = {"budget": 0, "mid_range": 0, "premium": 0, "unknown": 0}
    colors_seen: set[str] = set()
    fits_seen: set[str] = set()
    occasions_seen: set[str] = set()
    missing_knowledge_mapping_published: list[str] = []
    existing_codes: set[str] = set()

    for e in entries:
        existing_codes.add(e.collection_code)
        pair_key = f"{e.primary_category} / {e.primary_subcategory}"
        pub_status = (e.publication_status or "").lower()
        rev_status = (e.review_status or "").lower()
        details = e.extension_payload if isinstance(e.extension_payload, dict) else {}

        if pub_status == "published" and rev_status == "approved":
            counts["published"] += 1
            pub_by_pair[pair_key] = pub_by_pair.get(pair_key, 0) + 1
            if str(e.id) not in mapped_entry_ids:
                missing_knowledge_mapping_published.append(e.collection_code)
            for c in details.get("colors") or []:
                if isinstance(c, str) and c.strip():
                    colors_seen.add(c.strip().lower())
            if isinstance(details.get("color"), str) and details["color"].strip():
                colors_seen.add(details["color"].strip().lower())
            if isinstance(details.get("fit"), str) and details["fit"].strip():
                fits_seen.add(details["fit"].strip().lower())
            for occ in details.get("occasions") or []:
                if isinstance(occ, str) and occ.strip():
                    occasions_seen.add(occ.strip().lower())
            prod_offers = offers_by_product.get(str(e.target_product_id), []) if e.target_product_id else []
            prices = [float(o.price) for o in prod_offers if o.price is not None and o.in_stock]
            bucket = _budget_bucket(min(prices) if prices else None)
            budget_dist[bucket] += 1
        elif pub_status in ("unpublished", "archived", "removed", "rights_takedown"):
            counts["unavailable"] += 1
        else:
            counts["draft"] += 1
            draft_by_pair[pair_key] = draft_by_pair.get(pair_key, 0) + 1

    target_pairs = list(objective.categories) if objective else sorted(valid_category_pairs())
    missing_categories = [
        f"{c} / {s}" for c, s in target_pairs if pub_by_pair.get(f"{c} / {s}", 0) == 0
    ]
    missing_budget_segments = [seg for seg in ("budget", "mid_range", "premium") if budget_dist[seg] == 0]
    missing_colors = [c for c in (objective.colors if objective else DEFAULT_COLORS) if c.lower() not in colors_seen]
    missing_fits = [f for f in (objective.fits if objective else DEFAULT_FITS) if f.lower() not in fits_seen]
    missing_occasions = [o for o in (objective.occasions if objective else DEFAULT_OCCASIONS) if o.lower() not in occasions_seen]

    return {
        "counts": counts,
        "published_by_category": pub_by_pair,
        "draft_by_category": draft_by_pair,
        "missing_categories": missing_categories,
        "budget_distribution_published": budget_dist,
        "missing_budget_segments": missing_budget_segments,
        "missing_colors": missing_colors,
        "missing_fits": missing_fits,
        "missing_occasions": missing_occasions,
        "missing_knowledge_mapping_published": sorted(missing_knowledge_mapping_published),
        "existing_collection_codes": sorted(existing_codes),
    }


def _slot_budget_range(idx: int, obj: CollectionObjective) -> tuple[Optional[int], Optional[int], str]:
    if obj.budget_min_inr is not None or obj.budget_max_inr is not None:
        return obj.budget_min_inr, obj.budget_max_inr, "constrained"
    label, lo, hi = DEFAULT_BUDGET_SEGMENTS[idx % len(DEFAULT_BUDGET_SEGMENTS)]
    return lo, hi, label


def _stable_id(prefix: str, payload: str) -> str:
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:10].upper()
    return f"{prefix}-{digest}"


def generate_collection_plan(
    objective: CollectionObjective,
    coverage: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Generate a deterministic collection plan and AFC-03 discovery tasks (no fake products)."""
    validation = validate_collection_objective(objective)
    source_status = _classify_sources(objective.approved_source_ids)
    plan_status = "READY_FOR_DISCOVERY" if source_status["autonomous_discovery_ready"] else "SOURCE_BLOCKED"

    # Prevent duplicate requirements by tracking normalized slot keys + caller-provided existing keys
    seen_slot_keys = set(k.strip().lower() for k in objective.existing_slot_keys if k.strip())
    slots: list[dict[str, Any]] = []
    discovery_tasks: list[dict[str, Any]] = []
    skipped_duplicates: list[str] = []

    categories = list(objective.categories)
    styles = list(objective.styles or DEFAULT_STYLES)
    occasions = list(objective.occasions or DEFAULT_OCCASIONS)
    colors = list(objective.colors or DEFAULT_COLORS)
    fits = list(objective.fits or DEFAULT_FITS)

    for idx in range(objective.target_count):
        cat, sub = categories[idx % len(categories)]
        style = styles[idx % len(styles)]
        occasion = occasions[idx % len(occasions)]
        color = colors[idx % len(colors)]
        fit = fits[idx % len(fits)]
        b_min, b_max, b_label = _slot_budget_range(idx, objective)

        slot_key = f"{cat}|{sub}|{style}|{color}|{fit}|{b_label}|{idx}".lower()
        dedup_key = f"{cat}|{sub}|{style}|{color}|{fit}|{b_label}".lower()
        if dedup_key in seen_slot_keys:
            skipped_duplicates.append(dedup_key)
            continue
        seen_slot_keys.add(dedup_key)

        slot_id = _stable_id("SLOT", f"{objective.name}:{slot_key}")
        task_id = _stable_id("TASK", f"{slot_id}:{DISCOVERY_TASK_SCHEMA_VERSION}")
        budget_phrase = (
            f"under INR {b_max}" if b_min in (None, 0) and b_max is not None
            else f"INR {b_min}-{b_max}" if b_min is not None and b_max is not None
            else f"from INR {b_min}" if b_min is not None
            else "any budget"
        )
        query = f"men {color.replace('_', ' ')} {fit} fit {style.replace('_', ' ')} {sub.lower()} {budget_phrase} {objective.market}"

        slot = {
            "slot_id": slot_id,
            "dedup_key": dedup_key,
            "primary_category": cat,
            "primary_subcategory": sub,
            "style": style,
            "occasion": occasion,
            "color": color,
            "fit": fit,
            "budget_segment": b_label,
            "budget_min_inr": b_min,
            "budget_max_inr": b_max,
            "market": objective.market,
            "currency": DEFAULT_CURRENCY,
            "required_fields": list(objective.required_fields),
            "knowledge_doc_ids": validation["valid_knowledge_doc_ids"],
            "visual_requirements": {
                "require_approved_primary_image": objective.require_approved_primary_image,
                "rights_status_required": "approved_for_public",
                "allow_unlicensed_rehosting": False,
            },
            "offer_requirements": {
                "require_https_offer": objective.require_https_offer,
                "currency": DEFAULT_CURRENCY,
                "max_offer_age_days": objective.max_offer_age_days,
            },
            "auto_publish_allowed": False,
        }
        slots.append(slot)

        discovery_tasks.append({
            "schema_version": DISCOVERY_TASK_SCHEMA_VERSION,
            "task_id": task_id,
            "slot_id": slot_id,
            "primary_category": cat,
            "primary_subcategory": sub,
            "research_query": query,
            "is_discovered_product": False,
            "search_constraints": {
                "market": objective.market,
                "currency": DEFAULT_CURRENCY,
                "budget_min_inr": b_min,
                "budget_max_inr": b_max,
                "style": style,
                "occasion": occasion,
                "color": color,
                "fit": fit,
            },
            "source_status": plan_status,
            "approved_autonomous_sources": source_status["enabled_autonomous_sources"],
            "assisted_fallback_sources": source_status["assisted_fallback_sources"],
            "source_authorization_required": True,
            "required_product_facts": list(objective.required_fields),
            "identity_evidence_requirements": ["brand", "source_product_id", "article_id_or_gtin_when_available"],
            "image_rights_requirements": ["approved_for_public", "per_asset_provenance"],
            "buying_link_requirements": ["https_only", "product_specific_url", "utc_last_checked_at"],
            "limits": {
                "max_attempts": objective.max_attempts_per_task,
                "max_candidates_per_task": 5,
            },
            "completion_conditions": [
                "permitted_source_accessed_or_blocked_recorded",
                "json_v1_package_validated",
                "no_auto_publish",
            ],
        })

    category_dist: dict[str, int] = {}
    budget_dist: dict[str, int] = {}
    for s in slots:
        pk = f"{s['primary_category']} / {s['primary_subcategory']}"
        category_dist[pk] = category_dist.get(pk, 0) + 1
        budget_dist[s["budget_segment"]] = budget_dist.get(s["budget_segment"], 0) + 1

    plan_hash = hashlib.sha256(
        json.dumps([s["slot_id"] for s in slots], sort_keys=True).encode("utf-8")
    ).hexdigest()[:12].upper()

    return {
        "schema_version": PLAN_SCHEMA_VERSION,
        "plan_id": f"PLAN-{plan_hash}",
        "status": plan_status,
        "auto_publish_enabled": False,
        "objective": asdict(objective),
        "source_capabilities": source_status,
        "knowledge_drift_doc_ids": validation["knowledge_drift_doc_ids"],
        "coverage_snapshot": coverage,
        "category_distribution": category_dist,
        "budget_distribution": budget_dist,
        "skipped_duplicate_slots": skipped_duplicates,
        "slots": slots,
        "discovery_tasks": discovery_tasks,
        "completion_criteria": [
            "Every slot resolved via authorized source OR recorded explicitly as SOURCE_BLOCKED",
            "All generated records land strictly as not_published drafts pending founder approval",
        ],
    }
