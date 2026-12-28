"""Shared Fashion Evaluation Foundation (Module 4 — D3.1).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D3.1):
- Reuses D1 `DecisionContext`, `ContextBuildResult`, `KnowledgeResolver`,
  `CombinedDecisionInput`, `ffo_bridge.map_product_attributes_to_ffo`, and
  D2 `DimensionEvaluation` / `VALID_DIMENSION_STATUSES` without altering
  existing production scoring, ranking, candidate eligibility, or public APIs.
- Supports all seven fashion categories:
  1. `color_palette` (Color and palette knowledge)
  2. `garment` (Garment construction, fit, and silhouette)
  3. `footwear` (Footwear)
  4. `accessory` (Accessories)
  5. `material` (Materials, textiles, and patterns)
  6. `outfit` (Outfit combinations)
  7. `aesthetic` (Aesthetic relationships)
- Preserves six separate, non-scored evaluation dimensions:
  - `aesthetic_compatibility`
  - `physical_feasibility`
  - `personal_preference_alignment`
  - `practical_suitability`
  - `evidence_and_uncertainty`
  - `knowledge_eligibility`
- Connects D2.5 (`SkinAppearanceResult`) and D2.6 (`BodyAppearanceResult`)
  wherever genuinely relevant, preserving owner/snapshot consistency and
  non-medical (`APP-08`) boundaries.
- Consumes actual eligible (`published` numeric-confidence) FFO knowledge
  for bounded internal evaluation while keeping `customer_eligible=False`
  when K9-K13 production gates are dormant, failing closed on `draft` /
  `reviewed` / `deprecated` knowledge, and isolating `test_only` receipts
  and `SyntheticFashionConstraintSpec` fixtures.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from types import MappingProxyType
from typing import Any, Literal

from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    CatalogProductRecord,
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import FavoriteTransition
from app.domain.services.accessory_evaluation import (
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
    GAP_MISSING_PERSONAL_INFO,
    GAP_UNRESOLVED_POLICY,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    DimensionEvaluation,
)
from app.domain.services.body_evaluation import BodyAppearanceResult
from app.domain.services.color_evaluation import (
    COLOR_RELATIONSHIPS_RULE_ID,
    PALETTE_VOCABULARY_RULE_ID,
    ColorEvaluationResult,
    evaluate_color_candidate,
    evaluate_color_preference_alignment,
    resolve_color_identities,
)
from app.domain.services.combined_appearance_evaluation import (
    CombinedAppearanceHarmonyResult,
)
from app.domain.services.goal_evaluation import GoalCandidateContext
from app.domain.services.personalization_evaluation import (
    PersonalizationEvaluationResult,
    build_personalization_candidate_from_fashion,
    evaluate_personalization,
)
from app.domain.services.context_builder import (
    ContextBuildResult,
    OwnerIsolationError,
    ResolutionTrace,
)
from app.domain.services.decision_context import (
    AttributeEvidenceSnapshot,
    DecisionContext,
    OwnerScope,
    _freeze_value,
)
from app.domain.services.face_evaluation import FacialEvaluationPilotResult
from app.domain.services.ffo_bridge import (
    ProductFfoBridgeResult,
    map_product_attributes_to_ffo,
)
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
    CombinedDecisionInput,
    KnowledgeResolutionResult,
    KnowledgeResolutionTraceEntry,
    ResolvedKnowledgeItem,
)
from app.domain.services.material_evaluation import (
    MaterialEvaluationResult,
    evaluate_material_candidate,
)
from app.domain.services.outfit_evaluation import (
    OutfitComponentInput,
    OutfitEvaluationResult,
    evaluate_outfit_candidate,
)
from app.domain.services.skin_evaluation import SkinAppearanceResult


# ---------------------------------------------------------------------------
# Supported Fashion Categories & Dimensions
# ---------------------------------------------------------------------------

SUPPORTED_FASHION_CATEGORIES: tuple[str, ...] = (
    "color_palette",
    "garment",
    "footwear",
    "accessory",
    "material",
    "outfit",
    "aesthetic",
)

CATEGORY_TO_KNOWLEDGE_DOMAIN: Mapping[str, str] = MappingProxyType(
    {
        "color_palette": "color",
        "garment": "garment",
        "footwear": "footwear",
        "accessory": "accessory",
        "material": "garment",
        "outfit": "outfit",
        "aesthetic": "aesthetic",
    }
)

FASHION_EVALUATION_DIMENSIONS: tuple[str, ...] = (
    "aesthetic_compatibility",
    "physical_feasibility",
    "personal_preference_alignment",
    "practical_suitability",
    "evidence_and_uncertainty",
    "knowledge_eligibility",
)

EVALUATION_CLASSIFICATIONS: tuple[str, ...] = (
    "real",
    "isolated_test_only",
    "synthetic",
)


# ---------------------------------------------------------------------------
# Personal Information & D2 Appearance Input Boundary
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FashionPersonalInputBoundary:
    """Read-only projection of resolved D1 personal context and optional D2 results."""

    owner: OwnerScope
    learning_controls: LearningControls
    # Preferences
    preferred_colors: tuple[str, ...]
    disliked_colors: tuple[str, ...]
    preferred_materials: tuple[str, ...]
    excluded_materials: tuple[str, ...]
    preferred_aesthetics: tuple[str, ...]
    disliked_aesthetics: tuple[str, ...]
    preferred_patterns: tuple[str, ...]
    disliked_patterns: tuple[str, ...]
    preferred_garment_categories: tuple[str, ...]
    excluded_garment_categories: tuple[str, ...]
    preferred_fits: tuple[str, ...]
    preferred_occasions: tuple[str, ...]
    style_type: str | None
    preferred_look_ids: frozenset[str]
    excluded_look_ids: frozenset[str]
    dislikes_note: str | None
    appearance_boundaries: str | None
    # Lifestyle & Wardrobe
    maintenance_preference: str | None
    practical_restrictions: str | None
    clothing_sizes: tuple[Mapping[str, Any], ...]
    wardrobe_item_ids: tuple[str, ...]
    wardrobe_item_count: int | None
    # Request
    occasion: str | None
    activity: str | None
    weather_condition: str | None
    weather_temperature_c: float | None
    request_budget_cap: float | None
    request_budget_currency: str | None
    dress_requirement_override: tuple[str, ...]
    # Goals
    appearance_goals: str | None
    # Evidence & conflicts
    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot]
    missing_personal_fields: tuple[str, ...]
    conflicting_personal_fields: tuple[str, ...]
    # Optional D2 appearance connections
    face_evaluation: FacialEvaluationPilotResult | None = None
    skin_evaluation: SkinAppearanceResult | None = None
    body_evaluation: BodyAppearanceResult | None = None
    combined_appearance: CombinedAppearanceHarmonyResult | None = None
    source_trace: ResolutionTrace | None = None
    cleared_color_preferences: bool = False
    cleared_material_preferences: bool = False
    cleared_aesthetic_preferences: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "clothing_sizes", _freeze_value(self.clothing_sizes))
        object.__setattr__(self, "attribute_evidence", _freeze_value(self.attribute_evidence))


def _norm_str(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def _norm_tuple(values: Sequence[str] | None) -> tuple[str, ...]:
    if not values:
        return ()
    seen: list[str] = []
    for raw in values:
        norm = _norm_str(raw)
        if norm and norm not in seen:
            seen.append(norm)
    return tuple(seen)


def _verify_d2_consistency(
    ctx: DecisionContext,
    trace: ResolutionTrace,
    *,
    face_evaluation: FacialEvaluationPilotResult | None = None,
    skin_evaluation: SkinAppearanceResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    combined_appearance: CombinedAppearanceHarmonyResult | None = None,
) -> tuple[
    FacialEvaluationPilotResult | None,
    SkinAppearanceResult | None,
    BodyAppearanceResult | None,
]:
    """Ensure attached D2 results belong to the same owner/guest and context."""
    expected_owner = (
        ctx.owner.is_authenticated,
        ctx.owner.owner_id,
        ctx.owner.session_id,
    )

    if combined_appearance is not None:
        c_ctx_res = combined_appearance.input_boundary.context_result
        c_owner = c_ctx_res.context.owner
        c_tuple = (
            bool(c_owner.is_authenticated),
            c_owner.owner_id,
            c_owner.session_id,
        )
        if c_tuple != expected_owner:
            raise OwnerIsolationError(
                "CombinedAppearanceHarmonyResult owner scope does not match DecisionContext."
            )
        if c_ctx_res.context.request != ctx.request:
            raise OwnerIsolationError(
                "CombinedAppearanceHarmonyResult request context does not match DecisionContext."
            )
        if face_evaluation is None:
            face_evaluation = combined_appearance.facial_result
        if skin_evaluation is None:
            skin_evaluation = combined_appearance.skin_result
        if body_evaluation is None:
            body_evaluation = combined_appearance.body_result

    if face_evaluation is not None:
        fb = face_evaluation.facial_input
        f_state = fb.fields.get("face_shape")
        f_shape = f_state.normalized_value if f_state is not None else None
        ctx_shape = _norm_str(ctx.appearance.face.face_shape)
        if f_shape is not None and ctx_shape is not None and f_shape != ctx_shape:
            raise OwnerIsolationError(
                "FacialEvaluationPilotResult does not match DecisionContext face profile."
            )

    if skin_evaluation is not None:
        skin_fields = skin_evaluation.skin_input.fields
        for fname in ("skin_tone", "skin_undertone"):
            fstate = skin_fields.get(fname)
            s_val = fstate.normalized_value if fstate is not None else None
            ctx_val = getattr(ctx.appearance.skin, fname, None)
            if s_val is not None and s_val != ctx_val:
                raise OwnerIsolationError(
                    "SkinAppearanceResult does not match DecisionContext skin profile."
                )

    if body_evaluation is not None:
        if body_evaluation.original_resolution_trace != trace:
            raise OwnerIsolationError(
                "BodyAppearanceResult resolution trace does not match ContextBuildResult."
            )
        body_fields = body_evaluation.body_input.fields
        for fname in ("body_shape", "chest_circumference_cm"):
            fstate = body_fields.get(fname)
            b_val = fstate.normalized_value if fstate is not None else None
            ctx_val = getattr(ctx.appearance.body, fname, None)
            if b_val is not None and b_val != ctx_val:
                raise OwnerIsolationError(
                    "BodyAppearanceResult does not match DecisionContext body profile."
                )

    return face_evaluation, skin_evaluation, body_evaluation


def build_fashion_personal_input(
    context_result: ContextBuildResult,
    *,
    face_evaluation: FacialEvaluationPilotResult | None = None,
    skin_evaluation: SkinAppearanceResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    combined_appearance: CombinedAppearanceHarmonyResult | None = None,
) -> FashionPersonalInputBoundary:
    """Project D1 ContextBuildResult and optional D2 evaluations into a read-only boundary."""
    ctx = context_result.context
    trace = context_result.trace

    resolved_face, resolved_skin, resolved_body = _verify_d2_consistency(
        ctx,
        trace,
        face_evaluation=face_evaluation,
        skin_evaluation=skin_evaluation,
        body_evaluation=body_evaluation,
        combined_appearance=combined_appearance,
    )

    prefs = ctx.preferences
    explicit = prefs.explicit_style_preferences
    lifestyle = ctx.lifestyle
    req = ctx.request

    style_type = _norm_str(prefs.style_type) or _norm_str(ctx.appearance.style_type)
    conflicts: list[str] = []
    if (
        prefs.style_type
        and ctx.appearance.style_type
        and _norm_str(prefs.style_type) != _norm_str(ctx.appearance.style_type)
    ):
        conflicts.append("style_type_preference_vs_appearance")

    for field_name, ev in ctx.evidence.attribute_evidence.items():
        if ev.has_conflict and field_name not in conflicts:
            conflicts.append(field_name)

    missing: list[str] = []
    if not explicit.preferred_colors and not explicit.disliked_colors:
        missing.append("preferences.explicit_style_preferences.colors")
    if not explicit.preferred_materials and not explicit.excluded_materials:
        missing.append("preferences.explicit_style_preferences.materials")
    if not explicit.preferred_aesthetics and not explicit.disliked_aesthetics:
        missing.append("preferences.explicit_style_preferences.aesthetics")
    if not prefs.preferred_fits:
        missing.append("preferences.preferred_fits")
    if not req.occasion and not prefs.preferred_occasions:
        missing.append("request.occasion_or_preferred_occasions")
    if not lifestyle.clothing_sizes and resolved_body is None:
        missing.append("lifestyle.clothing_sizes_and_body_evaluation")

    weather_cond = _norm_str(req.weather.condition_text or req.weather.condition_code) if req.weather else None
    weather_temp = req.weather.temperature_c if req.weather else None

    return FashionPersonalInputBoundary(
        owner=ctx.owner,
        learning_controls=ctx.history_learning.learning_controls,
        preferred_colors=_norm_tuple(explicit.preferred_colors),
        disliked_colors=_norm_tuple(explicit.disliked_colors),
        preferred_materials=_norm_tuple(explicit.preferred_materials),
        excluded_materials=_norm_tuple(explicit.excluded_materials),
        preferred_aesthetics=_norm_tuple(explicit.preferred_aesthetics),
        disliked_aesthetics=_norm_tuple(explicit.disliked_aesthetics),
        preferred_patterns=_norm_tuple(prefs.preferred_patterns),
        disliked_patterns=_norm_tuple(prefs.disliked_patterns),
        preferred_garment_categories=_norm_tuple(prefs.preferred_garment_categories),
        excluded_garment_categories=_norm_tuple(prefs.excluded_garment_categories),
        preferred_fits=_norm_tuple(prefs.preferred_fits),
        preferred_occasions=_norm_tuple(prefs.preferred_occasions),
        style_type=style_type,
        preferred_look_ids=prefs.preferred_look_ids,
        excluded_look_ids=prefs.excluded_look_ids,
        dislikes_note=prefs.dislikes_note,
        appearance_boundaries=prefs.appearance_boundaries,
        maintenance_preference=_norm_str(lifestyle.maintenance_preference),
        practical_restrictions=_norm_str(lifestyle.practical_restrictions),
        clothing_sizes=tuple(lifestyle.clothing_sizes or ()),
        wardrobe_item_ids=tuple(lifestyle.wardrobe_item_ids or ()),
        wardrobe_item_count=lifestyle.wardrobe_item_count,
        occasion=_norm_str(req.occasion),
        activity=_norm_str(req.activity),
        weather_condition=weather_cond,
        weather_temperature_c=weather_temp,
        request_budget_cap=req.request_budget_cap,
        request_budget_currency=_norm_str(req.request_budget_currency),
        dress_requirement_override=_norm_tuple(req.dress_requirement_override),
        appearance_goals=ctx.goals.appearance_goals,
        attribute_evidence=ctx.evidence.attribute_evidence,
        missing_personal_fields=tuple(missing),
        conflicting_personal_fields=tuple(conflicts),
        face_evaluation=resolved_face,
        skin_evaluation=resolved_skin,
        body_evaluation=resolved_body,
        combined_appearance=combined_appearance,
        source_trace=trace,
        cleared_color_preferences=(
            explicit.preferred_colors == () and explicit.disliked_colors == ()
        ),
        cleared_material_preferences=(
            explicit.preferred_materials == () and explicit.excluded_materials == ()
        ),
        cleared_aesthetic_preferences=(
            explicit.preferred_aesthetics == () and explicit.disliked_aesthetics == ()
        ),
    )


# ---------------------------------------------------------------------------
# Candidate Identity & Synthetic Fixture Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FashionCandidateInput:
    """Explicit candidate identity and structured attributes for fashion evaluation."""

    candidate_id: str
    fashion_category: str
    source_kind: Literal[
        "ffo_concept",
        "catalog_product",
        "wardrobe_item",
        "outfit_combination",
        "synthetic_fixture",
    ] = "ffo_concept"
    canonical_id: str | None = None
    operational_id: str | None = None
    category: str | None = None
    subcategory: str | None = None
    color: str | None = None
    material: str | None = None
    fit: str | None = None
    silhouette: str | None = None
    pattern: str | None = None
    aesthetic: str | None = None
    formality: str | None = None
    occasion: str | None = None
    season: str | None = None
    size_label: str | None = None
    price: float | None = None
    currency: str | None = None
    # Extended garment construction attributes (D3.3)
    garment_family: str | None = None
    construction: tuple[str, ...] = ()
    cut: str | None = None
    length: str | None = None
    volume: str | None = None
    neckline: str | None = None
    collar: str | None = None
    sleeve: str | None = None
    layering: str | None = None
    garment_measurements_cm: Mapping[str, float] = field(default_factory=dict)
    ease_allowance_cm: Mapping[str, float] = field(default_factory=dict)
    # Extended footwear construction & sizing attributes (D3.4)
    footwear_family: str | None = None
    upper_material: str | None = None
    sole_construction: str | None = None
    closure: str | None = None
    toe_shape: str | None = None
    heel_construction: str | None = None
    ankle_coverage: str | None = None
    comfort: str | None = None
    activity: str | None = None
    brand: str | None = None
    footwear_dimensions: Mapping[str, Any] = field(default_factory=dict)
    practical_features: Mapping[str, bool] = field(default_factory=dict)
    # Extended accessory & eyewear attributes (D3.5)
    accessory_family: str | None = None
    shape: str | None = None
    finish: str | None = None
    metal: str | None = None
    scale: str | None = None
    use_case: str | None = None
    accessory_dimensions: Mapping[str, Any] = field(default_factory=dict)
    bag_capacity_liters: float | None = None
    adjustable: bool | None = None
    frame_shape: str | None = None
    frame_construction: str | None = None
    optical_prescription_requested: bool = False
    functional_characteristics: Mapping[str, Any] = field(default_factory=dict)
    footwear_concept: str | None = None
    companion_accessory_ids: tuple[str, ...] = ()
    # Outfit combination attributes (e.g. top_fit / bottom_silhouette / multi-color)
    top_fit: str | None = None
    bottom_silhouette: str | None = None
    top_concept: str | None = None
    bottom_concept: str | None = None
    component_ids: tuple[str, ...] = ()
    outfit_components: tuple[OutfitComponentInput, ...] = ()
    requested_formula_id: str | None = None
    colors: tuple[str, ...] = ()
    requested_palette: str | None = None
    # Extended material attributes (D3.6)
    composition_percentages: Mapping[str, float | int] | str | None = None
    texture: str | None = None
    inferred_materials: tuple[str, ...] = ()
    # Knowledge binding keys
    knowledge_concept_queries: tuple[str, ...] = ()
    knowledge_rule_ids: tuple[str, ...] = ()
    ffo_bridge_result: ProductFfoBridgeResult | None = None
    is_synthetic: bool = False

    def __post_init__(self) -> None:
        if not self.candidate_id or not self.candidate_id.strip():
            raise ValueError("candidate_id must be a non-empty string")
        if self.fashion_category not in SUPPORTED_FASHION_CATEGORIES:
            raise ValueError(
                f"Unsupported fashion_category: {self.fashion_category!r}. "
                f"Expected one of {SUPPORTED_FASHION_CATEGORIES}"
            )
        object.__setattr__(self, "garment_measurements_cm", _freeze_value(self.garment_measurements_cm))
        object.__setattr__(self, "ease_allowance_cm", _freeze_value(self.ease_allowance_cm))
        object.__setattr__(self, "footwear_dimensions", _freeze_value(self.footwear_dimensions))
        object.__setattr__(self, "practical_features", _freeze_value(self.practical_features))
        object.__setattr__(self, "accessory_dimensions", _freeze_value(self.accessory_dimensions))
        object.__setattr__(self, "functional_characteristics", _freeze_value(self.functional_characteristics))


def build_fashion_candidate_from_product(
    product: CatalogProductRecord,
    *,
    fashion_category: str,
    knowledge_concept_queries: Sequence[str] = (),
    knowledge_rule_ids: Sequence[str] = (),
    is_synthetic: bool = False,
) -> FashionCandidateInput:
    """Bridge an operational CatalogProductRecord into FashionCandidateInput via ffo_bridge."""
    bridge = map_product_attributes_to_ffo(product)
    queries = list(knowledge_concept_queries)
    for cid in sorted(bridge.exact_canonical_ids):
        if cid not in queries:
            queries.append(cid)
    attrs = product.attributes or {}
    style_tags = attrs.get("style_tags") or ()
    occasions = attrs.get("occasions") or ()
    seasons = attrs.get("seasons") or ()
    effective_synthetic = bool(is_synthetic or product.is_synthetic)
    raw_construction = attrs.get("construction")
    construction_tuple = (
        _norm_tuple(raw_construction)
        if isinstance(raw_construction, (list, tuple, set))
        else ((_norm_str(raw_construction),) if _norm_str(raw_construction) else ())
    )
    return FashionCandidateInput(
        candidate_id=f"product:{product.id}",
        fashion_category=fashion_category,
        source_kind="synthetic_fixture" if effective_synthetic else "catalog_product",
        canonical_id=None,
        operational_id=str(product.id),
        category=_norm_str(product.category),
        subcategory=_norm_str(product.subcategory),
        color=_norm_str(attrs.get("color")),
        material=_norm_str(attrs.get("material")),
        fit=_norm_str(attrs.get("fit")),
        silhouette=_norm_str(attrs.get("silhouette")),
        pattern=_norm_str(attrs.get("pattern")),
        aesthetic=_norm_str(style_tags[0]) if style_tags else None,
        formality=_norm_str(attrs.get("formality")),
        occasion=_norm_str(occasions[0]) if occasions else None,
        season=_norm_str(seasons[0]) if seasons else None,
        price=product.price,
        currency=_norm_str(product.currency),
        garment_family=_norm_str(attrs.get("garment_family") or attrs.get("family")),
        construction=construction_tuple,
        cut=_norm_str(attrs.get("cut")),
        length=_norm_str(attrs.get("length")),
        volume=_norm_str(attrs.get("volume")),
        neckline=_norm_str(attrs.get("neckline")),
        collar=_norm_str(attrs.get("collar")),
        sleeve=_norm_str(attrs.get("sleeve")),
        layering=_norm_str(attrs.get("layering")),
        garment_measurements_cm=attrs.get("garment_measurements_cm") or {},
        ease_allowance_cm=attrs.get("ease_allowance_cm") or {},
        footwear_family=_norm_str(attrs.get("footwear_family") or attrs.get("family")),
        upper_material=_norm_str(attrs.get("upper_material")),
        sole_construction=_norm_str(attrs.get("sole_construction") or attrs.get("sole_type")),
        closure=_norm_str(attrs.get("closure")),
        toe_shape=_norm_str(attrs.get("toe_shape")),
        heel_construction=_norm_str(attrs.get("heel_construction") or attrs.get("heel_type") or attrs.get("heel_height")),
        ankle_coverage=_norm_str(attrs.get("ankle_coverage") or attrs.get("shaft_height")),
        comfort=_norm_str(attrs.get("comfort")),
        activity=_norm_str(attrs.get("activity")),
        brand=_norm_str(attrs.get("brand") or getattr(product, "brand", None)),
        size_label=_norm_str(attrs.get("size_label") or attrs.get("size")),
        footwear_dimensions=attrs.get("footwear_dimensions") or {},
        practical_features=attrs.get("practical_features") or {},
        accessory_family=_norm_str(attrs.get("accessory_family") or attrs.get("family")),
        shape=_norm_str(attrs.get("shape")),
        finish=_norm_str(attrs.get("finish")),
        metal=_norm_str(attrs.get("metal")),
        scale=_norm_str(attrs.get("scale")),
        use_case=_norm_str(attrs.get("use_case")),
        accessory_dimensions=attrs.get("accessory_dimensions") or {},
        bag_capacity_liters=attrs.get("bag_capacity_liters"),
        adjustable=attrs.get("adjustable"),
        frame_shape=_norm_str(attrs.get("frame_shape")),
        frame_construction=_norm_str(attrs.get("frame_construction")),
        optical_prescription_requested=bool(attrs.get("optical_prescription_requested", False)),
        functional_characteristics=attrs.get("functional_characteristics") or {},
        composition_percentages=attrs.get("composition_percentages") or attrs.get("composition"),
        texture=_norm_str(attrs.get("texture")),
        knowledge_concept_queries=tuple(queries),
        knowledge_rule_ids=tuple(knowledge_rule_ids),
        ffo_bridge_result=bridge,
        is_synthetic=effective_synthetic,
    )


def build_fashion_candidate_from_wardrobe_item(
    item: WardrobeItemRecord,
    *,
    owner: OwnerScope,
    fashion_category: str,
    knowledge_concept_queries: Sequence[str] = (),
) -> FashionCandidateInput:
    """Bridge an owner-scoped WardrobeItemRecord into FashionCandidateInput."""
    if not owner.is_authenticated or not owner.owner_id or str(item.user_id) != owner.owner_id:
        raise OwnerIsolationError(
            "WardrobeItemRecord user_id does not match authenticated OwnerScope."
        )
    return FashionCandidateInput(
        candidate_id=f"wardrobe:{item.id}",
        fashion_category=fashion_category,
        source_kind="wardrobe_item",
        operational_id=str(item.id),
        category=_norm_str(item.category),
        color=_norm_str(item.color),
        material=_norm_str(item.material),
        fit=_norm_str(item.fit),
        knowledge_concept_queries=tuple(knowledge_concept_queries),
        is_synthetic=False,
    )


@dataclass(frozen=True)
class SyntheticFashionConstraintSpec:
    """Explicitly isolated synthetic constraint fixture for mechanism verification.

    Never represents real fashion advice or authoritative FFO rules.
    """

    fixture_id: str
    candidate_id: str
    fashion_category: str
    min_chest_cm: float | None = None
    max_chest_cm: float | None = None
    min_waist_cm: float | None = None
    max_waist_cm: float | None = None
    required_size_label: str | None = None
    compatible_aesthetics: tuple[str, ...] = ()
    incompatible_aesthetics: tuple[str, ...] = ()
    required_occasion: str | None = None
    description: str = ""
    is_synthetic_fixture: Literal[True] = True


# ---------------------------------------------------------------------------
# Evaluation Result & Trace Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FashionEvaluationTrace:
    """Structured trace of personal inputs, knowledge eligibility, and effects."""

    candidate_id: str
    fashion_category: str
    classification: str
    knowledge_domain: str
    owner_scope: Mapping[str, Any]
    resolved_personal_fields: Mapping[str, Any]
    candidate_identity: Mapping[str, Any]
    knowledge_identity_resolution: tuple[Mapping[str, Any], ...]
    knowledge_eligibility: tuple[Mapping[str, Any], ...]
    rules_or_concepts_consumed: tuple[str, ...]
    d2_connections_used: tuple[str, ...]
    evaluated_dimensions: tuple[str, ...]
    selected_outcomes: Mapping[str, str]
    unknown_or_missing_inputs: tuple[str, ...]
    policy_or_knowledge_blockers: tuple[str, ...]
    is_synthetic: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "owner_scope", _freeze_value(self.owner_scope))
        object.__setattr__(
            self, "resolved_personal_fields", _freeze_value(self.resolved_personal_fields)
        )
        object.__setattr__(self, "candidate_identity", _freeze_value(self.candidate_identity))
        object.__setattr__(
            self,
            "knowledge_identity_resolution",
            _freeze_value(self.knowledge_identity_resolution),
        )
        object.__setattr__(
            self, "knowledge_eligibility", _freeze_value(self.knowledge_eligibility)
        )
        object.__setattr__(self, "selected_outcomes", _freeze_value(self.selected_outcomes))


@dataclass(frozen=True)
class FashionCandidateEvaluation:
    """Non-scored, dimension-separated evaluation for one fashion candidate."""

    candidate_id: str
    fashion_category: str
    classification: str
    is_synthetic: bool
    internal_eligible: bool
    customer_eligible: bool
    aesthetic_compatibility: DimensionEvaluation
    physical_feasibility: DimensionEvaluation
    personal_preference_alignment: DimensionEvaluation
    practical_suitability: DimensionEvaluation
    evidence_and_uncertainty: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    trace: FashionEvaluationTrace
    color_evaluation: ColorEvaluationResult | None = None
    garment_evaluation: GarmentEvaluationResult | None = None
    footwear_evaluation: FootwearEvaluationResult | None = None
    accessory_evaluation: AccessoryEvaluationResult | None = None
    material_evaluation: MaterialEvaluationResult | None = None
    outfit_evaluation: OutfitEvaluationResult | None = None
    aesthetic_evaluation: AestheticEvaluationResult | None = None
    personalization_evaluation: PersonalizationEvaluationResult | None = None

    request_occasion_suitability: DimensionEvaluation | None = None

    def as_dimension_map(self) -> Mapping[str, DimensionEvaluation]:
        return MappingProxyType(
            {
                "aesthetic_compatibility": self.aesthetic_compatibility,
                "physical_feasibility": self.physical_feasibility,
                "personal_preference_alignment": self.personal_preference_alignment,
                "practical_suitability": self.practical_suitability,
                "evidence_and_uncertainty": self.evidence_and_uncertainty,
                "knowledge_eligibility": self.knowledge_eligibility,
            }
        )


@dataclass(frozen=True)
class FashionCandidateComparison:
    """Non-scored M3.07 side-by-side comparison of two evaluated candidates.

    Reports shared/differing dimension outcomes, eligibility, and limitations
    without emitting a score, ranking, or winner (selection remains M4).
    """

    first_id: str
    second_id: str
    status: str
    first_customer_eligible: bool | None
    second_customer_eligible: bool | None
    shared_dimensions: Mapping[str, str]
    differing_dimensions: Mapping[str, tuple[str, str]]
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class FashionEvaluationResult:
    """Shared D3.1 fashion evaluation output without numerical suitability scores."""

    decision_task: str
    personal_input: FashionPersonalInputBoundary
    evaluations: tuple[FashionCandidateEvaluation, ...]
    knowledge_trace_entries: tuple[KnowledgeResolutionTraceEntry, ...]
    unresolved_policies: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def compare(self, first_id: str, second_id: str) -> FashionCandidateComparison:
        by_id = {ev.candidate_id: ev for ev in self.evaluations}
        first, second = by_id.get(first_id), by_id.get(second_id)
        if first is None or second is None:
            missing = tuple(
                f"Candidate '{cid}' is absent from this evaluation result."
                for cid, ev in ((first_id, first), (second_id, second))
                if ev is None
            )
            return FashionCandidateComparison(
                first_id=first_id,
                second_id=second_id,
                status="candidate_missing",
                first_customer_eligible=first.customer_eligible if first is not None else None,
                second_customer_eligible=second.customer_eligible if second is not None else None,
                shared_dimensions=MappingProxyType({}),
                differing_dimensions=MappingProxyType({}),
                limitations=missing,
            )
        dims_a, dims_b = first.as_dimension_map(), second.as_dimension_map()
        shared: dict[str, str] = {}
        differing: dict[str, tuple[str, str]] = {}
        for name in dims_a:
            status_a = dims_a[name].status
            status_b = dims_b[name].status
            if status_a == status_b:
                shared[name] = status_a
            else:
                differing[name] = (status_a, status_b)
        combined_limits = tuple(
            dict.fromkeys(
                (
                    *self.limitations,
                    *first.evidence_and_uncertainty.reasons,
                    *second.evidence_and_uncertainty.reasons,
                )
            )
        )
        return FashionCandidateComparison(
            first_id=first_id,
            second_id=second_id,
            status="compared" if differing else "identical_dimension_statuses",
            first_customer_eligible=first.customer_eligible,
            second_customer_eligible=second.customer_eligible,
            shared_dimensions=MappingProxyType(shared),
            differing_dimensions=MappingProxyType(differing),
            limitations=combined_limits,
        )


# ---------------------------------------------------------------------------
# Knowledge Binding & Eligibility Helpers
# ---------------------------------------------------------------------------


def _match_resolved_items(
    candidate: FashionCandidateInput,
    knowledge_result: KnowledgeResolutionResult | None,
) -> tuple[ResolvedKnowledgeItem, ...]:
    if knowledge_result is None:
        return ()
    wanted_concepts: set[str] = set()
    for val in (
        candidate.canonical_id,
        candidate.color,
        *candidate.colors,
        candidate.material,
        candidate.fit,
        candidate.silhouette,
        candidate.pattern,
        candidate.aesthetic,
        candidate.subcategory,
        candidate.top_concept,
        candidate.bottom_concept,
        *candidate.knowledge_concept_queries,
    ):
        norm = _norm_str(val)
        if norm:
            wanted_concepts.add(norm)
    wanted_rules = {r.strip() for r in candidate.knowledge_rule_ids if r and r.strip()}
    if candidate.requested_palette:
        wanted_rules.add(PALETTE_VOCABULARY_RULE_ID)
    if len(candidate.colors) >= 2:
        wanted_rules.add(COLOR_RELATIONSHIPS_RULE_ID)
    if candidate.fashion_category == "outfit" and (candidate.top_concept or candidate.bottom_concept):
        wanted_rules.add(RULE_FITTED_WIDE_BALANCED_ID)

    matched: list[ResolvedKnowledgeItem] = []
    for item in knowledge_result.items:
        req_norm = _norm_str(item.requested_concept)
        canon_norm = _norm_str(item.identity.canonical_id)
        doc_id = item.doc_id or ""
        if (
            (req_norm and req_norm in wanted_concepts)
            or (canon_norm and canon_norm in wanted_concepts)
            or (doc_id and doc_id in wanted_rules)
        ):
            matched.append(item)
    return tuple(matched)


def _classify_knowledge(
    matched_items: Sequence[ResolvedKnowledgeItem],
    *,
    is_synthetic: bool,
    synthetic_spec: SyntheticFashionConstraintSpec | None,
) -> tuple[str, bool, bool, DimensionEvaluation]:
    """Classify real vs isolated_test_only vs synthetic and build knowledge_eligibility dim."""
    if is_synthetic or synthetic_spec is not None:
        return (
            "synthetic",
            False,
            False,
            DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=SUPPORTED_CONSTRAINT,
                is_synthetic=True,
                rule_id=synthetic_spec.fixture_id if synthetic_spec else None,
                reasons=("isolated_synthetic_fashion_fixture_not_real_ffo",),
                evidence_notes=("synthetic_fixture_excluded_from_customer_eligibility",),
            ),
        )

    if not matched_items or all(
        item.identity.resolution_kind == "unknown"
        for item in matched_items
    ):
        return (
            "real",
            False,
            False,
            DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=UNKNOWN,
                missing_candidate_fields=("knowledge_items",),
                reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
            ),
        )

    has_test_only = any(
        "test_only_isolated_trust" in item.eligibility.restrictions
        for item in matched_items
    )
    has_ineligible = any(not item.eligibility.eligible for item in matched_items)
    all_customer_eligible = all(item.eligibility.customer_eligible for item in matched_items)
    all_internal_eligible = all(
        item.eligibility.eligible and item.eligibility.internal_inspection_allowed
        for item in matched_items
    )
    doc_refs = tuple(item.doc_id for item in matched_items if item.doc_id)
    reasons = tuple(
        sorted({item.eligibility.reason for item in matched_items if item.eligibility.reason})
    )

    if has_test_only:
        return (
            "isolated_test_only",
            all_internal_eligible,
            False,
            DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=POLICY_BLOCKED,
                consumed_knowledge_fields=doc_refs,
                policy_blockers=("test_only_receipt_isolated_from_customer",),
                reasons=reasons,
            ),
        )

    if has_ineligible:
        return (
            "real",
            False,
            False,
            DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=INELIGIBLE_KNOWLEDGE,
                consumed_knowledge_fields=doc_refs,
                policy_blockers=reasons,
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
            ),
        )

    if all_customer_eligible:
        return (
            "real",
            True,
            True,
            DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=SUPPORTED_FEASIBLE,
                consumed_knowledge_fields=doc_refs,
                reasons=reasons,
            ),
        )

    # Published numeric FFO records under dormant K9-K13 gates:
    # eligible=True, rankable=True, internal_inspection_allowed=True, customer_eligible=False
    return (
        "real",
        all_internal_eligible,
        False,
        DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_CONSTRAINT,
            consumed_knowledge_fields=doc_refs,
            policy_blockers=("dormant_production_guidance_gate",),
            reasons=reasons,
            evidence_notes=("internal_eligible_published_ffo_customer_gate_dormant",),
        ),
    )


# ---------------------------------------------------------------------------
# Six Separate Dimension Evaluators
# ---------------------------------------------------------------------------


def _evaluate_aesthetic_compatibility(
    personal: FashionPersonalInputBoundary,
    candidate: FashionCandidateInput,
    matched_items: Sequence[ResolvedKnowledgeItem],
    *,
    classification: str,
    synthetic_spec: SyntheticFashionConstraintSpec | None,
    color_eval: ColorEvaluationResult | None = None,
) -> tuple[DimensionEvaluation, tuple[str, ...], tuple[str, ...]]:
    """Evaluate aesthetic compatibility using eligible FFO rules or isolated synthetic spec."""
    d2_used: list[str] = []
    consumed_rules: list[str] = []

    if synthetic_spec is not None:
        if candidate.aesthetic and synthetic_spec.incompatible_aesthetics:
            if candidate.aesthetic in synthetic_spec.incompatible_aesthetics:
                return (
                    DimensionEvaluation(
                        dimension="aesthetic_compatibility",
                        status=SUPPORTED_INCOMPATIBLE,
                        is_synthetic=True,
                        rule_id=synthetic_spec.fixture_id,
                        consumed_personal_fields=("candidate.aesthetic",),
                        reasons=("synthetic_incompatible_aesthetic",),
                    ),
                    (synthetic_spec.fixture_id,),
                    (),
                )
        if candidate.aesthetic and synthetic_spec.compatible_aesthetics:
            if candidate.aesthetic in synthetic_spec.compatible_aesthetics:
                return (
                    DimensionEvaluation(
                        dimension="aesthetic_compatibility",
                        status=SUPPORTED_COMPATIBLE,
                        is_synthetic=True,
                        rule_id=synthetic_spec.fixture_id,
                        consumed_personal_fields=("candidate.aesthetic",),
                        reasons=("synthetic_compatible_aesthetic",),
                    ),
                    (synthetic_spec.fixture_id,),
                    (),
                )
        return (
            DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=UNKNOWN,
                is_synthetic=True,
                rule_id=synthetic_spec.fixture_id,
                missing_candidate_fields=("aesthetic",),
                reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
            ),
            (),
            (),
        )

    # Reject ineligible rule items fail-closed
    for item in matched_items:
        if item.doc_type == "rule" and not item.eligibility.eligible:
            return (
                DimensionEvaluation(
                    dimension="aesthetic_compatibility",
                    status=INELIGIBLE_KNOWLEDGE,
                    consumed_knowledge_fields=(item.doc_id,) if item.doc_id else (),
                    policy_blockers=(item.eligibility.reason,),
                    reasons=(GAP_INELIGIBLE_EVIDENCE,),
                ),
                (),
                (),
            )

    # Real bounded consumption: `rule-fitted-wide-balanced` (published, eligible=True)
    if candidate.fashion_category == "outfit":
        for item in matched_items:
            if (
                item.doc_id == "rule-fitted-wide-balanced"
                and item.eligibility.eligible
                and item.eligibility.internal_inspection_allowed
            ):
                when = item.attributes.get("when") or {}
                effect = item.attributes.get("effect")
                req_top = _norm_str(when.get("top"))
                req_bottom = _norm_str(when.get("bottom"))
                cand_top = _norm_str(candidate.top_fit)
                cand_bottom = _norm_str(candidate.bottom_silhouette)
                if not cand_top or not cand_bottom:
                    missing = []
                    if not cand_top:
                        missing.append("top_fit")
                    if not cand_bottom:
                        missing.append("bottom_silhouette")
                    return (
                        DimensionEvaluation(
                            dimension="aesthetic_compatibility",
                            status=UNKNOWN,
                            rule_id=item.doc_id,
                            missing_candidate_fields=tuple(missing),
                            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
                        ),
                        (),
                        (),
                    )
                if cand_top == req_top and cand_bottom == req_bottom:
                    consumed_rules.append(item.doc_id)
                    return (
                        DimensionEvaluation(
                            dimension="aesthetic_compatibility",
                            status=SUPPORTED_COMPATIBLE,
                            rule_id=item.doc_id,
                            consumed_knowledge_fields=(
                                f"{item.doc_id}.when",
                                f"{item.doc_id}.effect",
                            ),
                            reasons=(f"ffo_rule_matched:{effect or 'balanced_volume'}",),
                            evidence_notes=(
                                "internal_published_ffo_consumption_customer_gate_dormant",
                            )
                            if not item.eligibility.customer_eligible
                            else (),
                        ),
                        tuple(consumed_rules),
                        (),
                    )
                return (
                    DimensionEvaluation(
                        dimension="aesthetic_compatibility",
                        status=UNKNOWN,
                        rule_id=item.doc_id,
                        consumed_knowledge_fields=(f"{item.doc_id}.when",),
                        reasons=("outfit_rule_precondition_not_met",),
                    ),
                    (),
                    (),
                )

    # Connect D2.5 skin-color boundary & D3.2 color/palette evaluation for color_palette
    if candidate.fashion_category == "color_palette" and color_eval is not None:
        if personal.skin_evaluation is not None:
            d2_used.extend(color_eval.d2_connections_used)
            skin_dim = color_eval.skin_color_relationship
            return (
                DimensionEvaluation(
                    dimension="aesthetic_compatibility",
                    status=skin_dim.status,
                    consumed_personal_fields=skin_dim.consumed_personal_fields,
                    policy_blockers=skin_dim.policy_blockers,
                    reasons=skin_dim.reasons,
                    evidence_notes=skin_dim.evidence_notes,
                ),
                tuple(color_eval.consumed_rules),
                tuple(d2_used),
            )
        if candidate.requested_palette:
            pal_dim = color_eval.palette_membership
            return (
                DimensionEvaluation(
                    dimension="aesthetic_compatibility",
                    status=pal_dim.status,
                    rule_id=pal_dim.rule_id,
                    consumed_knowledge_fields=pal_dim.consumed_knowledge_fields,
                    policy_blockers=pal_dim.policy_blockers,
                    reasons=pal_dim.reasons,
                    evidence_notes=pal_dim.evidence_notes,
                ),
                tuple(color_eval.consumed_rules),
                (),
            )
        if len(color_eval.color_identities) >= 2:
            outfit_dim = color_eval.outfit_color_compatibility
            return (
                DimensionEvaluation(
                    dimension="aesthetic_compatibility",
                    status=outfit_dim.status,
                    rule_id=outfit_dim.rule_id,
                    consumed_knowledge_fields=outfit_dim.consumed_knowledge_fields,
                    policy_blockers=outfit_dim.policy_blockers,
                    reasons=outfit_dim.reasons,
                    evidence_notes=outfit_dim.evidence_notes,
                ),
                tuple(color_eval.consumed_rules),
                (),
            )

    # Connect D3.2 multi-color compatibility for outfit candidates when no outfit rule matched
    if (
        candidate.fashion_category == "outfit"
        and color_eval is not None
        and (len(color_eval.color_identities) >= 2 or candidate.requested_palette)
    ):
        target_dim = (
            color_eval.palette_membership
            if candidate.requested_palette
            else color_eval.outfit_color_compatibility
        )
        return (
            DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=target_dim.status,
                rule_id=target_dim.rule_id,
                consumed_knowledge_fields=target_dim.consumed_knowledge_fields,
                policy_blockers=target_dim.policy_blockers,
                reasons=target_dim.reasons,
                evidence_notes=target_dim.evidence_notes,
            ),
            tuple(color_eval.consumed_rules),
            (),
        )

    # Connect D2.6 body-silhouette boundary for garment
    if candidate.fashion_category == "garment" and personal.body_evaluation is not None:
        d2_used.append("d2_6_body_evaluation.silhouette_relationship")
        body_evals = personal.body_evaluation.candidate_evaluations
        if body_evals:
            sil_dim = body_evals[0].silhouette_relationship_evaluation
            return (
                DimensionEvaluation(
                    dimension="aesthetic_compatibility",
                    status=sil_dim.status,
                    consumed_personal_fields=sil_dim.consumed_personal_fields,
                    policy_blockers=sil_dim.policy_blockers,
                    reasons=sil_dim.reasons,
                    evidence_notes=("connected_d2_6_body_silhouette_boundary",),
                ),
                (),
                tuple(d2_used),
            )
        return (
            DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=INELIGIBLE_KNOWLEDGE,
                policy_blockers=("KE9A_silhouette_rules_draft_only",),
                reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
                evidence_notes=("connected_d2_6_body_evaluation_no_candidate_queries",),
            ),
            (),
            tuple(d2_used),
        )

    if classification == "isolated_test_only":
        return (
            DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=POLICY_BLOCKED,
                policy_blockers=("test_only_receipt_isolated_from_decision",),
                reasons=(GAP_UNRESOLVED_POLICY,),
            ),
            (),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="aesthetic_compatibility",
            status=UNKNOWN,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        ),
        (),
        (),
    )


def _evaluate_physical_feasibility(
    personal: FashionPersonalInputBoundary,
    candidate: FashionCandidateInput,
    matched_items: Sequence[ResolvedKnowledgeItem],
    *,
    synthetic_spec: SyntheticFashionConstraintSpec | None,
) -> tuple[DimensionEvaluation, tuple[str, ...], tuple[str, ...]]:
    """Evaluate physical feasibility (measurements, sizing, construction) separately."""
    d2_used: list[str] = []

    if synthetic_spec is not None:
        if synthetic_spec.min_chest_cm is not None or synthetic_spec.max_chest_cm is not None:
            chest = (
                personal.body_evaluation.body_input.fields["chest_circumference_cm"].normalized_value
                if personal.body_evaluation is not None
                and "chest_circumference_cm" in personal.body_evaluation.body_input.fields
                else None
            )
            if chest is None:
                return (
                    DimensionEvaluation(
                        dimension="physical_feasibility",
                        status=UNKNOWN,
                        is_synthetic=True,
                        rule_id=synthetic_spec.fixture_id,
                        missing_personal_fields=("body.chest_circumference_cm",),
                        reasons=(GAP_MISSING_PERSONAL_INFO,),
                    ),
                    (),
                    (),
                )
            d2_used.append("d2_6_body_evaluation.chest_circumference_cm")
            in_range = True
            if synthetic_spec.min_chest_cm is not None and chest < synthetic_spec.min_chest_cm:
                in_range = False
            if synthetic_spec.max_chest_cm is not None and chest > synthetic_spec.max_chest_cm:
                in_range = False
            return (
                DimensionEvaluation(
                    dimension="physical_feasibility",
                    status=SUPPORTED_FEASIBLE if in_range else SUPPORTED_INCOMPATIBLE,
                    is_synthetic=True,
                    rule_id=synthetic_spec.fixture_id,
                    consumed_personal_fields=("body.chest_circumference_cm",),
                    reasons=(
                        "synthetic_chest_measurement_within_range"
                        if in_range
                        else "synthetic_chest_measurement_out_of_range",
                    ),
                ),
                (synthetic_spec.fixture_id,),
                tuple(d2_used),
            )

        if synthetic_spec.required_size_label is not None:
            known_sizes = {
                _norm_str(entry.get("sizeLabel") or entry.get("size"))
                for entry in personal.clothing_sizes
                if isinstance(entry, Mapping) and (entry.get("sizeLabel") or entry.get("size"))
            }
            if not known_sizes:
                return (
                    DimensionEvaluation(
                        dimension="physical_feasibility",
                        status=UNKNOWN,
                        is_synthetic=True,
                        rule_id=synthetic_spec.fixture_id,
                        missing_personal_fields=("lifestyle.clothing_sizes",),
                        reasons=(GAP_MISSING_PERSONAL_INFO,),
                    ),
                    (),
                    (),
                )
            matched = _norm_str(synthetic_spec.required_size_label) in known_sizes
            return (
                DimensionEvaluation(
                    dimension="physical_feasibility",
                    status=SUPPORTED_FEASIBLE if matched else SUPPORTED_INCOMPATIBLE,
                    is_synthetic=True,
                    rule_id=synthetic_spec.fixture_id,
                    consumed_personal_fields=("lifestyle.clothing_sizes",),
                    reasons=(
                        "synthetic_clothing_size_matched"
                        if matched
                        else "synthetic_clothing_size_mismatch",
                    ),
                ),
                (synthetic_spec.fixture_id,),
                (),
            )

    if candidate.fashion_category in ("color_palette", "aesthetic"):
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=NOT_EVALUATED,
                reasons=("physical_feasibility_not_applicable_to_color_or_aesthetic",),
            ),
            (),
            (),
        )

    if candidate.fashion_category == "accessory":
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=UNSUPPORTED_KNOWLEDGE,
                policy_blockers=("m4_8_accessory_construction_unrepresentable_in_schema",),
                reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
            ),
            (),
            (),
        )

    if candidate.fashion_category == "garment" and personal.body_evaluation is not None:
        d2_used.append("d2_6_body_evaluation.physical_garment_fit_feasibility")
        body_evals = personal.body_evaluation.candidate_evaluations
        if body_evals:
            fit_dim = body_evals[0].physical_garment_fit_feasibility
            return (
                DimensionEvaluation(
                    dimension="physical_feasibility",
                    status=fit_dim.status,
                    consumed_personal_fields=fit_dim.consumed_personal_fields,
                    missing_personal_fields=fit_dim.missing_personal_fields,
                    policy_blockers=fit_dim.policy_blockers,
                    reasons=fit_dim.reasons,
                    evidence_notes=("connected_d2_6_physical_fit_boundary",),
                ),
                (),
                tuple(d2_used),
            )
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=POLICY_BLOCKED,
                policy_blockers=("KE9A_physical_fit_rules_draft_only", "POL-13"),
                reasons=(GAP_UNRESOLVED_POLICY,),
                evidence_notes=("connected_d2_6_body_evaluation_no_candidate_queries",),
            ),
            (),
            tuple(d2_used),
        )

    if not personal.clothing_sizes and personal.body_evaluation is None:
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=UNKNOWN,
                missing_personal_fields=("lifestyle.clothing_sizes", "body_evaluation"),
                reasons=(GAP_MISSING_PERSONAL_INFO,),
            ),
            (),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="physical_feasibility",
            status=INELIGIBLE_KNOWLEDGE,
            policy_blockers=("physical_fit_and_construction_rules_draft_only",),
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        ),
        (),
        (),
    )


def _evaluate_personal_preference_alignment(
    personal: FashionPersonalInputBoundary,
    candidate: FashionCandidateInput,
    matched_items: Sequence[ResolvedKnowledgeItem],
    *,
    knowledge_result: KnowledgeResolutionResult | None = None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate explicit personal preferences, reusing eligible FFO term attributes."""
    consumed_personal: list[str] = []
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []

    eligible_items = [
        item
        for item in matched_items
        if item.eligibility.eligible and item.eligibility.internal_inspection_allowed
    ]

    # Collect candidate colors (candidate.color + candidate.colors) and evaluate via D3.2
    cand_color_inputs: list[str] = []
    if candidate.color:
        cand_color_inputs.append(candidate.color)
    for c in candidate.colors:
        nc = _norm_str(c)
        if nc and nc not in cand_color_inputs:
            cand_color_inputs.append(nc)

    color_pref_result = None
    if cand_color_inputs:
        identities = resolve_color_identities(cand_color_inputs, knowledge_result)
        color_pref_result = evaluate_color_preference_alignment(
            identities,
            preferred_colors=personal.preferred_colors,
            disliked_colors=personal.disliked_colors,
            knowledge_result=knowledge_result,
            cleared_color_preferences=personal.cleared_color_preferences,
        )
        for r in color_pref_result.consumed_rules:
            if r not in consumed_rules:
                consumed_rules.append(r)
        for kf in color_pref_result.consumed_knowledge_fields:
            if kf not in consumed_knowledge:
                consumed_knowledge.append(kf)

    # Collect candidate material: preserve candidate-specific attribute over generic concept description.
    # For operational products/wardrobe items, missing candidate material must NOT promote generic
    # FFO concept material (e.g. 'leather' on term-chelsea-boots) to a verified product property.
    cand_materials: set[str] = set()
    if candidate.material:
        cand_materials.add(candidate.material)
    elif candidate.source_kind not in ("catalog_product", "wardrobe_item"):
        for item in eligible_items:
            mat = _norm_str(item.attributes.get("material"))
            if mat:
                cand_materials.add(mat)
                consumed_knowledge.append(f"{item.doc_id}.material")
                if item.doc_id and item.doc_id not in consumed_rules:
                    consumed_rules.append(item.doc_id)
            if item.identity.entity_kind in ("material", "textile"):
                name = _norm_str(item.attributes.get("name")) or _norm_str(item.identity.canonical_id)
                if name:
                    cand_materials.add(name)
                    consumed_knowledge.append(f"{item.doc_id}.name")
                    if item.doc_id and item.doc_id not in consumed_rules:
                        consumed_rules.append(item.doc_id)

    # Collect candidate fit & aesthetic
    cand_fits: set[str] = set()
    if candidate.fit:
        cand_fits.add(candidate.fit)
    else:
        for item in eligible_items:
            if item.identity.entity_kind == "fit":
                fname = _norm_str(item.attributes.get("name"))
                if fname:
                    cand_fits.add(fname)
                    consumed_knowledge.append(f"{item.doc_id}.name")
                    if item.doc_id and item.doc_id not in consumed_rules:
                        consumed_rules.append(item.doc_id)

    cand_aesthetics: set[str] = set()
    if candidate.aesthetic:
        cand_aesthetics.add(candidate.aesthetic)
    else:
        for item in eligible_items:
            if item.domain == "aesthetic":
                aname = _norm_str(item.attributes.get("name")) or _norm_str(item.identity.canonical_id)
                if aname:
                    cand_aesthetics.add(aname)
                    consumed_knowledge.append(f"{item.doc_id}.name")
                    if item.doc_id and item.doc_id not in consumed_rules:
                        consumed_rules.append(item.doc_id)

    # Check exclusions / dislikes first (fail-closed preference conflict)
    if color_pref_result is not None and color_pref_result.dimension.status in (
        SUPPORTED_INCOMPATIBLE,
        CONFLICTING_INFORMATION,
    ):
        return (
            DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=color_pref_result.dimension.status,
                rule_id=color_pref_result.dimension.rule_id,
                consumed_personal_fields=color_pref_result.dimension.consumed_personal_fields,
                consumed_knowledge_fields=color_pref_result.dimension.consumed_knowledge_fields,
                reasons=color_pref_result.dimension.reasons,
                evidence_notes=color_pref_result.dimension.evidence_notes,
            ),
            tuple(consumed_rules),
        )
    if cand_materials & set(personal.excluded_materials):
        consumed_personal.append("preferences.explicit_style_preferences.excluded_materials")
        return (
            DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_excluded_material",),
            ),
            tuple(consumed_rules),
        )
    if cand_aesthetics & set(personal.disliked_aesthetics):
        consumed_personal.append("preferences.explicit_style_preferences.disliked_aesthetics")
        return (
            DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_disliked_aesthetic",),
            ),
            tuple(consumed_rules),
        )
    if candidate.category and candidate.category in personal.excluded_garment_categories:
        consumed_personal.append("preferences.excluded_garment_categories")
        return (
            DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=tuple(consumed_personal),
                reasons=("matches_excluded_garment_category",),
            ),
            (),
        )

    # Check positive alignment
    positive_reasons: list[str] = []
    evidence_notes: list[str] = []
    if color_pref_result is not None and color_pref_result.dimension.status == SUPPORTED_COMPATIBLE:
        for cpf in color_pref_result.dimension.consumed_personal_fields:
            if cpf not in consumed_personal:
                consumed_personal.append(cpf)
        for reason in color_pref_result.dimension.reasons:
            if reason not in positive_reasons:
                positive_reasons.append(reason)
        for note in color_pref_result.dimension.evidence_notes:
            if note not in evidence_notes:
                evidence_notes.append(note)
    if cand_materials & set(personal.preferred_materials):
        consumed_personal.append("preferences.explicit_style_preferences.preferred_materials")
        positive_reasons.append("matches_preferred_material")
    if cand_fits & set(personal.preferred_fits):
        consumed_personal.append("preferences.preferred_fits")
        positive_reasons.append("matches_preferred_fit")
    if cand_aesthetics & set(personal.preferred_aesthetics):
        consumed_personal.append("preferences.explicit_style_preferences.preferred_aesthetics")
        positive_reasons.append("matches_preferred_aesthetic")

    if positive_reasons:
        return (
            DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=tuple(positive_reasons),
                evidence_notes=tuple(evidence_notes),
            ),
            tuple(consumed_rules),
        )

    if (
        color_pref_result is not None
        and personal.cleared_color_preferences
        and color_pref_result.dimension.status == UNKNOWN
    ):
        return color_pref_result.dimension, tuple(consumed_rules)

    return (
        DimensionEvaluation(
            dimension="personal_preference_alignment",
            status=UNKNOWN,
            missing_personal_fields=("relevant_explicit_preferences",),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
        ),
        (),
    )


def _evaluate_practical_suitability(
    personal: FashionPersonalInputBoundary,
    candidate: FashionCandidateInput,
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate occasion, weather, budget/currency, and practical restrictions."""
    consumed_personal: list[str] = []
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []

    eligible_items = [
        item
        for item in matched_items
        if item.eligibility.eligible and item.eligibility.internal_inspection_allowed
    ]

    # Budget cap with strict currency matching
    if personal.request_budget_cap is not None and candidate.price is not None:
        consumed_personal.append("request.request_budget_cap")
        req_curr = personal.request_budget_currency
        cand_curr = candidate.currency
        if req_curr and cand_curr and req_curr != cand_curr:
            return (
                DimensionEvaluation(
                    dimension="practical_suitability",
                    status=CONFLICTING_INFORMATION,
                    consumed_personal_fields=("request.request_budget_cap", "request.request_budget_currency"),
                    reasons=("budget_currency_mismatch",),
                ),
                (),
            )
        if candidate.price > personal.request_budget_cap:
            return (
                DimensionEvaluation(
                    dimension="practical_suitability",
                    status=SUPPORTED_INCOMPATIBLE,
                    consumed_personal_fields=("request.request_budget_cap",),
                    reasons=("exceeds_request_budget_cap",),
                ),
                (),
            )

    # Practical restrictions vs FFO material: preserve candidate-specific material over generic concept.
    # For operational products/wardrobe items, missing candidate material never implies leather.
    cand_materials: set[str] = set()
    if candidate.material:
        cand_materials.add(candidate.material)
    elif candidate.source_kind not in ("catalog_product", "wardrobe_item"):
        for item in eligible_items:
            mat = _norm_str(item.attributes.get("material"))
            if mat:
                cand_materials.add(mat)
                consumed_knowledge.append(f"{item.doc_id}.material")
                if item.doc_id and item.doc_id not in consumed_rules:
                    consumed_rules.append(item.doc_id)

    if personal.practical_restrictions and "no_leather" in personal.practical_restrictions:
        if "leather" in cand_materials:
            consumed_personal.append("lifestyle.practical_restrictions")
            return (
                DimensionEvaluation(
                    dimension="practical_suitability",
                    status=SUPPORTED_INCOMPATIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=tuple(consumed_personal),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=("violates_practical_restriction_no_leather",),
                ),
                tuple(consumed_rules),
            )

    # Occasion / formality match
    target_occasion = personal.occasion or (
        personal.preferred_occasions[0] if personal.preferred_occasions else None
    )
    cand_formality = candidate.formality
    for item in eligible_items:
        form = _norm_str(item.attributes.get("formality"))
        if form and not cand_formality:
            cand_formality = form
            consumed_knowledge.append(f"{item.doc_id}.formality")
            if item.doc_id and item.doc_id not in consumed_rules:
                consumed_rules.append(item.doc_id)

    if target_occasion and (candidate.occasion or cand_formality):
        consumed_personal.append(
            "request.occasion" if personal.occasion else "preferences.preferred_occasions"
        )
        if candidate.occasion == target_occasion or (
            cand_formality == "smart-casual" and target_occasion in ("smart_casual", "smart-casual", "office", "casual")
        ):
            return (
                DimensionEvaluation(
                    dimension="practical_suitability",
                    status=SUPPORTED_FEASIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=tuple(consumed_personal),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=("matches_target_occasion_or_formality",),
                ),
                tuple(consumed_rules),
            )

    if personal.request_budget_cap is not None and candidate.price is not None:
        return (
            DimensionEvaluation(
                dimension="practical_suitability",
                status=SUPPORTED_FEASIBLE,
                consumed_personal_fields=("request.request_budget_cap",),
                reasons=("within_request_budget_cap",),
            ),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="practical_suitability",
            status=UNKNOWN,
            missing_personal_fields=("request.occasion", "request.weather", "request.request_budget_cap"),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
        ),
        (),
    )


def _evaluate_evidence_and_uncertainty(
    personal: FashionPersonalInputBoundary,
    candidate: FashionCandidateInput,
) -> DimensionEvaluation:
    """Summarize evidence quality, conflicts, and missing fields without fabrication."""
    if personal.conflicting_personal_fields:
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=CONFLICTING_INFORMATION,
            consumed_personal_fields=personal.conflicting_personal_fields,
            reasons=("conflicting_personal_information",),
        )
    if personal.missing_personal_fields:
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=INFORMATION_AVAILABLE,
            missing_personal_fields=personal.missing_personal_fields,
            reasons=("partial_personal_context_missing_fields_preserved",),
        )
    if candidate.ffo_bridge_result is not None and candidate.ffo_bridge_result.unmapped_attributes:
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=INFORMATION_AVAILABLE,
            missing_candidate_fields=tuple(
                sorted(candidate.ffo_bridge_result.unmapped_attributes.keys())
            ),
            reasons=("unmapped_product_attributes_preserved",),
        )
    return DimensionEvaluation(
        dimension="evidence_and_uncertainty",
        status=INFORMATION_AVAILABLE,
        reasons=("personal_and_candidate_evidence_consistent",),
    )


# ---------------------------------------------------------------------------
# Public Pure-Domain Entrypoint
# ---------------------------------------------------------------------------


def evaluate_fashion_candidates(
    combined_input: CombinedDecisionInput,
    candidates: Sequence[FashionCandidateInput],
    *,
    personal_input: FashionPersonalInputBoundary | None = None,
    face_evaluation: FacialEvaluationPilotResult | None = None,
    skin_evaluation: SkinAppearanceResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    combined_appearance: CombinedAppearanceHarmonyResult | None = None,
    synthetic_specs: Sequence[SyntheticFashionConstraintSpec] = (),
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
    dismissed_suggestions: Mapping[str, Sequence[str]] | None = None,
    removed_preferences: Mapping[str, Sequence[str]] | None = None,
    evaluation_time: datetime | None = None,
) -> FashionEvaluationResult:
    """Evaluate fashion candidates across 6 non-scored dimensions using D1/D2/FFO inputs."""
    personal = (
        personal_input
        if personal_input is not None
        else build_fashion_personal_input(
            combined_input.context_result,
            face_evaluation=face_evaluation,
            skin_evaluation=skin_evaluation,
            body_evaluation=body_evaluation,
            combined_appearance=combined_appearance,
        )
    )
    specs_by_candidate = {spec.candidate_id: spec for spec in synthetic_specs}
    evaluations: list[FashionCandidateEvaluation] = []

    for candidate in candidates:
        spec = specs_by_candidate.get(candidate.candidate_id)
        is_synthetic = candidate.is_synthetic or (spec is not None)
        matched_items = _match_resolved_items(candidate, combined_input.knowledge_result)

        classification, internal_eligible, customer_eligible, elig_dim = _classify_knowledge(
            matched_items,
            is_synthetic=is_synthetic,
            synthetic_spec=spec,
        )

        color_inputs: list[str] = []
        if candidate.color:
            color_inputs.append(candidate.color)
        for c in candidate.colors:
            nc = _norm_str(c)
            if nc and nc not in color_inputs:
                color_inputs.append(nc)

        color_eval: ColorEvaluationResult | None = None
        if (
            candidate.fashion_category == "color_palette"
            or color_inputs
            or candidate.requested_palette is not None
        ):
            color_eval = evaluate_color_candidate(
                candidate_id=candidate.candidate_id,
                colors=color_inputs,
                preferred_colors=personal.preferred_colors,
                disliked_colors=personal.disliked_colors,
                knowledge_result=combined_input.knowledge_result,
                requested_palette=candidate.requested_palette,
                skin_evaluation=personal.skin_evaluation,
                cleared_color_preferences=personal.cleared_color_preferences,
                is_synthetic=is_synthetic,
            )

        garment_eval: GarmentEvaluationResult | None = None
        if candidate.fashion_category in ("garment", "material", "outfit"):
            garment_eval = evaluate_garment_candidate(
                candidate_id=candidate.candidate_id,
                fashion_category=candidate.fashion_category,
                source_kind=candidate.source_kind,
                canonical_id=candidate.canonical_id,
                candidate_attrs={
                    "category": candidate.category,
                    "subcategory": candidate.subcategory,
                    "garment_family": candidate.garment_family,
                    "construction": candidate.construction,
                    "cut": candidate.cut,
                    "fit": candidate.fit,
                    "silhouette": candidate.silhouette,
                    "length": candidate.length,
                    "volume": candidate.volume,
                    "neckline": candidate.neckline,
                    "collar": candidate.collar,
                    "sleeve": candidate.sleeve,
                    "material": candidate.material,
                    "pattern": candidate.pattern,
                    "formality": candidate.formality,
                    "layering": candidate.layering,
                },
                knowledge_concept_queries=candidate.knowledge_concept_queries,
                matched_items=matched_items,
                knowledge_result=combined_input.knowledge_result,
                ffo_bridge_result=candidate.ffo_bridge_result,
                body_evaluation=personal.body_evaluation,
                color_evaluation=color_eval,
                clothing_sizes=personal.clothing_sizes,
                garment_measurements_cm=candidate.garment_measurements_cm,
                ease_allowance_cm=candidate.ease_allowance_cm,
                top_fit=candidate.top_fit,
                bottom_silhouette=candidate.bottom_silhouette,
                top_concept=candidate.top_concept,
                bottom_concept=candidate.bottom_concept,
                practical_restrictions=personal.practical_restrictions,
                occasion=personal.occasion,
                preferred_occasions=personal.preferred_occasions,
                candidate_occasion=candidate.occasion,
                request_budget_cap=personal.request_budget_cap,
                request_budget_currency=personal.request_budget_currency,
                candidate_price=candidate.price,
                candidate_currency=candidate.currency,
                candidate_colors=color_inputs,
                candidate_aesthetic=candidate.aesthetic,
                preferred_garment_categories=personal.preferred_garment_categories,
                excluded_garment_categories=personal.excluded_garment_categories,
                preferred_fits=personal.preferred_fits,
                preferred_materials=personal.preferred_materials,
                excluded_materials=personal.excluded_materials,
                preferred_patterns=personal.preferred_patterns,
                disliked_patterns=personal.disliked_patterns,
                preferred_aesthetics=personal.preferred_aesthetics,
                disliked_aesthetics=personal.disliked_aesthetics,
                preferred_colors=personal.preferred_colors,
                disliked_colors=personal.disliked_colors,
                cleared_color_preferences=personal.cleared_color_preferences,
                learning_controls=personal.learning_controls,
                is_synthetic=is_synthetic,
            )

        footwear_eval: FootwearEvaluationResult | None = None
        if candidate.fashion_category == "footwear":
            footwear_eval = evaluate_footwear_candidate(
                candidate_id=candidate.candidate_id,
                source_kind=candidate.source_kind,
                canonical_id=candidate.canonical_id,
                candidate_attrs={
                    "category": candidate.category,
                    "subcategory": candidate.subcategory,
                    "footwear_family": candidate.footwear_family,
                    "construction": candidate.construction,
                    "upper_material": candidate.upper_material,
                    "material": candidate.material,
                    "sole_construction": candidate.sole_construction,
                    "closure": candidate.closure,
                    "toe_shape": candidate.toe_shape,
                    "heel_construction": candidate.heel_construction,
                    "ankle_coverage": candidate.ankle_coverage,
                    "formality": candidate.formality,
                    "color": candidate.color,
                    "comfort": candidate.comfort,
                    "activity": candidate.activity,
                },
                knowledge_concept_queries=candidate.knowledge_concept_queries,
                matched_items=matched_items,
                knowledge_result=combined_input.knowledge_result,
                ffo_bridge_result=candidate.ffo_bridge_result,
                body_evaluation=personal.body_evaluation,
                color_evaluation=color_eval,
                clothing_sizes=personal.clothing_sizes,
                candidate_size_label=candidate.size_label,
                candidate_brand=candidate.brand,
                footwear_dimensions=candidate.footwear_dimensions,
                practical_features=candidate.practical_features,
                bottom_concept=candidate.bottom_concept,
                bottom_silhouette=candidate.bottom_silhouette,
                top_concept=candidate.top_concept,
                practical_restrictions=personal.practical_restrictions,
                occasion=personal.occasion,
                preferred_occasions=personal.preferred_occasions,
                candidate_occasion=candidate.occasion,
                request_budget_cap=personal.request_budget_cap,
                request_budget_currency=personal.request_budget_currency,
                candidate_price=candidate.price,
                candidate_currency=candidate.currency,
                candidate_colors=color_inputs,
                candidate_aesthetic=candidate.aesthetic,
                preferred_garment_categories=personal.preferred_garment_categories,
                excluded_garment_categories=personal.excluded_garment_categories,
                preferred_materials=personal.preferred_materials,
                excluded_materials=personal.excluded_materials,
                preferred_aesthetics=personal.preferred_aesthetics,
                disliked_aesthetics=personal.disliked_aesthetics,
                preferred_colors=personal.preferred_colors,
                disliked_colors=personal.disliked_colors,
                cleared_color_preferences=personal.cleared_color_preferences,
                learning_controls=personal.learning_controls,
                is_synthetic=is_synthetic,
            )

        accessory_eval: AccessoryEvaluationResult | None = None
        if candidate.fashion_category == "accessory":
            accessory_eval = evaluate_accessory_candidate(
                candidate_id=candidate.candidate_id,
                source_kind=candidate.source_kind,
                canonical_id=candidate.canonical_id,
                candidate_attrs={
                    "category": candidate.category,
                    "subcategory": candidate.subcategory,
                    "accessory_family": candidate.accessory_family,
                    "construction": candidate.construction,
                    "shape": candidate.shape or candidate.frame_shape,
                    "size_or_dimensions": candidate.accessory_dimensions or candidate.size_label,
                    "material": candidate.material,
                    "metal": candidate.metal,
                    "color": candidate.color,
                    "finish": candidate.finish,
                    "pattern": candidate.pattern,
                    "formality": candidate.formality,
                    "scale": candidate.scale,
                    "use_case": candidate.use_case,
                    "functional_characteristics": candidate.functional_characteristics,
                },
                knowledge_concept_queries=candidate.knowledge_concept_queries,
                matched_items=matched_items,
                knowledge_result=combined_input.knowledge_result,
                ffo_bridge_result=candidate.ffo_bridge_result,
                face_evaluation=personal.face_evaluation,
                body_evaluation=personal.body_evaluation,
                color_evaluation=color_eval,
                clothing_sizes=personal.clothing_sizes,
                accessory_dimensions=candidate.accessory_dimensions,
                bag_capacity_liters=candidate.bag_capacity_liters,
                adjustable=candidate.adjustable,
                frame_shape=candidate.frame_shape,
                frame_construction=candidate.frame_construction,
                optical_prescription_requested=candidate.optical_prescription_requested,
                functional_characteristics=candidate.functional_characteristics,
                bottom_concept=candidate.bottom_concept,
                top_concept=candidate.top_concept,
                footwear_concept=candidate.footwear_concept,
                companion_accessory_ids=candidate.companion_accessory_ids,
                practical_restrictions=personal.practical_restrictions,
                occasion=personal.occasion,
                preferred_occasions=personal.preferred_occasions,
                candidate_occasion=candidate.occasion,
                request_budget_cap=personal.request_budget_cap,
                request_budget_currency=personal.request_budget_currency,
                candidate_price=candidate.price,
                candidate_currency=candidate.currency,
                candidate_colors=color_inputs,
                candidate_aesthetic=candidate.aesthetic,
                preferred_garment_categories=personal.preferred_garment_categories,
                excluded_garment_categories=personal.excluded_garment_categories,
                preferred_materials=personal.preferred_materials,
                excluded_materials=personal.excluded_materials,
                preferred_patterns=personal.preferred_patterns,
                disliked_patterns=personal.disliked_patterns,
                preferred_aesthetics=personal.preferred_aesthetics,
                disliked_aesthetics=personal.disliked_aesthetics,
                preferred_colors=personal.preferred_colors,
                disliked_colors=personal.disliked_colors,
                cleared_color_preferences=personal.cleared_color_preferences,
                learning_controls=personal.learning_controls,
                is_synthetic=is_synthetic,
            )

        material_eval: MaterialEvaluationResult | None = None
        if candidate.fashion_category in ("material", "garment", "footwear", "accessory", "outfit") or any(
            (candidate.material, candidate.upper_material, candidate.metal, candidate.composition_percentages)
        ):
            merged_func: dict[str, Any] = dict(candidate.practical_features or {})
            merged_func.update(candidate.functional_characteristics or {})
            material_eval = evaluate_material_candidate(
                candidate_id=candidate.candidate_id,
                source_kind=candidate.source_kind,
                fashion_category=candidate.fashion_category,
                canonical_id=candidate.canonical_id,
                candidate_attrs={
                    "material": candidate.material,
                    "upper_material": candidate.upper_material,
                    "metal": candidate.metal,
                    "construction": candidate.construction,
                    "finish": candidate.finish,
                    "texture": candidate.texture,
                },
                composition_percentages=candidate.composition_percentages,
                inferred_materials=candidate.inferred_materials,
                matched_items=matched_items,
                knowledge_result=combined_input.knowledge_result,
                practical_restrictions=personal.practical_restrictions,
                verified_functional_features=merged_func,
                preferred_materials=personal.preferred_materials,
                excluded_materials=personal.excluded_materials,
                cleared_material_preferences=personal.cleared_material_preferences,
                learning_controls=personal.learning_controls,
                is_synthetic=is_synthetic,
            )

        aesthetic_eval: AestheticEvaluationResult | None = None
        if candidate.fashion_category == "aesthetic":
            aesthetic_eval = evaluate_aesthetic_candidate(
                candidate_id=candidate.candidate_id,
                explicit_aesthetic=candidate.aesthetic or candidate.canonical_id,
                observable_characteristics={
                    "colors": tuple(color_inputs),
                    "silhouettes": (candidate.silhouette,) if candidate.silhouette else (),
                    "fits": (candidate.fit,) if candidate.fit else (),
                    "materials": (candidate.material,) if candidate.material else (),
                    "patterns": (candidate.pattern,) if candidate.pattern else (),
                    "formalities": (candidate.formality,) if candidate.formality else (),
                },
                preferred_aesthetics=personal.preferred_aesthetics,
                disliked_aesthetics=personal.disliked_aesthetics,
                style_type=personal.style_type,
                cleared_aesthetic_preferences=personal.cleared_aesthetic_preferences,
                learning_controls=personal.learning_controls,
                knowledge_result=combined_input.knowledge_result,
                is_synthetic=is_synthetic,
            )

        outfit_eval: OutfitEvaluationResult | None = None
        if candidate.fashion_category == "outfit":
            outfit_eval = evaluate_outfit_candidate(
                candidate_id=candidate.candidate_id,
                components=candidate.outfit_components,
                top_fit=candidate.top_fit,
                bottom_silhouette=candidate.bottom_silhouette,
                top_concept=candidate.top_concept,
                bottom_concept=candidate.bottom_concept,
                colors=color_inputs,
                requested_palette=candidate.requested_palette,
                explicit_aesthetic=candidate.aesthetic,
                requested_formula_id=candidate.requested_formula_id,
                fallback_price=candidate.price,
                fallback_currency=candidate.currency,
                candidate_occasion=candidate.occasion,
                owner=personal.owner,
                knowledge_result=combined_input.knowledge_result,
                face_evaluation=personal.face_evaluation,
                skin_evaluation=personal.skin_evaluation,
                body_evaluation=personal.body_evaluation,
                clothing_sizes=personal.clothing_sizes,
                practical_restrictions=personal.practical_restrictions,
                occasion=personal.occasion,
                preferred_occasions=personal.preferred_occasions,
                request_budget_cap=personal.request_budget_cap,
                request_budget_currency=personal.request_budget_currency,
                preferred_garment_categories=personal.preferred_garment_categories,
                excluded_garment_categories=personal.excluded_garment_categories,
                preferred_fits=personal.preferred_fits,
                preferred_materials=personal.preferred_materials,
                excluded_materials=personal.excluded_materials,
                preferred_patterns=personal.preferred_patterns,
                disliked_patterns=personal.disliked_patterns,
                preferred_aesthetics=personal.preferred_aesthetics,
                disliked_aesthetics=personal.disliked_aesthetics,
                preferred_colors=personal.preferred_colors,
                disliked_colors=personal.disliked_colors,
                style_type=personal.style_type,
                cleared_color_preferences=personal.cleared_color_preferences,
                cleared_material_preferences=personal.cleared_material_preferences,
                cleared_aesthetic_preferences=personal.cleared_aesthetic_preferences,
                learning_controls=personal.learning_controls,
                is_synthetic=is_synthetic,
            )
            aesthetic_eval = outfit_eval.aesthetic_evaluation

        aes_dim, aes_rules, aes_d2 = _evaluate_aesthetic_compatibility(
            personal,
            candidate,
            matched_items,
            classification=classification,
            synthetic_spec=spec,
            color_eval=color_eval,
        )
        if (
            spec is None
            and candidate.fashion_category == "outfit"
            and garment_eval is not None
            and aes_dim.status == UNKNOWN
            and garment_eval.silhouette_and_compatibility.status != UNKNOWN
        ):
            sil_dim = garment_eval.silhouette_and_compatibility
            aes_dim = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=sil_dim.status,
                rule_id=sil_dim.rule_id,
                consumed_knowledge_fields=sil_dim.consumed_knowledge_fields,
                policy_blockers=sil_dim.policy_blockers,
                reasons=sil_dim.reasons,
                evidence_notes=sil_dim.evidence_notes,
            )
            aes_rules = garment_eval.consumed_rules
        if (
            spec is None
            and footwear_eval is not None
            and aes_dim.status == UNKNOWN
            and footwear_eval.footwear_outfit_compatibility.status != UNKNOWN
        ):
            fcompat = footwear_eval.footwear_outfit_compatibility
            aes_dim = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=fcompat.status,
                rule_id=fcompat.rule_id,
                consumed_personal_fields=fcompat.consumed_personal_fields,
                consumed_knowledge_fields=fcompat.consumed_knowledge_fields,
                policy_blockers=fcompat.policy_blockers,
                reasons=fcompat.reasons,
                evidence_notes=fcompat.evidence_notes,
            )
            aes_rules = tuple(dict.fromkeys([*aes_rules, *footwear_eval.consumed_rules]))
        if (
            spec is None
            and accessory_eval is not None
            and aes_dim.status == UNKNOWN
        ):
            eye_dim = accessory_eval.eyewear_and_face_compatibility
            acc_compat = accessory_eval.accessory_outfit_compatibility
            chosen_aes = (
                eye_dim
                if eye_dim.status not in ("not_evaluated", UNKNOWN) and acc_compat.status == UNKNOWN
                else acc_compat
            )
            if chosen_aes.status != UNKNOWN:
                aes_dim = DimensionEvaluation(
                    dimension="aesthetic_compatibility",
                    status=chosen_aes.status,
                    rule_id=chosen_aes.rule_id,
                    consumed_personal_fields=chosen_aes.consumed_personal_fields,
                    consumed_knowledge_fields=chosen_aes.consumed_knowledge_fields,
                    missing_personal_fields=chosen_aes.missing_personal_fields,
                    missing_candidate_fields=chosen_aes.missing_candidate_fields,
                    policy_blockers=chosen_aes.policy_blockers,
                    reasons=chosen_aes.reasons,
                    evidence_notes=chosen_aes.evidence_notes,
                )
                aes_rules = tuple(dict.fromkeys([*aes_rules, *accessory_eval.consumed_rules]))
                aes_d2 = tuple(dict.fromkeys([*aes_d2, *accessory_eval.d2_connections_used]))
        if (
            spec is None
            and outfit_eval is not None
        ):
            o_aes = (
                outfit_eval.outfit_component_compatibility
                if outfit_eval.outfit_component_compatibility.status != UNKNOWN
                else outfit_eval.outfit_aesthetic_compatibility
            )
            if o_aes.status != UNKNOWN and (
                aes_dim.status == UNKNOWN
                or (
                    aes_dim.status != POLICY_BLOCKED
                    and o_aes.status in (SUPPORTED_INCOMPATIBLE, POLICY_BLOCKED)
                )
            ):
                aes_dim = DimensionEvaluation(
                    dimension="aesthetic_compatibility",
                    status=o_aes.status,
                    rule_id=o_aes.rule_id,
                    consumed_personal_fields=o_aes.consumed_personal_fields,
                    consumed_knowledge_fields=o_aes.consumed_knowledge_fields,
                    missing_personal_fields=o_aes.missing_personal_fields,
                    missing_candidate_fields=o_aes.missing_candidate_fields,
                    policy_blockers=o_aes.policy_blockers,
                    reasons=o_aes.reasons,
                    evidence_notes=o_aes.evidence_notes,
                )
                aes_rules = tuple(dict.fromkeys([*aes_rules, *outfit_eval.consumed_rules]))
                aes_d2 = tuple(dict.fromkeys([*aes_d2, *outfit_eval.d2_connections_used]))
        if (
            spec is None
            and candidate.fashion_category == "aesthetic"
            and aesthetic_eval is not None
            and aes_dim.status == UNKNOWN
            and aesthetic_eval.outfit_aesthetic_compatibility.status != UNKNOWN
        ):
            a_compat = aesthetic_eval.outfit_aesthetic_compatibility
            aes_dim = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=a_compat.status,
                rule_id=a_compat.rule_id,
                consumed_knowledge_fields=a_compat.consumed_knowledge_fields,
                policy_blockers=a_compat.policy_blockers,
                reasons=a_compat.reasons,
                evidence_notes=a_compat.evidence_notes,
            )
            aes_rules = tuple(dict.fromkeys([*aes_rules, *aesthetic_eval.consumed_rules]))

        phys_dim, phys_rules, phys_d2 = _evaluate_physical_feasibility(
            personal,
            candidate,
            matched_items,
            synthetic_spec=spec,
        )
        if spec is None and footwear_eval is not None:
            ffit = footwear_eval.footwear_physical_fit_and_comfort
            phys_dim = DimensionEvaluation(
                dimension="physical_feasibility",
                status=ffit.status,
                rule_id=ffit.rule_id,
                is_synthetic=ffit.is_synthetic,
                consumed_personal_fields=ffit.consumed_personal_fields,
                consumed_knowledge_fields=ffit.consumed_knowledge_fields,
                missing_personal_fields=ffit.missing_personal_fields,
                missing_candidate_fields=ffit.missing_candidate_fields,
                policy_blockers=ffit.policy_blockers,
                reasons=ffit.reasons,
                evidence_notes=ffit.evidence_notes,
            )
            phys_d2 = tuple(dict.fromkeys([*phys_d2, *footwear_eval.d2_connections_used]))
        if spec is None and accessory_eval is not None:
            aphys = accessory_eval.accessory_physical_feasibility
            phys_dim = DimensionEvaluation(
                dimension="physical_feasibility",
                status=aphys.status,
                rule_id=aphys.rule_id,
                is_synthetic=aphys.is_synthetic,
                consumed_personal_fields=aphys.consumed_personal_fields,
                consumed_knowledge_fields=aphys.consumed_knowledge_fields,
                missing_personal_fields=aphys.missing_personal_fields,
                missing_candidate_fields=aphys.missing_candidate_fields,
                policy_blockers=aphys.policy_blockers,
                reasons=aphys.reasons,
                evidence_notes=aphys.evidence_notes,
            )
            phys_d2 = tuple(dict.fromkeys([*phys_d2, *accessory_eval.d2_connections_used]))
        if (
            spec is None
            and outfit_eval is not None
            and candidate.outfit_components
            and outfit_eval.outfit_physical_feasibility.status != UNKNOWN
        ):
            ophys = outfit_eval.outfit_physical_feasibility
            phys_dim = DimensionEvaluation(
                dimension="physical_feasibility",
                status=ophys.status,
                rule_id=ophys.rule_id,
                is_synthetic=ophys.is_synthetic,
                consumed_personal_fields=ophys.consumed_personal_fields,
                consumed_knowledge_fields=ophys.consumed_knowledge_fields,
                missing_personal_fields=ophys.missing_personal_fields,
                missing_candidate_fields=ophys.missing_candidate_fields,
                policy_blockers=ophys.policy_blockers,
                reasons=ophys.reasons,
                evidence_notes=ophys.evidence_notes,
            )
            phys_d2 = tuple(dict.fromkeys([*phys_d2, *outfit_eval.d2_connections_used]))
        pref_dim, pref_rules = _evaluate_personal_preference_alignment(
            personal,
            candidate,
            matched_items,
            knowledge_result=combined_input.knowledge_result,
        )
        if (
            garment_eval is not None
            and pref_dim.status == UNKNOWN
            and garment_eval.personal_garment_preference_alignment.status != UNKNOWN
        ):
            gpref = garment_eval.personal_garment_preference_alignment
            pref_dim = DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=gpref.status,
                rule_id=gpref.rule_id,
                consumed_personal_fields=gpref.consumed_personal_fields,
                consumed_knowledge_fields=gpref.consumed_knowledge_fields,
                reasons=gpref.reasons,
                evidence_notes=gpref.evidence_notes,
            )
            pref_rules = tuple(dict.fromkeys([*pref_rules, *garment_eval.consumed_rules]))
        if (
            footwear_eval is not None
            and pref_dim.status == UNKNOWN
            and footwear_eval.personal_footwear_preference_alignment.status != UNKNOWN
        ):
            fpref = footwear_eval.personal_footwear_preference_alignment
            pref_dim = DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=fpref.status,
                rule_id=fpref.rule_id,
                consumed_personal_fields=fpref.consumed_personal_fields,
                consumed_knowledge_fields=fpref.consumed_knowledge_fields,
                reasons=fpref.reasons,
                evidence_notes=fpref.evidence_notes,
            )
            pref_rules = tuple(dict.fromkeys([*pref_rules, *footwear_eval.consumed_rules]))
        if (
            accessory_eval is not None
            and pref_dim.status == UNKNOWN
            and accessory_eval.personal_accessory_preference_alignment.status != UNKNOWN
        ):
            apref = accessory_eval.personal_accessory_preference_alignment
            pref_dim = DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=apref.status,
                rule_id=apref.rule_id,
                consumed_personal_fields=apref.consumed_personal_fields,
                consumed_knowledge_fields=apref.consumed_knowledge_fields,
                reasons=apref.reasons,
                evidence_notes=apref.evidence_notes,
            )
            pref_rules = tuple(dict.fromkeys([*pref_rules, *accessory_eval.consumed_rules]))

        prac_dim, prac_rules = _evaluate_practical_suitability(
            personal,
            candidate,
            matched_items,
        )
        if footwear_eval is not None:
            fprac = footwear_eval.footwear_practical_and_contextual_suitability
            prac_dim = DimensionEvaluation(
                dimension="practical_suitability",
                status=fprac.status,
                rule_id=fprac.rule_id,
                consumed_personal_fields=fprac.consumed_personal_fields,
                consumed_knowledge_fields=fprac.consumed_knowledge_fields,
                missing_personal_fields=fprac.missing_personal_fields,
                missing_candidate_fields=fprac.missing_candidate_fields,
                policy_blockers=fprac.policy_blockers,
                reasons=fprac.reasons,
                evidence_notes=fprac.evidence_notes,
            )
            prac_rules = tuple(dict.fromkeys([*prac_rules, *footwear_eval.consumed_rules]))
        if accessory_eval is not None:
            aprac = accessory_eval.accessory_practical_and_contextual_suitability
            prac_dim = DimensionEvaluation(
                dimension="practical_suitability",
                status=aprac.status,
                rule_id=aprac.rule_id,
                consumed_personal_fields=aprac.consumed_personal_fields,
                consumed_knowledge_fields=aprac.consumed_knowledge_fields,
                missing_personal_fields=aprac.missing_personal_fields,
                missing_candidate_fields=aprac.missing_candidate_fields,
                policy_blockers=aprac.policy_blockers,
                reasons=aprac.reasons,
                evidence_notes=aprac.evidence_notes,
            )
            prac_rules = tuple(dict.fromkeys([*prac_rules, *accessory_eval.consumed_rules]))
        if material_eval is not None:
            mprac = material_eval.material_practical_suitability
            m_restricted = (
                "lifestyle.practical_restrictions" in mprac.consumed_personal_fields
                and mprac.status in (SUPPORTED_INCOMPATIBLE, POLICY_BLOCKED, UNKNOWN)
                and "lifestyle.practical_restrictions" not in prac_dim.consumed_personal_fields
                and prac_dim.status in (SUPPORTED_FEASIBLE, UNKNOWN)
            )
            if m_restricted or (candidate.fashion_category == "material" and prac_dim.status == UNKNOWN and mprac.status != UNKNOWN):
                prac_dim = DimensionEvaluation(
                    dimension="practical_suitability",
                    status=mprac.status,
                    rule_id=mprac.rule_id,
                    consumed_personal_fields=mprac.consumed_personal_fields,
                    consumed_knowledge_fields=mprac.consumed_knowledge_fields,
                    missing_personal_fields=mprac.missing_personal_fields,
                    missing_candidate_fields=mprac.missing_candidate_fields,
                    policy_blockers=mprac.policy_blockers,
                    reasons=mprac.reasons,
                    evidence_notes=mprac.evidence_notes,
                )
                prac_rules = tuple(dict.fromkeys([*prac_rules, *material_eval.consumed_rules]))
        if (
            candidate.fashion_category == "material"
            and material_eval is not None
            and pref_dim.status == UNKNOWN
            and material_eval.personal_material_preference_alignment.status != UNKNOWN
        ):
            mpref = material_eval.personal_material_preference_alignment
            pref_dim = DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=mpref.status,
                rule_id=mpref.rule_id,
                consumed_personal_fields=mpref.consumed_personal_fields,
                consumed_knowledge_fields=mpref.consumed_knowledge_fields,
                reasons=mpref.reasons,
                evidence_notes=mpref.evidence_notes,
            )
            pref_rules = tuple(dict.fromkeys([*pref_rules, *material_eval.consumed_rules]))
        if (
            outfit_eval is not None
            and candidate.outfit_components
            and outfit_eval.personal_outfit_preference_alignment.status != UNKNOWN
            and (
                pref_dim.status == UNKNOWN
                or outfit_eval.personal_outfit_preference_alignment.status == SUPPORTED_INCOMPATIBLE
            )
        ):
            opref = outfit_eval.personal_outfit_preference_alignment
            pref_dim = DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=opref.status,
                rule_id=opref.rule_id,
                consumed_personal_fields=opref.consumed_personal_fields,
                consumed_knowledge_fields=opref.consumed_knowledge_fields,
                reasons=opref.reasons,
                evidence_notes=opref.evidence_notes,
            )
            pref_rules = tuple(dict.fromkeys([*pref_rules, *outfit_eval.consumed_rules]))
        if (
            candidate.fashion_category == "aesthetic"
            and aesthetic_eval is not None
            and pref_dim.status == UNKNOWN
            and aesthetic_eval.personal_aesthetic_preference_alignment.status != UNKNOWN
        ):
            apref2 = aesthetic_eval.personal_aesthetic_preference_alignment
            pref_dim = DimensionEvaluation(
                dimension="personal_preference_alignment",
                status=apref2.status,
                rule_id=apref2.rule_id,
                consumed_personal_fields=apref2.consumed_personal_fields,
                consumed_knowledge_fields=apref2.consumed_knowledge_fields,
                reasons=apref2.reasons,
                evidence_notes=apref2.evidence_notes,
            )
            pref_rules = tuple(dict.fromkeys([*pref_rules, *aesthetic_eval.consumed_rules]))
        if (
            outfit_eval is not None
            and candidate.outfit_components
            and outfit_eval.outfit_practical_suitability.status != prac_dim.status
            and (
                prac_dim.status == UNKNOWN
                or outfit_eval.outfit_practical_suitability.status == POLICY_BLOCKED
                or (
                    prac_dim.status not in (POLICY_BLOCKED, SUPPORTED_INCOMPATIBLE)
                    and outfit_eval.outfit_practical_suitability.status
                    in (SUPPORTED_CONSTRAINT, SUPPORTED_INCOMPATIBLE)
                )
            )
        ):
            oprac = outfit_eval.outfit_practical_suitability
            prac_dim = DimensionEvaluation(
                dimension="practical_suitability",
                status=oprac.status,
                rule_id=oprac.rule_id,
                consumed_personal_fields=oprac.consumed_personal_fields,
                consumed_knowledge_fields=oprac.consumed_knowledge_fields,
                missing_personal_fields=oprac.missing_personal_fields,
                missing_candidate_fields=oprac.missing_candidate_fields,
                policy_blockers=oprac.policy_blockers,
                reasons=oprac.reasons,
                evidence_notes=oprac.evidence_notes,
            )
            prac_rules = tuple(dict.fromkeys([*prac_rules, *outfit_eval.consumed_rules]))
        ev_dim = _evaluate_evidence_and_uncertainty(personal, candidate)

        all_rules = tuple(
            dict.fromkeys(
                [
                    *aes_rules,
                    *phys_rules,
                    *pref_rules,
                    *prac_rules,
                    *(garment_eval.consumed_rules if garment_eval is not None else ()),
                    *(footwear_eval.consumed_rules if footwear_eval is not None else ()),
                    *(accessory_eval.consumed_rules if accessory_eval is not None else ()),
                    *(material_eval.consumed_rules if material_eval is not None else ()),
                    *(outfit_eval.consumed_rules if outfit_eval is not None else ()),
                    *(aesthetic_eval.consumed_rules if aesthetic_eval is not None else ()),
                ]
            )
        )
        all_d2 = tuple(
            dict.fromkeys(
                [
                    *aes_d2,
                    *phys_d2,
                    *(garment_eval.d2_connections_used if garment_eval is not None else ()),
                    *(accessory_eval.d2_connections_used if accessory_eval is not None else ()),
                    *(outfit_eval.d2_connections_used if outfit_eval is not None else ()),
                ]
            )
        )
        dims = (aes_dim, phys_dim, pref_dim, prac_dim, ev_dim, elig_dim)
        selected_outcomes = {d.dimension: d.status for d in dims}
        unknown_missing = tuple(
            dict.fromkeys(
                [
                    *[f"personal:{f}" for d in dims for f in d.missing_personal_fields],
                    *[f"candidate:{f}" for d in dims for f in d.missing_candidate_fields],
                ]
            )
        )
        blockers = tuple(
            dict.fromkeys([b for d in dims for b in d.policy_blockers])
        )

        trace = FashionEvaluationTrace(
            candidate_id=candidate.candidate_id,
            fashion_category=candidate.fashion_category,
            classification=classification,
            knowledge_domain=CATEGORY_TO_KNOWLEDGE_DOMAIN[candidate.fashion_category],
            owner_scope={
                "is_authenticated": personal.owner.is_authenticated,
                "owner_id": personal.owner.owner_id,
                "session_id": personal.owner.session_id,
            },
            resolved_personal_fields={
                "preferred_colors": personal.preferred_colors,
                "disliked_colors": personal.disliked_colors,
                "preferred_materials": personal.preferred_materials,
                "excluded_materials": personal.excluded_materials,
                "preferred_aesthetics": personal.preferred_aesthetics,
                "disliked_aesthetics": personal.disliked_aesthetics,
                "preferred_fits": personal.preferred_fits,
                "occasion": personal.occasion,
                "request_budget_cap": personal.request_budget_cap,
                "request_budget_currency": personal.request_budget_currency,
            },
            candidate_identity={
                "candidate_id": candidate.candidate_id,
                "source_kind": candidate.source_kind,
                "canonical_id": candidate.canonical_id,
                "operational_id": candidate.operational_id,
                "exact_ffo_ids": sorted(candidate.ffo_bridge_result.exact_canonical_ids)
                if candidate.ffo_bridge_result is not None
                else [],
            },
            knowledge_identity_resolution=tuple(
                {
                    "requested_concept": item.requested_concept,
                    "resolution_kind": item.identity.resolution_kind,
                    "canonical_id": item.identity.canonical_id,
                    "entity_kind": item.identity.entity_kind,
                    "doc_id": item.doc_id,
                    "lifecycle_status": item.lifecycle_status,
                }
                for item in matched_items
            ),
            knowledge_eligibility=tuple(
                {
                    "doc_id": item.doc_id,
                    "eligible": item.eligibility.eligible,
                    "customer_eligible": item.eligibility.customer_eligible,
                    "rankable": item.eligibility.rankable,
                    "gate_active": item.eligibility.gate_active,
                    "reason": item.eligibility.reason,
                    "restrictions": item.eligibility.restrictions,
                }
                for item in matched_items
            ),
            rules_or_concepts_consumed=all_rules,
            d2_connections_used=all_d2,
            evaluated_dimensions=FASHION_EVALUATION_DIMENSIONS,
            selected_outcomes=selected_outcomes,
            unknown_or_missing_inputs=unknown_missing,
            policy_or_knowledge_blockers=blockers,
            is_synthetic=is_synthetic,
        )

        mat_verified = True
        is_partial_comp = False
        gen_assoc_mats: tuple[str, ...] = ()
        if material_eval is not None:
            cs = material_eval.composition_state
            mat_verified = bool(cs.verified_tokens)
            is_partial_comp = bool(cs.is_partial_composition)
            gen_assoc_mats = tuple(
                dict.fromkeys([*cs.generic_made_from_materials, *cs.generic_canonical_materials])
            )
        elif candidate.fashion_category in ("garment", "footwear", "accessory", "material"):
            mat_verified = bool(
                candidate.material or candidate.upper_material or candidate.composition_percentages
            )

        comp_pref_statuses: list[str] = []
        comp_excl_statuses: list[str] = []
        comp_mats_unverified = False
        if outfit_eval is not None:
            for oce in outfit_eval.component_evaluations:
                if oce.garment_evaluation is not None:
                    st = oce.garment_evaluation.personal_garment_preference_alignment.status
                    comp_pref_statuses.append(st)
                    if st in (SUPPORTED_INCOMPATIBLE, SUPPORTED_CONSTRAINT):
                        comp_excl_statuses.append(st)
                if oce.footwear_evaluation is not None:
                    st = oce.footwear_evaluation.personal_footwear_preference_alignment.status
                    comp_pref_statuses.append(st)
                    if st in (SUPPORTED_INCOMPATIBLE, SUPPORTED_CONSTRAINT):
                        comp_excl_statuses.append(st)
                if oce.accessory_evaluation is not None:
                    st = oce.accessory_evaluation.personal_accessory_preference_alignment.status
                    comp_pref_statuses.append(st)
                    if st in (SUPPORTED_INCOMPATIBLE, SUPPORTED_CONSTRAINT):
                        comp_excl_statuses.append(st)
                if oce.material_evaluation is not None:
                    st = oce.material_evaluation.personal_material_preference_alignment.status
                    comp_pref_statuses.append(st)
                    if st in (SUPPORTED_INCOMPATIBLE, SUPPORTED_CONSTRAINT):
                        comp_excl_statuses.append(st)
                    if (
                        not oce.material_evaluation.composition_state.verified_tokens
                        or oce.material_evaluation.composition_state.is_partial_composition
                    ):
                        comp_mats_unverified = True
                elif (
                    oce.garment_evaluation is not None
                    and oce.garment_evaluation.material_and_practical_suitability.status == UNKNOWN
                ) or (
                    oce.footwear_evaluation is not None
                    and oce.footwear_evaluation.footwear_practical_and_contextual_suitability.status == UNKNOWN
                ):
                    comp_mats_unverified = True
            if not comp_mats_unverified and any(
                getattr(oc, "material", None) is None
                and getattr(oc, "upper_material", None) is None
                and getattr(oc, "composition_percentages", None) is None
                for oc in (candidate.outfit_components or ())
            ):
                comp_mats_unverified = True
            if comp_mats_unverified:
                mat_verified = False

        aes_chars_supported: bool | None = None
        outfit_aes_compat: bool | None = None
        if aesthetic_eval is not None:
            aes_chars_supported = (
                aesthetic_eval.aesthetic_characteristics_coverage.status == SUPPORTED_COMPATIBLE
            )
            if aesthetic_eval.outfit_aesthetic_compatibility.status != NOT_EVALUATED:
                outfit_aes_compat = (
                    aesthetic_eval.outfit_aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
                )

        outfit_price: float | None = candidate.price
        outfit_currency: str | None = candidate.currency
        budget_uncertainty_reason: str | None = None
        if candidate.fashion_category == "outfit" and outfit_price is None and outfit_eval is not None:
            bs = outfit_eval.budget_summary
            if bs.mixed_currencies:
                budget_uncertainty_reason = "outfit_mixed_currencies"
            elif bs.missing_price_component_ids:
                budget_uncertainty_reason = "outfit_missing_component_prices"
            elif bs.currency_mismatch:
                budget_uncertainty_reason = "request_budget_currency_mismatch"
            elif bs.total_catalog_price is not None:
                if bs.catalog_component_count == 0 and bs.wardrobe_component_count > 0:
                    outfit_price = 0.0
                    outfit_currency = outfit_currency or bs.budget_currency
                elif len(bs.catalog_currencies) == 1:
                    outfit_price = bs.total_catalog_price
                    outfit_currency = outfit_currency or bs.catalog_currencies[0]

        p_cand = build_personalization_candidate_from_fashion(
            candidate,
            color_families=(
                tuple(color_eval.resolved_color_families)
                if color_eval is not None and hasattr(color_eval, "resolved_color_families")
                else ()
            ),
            material_composition_verified=mat_verified,
            generic_associated_materials=gen_assoc_mats,
            component_preference_statuses=tuple(comp_pref_statuses),
            aesthetic_characteristics_supported=aes_chars_supported,
            outfit_aesthetic_compatible=outfit_aes_compat,
            is_partial_composition=is_partial_comp,
            component_exclusion_statuses=tuple(comp_excl_statuses),
            component_materials_unverified=comp_mats_unverified,
            source_kind=candidate.source_kind,
            price=outfit_price,
            currency=outfit_currency,
            budget_uncertainty_reason=budget_uncertainty_reason,
        )
        d3_excl_mats = tuple(
            r for r in pref_dim.reasons if "excluded_material" in str(r).lower() or "material" in str(r).lower() and "exclu" in str(r).lower()
        )
        d3_goal_candidate = GoalCandidateContext(
            candidate_id=p_cand.candidate_id,
            candidate_kind=p_cand.candidate_kind,
            look_id=p_cand.look_id,
            garment_category=p_cand.garment_category,
            colors=p_cand.colors,
            color_families=p_cand.color_families,
            materials=p_cand.materials,
            patterns=p_cand.patterns,
            fits=p_cand.fits,
            silhouettes=tuple(
                s for s in (candidate.silhouette, candidate.bottom_silhouette) if s
            ),
            aesthetics=p_cand.aesthetics,
            occasions=p_cand.occasions,
            physical_feasibility_status=phys_dim.status,
            physical_feasibility_blockers=phys_dim.policy_blockers,
            aesthetic_compatibility_status=aes_dim.status,
            practical_suitability_status=prac_dim.status,
            practical_suitability_blockers=prac_dim.policy_blockers,
            knowledge_eligibility_status=elig_dim.status,
            knowledge_doc_refs=all_rules,
            excluded_material_matches=d3_excl_mats,
            requires_medical_or_optical=p_cand.requires_medical_or_optical,
        )
        personalization_eval = evaluate_personalization(
            combined_input.context_result,
            p_cand,
            wardrobe_items=wardrobe_items,
            saved_look_records=saved_look_records,
            feedback_records=feedback_records,
            wear_records=wear_records,
            discovery_events=discovery_events,
            behavioral_evidence=behavioral_evidence,
            favorite_transitions=favorite_transitions,
            evaluation_time=evaluation_time,
            goal_candidate=d3_goal_candidate,
            knowledge_result=combined_input.knowledge_result,
            requested_palette=candidate.requested_palette,
            dismissed_suggestions=dismissed_suggestions,
            removed_preferences=removed_preferences,
            decision_task=f"{combined_input.decision_task}:personalization",
        )

        request_occasion_suitability = None
        if (
            personal.occasion
            and candidate.source_kind == "ffo_concept"
            and classification == "real"
        ):
            # Use the existing D3 occasion relationship without its preference or
            # budget fallbacks. Only formality contributed to this finding.
            bound_identity = _norm_str(candidate.canonical_id or candidate.subcategory)
            formality_items = tuple(
                item for item in matched_items
                if bound_identity is not None
                and bound_identity in (
                    _norm_str(item.requested_concept), _norm_str(item.identity.canonical_id)
                )
                and item.identity.resolution_kind in ("exact", "equivalent")
                and item.domain == CATEGORY_TO_KNOWLEDGE_DOMAIN[candidate.fashion_category]
                and item.knowledge_source == "ffo_corpus"
                and item.doc_type == "term"
            )
            occasion_result, _ = _evaluate_practical_suitability(
                replace(
                    personal,
                    preferred_occasions=(),
                    request_budget_cap=None,
                    request_budget_currency=None,
                    practical_restrictions=None,
                ),
                candidate,
                formality_items,
            )
            if occasion_result.status == SUPPORTED_FEASIBLE:
                formality_fields = tuple(
                    field for field in occasion_result.consumed_knowledge_fields
                    if field.endswith(".formality") and candidate.occasion != personal.occasion
                )
                request_occasion_suitability = replace(
                    occasion_result,
                    dimension="occasion_suitability",
                    rule_id=formality_fields[0].rsplit(".", 1)[0] if formality_fields else None,
                    consumed_knowledge_fields=formality_fields,
                )

        evaluations.append(
            FashionCandidateEvaluation(
                candidate_id=candidate.candidate_id,
                fashion_category=candidate.fashion_category,
                classification=classification,
                is_synthetic=is_synthetic,
                internal_eligible=internal_eligible,
                customer_eligible=customer_eligible,
                aesthetic_compatibility=aes_dim,
                physical_feasibility=phys_dim,
                personal_preference_alignment=pref_dim,
                practical_suitability=prac_dim,
                evidence_and_uncertainty=ev_dim,
                knowledge_eligibility=elig_dim,
                trace=trace,
                color_evaluation=color_eval,
                garment_evaluation=garment_eval,
                footwear_evaluation=footwear_eval,
                accessory_evaluation=accessory_eval,
                material_evaluation=material_eval,
                outfit_evaluation=outfit_eval,
                aesthetic_evaluation=aesthetic_eval,
                personalization_evaluation=personalization_eval,
                request_occasion_suitability=request_occasion_suitability,
            )
        )

    return FashionEvaluationResult(
        decision_task=combined_input.decision_task,
        personal_input=personal,
        evaluations=tuple(evaluations),
        knowledge_trace_entries=combined_input.knowledge_result.trace,
        unresolved_policies=combined_input.unresolved_policies,
        limitations=combined_input.limitations,
    )
