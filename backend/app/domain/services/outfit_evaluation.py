"""Pure-domain Outfit Intelligence for Module 4 (D3.7).

Composes D3.2-D3.6 component evaluators, D3.7 aesthetic intelligence, D2
appearance boundaries, and eligible FFO K11/KE10 knowledge into a shared,
non-scored outfit evaluation contract.

Pure-domain guarantees (BA-3):
- No FastAPI, SQLAlchemy, HTTP, DB/file I/O, environment reads, hidden clocks,
  or imports from `app.application` or `app.infrastructure`.
- Non-scored DimensionEvaluation outputs only (no arbitrary harmony scores).
- Individual component compatibility never automatically establishes combined
  outfit compatibility.
- Missing optional components (layer, footwear, accessories) never invalidate
  an outfit; missing information is never treated as incompatibility.
- Preserves existing operational outfit skeletons (`DEFAULT_OUTFIT_SLOTS`) and
  production recommendation algorithms untouched.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal

from app.domain.learning_controls import LearningControls
from app.domain.services.accessory_evaluation import (
    REL_BELT_COMPLEMENTS_TROUSERS_ID,
    AccessoryEvaluationResult,
    evaluate_accessory_candidate,
)
from app.domain.services.aesthetic_evaluation import (
    AestheticEvaluationResult,
    evaluate_aesthetic_candidate,
)
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    GAP_INELIGIBLE_EVIDENCE,
    GAP_MISSING_APPLICABLE_PRINCIPLE,
    GAP_MISSING_CANDIDATE_CONSTRUCTION,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    SUPPORTED_CONSTRAINT,
    UNKNOWN,
    DimensionEvaluation,
)
from app.domain.services.body_evaluation import BodyAppearanceResult
from app.domain.services.color_evaluation import (
    ColorEvaluationResult,
    evaluate_color_candidate,
)
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, _freeze_value
from app.domain.services.face_evaluation import FacialEvaluationPilotResult
from app.domain.services.ffo_bridge import ProductFfoBridgeResult
from app.domain.services.footwear_evaluation import (
    FootwearEvaluationResult,
    evaluate_footwear_candidate,
)
from app.domain.services.garment_evaluation import (
    RULE_FITTED_WIDE_BALANCED_ID,
    GarmentEvaluationResult,
    evaluate_garment_candidate,
)
from app.domain.services.knowledge_resolver import (
    KnowledgeResolutionResult,
    ResolvedKnowledgeItem,
)
from app.domain.services.material_evaluation import (
    MaterialEvaluationResult,
    evaluate_material_candidate,
)
from app.domain.services.outfit_compatibility import DEFAULT_OUTFIT_SLOTS
from app.domain.services.skin_evaluation import SkinAppearanceResult

K11_FORMULA_RULE_ID = "rule-k11-outfit-templates"
K11_GARMENT_COMBINATION_RULE_ID = "rule-k11-garment-combination"
K11_LAYERING_RULE_ID = "rule-k11-layering"
K11_MATERIAL_PATTERN_RULE_ID = "rule-k11-material-texture-pattern"
K11_FOOTWEAR_RULE_ID = "rule-k11-footwear"
K11_ACCESSORIES_RULE_ID = "rule-k11-accessories"
K11_FUNDAMENTALS_RULE_ID = "rule-k11-outfit-fundamentals"
K11_FIT_SILHOUETTE_RULE_ID = "rule-k11-fit-silhouette-proportion"
K11_COLOR_COORD_RULE_ID = "rule-k11-outfit-color-coordination"
K11_OCCASION_RULE_ID = "rule-k11-occasion-lifestyle-practical"
K11_EVIDENCE_RULE_ID = "rule-k11-evidence-confidence"
K11_FEEDBACK_RULE_ID = "rule-k11-feedback-history-learning"

REL_SNEAKERS_PAIR_DENIM_ID = "rel-sneakers-pair-denim"
REL_TRENCH_LAYERED_OXFORD_ID = "rel-trench-layered-oxford"
REL_WIDE_LEG_PAIRS_FITTED_TOP_ID = "rel-wide-leg-pairs-fitted-top"
RULE_CROPPED_HIGHRISE_LEGLINE_ID = "rule-cropped-highrise-legline"

_SLOT_ALIASES: Mapping[str, str] = MappingProxyType(
    {
        "top": "top",
        "upper_garment": "top",
        "bottom": "bottom",
        "lower_garment": "bottom",
        "one_piece": "one_piece",
        "one-piece": "one_piece",
        "full_body_garment": "one_piece",
        "dress": "one_piece",
        "layer": "layer",
        "outer_layer": "layer",
        "outerwear": "layer",
        "intermediate_layer": "layer",
        "footwear": "footwear",
        "shoes": "footwear",
        "accessories": "accessories",
        "accessory": "accessories",
        "functional_accessory": "accessories",
        "decorative_accessory": "accessories",
    }
)

OPTIONAL_OUTFIT_SLOTS = frozenset({"layer", "footwear", "accessories"})
GARMENT_OUTFIT_SLOTS = frozenset({"top", "bottom", "one_piece", "layer"})


def _norm(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.strip().lower().split())
    return cleaned or None


def normalize_outfit_slot(raw_slot: str) -> str:
    """Normalize supported outfit slot names to canonical D3.7 slots."""
    key = (_norm(raw_slot) or "").replace(" ", "_")
    canonical = _SLOT_ALIASES.get(key)
    if canonical is None:
        raise ValueError(
            f"Unsupported outfit slot: {raw_slot!r}. "
            f"Expected one of {tuple(sorted(set(_SLOT_ALIASES.values())))}"
        )
    return canonical


def classify_outfit_knowledge_kind(doc_id: str | None) -> str:
    """Distinguish structured formulas from combinations, qualitative & decision principles."""
    if not doc_id:
        return "unknown"
    if doc_id == K11_FORMULA_RULE_ID:
        return "structured_outfit_formula"
    if doc_id in (
        RULE_FITTED_WIDE_BALANCED_ID,
        REL_WIDE_LEG_PAIRS_FITTED_TOP_ID,
        REL_TRENCH_LAYERED_OXFORD_ID,
        REL_SNEAKERS_PAIR_DENIM_ID,
        REL_BELT_COMPLEMENTS_TROUSERS_ID,
        RULE_CROPPED_HIGHRISE_LEGLINE_ID,
    ):
        return "individual_garment_combination"
    if doc_id in (K11_EVIDENCE_RULE_ID, K11_FEEDBACK_RULE_ID):
        return "general_decision_principle"
    if doc_id.startswith("rule-k11-"):
        return "qualitative_outfit_principle"
    if doc_id.startswith("rule-k12-"):
        return "aesthetic_description"
    return "operational_or_other"


@dataclass(frozen=True)
class OutfitComponentInput:
    """A single selected component participating in an outfit evaluation."""

    component_id: str
    slot: str
    source_kind: Literal[
        "ffo_concept",
        "catalog_product",
        "wardrobe_item",
        "synthetic_fixture",
    ] = "ffo_concept"
    canonical_id: str | None = None
    category: str | None = None
    subcategory: str | None = None
    color: str | None = None
    colors: tuple[str, ...] = ()
    material: str | None = None
    upper_material: str | None = None
    metal: str | None = None
    composition_percentages: Mapping[str, float | int] | str | None = None
    inferred_materials: tuple[str, ...] = ()
    fit: str | None = None
    silhouette: str | None = None
    pattern: str | None = None
    aesthetic: str | None = None
    formality: str | None = None
    occasion: str | None = None
    season: str | None = None
    layering: str | None = None
    volume: str | None = None
    length: str | None = None
    cut: str | None = None
    neckline: str | None = None
    collar: str | None = None
    sleeve: str | None = None
    texture: str | None = None
    finish: str | None = None
    construction: tuple[str, ...] = ()
    size_label: str | None = None
    brand: str | None = None
    price: float | None = None
    currency: str | None = None
    owner_id: str | None = None
    wardrobe_item_id: str | None = None
    ffo_bridge_result: ProductFfoBridgeResult | None = None
    garment_measurements_cm: Mapping[str, float] = field(default_factory=dict)
    ease_allowance_cm: Mapping[str, float] = field(default_factory=dict)
    footwear_dimensions: Mapping[str, Any] = field(default_factory=dict)
    accessory_dimensions: Mapping[str, Any] = field(default_factory=dict)
    practical_features: Mapping[str, bool] = field(default_factory=dict)
    functional_characteristics: Mapping[str, Any] = field(default_factory=dict)
    frame_shape: str | None = None
    frame_construction: str | None = None
    optical_prescription_requested: bool = False
    adjustable: bool | None = None
    bag_capacity_liters: float | None = None
    comfort: str | None = None
    activity: str | None = None
    is_synthetic: bool = False

    def __post_init__(self) -> None:
        if not self.component_id or not self.component_id.strip():
            raise ValueError("component_id must be a non-empty string")
        object.__setattr__(self, "slot", normalize_outfit_slot(self.slot))
        object.__setattr__(self, "garment_measurements_cm", _freeze_value(self.garment_measurements_cm))
        object.__setattr__(self, "ease_allowance_cm", _freeze_value(self.ease_allowance_cm))
        object.__setattr__(self, "footwear_dimensions", _freeze_value(self.footwear_dimensions))
        object.__setattr__(self, "accessory_dimensions", _freeze_value(self.accessory_dimensions))
        object.__setattr__(self, "practical_features", _freeze_value(self.practical_features))
        object.__setattr__(
            self, "functional_characteristics", _freeze_value(self.functional_characteristics)
        )


@dataclass(frozen=True)
class OutfitComponentEvaluation:
    """Component-level evaluation kept separate from cross-component relationships."""

    component_id: str
    slot: str
    source_kind: str
    required: bool
    garment_evaluation: GarmentEvaluationResult | None = None
    footwear_evaluation: FootwearEvaluationResult | None = None
    accessory_evaluation: AccessoryEvaluationResult | None = None
    material_evaluation: MaterialEvaluationResult | None = None
    color_evaluation: ColorEvaluationResult | None = None


@dataclass(frozen=True)
class CrossComponentRelationshipResult:
    """Evaluation of one cross-component relationship."""

    relationship_kind: str
    source_slots: tuple[str, ...]
    dimension: DimensionEvaluation
    rule_id: str | None = None
    knowledge_kind: str | None = None


@dataclass(frozen=True)
class OutfitBudgetSummary:
    """Combined catalog & wardrobe budget semantics."""

    total_catalog_price: float | None
    catalog_currencies: tuple[str, ...]
    wardrobe_component_count: int
    catalog_component_count: int
    missing_price_component_ids: tuple[str, ...]
    currency_mismatch: bool
    mixed_currencies: bool
    budget_cap: float | None
    budget_currency: str | None
    within_budget: bool | None


@dataclass(frozen=True)
class OutfitEvaluationResult:
    """Pure-domain K11/K12 Outfit & Aesthetic Intelligence evaluation output."""

    candidate_id: str
    is_synthetic: bool
    operational_skeleton_slots: tuple[str, ...]
    component_evaluations: tuple[OutfitComponentEvaluation, ...]
    cross_component_relationships: tuple[CrossComponentRelationshipResult, ...]
    aesthetic_evaluation: AestheticEvaluationResult
    color_evaluation: ColorEvaluationResult | None
    budget_summary: OutfitBudgetSummary
    formula_classifications: Mapping[str, str]
    outfit_composition_completeness: DimensionEvaluation
    outfit_component_compatibility: DimensionEvaluation
    outfit_formula_evaluation: DimensionEvaluation
    outfit_aesthetic_compatibility: DimensionEvaluation
    outfit_physical_feasibility: DimensionEvaluation
    outfit_practical_suitability: DimensionEvaluation
    personal_outfit_preference_alignment: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    consumed_rules: tuple[str, ...] = ()
    d2_connections_used: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "formula_classifications", _freeze_value(self.formula_classifications)
        )


def _find_rule(
    rule_id: str,
    knowledge_result: KnowledgeResolutionResult | None,
) -> ResolvedKnowledgeItem | None:
    if knowledge_result is None:
        return None
    for item in knowledge_result.items:
        if item.doc_id == rule_id:
            return item
    return None


def _find_relationship_doc(
    rel_id: str,
    knowledge_result: KnowledgeResolutionResult | None,
) -> tuple[bool, str, str] | None:
    """Return (eligible, reason, doc_id) from item or item.relationships."""
    if knowledge_result is None:
        return None
    for item in knowledge_result.items:
        if item.doc_id == rel_id:
            return (item.eligibility.eligible, item.eligibility.reason, rel_id)
        for rel in item.relationships:
            if getattr(rel, "doc_id", None) == rel_id:
                rel_status = getattr(rel, "status", None)
                rel_eligible = (rel_status == "published") or (
                    rel_status == "reviewed"
                    and (
                        item.eligibility.receipt_verified
                        or "test_only_isolated_trust" in item.eligibility.restrictions
                    )
                )
                reason = (
                    "published_or_receipt_verified_relationship"
                    if rel_eligible
                    else f"{rel_status or 'ineligible'}_not_eligible"
                )
                return (rel_eligible, reason, rel_id)
    return None


def _verify_component_owner_scope(
    components: Sequence[OutfitComponentInput],
    owner: OwnerScope | None,
) -> None:
    if owner is None:
        return
    for comp in components:
        if comp.source_kind == "wardrobe_item" or comp.owner_id is not None:
            if not owner.is_authenticated:
                raise OwnerIsolationError(
                    f"Unauthenticated guest context cannot evaluate wardrobe component {comp.component_id!r}."
                )
            if comp.owner_id is not None and comp.owner_id != owner.owner_id:
                raise OwnerIsolationError(
                    f"Wardrobe component {comp.component_id!r} belongs to owner {comp.owner_id!r}, "
                    f"not {owner.owner_id!r}."
                )


def _evaluate_single_component(
    comp: OutfitComponentInput,
    *,
    required: bool,
    knowledge_result: KnowledgeResolutionResult | None,
    face_evaluation: FacialEvaluationPilotResult | None,
    skin_evaluation: SkinAppearanceResult | None,
    body_evaluation: BodyAppearanceResult | None,
    clothing_sizes: Sequence[Mapping[str, Any]],
    practical_restrictions: str | None,
    occasion: str | None,
    preferred_occasions: Sequence[str],
    request_budget_cap: float | None,
    request_budget_currency: str | None,
    preferred_garment_categories: Sequence[str],
    excluded_garment_categories: Sequence[str],
    preferred_fits: Sequence[str],
    preferred_materials: Sequence[str],
    excluded_materials: Sequence[str],
    preferred_patterns: Sequence[str],
    disliked_patterns: Sequence[str],
    preferred_aesthetics: Sequence[str],
    disliked_aesthetics: Sequence[str],
    preferred_colors: Sequence[str],
    disliked_colors: Sequence[str],
    cleared_color_preferences: bool,
    cleared_material_preferences: bool,
    learning_controls: LearningControls | None,
    is_synthetic: bool,
) -> OutfitComponentEvaluation:
    items = knowledge_result.items if knowledge_result is not None else ()
    comp_colors = list(comp.colors)
    if comp.color and _norm(comp.color) not in comp_colors:
        comp_colors.insert(0, comp.color)

    color_eval: ColorEvaluationResult | None = None
    if comp_colors:
        color_eval = evaluate_color_candidate(
            candidate_id=comp.component_id,
            colors=comp_colors,
            preferred_colors=preferred_colors,
            disliked_colors=disliked_colors,
            knowledge_result=knowledge_result,
            skin_evaluation=skin_evaluation,
            cleared_color_preferences=cleared_color_preferences,
            is_synthetic=is_synthetic or comp.is_synthetic,
        )

    merged_func: dict[str, Any] = dict(comp.practical_features or {})
    merged_func.update(comp.functional_characteristics or {})
    mat_eval: MaterialEvaluationResult | None = None
    if any((comp.material, comp.upper_material, comp.metal, comp.composition_percentages)):
        mat_eval = evaluate_material_candidate(
            candidate_id=comp.component_id,
            source_kind=comp.source_kind,
            fashion_category="footwear" if comp.slot == "footwear" else ("accessory" if comp.slot == "accessories" else "garment"),
            canonical_id=comp.canonical_id,
            candidate_attrs={
                "material": comp.material,
                "upper_material": comp.upper_material,
                "metal": comp.metal,
                "construction": comp.construction,
                "finish": comp.finish,
                "texture": comp.texture,
            },
            composition_percentages=comp.composition_percentages,
            inferred_materials=comp.inferred_materials,
            matched_items=items,
            knowledge_result=knowledge_result,
            practical_restrictions=practical_restrictions,
            verified_functional_features=merged_func,
            preferred_materials=preferred_materials,
            excluded_materials=excluded_materials,
            cleared_material_preferences=cleared_material_preferences,
            learning_controls=learning_controls,
            is_synthetic=is_synthetic or comp.is_synthetic,
        )

    garment_eval: GarmentEvaluationResult | None = None
    footwear_eval: FootwearEvaluationResult | None = None
    accessory_eval: AccessoryEvaluationResult | None = None

    if comp.slot in GARMENT_OUTFIT_SLOTS:
        garment_eval = evaluate_garment_candidate(
            candidate_id=comp.component_id,
            fashion_category="garment",
            source_kind=comp.source_kind,
            canonical_id=comp.canonical_id,
            candidate_attrs={
                "category": comp.category,
                "subcategory": comp.subcategory,
                "construction": comp.construction,
                "cut": comp.cut,
                "fit": comp.fit,
                "silhouette": comp.silhouette,
                "length": comp.length,
                "volume": comp.volume,
                "neckline": comp.neckline,
                "collar": comp.collar,
                "sleeve": comp.sleeve,
                "material": comp.material,
                "pattern": comp.pattern,
                "formality": comp.formality,
                "layering": comp.layering,
            },
            matched_items=items,
            knowledge_result=knowledge_result,
            ffo_bridge_result=comp.ffo_bridge_result,
            body_evaluation=body_evaluation,
            color_evaluation=color_eval,
            clothing_sizes=clothing_sizes,
            garment_measurements_cm=comp.garment_measurements_cm,
            ease_allowance_cm=comp.ease_allowance_cm,
            practical_restrictions=practical_restrictions,
            occasion=occasion,
            preferred_occasions=preferred_occasions,
            candidate_occasion=comp.occasion,
            request_budget_cap=request_budget_cap,
            request_budget_currency=request_budget_currency,
            candidate_price=0.0 if comp.source_kind == "wardrobe_item" else comp.price,
            candidate_currency=comp.currency,
            candidate_colors=comp_colors,
            candidate_aesthetic=comp.aesthetic,
            preferred_garment_categories=preferred_garment_categories,
            excluded_garment_categories=excluded_garment_categories,
            preferred_fits=preferred_fits,
            preferred_materials=preferred_materials,
            excluded_materials=excluded_materials,
            preferred_patterns=preferred_patterns,
            disliked_patterns=disliked_patterns,
            preferred_aesthetics=preferred_aesthetics,
            disliked_aesthetics=disliked_aesthetics,
            preferred_colors=preferred_colors,
            disliked_colors=disliked_colors,
            cleared_color_preferences=cleared_color_preferences,
            learning_controls=learning_controls,
            is_synthetic=is_synthetic or comp.is_synthetic,
        )
    elif comp.slot == "footwear":
        footwear_eval = evaluate_footwear_candidate(
            candidate_id=comp.component_id,
            source_kind=comp.source_kind,
            canonical_id=comp.canonical_id,
            knowledge_concept_queries=(),
            candidate_attrs={
                "category": comp.category,
                "subcategory": comp.subcategory,
                "construction": comp.construction,
                "upper_material": comp.upper_material,
                "material": comp.material,
                "formality": comp.formality,
                "color": comp.color,
                "comfort": comp.comfort,
                "activity": comp.activity,
            },
            matched_items=items,
            knowledge_result=knowledge_result,
            ffo_bridge_result=comp.ffo_bridge_result,
            body_evaluation=body_evaluation,
            color_evaluation=color_eval,
            clothing_sizes=clothing_sizes,
            candidate_size_label=comp.size_label,
            candidate_brand=comp.brand,
            footwear_dimensions=comp.footwear_dimensions,
            practical_features=comp.practical_features,
            practical_restrictions=practical_restrictions,
            occasion=occasion,
            preferred_occasions=preferred_occasions,
            candidate_occasion=comp.occasion,
            request_budget_cap=request_budget_cap,
            request_budget_currency=request_budget_currency,
            candidate_price=0.0 if comp.source_kind == "wardrobe_item" else comp.price,
            candidate_currency=comp.currency,
            candidate_colors=comp_colors,
            candidate_aesthetic=comp.aesthetic,
            preferred_garment_categories=preferred_garment_categories,
            excluded_garment_categories=excluded_garment_categories,
            preferred_materials=preferred_materials,
            excluded_materials=excluded_materials,
            preferred_aesthetics=preferred_aesthetics,
            disliked_aesthetics=disliked_aesthetics,
            preferred_colors=preferred_colors,
            disliked_colors=disliked_colors,
            cleared_color_preferences=cleared_color_preferences,
            learning_controls=learning_controls,
            is_synthetic=is_synthetic or comp.is_synthetic,
        )
    elif comp.slot == "accessories":
        accessory_eval = evaluate_accessory_candidate(
            candidate_id=comp.component_id,
            source_kind=comp.source_kind,
            canonical_id=comp.canonical_id,
            knowledge_concept_queries=(),
            candidate_attrs={
                "category": comp.category,
                "subcategory": comp.subcategory,
                "construction": comp.construction,
                "shape": comp.frame_shape,
                "material": comp.material,
                "metal": comp.metal,
                "color": comp.color,
                "finish": comp.finish,
                "pattern": comp.pattern,
                "formality": comp.formality,
                "functional_characteristics": comp.functional_characteristics,
            },
            matched_items=items,
            knowledge_result=knowledge_result,
            ffo_bridge_result=comp.ffo_bridge_result,
            face_evaluation=face_evaluation,
            body_evaluation=body_evaluation,
            color_evaluation=color_eval,
            clothing_sizes=clothing_sizes,
            accessory_dimensions=comp.accessory_dimensions,
            bag_capacity_liters=comp.bag_capacity_liters,
            adjustable=comp.adjustable,
            frame_shape=comp.frame_shape,
            frame_construction=comp.frame_construction,
            optical_prescription_requested=comp.optical_prescription_requested,
            functional_characteristics=comp.functional_characteristics,
            practical_restrictions=practical_restrictions,
            occasion=occasion,
            preferred_occasions=preferred_occasions,
            candidate_occasion=comp.occasion,
            request_budget_cap=request_budget_cap,
            request_budget_currency=request_budget_currency,
            candidate_price=0.0 if comp.source_kind == "wardrobe_item" else comp.price,
            candidate_currency=comp.currency,
            candidate_colors=comp_colors,
            candidate_aesthetic=comp.aesthetic,
            preferred_garment_categories=preferred_garment_categories,
            excluded_garment_categories=excluded_garment_categories,
            preferred_materials=preferred_materials,
            excluded_materials=excluded_materials,
            preferred_patterns=preferred_patterns,
            disliked_patterns=disliked_patterns,
            preferred_aesthetics=preferred_aesthetics,
            disliked_aesthetics=disliked_aesthetics,
            preferred_colors=preferred_colors,
            disliked_colors=disliked_colors,
            cleared_color_preferences=cleared_color_preferences,
            learning_controls=learning_controls,
            is_synthetic=is_synthetic or comp.is_synthetic,
        )

    return OutfitComponentEvaluation(
        component_id=comp.component_id,
        slot=comp.slot,
        source_kind=comp.source_kind,
        required=required,
        garment_evaluation=garment_eval,
        footwear_evaluation=footwear_eval,
        accessory_evaluation=accessory_eval,
        material_evaluation=mat_eval,
        color_evaluation=color_eval,
    )


def _evaluate_cross_component_relationships(
    *,
    components: Sequence[OutfitComponentInput],
    top_fit: str | None,
    bottom_silhouette: str | None,
    top_concept: str | None,
    bottom_concept: str | None,
    outfit_color_eval: ColorEvaluationResult | None,
    knowledge_result: KnowledgeResolutionResult | None,
    is_synthetic: bool,
) -> tuple[tuple[CrossComponentRelationshipResult, ...], tuple[str, ...]]:
    """Evaluate cross-component relationships using eligible published FFO rules only."""
    by_slot: dict[str, list[OutfitComponentInput]] = {}
    for c in components:
        by_slot.setdefault(c.slot, []).append(c)

    top_comp = (by_slot.get("top") or [None])[0]
    bottom_comp = (by_slot.get("bottom") or [None])[0]
    layer_comp = (by_slot.get("layer") or [None])[0]
    footwear_comp = (by_slot.get("footwear") or [None])[0]
    acc_comps = by_slot.get("accessories") or []

    eff_top_fit = _norm(top_comp.fit if top_comp is not None and top_comp.fit else top_fit)
    eff_bottom_sil = _norm(
        bottom_comp.silhouette
        if bottom_comp is not None and bottom_comp.silhouette
        else bottom_silhouette
    )
    eff_top_concept = _norm(
        top_comp.canonical_id or top_comp.subcategory
        if top_comp is not None
        else top_concept
    )
    eff_bottom_concept = _norm(
        bottom_comp.canonical_id or bottom_comp.subcategory
        if bottom_comp is not None
        else bottom_concept
    )

    rels: list[CrossComponentRelationshipResult] = []
    consumed_rules: list[str] = []

    # 1. Garment-to-garment silhouette/volume (`rule-fitted-wide-balanced` published)
    rule_fwb = _find_rule(RULE_FITTED_WIDE_BALANCED_ID, knowledge_result)
    if rule_fwb is not None:
        if not rule_fwb.eligibility.eligible:
            rels.append(
                CrossComponentRelationshipResult(
                    relationship_kind="garment_to_garment_silhouette",
                    source_slots=("top", "bottom"),
                    rule_id=rule_fwb.doc_id,
                    knowledge_kind=classify_outfit_knowledge_kind(rule_fwb.doc_id),
                    dimension=DimensionEvaluation(
                        dimension="outfit_component_compatibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=is_synthetic,
                        rule_id=rule_fwb.doc_id,
                        policy_blockers=(rule_fwb.eligibility.reason,),
                        reasons=(GAP_INELIGIBLE_EVIDENCE,),
                    ),
                )
            )
        else:
            when = rule_fwb.attributes.get("when") or {}
            effect = rule_fwb.attributes.get("effect") or "balanced_volume"
            req_top = _norm(when.get("top"))
            req_bottom = _norm(when.get("bottom"))
            if not eff_top_fit or not eff_bottom_sil:
                missing = []
                if not eff_top_fit:
                    missing.append("top_fit")
                if not eff_bottom_sil:
                    missing.append("bottom_silhouette")
                rels.append(
                    CrossComponentRelationshipResult(
                        relationship_kind="garment_to_garment_silhouette",
                        source_slots=("top", "bottom"),
                        rule_id=rule_fwb.doc_id,
                        knowledge_kind=classify_outfit_knowledge_kind(rule_fwb.doc_id),
                        dimension=DimensionEvaluation(
                            dimension="outfit_component_compatibility",
                            status=UNKNOWN,
                            is_synthetic=is_synthetic,
                            rule_id=rule_fwb.doc_id,
                            missing_candidate_fields=tuple(missing),
                            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
                        ),
                    )
                )
            elif eff_top_fit == req_top and eff_bottom_sil == req_bottom:
                consumed_rules.append(RULE_FITTED_WIDE_BALANCED_ID)
                rels.append(
                    CrossComponentRelationshipResult(
                        relationship_kind="garment_to_garment_silhouette",
                        source_slots=("top", "bottom"),
                        rule_id=rule_fwb.doc_id,
                        knowledge_kind=classify_outfit_knowledge_kind(rule_fwb.doc_id),
                        dimension=DimensionEvaluation(
                            dimension="outfit_component_compatibility",
                            status=SUPPORTED_COMPATIBLE,
                            is_synthetic=is_synthetic,
                            rule_id=rule_fwb.doc_id,
                            consumed_knowledge_fields=(
                                f"{RULE_FITTED_WIDE_BALANCED_ID}.when",
                                f"{RULE_FITTED_WIDE_BALANCED_ID}.effect",
                            ),
                            reasons=(f"ffo_rule_matched:{effect}",),
                        ),
                    )
                )
            else:
                rels.append(
                    CrossComponentRelationshipResult(
                        relationship_kind="garment_to_garment_silhouette",
                        source_slots=("top", "bottom"),
                        rule_id=rule_fwb.doc_id,
                        knowledge_kind=classify_outfit_knowledge_kind(rule_fwb.doc_id),
                        dimension=DimensionEvaluation(
                            dimension="outfit_component_compatibility",
                            status=UNKNOWN,
                            is_synthetic=is_synthetic,
                            rule_id=rule_fwb.doc_id,
                            consumed_knowledge_fields=(f"{RULE_FITTED_WIDE_BALANCED_ID}.when",),
                            reasons=("outfit_rule_precondition_not_met",),
                        ),
                    )
                )

    # 2. Garment-to-footwear (only when footwear is present)
    if footwear_comp is not None:
        fw_rel = _find_relationship_doc(REL_SNEAKERS_PAIR_DENIM_ID, knowledge_result)
        fw_rule = _find_rule(K11_FOOTWEAR_RULE_ID, knowledge_result)
        if fw_rel is not None:
            rel_ok, rel_reason, rel_doc_id = fw_rel
            if not rel_ok:
                rels.append(
                    CrossComponentRelationshipResult(
                        relationship_kind="garment_to_footwear",
                        source_slots=("bottom", "footwear"),
                        rule_id=rel_doc_id,
                        knowledge_kind=classify_outfit_knowledge_kind(rel_doc_id),
                        dimension=DimensionEvaluation(
                            dimension="outfit_component_compatibility",
                            status=INELIGIBLE_KNOWLEDGE,
                            is_synthetic=is_synthetic,
                            rule_id=rel_doc_id,
                            policy_blockers=(rel_reason,),
                            reasons=(GAP_INELIGIBLE_EVIDENCE,),
                        ),
                    )
                )
            else:
                fw_id = _norm(footwear_comp.canonical_id or footwear_comp.subcategory) or ""
                bot_id = eff_bottom_concept or ""
                if "sneaker" in fw_id and ("denim" in bot_id or "jean" in bot_id):
                    consumed_rules.append(rel_doc_id)
                    rels.append(
                        CrossComponentRelationshipResult(
                            relationship_kind="garment_to_footwear",
                            source_slots=("bottom", "footwear"),
                            rule_id=rel_doc_id,
                            knowledge_kind=classify_outfit_knowledge_kind(rel_doc_id),
                            dimension=DimensionEvaluation(
                                dimension="outfit_component_compatibility",
                                status=SUPPORTED_COMPATIBLE,
                                is_synthetic=is_synthetic,
                                rule_id=rel_doc_id,
                                consumed_knowledge_fields=(f"{rel_doc_id}.relationship",),
                                reasons=("ffo_footwear_garment_relationship_matched",),
                            ),
                        )
                    )
                else:
                    rels.append(
                        CrossComponentRelationshipResult(
                            relationship_kind="garment_to_footwear",
                            source_slots=("bottom", "footwear"),
                            rule_id=rel_doc_id,
                            knowledge_kind=classify_outfit_knowledge_kind(rel_doc_id),
                            dimension=DimensionEvaluation(
                                dimension="outfit_component_compatibility",
                                status=UNKNOWN,
                                is_synthetic=is_synthetic,
                                rule_id=rel_doc_id,
                                reasons=("footwear_relationship_precondition_not_met",),
                            ),
                        )
                    )
        elif fw_rule is not None and not fw_rule.eligibility.eligible:
            rels.append(
                CrossComponentRelationshipResult(
                    relationship_kind="garment_to_footwear",
                    source_slots=("bottom", "footwear"),
                    rule_id=fw_rule.doc_id,
                    knowledge_kind=classify_outfit_knowledge_kind(fw_rule.doc_id),
                    dimension=DimensionEvaluation(
                        dimension="outfit_component_compatibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=is_synthetic,
                        rule_id=fw_rule.doc_id,
                        policy_blockers=(fw_rule.eligibility.reason,),
                        reasons=(GAP_INELIGIBLE_EVIDENCE,),
                    ),
                )
            )
        else:
            rels.append(
                CrossComponentRelationshipResult(
                    relationship_kind="garment_to_footwear",
                    source_slots=("bottom", "footwear"),
                    dimension=DimensionEvaluation(
                        dimension="outfit_component_compatibility",
                        status=UNKNOWN,
                        is_synthetic=is_synthetic,
                        reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
                    ),
                )
            )

    # 3. Garment-to-accessory (only when accessories are present)
    if acc_comps:
        acc_rule = _find_rule(REL_BELT_COMPLEMENTS_TROUSERS_ID, knowledge_result) or _find_rule(
            K11_ACCESSORIES_RULE_ID, knowledge_result
        )
        if acc_rule is not None and not acc_rule.eligibility.eligible:
            rels.append(
                CrossComponentRelationshipResult(
                    relationship_kind="garment_to_accessory",
                    source_slots=("bottom", "accessories"),
                    rule_id=acc_rule.doc_id,
                    knowledge_kind=classify_outfit_knowledge_kind(acc_rule.doc_id),
                    dimension=DimensionEvaluation(
                        dimension="outfit_component_compatibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=is_synthetic,
                        rule_id=acc_rule.doc_id,
                        policy_blockers=(acc_rule.eligibility.reason,),
                        reasons=(GAP_INELIGIBLE_EVIDENCE,),
                    ),
                )
            )
        elif acc_rule is not None and acc_rule.eligibility.eligible:
            has_belt = any("belt" in (_norm(a.canonical_id or a.subcategory) or "") for a in acc_comps)
            has_trousers = eff_bottom_concept is not None and "trouser" in eff_bottom_concept
            if has_belt and has_trousers:
                consumed_rules.append(acc_rule.doc_id or REL_BELT_COMPLEMENTS_TROUSERS_ID)
                rels.append(
                    CrossComponentRelationshipResult(
                        relationship_kind="garment_to_accessory",
                        source_slots=("bottom", "accessories"),
                        rule_id=acc_rule.doc_id,
                        knowledge_kind=classify_outfit_knowledge_kind(acc_rule.doc_id),
                        dimension=DimensionEvaluation(
                            dimension="outfit_component_compatibility",
                            status=SUPPORTED_COMPATIBLE,
                            is_synthetic=is_synthetic,
                            rule_id=acc_rule.doc_id,
                            consumed_knowledge_fields=(f"{acc_rule.doc_id}.relationship",),
                            reasons=("ffo_accessory_garment_relationship_matched",),
                        ),
                    )
                )

    # 4. Layering relationship (only when layer is present)
    if layer_comp is not None:
        layer_rule = _find_rule(REL_TRENCH_LAYERED_OXFORD_ID, knowledge_result) or _find_rule(
            K11_LAYERING_RULE_ID, knowledge_result
        )
        if layer_rule is not None and not layer_rule.eligibility.eligible:
            rels.append(
                CrossComponentRelationshipResult(
                    relationship_kind="layering",
                    source_slots=("top", "layer"),
                    rule_id=layer_rule.doc_id,
                    knowledge_kind=classify_outfit_knowledge_kind(layer_rule.doc_id),
                    dimension=DimensionEvaluation(
                        dimension="outfit_component_compatibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=is_synthetic,
                        rule_id=layer_rule.doc_id,
                        policy_blockers=(layer_rule.eligibility.reason,),
                        reasons=(GAP_INELIGIBLE_EVIDENCE,),
                    ),
                )
            )
        elif layer_rule is not None and layer_rule.eligibility.eligible:
            l_id = _norm(layer_comp.canonical_id or layer_comp.subcategory) or ""
            t_id = eff_top_concept or ""
            if "trench" in l_id and "oxford" in t_id:
                consumed_rules.append(layer_rule.doc_id or REL_TRENCH_LAYERED_OXFORD_ID)
                rels.append(
                    CrossComponentRelationshipResult(
                        relationship_kind="layering",
                        source_slots=("top", "layer"),
                        rule_id=layer_rule.doc_id,
                        knowledge_kind=classify_outfit_knowledge_kind(layer_rule.doc_id),
                        dimension=DimensionEvaluation(
                            dimension="outfit_component_compatibility",
                            status=SUPPORTED_COMPATIBLE,
                            is_synthetic=is_synthetic,
                            rule_id=layer_rule.doc_id,
                            consumed_knowledge_fields=(f"{layer_rule.doc_id}.relationship",),
                            reasons=("ffo_layering_relationship_matched",),
                        ),
                    )
                )

    # 5. Color & palette coordination across outfit
    if outfit_color_eval is not None:
        c_dim = (
            outfit_color_eval.palette_membership
            if outfit_color_eval.palette_membership.status != UNKNOWN
            else outfit_color_eval.outfit_color_compatibility
        )
        if c_dim.status != UNKNOWN or len(outfit_color_eval.color_identities) >= 2:
            consumed_rules.extend(outfit_color_eval.consumed_rules)
            rels.append(
                CrossComponentRelationshipResult(
                    relationship_kind="color_and_palette_coordination",
                    source_slots=tuple(dict.fromkeys(c.slot for c in components if c.color or c.colors)) or ("outfit",),
                    rule_id=c_dim.rule_id,
                    dimension=c_dim,
                )
            )

    return tuple(rels), tuple(dict.fromkeys(consumed_rules))


def evaluate_outfit_formula_intelligence(
    *,
    requested_formula_id: str | None,
    components: Sequence[OutfitComponentInput],
    knowledge_result: KnowledgeResolutionResult | None,
    is_synthetic: bool = False,
) -> tuple[DimensionEvaluation, Mapping[str, str], tuple[str, ...]]:
    """Evaluate structured outfit formulas separately from general outfit principles."""
    classifications: dict[str, str] = {}
    if knowledge_result is not None:
        for item in knowledge_result.items:
            if item.doc_id:
                classifications[item.doc_id] = classify_outfit_knowledge_kind(item.doc_id)

    formula_rule = _find_rule(K11_FORMULA_RULE_ID, knowledge_result)
    if formula_rule is None:
        if requested_formula_id:
            return (
                DimensionEvaluation(
                    dimension="outfit_formula_evaluation",
                    status=UNKNOWN,
                    is_synthetic=is_synthetic,
                    reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
                    evidence_notes=("structured_formula_rule_not_queried_operational_preserved",),
                ),
                classifications,
                (),
            )
        return (
            DimensionEvaluation(
                dimension="outfit_formula_evaluation",
                status=NOT_EVALUATED,
                is_synthetic=is_synthetic,
                reasons=("no_structured_formula_requested",),
            ),
            classifications,
            (),
        )

    if not formula_rule.eligibility.eligible:
        return (
            DimensionEvaluation(
                dimension="outfit_formula_evaluation",
                status=INELIGIBLE_KNOWLEDGE,
                is_synthetic=is_synthetic,
                rule_id=formula_rule.doc_id,
                consumed_knowledge_fields=(K11_FORMULA_RULE_ID,),
                policy_blockers=(formula_rule.eligibility.reason,),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
                evidence_notes=("structured_formula_execution_blocked_preserving_operational_outfit_behavior",),
            ),
            classifications,
            (),
        )

    # Eligible formula rule (e.g. authorized test_only receipt)
    formulas = formula_rule.attributes.get("formulas") or ()
    target_id = _norm(requested_formula_id)
    matched_formula = None
    for f in formulas:
        if isinstance(f, Mapping) and _norm(f.get("formula_id")) == target_id:
            matched_formula = f
            break

    if matched_formula is None:
        return (
            DimensionEvaluation(
                dimension="outfit_formula_evaluation",
                status=UNKNOWN,
                is_synthetic=is_synthetic,
                rule_id=formula_rule.doc_id,
                reasons=("requested_formula_id_not_found",),
            ),
            classifications,
            (),
        )

    present_slots = {c.slot for c in components}
    missing_roles: list[str] = []
    for role_spec in matched_formula.get("roles") or ():
        if not isinstance(role_spec, Mapping) or not role_spec.get("required"):
            continue
        role_name = _norm(role_spec.get("role")) or ""
        alts = [_norm(a) for a in (role_spec.get("alternatives") or ())]
        if role_name == "main_garment":
            if not (present_slots & {"top", "bottom", "one_piece"}):
                missing_roles.append("main_garment")
        elif role_name == "full_body_garment":
            if "one_piece" not in present_slots:
                missing_roles.append("one_piece")
        elif role_name in ("top", "bottom"):
            if role_name not in present_slots and not any(
                a in present_slots for a in alts if a
            ):
                missing_roles.append(role_name)

    if missing_roles:
        return (
            DimensionEvaluation(
                dimension="outfit_formula_evaluation",
                status=UNKNOWN,
                is_synthetic=is_synthetic,
                rule_id=formula_rule.doc_id,
                consumed_knowledge_fields=(f"{K11_FORMULA_RULE_ID}.formulas.{requested_formula_id}",),
                missing_candidate_fields=tuple(missing_roles),
                reasons=("formula_required_roles_missing",),
            ),
            classifications,
            (),
        )

    return (
        DimensionEvaluation(
            dimension="outfit_formula_evaluation",
            status=SUPPORTED_COMPATIBLE,
            is_synthetic=is_synthetic,
            rule_id=formula_rule.doc_id,
            consumed_knowledge_fields=(f"{K11_FORMULA_RULE_ID}.formulas.{requested_formula_id}",),
            reasons=(f"structured_formula_matched:{requested_formula_id}",),
            evidence_notes=tuple(matched_formula.get("practical_limitations") or ()),
        ),
        classifications,
        (K11_FORMULA_RULE_ID,),
    )


def evaluate_outfit_budget(
    *,
    components: Sequence[OutfitComponentInput],
    fallback_price: float | None,
    fallback_currency: str | None,
    request_budget_cap: float | None,
    request_budget_currency: str | None,
) -> OutfitBudgetSummary:
    """Compute combined catalog+wardrobe budget without hiding missing prices or mixed currencies."""
    if not components:
        total = fallback_price
        cur = _norm(fallback_currency)
        req_cur = _norm(request_budget_currency)
        cur_mismatch = bool(req_cur and cur and cur != req_cur)
        within = (
            total <= request_budget_cap
            if (total is not None and request_budget_cap is not None and not cur_mismatch)
            else None
        )
        return OutfitBudgetSummary(
            total_catalog_price=total,
            catalog_currencies=(cur,) if cur else (),
            wardrobe_component_count=0,
            catalog_component_count=1 if total is not None else 0,
            missing_price_component_ids=(),
            currency_mismatch=cur_mismatch,
            mixed_currencies=False,
            budget_cap=request_budget_cap,
            budget_currency=req_cur,
            within_budget=within,
        )

    wardrobe_count = 0
    catalog_count = 0
    missing_price_ids: list[str] = []
    currencies: list[str] = []
    total_price = 0.0

    seen_catalog_ids: set[str] = set()
    for comp in components:
        if comp.source_kind == "wardrobe_item":
            wardrobe_count += 1
            continue
        if comp.component_id and comp.component_id in seen_catalog_ids:
            continue
        if comp.component_id:
            seen_catalog_ids.add(comp.component_id)
        catalog_count += 1
        if comp.price is None:
            missing_price_ids.append(comp.component_id)
        else:
            total_price += float(comp.price)
        c_cur = _norm(comp.currency)
        if c_cur and c_cur not in currencies:
            currencies.append(c_cur)

    req_cur = _norm(request_budget_currency)
    mixed = len(currencies) > 1
    mismatch = bool(req_cur and any(c != req_cur for c in currencies))

    if catalog_count == 0 and wardrobe_count > 0:
        eff_total: float | None = 0.0
    elif missing_price_ids or mixed or mismatch:
        eff_total = None
    else:
        eff_total = total_price

    within = (
        eff_total <= request_budget_cap
        if (eff_total is not None and request_budget_cap is not None)
        else None
    )

    return OutfitBudgetSummary(
        total_catalog_price=eff_total,
        catalog_currencies=tuple(currencies),
        wardrobe_component_count=wardrobe_count,
        catalog_component_count=catalog_count,
        missing_price_component_ids=tuple(missing_price_ids),
        currency_mismatch=mismatch,
        mixed_currencies=mixed,
        budget_cap=request_budget_cap,
        budget_currency=req_cur,
        within_budget=within,
    )


def evaluate_outfit_candidate(
    *,
    candidate_id: str,
    components: Sequence[OutfitComponentInput] = (),
    top_fit: str | None = None,
    bottom_silhouette: str | None = None,
    top_concept: str | None = None,
    bottom_concept: str | None = None,
    colors: Sequence[str] = (),
    requested_palette: str | None = None,
    explicit_aesthetic: str | None = None,
    requested_formula_id: str | None = None,
    fallback_price: float | None = None,
    fallback_currency: str | None = None,
    candidate_occasion: str | None = None,
    owner: OwnerScope | None = None,
    knowledge_result: KnowledgeResolutionResult | None = None,
    face_evaluation: FacialEvaluationPilotResult | None = None,
    skin_evaluation: SkinAppearanceResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    clothing_sizes: Sequence[Mapping[str, Any]] = (),
    practical_restrictions: str | None = None,
    occasion: str | None = None,
    preferred_occasions: Sequence[str] = (),
    request_budget_cap: float | None = None,
    request_budget_currency: str | None = None,
    preferred_garment_categories: Sequence[str] = (),
    excluded_garment_categories: Sequence[str] = (),
    preferred_fits: Sequence[str] = (),
    preferred_materials: Sequence[str] = (),
    excluded_materials: Sequence[str] = (),
    preferred_patterns: Sequence[str] = (),
    disliked_patterns: Sequence[str] = (),
    preferred_aesthetics: Sequence[str] = (),
    disliked_aesthetics: Sequence[str] = (),
    preferred_colors: Sequence[str] = (),
    disliked_colors: Sequence[str] = (),
    style_type: str | None = None,
    cleared_color_preferences: bool = False,
    cleared_material_preferences: bool = False,
    cleared_aesthetic_preferences: bool = False,
    learning_controls: LearningControls | None = None,
    is_synthetic: bool = False,
) -> OutfitEvaluationResult:
    """Evaluate a multi-component outfit across K11/K12 dimensions without scoring."""
    _verify_component_owner_scope(components, owner)
    eff_synthetic = is_synthetic or any(c.is_synthetic for c in components)

    # 1. Composition completeness (required vs optional slots)
    present_slots = [c.slot for c in components]
    slot_counts: dict[str, int] = {}
    for s in present_slots:
        slot_counts[s] = slot_counts.get(s, 0) + 1

    duplicate_single_slots = [
        s for s, cnt in slot_counts.items() if cnt > 1 and s not in ("accessories", "layer")
    ]
    has_separates = "top" in slot_counts and "bottom" in slot_counts
    has_one_piece = "one_piece" in slot_counts
    has_legacy_pair = bool(_norm(top_fit) and _norm(bottom_silhouette))

    if duplicate_single_slots:
        comp_complete_dim = DimensionEvaluation(
            dimension="outfit_composition_completeness",
            status=SUPPORTED_INCOMPATIBLE,
            is_synthetic=eff_synthetic,
            reasons=("duplicate_required_outfit_slot",),
            evidence_notes=tuple(f"duplicate_slot:{s}" for s in duplicate_single_slots),
        )
    elif has_separates or has_one_piece or (not components and has_legacy_pair):
        comp_complete_dim = DimensionEvaluation(
            dimension="outfit_composition_completeness",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=eff_synthetic,
            reasons=("required_outfit_structure_present",),
            evidence_notes=("optional_slots_not_required",),
        )
    elif components:
        missing_req = ["bottom_or_one_piece"] if "top" in slot_counts else ["top_or_one_piece"]
        comp_complete_dim = DimensionEvaluation(
            dimension="outfit_composition_completeness",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            missing_candidate_fields=tuple(missing_req),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )
    else:
        comp_complete_dim = DimensionEvaluation(
            dimension="outfit_composition_completeness",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            missing_candidate_fields=("outfit_components",),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )

    # 2. Evaluate each component independently
    comp_evals: list[OutfitComponentEvaluation] = []
    for comp in components:
        is_req = comp.slot in ("top", "bottom", "one_piece")
        comp_evals.append(
            _evaluate_single_component(
                comp,
                required=is_req,
                knowledge_result=knowledge_result,
                face_evaluation=face_evaluation,
                skin_evaluation=skin_evaluation,
                body_evaluation=body_evaluation,
                clothing_sizes=clothing_sizes,
                practical_restrictions=practical_restrictions,
                occasion=occasion,
                preferred_occasions=preferred_occasions,
                request_budget_cap=request_budget_cap,
                request_budget_currency=request_budget_currency,
                preferred_garment_categories=preferred_garment_categories,
                excluded_garment_categories=excluded_garment_categories,
                preferred_fits=preferred_fits,
                preferred_materials=preferred_materials,
                excluded_materials=excluded_materials,
                preferred_patterns=preferred_patterns,
                disliked_patterns=disliked_patterns,
                preferred_aesthetics=preferred_aesthetics,
                disliked_aesthetics=disliked_aesthetics,
                preferred_colors=preferred_colors,
                disliked_colors=disliked_colors,
                cleared_color_preferences=cleared_color_preferences,
                cleared_material_preferences=cleared_material_preferences,
                learning_controls=learning_controls,
                is_synthetic=eff_synthetic,
            )
        )

    # 3. Outfit-level color coordination
    all_colors: list[str] = []
    for c in colors:
        nc = _norm(c)
        if nc and nc not in all_colors:
            all_colors.append(nc)
    for comp in components:
        for col in (comp.color, *comp.colors):
            nc = _norm(col)
            if nc and nc not in all_colors:
                all_colors.append(nc)

    outfit_color_eval: ColorEvaluationResult | None = None
    if all_colors or requested_palette is not None:
        outfit_color_eval = evaluate_color_candidate(
            candidate_id=candidate_id,
            colors=all_colors,
            preferred_colors=preferred_colors,
            disliked_colors=disliked_colors,
            knowledge_result=knowledge_result,
            requested_palette=requested_palette,
            skin_evaluation=skin_evaluation,
            cleared_color_preferences=cleared_color_preferences,
            is_synthetic=eff_synthetic,
        )

    # 4. Cross-component relationships
    cross_rels, cross_rules = _evaluate_cross_component_relationships(
        components=components,
        top_fit=top_fit,
        bottom_silhouette=bottom_silhouette,
        top_concept=top_concept,
        bottom_concept=bottom_concept,
        outfit_color_eval=outfit_color_eval,
        knowledge_result=knowledge_result,
        is_synthetic=eff_synthetic,
    )

    # Aggregate cross-component compatibility without letting unrelated blocked rules erase supported findings
    rel_statuses = [r.dimension.status for r in cross_rels]
    if SUPPORTED_INCOMPATIBLE in rel_statuses:
        bad = next(r for r in cross_rels if r.dimension.status == SUPPORTED_INCOMPATIBLE)
        compat_dim = DimensionEvaluation(
            dimension="outfit_component_compatibility",
            status=SUPPORTED_INCOMPATIBLE,
            is_synthetic=eff_synthetic,
            rule_id=bad.rule_id,
            consumed_knowledge_fields=bad.dimension.consumed_knowledge_fields,
            reasons=bad.dimension.reasons,
        )
    elif SUPPORTED_COMPATIBLE in rel_statuses:
        good = next(r for r in cross_rels if r.dimension.status == SUPPORTED_COMPATIBLE)
        compat_dim = DimensionEvaluation(
            dimension="outfit_component_compatibility",
            status=SUPPORTED_COMPATIBLE,
            is_synthetic=eff_synthetic,
            rule_id=good.rule_id,
            consumed_knowledge_fields=good.dimension.consumed_knowledge_fields,
            reasons=good.dimension.reasons,
            evidence_notes=(
                ("unrelated_relationship_ineligible_preserved",)
                if INELIGIBLE_KNOWLEDGE in rel_statuses
                else ()
            ),
        )
    elif INELIGIBLE_KNOWLEDGE in rel_statuses:
        inel = next(r for r in cross_rels if r.dimension.status == INELIGIBLE_KNOWLEDGE)
        compat_dim = DimensionEvaluation(
            dimension="outfit_component_compatibility",
            status=INELIGIBLE_KNOWLEDGE,
            is_synthetic=eff_synthetic,
            rule_id=inel.rule_id,
            policy_blockers=inel.dimension.policy_blockers,
            reasons=inel.dimension.reasons,
        )
    else:
        compat_dim = DimensionEvaluation(
            dimension="outfit_component_compatibility",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
            evidence_notes=("component_compatibility_does_not_establish_outfit_compatibility",),
        )

    # 5. Outfit formula intelligence
    formula_dim, formula_classes, formula_rules = evaluate_outfit_formula_intelligence(
        requested_formula_id=requested_formula_id,
        components=components,
        knowledge_result=knowledge_result,
        is_synthetic=eff_synthetic,
    )

    # 6. Aesthetic intelligence
    comp_aesthetics = {
        c.slot: c.aesthetic for c in components if _norm(c.aesthetic) is not None
    }
    obs_chars = {
        "colors": tuple(all_colors),
        "silhouettes": tuple(
            dict.fromkeys(s for s in (_norm(c.silhouette) for c in components) if s)
        ),
        "fits": tuple(dict.fromkeys(f for f in (_norm(c.fit) for c in components) if f)),
        "materials": tuple(
            dict.fromkeys(
                m
                for c in components
                for m in (_norm(c.material), _norm(c.upper_material))
                if m
            )
        ),
        "patterns": tuple(dict.fromkeys(p for p in (_norm(c.pattern) for c in components) if p)),
        "formalities": tuple(
            dict.fromkeys(f for f in (_norm(c.formality) for c in components) if f)
        ),
    }
    aes_eval = evaluate_aesthetic_candidate(
        candidate_id=candidate_id,
        explicit_aesthetic=explicit_aesthetic,
        component_aesthetics=comp_aesthetics,
        component_count=len(components) or 1,
        observable_characteristics=obs_chars,
        preferred_aesthetics=preferred_aesthetics,
        disliked_aesthetics=disliked_aesthetics,
        style_type=style_type,
        cleared_aesthetic_preferences=cleared_aesthetic_preferences,
        learning_controls=learning_controls,
        knowledge_result=knowledge_result,
        is_synthetic=eff_synthetic,
    )

    # 7. Combined physical feasibility (preserve any POLICY_BLOCKED / SUPPORTED_CONSTRAINT / UNKNOWN)
    phys_candidates: list[DimensionEvaluation] = []
    d2_used: list[str] = []
    for ce in comp_evals:
        if ce.garment_evaluation is not None:
            phys_candidates.append(ce.garment_evaluation.body_and_physical_fit)
            d2_used.extend(ce.garment_evaluation.d2_connections_used)
        if ce.footwear_evaluation is not None:
            phys_candidates.append(ce.footwear_evaluation.footwear_physical_fit_and_comfort)
            d2_used.extend(ce.footwear_evaluation.d2_connections_used)
        if ce.accessory_evaluation is not None:
            phys_candidates.append(ce.accessory_evaluation.accessory_physical_feasibility)
            d2_used.extend(ce.accessory_evaluation.d2_connections_used)

    if any(p.status == POLICY_BLOCKED for p in phys_candidates):
        blk = next(p for p in phys_candidates if p.status == POLICY_BLOCKED)
        phys_dim = DimensionEvaluation(
            dimension="outfit_physical_feasibility",
            status=POLICY_BLOCKED,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=blk.consumed_personal_fields,
            policy_blockers=blk.policy_blockers,
            reasons=blk.reasons,
        )
    elif any(p.status in (SUPPORTED_CONSTRAINT, SUPPORTED_INCOMPATIBLE) for p in phys_candidates):
        inf = next(
            p for p in phys_candidates if p.status in (SUPPORTED_CONSTRAINT, SUPPORTED_INCOMPATIBLE)
        )
        phys_dim = DimensionEvaluation(
            dimension="outfit_physical_feasibility",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=inf.consumed_personal_fields,
            reasons=inf.reasons,
        )
    elif phys_candidates and all(p.status == SUPPORTED_FEASIBLE for p in phys_candidates):
        phys_dim = DimensionEvaluation(
            dimension="outfit_physical_feasibility",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=eff_synthetic,
            reasons=("all_evaluated_components_physically_feasible",),
        )
    else:
        phys_dim = DimensionEvaluation(
            dimension="outfit_physical_feasibility",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )

    # 8. Combined practical suitability & budget
    budget_summary = evaluate_outfit_budget(
        components=components,
        fallback_price=fallback_price,
        fallback_currency=fallback_currency,
        request_budget_cap=request_budget_cap,
        request_budget_currency=request_budget_currency,
    )
    prac_candidates: list[DimensionEvaluation] = []
    for ce in comp_evals:
        if ce.garment_evaluation is not None:
            prac_candidates.append(ce.garment_evaluation.material_and_practical_suitability)
        if ce.footwear_evaluation is not None:
            prac_candidates.append(ce.footwear_evaluation.footwear_practical_and_contextual_suitability)
        if ce.accessory_evaluation is not None:
            prac_candidates.append(ce.accessory_evaluation.accessory_practical_and_contextual_suitability)
        if ce.material_evaluation is not None:
            prac_candidates.append(ce.material_evaluation.material_practical_suitability)

    if any(p.status == POLICY_BLOCKED for p in prac_candidates):
        blk = next(p for p in prac_candidates if p.status == POLICY_BLOCKED)
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=POLICY_BLOCKED,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=blk.consumed_personal_fields,
            policy_blockers=blk.policy_blockers,
            reasons=blk.reasons,
        )
    elif any(p.status in (SUPPORTED_INCOMPATIBLE, SUPPORTED_CONSTRAINT) for p in prac_candidates):
        bad = next(
            p for p in prac_candidates if p.status in (SUPPORTED_INCOMPATIBLE, SUPPORTED_CONSTRAINT)
        )
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=bad.status,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=bad.consumed_personal_fields,
            reasons=bad.reasons,
        )
    elif budget_summary.within_budget is False:
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=("request.request_budget_cap",),
            reasons=("combined_outfit_budget_exceeded",),
        )
    elif budget_summary.mixed_currencies or budget_summary.currency_mismatch:
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=("request.request_budget_currency",),
            reasons=("currency_mismatch",),
        )
    elif budget_summary.missing_price_component_ids:
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            missing_candidate_fields=("component_price",),
            reasons=("missing_catalog_component_price",),
        )
    elif any(p.status == UNKNOWN for p in prac_candidates) and practical_restrictions:
        unk = next(p for p in prac_candidates if p.status == UNKNOWN)
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=unk.consumed_personal_fields,
            missing_candidate_fields=unk.missing_candidate_fields,
            reasons=unk.reasons,
        )
    elif comp_complete_dim.status != SUPPORTED_FEASIBLE and components:
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            missing_candidate_fields=comp_complete_dim.missing_candidate_fields,
            reasons=("required_component_missing_budget_cannot_mask",),
        )
    elif budget_summary.within_budget is True and not any(p.status == UNKNOWN for p in prac_candidates):
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=("request.request_budget_cap",),
            reasons=("combined_outfit_within_budget_and_practical_constraints",),
        )
    else:
        prac_dim = DimensionEvaluation(
            dimension="outfit_practical_suitability",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            reasons=("practical_suitability_unverified",),
        )

    # 9. Combined personal preference alignment
    component_pref_dims: list[DimensionEvaluation] = []
    for ce in comp_evals:
        if ce.garment_evaluation is not None:
            component_pref_dims.append(ce.garment_evaluation.personal_garment_preference_alignment)
        if ce.footwear_evaluation is not None:
            component_pref_dims.append(ce.footwear_evaluation.personal_footwear_preference_alignment)
        if ce.accessory_evaluation is not None:
            component_pref_dims.append(ce.accessory_evaluation.personal_accessory_preference_alignment)
        if ce.material_evaluation is not None:
            component_pref_dims.append(ce.material_evaluation.personal_material_preference_alignment)

    outfit_level_prefs: list[DimensionEvaluation] = [
        aes_eval.personal_aesthetic_preference_alignment,
        *([outfit_color_eval.personal_color_preference_alignment] if outfit_color_eval is not None else []),
    ]
    pref_candidates: list[DimensionEvaluation] = [
        *outfit_level_prefs,
        *component_pref_dims,
    ]

    has_pos = any(p.status == SUPPORTED_COMPATIBLE for p in pref_candidates)
    has_outfit_aes_pos = (
        aes_eval.personal_aesthetic_preference_alignment.status == SUPPORTED_COMPATIBLE
    )
    has_incompat = any(p.status == SUPPORTED_INCOMPATIBLE for p in pref_candidates)
    has_constraint = any(p.status == SUPPORTED_CONSTRAINT for p in pref_candidates)
    has_conflict = any(p.status == CONFLICTING_INFORMATION for p in pref_candidates)

    if has_incompat:
        bad_p = next(p for p in pref_candidates if p.status == SUPPORTED_INCOMPATIBLE)
        pref_dim = DimensionEvaluation(
            dimension="personal_outfit_preference_alignment",
            status=SUPPORTED_INCOMPATIBLE,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=bad_p.consumed_personal_fields,
            reasons=bad_p.reasons,
        )
    elif has_conflict or (has_pos and has_constraint):
        conf_p = (
            next(p for p in pref_candidates if p.status == CONFLICTING_INFORMATION)
            if has_conflict
            else next(p for p in pref_candidates if p.status == SUPPORTED_CONSTRAINT)
        )
        pref_dim = DimensionEvaluation(
            dimension="personal_outfit_preference_alignment",
            status=CONFLICTING_INFORMATION,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=conf_p.consumed_personal_fields,
            reasons=conf_p.reasons,
        )
    elif has_constraint:
        con_p = next(p for p in pref_candidates if p.status == SUPPORTED_CONSTRAINT)
        pref_dim = DimensionEvaluation(
            dimension="personal_outfit_preference_alignment",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=eff_synthetic,
            consumed_personal_fields=con_p.consumed_personal_fields,
            evidence_notes=("pol_19_dislike_not_hard_production_exclusion", *con_p.evidence_notes),
            reasons=con_p.reasons,
        )
    elif has_pos:
        # Never infer complete outfit preference alignment from a single preferred component
        # when outfit-level preferences did not match and other components remain UNKNOWN.
        has_unknown_component = (
            not has_outfit_aes_pos
            and len(component_pref_dims) > 1
            and any(p.status == UNKNOWN for p in component_pref_dims)
        )
        good_p = next(p for p in pref_candidates if p.status == SUPPORTED_COMPATIBLE)
        if has_unknown_component:
            pref_dim = DimensionEvaluation(
                dimension="personal_outfit_preference_alignment",
                status=INFORMATION_AVAILABLE,
                is_synthetic=eff_synthetic,
                consumed_personal_fields=good_p.consumed_personal_fields,
                evidence_notes=(
                    "partial_component_preference_alignment_does_not_establish_complete_outfit_alignment",
                ),
                reasons=("partial_component_preference_alignment_only",),
            )
        else:
            pref_dim = DimensionEvaluation(
                dimension="personal_outfit_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                is_synthetic=eff_synthetic,
                consumed_personal_fields=good_p.consumed_personal_fields,
                reasons=good_p.reasons,
            )
    else:
        pref_dim = DimensionEvaluation(
            dimension="personal_outfit_preference_alignment",
            status=UNKNOWN,
            is_synthetic=eff_synthetic,
            reasons=("outfit_preference_alignment_unknown",),
        )

    # 10. Knowledge eligibility
    items = knowledge_result.items if knowledge_result is not None else ()
    if eff_synthetic:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=NOT_EVALUATED,
            is_synthetic=True,
            reasons=("synthetic_outfit_evaluation",),
        )
    elif any(it.doc_id is not None and not it.eligibility.eligible for it in items):
        inel = next(it for it in items if it.doc_id is not None and not it.eligibility.eligible)
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=INELIGIBLE_KNOWLEDGE,
            consumed_knowledge_fields=(inel.doc_id,) if inel.doc_id else (),
            policy_blockers=(inel.eligibility.reason,),
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )
    elif any(it.eligibility.eligible for it in items):
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_FEASIBLE,
            consumed_knowledge_fields=tuple(it.doc_id for it in items if it.eligibility.eligible and it.doc_id),
            reasons=("internal_published_ffo_outfit_knowledge_eligible",),
        )
    else:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=UNKNOWN,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        )

    all_rules = tuple(
        dict.fromkeys(
            [
                *cross_rules,
                *formula_rules,
                *aes_eval.consumed_rules,
                *(outfit_color_eval.consumed_rules if outfit_color_eval is not None else ()),
                *(r for ce in comp_evals if ce.garment_evaluation for r in ce.garment_evaluation.consumed_rules),
                *(r for ce in comp_evals if ce.footwear_evaluation for r in ce.footwear_evaluation.consumed_rules),
                *(r for ce in comp_evals if ce.accessory_evaluation for r in ce.accessory_evaluation.consumed_rules),
                *(r for ce in comp_evals if ce.material_evaluation for r in ce.material_evaluation.consumed_rules),
            ]
        )
    )
    all_d2 = tuple(
        dict.fromkeys(
            [
                *d2_used,
                *(outfit_color_eval.d2_connections_used if outfit_color_eval is not None else ()),
            ]
        )
    )
    limitations = tuple(
        dict.fromkeys(
            [
                *aes_eval.limitations,
                *(("structured_formula_blocked_operational_preserved",) if formula_dim.status == INELIGIBLE_KNOWLEDGE else ()),
            ]
        )
    )

    return OutfitEvaluationResult(
        candidate_id=candidate_id,
        is_synthetic=eff_synthetic,
        operational_skeleton_slots=tuple(s.name for s in DEFAULT_OUTFIT_SLOTS),
        component_evaluations=tuple(comp_evals),
        cross_component_relationships=cross_rels,
        aesthetic_evaluation=aes_eval,
        color_evaluation=outfit_color_eval,
        budget_summary=budget_summary,
        formula_classifications=formula_classes,
        outfit_composition_completeness=comp_complete_dim,
        outfit_component_compatibility=compat_dim,
        outfit_formula_evaluation=formula_dim,
        outfit_aesthetic_compatibility=aes_eval.outfit_aesthetic_compatibility,
        outfit_physical_feasibility=phys_dim,
        outfit_practical_suitability=prac_dim,
        personal_outfit_preference_alignment=pref_dim,
        knowledge_eligibility=elig_dim,
        consumed_rules=all_rules,
        d2_connections_used=all_d2,
        limitations=limitations,
    )
