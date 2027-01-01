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


_CLOTHING_COLOR_COMPAT: dict[str, list[str]] = {
    "coral dust": ["cream", "beige", "off-white", "navy", "charcoal", "olive"],
    "beige": ["navy", "olive", "charcoal", "white", "black", "brown", "indigo"],
    "white": ["navy", "charcoal", "black", "olive", "beige", "indigo"],
    "navy": ["white", "grey", "beige", "khaki", "camel"],
    "black": ["white", "grey", "charcoal", "olive", "indigo"],
    "blue": ["white", "beige", "grey", "navy", "khaki"],
}

_CLOTHING_COMPAT_BY_SUBCAT: dict[str, dict[str, Any]] = {
    "shirts": {
        "style_classification": ["smart-casual", "business-casual"],
        "occasion_suitability": ["office", "smart-casual outing", "daytime dinner"],
        "formality_level": "smart_casual",
        "seasonal_suitability": ["all_season"],
        "layering_compatibility": ["under blazer", "under lightweight jacket", "open over crew tee"],
        "compatible_garments": ["chinos", "tailored trousers", "dark denim"],
        "compatible_footwear": ["loafers", "white sneakers", "derby shoes"],
        "compatible_accessories": ["leather belt", "minimal watch"],
        "outfit_compositions": ["Oxford shirt + beige chinos + loafers", "Oxford shirt + navy trousers + white sneakers"],
    },
    "t_shirts_and_polos": {
        "style_classification": ["casual", "smart-casual"],
        "occasion_suitability": ["casual", "weekend outing", "smart-casual outing"],
        "formality_level": "casual_to_smart_casual",
        "seasonal_suitability": ["all_season", "summer", "spring"],
        "layering_compatibility": ["under unstructured blazer", "under lightweight overshirt", "standalone"],
        "compatible_garments": ["navy chinos", "olive chinos", "charcoal trousers", "dark indigo jeans"],
        "compatible_footwear": ["white low-top sneakers", "navy canvas sneakers", "suede loafers"],
        "compatible_accessories": ["minimal watch", "leather or woven belt", "wayfarer sunglasses"],
        "outfit_compositions": [
            "Polo + navy chinos + white low-top sneakers",
            "Polo + olive chinos + brown leather belt + minimal watch",
            "Polo + dark indigo jeans + suede loafers (smart casual)",
        ],
    },
    "footwear": {
        "style_classification": ["everyday", "smart-casual"],
        "occasion_suitability": ["casual", "smart-casual outing"],
        "formality_level": "casual_to_smart_casual",
        "seasonal_suitability": ["all_season"],
        "layering_compatibility": None,
        "compatible_garments": ["chinos", "jeans", "tailored trousers"],
        "compatible_footwear": None,
        "compatible_accessories": ["matching belt", "no-show or dress socks"],
        "outfit_compositions": None,
    },
}


def enrich_product_fashion_intelligence(
    *,
    primary_category: str,
    primary_subcategory: str,
    verified_facts: Optional[dict[str, Any]] = None,
    unverified_observations: Optional[dict[str, Any]] = None,
    source_conflicts: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """AFC-07 — Deterministic, evidence-governed general fashion intelligence enrichment.

    - Reuses authoritative M3 eligibility index (`load_knowledge_eligibility_index()`).
    - Separates verified facts, unverified OCR/draft observations, M3 rules, derived guidance, and unknowns.
    - Never promotes generated content into M3, never infers customer traits, never guarantees physical fit (POL-14).
    - Category-aware: does not force clothing attributes onto footwear, accessories, hairstyles, or grooming.
    """
    vf = {k: v for k, v in (verified_facts or {}).items() if v not in (None, "")}
    uo = {k: v for k, v in (unverified_observations or {}).items() if v not in (None, "")}
    merged_text = " ".join(str(v) for v in (*vf.values(), *uo.values(), primary_category, primary_subcategory)).lower()

    cat_l = (primary_category or "").strip().lower()
    subcat_l = (primary_subcategory or "").strip().lower()
    is_clothing = cat_l in ("clothing", "apparel", "tops", "bottoms", "outerwear")
    is_footwear = cat_l in ("footwear", "shoes") or subcat_l in ("footwear", "shoes", "sneakers", "loafers")

    # Match strictly against customer-eligible authoritative M3 docs (zero auto-promotion).
    k_index = load_knowledge_eligibility_index()
    m3_refs: list[dict[str, Any]] = []
    seen_docs: set[str] = set()
    for info in sorted(k_index.values(), key=lambda x: x.doc_id):
        if not info.customer_eligible:
            continue
        label_l = (info.label or "").strip().lower()
        doc_tokens = info.doc_id.replace("term-", "").replace("alias-", "").replace("-", " ").strip().lower()
        tok_parts = [t for t in doc_tokens.split() if len(t) >= 3]
        if (
            (doc_tokens and len(doc_tokens) >= 4 and doc_tokens in merged_text)
            or (len(tok_parts) >= 2 and all(t in merged_text for t in tok_parts))
            or (label_l and len(label_l) >= 4 and label_l in merged_text)
        ):
            if info.doc_id not in seen_docs:
                seen_docs.add(info.doc_id)
                m3_refs.append({
                    "doc_id": info.doc_id,
                    "label": info.label,
                    "entity_kind": info.entity_kind,
                    "source_layer": info.source_layer,
                    "provenance": "existing_m3_authoritative",
                })

    # Category-specific derived general guidance (never personalized, never presented as manufacturer fact).
    if is_clothing and any(t in subcat_l for t in ("polo", "t-shirt", "tshirt")):
        compat_key = "t_shirts_and_polos"
    elif is_clothing and "shirt" in subcat_l:
        compat_key = "shirts"
    elif is_footwear:
        compat_key = "footwear"
    else:
        compat_key = ""
    rule = _CLOTHING_COMPAT_BY_SUBCAT.get(compat_key, {})
    raw_color = str(vf.get("color") or uo.get("color") or "").strip().lower()
    compatible_colors = _CLOTHING_COLOR_COMPAT.get(raw_color) if (is_clothing or is_footwear) else None

    # Track unknown / unsupported attributes explicitly (never fabricate).
    unknowns: list[str] = []
    expected_keys = ("material", "cotton_percentage", "fabric_gsm", "body_measurements", "pattern", "fit", "size") if is_clothing else ("size", "material")
    for k in expected_keys:
        if k not in vf and k not in uo:
            unknowns.append(k)

    # Detect conflicts between verified facts and unverified observations plus source-level conflicts.
    conflicts: list[dict[str, Any]] = list(source_conflicts or [])
    for k in set(vf).intersection(uo):
        if str(vf[k]).strip().lower() != str(uo[k]).strip().lower():
            conflicts.append({"field": k, "verified_fact": vf[k], "unverified_observation": uo[k]})

    has_verified_source = len(vf) > 0
    return {
        "schema_version": "afc07.enrichment.v1",
        "category": primary_category,
        "subcategory": primary_subcategory,
        "enrichment_scope": "clothing" if is_clothing else ("footwear" if is_footwear else "non_clothing"),
        "provenance_buckets": {
            "verified_facts": vf,
            "unverified_observations": uo,
            "m3_knowledge_refs": m3_refs,
            "derived_general_guidance": {
                "source_layer": "derived_general_guidance",
                "style_classification": rule.get("style_classification"),
                "occasion_suitability": rule.get("occasion_suitability"),
                "formality_level": rule.get("formality_level"),
                "seasonal_suitability": rule.get("seasonal_suitability"),
                "layering_compatibility": rule.get("layering_compatibility"),
                "compatible_colors": compatible_colors,
                "compatible_garments": rule.get("compatible_garments"),
                "compatible_footwear": rule.get("compatible_footwear"),
                "compatible_accessories": rule.get("compatible_accessories"),
                "outfit_compositions": rule.get("outfit_compositions"),
                "fit_guarantee": False,
                "personal_recommendation": False,
            },
            "unknown_attributes": sorted(unknowns),
        },
        "conflicts": conflicts,
        "confidence": "medium" if (has_verified_source and m3_refs) else ("low" if (uo or m3_refs) else "unknown"),
        "limitations": [
            "General product intelligence only — not personalized to an individual customer.",
            "No guaranteed physical fit (POL-14).",
            "Derived styling guidance is not a verified manufacturer fact.",
        ],
        "promotes_to_m3": False,
        "authorizes_publication": False,
        "modifies_affiliate_status": False,
        "modifies_visual_rights": False,
    }


def assess_product_quality_and_content(
    *,
    enrichment: dict[str, Any],
    identity_resolution: Optional[dict[str, Any]] = None,
    affiliate_verification: Optional[dict[str, Any]] = None,
    accepted_images_count: int = 0,
    rejected_images_count: int = 0,
    source_governance: Optional[dict[str, Any]] = None,
    variant_valid: bool = True,
) -> dict[str, Any]:
    """AFC-08 — Source-neutral quality assessment, hard compliance gates, and non-fabricated draft content.

    - Quality dimensions are advisory only; NO score can bypass hard compliance gates.
    - Never fabricates specs, ratings, reviews, discounts, availability, fit guarantees, or M2/M4 recommendations.
    - Supports future Amazon, Admitad, and direct-brand feeds via `source_governance`.
    """
    pb = enrichment.get("provenance_buckets") or {}
    vf = pb.get("verified_facts") or {}
    uo = pb.get("unverified_observations") or {}
    m3_refs = pb.get("m3_knowledge_refs") or []
    guidance = pb.get("derived_general_guidance") or {}
    unknowns = pb.get("unknown_attributes") or []
    conflicts = enrichment.get("conflicts") or []
    id_res = identity_resolution or {}
    aff = affiliate_verification or {}
    sg = dict(source_governance or {})

    # 1. Hard compliance gates (non-bypassable by any quality score or content edit)
    hard_blockers: list[str] = []
    if accepted_images_count < 1:
        hard_blockers.append("MISSING_VISUAL_RIGHTS")
    if id_res.get("status") == "CONFLICT" or id_res.get("conflict_reasons"):
        hard_blockers.append("HARD_IDENTITY_CONFLICT")
    if not variant_valid:
        hard_blockers.append("INVALID_VARIANT_OWNERSHIP")
    if aff and not aff.get("customer_eligible"):
        hard_blockers.append(str(aff.get("status") or "AFFILIATE_INELIGIBLE"))
    if sg.get("takedown_required") is True:
        hard_blockers.append("SOURCE_TAKEDOWN_REQUIRED")
    if sg.get("ad_space_authorized") is False:
        hard_blockers.append("AD_SPACE_NOT_AUTHORIZED")

    # 2. Advisory quality assessment dimensions (no arbitrary hidden auto-publish threshold)
    title = str(vf.get("title") or uo.get("title") or "").strip()
    brand = str(vf.get("brand") or uo.get("brand") or "").strip()
    specs = {
        k: vf[k]
        for k in ("brand", "color", "material", "fit", "pattern", "season", "sleeve", "collar")
        if k in vf
    }
    dimensions = {
        "identity_accuracy": "pass" if id_res.get("status") in ("EXACT_MATCH", "NO_MATCH", None, "NOT_EVALUATED") else "warn",
        "attribute_completeness": f"{len(specs)} verified specs / {len(unknowns)} unknown",
        "evidence_reliability": "verified_plus_ocr" if (vf and uo) else ("verified_only" if vf else ("ocr_only" if uo else "missing")),
        "source_consistency": "conflict" if conflicts else "consistent",
        "variant_consistency": "pass" if variant_valid else "blocked",
        "fashion_knowledge_applicability": f"{len(m3_refs)} authoritative M3 refs",
        "knowledge_provenance": "separated_5_bucket",
        "visual_rights_integrity": "pass" if accepted_images_count >= 1 else "blocked",
        "affiliate_eligibility": "pass" if aff.get("customer_eligible") else "blocked",
        "retailer_permissions": "blocked" if hard_blockers else "pass",
        "content_accuracy": "pass" if (title and not conflicts) else "warn",
        "customer_presentation_readiness": "blocked" if hard_blockers else "draft_ready",
    }

    # 3. Structured non-fabricated draft content (derived guidance kept strictly separate)
    summary_parts = [p for p in [brand, vf.get("color"), vf.get("material"), vf.get("fit")] if p]
    summary = (
        f"{title} ({', '.join(str(p) for p in summary_parts)})."
        if (title and summary_parts)
        else (title or None)
    )
    highlights = [f"{k.replace('_', ' ').title()}: {v}" for k, v in specs.items()]

    return {
        "schema_version": "afc08.quality_content.v1",
        "dimensions": dimensions,
        "hard_compliance_blockers": hard_blockers,
        "publication_eligible": len(hard_blockers) == 0,
        "auto_publish_allowed": False,
        "source_governance": {
            "source_program_id": sg.get("source_program_id"),
            "ad_space_authorized": sg.get("ad_space_authorized"),
            "permitted_traffic_types": sg.get("permitted_traffic_types"),
            "image_modification_restrictions": sg.get("image_modification_restrictions"),
            "data_retention_policy": sg.get("data_retention_policy"),
            "takedown_required": bool(sg.get("takedown_required", False)),
        },
        "generated_content": {
            "customer_title": title or None,
            "summary": summary,
            "highlights": highlights,
            "specifications": specs,  # Verified manufacturer/listing facts ONLY
            "styling_guidance": {
                "source_layer": "derived_general_guidance",
                "occasion_suitability": guidance.get("occasion_suitability"),
                "outfit_pairings": guidance.get("outfit_compositions"),
                "color_compatibility": guidance.get("compatible_colors"),
                "compatible_garments": guidance.get("compatible_garments"),
                "compatible_footwear": guidance.get("compatible_footwear"),
                "fit_guarantee": False,
                "personal_recommendation": False,
            },
            "care_guidance": None,  # Never fabricate unsupported care instructions
            "m3_knowledge_refs": m3_refs,
            "missing_information": unknowns,
            "conflicts": conflicts,
        },
        "limitations": [
            "Quality signals cannot bypass mandatory compliance blockers.",
            "No ratings, reviews, discounts, availability, or fit guarantees are fabricated.",
            "Customer publication requires founder approval and zero hard compliance blockers.",
        ],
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


def _is_eligible_family_d_appearance_reference(db: Session, entry: CatalogueEntry) -> bool:
    """True only for published Hairstyles/Beard Family D entries backed by one authoritative eligible term."""
    if entry.content_family != "D" or entry.primary_category not in {
        "Hairstyles",
        "Beard and grooming",
    }:
        return False
    primary_docs = db.execute(
        select(CatalogueKnowledgeMapping.canonical_doc_id).where(
            CatalogueKnowledgeMapping.entry_id == entry.id,
            CatalogueKnowledgeMapping.mapping_role == "primary",
        )
    ).scalars().all()
    if len(primary_docs) != 1:
        return False
    ke = load_knowledge_eligibility_index().get(primary_docs[0])
    return (
        ke is not None
        and getattr(ke, "doc_type", None) == "term"
        and getattr(ke, "entity_kind", None) in {"hair", "grooming"}
        and bool(getattr(ke, "customer_eligible", False))
        and getattr(ke, "source_layer", "authoritative") == "authoritative"
    )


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
        role = {
            "A": "commercial_product",
            "B": "appearance_reference",
            "C": "composite_look",
            "D": "educational_context",
            "E": "trend_context",
        }.get(row.content_family, "unknown")
        if role == "educational_context" and _is_eligible_family_d_appearance_reference(db, row):
            role = "appearance_reference"
        candidates.append(
            {
                "entry": ser,
                "candidate_role": role,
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
        "is_commercial_product": ser["content_family"] == "A",
        "offers": ser["offers"],
        "look_components": ser["look_components"],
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
