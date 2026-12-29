"""VC-06 Shared Appearance Intelligence Adapter.

Connects published Unified Catalogue entries (Families A-E) to the existing
M2 -> M3 -> M4 -> M5 pipeline without creating a competing decision engine:
- D1: preserves authoritative M3 eligibility; never exposes draft/dev-only docs.
- D4: excludes stale (>14d) and unverified offers from budget/price guarantees.
- POL-14: never claims guaranteed physical fit or manufactures suitability scores.
- OW-1: wardrobe recreation is strictly scoped to the authenticated owner.
- DEMAND_SIGNAL_AVAILABLE = False preserved.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.catalogue_service import (
    is_entry_customer_eligible,
    serialize_entry_detail,
)
from app.domain.catalogue_contract import (
    load_knowledge_eligibility_index,
)
from app.infrastructure.db.models import (
    CatalogueEntry,
    CatalogueKnowledgeMapping,
    LookComponent,
    WardrobeItems,
)

# VC-06E Validation event taxonomy (distinguishes impression -> verified outcome)
VALIDATION_EVENT_STAGE: dict[str, str] = {
    "catalogue_impression": "impression",
    "catalogue_card_selected": "interest",
    "catalogue_detail_viewed": "interest",
    "catalogue_saved": "intent",
    "catalogue_unsaved": "intent",
    "catalogue_stylist_handoff": "intent",
    "catalogue_tryon_initiated": "intent",
    "catalogue_look_recreated": "intent",
    "catalogue_offer_clicked": "intent",
    "catalogue_recommendation_selected": "intent",
    "catalogue_feedback_submitted": "completed_action",
    "catalogue_task_completed": "completed_action",
    "catalogue_outcome_verified": "verified_outcome",
}

_MAINTENANCE_RANK = {"low": 1, "medium": 2, "high": 3}


@dataclass(frozen=True)
class UserDecisionContext:
    """Minimal supported subset of M2 customer context consumed by VC-06."""

    budget_max: Optional[float] = None
    excluded_colors: frozenset[str] = frozenset()
    excluded_categories: frozenset[str] = frozenset()
    hair_texture: Optional[str] = None
    beard_coverage: Optional[str] = None
    maintenance_max: Optional[str] = None
    preferred_colors: frozenset[str] = frozenset()
    occasion: Optional[str] = None


def resolve_entry_knowledge(db: Session, entry_id: UUID) -> dict[str, Any]:
    """Resolve canonical M3 mappings with D1 customer-eligibility enforcement."""
    k_index = load_knowledge_eligibility_index()
    mappings = db.execute(
        select(CatalogueKnowledgeMapping).where(CatalogueKnowledgeMapping.entry_id == entry_id)
    ).scalars().all()
    eligible: list[dict[str, Any]] = []
    withheld_count = 0
    for m in mappings:
        info = k_index.get(m.canonical_doc_id)
        if info is not None and info.customer_eligible:
            eligible.append(
                {
                    "doc_id": info.doc_id,
                    "label": info.label,
                    "entity_kind": info.entity_kind,
                    "mapping_role": m.mapping_role,
                    "source_layer": info.source_layer,
                }
            )
        else:
            withheld_count += 1
    return {
        "eligible_knowledge": eligible,
        "withheld_ineligible_count": withheld_count,
    }


def _evaluate_entry_against_context(
    entry_data: dict[str, Any],
    ctx: UserDecisionContext,
) -> tuple[bool, list[str], list[str]]:
    """Apply hard exclusions, strict budget, D1/POL-14 guards.

    Returns (eligible, reasons, limitations). Never manufactures percentages.
    """
    reasons: list[str] = []
    limitations: list[str] = ["No guaranteed physical fit (POL-14)."]
    ext = entry_data.get("extension_payload") or {}
    family = entry_data.get("content_family")
    cat_l = (entry_data.get("primary_category") or "").lower()
    subcat_l = (entry_data.get("primary_subcategory") or "").lower()

    # Hard category exclusions
    if ctx.excluded_categories and (
        cat_l in ctx.excluded_categories or subcat_l in ctx.excluded_categories
    ):
        return False, [], [f"Excluded by user category preference ({cat_l})."]

    # Hard color exclusions
    raw_colors = ext.get("prod_colors") or []
    item_colors = {str(c).strip().lower() for c in (raw_colors if isinstance(raw_colors, list) else [raw_colors]) if str(c).strip()}
    if ctx.excluded_colors and item_colors.intersection(ctx.excluded_colors):
        return False, [], ["Excluded by user color exclusion."]
    if ctx.preferred_colors and item_colors.intersection(ctx.preferred_colors):
        reasons.append("Matches preferred color.")

    # Strict budget constraint on Family A (stale/unverified offers already filtered out)
    if family == "A" and ctx.budget_max is not None:
        fresh_prices = [
            o["price"]
            for o in (entry_data.get("offers") or [])
            if o.get("price") is not None and o.get("include_in_price_comparison")
        ]
        if not fresh_prices:
            limitations.append("Price unverified or stale; cannot guarantee budget fit.")
        elif min(fresh_prices) > ctx.budget_max:
            return False, [], [f"Exceeds strict budget of {ctx.budget_max:.0f}."]
        else:
            reasons.append(f"Within budget ({min(fresh_prices):.0f} <= {ctx.budget_max:.0f}).")

    # Hairstyle / Beard context checks (Family B)
    if family == "B":
        compat_textures = ext.get("app_texture_compat") or []
        if ctx.hair_texture and compat_textures:
            norm_tex = {str(t).strip().lower() for t in compat_textures}
            if ctx.hair_texture.lower() in norm_tex:
                reasons.append(f"Compatible with {ctx.hair_texture} hair texture.")
            elif "unknown" not in norm_tex:
                limitations.append(f"Typically suited for {', '.join(sorted(norm_tex))} hair.")
        maint = str(ext.get("app_maintenance_level") or "").lower()
        if ctx.maintenance_max and maint in _MAINTENANCE_RANK:
            if _MAINTENANCE_RANK[maint] > _MAINTENANCE_RANK.get(ctx.maintenance_max.lower(), 3):
                return False, [], [f"Requires {maint} maintenance (above user max {ctx.maintenance_max})."]
            reasons.append(f"Maintenance level '{maint}' fits preference.")
        if subcat_l in ("beard styles", "moustache styles") and not ctx.beard_coverage:
            limitations.append("Beard coverage unknown — withholding suitability claim.")

    # Trend honesty guard (Family E)
    if family == "E":
        limitations.append("Editorial observation only — DEMAND_SIGNAL_AVAILABLE = False.")
        if ext.get("trd_evidence_confidence") == "low":
            limitations.append("Low evidence confidence; do not treat as verified market demand.")

    # Missing garment measurements / fit guard (POL-14)
    if family == "A" and not ext.get("prod_fit"):
        limitations.append("Fit/measurements unspecified — verify sizing with retailer.")

    return True, reasons, limitations


def retrieve_published_candidates(
    db: Session,
    *,
    families: Optional[list[str]] = None,
    category: Optional[str] = None,
    surface: Optional[str] = None,
    ctx: Optional[UserDecisionContext] = None,
    limit: int = 20,
    recent_hours: int = 24,
    max_days: int = 14,
) -> dict[str, Any]:
    """Family-aware candidate retrieval over published catalogue entries."""
    decision_ctx = ctx or UserDecisionContext()
    stmt = select(CatalogueEntry).where(
        CatalogueEntry.review_status == "approved",
        CatalogueEntry.publication_status == "published",
    )
    if families:
        stmt = stmt.where(CatalogueEntry.content_family.in_([f.upper() for f in families]))
    if category:
        stmt = stmt.where(CatalogueEntry.primary_category == category)

    rows = db.execute(stmt.order_by(CatalogueEntry.published_at.desc())).scalars().all()
    candidates: list[dict[str, Any]] = []
    excluded_count = 0
    for row in rows:
        if surface and surface not in (row.surface_targets or []):
            continue
        if not is_entry_customer_eligible(db, row):
            continue
        ser = serialize_entry_detail(
            db,
            row,
            customer_view=True,
            recent_hours=recent_hours,
            max_days=max_days,
        )
        ok, reasons, limitations = _evaluate_entry_against_context(ser, decision_ctx)
        if not ok:
            excluded_count += 1
            continue
        candidates.append(
            {
                "entry": ser,
                "candidate_role": {
                    "A": "commercial_product",
                    "B": "appearance_reference",
                    "C": "composite_look",
                    "D": "educational_context",
                    "E": "trend_context",
                }.get(row.content_family, "unknown"),
                "match_reasons": reasons,
                "limitations": limitations,
                "suitability_score": None,  # Never fabricated
            }
        )
        if len(candidates) >= limit:
            break

    return {
        "candidates": candidates,
        "count": len(candidates),
        "excluded_by_constraints": excluded_count,
        "demand_signal_available": False,
    }


def build_stylist_context_from_entry(
    db: Session,
    *,
    entry: CatalogueEntry,
    user_question: str,
    selected_variant_id: Optional[str] = None,
    recent_hours: int = 24,
    max_days: int = 14,
) -> dict[str, Any]:
    """Resolve authoritative entry data for AI Stylist handoff (never trusts client copy)."""
    if not is_entry_customer_eligible(db, entry):
        raise ValueError("Only published, rights-cleared entries may be sent to AI Stylist.")
    ser = serialize_entry_detail(
        db,
        entry,
        customer_view=True,
        recent_hours=recent_hours,
        max_days=max_days,
    )
    k = resolve_entry_knowledge(db, entry.id)
    selected_variant = None
    if selected_variant_id:
        selected_variant = next(
            (v for v in ser["variants"] if v["id"] == selected_variant_id), None
        )
    return {
        "authoritative": True,
        "entry_id": ser["id"],
        "collection_code": ser["collection_code"],
        "content_family": ser["content_family"],
        "primary_category": ser["primary_category"],
        "primary_subcategory": ser["primary_subcategory"],
        "title": ser["title"],
        "short_description": ser["short_description"],
        "selected_variant": selected_variant,
        "eligible_attributes": ser["extension_payload"],
        "eligible_knowledge": k["eligible_knowledge"],
        "withheld_ineligible_knowledge": k["withheld_ineligible_count"],
        "user_question": user_question.strip(),
        "demand_signal_available": False,
    }


def recreate_look_against_wardrobe(
    db: Session,
    *,
    look_entry: CatalogueEntry,
    user_id: UUID,
) -> dict[str, Any]:
    """Strictly owner-scoped (OW-1) wardrobe match for Family C composite looks."""
    owned_items = db.execute(
        select(WardrobeItems).where(WardrobeItems.user_id == user_id)
    ).scalars().all()
    owned_names = [
        (i, (i.name or "").strip().lower(), (i.category_id or "").strip().lower())
        for i in owned_items
    ]

    comps = db.execute(
        select(LookComponent)
        .where(LookComponent.look_entry_id == look_entry.id)
        .order_by(LookComponent.sort_order.asc())
    ).scalars().all()

    slots: list[dict[str, Any]] = []
    for c in comps:
        comp_entry = db.get(CatalogueEntry, c.component_entry_id) if c.component_entry_id else None
        comp_eligible = comp_entry is not None and is_entry_customer_eligible(db, comp_entry)
        target_label = (comp_entry.title if comp_eligible else (c.placeholder_label or c.slot_name)).lower()
        target_subcat = (comp_entry.primary_subcategory if comp_eligible else c.slot_name).lower()
        matched_item = None
        for item, nm, cat_id in owned_names:
            if (target_subcat and target_subcat in nm) or (target_label and any(w in nm for w in target_label.split() if len(w) > 3)) or (cat_id and cat_id in target_subcat):
                matched_item = {"id": str(item.id), "name": item.name}
                break
        slots.append(
            {
                "slot_name": c.slot_name,
                "is_required": c.is_required,
                "component_collection_code": comp_entry.collection_code if comp_eligible else None,
                "component_title": comp_entry.title if comp_eligible else (c.placeholder_label or "Unavailable component"),
                "status": "owned" if matched_item else "missing",
                "matched_wardrobe_item": matched_item,
            }
        )
    return {
        "look_collection_code": look_entry.collection_code,
        "owned_count": sum(1 for s in slots if s["status"] == "owned"),
        "missing_count": sum(1 for s in slots if s["status"] == "missing"),
        "slots": slots,
    }


def get_related_published_entries(
    db: Session,
    *,
    entry: CatalogueEntry,
    limit: int = 8,
    recent_hours: int = 24,
    max_days: int = 14,
) -> list[dict[str, Any]]:
    """Return published related entries using category/tag overlap (never hardcoded IDs)."""
    candidates = db.execute(
        select(CatalogueEntry).where(
            CatalogueEntry.id != entry.id,
            CatalogueEntry.review_status == "approved",
            CatalogueEntry.publication_status == "published",
        )
    ).scalars().all()
    src_tags = set(entry.secondary_tags or [])
    scored: list[tuple[int, CatalogueEntry]] = []
    for c in candidates:
        if not is_entry_customer_eligible(db, c):
            continue
        score = 0
        if c.primary_category == entry.primary_category:
            score += 2
        if c.content_family == "C" and entry.content_family == "A":
            score += 2
        overlap = src_tags.intersection(set(c.secondary_tags or []))
        score += len(overlap)
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda pair: (-pair[0], pair[1].title))
    return [
        serialize_entry_detail(
            db,
            c,
            customer_view=True,
            recent_hours=recent_hours,
            max_days=max_days,
        )
        for _, c in scored[:limit]
    ]
