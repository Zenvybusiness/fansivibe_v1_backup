"""Accessory Intelligence (Module 4 — D3.5).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D3.5):
- Reuses D1 `KnowledgeResolver`, `ProductFfoBridgeResult`, D2.2
  `FacialEvaluationPilotResult` / `FacialEvaluationInputBoundary`, D2.6
  `BodyAppearanceResult`, D3.2 `ColorEvaluationResult`, and D2
  `DimensionEvaluation` / `VALID_DIMENSION_STATUSES`.
- Evaluates canonical accessory identity (`exact`, `equivalent`, `related`,
  `narrower`, `ambiguous`, `unknown`) across eyewear, belts, watches,
  jewellery, bags, headwear, scarves, ties, and related concepts without
  transferring construction or material requirements across non-equivalent
  or narrower mappings (e.g. `tote bag` / `alias-tote-bag` -> `canvas-tote`).
- Separates verified `product` / `wardrobe` / `outfit` attributes from
  `ffo_generic` concept knowledge, `inferred` attributes, and `unknown`
  attributes. Never infers genuine leather, precious metal composition,
  bag capacity, water resistance, UV protection, or physical dimensions
  from category, appearance, or generic FFO descriptions.
- Preserves the M4-8 schema limitation
  (`m4_8_accessory_construction_unrepresentable_in_schema`) when candidate
  construction or physical dimensions are absent.
- Integrates D2.2 Face Intelligence for eyewear while keeping aesthetic frame
  compatibility, physical frame fit, optical suitability, and personal
  preference strictly separate, enforcing APP-01..04 and K11 optical-fit
  restrictions.
- Keeps `reviewed`-only (`rel-belt-complements-trousers`) and `draft`
  (`rule-k11-accessories`, `rule-eyewear-*`, `rule-k12-footwear-accessory-aesthetic`)
  knowledge ineligible unless an applicable `test_only` authorization
  explicitly permits isolated evaluation.
- Never invents rules requiring accessories to match footwear or each other,
  and never treats two independently compatible accessories as proof of
  combined compatibility.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any, Literal

from app.domain.learning_controls import LearningControls
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    GAP_INELIGIBLE_EVIDENCE,
    GAP_MISSING_APPLICABLE_PRINCIPLE,
    GAP_MISSING_CANDIDATE_CONSTRUCTION,
    GAP_MISSING_PERSONAL_INFO,
    GAP_UNRESOLVED_POLICY,
    INELIGIBLE_KNOWLEDGE,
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
    ColorEvaluationResult,
    evaluate_color_preference_alignment,
    resolve_color_identities,
)
from app.domain.services.decision_context import _freeze_value
from app.domain.services.face_evaluation import (
    APP_POLICY_SCOPE,
    FacialEvaluationInputBoundary,
    FacialEvaluationPilotResult,
)
from app.domain.services.ffo_bridge import ProductFfoBridgeResult
from app.domain.services.knowledge_resolver import (
    KnowledgeResolutionResult,
    ResolvedKnowledgeItem,
)
from app.domain.services.material_evaluation import (
    evaluate_material_practical_restrictions,
    resolve_material_composition,
)

# ---------------------------------------------------------------------------
# Constants & Vocabularies
# ---------------------------------------------------------------------------

TERM_LEATHER_BELT_ID = "term-leather-belt"
TERM_SILK_TIE_ID = "term-silk-tie"
TERM_WAYFARER_SUNGLASSES_ID = "term-wayfarer-sunglasses"
TERM_CANVAS_TOTE_ID = "term-canvas-tote"
TERM_LEATHER_BRIEFCASE_ID = "term-leather-briefcase"
TERM_GOLD_HOOPS_ID = "term-gold-hoops"
ALIAS_TOTE_BAG_ID = "alias-tote-bag"

REL_BELT_COMPLEMENTS_TROUSERS_ID = "rel-belt-complements-trousers"
RULE_K11_ACCESSORIES_ID = "rule-k11-accessories"
RULE_K12_ACCESSORY_AESTHETIC_ID = "rule-k12-footwear-accessory-aesthetic"
RULE_EYEWEAR_DISPENSING_FIT_ID = "rule-eyewear-dispensing-fit"
RULE_EYEWEAR_RIM_GEOMETRY_ID = "rule-eyewear-rim-geometry"
RULE_EYEWEAR_RIM_PROMINENCE_ID = "rule-eyewear-rim-prominence"
RULE_EYEWEAR_VISIBLE_BRIDGE_LINES_ID = "rule-eyewear-visible-bridge-lines"

M4_8_ACCESSORY_CONSTRUCTION_LIMITATION = "m4_8_accessory_construction_unrepresentable_in_schema"

ACCESSORY_EVALUATION_DIMENSIONS: tuple[str, ...] = (
    "accessory_identity_resolution",
    "accessory_construction_and_attributes",
    "eyewear_and_face_compatibility",
    "accessory_physical_feasibility",
    "accessory_outfit_compatibility",
    "accessory_practical_and_contextual_suitability",
    "personal_accessory_preference_alignment",
    "knowledge_eligibility",
)

SUPPORTED_ACCESSORY_ATTRIBUTES: tuple[str, ...] = (
    "category",
    "subcategory",
    "accessory_family",
    "construction",
    "shape",
    "size_or_dimensions",
    "material",
    "metal",
    "color",
    "finish",
    "pattern",
    "formality",
    "scale",
    "use_case",
    "functional_characteristics",
)

_NON_EQUIVALENT_MAPPING_KINDS = frozenset(
    {"related", "narrower", "approximate", "ambiguous", "unknown"}
)
_NARROWER_BRIDGE_TERMS: Mapping[str, tuple[str, str]] = {
    "tote bag": ("canvas-tote", "narrower"),
    "tote": ("canvas-tote", "narrower"),
    "belt": ("leather-belt", "narrower"),
    "tie": ("silk-tie", "narrower"),
    "briefcase": ("leather-briefcase", "narrower"),
    "hoops": ("gold-hoops", "narrower"),
}
_OPERATIONAL_SOURCE_KINDS = frozenset({"catalog_product", "wardrobe_item"})

_EYEWEAR_TOKENS = frozenset(
    {
        "eyewear",
        "glasses",
        "sunglasses",
        "eyeglasses",
        "wayfarer",
        "wayfarer-sunglasses",
        "frames",
        "spectacles",
    }
)
_BELT_TOKENS = frozenset({"belt", "leather-belt", "waist-belt"})
_BAG_TOKENS = frozenset({"bag", "tote", "canvas-tote", "briefcase", "leather-briefcase", "handbag", "backpack", "clutch"})
_WATCH_TOKENS = frozenset({"watch", "wristwatch", "timepiece"})
_JEWELLERY_TOKENS = frozenset({"jewelry", "jewellery", "hoops", "gold-hoops", "earrings", "necklace", "bracelet", "ring"})
_HEADWEAR_TOKENS = frozenset({"headwear", "hat", "cap", "beanie"})
_SCARF_TOKENS = frozenset({"scarf", "scarves"})

_TROUSER_CONCEPTS = frozenset(
    {"pleated-trousers", "trousers", "chinos", "slacks", "tailored-trousers"}
)

_PRACTICAL_CAPABILITY_KEYS = (
    ("water_resistant_required", "water_resistant", "candidate_water_resistance_unverified"),
    ("waterproof_required", "waterproof", "candidate_waterproof_unverified"),
    ("uv_protection_required", "uv_protection", "candidate_uv_protection_unverified"),
    ("laptop_fit_required", "laptop_fit", "candidate_laptop_fit_unverified"),
    ("adjustable_required", "adjustable", "candidate_adjustability_unverified"),
    ("hypoallergenic_required", "hypoallergenic", "candidate_hypoallergenic_unverified"),
)

_MEDICAL_OR_OPTICAL_KEYS = frozenset(
    {
        "medical_support_required",
        "prescription_required",
        "optical_fit_required",
        "optical_suitability_required",
        "medical_eyewear_required",
    }
)


def _norm(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def _norm_key(value: object) -> str | None:
    norm = _norm(value)
    if norm is None:
        return None
    return norm.replace("-", "_").replace(" ", "_")


def _norm_seq(value: object) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        v = _norm(value)
        return (v,) if v else ()
    if isinstance(value, Sequence):
        out: list[str] = []
        for item in value:
            v = _norm(item)
            if v and v not in out:
                out.append(v)
        return tuple(out)
    return ()


def _is_eyewear_candidate(
    *,
    canonical_id: str | None,
    category: str | None,
    subcategory: str | None,
    accessory_family: str | None,
    frame_shape: str | None,
) -> bool:
    if frame_shape:
        return True
    for val in (canonical_id, category, subcategory, accessory_family):
        n = _norm(val)
        if n and any(tok in n for tok in _EYEWEAR_TOKENS):
            return True
    return False


def _infer_family_from_tokens(
    *,
    canonical_id: str | None,
    category: str | None,
    subcategory: str | None,
    entity_kind: str | None,
) -> str | None:
    for val in (canonical_id, subcategory, category, entity_kind):
        n = _norm(val)
        if not n:
            continue
        if any(t in n for t in _EYEWEAR_TOKENS):
            return "eyewear"
        if any(t in n for t in _BELT_TOKENS):
            return "belt"
        if any(t in n for t in _BAG_TOKENS):
            return "bag"
        if any(t in n for t in _WATCH_TOKENS):
            return "watch"
        if any(t in n for t in _JEWELLERY_TOKENS):
            return "jewellery"
        if any(t in n for t in _HEADWEAR_TOKENS):
            return "headwear"
        if any(t in n for t in _SCARF_TOKENS):
            return "scarf"
        if "tie" in n:
            return "tie"
    return None


# ---------------------------------------------------------------------------
# Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AccessoryAttributeState:
    """Resolved provenance-preserving state for one accessory attribute."""

    attribute_name: str
    raw_value: Any
    normalized_value: str | tuple[str, ...] | Mapping[str, Any] | bool | float | None
    source: Literal["product", "wardrobe", "outfit", "ffo_generic", "inferred", "unknown"]
    verified_for_candidate: bool
    generic_ffo_value: str | tuple[str, ...] | None = None
    conflict: bool = False
    conflict_detail: str | None = None
    doc_id: str | None = None
    eligibility_status: str | None = None


@dataclass(frozen=True)
class AccessoryIdentityEvaluation:
    """Resolved canonical accessory identity and mapping-restriction state."""

    raw_query: str | None
    canonical_id: str | None
    entity_kind: str | None
    accessory_family: str | None
    resolution_kind: str
    mapping_restricted: bool
    doc_id: str | None
    lifecycle_status: str | None
    eligible: bool
    customer_eligible: bool
    internal_inspection_allowed: bool
    eligibility_reason: str | None
    is_test_only: bool


@dataclass(frozen=True)
class AccessoryEvaluationResult:
    """Non-scored, dimension-separated Accessory Intelligence output (D3.5)."""

    candidate_id: str
    classification: str
    internal_eligible: bool
    customer_eligible: bool
    identity_evaluation: AccessoryIdentityEvaluation
    attribute_states: Mapping[str, AccessoryAttributeState]
    accessory_identity_resolution: DimensionEvaluation
    accessory_construction_and_attributes: DimensionEvaluation
    eyewear_and_face_compatibility: DimensionEvaluation
    accessory_physical_feasibility: DimensionEvaluation
    accessory_outfit_compatibility: DimensionEvaluation
    accessory_practical_and_contextual_suitability: DimensionEvaluation
    personal_accessory_preference_alignment: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    color_evaluation: ColorEvaluationResult | None
    consumed_rules: tuple[str, ...]
    d2_connections_used: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "attribute_states", _freeze_value(self.attribute_states))

    def as_dimension_map(self) -> Mapping[str, DimensionEvaluation]:
        return MappingProxyType(
            {
                "accessory_identity_resolution": self.accessory_identity_resolution,
                "accessory_construction_and_attributes": self.accessory_construction_and_attributes,
                "eyewear_and_face_compatibility": self.eyewear_and_face_compatibility,
                "accessory_physical_feasibility": self.accessory_physical_feasibility,
                "accessory_outfit_compatibility": self.accessory_outfit_compatibility,
                "accessory_practical_and_contextual_suitability": self.accessory_practical_and_contextual_suitability,
                "personal_accessory_preference_alignment": self.personal_accessory_preference_alignment,
                "knowledge_eligibility": self.knowledge_eligibility,
            }
        )


# ---------------------------------------------------------------------------
# 1. Accessory Identity Resolution
# ---------------------------------------------------------------------------


def resolve_accessory_identity(
    *,
    canonical_id: str | None,
    category: str | None,
    subcategory: str | None,
    accessory_family: str | None,
    knowledge_concept_queries: Sequence[str],
    matched_items: Sequence[ResolvedKnowledgeItem],
    ffo_bridge_result: ProductFfoBridgeResult | None = None,
) -> tuple[AccessoryIdentityEvaluation, DimensionEvaluation, tuple[str, ...]]:
    """Resolve canonical accessory identity and enforce non-exact mapping boundaries."""
    raw_query = (
        canonical_id
        or subcategory
        or (knowledge_concept_queries[0] if knowledge_concept_queries else None)
    )
    acc_items = [
        item
        for item in matched_items
        if item.domain in ("accessory", "bag", "jewelry")
        or item.identity.entity_kind in ("accessory", "bag", "jewelry")
    ]

    bridge_restricted = False
    bridge_kind: str | None = None
    if ffo_bridge_result is not None:
        for kind in ("accessory", "bag", "jewelry"):
            mappings = ffo_bridge_result.concepts_for_kind(kind)
            if mappings:
                bridge_kind = mappings[0].mapping_kind
                if bridge_kind in _NON_EQUIVALENT_MAPPING_KINDS:
                    bridge_restricted = True
                break

    # Detect narrower generic label -> specific material canonical term
    norm_raw = _norm(subcategory or canonical_id or "")
    narrower_override = _NARROWER_BRIDGE_TERMS.get(norm_raw or "")
    if narrower_override is not None:
        bridge_restricted = True
        bridge_kind = narrower_override[1]

    resolved_family = _norm(accessory_family) or _infer_family_from_tokens(
        canonical_id=canonical_id,
        category=category,
        subcategory=subcategory,
        entity_kind=acc_items[0].identity.entity_kind if acc_items else None,
    )

    if not acc_items:
        ident = AccessoryIdentityEvaluation(
            raw_query=raw_query,
            canonical_id=canonical_id,
            entity_kind="accessory" if canonical_id else None,
            accessory_family=resolved_family,
            resolution_kind=bridge_kind or "unknown",
            mapping_restricted=True,
            doc_id=None,
            lifecycle_status=None,
            eligible=False,
            customer_eligible=False,
            internal_inspection_allowed=False,
            eligibility_reason="accessory_concept_not_resolved",
            is_test_only=False,
        )
        dim = DimensionEvaluation(
            dimension="accessory_identity_resolution",
            status=UNKNOWN,
            missing_candidate_fields=("accessory_identity",),
            reasons=("accessory_identity_unresolved",),
        )
        return ident, dim, ()

    primary = next(
        (
            it
            for it in acc_items
            if it.resolution_status == "resolved"
            and it.doc_type in ("term", "alias")
            and it.identity.resolution_kind in ("exact", "equivalent")
        ),
        acc_items[0],
    )
    res_kind = primary.identity.resolution_kind
    if primary.doc_id == ALIAS_TOTE_BAG_ID or (
        narrower_override is not None
        and primary.identity.canonical_id == narrower_override[0]
        and norm_raw in _NARROWER_BRIDGE_TERMS
    ):
        res_kind = "narrower"
        bridge_restricted = True
    elif bridge_kind in _NON_EQUIVALENT_MAPPING_KINDS and res_kind in ("exact", "equivalent"):
        res_kind = bridge_kind

    mapping_restricted = bridge_restricted or (res_kind in _NON_EQUIVALENT_MAPPING_KINDS)
    is_test_only = "test_only_isolated_trust" in primary.eligibility.restrictions
    eligible = bool(primary.eligibility.eligible and primary.eligibility.internal_inspection_allowed)

    ident = AccessoryIdentityEvaluation(
        raw_query=raw_query,
        canonical_id=primary.identity.canonical_id or canonical_id,
        entity_kind=primary.identity.entity_kind,
        accessory_family=resolved_family,
        resolution_kind=res_kind,
        mapping_restricted=mapping_restricted,
        doc_id=primary.doc_id,
        lifecycle_status=primary.lifecycle_status,
        eligible=eligible,
        customer_eligible=bool(primary.eligibility.customer_eligible),
        internal_inspection_allowed=bool(primary.eligibility.internal_inspection_allowed),
        eligibility_reason=primary.eligibility.reason,
        is_test_only=is_test_only,
    )

    if res_kind in ("unknown", "ambiguous"):
        dim = DimensionEvaluation(
            dimension="accessory_identity_resolution",
            status=UNKNOWN,
            rule_id=primary.doc_id,
            missing_candidate_fields=("accessory_identity",),
            reasons=(f"accessory_identity_{res_kind}",),
        )
        return ident, dim, ()

    if not eligible:
        dim = DimensionEvaluation(
            dimension="accessory_identity_resolution",
            status=INELIGIBLE_KNOWLEDGE,
            rule_id=primary.doc_id,
            policy_blockers=(primary.eligibility.reason,) if primary.eligibility.reason else (),
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )
        return ident, dim, ()

    reasons = [f"accessory_identity_{res_kind}"]
    if mapping_restricted:
        reasons.append("non_exact_mapping_attribute_transfer_restricted")
    dim = DimensionEvaluation(
        dimension="accessory_identity_resolution",
        status=SUPPORTED_FEASIBLE,
        rule_id=primary.doc_id,
        consumed_knowledge_fields=(
            (f"{primary.doc_id}.canonical_id",) if primary.doc_id else ()
        ),
        reasons=tuple(reasons),
        evidence_notes=(
            ("narrower_tote_bag_to_canvas_tote_semantics_preserved",)
            if primary.identity.canonical_id == "canvas-tote" and res_kind == "narrower"
            else ()
        ),
    )
    return ident, dim, ((primary.doc_id,) if primary.doc_id else ())


# ---------------------------------------------------------------------------
# 2. Candidate Attribute Resolution (Provenance-Preserving)
# ---------------------------------------------------------------------------


def resolve_accessory_attributes(
    *,
    source_kind: str,
    candidate_attrs: Mapping[str, Any],
    identity_eval: AccessoryIdentityEvaluation,
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[dict[str, AccessoryAttributeState], DimensionEvaluation, tuple[str, ...]]:
    """Resolve accessory attributes while separating candidate evidence from generic FFO."""
    cand_source: Literal["product", "wardrobe", "outfit", "ffo_generic", "unknown"] = (
        "product"
        if source_kind == "catalog_product"
        else ("wardrobe" if source_kind == "wardrobe_item" else "outfit")
    )
    is_operational = source_kind in _OPERATIONAL_SOURCE_KINDS

    eligible_term = next(
        (
            it
            for it in matched_items
            if it.domain in ("accessory", "bag", "jewelry")
            and it.doc_type in ("term", "alias")
            and it.eligibility.eligible
            and it.eligibility.internal_inspection_allowed
        ),
        None,
    )
    ffo_attrs = eligible_term.attributes if eligible_term is not None else {}

    states: dict[str, AccessoryAttributeState] = {}
    conflicts: list[str] = []
    missing_fields: list[str] = []
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []

    for attr in SUPPORTED_ACCESSORY_ATTRIBUTES:
        raw_cand = candidate_attrs.get(attr)
        if attr == "construction":
            norm_cand = _norm_seq(raw_cand)
            has_cand = bool(norm_cand)
        elif attr in ("size_or_dimensions", "functional_characteristics"):
            norm_cand = dict(raw_cand) if isinstance(raw_cand, Mapping) and raw_cand else None
            has_cand = norm_cand is not None
        else:
            norm_cand = _norm(raw_cand)
            has_cand = norm_cand is not None

        raw_ffo = ffo_attrs.get(attr)
        norm_ffo = (
            _norm_seq(raw_ffo)
            if attr == "construction"
            else (_norm(raw_ffo) if isinstance(raw_ffo, str) else None)
        )

        if has_cand:
            conflict = False
            conflict_detail = None
            if (
                norm_ffo
                and isinstance(norm_cand, str)
                and isinstance(norm_ffo, str)
                and norm_cand != norm_ffo
                and not identity_eval.mapping_restricted
                and attr in ("material", "metal", "formality")
            ):
                conflict = True
                conflict_detail = (
                    f"candidate_{attr}={norm_cand}_differs_from_ffo_{norm_ffo}"
                )
                conflicts.append(conflict_detail)
            states[attr] = AccessoryAttributeState(
                attribute_name=attr,
                raw_value=raw_cand,
                normalized_value=norm_cand,
                source=cand_source,
                verified_for_candidate=True,
                generic_ffo_value=norm_ffo if isinstance(norm_ffo, (str, tuple)) else None,
                conflict=conflict,
                conflict_detail=conflict_detail,
                doc_id=eligible_term.doc_id if conflict and eligible_term else None,
            )
            continue

        # Candidate attribute is missing:
        # Never promote generic FFO material/metal/use_case/formality to verified
        # product/wardrobe attributes, and never transfer across narrower/related mappings.
        if (
            norm_ffo
            and eligible_term is not None
            and not is_operational
            and not identity_eval.mapping_restricted
            and attr in ("subcategory", "formality", "use_case", "scale")
        ):
            states[attr] = AccessoryAttributeState(
                attribute_name=attr,
                raw_value=raw_ffo,
                normalized_value=norm_ffo,
                source="ffo_generic",
                verified_for_candidate=True,
                generic_ffo_value=norm_ffo if isinstance(norm_ffo, (str, tuple)) else None,
                doc_id=eligible_term.doc_id,
                eligibility_status=eligible_term.lifecycle_status,
            )
            consumed_knowledge.append(f"{eligible_term.doc_id}.{attr}")
            if eligible_term.doc_id and eligible_term.doc_id not in consumed_rules:
                consumed_rules.append(eligible_term.doc_id)
        elif norm_ffo and eligible_term is not None:
            states[attr] = AccessoryAttributeState(
                attribute_name=attr,
                raw_value=None,
                normalized_value=None,
                source="unknown",
                verified_for_candidate=False,
                generic_ffo_value=norm_ffo if isinstance(norm_ffo, (str, tuple)) else None,
                doc_id=eligible_term.doc_id,
                eligibility_status=eligible_term.lifecycle_status,
            )
            if attr in ("material", "metal", "construction", "size_or_dimensions"):
                missing_fields.append(attr)
        else:
            states[attr] = AccessoryAttributeState(
                attribute_name=attr,
                raw_value=None,
                normalized_value=None,
                source="unknown",
                verified_for_candidate=False,
            )
            if attr in ("material", "construction", "size_or_dimensions"):
                missing_fields.append(attr)

    has_construction = states["construction"].verified_for_candidate
    has_any_verified = any(s.verified_for_candidate for s in states.values())

    if conflicts:
        dim = DimensionEvaluation(
            dimension="accessory_construction_and_attributes",
            status=CONFLICTING_INFORMATION,
            consumed_knowledge_fields=tuple(consumed_knowledge),
            missing_candidate_fields=tuple(missing_fields),
            reasons=tuple(conflicts),
            evidence_notes=("candidate_attributes_take_precedence_over_generic_ffo",),
        )
    elif not has_construction and not has_any_verified:
        dim = DimensionEvaluation(
            dimension="accessory_construction_and_attributes",
            status=UNKNOWN,
            missing_candidate_fields=tuple(dict.fromkeys(["construction", *missing_fields])),
            policy_blockers=(M4_8_ACCESSORY_CONSTRUCTION_LIMITATION,),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )
    elif not has_construction:
        dim = DimensionEvaluation(
            dimension="accessory_construction_and_attributes",
            status=SUPPORTED_FEASIBLE,
            consumed_knowledge_fields=tuple(consumed_knowledge),
            missing_candidate_fields=("construction",),
            policy_blockers=(M4_8_ACCESSORY_CONSTRUCTION_LIMITATION,),
            reasons=("partial_candidate_attributes_verified_construction_missing",),
            evidence_notes=(
                "generic_ffo_material_and_metal_not_promoted_to_verified_candidate",
            ),
        )
    else:
        dim = DimensionEvaluation(
            dimension="accessory_construction_and_attributes",
            status=SUPPORTED_FEASIBLE,
            consumed_knowledge_fields=tuple(consumed_knowledge),
            missing_candidate_fields=tuple(missing_fields),
            reasons=("verified_accessory_construction_and_attributes",),
        )

    return states, dim, tuple(consumed_rules)


# ---------------------------------------------------------------------------
# 3. Eyewear and Face Intelligence (D2.2 Reuse)
# ---------------------------------------------------------------------------


def evaluate_eyewear_and_face_compatibility(
    *,
    is_eyewear: bool,
    frame_shape: str | None,
    frame_construction: str | None,
    optical_prescription_requested: bool,
    practical_restrictions: str | None,
    face_evaluation: FacialEvaluationPilotResult | None,
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[DimensionEvaluation, tuple[str, ...], tuple[str, ...]]:
    """Evaluate eyewear aesthetic compatibility separately from physical/optical fit."""
    if not is_eyewear:
        return (
            DimensionEvaluation(
                dimension="eyewear_and_face_compatibility",
                status=NOT_EVALUATED,
                reasons=("candidate_is_not_eyewear",),
            ),
            (),
            (),
        )

    norm_restr = _norm_key(practical_restrictions) or ""
    if optical_prescription_requested or any(k in norm_restr for k in _MEDICAL_OR_OPTICAL_KEYS):
        return (
            DimensionEvaluation(
                dimension="eyewear_and_face_compatibility",
                status=POLICY_BLOCKED,
                consumed_personal_fields=(
                    ("lifestyle.practical_restrictions",)
                    if practical_restrictions
                    else ()
                ),
                policy_blockers=(
                    "optical_suitability_out_of_scope",
                    "k11_eyewear_dispensing_fit_policy",
                ),
                reasons=(
                    GAP_UNRESOLVED_POLICY,
                    "prescription_and_optical_suitability_outside_approved_scope",
                ),
            ),
            (),
            (),
        )

    d2_used: list[str] = []
    consumed_personal: list[str] = []
    missing_personal: list[str] = []

    if face_evaluation is None:
        missing_personal.append("appearance.face")
        return (
            DimensionEvaluation(
                dimension="eyewear_and_face_compatibility",
                status=UNKNOWN,
                missing_personal_fields=tuple(missing_personal),
                policy_blockers=("APP-01", "APP-02", "APP-03", "APP-04"),
                reasons=(GAP_MISSING_PERSONAL_INFO, "d2_2_face_evaluation_not_provided"),
            ),
            (),
            (),
        )

    d2_used.append("d2_2_face_evaluation.facial_input")
    fb: FacialEvaluationInputBoundary = face_evaluation.facial_input
    face_shape_state = fb.fields.get("face_shape")
    if face_shape_state is not None and face_shape_state.normalized_value:
        consumed_personal.append("appearance.face.face_shape")
    else:
        missing_personal.append("appearance.face.face_shape")

    # Check if any eyewear rule was matched in knowledge items
    eyewear_rules = [
        it
        for it in matched_items
        if it.doc_id in (
            RULE_EYEWEAR_DISPENSING_FIT_ID,
            RULE_EYEWEAR_RIM_GEOMETRY_ID,
            RULE_EYEWEAR_RIM_PROMINENCE_ID,
            RULE_EYEWEAR_VISIBLE_BRIDGE_LINES_ID,
        )
    ]

    if eyewear_rules:
        eligible_rules = [
            r for r in eyewear_rules
            if r.eligibility.eligible and r.eligibility.internal_inspection_allowed
        ]
        if not eligible_rules:
            first = eyewear_rules[0]
            return (
                DimensionEvaluation(
                    dimension="eyewear_and_face_compatibility",
                    status=INELIGIBLE_KNOWLEDGE,
                    rule_id=first.doc_id,
                    consumed_personal_fields=tuple(consumed_personal),
                    missing_personal_fields=tuple(missing_personal),
                    policy_blockers=(
                        first.eligibility.reason or "eyewear_rule_ineligible",
                        "APP-01",
                        "APP-02",
                        "APP-03",
                        "APP-04",
                    ),
                    reasons=(GAP_INELIGIBLE_EVIDENCE,),
                ),
                (),
                tuple(d2_used),
            )

    # Even with face_shape + frame_shape present, there are zero published
    # face-shape-to-eyewear-frame rules in FFO; never invent universal rules
    # or infer frame dimensions from experimental APP-03 ratios.
    missing_cand: list[str] = []
    if not frame_shape:
        missing_cand.append("frame_shape")
    if not frame_construction:
        missing_cand.append("frame_construction")

    return (
        DimensionEvaluation(
            dimension="eyewear_and_face_compatibility",
            status=UNSUPPORTED_KNOWLEDGE,
            consumed_personal_fields=tuple(consumed_personal),
            missing_personal_fields=tuple(missing_personal),
            missing_candidate_fields=tuple(missing_cand),
            policy_blockers=("APP-01", "APP-02", "APP-03", "APP-04"),
            reasons=(
                GAP_MISSING_APPLICABLE_PRINCIPLE,
                "no_published_face_shape_to_eyewear_frame_rule",
            ),
            evidence_notes=(
                "experimental_facial_proportions_not_used_for_frame_dimensions",
                "aesthetic_compatibility_kept_separate_from_physical_and_optical_fit",
            ),
        ),
        (),
        tuple(d2_used),
    )


# ---------------------------------------------------------------------------
# 4. Physical Feasibility (M4-8, POL-14, Optical/Medical Boundaries)
# ---------------------------------------------------------------------------


def evaluate_accessory_physical_feasibility(
    *,
    accessory_family: str | None,
    is_eyewear: bool,
    attribute_states: Mapping[str, AccessoryAttributeState],
    accessory_dimensions: Mapping[str, Any],
    bag_capacity_liters: float | None,
    adjustable: bool | None,
    optical_prescription_requested: bool,
    practical_restrictions: str | None,
    clothing_sizes: Sequence[Mapping[str, Any]],
    body_evaluation: BodyAppearanceResult | None,
    is_synthetic: bool = False,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate physical dimensions/capacity/adjustability without inferring from body/clothing sizes."""
    norm_restr = _norm_key(practical_restrictions) or ""
    if optical_prescription_requested or any(k in norm_restr for k in _MEDICAL_OR_OPTICAL_KEYS):
        return (
            DimensionEvaluation(
                dimension="accessory_physical_feasibility",
                status=POLICY_BLOCKED,
                consumed_personal_fields=(
                    ("lifestyle.practical_restrictions",)
                    if practical_restrictions
                    else ()
                ),
                policy_blockers=("medical_or_optical_suitability_out_of_scope",),
                reasons=(
                    GAP_UNRESOLVED_POLICY,
                    "optical_and_medical_fit_outside_approved_scope",
                ),
            ),
            (),
        )

    d2_used: list[str] = []
    if body_evaluation is not None:
        d2_used.append("d2_6_body_evaluation.non_inference_boundary")

    has_dims = bool(accessory_dimensions) or attribute_states["size_or_dimensions"].verified_for_candidate
    has_capacity = bag_capacity_liters is not None
    has_adjustable = adjustable is True

    if not has_dims and not has_capacity and not has_adjustable:
        notes = [
            "accessory_fit_not_inferred_from_body_shape_or_clothing_sizes",
        ]
        if clothing_sizes:
            notes.append("generic_clothing_sizes_not_used_for_accessory_fit")
        return (
            DimensionEvaluation(
                dimension="accessory_physical_feasibility",
                status=UNSUPPORTED_KNOWLEDGE,
                missing_candidate_fields=("size_or_dimensions", "construction"),
                policy_blockers=(
                    M4_8_ACCESSORY_CONSTRUCTION_LIMITATION,
                    "POL-14",
                ),
                reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
                evidence_notes=tuple(notes),
            ),
            tuple(d2_used),
        )

    # Even when candidate dimensions or capacity exist, personal measurements
    # (wrist circumference, waist belt size, head circumference, bridge/temple fit)
    # are not available in User Model -> cannot confirm personal physical fit.
    if has_adjustable and not has_dims and not is_eyewear:
        return (
            DimensionEvaluation(
                dimension="accessory_physical_feasibility",
                status=SUPPORTED_FEASIBLE if is_synthetic else UNKNOWN,
                is_synthetic=is_synthetic,
                missing_personal_fields=("accessory_personal_measurements",),
                policy_blockers=("POL-14",) if not is_synthetic else (),
                reasons=(
                    ("adjustable_construction_verified",)
                    if is_synthetic
                    else ("adjustable_construction_verified_personal_fit_unverified",)
                ),
            ),
            tuple(d2_used),
        )

    return (
        DimensionEvaluation(
            dimension="accessory_physical_feasibility",
            status=UNKNOWN,
            missing_personal_fields=("accessory_personal_measurements",),
            policy_blockers=("POL-14",),
            reasons=(GAP_MISSING_PERSONAL_INFO, "personal_accessory_fit_measurements_missing"),
            evidence_notes=("candidate_dimensions_recorded_without_inventing_personal_fit",),
        ),
        tuple(d2_used),
    )


# ---------------------------------------------------------------------------
# 5. Accessory & Outfit Compatibility (D3.2-D3.4 + Published FFO)
# ---------------------------------------------------------------------------


def evaluate_accessory_outfit_compatibility(
    *,
    identity_eval: AccessoryIdentityEvaluation,
    attribute_states: Mapping[str, AccessoryAttributeState],
    matched_items: Sequence[ResolvedKnowledgeItem],
    color_evaluation: ColorEvaluationResult | None,
    bottom_concept: str | None,
    top_concept: str | None,
    footwear_concept: str | None,
    companion_accessory_ids: Sequence[str],
    candidate_aesthetic: str | None,
    occasion: str | None,
    preferred_occasions: tuple[str, ...],
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate accessory-to-outfit compatibility using eligible FFO knowledge & D3.2."""
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []
    reasons: list[str] = []
    evidence_notes: list[str] = []

    if companion_accessory_ids:
        evidence_notes.append(
            "independent_accessory_compatibility_does_not_prove_combined_accessory_compatibility"
        )

    # 1. Check relationship items (e.g. rel-belt-complements-trousers)
    rel_items = [
        it
        for it in matched_items
        if it.doc_type == "relationship"
        or it.doc_id == REL_BELT_COMPLEMENTS_TROUSERS_ID
    ]
    norm_bottom = _norm(bottom_concept)
    if rel_items:
        for rel in rel_items:
            if rel.doc_id == REL_BELT_COMPLEMENTS_TROUSERS_ID:
                if not (rel.eligibility.eligible and rel.eligibility.internal_inspection_allowed):
                    return (
                        DimensionEvaluation(
                            dimension="accessory_outfit_compatibility",
                            status=INELIGIBLE_KNOWLEDGE,
                            rule_id=rel.doc_id,
                            policy_blockers=(
                                (rel.eligibility.reason,) if rel.eligibility.reason else ()
                            ),
                            reasons=(GAP_INELIGIBLE_EVIDENCE,),
                            evidence_notes=tuple(evidence_notes),
                        ),
                        (),
                    )
                if norm_bottom in _TROUSER_CONCEPTS:
                    consumed_knowledge.append(f"{rel.doc_id}.COMPLEMENTS")
                    consumed_rules.append(rel.doc_id)
                    return (
                        DimensionEvaluation(
                            dimension="accessory_outfit_compatibility",
                            status=SUPPORTED_COMPATIBLE,
                            rule_id=rel.doc_id,
                            consumed_knowledge_fields=tuple(consumed_knowledge),
                            reasons=("belt_complements_pleated_trousers",),
                            evidence_notes=tuple(evidence_notes),
                        ),
                        tuple(consumed_rules),
                    )

    # 2. Published use_case / formality compatibility (e.g., term-leather-briefcase work,
    #    term-canvas-tote casual, term-silk-tie formal, term-leather-belt tailored outfits)
    formality_state = attribute_states.get("formality")
    use_case_state = attribute_states.get("use_case")
    cand_formality = (
        formality_state.normalized_value
        if formality_state and isinstance(formality_state.normalized_value, str)
        else None
    )
    cand_use_case = (
        use_case_state.normalized_value
        if use_case_state and isinstance(use_case_state.normalized_value, str)
        else None
    )
    target_occ = _norm(occasion) or (preferred_occasions[0] if preferred_occasions else None)

    if cand_formality and target_occ:
        if cand_formality == "formal" and target_occ in ("casual", "gym", "beach"):
            if formality_state and formality_state.doc_id:
                consumed_knowledge.append(f"{formality_state.doc_id}.formality")
                consumed_rules.append(formality_state.doc_id)
            return (
                DimensionEvaluation(
                    dimension="accessory_outfit_compatibility",
                    status=SUPPORTED_INCOMPATIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=("request.occasion",),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=(f"accessory_formality_{cand_formality}_mismatch_{target_occ}",),
                    evidence_notes=tuple(evidence_notes),
                ),
                tuple(consumed_rules),
            )
        if cand_formality in ("casual", "business", "formal") and (
            cand_formality == target_occ
            or (cand_formality == "business" and target_occ in ("work", "office", "business"))
            or (cand_formality == "formal" and target_occ in ("formal", "wedding", "gala"))
        ):
            if formality_state and formality_state.doc_id:
                consumed_knowledge.append(f"{formality_state.doc_id}.formality")
                consumed_rules.append(formality_state.doc_id)
            reasons.append("accessory_formality_aligned_with_occasion")

    if cand_use_case and target_occ and cand_use_case == target_occ:
        if use_case_state and use_case_state.doc_id:
            consumed_knowledge.append(f"{use_case_state.doc_id}.use_case")
            if use_case_state.doc_id not in consumed_rules:
                consumed_rules.append(use_case_state.doc_id)
        reasons.append("accessory_use_case_aligned_with_occasion")

    # 3. Color compatibility via D3.2
    if color_evaluation is not None:
        c_compat = color_evaluation.outfit_color_compatibility
        if c_compat.status in (SUPPORTED_COMPATIBLE, SUPPORTED_INCOMPATIBLE):
            consumed_knowledge.extend(c_compat.consumed_knowledge_fields)
            consumed_rules.extend(color_evaluation.consumed_rules)
            return (
                DimensionEvaluation(
                    dimension="accessory_outfit_compatibility",
                    status=c_compat.status,
                    rule_id=c_compat.rule_id,
                    consumed_personal_fields=c_compat.consumed_personal_fields,
                    consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
                    reasons=tuple(dict.fromkeys([*reasons, *c_compat.reasons])),
                    evidence_notes=tuple(evidence_notes),
                ),
                tuple(dict.fromkeys(consumed_rules)),
            )

    if reasons:
        return (
            DimensionEvaluation(
                dimension="accessory_outfit_compatibility",
                status=SUPPORTED_COMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=("request.occasion",) if target_occ else (),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
                reasons=tuple(reasons),
                evidence_notes=tuple(evidence_notes),
            ),
            tuple(dict.fromkeys(consumed_rules)),
        )

    # Check if an ineligible aesthetic/K11 accessory rule was queried
    inelig_rule = next(
        (
            it
            for it in matched_items
            if it.doc_type == "rule"
            and not (it.eligibility.eligible and it.eligibility.internal_inspection_allowed)
        ),
        None,
    )
    if inelig_rule is not None:
        return (
            DimensionEvaluation(
                dimension="accessory_outfit_compatibility",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=inelig_rule.doc_id,
                policy_blockers=(
                    (inelig_rule.eligibility.reason,) if inelig_rule.eligibility.reason else ()
                ),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
                evidence_notes=tuple(evidence_notes),
            ),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="accessory_outfit_compatibility",
            status=UNKNOWN,
            reasons=("no_eligible_accessory_outfit_compatibility_rule",),
            evidence_notes=tuple(evidence_notes),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# 6. Practical & Contextual Suitability
# ---------------------------------------------------------------------------


def evaluate_accessory_practical_suitability(
    *,
    attribute_states: Mapping[str, AccessoryAttributeState],
    functional_characteristics: Mapping[str, Any],
    bag_capacity_liters: float | None,
    adjustable: bool | None,
    practical_restrictions: str | None,
    occasion: str | None,
    preferred_occasions: tuple[str, ...],
    candidate_occasion: str | None,
    request_budget_cap: float | None,
    request_budget_currency: str | None,
    candidate_price: float | None,
    candidate_currency: str | None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate budget, verified material restrictions, verified capabilities, and occasion."""
    consumed_personal: list[str] = []
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []

    if request_budget_cap is not None and candidate_price is not None:
        consumed_personal.append("request.request_budget_cap")
        norm_req_curr = _norm(request_budget_currency)
        norm_cand_curr = _norm(candidate_currency)
        if norm_req_curr and norm_cand_curr and norm_req_curr != norm_cand_curr:
            return (
                DimensionEvaluation(
                    dimension="accessory_practical_and_contextual_suitability",
                    status=CONFLICTING_INFORMATION,
                    consumed_personal_fields=(
                        "request.request_budget_cap",
                        "request.request_budget_currency",
                    ),
                    reasons=("budget_currency_mismatch",),
                ),
                (),
            )
        if candidate_price > request_budget_cap:
            return (
                DimensionEvaluation(
                    dimension="accessory_practical_and_contextual_suitability",
                    status=SUPPORTED_INCOMPATIBLE,
                    consumed_personal_fields=("request.request_budget_cap",),
                    reasons=("exceeds_request_budget_cap",),
                ),
                (),
            )

    norm_restr = _norm_key(practical_restrictions) or ""

    # Medical / optical suitability is outside approved scope
    if any(k in norm_restr for k in _MEDICAL_OR_OPTICAL_KEYS):
        consumed_personal.append("lifestyle.practical_restrictions")
        return (
            DimensionEvaluation(
                dimension="accessory_practical_and_contextual_suitability",
                status=POLICY_BLOCKED,
                consumed_personal_fields=tuple(consumed_personal),
                policy_blockers=("medical_or_optical_suitability_out_of_scope",),
                reasons=(GAP_UNRESOLVED_POLICY, "medical_or_optical_outside_approved_scope"),
            ),
            (),
        )

    # Verified material/metal restrictions via shared material evaluator (never promote generic FFO material/metal)
    cand_mats: list[str] = []
    generic_ffo: list[tuple[str, str | None]] = []
    for mat_key in ("material", "metal"):
        st = attribute_states.get(mat_key)
        if st is None:
            continue
        if st.generic_ffo_value is not None:
            generic_ffo.append((str(st.generic_ffo_value), st.doc_id))
        if st.verified_for_candidate and isinstance(st.normalized_value, str):
            cand_mats.append(st.normalized_value)
            if st.source == "ffo_generic" and st.doc_id:
                consumed_knowledge.append(f"{st.doc_id}.{mat_key}")
                if st.doc_id not in consumed_rules:
                    consumed_rules.append(st.doc_id)

    comp_state = resolve_material_composition(
        source_kind="catalog_product" if cand_mats else "unknown",
        candidate_materials=tuple(cand_mats),
        generic_ffo_materials=tuple(generic_ffo),
    )
    restr_dim, restr_rules = evaluate_material_practical_restrictions(
        dimension="accessory_practical_and_contextual_suitability",
        composition_state=comp_state,
        practical_restrictions=practical_restrictions,
    )
    if restr_dim is not None:
        if restr_dim.rule_id is None and consumed_rules:
            restr_dim = DimensionEvaluation(
                dimension=restr_dim.dimension,
                status=restr_dim.status,
                rule_id=consumed_rules[0],
                is_synthetic=restr_dim.is_synthetic,
                consumed_personal_fields=restr_dim.consumed_personal_fields,
                consumed_knowledge_fields=tuple(dict.fromkeys([*consumed_knowledge, *restr_dim.consumed_knowledge_fields])),
                missing_personal_fields=restr_dim.missing_personal_fields,
                missing_candidate_fields=restr_dim.missing_candidate_fields,
                policy_blockers=restr_dim.policy_blockers,
                reasons=restr_dim.reasons,
                evidence_notes=restr_dim.evidence_notes,
            )
        return restr_dim, tuple(dict.fromkeys([*consumed_rules, *restr_rules]))

    # Practical capabilities (never assume from category or appearance)
    merged_features = dict(functional_characteristics)
    if adjustable is not None and "adjustable" not in merged_features:
        merged_features["adjustable"] = adjustable

    for restr_key, feat_key, missing_reason in _PRACTICAL_CAPABILITY_KEYS:
        if restr_key in norm_restr:
            consumed_personal.append("lifestyle.practical_restrictions")
            if feat_key not in merged_features:
                return (
                    DimensionEvaluation(
                        dimension="accessory_practical_and_contextual_suitability",
                        status=UNKNOWN,
                        consumed_personal_fields=tuple(consumed_personal),
                        missing_candidate_fields=(f"functional_characteristics.{feat_key}",),
                        reasons=(missing_reason,),
                    ),
                    (),
                )
            if not bool(merged_features[feat_key]):
                return (
                    DimensionEvaluation(
                        dimension="accessory_practical_and_contextual_suitability",
                        status=SUPPORTED_INCOMPATIBLE,
                        consumed_personal_fields=tuple(consumed_personal),
                        reasons=(f"lacks_required_{feat_key}",),
                    ),
                    (),
                )

    if "capacity" in norm_restr and bag_capacity_liters is None:
        consumed_personal.append("lifestyle.practical_restrictions")
        return (
            DimensionEvaluation(
                dimension="accessory_practical_and_contextual_suitability",
                status=UNKNOWN,
                consumed_personal_fields=tuple(consumed_personal),
                missing_candidate_fields=("bag_capacity_liters",),
                reasons=("candidate_bag_capacity_unknown",),
            ),
            (),
        )

    # Occasion / use_case check
    target_occ = _norm(occasion) or (preferred_occasions[0] if preferred_occasions else None)
    cand_occ = _norm(candidate_occasion)
    if target_occ and cand_occ and target_occ != cand_occ:
        return (
            DimensionEvaluation(
                dimension="accessory_practical_and_contextual_suitability",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=("request.occasion",),
                reasons=(f"candidate_occasion_{cand_occ}_mismatch_{target_occ}",),
            ),
            (),
        )

    if request_budget_cap is not None and candidate_price is not None:
        return (
            DimensionEvaluation(
                dimension="accessory_practical_and_contextual_suitability",
                status=SUPPORTED_FEASIBLE,
                consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("within_request_budget_cap",),
            ),
            tuple(consumed_rules),
        )

    if consumed_personal or consumed_knowledge:
        return (
            DimensionEvaluation(
                dimension="accessory_practical_and_contextual_suitability",
                status=SUPPORTED_FEASIBLE,
                consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("accessory_practical_requirements_satisfied",),
            ),
            tuple(consumed_rules),
        )

    return (
        DimensionEvaluation(
            dimension="accessory_practical_and_contextual_suitability",
            status=UNKNOWN,
            missing_candidate_fields=("functional_characteristics",),
            reasons=("no_verified_practical_constraints_or_functional_characteristics",),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# 7. Personal Accessory Preference Alignment
# ---------------------------------------------------------------------------


def evaluate_accessory_preference_alignment(
    *,
    attribute_states: Mapping[str, AccessoryAttributeState],
    knowledge_result: KnowledgeResolutionResult,
    candidate_colors: Sequence[str],
    candidate_aesthetic: str | None,
    preferred_garment_categories: tuple[str, ...],
    excluded_garment_categories: tuple[str, ...],
    preferred_materials: tuple[str, ...],
    excluded_materials: tuple[str, ...],
    preferred_patterns: tuple[str, ...],
    disliked_patterns: tuple[str, ...],
    preferred_aesthetics: tuple[str, ...],
    disliked_aesthetics: tuple[str, ...],
    preferred_colors: tuple[str, ...],
    disliked_colors: tuple[str, ...],
    cleared_color_preferences: bool,
    learning_controls: LearningControls,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate explicit personal preferences while preserving POL-15, POL-19, and clears."""
    consumed_personal: list[str] = []
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []
    reasons: list[str] = []
    matched_positive = False
    matched_negative = False

    # 1. Category / subcategory / family
    cat_vals = {
        v
        for key in ("category", "subcategory", "accessory_family")
        if (st := attribute_states.get(key)) is not None
        and st.verified_for_candidate
        and isinstance(st.normalized_value, str)
        for v in (st.normalized_value,)
    }
    if cat_vals and (preferred_garment_categories or excluded_garment_categories):
        consumed_personal.append("preferences.garment_categories")
        if cat_vals & set(excluded_garment_categories):
            matched_negative = True
            reasons.append("excluded_accessory_category")
        if cat_vals & set(preferred_garment_categories):
            matched_positive = True
            reasons.append("preferred_accessory_category")

    # 2. Material / metal (verified candidate only; never generic FFO material)
    mat_vals = {
        st.normalized_value
        for key in ("material", "metal")
        if (st := attribute_states.get(key)) is not None
        and st.verified_for_candidate
        and isinstance(st.normalized_value, str)
    }
    if mat_vals and (preferred_materials or excluded_materials):
        consumed_personal.append("preferences.explicit_style_preferences.materials")
        if mat_vals & set(excluded_materials):
            matched_negative = True
            reasons.append("excluded_material")
        if mat_vals & set(preferred_materials):
            matched_positive = True
            reasons.append("preferred_material")

    # 3. Pattern
    pat_state = attribute_states.get("pattern")
    pat_val = (
        pat_state.normalized_value
        if pat_state and pat_state.verified_for_candidate and isinstance(pat_state.normalized_value, str)
        else None
    )
    if pat_val and (preferred_patterns or disliked_patterns):
        consumed_personal.append("preferences.patterns")
        if pat_val in disliked_patterns:
            matched_negative = True
            reasons.append("disliked_pattern")
        if pat_val in preferred_patterns:
            matched_positive = True
            reasons.append("preferred_pattern")

    # 4. Aesthetic
    norm_aes = _norm(candidate_aesthetic)
    if norm_aes and (preferred_aesthetics or disliked_aesthetics):
        consumed_personal.append("preferences.explicit_style_preferences.aesthetics")
        if norm_aes in disliked_aesthetics:
            matched_negative = True
            reasons.append("disliked_aesthetic")
        if norm_aes in preferred_aesthetics:
            matched_positive = True
            reasons.append("preferred_aesthetic")

    # 5. Color via D3.2
    if candidate_colors and not cleared_color_preferences and (preferred_colors or disliked_colors):
        color_idents = resolve_color_identities(candidate_colors, knowledge_result)
        color_pref = evaluate_color_preference_alignment(
            color_idents,
            preferred_colors=preferred_colors,
            disliked_colors=disliked_colors,
            knowledge_result=knowledge_result,
            cleared_color_preferences=cleared_color_preferences,
        )
        cp_dim = color_pref.dimension
        consumed_personal.extend(cp_dim.consumed_personal_fields)
        consumed_knowledge.extend(cp_dim.consumed_knowledge_fields)
        consumed_rules.extend(color_pref.consumed_rules)
        if cp_dim.status == CONFLICTING_INFORMATION:
            return (
                DimensionEvaluation(
                    dimension="personal_accessory_preference_alignment",
                    status=CONFLICTING_INFORMATION,
                    consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                    consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
                    reasons=cp_dim.reasons,
                ),
                tuple(dict.fromkeys(consumed_rules)),
            )
        if cp_dim.status == SUPPORTED_INCOMPATIBLE:
            matched_negative = True
            reasons.extend(cp_dim.reasons)
        elif cp_dim.status == SUPPORTED_COMPATIBLE:
            matched_positive = True
            reasons.extend(cp_dim.reasons)

    notes: list[str] = []
    if not learning_controls.enabled:
        notes.append("history_learning_disabled")

    if matched_positive and matched_negative:
        return (
            DimensionEvaluation(
                dimension="personal_accessory_preference_alignment",
                status=CONFLICTING_INFORMATION,
                consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
                reasons=tuple(dict.fromkeys(reasons)),
                evidence_notes=tuple(notes),
            ),
            tuple(dict.fromkeys(consumed_rules)),
        )
    if matched_negative:
        return (
            DimensionEvaluation(
                dimension="personal_accessory_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
                reasons=tuple(dict.fromkeys(reasons)),
                evidence_notes=tuple(notes),
            ),
            tuple(dict.fromkeys(consumed_rules)),
        )
    if matched_positive:
        return (
            DimensionEvaluation(
                dimension="personal_accessory_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
                reasons=tuple(dict.fromkeys(reasons)),
                evidence_notes=tuple(notes),
            ),
            tuple(dict.fromkeys(consumed_rules)),
        )

    return (
        DimensionEvaluation(
            dimension="personal_accessory_preference_alignment",
            status=UNKNOWN,
            reasons=("no_matching_accessory_preference_signals",),
            evidence_notes=tuple(notes),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# 8. Combined Accessory Evaluator
# ---------------------------------------------------------------------------


def evaluate_accessory_candidate(
    *,
    candidate_id: str,
    source_kind: str,
    canonical_id: str | None,
    candidate_attrs: Mapping[str, Any],
    knowledge_concept_queries: Sequence[str],
    matched_items: Sequence[ResolvedKnowledgeItem],
    knowledge_result: KnowledgeResolutionResult,
    ffo_bridge_result: ProductFfoBridgeResult | None = None,
    face_evaluation: FacialEvaluationPilotResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    color_evaluation: ColorEvaluationResult | None = None,
    clothing_sizes: Sequence[Mapping[str, Any]] = (),
    accessory_dimensions: Mapping[str, Any] = MappingProxyType({}),
    bag_capacity_liters: float | None = None,
    adjustable: bool | None = None,
    frame_shape: str | None = None,
    frame_construction: str | None = None,
    optical_prescription_requested: bool = False,
    functional_characteristics: Mapping[str, Any] = MappingProxyType({}),
    bottom_concept: str | None = None,
    top_concept: str | None = None,
    footwear_concept: str | None = None,
    companion_accessory_ids: Sequence[str] = (),
    practical_restrictions: str | None = None,
    occasion: str | None = None,
    preferred_occasions: tuple[str, ...] = (),
    candidate_occasion: str | None = None,
    request_budget_cap: float | None = None,
    request_budget_currency: str | None = None,
    candidate_price: float | None = None,
    candidate_currency: str | None = None,
    candidate_colors: Sequence[str] = (),
    candidate_aesthetic: str | None = None,
    preferred_garment_categories: tuple[str, ...] = (),
    excluded_garment_categories: tuple[str, ...] = (),
    preferred_materials: tuple[str, ...] = (),
    excluded_materials: tuple[str, ...] = (),
    preferred_patterns: tuple[str, ...] = (),
    disliked_patterns: tuple[str, ...] = (),
    preferred_aesthetics: tuple[str, ...] = (),
    disliked_aesthetics: tuple[str, ...] = (),
    preferred_colors: tuple[str, ...] = (),
    disliked_colors: tuple[str, ...] = (),
    cleared_color_preferences: bool = False,
    learning_controls: LearningControls = LearningControls(),
    is_synthetic: bool = False,
) -> AccessoryEvaluationResult:
    """Evaluate one accessory candidate across all 8 non-scored D3.5 dimensions."""
    ident_eval, ident_dim, ident_rules = resolve_accessory_identity(
        canonical_id=canonical_id,
        category=_norm(candidate_attrs.get("category")),
        subcategory=_norm(candidate_attrs.get("subcategory")),
        accessory_family=_norm(candidate_attrs.get("accessory_family")),
        knowledge_concept_queries=knowledge_concept_queries,
        matched_items=matched_items,
        ffo_bridge_result=ffo_bridge_result,
    )
    attr_states, attr_dim, attr_rules = resolve_accessory_attributes(
        source_kind=source_kind,
        candidate_attrs=candidate_attrs,
        identity_eval=ident_eval,
        matched_items=matched_items,
    )
    is_eyewear = _is_eyewear_candidate(
        canonical_id=ident_eval.canonical_id or canonical_id,
        category=_norm(candidate_attrs.get("category")),
        subcategory=_norm(candidate_attrs.get("subcategory")),
        accessory_family=ident_eval.accessory_family,
        frame_shape=frame_shape,
    )
    eyewear_dim, eyewear_rules, eyewear_d2 = evaluate_eyewear_and_face_compatibility(
        is_eyewear=is_eyewear,
        frame_shape=_norm(frame_shape) or _norm(candidate_attrs.get("shape")),
        frame_construction=_norm(frame_construction),
        optical_prescription_requested=optical_prescription_requested,
        practical_restrictions=practical_restrictions,
        face_evaluation=face_evaluation,
        matched_items=matched_items,
    )
    phys_dim, phys_d2 = evaluate_accessory_physical_feasibility(
        accessory_family=ident_eval.accessory_family,
        is_eyewear=is_eyewear,
        attribute_states=attr_states,
        accessory_dimensions=accessory_dimensions,
        bag_capacity_liters=bag_capacity_liters,
        adjustable=adjustable,
        optical_prescription_requested=optical_prescription_requested,
        practical_restrictions=practical_restrictions,
        clothing_sizes=clothing_sizes,
        body_evaluation=body_evaluation,
        is_synthetic=is_synthetic,
    )
    compat_dim, compat_rules = evaluate_accessory_outfit_compatibility(
        identity_eval=ident_eval,
        attribute_states=attr_states,
        matched_items=matched_items,
        color_evaluation=color_evaluation,
        bottom_concept=bottom_concept,
        top_concept=top_concept,
        footwear_concept=footwear_concept,
        companion_accessory_ids=companion_accessory_ids,
        candidate_aesthetic=candidate_aesthetic,
        occasion=occasion,
        preferred_occasions=preferred_occasions,
    )
    prac_dim, prac_rules = evaluate_accessory_practical_suitability(
        attribute_states=attr_states,
        functional_characteristics=functional_characteristics,
        bag_capacity_liters=bag_capacity_liters,
        adjustable=adjustable,
        practical_restrictions=practical_restrictions,
        occasion=occasion,
        preferred_occasions=preferred_occasions,
        candidate_occasion=candidate_occasion,
        request_budget_cap=request_budget_cap,
        request_budget_currency=request_budget_currency,
        candidate_price=candidate_price,
        candidate_currency=candidate_currency,
    )
    pref_dim, pref_rules = evaluate_accessory_preference_alignment(
        attribute_states=attr_states,
        knowledge_result=knowledge_result,
        candidate_colors=candidate_colors,
        candidate_aesthetic=candidate_aesthetic,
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
    )

    # Development-only source claims add conditional clarification; they never rank or activate a candidate.
    draft_claims = []
    for item in matched_items:
        if (item.doc_id != RULE_K11_ACCESSORIES_ID or item.lifecycle_status != "draft"
                or item.usage_purpose != "internal_inspection" or not item.eligibility.internal_inspection_allowed
                or item.eligibility.customer_eligible):
            continue
        for claim in item.claims:
            if (claim.claim_id.startswith("draft-r9e2bc-") and claim.support == "limited"
                    and claim.evidence and all(e.resolved and e.kind == "external" and e.locator for e in claim.evidence)):
                draft_claims.append((item, claim))
    if draft_claims:
        is_bag = "bag" in (ident_eval.accessory_family or "").casefold() or "bag" in (canonical_id or "").casefold()
        for name, dim in (("accessory_physical_feasibility", phys_dim),
                          ("accessory_practical_and_contextual_suitability", prac_dim)):
            applicable = []
            for item, claim in draft_claims:
                cid = claim.claim_id
                if cid.endswith("05") and is_bag and name == "accessory_physical_feasibility" and not accessory_dimensions:
                    applicable.append((item, claim))
                elif cid.endswith("06") and is_bag and name == "accessory_practical_and_contextual_suitability" and (adjustable is None or bag_capacity_liters is None):
                    applicable.append((item, claim))
                elif cid.endswith("07") and name == "accessory_practical_and_contextual_suitability" and not candidate_attrs.get("material"):
                    applicable.append((item, claim))
            if applicable:
                fields = tuple(f"{item.doc_id}.claims.{claim.claim_id}.{field}" for item, claim in applicable for field in ("statement", "evidence"))
                updated = replace(dim,
                    consumed_knowledge_fields=tuple(dict.fromkeys((*dim.consumed_knowledge_fields, *fields))),
                    evidence_notes=tuple(dict.fromkeys((*dim.evidence_notes, "conditional_draft_accessory_claims_inform_unknowns"))),
                )
                if name == "accessory_physical_feasibility": phys_dim = updated
                else: prac_dim = updated

    if is_synthetic:
        classification = "synthetic"
        internal_eligible = True
        customer_eligible = False
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=POLICY_BLOCKED,
            is_synthetic=True,
            policy_blockers=("synthetic_fixture_not_customer_eligible",),
            reasons=("isolated_synthetic_evaluation",),
        )
    elif any(
        "test_only_isolated_trust" in item.eligibility.restrictions
        for item in matched_items
        if item.eligibility.internal_inspection_allowed
    ):
        classification = "isolated_test_only"
        internal_eligible = True
        customer_eligible = False
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=POLICY_BLOCKED,
            policy_blockers=("test_only_receipt_not_customer_eligible",),
            reasons=("isolated_test_only_receipt",),
        )
    else:
        classification = "real"
        eligible_items = [
            item
            for item in matched_items
            if item.eligibility.eligible and item.eligibility.internal_inspection_allowed
        ]
        internal_eligible = bool(eligible_items)
        customer_eligible = bool(
            eligible_items and all(item.eligibility.customer_eligible for item in eligible_items)
        )
        if not matched_items:
            elig_dim = DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=UNKNOWN,
                reasons=("no_accessory_knowledge_matched",),
            )
        elif eligible_items:
            elig_dim = DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=SUPPORTED_FEASIBLE,
                rule_id=eligible_items[0].doc_id,
                reasons=("eligible_published_accessory_knowledge",),
            )
        else:
            first = matched_items[0]
            elig_dim = DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=first.doc_id,
                policy_blockers=(first.eligibility.reason,) if first.eligibility.reason else (),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
            )

    all_rules = tuple(
        dict.fromkeys(
            [*ident_rules, *attr_rules, *eyewear_rules, *compat_rules, *prac_rules, *pref_rules]
        )
    )
    all_d2 = tuple(dict.fromkeys([*eyewear_d2, *phys_d2]))

    return AccessoryEvaluationResult(
        candidate_id=candidate_id,
        classification=classification,
        internal_eligible=internal_eligible,
        customer_eligible=customer_eligible,
        identity_evaluation=ident_eval,
        attribute_states=attr_states,
        accessory_identity_resolution=ident_dim,
        accessory_construction_and_attributes=attr_dim,
        eyewear_and_face_compatibility=eyewear_dim,
        accessory_physical_feasibility=phys_dim,
        accessory_outfit_compatibility=compat_dim,
        accessory_practical_and_contextual_suitability=prac_dim,
        personal_accessory_preference_alignment=pref_dim,
        knowledge_eligibility=elig_dim,
        color_evaluation=color_evaluation,
        consumed_rules=all_rules,
        d2_connections_used=all_d2,
    )
