"""Internal K12.2 aesthetic decision and interaction intelligence.

Evaluates garments, outfits, personal style alignment, desired visual
expression, aesthetic blending, style coherence, practical adaptation, and
actual transformation alternatives over K12.1 structured knowledge.

K12 is an aesthetic evaluator, not an outfit generator or ranking engine.
No HTTP routes, Flutter changes, persistence, or production activation.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Mapping

from app.application import color_intelligence as k9
from app.application import garment_intelligence as k10
from app.data.ffo import aesthetic_access, outfit_access
from app.domain.learning_controls import LearningControls
from app.domain.services.analysis_rules import FeedbackContext
from app.domain.style_preferences import ExplicitStylePreferences

EVALUATION_VERSION = "k12.2.v1"
K12_SUBJECTS = aesthetic_access.K12_SUBJECTS

EVALUATION_PURPOSES = (
    "general_understanding",
    "garment_evaluation",
    "outfit_evaluation",
    "personal_style_alignment",
    "desired_expression",
    "aesthetic_comparison",
    "aesthetic_blending",
    "transformation",
    "alternative_comparison",
)

OVERALL_STATUSES = (
    "supported",
    "supported_with_conditions",
    "needs_information",
    "conflict",
    "blocked",
    "no_alternative",
    "knowledge_unavailable",
)

OVERALL_STATUS_PRECEDENCE = (
    "blocked",
    "conflict",
    "knowledge_unavailable",
    "needs_information",
    "no_alternative",
    "supported_with_conditions",
    "supported",
)

USER_MODEL_SUBJECTS = (
    "understanding_the_person",
    "goals_and_desired_change",
    "preferences_and_style_identity",
    "lifestyle_context_and_constraints",
    "evidence_confidence_and_uncertainty",
    "corrections_history_and_evolution",
    "behavioral_learning",
)

ALL_18_AESTHETICS = (
    "classic",
    "minimalist",
    "streetwear",
    "quiet-luxury",
    "preppy",
    "contemporary",
    "athleisure",
    "sporty",
    "utility-workwear",
    "bohemian",
    "punk",
    "grunge",
    "vintage-inspired",
    "retro-inspired",
    "y2k",
    "romantic",
    "traditional-inspired",
    "contemporary-fusion",
)

_ESSENTIAL_SUBJECTS = frozenset({
    "style_and_aesthetic_fundamentals",
    "aesthetic_taxonomy_and_relationships",
    "visual_aesthetic_characteristics",
    "aesthetic_evidence_confidence_and_uncertainty",
})

_NEUTRAL_COLORS = frozenset({
    "black", "white", "ivory", "cream", "beige", "taupe", "camel", "tan",
    "grey", "gray", "charcoal", "navy", "olive", "brown", "khaki", "sand",
    "ecru", "off_white", "off-white", "stone", "slate",
})

_BRIGHT_COLORS = frozenset({
    "neon", "fuchsia", "magenta", "lime", "electric_blue", "hot_pink",
    "orange", "yellow", "red", "purple", "crimson", "cobalt", "turquoise",
})

_STRUCTURED_CONSTRUCTIONS = frozenset({
    "tailored", "structured", "blazed", "lapel", "pleated", "pressed",
    "collared", "button_down", "crisp", "suiting", "woven",
})

_RELAXED_FITS = frozenset({"relaxed", "loose", "oversized", "wide", "boxy", "slouchy"})
_SLIM_FITS = frozenset({"slim", "fitted", "tight", "skinny", "bodycon", "compression"})
_FULL_BODY_ROLES = frozenset({"full_body", "dress", "jumpsuit", "kurta_set", "traditional_set", "suit"})
_FOOTWEAR_ROLES = frozenset({"footwear", "shoes"})
_ACCESSORY_ROLES = frozenset({"accessory", "accessories"})
_OUTER_ROLES = frozenset({"outer_layer", "outerwear", "layer"})

_GENERIC_FOOTWEAR = frozenset({"footwear", "shoes", "shoe", "generic"})
_GENERIC_ACCESSORIES = frozenset({"accessory", "accessories", "generic"})

_GARMENT_TO_CONTRIBUTION_KEY = {
    "shirt": "shirt",
    "button_down": "shirt",
    "dress_shirt": "shirt",
    "oxford_shirt": "oxford-shirt",
    "oxford-shirt": "oxford-shirt",
    "jacket": "jacket",
    "blazer": "jacket",
    "coat": "jacket",
    "t_shirt": "t-shirt",
    "t-shirt": "t-shirt",
    "tee": "t-shirt",
    "wide_leg_jeans": "wide_leg_jeans",
    "wide-leg-jeans": "wide_leg_jeans",
    "jeans": "wide_leg_jeans",
    "pleated_trousers": "pleated-trousers",
    "pleated-trousers": "pleated-trousers",
    "trousers": "pleated-trousers",
}


def _norm(value: object) -> str:
    return " ".join(str(value or "").casefold().replace("-", " ").replace("_", " ").split())


def _slug(value: object) -> str:
    return _norm(value).replace(" ", "-")


def _unique_strs(values: Any) -> tuple[str, ...]:
    seen: set[str] = set()
    out: list[str] = []
    for item in values or ():
        text = str(item or "").strip()
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return tuple(out)


def _unique_dicts(items: Any) -> tuple[dict, ...]:
    seen: set[str] = set()
    out: list[dict] = []
    for item in items or ():
        if not isinstance(item, Mapping):
            continue
        key = repr(sorted((str(k), repr(v)) for k, v in item.items()))
        if key not in seen:
            seen.add(key)
            out.append(dict(item))
    return tuple(out)


@dataclass(frozen=True)
class AestheticKnowledgeEligibility:
    synthetic_internal: bool = False
    customer_eligible: bool = False
    unavailable_doc_ids: frozenset[str] = frozenset()
    unavailable_claim_ids: frozenset[tuple[str, str]] = frozenset()
    unavailable_evidence_doc_ids: frozenset[str] = frozenset()
    withdrawn_doc_ids: frozenset[str] = frozenset()
    stale_doc_ids: frozenset[str] = frozenset()
    expected_revisions: tuple[tuple[str, int], ...] = ()

    @classmethod
    def internal(cls) -> AestheticKnowledgeEligibility:
        return cls(synthetic_internal=True)


@dataclass(frozen=True)
class AestheticItem:
    item_id: str | None = None
    name: str | None = None
    category: str | None = None
    subcategory: str | None = None
    role: str | None = None
    color: str | None = None
    colors: tuple[str, ...] = ()
    material: str | None = None
    texture: str | None = None
    pattern: str | None = None
    construction: str | None = None
    fit: str | None = None
    silhouette: str | None = None
    proportion: str | None = None
    detailing: str | None = None
    finish: str | None = None
    layering: str | None = None
    footwear_subtype: str | None = None
    accessory_subtype: str | None = None
    catalog_style_tags: tuple[str, ...] = ()
    evidence_source: str = "unknown"
    ownership_state: str = "unknown"
    owned: bool | None = None
    price: float | None = None
    currency: str | None = None
    available: bool | None = None
    requires_purchase: bool = False
    properties: Mapping[str, Any] = field(default_factory=dict)
    information_state: str = "unknown"

    def effective_id(self) -> str:
        return self.item_id or self.name or self.subcategory or self.category or ""

    def effective_colors(self) -> tuple[str, ...]:
        items = list(self.colors)
        if self.color:
            items.insert(0, self.color)
        return _unique_strs(items)

    def effective_ownership_state(self) -> str:
        if self.ownership_state != "unknown":
            return self.ownership_state
        if self.owned is True:
            return "verified_owned" if self.evidence_source in {"confirmed", "repository", "wardrobe"} else "self_reported_owned"
        if self.owned is False:
            return "unowned"
        return "unknown"

    def to_dict(self) -> dict[str, Any]:
        return {
            "item_id": self.item_id,
            "name": self.name,
            "category": self.category,
            "subcategory": self.subcategory,
            "role": self.role,
            "colors": list(self.effective_colors()),
            "material": self.material,
            "texture": self.texture,
            "pattern": self.pattern,
            "construction": self.construction,
            "fit": self.fit,
            "silhouette": self.silhouette,
            "proportion": self.proportion,
            "detailing": self.detailing,
            "finish": self.finish,
            "layering": self.layering,
            "footwear_subtype": self.footwear_subtype,
            "accessory_subtype": self.accessory_subtype,
            "catalog_style_tags": list(self.catalog_style_tags),
            "evidence_source": self.evidence_source,
            "ownership_state": self.effective_ownership_state(),
            "owned": self.owned,
            "price": self.price,
            "currency": self.currency,
            "available": self.available,
            "requires_purchase": self.requires_purchase,
            "information_state": self.information_state,
        }


@dataclass(frozen=True)
class AestheticAlternativeSpec:
    alternative_id: str
    kind: str = "replacement"
    item: AestheticItem | None = None
    items: tuple[AestheticItem, ...] = ()
    replaces_item_id: str | None = None
    removes_item_id: str | None = None
    preserve: tuple[str, ...] = ()
    tradeoffs: tuple[str, ...] = ()
    changes: tuple[str, ...] = ()
    requires_purchase: bool = False
    available: bool | None = None
    owned: bool | None = None
    unowned: bool = False
    ownership_state: str | None = None


@dataclass(frozen=True)
class AestheticUserContext:
    self_described_style: str | None = None
    preferred_aesthetics: tuple[str, ...] | None = None
    disliked_aesthetics: tuple[str, ...] | None = None
    explicit_exclusions: tuple[str, ...] = ()
    desired_aesthetics: tuple[str, ...] = ()
    desired_expression: str | None = None
    temporary_direction: str | None = None
    confirmed_fit_preferences: tuple[str, ...] = ()
    preferred_fits_by_category: Mapping[str, str] = field(default_factory=dict)
    goals: tuple[str, ...] = ()
    appearance_boundaries: str | None = None
    practical_restrictions: str | None = None
    lifestyle_context: str | None = None
    dress_requirements: tuple[str, ...] = ()
    comfort_requirements: tuple[str, ...] = ()
    min_budget: float | None = None
    max_budget: float | None = None
    budget_currency: str | None = None
    no_purchase: bool = False
    owned_only: bool = False
    selected_item_ids: tuple[str, ...] = ()
    pinned_item_ids: tuple[str, ...] = ()
    preserved_item_ids: tuple[str, ...] = ()
    evidence_sources: Mapping[str, str] = field(default_factory=dict)
    source: str = "guest"

    @classmethod
    def from_owner(cls, profile: object, wardrobe: tuple[object, ...] = ()) -> AestheticUserContext:
        profile_map = profile if isinstance(profile, Mapping) else getattr(profile, "__dict__", {})
        preferences = profile_map.get("preferences") if isinstance(profile_map.get("preferences"), Mapping) else {}
        style = profile_map.get("style_dna") if isinstance(profile_map.get("style_dna"), Mapping) else {}
        if not style and isinstance(profile_map.get("style"), Mapping):
            style = profile_map["style"]
        explicit = ExplicitStylePreferences.from_preferences(preferences)
        garment_ctx = k10.GarmentUserContext.from_owner(profile, wardrobe)
        raw_exclusions = preferences.get("explicit_exclusions") or preferences.get("explicitExclusions") or ()
        exclusions = tuple(str(v).strip() for v in raw_exclusions if isinstance(v, str) and v.strip())
        lifestyle = preferences.get("lifestyle_context") or garment_ctx.daily_routine
        return cls(
            self_described_style=garment_ctx.style_identity,
            preferred_aesthetics=explicit.preferred_aesthetics,
            disliked_aesthetics=explicit.disliked_aesthetics,
            explicit_exclusions=exclusions,
            confirmed_fit_preferences=garment_ctx.preferred_fits,
            preferred_fits_by_category=garment_ctx.preferred_fits_by_category,
            goals=garment_ctx.goals,
            appearance_boundaries=garment_ctx.appearance_boundaries,
            practical_restrictions=garment_ctx.practical_restrictions,
            lifestyle_context=str(lifestyle) if lifestyle else None,
            dress_requirements=garment_ctx.dress_requirements,
            comfort_requirements=garment_ctx.comfort_requirements,
            min_budget=garment_ctx.min_budget,
            max_budget=garment_ctx.max_budget,
            budget_currency=garment_ctx.budget_currency,
            no_purchase=garment_ctx.no_purchase,
            source="returning_owner",
        )


@dataclass(frozen=True)
class AestheticEvaluationRequest:
    purpose: str = "outfit_evaluation"
    items: tuple[AestheticItem, ...] = ()
    target_aesthetics: tuple[str, ...] = ()
    desired_expression: str | None = None
    transformation_direction: str | None = None
    style_concepts: tuple[str, ...] = ()
    pinned_item_ids: tuple[str, ...] = ()
    selected_item_ids: tuple[str, ...] = ()
    preserved_item_ids: tuple[str, ...] = ()
    preserve: tuple[str, ...] = ()
    no_purchase: bool = False
    owned_only: bool = False
    max_budget: float | None = None
    budget_currency: str | None = None
    occasion: str | None = None
    dress_requirements: tuple[str, ...] = ()
    comfort_requirements: tuple[str, ...] = ()
    temporary_context: Mapping[str, Any] = field(default_factory=dict)
    alternatives: tuple[AestheticAlternativeSpec, ...] = ()
    user_context: AestheticUserContext = field(default_factory=AestheticUserContext)
    appearance_context: Mapping[str, Any] = field(default_factory=dict)
    k9_findings: tuple[Any, ...] = ()
    k10_findings: tuple[Any, ...] = ()
    k11_findings: tuple[Any, ...] = ()
    feedback_context: FeedbackContext | None = None
    feedback_events: tuple[Any, ...] = ()
    learning_controls: LearningControls = field(default_factory=LearningControls)
    knowledge_eligibility: Any = field(default_factory=AestheticKnowledgeEligibility)
    evaluation_index: Mapping[str, Any] | None = None

    @classmethod
    def from_owner(
        cls,
        profile: object,
        wardrobe: tuple[object, ...] = (),
        **overrides: Any,
    ) -> AestheticEvaluationRequest:
        profile_map = profile if isinstance(profile, Mapping) else getattr(profile, "__dict__", {})
        preferences = profile_map.get("preferences") if isinstance(profile_map.get("preferences"), Mapping) else {}
        values = dict(overrides)
        values.setdefault("user_context", AestheticUserContext.from_owner(profile, wardrobe))
        values.setdefault("learning_controls", LearningControls.from_preferences(dict(preferences or {})))
        return cls(**values)


@dataclass(frozen=True)
class AestheticAlternativeEvaluation:
    alternative_id: str
    kind: str
    status: str
    classification: str
    ownership_status: str
    preserved_items: tuple[str, ...] = ()
    preserved_characteristics: tuple[str, ...] = ()
    changed_elements: tuple[str, ...] = ()
    unresolved_requirements: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()
    re_evaluation_status: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "alternative_id": self.alternative_id,
            "kind": self.kind,
            "status": self.status,
            "classification": self.classification,
            "ownership_status": self.ownership_status,
            "preserved_items": list(self.preserved_items),
            "preserved_characteristics": list(self.preserved_characteristics),
            "changed_elements": list(self.changed_elements),
            "unresolved_requirements": list(self.unresolved_requirements),
            "conflicts": list(self.conflicts),
            "limitations": list(self.limitations),
            "claim_refs": list(self.claim_refs),
            "evidence_refs": list(self.evidence_refs),
            "re_evaluation_status": self.re_evaluation_status,
        }


@dataclass(frozen=True)
class AestheticEvaluation:
    contract_version: str
    evaluation_purpose: str
    overall_status: str
    summary: str
    evaluated_item_identities: tuple[dict[str, Any], ...]
    resolved_aesthetic_concepts: tuple[dict[str, Any], ...]
    resolved_desired_expressions: tuple[dict[str, Any], ...]
    subject_findings: Mapping[str, k10.GarmentDimension]
    supporting_characteristics: tuple[dict[str, Any], ...]
    potential_aesthetic_tensions: tuple[dict[str, Any], ...]
    multiple_plausible_interpretations: tuple[dict[str, Any], ...]
    personal_alignment_findings: tuple[k10.GarmentFinding, ...]
    desired_expression_findings: tuple[k10.GarmentFinding, ...]
    blending_and_coherence_findings: tuple[k10.GarmentFinding, ...]
    physical_and_practical_limitations: tuple[str, ...]
    explicit_conflicts: tuple[str, ...]
    blocked_reasons: tuple[str, ...]
    missing_essential_information: tuple[str, ...]
    missing_optional_information: tuple[str, ...]
    actual_alternative_evaluations: tuple[AestheticAlternativeEvaluation, ...]
    transformation_details: Mapping[str, Any]
    clarification_questions: tuple[k10.GarmentQuestion, ...]
    claim_references: tuple[dict, ...]
    input_evidence_references: tuple[dict, ...]
    eligibility_state: Mapping[str, Any]
    user_model_consumption: tuple[dict[str, Any], ...]
    learning_and_persistence_boundaries: Mapping[str, Any]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_version": self.contract_version,
            "evaluation_purpose": self.evaluation_purpose,
            "overall_status": self.overall_status,
            "summary": self.summary,
            "evaluated_item_identities": list(self.evaluated_item_identities),
            "resolved_aesthetic_concepts": list(self.resolved_aesthetic_concepts),
            "resolved_desired_expressions": list(self.resolved_desired_expressions),
            "subject_findings": {k: v.to_dict() for k, v in self.subject_findings.items()},
            "supporting_characteristics": list(self.supporting_characteristics),
            "potential_aesthetic_tensions": list(self.potential_aesthetic_tensions),
            "multiple_plausible_interpretations": list(self.multiple_plausible_interpretations),
            "personal_alignment_findings": [f.to_dict() for f in self.personal_alignment_findings],
            "desired_expression_findings": [f.to_dict() for f in self.desired_expression_findings],
            "blending_and_coherence_findings": [f.to_dict() for f in self.blending_and_coherence_findings],
            "physical_and_practical_limitations": list(self.physical_and_practical_limitations),
            "explicit_conflicts": list(self.explicit_conflicts),
            "blocked_reasons": list(self.blocked_reasons),
            "missing_essential_information": list(self.missing_essential_information),
            "missing_optional_information": list(self.missing_optional_information),
            "actual_alternative_evaluations": [a.to_dict() for a in self.actual_alternative_evaluations],
            "transformation_details": dict(self.transformation_details),
            "clarification_questions": [q.to_dict() for q in self.clarification_questions],
            "claim_references": list(self.claim_references),
            "input_evidence_references": list(self.input_evidence_references),
            "eligibility_state": dict(self.eligibility_state),
            "user_model_consumption": list(self.user_model_consumption),
            "learning_and_persistence_boundaries": dict(self.learning_and_persistence_boundaries),
            "limitations": list(self.limitations),
        }


def _claim_eligible(ref: Mapping[str, Any], index: Mapping[str, Any], eligibility: Any) -> tuple[bool, str | None]:
    inner_ref = ref.get("reference") if isinstance(ref.get("reference"), Mapping) else ref
    doc_id = str(inner_ref.get("doc_id") or "")
    claim_id = str(inner_ref.get("claim_id") or "")
    if not doc_id:
        return False, "missing_doc_id"
    if doc_id in getattr(eligibility, "unavailable_doc_ids", frozenset()):
        return False, "unavailable_doc"
    if (doc_id, claim_id) in getattr(eligibility, "unavailable_claim_ids", frozenset()):
        return False, "unavailable_claim"
    if doc_id in getattr(eligibility, "withdrawn_doc_ids", frozenset()):
        return False, "withdrawn_doc"
    if doc_id in getattr(eligibility, "stale_doc_ids", frozenset()):
        return False, "stale_doc"
    doc = index["by_id"].get(doc_id)
    if doc is None:
        return False, "missing_doc"
    for expected_doc, expected_rev in getattr(eligibility, "expected_revisions", ()):
        if expected_doc == doc_id and doc.get("version") != expected_rev:
            return False, "revision_mismatch"
    for ev in ref.get("evidence") or ():
        ev_doc = ev.get("doc_id")
        if ev_doc and ev_doc in getattr(eligibility, "unavailable_evidence_doc_ids", frozenset()):
            return False, "unavailable_evidence"
    if getattr(eligibility, "synthetic_internal", False) or getattr(eligibility, "customer_eligible", False):
        return True, None
    if ref.get("customer_eligible") is True:
        return True, None
    return False, "customer_ineligible"


def _subject_claim_bundle(
    index: Mapping[str, Any], subject: str, eligibility: Any,
) -> tuple[tuple[dict, ...], bool, tuple[str, ...]]:
    raw_claims = aesthetic_access.subject_claims(index, subject)
    if not raw_claims:
        return (), False, (f"No claims found for subject {subject}.",)
    admitted: list[dict] = []
    reasons: list[str] = []
    for ref in raw_claims:
        ok, reason = _claim_eligible(ref, index, eligibility)
        if ok:
            admitted.append(ref)
        elif reason:
            inner_ref = ref.get("reference") if isinstance(ref.get("reference"), Mapping) else ref
            reasons.append(f"{inner_ref.get('doc_id')}:{inner_ref.get('claim_id')}:{reason}")
    return tuple(admitted), bool(admitted), _unique_strs(reasons)


def _item_role(item: AestheticItem) -> str:
    if item.role:
        return _norm(item.role).replace(" ", "_")
    cat = _norm(item.category)
    if cat in {"tops", "top", "shirt", "t shirt", "blouse", "knitwear"}:
        return "top"
    if cat in {"bottoms", "bottom", "trousers", "jeans", "skirt", "shorts"}:
        return "bottom"
    if cat in {"outerwear", "jacket", "coat", "blazer"}:
        return "outer_layer"
    if cat in {"footwear", "shoes"}:
        return "footwear"
    if cat in {"accessories", "accessory"}:
        return "accessory"
    if cat in {"dresses", "dress", "jumpsuit", "full body"}:
        return "full_body"
    return "unknown"


def _item_evidence(item: AestheticItem) -> dict[str, Any]:
    return {
        "item_id": item.effective_id() or None,
        "evidence_source": item.evidence_source,
        "information_state": item.information_state,
        "ownership_state": item.effective_ownership_state(),
        "has_catalog_style_tags": bool(item.catalog_style_tags),
    }


def _characteristic_match(item: AestheticItem, profile: aesthetic_access.AestheticProfile) -> tuple[list[str], list[str], list[str]]:
    """Evaluate an item's observed characteristics against an AestheticProfile.

    Returns (supporting, tensions, missing_domains). Unknowns are NEVER negative evidence.
    """
    supporting: list[str] = []
    tensions: list[str] = []
    missing: list[str] = []

    colors = {_norm(c) for c in item.effective_colors() if _norm(c)}
    if colors:
        palette_dirs = {_norm(p) for p in profile.color.get("palette_direction", ())}
        has_neutral_palette = bool(palette_dirs & (_NEUTRAL_COLORS | {"neutral", "monochrome", "tonal", "muted earth"}))
        if colors <= _NEUTRAL_COLORS and has_neutral_palette:
            supporting.append(f"color_palette:{','.join(sorted(colors))}")
        elif colors & _BRIGHT_COLORS and profile.canonical_id in {"minimalist", "quiet-luxury"}:
            if "accents" in profile.color:
                supporting.append(f"potential_accent_color:{','.join(sorted(colors & _BRIGHT_COLORS))}")
            else:
                tensions.append(f"high_saturation_color:{','.join(sorted(colors & _BRIGHT_COLORS))}")
        elif colors & _BRIGHT_COLORS and any(p in palette_dirs for p in ("expressive", "bold", "vibrant", "saturated", "high contrast", "color_block")):
            supporting.append(f"expressive_color:{','.join(sorted(colors & _BRIGHT_COLORS))}")
    else:
        missing.append("color")

    if item.construction:
        c_norm = _norm(item.construction)
        tailoring = _norm(profile.garment_structure.get("tailoring", ""))
        construction_vals = {_norm(v) for v in (profile.garment_structure.get("construction") or ())}
        if any(tok in c_norm for tok in _STRUCTURED_CONSTRUCTIONS):
            if any(tok in tailoring for tok in ("tailored", "structured", "clean", "crisp")) or any("tailor" in v or "structur" in v for v in construction_vals):
                supporting.append(f"construction:{item.construction}")
            elif profile.canonical_id in {"grunge", "bohemian"}:
                tensions.append(f"structured_construction_tension:{item.construction}")
        elif "distressed" in c_norm or "raw" in c_norm or "unfinished" in c_norm:
            if profile.canonical_id in {"grunge", "punk", "streetwear"}:
                supporting.append(f"construction:{item.construction}")
            elif profile.canonical_id in {"classic", "quiet-luxury", "preppy"}:
                tensions.append(f"distressed_construction_tension:{item.construction}")
    else:
        missing.append("garment_structure")

    if item.fit or item.silhouette:
        fit_norm = _norm(item.fit)
        sil_norm = _norm(item.silhouette)
        fit_range = {_norm(v) for v in profile.fit_and_silhouette.get("fit_range", ())}
        sil_vals = {_norm(v) for v in profile.fit_and_silhouette.get("silhouettes", ())}
        if fit_norm and (fit_norm in fit_range or any(fit_norm in v for v in fit_range)):
            supporting.append(f"fit:{item.fit}")
        elif fit_norm in _RELAXED_FITS and "relaxed" in fit_range:
            supporting.append(f"relaxed_fit_compatible:{item.fit}")
        elif fit_norm in _SLIM_FITS and profile.canonical_id in {"streetwear", "bohemian"} and "oversized" in fit_range and "slim" not in fit_range:
            tensions.append(f"slim_fit_tension:{item.fit}")
        if sil_norm and (sil_norm in sil_vals or any(sil_norm in v or v in sil_norm for v in sil_vals)):
            supporting.append(f"silhouette:{item.silhouette}")
    else:
        missing.append("fit_and_silhouette")

    if item.material or item.texture or item.finish:
        mat_desc = " ".join(filter(None, (_norm(item.material), _norm(item.texture), _norm(item.finish))))
        surface = _norm(profile.material_and_texture.get("surface", ""))
        texture_vals = {_norm(v) for v in (profile.material_and_texture.get("texture") or ())}
        if any(tok in mat_desc for tok in ("matte", "smooth", "fine", "cashmere", "wool", "silk", "poplin", "linen", "cotton")):
            if any(tok in surface for tok in ("clean", "refined", "matte", "smooth")) or any(tok in str(texture_vals) for tok in ("smooth", "fine", "matte")):
                supporting.append(f"material_surface:{item.material or item.texture}")
        if any(tok in mat_desc for tok in ("leather", "denim", "canvas", "fleece", "mesh", "technical")):
            if profile.canonical_id in {"streetwear", "utility-workwear", "athleisure", "sporty", "punk", "grunge", "contemporary"}:
                supporting.append(f"material:{item.material or item.texture}")
    else:
        missing.append("material_and_texture")

    if item.pattern:
        pat_norm = _norm(item.pattern)
        restraint = _norm(profile.pattern.get("restraint", ""))
        examples = {_norm(v) for v in (profile.pattern.get("examples") or ())}
        if pat_norm in {"solid", "none", "plain"}:
            if any(tok in restraint for tok in ("high", "minimal", "solid")):
                supporting.append("pattern:solid")
        elif pat_norm in examples or any(pat_norm in e for e in examples):
            supporting.append(f"pattern:{item.pattern}")
        elif any(tok in pat_norm for tok in ("graphic", "loud", "neon", "distressed")) and profile.canonical_id in {"quiet-luxury", "minimalist", "classic"}:
            tensions.append(f"pattern_tension:{item.pattern}")
    else:
        missing.append("pattern")

    return supporting, tensions, missing


def _evaluate_composition_and_finishing_match(
    items: tuple[AestheticItem, ...],
    profile: aesthetic_access.AestheticProfile,
) -> tuple[list[str], list[str], list[str]]:
    """Evaluate Domain 6 (outfit_composition) and Domain 7 (footwear_and_accessories) against AestheticProfile."""
    supporting: list[str] = []
    tensions: list[str] = []
    missing: list[str] = []

    comp_prof = profile.outfit_composition or {}
    anchors = {_norm(a) for a in (comp_prof.get("anchors") or ())}
    layering_desc = _norm(comp_prof.get("layering", ""))

    roles = {_item_role(i) for i in items}
    item_tokens: set[str] = set()
    has_outer = False
    for item in items:
        for val in (item.subcategory, item.category, item.name):
            if val:
                item_tokens.add(_norm(val))
                item_tokens.add(_slug(val).replace("-", "_"))
        if _item_role(item) in _OUTER_ROLES or _norm(item.subcategory) in {"blazer", "jacket", "coat", "trench_coat", "cardigan", "overshirt", "hoodie"}:
            has_outer = True

    if items:
        matched_anchors = sorted(a for a in anchors if any(a in tok or tok in a for tok in item_tokens))
        if matched_anchors:
            supporting.append(f"outfit_composition_anchor:{','.join(matched_anchors)}")
        if has_outer and layering_desc:
            if any(tok in layering_desc for tok in ("structured", "intentional", "tonal", "utility", "relaxed", "sporty", "layered")):
                supporting.append(f"outfit_composition_layering:{profile.canonical_id}")
        if not matched_anchors and not has_outer and len(roles) <= 1:
            missing.append("outfit_composition")
    else:
        missing.append("outfit_composition")

    fa_prof = profile.footwear_and_accessories or {}
    prof_footwear = {_norm(f) for f in (fa_prof.get("footwear") or ())}
    prof_acc = {_norm(a) for a in (fa_prof.get("accessories") or ())}
    has_fa = False
    for item in items:
        role = _item_role(item)
        if role in _FOOTWEAR_ROLES:
            has_fa = True
            sub = _norm(item.footwear_subtype or item.subcategory or item.name or "")
            sub_slug = _slug(sub).replace("-", "_")
            if sub and sub not in _GENERIC_FOOTWEAR:
                if any(sub in pf or pf in sub or sub_slug in pf for pf in prof_footwear):
                    supporting.append(f"footwear_aesthetic:{sub}")
                elif "athletic" in sub and profile.canonical_id in {"classic", "quiet-luxury"}:
                    tensions.append(f"footwear_aesthetic_tension:{sub}")
        elif role in _ACCESSORY_ROLES:
            has_fa = True
            sub = _norm(item.accessory_subtype or item.subcategory or item.name or "")
            sub_slug = _slug(sub).replace("-", "_")
            if sub and sub not in _GENERIC_ACCESSORIES:
                if any(sub in pa or pa in sub or sub_slug in pa for pa in prof_acc):
                    supporting.append(f"accessory_aesthetic:{sub}")
    if not has_fa:
        missing.append("footwear_and_accessories")

    return supporting, tensions, missing


def _consume_k9_k10_k11(
    index: Mapping[str, Any],
    request: AestheticEvaluationRequest,
    items: tuple[AestheticItem, ...],
    eligibility: Any,
) -> dict[str, Any]:
    """Reuse K9, K10, and K11 evaluators without duplicating logic or causing circular calls."""
    if not items or not (getattr(eligibility, "synthetic_internal", False) or getattr(eligibility, "customer_eligible", False)):
        return {"color_findings": (), "garment_findings": (), "outfit_findings": (), "claim_refs": ()}

    from app.application import outfit_intelligence as k11

    k9_items = tuple(
        k9.ColorWardrobeItem(
            color=(i.effective_colors()[0] if i.effective_colors() else "unknown"),
            item_id=i.effective_id() or f"item-{idx}",
            name=i.name or i.subcategory or i.category or "item",
            role=_item_role(i),
            category=i.category or "garment",
            material=i.material,
            finish=i.finish,
            owned=i.owned,
            available=i.available,
            price=i.price,
            currency=i.currency,
        )
        for idx, i in enumerate(items)
    )
    k9_gate = k9.ColorKnowledgeGate.internal(index) if getattr(eligibility, "synthetic_internal", False) else None
    color_eval = k9.evaluate_color(
        k9.ColorRequest(items=k9_items, occasion=request.occasion),
        gate=k9_gate,
        index=index,
    )
    color_findings: list[k10.GarmentFinding] = []
    reused_claims: list[dict[str, Any]] = []
    for dim_key in ("composition", "relationships", "material_lighting"):
        dim = color_eval.dimensions.get(dim_key)
        if dim is not None:
            for f in dim.findings[:2]:
                if f.status not in {"unknown", "not_applicable"}:
                    color_findings.append(f)
            reused_claims.extend(dim.claim_refs)

    k10_gate = k10.GarmentKnowledgeGate.internal(index) if getattr(eligibility, "synthetic_internal", False) else None
    garment_findings: list[k10.GarmentFinding] = []
    for idx, i in enumerate(items):
        g_item = k10.GarmentItem(
            item_id=i.effective_id() or f"item-{idx}",
            name=i.name or i.subcategory or i.category or "item",
            category=i.category or "garment",
            subcategory=i.subcategory,
            material=i.material,
            pattern=i.pattern,
            fit=i.fit,
            silhouette=i.silhouette,
            construction=(i.construction,) if i.construction else (),
            color=(i.effective_colors()[0] if i.effective_colors() else None),
        )
        g_eval = k10.evaluate_garment(k10.GarmentRequest(items=(g_item,), occasion=request.occasion), gate=k10_gate, index=index)
        for dim_key in ("garment_identity", "construction", "materials", "pattern", "fit_silhouette"):
            dim = g_eval.dimensions.get(dim_key)
            if dim is not None:
                for f in dim.findings[:1]:
                    if f.status not in {"unknown", "not_applicable"}:
                        garment_findings.append(f)
                reused_claims.extend(dim.claim_refs)

    k11_items = tuple(
        k11.CompleteOutfitItem(
            item_id=i.effective_id() or f"item-{idx}",
            name=i.name or i.subcategory or i.category or "item",
            category=i.category or "garment",
            subcategory=i.subcategory or i.footwear_subtype or i.accessory_subtype,
            role=_item_role(i),
            color=(i.effective_colors()[0] if i.effective_colors() else None),
            material=i.material,
            pattern=i.pattern,
            fit=i.fit,
            silhouette=i.silhouette,
            construction=(i.construction,) if i.construction else (),
            owned=i.owned,
            price=i.price,
            currency=i.currency,
            available=i.available,
        )
        for idx, i in enumerate(items)
    )
    k11_elig = k11.KnowledgeEligibility(
        synthetic_internal=bool(getattr(eligibility, "synthetic_internal", False)),
        customer_eligible=bool(getattr(eligibility, "customer_eligible", False)),
    )
    k11_eval = k11.evaluate_complete_outfit(
        k11.CompleteOutfitRequest(
            current_items=k11_items,
            occasion=request.occasion,
            knowledge_eligibility=k11_elig,
            evaluation_index=index,
            k9_gate=k9_gate,
            k10_gate=k10_gate,
            include_k12_aesthetic=False,
        )
    )
    outfit_findings: list[k10.GarmentFinding] = []
    for dim_key in ("outfit_fundamentals_composition", "layering_intelligence", "practical_and_occasion"):
        dim = k11_eval.dimensions.get(dim_key)
        if dim is not None:
            for f in dim.findings[:1]:
                if f.status not in {"unknown", "not_applicable"}:
                    outfit_findings.append(f)
            reused_claims.extend(dim.claim_refs)

    return {
        "color_findings": tuple(color_findings),
        "garment_findings": tuple(garment_findings),
        "outfit_findings": tuple(outfit_findings),
        "claim_refs": _unique_dicts(reused_claims),
    }


def _resolve_concepts(index: Mapping[str, Any], request: AestheticEvaluationRequest) -> tuple[tuple[dict[str, Any], ...], tuple[dict[str, Any], ...]]:
    raw_concepts = list(request.style_concepts) + list(request.target_aesthetics)
    if request.user_context.self_described_style:
        raw_concepts.append(request.user_context.self_described_style)
    if request.user_context.preferred_aesthetics:
        raw_concepts.extend(request.user_context.preferred_aesthetics)
    if request.user_context.disliked_aesthetics:
        raw_concepts.extend(request.user_context.disliked_aesthetics)
    raw_concepts.extend(request.user_context.desired_aesthetics)
    if request.user_context.temporary_direction:
        raw_concepts.append(request.user_context.temporary_direction)

    seen: set[str] = set()
    resolved_concepts: list[dict[str, Any]] = []
    for raw in raw_concepts:
        key = _norm(raw)
        if not key or key in seen:
            continue
        seen.add(key)
        res = aesthetic_access.resolve_style_concept(index, raw)
        # Preserve explicit distinction: never treat related/substyle/cultural as equivalent
        if res["resolution"] == "ambiguous" and key == "relaxed":
            # Check if context disambiguates relaxed
            if any(item.fit and _norm(item.fit) == "relaxed" for item in request.items) and not request.desired_expression:
                res = {**res, "contextual_note": "Relaxed appears in garment fit; expression remains unconfirmed."}
        resolved_concepts.append({
            "query": raw,
            "resolution": res.get("resolution", "unknown"),
            "concept_kind": res.get("concept_kind", "unknown"),
            "canonical_id": res.get("canonical_id"),
            "possible_kinds": list(res.get("possible_kinds") or ()),
            "related_to": list(res.get("related_to") or ()),
            "distinct_from": list(res.get("distinct_from") or ()),
            "customer_eligible": bool(res.get("customer_eligible", False)),
        })

    raw_exprs = []
    if request.desired_expression:
        raw_exprs.append(request.desired_expression)
    if request.user_context.desired_expression:
        raw_exprs.append(request.user_context.desired_expression)
    resolved_exprs: list[dict[str, Any]] = []
    seen_expr: set[str] = set()
    for raw in raw_exprs:
        key = _norm(raw)
        if not key or key in seen_expr:
            continue
        seen_expr.add(key)
        spec = aesthetic_access.resolve_visual_expression(index, raw)
        if spec is not None:
            resolved_exprs.append({
                "query": raw,
                "expression_id": spec.expression_id,
                "resolution": spec.resolution,
                "intended_visual_direction": spec.intended_visual_direction,
                "characteristic_changes": list(spec.characteristic_changes),
                "possible_supporting_aesthetics": list(spec.possible_supporting_aesthetics),
                "alternative_interpretations": list(spec.alternative_interpretations),
                "practical_limitations": list(spec.practical_limitations),
                "info_needed": list(spec.info_needed),
                "customer_eligible": spec.customer_eligible,
            })
        else:
            resolved_exprs.append({
                "query": raw,
                "expression_id": None,
                "resolution": "unknown",
                "customer_eligible": False,
            })
    return tuple(resolved_concepts), tuple(resolved_exprs)


def _evaluate_garment_contributions(
    index: Mapping[str, Any], items: tuple[AestheticItem, ...],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    contributions: list[dict[str, Any]] = []
    tag_conflicts: list[dict[str, Any]] = []
    for item in items:
        key_candidates = [item.subcategory, item.category, item.name]
        matched_record = None
        for cand in key_candidates:
            if not cand:
                continue
            mapped = _GARMENT_TO_CONTRIBUTION_KEY.get(_norm(cand).replace(" ", "_"), _slug(cand))
            recs = aesthetic_access.garment_aesthetic_relationships(index, mapped)
            if recs:
                matched_record = recs[0]
                break

        has_characteristics = any((
            item.effective_colors(), item.material, item.texture, item.pattern,
            item.construction, item.fit, item.silhouette, item.detailing,
        ))
        # Check catalog style tags vs actual characteristics
        if item.catalog_style_tags and has_characteristics:
            colors = {_norm(c) for c in item.effective_colors()}
            c_norm = _norm(item.construction)
            p_norm = _norm(item.pattern)
            for tag in item.catalog_style_tags:
                tag_slug = _slug(tag)
                if tag_slug in {"quiet-luxury", "classic", "minimalist"} and (
                    (colors & _BRIGHT_COLORS and len(colors) == len(colors & _BRIGHT_COLORS))
                    or "distressed" in c_norm
                    or "graphic" in p_norm
                ):
                    tag_conflicts.append({
                        "item_id": item.effective_id(),
                        "catalog_tag": tag,
                        "issue": "Catalog style tag conflicts with observed garment characteristics; authoritative characteristics take precedence.",
                    })

        if matched_record:
            status = "supported_contribution" if has_characteristics else "possible_contribution_with_conditions"
            contributions.append({
                "item_id": item.effective_id(),
                "garment_id": matched_record.get("garment_id"),
                "status": status,
                "possible_aesthetics": list(matched_record.get("possible_aesthetics") or ()),
                "determining_characteristics": list(matched_record.get("determining_characteristics") or ()),
                "note": matched_record.get("example"),
            })
        elif not item.category and not item.subcategory and not item.name:
            contributions.append({
                "item_id": item.effective_id(),
                "status": "unresolved_identity",
                "possible_aesthetics": [],
            })
        else:
            contributions.append({
                "item_id": item.effective_id(),
                "status": "possible_contribution_with_conditions" if has_characteristics else "insufficient_evidence",
                "possible_aesthetics": [],
            })
    return contributions, tag_conflicts


def _user_model_consumption(request: AestheticEvaluationRequest) -> tuple[dict[str, Any], ...]:
    uc = request.user_context
    has_feedback = bool(request.feedback_events or request.feedback_context)
    entries = [
        ("understanding_the_person", "self_described_style", "actually_consumed" if uc.self_described_style else "unknown_or_unavailable"),
        ("goals_and_desired_change", "goals_and_desired_expression", "actually_consumed" if (uc.goals or request.desired_expression or uc.desired_expression or request.transformation_direction) else "unknown_or_unavailable"),
        ("preferences_and_style_identity", "preferred_aesthetics", "actually_consumed" if uc.preferred_aesthetics is not None else "unknown_or_unavailable"),
        ("preferences_and_style_identity", "disliked_aesthetics", "actually_consumed" if uc.disliked_aesthetics is not None else "unknown_or_unavailable"),
        ("preferences_and_style_identity", "explicit_exclusions", "actually_consumed" if uc.explicit_exclusions else "unknown_or_unavailable"),
        ("preferences_and_style_identity", "temporary_direction", "temporary_task_information" if (uc.temporary_direction or request.temporary_context.get("desired_direction")) else "not_applicable"),
        ("lifestyle_context_and_constraints", "budget_and_no_purchase", "actually_consumed" if (request.max_budget is not None or uc.max_budget is not None or request.no_purchase or uc.no_purchase or request.owned_only or uc.owned_only) else "unknown_or_unavailable"),
        ("lifestyle_context_and_constraints", "practical_restrictions", "provided_uninterpreted" if uc.practical_restrictions else "unknown_or_unavailable"),
        ("lifestyle_context_and_constraints", "appearance_boundaries", "provided_uninterpreted" if uc.appearance_boundaries else "unknown_or_unavailable"),
        ("evidence_confidence_and_uncertainty", "evidence_sources", "actually_consumed" if (uc.evidence_sources or any(i.evidence_source != "unknown" for i in request.items)) else "unknown_or_unavailable"),
        ("corrections_history_and_evolution", "feedback_events", "actually_consumed" if has_feedback else "unknown_or_unavailable"),
        ("behavioral_learning", "learning_controls", "actually_consumed" if request.learning_controls else "available_not_consumed"),
    ]
    return tuple({"user_model_subject": s, "field": f, "state": st} for s, f, st in entries)


def evaluate_aesthetic(request: AestheticEvaluationRequest) -> AestheticEvaluation:
    """Execute K12.2 aesthetic decision and interaction evaluation."""
    index = request.evaluation_index if request.evaluation_index is not None else k9.default_index()
    eligibility = request.knowledge_eligibility
    items = request.items

    # 1. Check claim eligibility across all 16 K12 subjects
    subject_claims_map: dict[str, tuple[dict, ...]] = {}
    subject_ok: dict[str, bool] = {}
    subject_inelig_reasons: dict[str, tuple[str, ...]] = {}
    for subject in K12_SUBJECTS:
        claims, ok, reasons = _subject_claim_bundle(index, subject, eligibility)
        subject_claims_map[subject] = claims
        subject_ok[subject] = ok
        subject_inelig_reasons[subject] = reasons

    essential_available = all(subject_ok[s] for s in _ESSENTIAL_SUBJECTS)

    # 2. Semantic resolution
    resolved_concepts, resolved_exprs = _resolve_concepts(index, request)

    # 3. Load 18 profiles & evaluate items
    profiles: dict[str, aesthetic_access.AestheticProfile] = {}
    for cid in ALL_18_AESTHETICS:
        prof = aesthetic_access.aesthetic_visual_profile(index, cid)
        if prof is not None:
            profiles[cid] = prof

    supporting_chars: list[dict[str, Any]] = []
    potential_tensions: list[dict[str, Any]] = []
    plausible_interps: list[dict[str, Any]] = []
    missing_essential: list[str] = []
    missing_optional: list[str] = []
    explicit_conflicts: list[str] = []
    blocked_reasons: list[str] = []
    physical_practical_lims: list[str] = []

    # Candidate aesthetics to evaluate
    target_cids: list[str] = []
    for c in resolved_concepts:
        if c["concept_kind"] == "aesthetic" and c.get("canonical_id") in profiles:
            target_cids.append(c["canonical_id"])
    for expr in resolved_exprs:
        for cid in expr.get("possible_supporting_aesthetics", ()):
            if cid in profiles:
                target_cids.append(cid)
    if not target_cids and items:
        target_cids = list(ALL_18_AESTHETICS)
    target_cids = list(dict.fromkeys(target_cids))

    # Evaluate each candidate aesthetic across actual item characteristics
    for cid in target_cids:
        prof = profiles[cid]
        all_supp: list[str] = []
        all_tens: list[str] = []
        all_miss: list[str] = []
        for item in items:
            supp, tens, miss = _characteristic_match(item, prof)
            all_supp.extend(supp)
            all_tens.extend(tens)
            all_miss.extend(miss)
        comp_supp, comp_tens, comp_miss = _evaluate_composition_and_finishing_match(items, prof)
        all_supp.extend(comp_supp)
        all_tens.extend(comp_tens)
        all_miss.extend(comp_miss)

        # Guard: neutral colors alone or sneakers alone cannot establish definitive classification
        non_color_supp = [s for s in all_supp if not s.startswith("color_palette:")]
        only_neutral_colors = bool(all_supp) and not non_color_supp
        only_sneakers = (
            len(items) == 1
            and _norm(items[0].footwear_subtype or items[0].subcategory or items[0].name) == "sneakers"
        )
        if items and (all_supp or not all_tens):
            limitation = None
            if only_neutral_colors:
                limitation = f"Neutral colors alone are insufficient for definitive {cid} classification."
            elif only_sneakers and cid == "streetwear":
                limitation = "Sneakers alone do not automatically establish streetwear."
            plausible_interps.append({
                "aesthetic_id": cid,
                "supporting_characteristics": _unique_strs(all_supp),
                "tensions": _unique_strs(all_tens),
                "missing_domains": _unique_strs(all_miss),
                "conditional": True,
                "limitation": limitation,
                "claim_refs": list(subject_claims_map["visual_aesthetic_characteristics"]),
            })
            if all_supp:
                supporting_chars.append({"aesthetic_id": cid, "characteristics": list(_unique_strs(all_supp))})
            if all_tens:
                potential_tensions.append({"aesthetic_id": cid, "tensions": list(_unique_strs(all_tens))})

    # 4. Garment-to-aesthetic intelligence
    garment_contribs, tag_conflicts = _evaluate_garment_contributions(index, items)
    for tc in tag_conflicts:
        potential_tensions.append(tc)

    # 5. Outfit composition, footwear & accessories
    roles_present = {_item_role(item) for item in items}
    is_outfit_purpose = request.purpose in {"outfit_evaluation", "aesthetic_blending", "transformation", "alternative_comparison", "personal_style_alignment", "desired_expression"}
    if is_outfit_purpose and items:
        has_full_body = bool(roles_present & _FULL_BODY_ROLES)
        has_top = "top" in roles_present
        has_bottom = "bottom" in roles_present
        if not has_full_body and not (has_top and has_bottom):
            if has_top and not has_bottom:
                missing_essential.append("bottom_garment_missing_for_complete_outfit")
            elif has_bottom and not has_top:
                missing_essential.append("top_garment_missing_for_complete_outfit")
            elif not has_top and not has_bottom:
                missing_essential.append("primary_garment_roles_missing")
        if "footwear" not in roles_present:
            missing_optional.append("footwear_not_supplied")
        if "accessory" not in roles_present:
            missing_optional.append("accessories_optional_not_supplied")
    elif not items and request.purpose not in {"general_understanding", "aesthetic_comparison"}:
        missing_essential.append("no_garment_or_outfit_items_supplied")

    # Footwear & accessory resolution
    fa_info = aesthetic_access.outfit_aesthetic_relationships(index)
    footwear_findings: list[dict[str, Any]] = []
    accessory_findings: list[dict[str, Any]] = []
    for item in items:
        role = _item_role(item)
        if role in _FOOTWEAR_ROLES:
            sub = item.footwear_subtype or item.subcategory or item.name or ""
            if not sub or _norm(sub) in _GENERIC_FOOTWEAR:
                footwear_findings.append({"item_id": item.effective_id(), "status": "unresolved_generic_footwear"})
                missing_optional.append(f"footwear_subtype_unresolved:{item.effective_id()}")
            else:
                res = outfit_access.resolve_footwear_concept(index, str(sub))
                sub_key = _slug(sub)
                contrib = fa_info.get("footwear_contributions", {}).get(sub_key)
                footwear_findings.append({
                    "item_id": item.effective_id(),
                    "subtype": sub,
                    "resolved": bool(res.get("canonical_id") or res.get("canonical_ids") or contrib),
                    "contribution": contrib,
                })
        elif role in _ACCESSORY_ROLES:
            sub = item.accessory_subtype or item.subcategory or ""
            if not sub or _norm(sub) in _GENERIC_ACCESSORIES:
                accessory_findings.append({"item_id": item.effective_id(), "status": "unresolved_generic_accessory"})
                missing_optional.append(f"accessory_subtype_unresolved:{item.effective_id()}")
            else:
                res = outfit_access.resolve_accessory_concept(index, str(sub))
                accessory_findings.append({
                    "item_id": item.effective_id(),
                    "subtype": sub,
                    "resolved": bool(res.get("canonical_id")),
                })

    # 6. Complete appearance (K7 independent)
    app_ctx = request.appearance_context or {}
    has_appearance = any(app_ctx.get(k) for k in ("eyewear", "grooming_characteristics", "hairstyle_characteristics")) or any(
        _norm(i.category) == "eyewear" or _norm(i.accessory_subtype) == "eyewear" for i in items
    )
    if not has_appearance:
        missing_optional.append("complete_appearance_grooming_and_hairstyle_unavailable")

    # 7. Personal style identity, preferences, dislikes, hard exclusions
    uc = request.user_context
    preferred = tuple(uc.preferred_aesthetics or ())
    disliked = tuple(uc.disliked_aesthetics or ())
    exclusions = tuple(uc.explicit_exclusions or ())
    temp_dir = request.temporary_context.get("desired_direction") or uc.temporary_direction
    requested_aesthetics = list(request.target_aesthetics)
    if temp_dir:
        requested_aesthetics.append(str(temp_dir))

    personal_findings: list[k10.GarmentFinding] = []
    # Check hard exclusions against items and requested directions
    for excl in exclusions:
        excl_n = _norm(excl)
        if any(excl_n == _norm(req_a) for req_a in requested_aesthetics):
            blocked_reasons.append(f"Explicit hard exclusion violated by requested direction: {excl}")
        for item in items:
            item_attrs = " ".join(filter(None, (item.fit, item.silhouette, item.construction, *item.catalog_style_tags)))
            if excl_n and excl_n in _norm(item_attrs):
                blocked_reasons.append(f"Explicit hard exclusion violated by item {item.effective_id()}: {excl}")

    # Check soft dislikes against requested direction and items (preference finding/tension, NOT conflict/blocked)
    for dis in disliked:
        dis_n = _norm(dis)
        matched_req = any(dis_n == _norm(req_a) for req_a in requested_aesthetics)
        matched_item = any(
            dis_n in {_norm(t) for t in item.catalog_style_tags}
            for item in items
        )
        if matched_req:
            personal_findings.append(k10.GarmentFinding(
                subject="aesthetic_preferences_and_boundaries",
                status="supported_with_conditions" if subject_ok["aesthetic_preferences_and_boundaries"] else "knowledge_unavailable",
                statement=(
                    f"Confirmed soft dislike '{dis}' noted; temporary explicit aesthetic exploration "
                    "remains possible without hard exclusion."
                ),
                claim_refs=subject_claims_map["aesthetic_preferences_and_boundaries"],
            ))
            potential_tensions.append({
                "aesthetic_id": dis,
                "tensions": [f"soft_dislike_preference_tension:{dis}"],
                "soft_preference": True,
            })
        elif matched_item:
            personal_findings.append(k10.GarmentFinding(
                subject="aesthetic_preferences_and_boundaries",
                status="supported_with_conditions" if subject_ok["aesthetic_preferences_and_boundaries"] else "knowledge_unavailable",
                statement=f"Item carries tag matching confirmed soft dislike '{dis}'; disclosed as soft preference tension, not hard exclusion.",
                claim_refs=subject_claims_map["aesthetic_preferences_and_boundaries"],
            ))
            potential_tensions.append({
                "aesthetic_id": dis,
                "tensions": [f"soft_dislike_item_tension:{dis}"],
                "soft_preference": True,
            })
        else:
            personal_findings.append(k10.GarmentFinding(
                subject="aesthetic_preferences_and_boundaries",
                status="supported_with_conditions" if subject_ok["aesthetic_preferences_and_boundaries"] else "knowledge_unavailable",
                statement=f"Confirmed soft dislike '{dis}' considered as soft boundary (not hard exclusion).",
                claim_refs=subject_claims_map["aesthetic_preferences_and_boundaries"],
            ))

    # Check genuine incompatible requirements (e.g. preserve aesthetic vs opposing transformation direction)
    if request.preserve and request.transformation_direction:
        t_slug = _slug(request.transformation_direction)
        preserve_norms = {_slug(p) for p in request.preserve}
        if t_slug == "more-classic-inspired" and "streetwear" in preserve_norms:
            explicit_conflicts.append("Incompatible requirements: cannot preserve streetwear aesthetic while transforming to more-classic-inspired.")
        elif t_slug == "more-streetwear-inspired" and "classic" in preserve_norms:
            explicit_conflicts.append("Incompatible requirements: cannot preserve classic aesthetic while transforming to more-streetwear-inspired.")

    if uc.confirmed_fit_preferences:
        personal_findings.append(k10.GarmentFinding(
            subject="personal_style_identity",
            status="supported_with_conditions" if subject_ok["personal_style_identity"] else "knowledge_unavailable",
            statement=f"Confirmed fit preferences considered ({', '.join(uc.confirmed_fit_preferences)}); fit is not conflated with aesthetic identity.",
            claim_refs=subject_claims_map["personal_style_identity"],
        ))

    if preferred:
        personal_findings.append(k10.GarmentFinding(
            subject="personal_style_identity",
            status="supported_with_conditions" if subject_ok["personal_style_identity"] else "knowledge_unavailable",
            statement=f"Multiple/confirmed aesthetic preferences considered ({', '.join(preferred)}); no single dominant aesthetic or percentage distribution imposed.",
            claim_refs=subject_claims_map["personal_style_identity"],
        ))
    if uc.preferred_aesthetics == ():
        personal_findings.append(k10.GarmentFinding(
            subject="aesthetic_preferences_and_boundaries",
            status="supported_with_conditions",
            statement="Preferred aesthetics explicitly cleared by user; no fallback to stale preferences.",
            claim_refs=subject_claims_map["aesthetic_preferences_and_boundaries"],
        ))
    if uc.disliked_aesthetics == ():
        personal_findings.append(k10.GarmentFinding(
            subject="aesthetic_preferences_and_boundaries",
            status="supported_with_conditions",
            statement="Disliked aesthetics explicitly cleared by user; no fallback to stale dislikes.",
            claim_refs=subject_claims_map["aesthetic_preferences_and_boundaries"],
        ))

    # 8. Desired visual expression
    expr_findings: list[k10.GarmentFinding] = []
    for expr_dict in resolved_exprs:
        expr_id = expr_dict.get("expression_id")
        if expr_id is None:
            missing_optional.append(f"unknown_desired_expression:{expr_dict.get('query')}")
            continue
        # Check if preserving relaxed fit/trousers while wanting polished
        has_relaxed_item = any(_norm(i.fit) in _RELAXED_FITS or _norm(i.silhouette) in {"wide", "relaxed"} for i in items)
        note = expr_dict.get("intended_visual_direction", "")
        if expr_id == "polished" and has_relaxed_item:
            note = f"{note} Relaxed fit/silhouette can be preserved while refining lines, palette coherence, or layering."
        expr_findings.append(k10.GarmentFinding(
            subject="desired_style_and_visual_expression",
            status="supported_with_conditions" if subject_ok["desired_style_and_visual_expression"] else "knowledge_unavailable",
            statement=note,
            claim_refs=subject_claims_map["desired_style_and_visual_expression"],
        ))

    # 9. Blending, contrast, and coherence
    blending_findings: list[k10.GarmentFinding] = []
    blending_data = aesthetic_access.aesthetic_blending_relationships(index)
    # Surface historical review limitation for rel-grunge-influenced-punk if grunge/punk involved
    if any(c in {"grunge", "punk"} for c in target_cids):
        rels = aesthetic_access.aesthetic_relationships(index, canonical_id="grunge")
        for r in rels:
            if r.get("requires_review"):
                physical_practical_lims.append(f"Historical relationship {r['doc_id']} requires review ({r.get('audit_note')}); not used as authoritative fact.")
    if len(target_cids) >= 2 or request.purpose == "aesthetic_blending":
        rels = blending_data.get("relationships", ())
        matched_rels = [
            r for r in rels
            if r["subject"] in target_cids and r["object"] in target_cids
        ]
        blending_status = "supported_with_conditions" if subject_ok["aesthetic_blending_and_contrast"] else "knowledge_unavailable"
        if matched_rels:
            rel_desc = "; ".join(f"{r['subject']} {r['rel_type']} {r['object']} (conditional)" for r in matched_rels)
            blending_findings.append(k10.GarmentFinding(
                subject="aesthetic_blending_and_contrast",
                status=blending_status,
                statement=f"Conditional aesthetic blending/contrast evaluated over actual characteristics: {rel_desc}.",
                claim_refs=subject_claims_map["aesthetic_blending_and_contrast"],
            ))
        else:
            blending_findings.append(k10.GarmentFinding(
                subject="aesthetic_blending_and_contrast",
                status=blending_status,
                statement="Mixed or contrasting aesthetic elements evaluated from actual garment characteristics; matching tags not required.",
                claim_refs=subject_claims_map["aesthetic_blending_and_contrast"],
            ))

    # 10. Practical adaptation & boundaries
    no_purchase = request.no_purchase or request.owned_only or uc.no_purchase or uc.owned_only
    max_budget = request.max_budget if request.max_budget is not None else uc.max_budget
    budget_currency = request.budget_currency or uc.budget_currency
    if max_budget == 0:
        no_purchase = True
    for item in items:
        if item.fit is None:
            physical_practical_lims.append(f"Physical fit unknown for {item.effective_id() or 'item'}; not inferred from aesthetic.")
        if item.price is None and not no_purchase and item.effective_ownership_state() not in {"verified_owned", "self_reported_owned"}:
            physical_practical_lims.append(f"Price unknown for {item.effective_id() or 'item'}; affordability not inferred.")
        if item.currency and budget_currency and _norm(item.currency) != _norm(budget_currency):
            physical_practical_lims.append(f"Currency mismatch ({item.currency} vs {budget_currency}) for {item.effective_id()}; not converted.")
    if uc.practical_restrictions:
        physical_practical_lims.append("Practical restrictions provided as uninterpreted context only.")
    if uc.appearance_boundaries:
        physical_practical_lims.append("Appearance boundaries provided as uninterpreted context only.")

    # 11. Transformation details & actual alternative evaluation
    trans_details: dict[str, Any] = {}
    if request.transformation_direction:
        t_recs = aesthetic_access.aesthetic_transformation_relationships(index, request.transformation_direction)
        if t_recs:
            trans_details = {
                "direction": t_recs[0].get("direction"),
                "intended_outcome": t_recs[0].get("intended_outcome"),
                "characteristic_changes": list(t_recs[0].get("characteristic_changes") or ()),
                "conceptual_only": not bool(request.alternatives),
                "preserve": list(t_recs[0].get("preserve") or ()),
                "limitations": list(t_recs[0].get("limitations") or ()),
            }
        else:
            trans_details = {"direction": request.transformation_direction, "resolved": False, "conceptual_only": True}

    protected_ids = set(request.pinned_item_ids) | set(request.preserved_item_ids) | set(uc.pinned_item_ids) | set(uc.preserved_item_ids)
    if any("preserve" in _norm(p) or p == "keep_selected" for p in request.preserve):
        protected_ids.update(request.selected_item_ids)
        protected_ids.update(uc.selected_item_ids)

    alt_evals: list[AestheticAlternativeEvaluation] = []
    for spec in request.alternatives:
        alt_evals.append(_evaluate_single_alternative(
            index, request, spec, protected_ids, no_purchase, max_budget, budget_currency, exclusions, subject_claims_map,
        ))

    # 12. Build all 16 subject dimensions (reusing K9/K10/K11 findings)
    reused_evals = _consume_k9_k10_k11(index, request, items, eligibility)
    subject_findings: dict[str, k10.GarmentDimension] = {}
    for subject in K12_SUBJECTS:
        ok = subject_ok[subject]
        c_refs = subject_claims_map[subject]
        if not ok:
            subject_findings[subject] = k10.GarmentDimension(
                status="knowledge_unavailable",
                findings=(k10.GarmentFinding(
                    subject=subject,
                    status="knowledge_unavailable",
                    statement=f"{aesthetic_access.SUBJECT_LABELS[subject]} withheld: required draft/eligible claims unavailable.",
                    claim_refs=(),
                ),),
                claim_refs=(),
                limitations=subject_inelig_reasons[subject],
            )
            continue

        dim_status = "supported_with_conditions"
        dim_summary = f"{aesthetic_access.SUBJECT_LABELS[subject]} evaluated from eligible claims and available input evidence."
        dim_findings: list[k10.GarmentFinding] = []
        if subject == "personal_style_identity" and personal_findings:
            dim_findings.extend(personal_findings)
        elif subject == "aesthetic_preferences_and_boundaries" and personal_findings:
            pref_boundary = [f for f in personal_findings if f.subject == "aesthetic_preferences_and_boundaries"]
            if pref_boundary:
                dim_findings.extend(pref_boundary)
        elif subject == "visual_aesthetic_characteristics" and reused_evals["color_findings"]:
            for cf in reused_evals["color_findings"]:
                dim_findings.append(k10.GarmentFinding(
                    subject=subject,
                    status=cf.status,
                    statement=f"[K9 color] {cf.statement}",
                    claim_refs=c_refs + cf.claim_refs,
                ))
        elif subject == "garment_to_aesthetic" and reused_evals["garment_findings"]:
            for gf in reused_evals["garment_findings"]:
                dim_findings.append(k10.GarmentFinding(
                    subject=subject,
                    status=gf.status,
                    statement=f"[K10 garment] {gf.statement}",
                    claim_refs=c_refs + gf.claim_refs,
                ))
        elif subject == "outfit_to_aesthetic" and reused_evals["outfit_findings"]:
            for of in reused_evals["outfit_findings"]:
                dim_findings.append(k10.GarmentFinding(
                    subject=subject,
                    status=of.status,
                    statement=f"[K11 outfit] {of.statement}",
                    claim_refs=c_refs + of.claim_refs,
                ))
        elif subject == "desired_style_and_visual_expression" and expr_findings:
            dim_findings.extend(expr_findings)
        elif subject == "aesthetic_blending_and_contrast" and blending_findings:
            dim_findings.extend(blending_findings)
        elif subject == "complete_appearance_aesthetics":
            dim_status = "supported_with_conditions" if has_appearance else "needs_information"
            dim_summary = (
                "Complete appearance evaluated for supplied eyewear/grooming/hairstyle; K7 remains on hold."
                if has_appearance
                else "Complete appearance evidence unavailable (K7 on hold); clothing evaluation not blocked."
            )
        elif subject == "footwear_and_accessory_aesthetics":
            if not footwear_findings and not accessory_findings:
                dim_status = "not_applicable"
                dim_summary = "No footwear or accessories supplied; optional elements remain optional."
            else:
                for ff in footwear_findings:
                    dim_findings.append(k10.GarmentFinding(
                        subject=subject,
                        status="needs_information" if str(ff.get("status", "")).startswith("unresolved") else "supported_with_conditions",
                        statement=f"Footwear {ff.get('item_id')}: {ff.get('subtype') or ff.get('status')}",
                        claim_refs=c_refs,
                    ))
                for af in accessory_findings:
                    dim_findings.append(k10.GarmentFinding(
                        subject=subject,
                        status="needs_information" if str(af.get("status", "")).startswith("unresolved") else "supported_with_conditions",
                        statement=f"Accessory {af.get('item_id')}: {af.get('subtype') or af.get('status')}",
                        claim_refs=c_refs,
                    ))
                if any(f.get("status", "").startswith("unresolved_generic") for f in footwear_findings + accessory_findings):
                    dim_status = "needs_information"
                    dim_summary = "Generic footwear or accessory category remains unresolved; bounded finding only."
        elif subject == "style_feedback_history_and_evolution":
            if request.feedback_events and not request.learning_controls.enabled:
                dim_status = "blocked"
                dim_summary = "Learning controls disabled; feedback events not used for preference updates."
            elif not request.feedback_events and not request.feedback_context:
                dim_status = "not_applicable"
                dim_summary = "No feedback or history events supplied; zero persistent writes."

        if not dim_findings:
            dim_findings.append(k10.GarmentFinding(
                subject=subject,
                status=dim_status,
                statement=dim_summary,
                claim_refs=c_refs,
            ))
        subject_findings[subject] = k10.GarmentDimension(
            status=dim_status,
            findings=tuple(dim_findings),
            claim_refs=c_refs,
            evidence_refs=c_refs,
        )

    # 13. Determine overall status using deterministic precedence
    if blocked_reasons:
        overall_status = "blocked"
    elif explicit_conflicts:
        overall_status = "conflict"
    elif not essential_available:
        overall_status = "knowledge_unavailable"
    elif missing_essential:
        overall_status = "needs_information"
    elif request.alternatives and not any(a.status in {"supported", "supported_with_conditions"} for a in alt_evals):
        overall_status = "no_alternative"
    else:
        overall_status = "supported_with_conditions"

    questions = _clarification_questions(request, resolved_concepts, missing_essential, explicit_conflicts)
    all_claims = _unique_dicts(
        [c for claims in subject_claims_map.values() for c in claims]
        + list(reused_evals["claim_refs"])
    )
    input_ev = tuple(_item_evidence(i) for i in items)

    summary_map = {
        "supported": "Aesthetic evaluation supported for supplied characteristics and context.",
        "supported_with_conditions": "Aesthetic evaluation supported with conditional evidence and disclosed limitations.",
        "needs_information": "Essential garment or outfit composition information is missing.",
        "conflict": "Conflicting aesthetic preferences or requirements disclosed.",
        "blocked": "An explicit hard exclusion or requirement blocks this evaluation.",
        "no_alternative": "No supplied alternative satisfies the requested aesthetic and practical requirements.",
        "knowledge_unavailable": "Required aesthetic knowledge claims are unavailable or customer-ineligible; conclusions withheld.",
    }

    return AestheticEvaluation(
        contract_version=EVALUATION_VERSION,
        evaluation_purpose=request.purpose,
        overall_status=overall_status,
        summary=summary_map[overall_status],
        evaluated_item_identities=tuple(i.to_dict() for i in items),
        resolved_aesthetic_concepts=resolved_concepts,
        resolved_desired_expressions=resolved_exprs,
        subject_findings=subject_findings,
        supporting_characteristics=tuple(supporting_chars),
        potential_aesthetic_tensions=tuple(potential_tensions),
        multiple_plausible_interpretations=tuple(plausible_interps),
        personal_alignment_findings=tuple(personal_findings),
        desired_expression_findings=tuple(expr_findings),
        blending_and_coherence_findings=tuple(blending_findings),
        physical_and_practical_limitations=_unique_strs(physical_practical_lims),
        explicit_conflicts=_unique_strs(explicit_conflicts),
        blocked_reasons=_unique_strs(blocked_reasons),
        missing_essential_information=_unique_strs(missing_essential),
        missing_optional_information=_unique_strs(missing_optional),
        actual_alternative_evaluations=tuple(alt_evals),
        transformation_details=trans_details,
        clarification_questions=questions,
        claim_references=all_claims,
        input_evidence_references=input_ev,
        eligibility_state={
            "synthetic_internal": bool(getattr(eligibility, "synthetic_internal", False)),
            "customer_eligible": bool(getattr(eligibility, "customer_eligible", False)),
            "essential_claims_available": essential_available,
            "k12_knowledge_draft_only": True,
        },
        user_model_consumption=_user_model_consumption(request),
        learning_and_persistence_boundaries={
            "temporary_only": True,
            "persisted": False,
            "automatic_learning": False,
            "style_battles_session_only": True,
            "writes": 0,
        },
        limitations=_unique_strs(physical_practical_lims + [
            "K12 knowledge is draft/INFERRED with limited support and conditional applicability.",
            "No arbitrary numerical confidence or aesthetic scores assigned.",
        ]),
    )


def _evaluate_single_alternative(
    index: Mapping[str, Any],
    request: AestheticEvaluationRequest,
    spec: AestheticAlternativeSpec,
    protected_ids: set[str],
    no_purchase: bool,
    max_budget: float | None,
    budget_currency: str | None,
    exclusions: tuple[str, ...],
    subject_claims_map: Mapping[str, tuple[dict, ...]],
) -> AestheticAlternativeEvaluation:
    if spec.kind in {"none", "no_alternative"}:
        return AestheticAlternativeEvaluation(
            alternative_id=spec.alternative_id,
            kind=spec.kind,
            status="no_alternative",
            classification="none",
            ownership_status="unknown",
            unresolved_requirements=("No suitable supplied alternative.",),
        )
    if spec.kind == "conceptual":
        return AestheticAlternativeEvaluation(
            alternative_id=spec.alternative_id,
            kind=spec.kind,
            status="needs_information",
            classification="conceptual_guidance",
            ownership_status="illustrative",
            changed_elements=spec.changes,
            limitations=("Conceptual guidance only; not an available garment or executable wardrobe action.",),
        )

    conflicts: list[str] = []
    target_remove = spec.removes_item_id or spec.replaces_item_id
    if target_remove and target_remove in protected_ids:
        conflicts.append(f"Pinned/preserved garment cannot be removed: {target_remove}.")

    item = spec.item
    ownership_status = spec.ownership_state or (item.effective_ownership_state() if item else "unknown")
    is_unowned = spec.unowned or spec.requires_purchase or spec.owned is False or (item is not None and item.owned is False)
    if no_purchase and is_unowned:
        conflicts.append("No-purchase or owned-only requirement violated by unowned/purchase alternative.")
    if max_budget is not None and item is not None and item.price is not None:
        if item.currency and budget_currency and _norm(item.currency) != _norm(budget_currency):
            conflicts.append(f"Currency mismatch ({item.currency} vs {budget_currency}).")
        elif item.price > max_budget:
            conflicts.append(f"Alternative price {item.price} exceeds max budget {max_budget}.")

    if item is not None:
        item_attrs = " ".join(filter(None, (item.fit, item.silhouette, item.construction, *item.catalog_style_tags)))
        for excl in exclusions:
            if _norm(excl) and _norm(excl) in _norm(item_attrs):
                conflicts.append(f"Alternative violates explicit hard exclusion: {excl}.")

    if conflicts:
        return AestheticAlternativeEvaluation(
            alternative_id=spec.alternative_id,
            kind=spec.kind,
            status="blocked" if any("No-purchase" in c or "exclusion" in c for c in conflicts) else "conflict",
            classification=ownership_status,
            ownership_status=ownership_status,
            preserved_items=tuple(sorted(protected_ids)),
            conflicts=tuple(conflicts),
            claim_refs=subject_claims_map["style_transformation_and_wardrobe_development"],
        )

    # Re-evaluate revised outfit
    revised_items = list(request.items)
    if target_remove:
        revised_items = [i for i in revised_items if i.effective_id() != target_remove]
    if item is not None:
        revised_items.append(item)
    if spec.items:
        revised_items = list(spec.items)

    revised_req = replace(request, items=tuple(revised_items), alternatives=())
    revised_eval = evaluate_aesthetic(revised_req)

    # Check if replacement actually supports requested transformation direction
    t_dir = _slug(request.transformation_direction)
    if t_dir == "more-polished" and item is not None:
        item_desc = " ".join(filter(None, (_norm(item.subcategory), _norm(item.construction), _norm(item.footwear_subtype))))
        if any(bad in item_desc for bad in ("distressed", "ripped", "athletic sneakers", "gym shorts")):
            conflicts.append("Supplied alternative fails the requested more-polished transformation direction.")

    status = "conflict" if conflicts else revised_eval.overall_status
    return AestheticAlternativeEvaluation(
        alternative_id=spec.alternative_id,
        kind=spec.kind,
        status=status,
        classification=ownership_status,
        ownership_status=ownership_status,
        preserved_items=tuple(sorted(protected_ids)),
        preserved_characteristics=tuple(request.preserve + spec.preserve),
        changed_elements=spec.changes or ((f"replaced:{target_remove}->{item.effective_id()}" if target_remove and item else item.effective_id()) if item else ()),
        conflicts=tuple(conflicts) + revised_eval.explicit_conflicts + revised_eval.blocked_reasons,
        limitations=revised_eval.limitations[:3],
        claim_refs=subject_claims_map["style_transformation_and_wardrobe_development"],
        evidence_refs=revised_eval.input_evidence_references,
        re_evaluation_status=revised_eval.overall_status,
    )


def _clarification_questions(
    request: AestheticEvaluationRequest,
    resolved_concepts: tuple[dict[str, Any], ...],
    missing_essential: list[str],
    explicit_conflicts: list[str],
) -> tuple[k10.GarmentQuestion, ...]:
    questions: list[k10.GarmentQuestion] = []
    answered = set(request.temporary_context.get("answered_questions", ()))

    if any(c.get("query") and _norm(c["query"]) == "relaxed" and c.get("resolution") == "ambiguous" for c in resolved_concepts):
        questions.append(k10.GarmentQuestion(
            question_id="relaxed_meaning",
            prompt="Does 'relaxed' refer to garment fit or overall visual expression?",
            reason="Ambiguous style term affects silhouette vs. expression evaluation.",
            affects=("aesthetic_taxonomy_and_relationships", "desired_style_and_visual_expression"),
            kind="choice",
            options=("fit", "visual_expression"),
        ))
    if explicit_conflicts:
        questions.append(k10.GarmentQuestion(
            question_id="dislike_or_exclusion",
            prompt="Is the disliked aesthetic a soft preference or a strict exclusion for this request?",
            reason="Distinguishing soft dislike from hard exclusion changes conflict handling.",
            affects=("aesthetic_preferences_and_boundaries",),
            kind="choice",
            options=("soft_preference", "strict_exclusion"),
        ))
    if request.items and not (request.pinned_item_ids or request.preserved_item_ids or request.selected_item_ids):
        questions.append(k10.GarmentQuestion(
            question_id="preserve_selected",
            prompt="Must any selected garment remain unchanged?",
            reason="Preservation protects pinned garments during transformation.",
            affects=("style_transformation_and_wardrobe_development",),
            kind="text",
        ))
    if request.desired_expression == "polished" and any(_norm(i.fit) in _RELAXED_FITS for i in request.items):
        questions.append(k10.GarmentQuestion(
            question_id="preserve_relaxed_while_polished",
            prompt="Should the current outfit remain relaxed/minimalist while becoming more polished?",
            reason="Clarifies whether relaxed proportions should be preserved.",
            affects=("desired_style_and_visual_expression", "style_transformation_and_wardrobe_development"),
            kind="choice",
            options=("yes", "no"),
        ))
    if not request.no_purchase and request.max_budget is None and request.user_context.max_budget is None:
        questions.append(k10.GarmentQuestion(
            question_id="purchase_allowed",
            prompt="Are purchases permitted for this outfit?",
            reason="Separates owned-only transformations from catalog alternatives.",
            affects=("style_suitability_and_practical_adaptation",),
            kind="choice",
            options=("yes", "no"),
        ))

    return tuple(q for q in questions if q.question_id not in answered)[:3]


@dataclass(frozen=True)
class AestheticInteraction:
    request: AestheticEvaluationRequest
    evaluation: AestheticEvaluation
    answers: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(cls, request: AestheticEvaluationRequest) -> AestheticInteraction:
        return cls(request=request, evaluation=evaluate_aesthetic(request))

    def answer(self, question_id: str, value: str) -> AestheticInteraction:
        question = next((q for q in self.evaluation.clarification_questions if q.question_id == question_id), None)
        if question is None:
            raise ValueError(f"Unknown or unasked question: {question_id}")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Answer must be non-empty.")
        if question.kind == "choice" and question.options and value not in question.options:
            raise ValueError(f"Unsupported answer '{value}' for {question_id}.")

        req = self.request
        temp = dict(req.temporary_context)
        answered = list(temp.get("answered_questions", ()))
        answered.append(question_id)
        temp["answered_questions"] = answered

        if question_id == "relaxed_meaning":
            temp["relaxed_disambiguation"] = value
            if value == "visual_expression" and not req.desired_expression:
                req = replace(req, desired_expression="relaxed", temporary_context=temp)
            else:
                req = replace(req, temporary_context=temp)
        elif question_id == "dislike_or_exclusion":
            if value == "strict_exclusion" and req.user_context.disliked_aesthetics:
                uc = replace(
                    req.user_context,
                    explicit_exclusions=tuple(dict.fromkeys(req.user_context.explicit_exclusions + req.user_context.disliked_aesthetics)),
                )
                req = replace(req, user_context=uc, temporary_context=temp)
            else:
                req = replace(req, temporary_context=temp)
        elif question_id == "preserve_selected":
            valid_ids = {i.effective_id() for i in req.items if i.effective_id()}
            if value not in valid_ids:
                raise ValueError(f"Unknown garment id: {value}")
            req = replace(req, pinned_item_ids=tuple(dict.fromkeys(req.pinned_item_ids + (value,))), temporary_context=temp)
        elif question_id == "preserve_relaxed_while_polished":
            if value == "yes":
                req = replace(req, preserve=tuple(dict.fromkeys(req.preserve + ("preserve_relaxed_silhouette",))), temporary_context=temp)
            else:
                req = replace(req, temporary_context=temp)
        elif question_id == "purchase_allowed":
            req = replace(req, no_purchase=(value == "no"), temporary_context=temp)
        else:
            raise ValueError(f"Unsupported question: {question_id}")

        return AestheticInteraction(
            request=req,
            evaluation=evaluate_aesthetic(req),
            answers=self.answers + ((question_id, value),),
        )

    def correct_item(self, item_id: str, **changes: Any) -> AestheticInteraction:
        allowed = set(AestheticItem.__dataclass_fields__)
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"Unsupported correction fields: {sorted(unknown)}")
        output: list[AestheticItem] = []
        found = False
        for item in self.request.items:
            if item.effective_id() == item_id or item.name == item_id:
                found = True
                output.append(replace(item, **changes))
            else:
                output.append(item)
        if not found:
            raise ValueError(f"Unknown item: {item_id}")
        req = replace(self.request, items=tuple(output), alternatives=())
        return AestheticInteraction(
            request=req,
            evaluation=evaluate_aesthetic(req),
            answers=self.answers,
        )


__all__ = [
    "ALL_18_AESTHETICS",
    "AestheticAlternativeEvaluation",
    "AestheticAlternativeSpec",
    "AestheticEvaluation",
    "AestheticEvaluationRequest",
    "AestheticInteraction",
    "AestheticItem",
    "AestheticKnowledgeEligibility",
    "AestheticUserContext",
    "EVALUATION_PURPOSES",
    "EVALUATION_VERSION",
    "K12_SUBJECTS",
    "OVERALL_STATUSES",
    "OVERALL_STATUS_PRECEDENCE",
    "USER_MODEL_SUBJECTS",
    "evaluate_aesthetic",
]
