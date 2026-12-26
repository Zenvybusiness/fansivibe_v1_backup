"""Footwear Intelligence (Module 4 — D3.4).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D3.4):
- Reuses D1 `KnowledgeResolver`, `ProductFfoBridgeResult`, D3.2
  `ColorEvaluationResult`, D3.3 `GarmentEvaluationResult` / shared material
  semantics, and D2 `DimensionEvaluation` / `VALID_DIMENSION_STATUSES`.
- Evaluates canonical footwear identity (`exact`, `equivalent`, `related`,
  `narrower`, `ambiguous`, `unknown`) without transferring construction
  requirements across non-equivalent identities.
- Separates verified `product` / `wardrobe` / `outfit` attributes from
  `ffo_generic` concept knowledge, `inferred` attributes, and `unknown`
  attributes. Missing candidate material on a product or wardrobe item
  never promotes generic FFO material (e.g. `leather` on `term-chelsea-boots`)
  to a verified property of that item.
- Enforces `POL-14` for footwear sizing & physical fit: never infers shoe size
  from body measurements, never assumes size labels are equivalent across
  brands, never introduces unsupported size conversions, and never infers
  comfort from footwear category or appearance alone.
- Evaluates practical suitability without assuming waterproof, slip-resistant,
  breathable, prolonged-walking, or medical-support properties unless verified.
- Consumes eligible published FFO footwear knowledge (`term-chelsea-boots`,
  `term-loafers`, `term-white-sneakers`) while keeping `draft` (`rule-k11-footwear`,
  `rel-k11-bottom-footwear-pairs-with`, `rule-k12-footwear-accessory-aesthetic`)
  and `reviewed`-only (`rel-sneakers-pair-denim`) relationships ineligible
  unless an applicable `test_only` authorization explicitly permits isolated
  evaluation.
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

TERM_CHELSEA_BOOTS_ID = "term-chelsea-boots"
TERM_LOAFERS_ID = "term-loafers"
TERM_WHITE_SNEAKERS_ID = "term-white-sneakers"
REL_SNEAKERS_PAIR_DENIM_ID = "rel-sneakers-pair-denim"
REL_BOTTOM_FOOTWEAR_PAIRS_WITH_ID = "rel-k11-bottom-footwear-pairs-with"
RULE_K11_FOOTWEAR_ID = "rule-k11-footwear"
RULE_K12_FOOTWEAR_AESTHETIC_ID = "rule-k12-footwear-accessory-aesthetic"

FOOTWEAR_EVALUATION_DIMENSIONS: tuple[str, ...] = (
    "footwear_identity_resolution",
    "footwear_construction_and_attributes",
    "footwear_physical_fit_and_comfort",
    "footwear_outfit_compatibility",
    "footwear_practical_and_contextual_suitability",
    "personal_footwear_preference_alignment",
    "knowledge_eligibility",
)

SUPPORTED_FOOTWEAR_ATTRIBUTES: tuple[str, ...] = (
    "category",
    "subcategory",
    "footwear_family",
    "construction",
    "upper_material",
    "material",
    "sole_construction",
    "closure",
    "toe_shape",
    "heel_construction",
    "ankle_coverage",
    "formality",
    "color",
    "comfort",
    "activity",
)

_NON_EQUIVALENT_MAPPING_KINDS = frozenset(
    {"related", "narrower", "approximate", "ambiguous", "unknown"}
)
_OPERATIONAL_SOURCE_KINDS = frozenset({"catalog_product", "wardrobe_item"})
_FOOTWEAR_SIZE_CATEGORIES = frozenset(
    {"footwear", "shoe", "shoes", "boot", "boots", "sneaker", "sneakers", "loafer", "loafers"}
)
_PRACTICAL_CAPABILITY_KEYS = (
    ("waterproof_required", "waterproof", "candidate_waterproof_unverified"),
    ("slip_resistant_required", "slip_resistant", "candidate_slip_resistance_unverified"),
    ("breathable_required", "breathable", "candidate_breathability_unverified"),
    ("prolonged_walking", "prolonged_walking_support", "candidate_walking_support_unverified"),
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


# ---------------------------------------------------------------------------
# Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FootwearAttributeState:
    """Resolved provenance-preserving state for one footwear attribute."""

    attribute_name: str
    raw_value: Any
    normalized_value: str | tuple[str, ...] | None
    source: Literal["product", "wardrobe", "outfit", "ffo_generic", "inferred", "unknown"]
    verified_for_candidate: bool
    generic_ffo_value: str | tuple[str, ...] | None = None
    conflict: bool = False
    conflict_detail: str | None = None
    doc_id: str | None = None
    eligibility_status: str | None = None


@dataclass(frozen=True)
class FootwearIdentityEvaluation:
    """Resolved canonical footwear identity and mapping-restriction state."""

    raw_query: str | None
    canonical_id: str | None
    entity_kind: str | None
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
class FootwearEvaluationResult:
    """Non-scored, dimension-separated Footwear Intelligence output (D3.4)."""

    candidate_id: str
    classification: str
    internal_eligible: bool
    customer_eligible: bool
    identity_evaluation: FootwearIdentityEvaluation
    attribute_states: Mapping[str, FootwearAttributeState]
    footwear_identity_resolution: DimensionEvaluation
    footwear_construction_and_attributes: DimensionEvaluation
    footwear_physical_fit_and_comfort: DimensionEvaluation
    footwear_outfit_compatibility: DimensionEvaluation
    footwear_practical_and_contextual_suitability: DimensionEvaluation
    personal_footwear_preference_alignment: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    color_evaluation: ColorEvaluationResult | None
    consumed_rules: tuple[str, ...]
    d2_connections_used: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "attribute_states", _freeze_value(self.attribute_states))

    def as_dimension_map(self) -> Mapping[str, DimensionEvaluation]:
        return MappingProxyType(
            {
                "footwear_identity_resolution": self.footwear_identity_resolution,
                "footwear_construction_and_attributes": self.footwear_construction_and_attributes,
                "footwear_physical_fit_and_comfort": self.footwear_physical_fit_and_comfort,
                "footwear_outfit_compatibility": self.footwear_outfit_compatibility,
                "footwear_practical_and_contextual_suitability": self.footwear_practical_and_contextual_suitability,
                "personal_footwear_preference_alignment": self.personal_footwear_preference_alignment,
                "knowledge_eligibility": self.knowledge_eligibility,
            }
        )


# ---------------------------------------------------------------------------
# 1. Footwear Identity Resolution
# ---------------------------------------------------------------------------


def resolve_footwear_identity(
    *,
    canonical_id: str | None,
    subcategory: str | None,
    knowledge_concept_queries: Sequence[str],
    matched_items: Sequence[ResolvedKnowledgeItem],
    ffo_bridge_result: ProductFfoBridgeResult | None = None,
) -> tuple[FootwearIdentityEvaluation, DimensionEvaluation, tuple[str, ...]]:
    """Resolve canonical footwear identity and enforce non-exact mapping boundaries."""
    raw_query = canonical_id or subcategory or (
        knowledge_concept_queries[0] if knowledge_concept_queries else None
    )
    footwear_items = [
        item
        for item in matched_items
        if item.domain == "footwear"
        or item.identity.entity_kind == "footwear"
    ]

    bridge_restricted = False
    bridge_kind: str | None = None
    if ffo_bridge_result is not None:
        footwear_mappings = ffo_bridge_result.concepts_for_kind("footwear")
        if footwear_mappings:
            bridge_kind = footwear_mappings[0].mapping_kind
            if bridge_kind in _NON_EQUIVALENT_MAPPING_KINDS:
                bridge_restricted = True

    if not footwear_items:
        ident = FootwearIdentityEvaluation(
            raw_query=raw_query,
            canonical_id=canonical_id,
            entity_kind="footwear" if canonical_id else None,
            resolution_kind=bridge_kind or "unknown",
            mapping_restricted=True,
            doc_id=None,
            lifecycle_status=None,
            eligible=False,
            customer_eligible=False,
            internal_inspection_allowed=False,
            eligibility_reason="footwear_concept_not_resolved",
            is_test_only=False,
        )
        dim = DimensionEvaluation(
            dimension="footwear_identity_resolution",
            status=UNKNOWN,
            missing_candidate_fields=("footwear_identity",),
            reasons=("footwear_identity_unresolved",),
        )
        return ident, dim, ()

    primary = next(
        (
            item
            for item in footwear_items
            if item.identity.resolution_kind in ("exact", "equivalent")
            and item.eligibility.internal_inspection_allowed
        ),
        footwear_items[0],
    )
    res_kind = primary.identity.resolution_kind
    if bridge_restricted and res_kind not in ("exact", "equivalent"):
        res_kind = bridge_kind or res_kind
    mapping_restricted = res_kind in _NON_EQUIVALENT_MAPPING_KINDS or bridge_restricted

    ident = FootwearIdentityEvaluation(
        raw_query=primary.requested_concept or raw_query,
        canonical_id=primary.identity.canonical_id,
        entity_kind=primary.identity.entity_kind,
        resolution_kind=res_kind,
        mapping_restricted=mapping_restricted,
        doc_id=primary.doc_id,
        lifecycle_status=primary.lifecycle_status,
        eligible=primary.eligibility.eligible,
        customer_eligible=primary.eligibility.customer_eligible,
        internal_inspection_allowed=primary.eligibility.internal_inspection_allowed,
        eligibility_reason=primary.eligibility.reason,
        is_test_only="test_only_isolated_trust" in primary.eligibility.restrictions,
    )

    if res_kind == "ambiguous":
        return (
            ident,
            DimensionEvaluation(
                dimension="footwear_identity_resolution",
                status=CONFLICTING_INFORMATION,
                rule_id=primary.doc_id,
                reasons=("ambiguous_footwear_identity",),
                evidence_notes=("non_exact_mapping_blocks_construction_transfer",),
            ),
            (),
        )

    if not primary.eligibility.internal_inspection_allowed:
        return (
            ident,
            DimensionEvaluation(
                dimension="footwear_identity_resolution",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=primary.doc_id,
                policy_blockers=(primary.eligibility.reason,)
                if primary.eligibility.reason
                else (),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
            ),
            (),
        )

    if mapping_restricted:
        return (
            ident,
            DimensionEvaluation(
                dimension="footwear_identity_resolution",
                status=SUPPORTED_CONSTRAINT,
                rule_id=primary.doc_id,
                consumed_knowledge_fields=(f"{primary.doc_id}.canonical_id",),
                reasons=(f"non_exact_mapping_{res_kind}",),
                evidence_notes=(
                    "construction_requirements_not_transferred_across_non_equivalent_identities",
                ),
            ),
            (primary.doc_id,) if primary.doc_id else (),
        )

    return (
        ident,
        DimensionEvaluation(
            dimension="footwear_identity_resolution",
            status=SUPPORTED_FEASIBLE,
            rule_id=primary.doc_id,
            consumed_knowledge_fields=(f"{primary.doc_id}.canonical_id",),
            reasons=(f"resolved_footwear_identity_{res_kind}",),
        ),
        (primary.doc_id,) if primary.doc_id else (),
    )


# ---------------------------------------------------------------------------
# 2. Candidate-Specific Attribute Resolution
# ---------------------------------------------------------------------------


def _ffo_attr_value(item: ResolvedKnowledgeItem, attr_name: str) -> Any:
    """Extract a bounded FFO attribute value if present on the resolved item."""
    attrs = item.attributes
    if attr_name in attrs:
        return attrs[attr_name]
    if attr_name == "footwear_family":
        return attrs.get("family")
    if attr_name == "upper_material":
        return attrs.get("upper_material") or attrs.get("material")
    if attr_name == "sole_construction":
        return attrs.get("sole_construction") or attrs.get("sole_type")
    if attr_name == "heel_construction":
        return attrs.get("heel_construction") or attrs.get("heel_type") or attrs.get("heel_height")
    if attr_name == "ankle_coverage":
        return attrs.get("ankle_coverage") or attrs.get("shaft_height")
    return None


def resolve_footwear_attributes(
    *,
    source_kind: str,
    candidate_attrs: Mapping[str, Any],
    identity_eval: FootwearIdentityEvaluation,
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[dict[str, FootwearAttributeState], DimensionEvaluation, tuple[str, ...]]:
    """Resolve footwear attributes while preserving strict provenance separation.

    - Product/wardrobe observations always take precedence over generic FFO.
    - On operational `catalog_product` / `wardrobe_item`, missing `material` or
      `upper_material` remains `unknown` (never promoted from generic FFO
      concept descriptions like `term-chelsea-boots` -> `leather`).
    - Non-equivalent identity mappings (`related`, `narrower`, `ambiguous`,
      `unknown`) never transfer construction attributes from FFO.
    """
    operational_source: Literal["product", "wardrobe", "outfit"] = (
        "wardrobe"
        if source_kind == "wardrobe_item"
        else ("outfit" if source_kind == "outfit_combination" else "product")
    )
    is_operational = source_kind in _OPERATIONAL_SOURCE_KINDS

    eligible_footwear_items = [
        item
        for item in matched_items
        if item.eligibility.internal_inspection_allowed
        and (item.domain == "footwear" or item.identity.entity_kind == "footwear")
    ]

    states: dict[str, FootwearAttributeState] = {}
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []
    missing_fields: list[str] = []
    evidence_notes: list[str] = []

    for attr in SUPPORTED_FOOTWEAR_ATTRIBUTES:
        raw_cand = candidate_attrs.get(attr)
        if attr == "construction":
            norm_cand: str | tuple[str, ...] | None = _norm_seq(raw_cand) or None
        else:
            norm_cand = _norm(raw_cand)

        ffo_val: str | tuple[str, ...] | None = None
        ffo_doc_id: str | None = None
        ffo_status: str | None = None
        if not identity_eval.mapping_restricted:
            for item in eligible_footwear_items:
                raw_ffo = _ffo_attr_value(item, attr)
                if attr == "construction":
                    nv: str | tuple[str, ...] | None = _norm_seq(raw_ffo) or None
                else:
                    nv = _norm(raw_ffo)
                if nv is not None:
                    ffo_val = nv
                    ffo_doc_id = item.doc_id
                    ffo_status = item.lifecycle_status
                    break

        if norm_cand is not None:
            conflict = ffo_val is not None and norm_cand != ffo_val
            states[attr] = FootwearAttributeState(
                attribute_name=attr,
                raw_value=raw_cand,
                normalized_value=norm_cand,
                source=operational_source,
                verified_for_candidate=True,
                generic_ffo_value=ffo_val,
                conflict=conflict,
                conflict_detail=(
                    f"candidate_{operational_source}_overrides_generic_ffo"
                    if conflict
                    else None
                ),
                doc_id=ffo_doc_id,
                eligibility_status=ffo_status,
            )
            if conflict:
                evidence_notes.append(f"{attr}:candidate_overrides_ffo_generic")
            continue

        # Operational product/wardrobe items: NEVER promote generic FFO material/upper_material.
        # Also if candidate explicitly provided `material`, do NOT promote generic FFO `upper_material`.
        if (is_operational and attr in ("material", "upper_material")) or (
            attr == "upper_material" and _norm(candidate_attrs.get("material")) is not None
        ):
            states[attr] = FootwearAttributeState(
                attribute_name=attr,
                raw_value=None,
                normalized_value=None,
                source="unknown",
                verified_for_candidate=False,
                generic_ffo_value=ffo_val,
                doc_id=ffo_doc_id,
                eligibility_status=ffo_status,
            )
            missing_fields.append(attr)
            if ffo_val is not None:
                evidence_notes.append(
                    f"{attr}:generic_ffo_not_promoted_to_verified_{operational_source}"
                )
            continue

        # Non-operational concept evaluation (or non-material attributes) may surface
        # eligible generic FFO attributes when identity mapping is exact/equivalent.
        if ffo_val is not None and not identity_eval.mapping_restricted:
            states[attr] = FootwearAttributeState(
                attribute_name=attr,
                raw_value=ffo_val,
                normalized_value=ffo_val,
                source="ffo_generic",
                verified_for_candidate=(not is_operational) or (attr == "formality"),
                generic_ffo_value=ffo_val,
                doc_id=ffo_doc_id,
                eligibility_status=ffo_status,
            )
            if ffo_doc_id:
                consumed_knowledge.append(f"{ffo_doc_id}.{attr}")
                if ffo_doc_id not in consumed_rules:
                    consumed_rules.append(ffo_doc_id)
        else:
            states[attr] = FootwearAttributeState(
                attribute_name=attr,
                raw_value=None,
                normalized_value=None,
                source="unknown",
                verified_for_candidate=False,
            )
            if attr in ("subcategory", "upper_material", "material", "sole_construction"):
                missing_fields.append(attr)

    resolved_count = sum(1 for st in states.values() if st.normalized_value is not None)
    if resolved_count == 0:
        dim = DimensionEvaluation(
            dimension="footwear_construction_and_attributes",
            status=UNKNOWN,
            missing_candidate_fields=tuple(dict.fromkeys(missing_fields)),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
            evidence_notes=tuple(dict.fromkeys(evidence_notes)),
        )
    else:
        dim = DimensionEvaluation(
            dimension="footwear_construction_and_attributes",
            status=SUPPORTED_FEASIBLE,
            rule_id=consumed_rules[0] if consumed_rules else None,
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
            missing_candidate_fields=tuple(dict.fromkeys(missing_fields)),
            reasons=("footwear_attributes_resolved_with_provenance",),
            evidence_notes=tuple(dict.fromkeys(evidence_notes)),
        )
    return states, dim, tuple(dict.fromkeys(consumed_rules))


# ---------------------------------------------------------------------------
# 3. Physical Fit & Comfort (POL-14)
# ---------------------------------------------------------------------------


def _extract_footwear_size_entries(
    clothing_sizes: Sequence[Mapping[str, Any]],
) -> tuple[Mapping[str, Any], ...]:
    """Return only explicit footwear size entries; never infer from clothing/body."""
    out: list[Mapping[str, Any]] = []
    for entry in clothing_sizes:
        if not isinstance(entry, Mapping):
            continue
        cat = _norm(entry.get("category") or entry.get("item_type") or entry.get("domain"))
        if cat in _FOOTWEAR_SIZE_CATEGORIES or "shoe_size" in entry or "foot_width" in entry:
            out.append(entry)
    return tuple(out)


def evaluate_footwear_physical_fit_and_comfort(
    *,
    attribute_states: Mapping[str, FootwearAttributeState],
    clothing_sizes: Sequence[Mapping[str, Any]],
    candidate_size_label: str | None,
    candidate_brand: str | None,
    footwear_dimensions: Mapping[str, Any],
    practical_restrictions: str | None,
    body_evaluation: BodyAppearanceResult | None,
    is_synthetic: bool = False,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate footwear fit & comfort without size inference or cross-brand assumptions."""
    d2_used: list[str] = []
    if body_evaluation is not None:
        # Record visibility only; NEVER infer shoe size from body measurements!
        d2_used.append("d2_6_body_evaluation.non_shoe_size_boundary")

    norm_restr = _norm_key(practical_restrictions) or ""

    # Explicit heel/construction comfort restrictions against verified candidate attributes
    heel_state = attribute_states.get("heel_construction")
    heel_val = (
        heel_state.normalized_value
        if heel_state is not None and heel_state.verified_for_candidate and isinstance(heel_state.normalized_value, str)
        else None
    )
    if "no_high_heels" in norm_restr or "flat_only" in norm_restr:
        if heel_val in ("high", "high_heel", "stiletto", "platform_high"):
            return (
                DimensionEvaluation(
                    dimension="footwear_physical_fit_and_comfort",
                    status=SUPPORTED_INCOMPATIBLE,
                    consumed_personal_fields=("lifestyle.practical_restrictions",),
                    reasons=("violates_heel_comfort_restriction",),
                ),
                tuple(d2_used),
            )
        if heel_val is None:
            return (
                DimensionEvaluation(
                    dimension="footwear_physical_fit_and_comfort",
                    status=UNKNOWN,
                    consumed_personal_fields=("lifestyle.practical_restrictions",),
                    missing_candidate_fields=("heel_construction",),
                    reasons=("candidate_heel_construction_unknown",),
                ),
                tuple(d2_used),
            )

    if "wide_fit_required" in norm_restr:
        cand_width = _norm(footwear_dimensions.get("width") or footwear_dimensions.get("fit_width"))
        if cand_width is None:
            return (
                DimensionEvaluation(
                    dimension="footwear_physical_fit_and_comfort",
                    status=UNKNOWN,
                    consumed_personal_fields=("lifestyle.practical_restrictions",),
                    missing_candidate_fields=("footwear_dimensions.width",),
                    reasons=("candidate_width_unknown_cannot_verify_wide_fit",),
                ),
                tuple(d2_used),
            )
        if cand_width not in ("wide", "ee", "eee", "extra_wide"):
            return (
                DimensionEvaluation(
                    dimension="footwear_physical_fit_and_comfort",
                    status=SUPPORTED_INCOMPATIBLE,
                    consumed_personal_fields=("lifestyle.practical_restrictions",),
                    reasons=("candidate_width_incompatible_with_wide_fit_required",),
                ),
                tuple(d2_used),
            )

    footwear_sizes = _extract_footwear_size_entries(clothing_sizes)
    if not footwear_sizes and not footwear_dimensions:
        return (
            DimensionEvaluation(
                dimension="footwear_physical_fit_and_comfort",
                status=UNKNOWN,
                is_synthetic=is_synthetic,
                missing_personal_fields=("lifestyle.clothing_sizes.footwear",),
                missing_candidate_fields=(
                    ("footwear_dimensions",) if not candidate_size_label else ()
                ),
                reasons=(GAP_MISSING_PERSONAL_INFO,),
                evidence_notes=(
                    "shoe_size_not_inferred_from_body_measurements",
                    "comfort_not_inferred_from_footwear_category",
                ),
            ),
            tuple(d2_used),
        )

    # User has footwear size info, check against candidate size_label / brand / dimensions
    if candidate_size_label and footwear_sizes:
        norm_cand_size = _norm(candidate_size_label)
        norm_cand_brand = _norm(candidate_brand)
        for entry in footwear_sizes:
            user_size = _norm(entry.get("size") or entry.get("shoe_size"))
            user_brand = _norm(entry.get("brand"))
            if user_size and norm_cand_size == user_size:
                if norm_cand_brand and user_brand and norm_cand_brand != user_brand:
                    # Cross-brand size label equivalence is blocked under POL-14
                    return (
                        DimensionEvaluation(
                            dimension="footwear_physical_fit_and_comfort",
                            status=POLICY_BLOCKED,
                            rule_id="policy:POL-14_cross_brand_footwear_size",
                            consumed_personal_fields=("lifestyle.clothing_sizes.footwear",),
                            policy_blockers=("POL-14",),
                            reasons=("cross_brand_size_equivalence_unsupported",),
                        ),
                        tuple(d2_used),
                    )
                if norm_cand_brand and not user_brand:
                    return (
                        DimensionEvaluation(
                            dimension="footwear_physical_fit_and_comfort",
                            status=POLICY_BLOCKED,
                            rule_id="policy:POL-14_brand_specific_footwear_fit",
                            consumed_personal_fields=("lifestyle.clothing_sizes.footwear",),
                            policy_blockers=("POL-14",),
                            reasons=("size_label_without_brand_fit_verification_blocked",),
                        ),
                        tuple(d2_used),
                    )
                if not footwear_dimensions:
                    return (
                        DimensionEvaluation(
                            dimension="footwear_physical_fit_and_comfort",
                            status=POLICY_BLOCKED,
                            rule_id="policy:POL-14_footwear_dimensions_required",
                            consumed_personal_fields=("lifestyle.clothing_sizes.footwear",),
                            missing_candidate_fields=("footwear_dimensions",),
                            policy_blockers=("POL-14",),
                            reasons=("size_label_alone_insufficient_under_pol_14",),
                        ),
                        tuple(d2_used),
                    )

    return (
        DimensionEvaluation(
            dimension="footwear_physical_fit_and_comfort",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-14_footwear_fit_blocked",
            consumed_personal_fields=("lifestyle.clothing_sizes.footwear",)
            if footwear_sizes
            else (),
            policy_blockers=("POL-14",),
            reasons=(GAP_UNRESOLVED_POLICY,),
            evidence_notes=("comfort_not_inferred_from_category_or_appearance",),
        ),
        tuple(d2_used),
    )


# ---------------------------------------------------------------------------
# 4. Footwear & Outfit Compatibility
# ---------------------------------------------------------------------------


def evaluate_footwear_outfit_compatibility(
    *,
    attribute_states: Mapping[str, FootwearAttributeState],
    matched_items: Sequence[ResolvedKnowledgeItem],
    color_evaluation: ColorEvaluationResult | None,
    bottom_concept: str | None,
    bottom_silhouette: str | None,
    top_concept: str | None,
    candidate_aesthetic: str | None,
    occasion: str | None,
    preferred_occasions: tuple[str, ...],
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate footwear pairing, silhouette, formality, aesthetic, and color."""
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []

    eligible_items = [
        item
        for item in matched_items
        if item.eligibility.eligible and item.eligibility.internal_inspection_allowed
    ]
    ineligible_pairing_items = [
        item
        for item in matched_items
        if not item.eligibility.internal_inspection_allowed
        and (
            item.doc_id in (REL_SNEAKERS_PAIR_DENIM_ID, REL_BOTTOM_FOOTWEAR_PAIRS_WITH_ID, RULE_K11_FOOTWEAR_ID, RULE_K12_FOOTWEAR_AESTHETIC_ID)
            or item.domain in ("footwear", "outfit", "aesthetic")
        )
    ]

    # 1. Explicit authorized relationship / pairing check (e.g. test_only receipt for rel-sneakers-pair-denim)
    norm_bottom = _norm(bottom_concept)
    sub_state = attribute_states.get("subcategory")
    cand_sub = (
        sub_state.normalized_value
        if sub_state is not None and isinstance(sub_state.normalized_value, str)
        else None
    )
    cand_canon = None
    for item in eligible_items:
        if item.domain == "footwear" and item.identity.canonical_id:
            cand_canon = item.identity.canonical_id
            break

    if norm_bottom:
        eligible_rel_doc_ids = {
            item.doc_id
            for item in eligible_items
            if item.doc_id is not None and item.eligibility.internal_inspection_allowed
        }
        for item in eligible_items:
            for rel in item.relationships:
                rel_authorized = rel.status == "published" or (
                    rel.status == "reviewed"
                    and (
                        rel.doc_id in eligible_rel_doc_ids
                        or "test_only_isolated_trust" in item.eligibility.restrictions
                    )
                )
                if (
                    rel.rel_type == "PAIRS_WITH"
                    and rel_authorized
                    and (
                        _norm(rel.subject) in (cand_canon, cand_sub)
                        or _norm(rel.object) in (cand_canon, cand_sub)
                    )
                    and (_norm(rel.object) == norm_bottom or _norm(rel.subject) == norm_bottom)
                ):
                    consumed_knowledge.append(f"{rel.doc_id}.PAIRS_WITH")
                    if rel.doc_id not in consumed_rules:
                        consumed_rules.append(rel.doc_id)
                    return (
                        DimensionEvaluation(
                            dimension="footwear_outfit_compatibility",
                            status=SUPPORTED_COMPATIBLE,
                            rule_id=rel.doc_id,
                            consumed_knowledge_fields=tuple(consumed_knowledge),
                            reasons=("footwear_garment_relationship_matched",),
                            evidence_notes=(
                                ("isolated_test_only_receipt",)
                                if "test_only_isolated_trust" in item.eligibility.restrictions
                                else ()
                            ),
                        ),
                        tuple(consumed_rules),
                    )

    # 2. Color coordination via D3.2
    if color_evaluation is not None:
        if color_evaluation.outfit_color_compatibility.status in (
            SUPPORTED_COMPATIBLE,
            SUPPORTED_INCOMPATIBLE,
        ):
            consumed_rules.extend(
                r for r in color_evaluation.consumed_rules if r not in consumed_rules
            )
            return (
                DimensionEvaluation(
                    dimension="footwear_outfit_compatibility",
                    status=color_evaluation.outfit_color_compatibility.status,
                    rule_id=color_evaluation.outfit_color_compatibility.rule_id,
                    consumed_knowledge_fields=color_evaluation.outfit_color_compatibility.consumed_knowledge_fields,
                    reasons=color_evaluation.outfit_color_compatibility.reasons,
                    evidence_notes=("reused_d3_2_outfit_color_compatibility",),
                ),
                tuple(consumed_rules),
            )

    # 3. Formality compatibility when target occasion is specified
    form_state = attribute_states.get("formality")
    cand_formality = (
        form_state.normalized_value
        if form_state is not None and isinstance(form_state.normalized_value, str)
        else None
    )
    target_occasion = occasion or (preferred_occasions[0] if preferred_occasions else None)
    if cand_formality and target_occasion:
        if form_state is not None and form_state.source == "ffo_generic" and form_state.doc_id:
            consumed_knowledge.append(f"{form_state.doc_id}.formality")
            if form_state.doc_id not in consumed_rules:
                consumed_rules.append(form_state.doc_id)
        if cand_formality == "smart-casual" and target_occasion in (
            "smart_casual",
            "smart-casual",
            "office",
            "casual",
        ):
            return (
                DimensionEvaluation(
                    dimension="footwear_outfit_compatibility",
                    status=SUPPORTED_COMPATIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=(
                        "request.occasion" if occasion else "preferences.preferred_occasions",
                    ),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=("footwear_formality_compatible_with_occasion",),
                ),
                tuple(consumed_rules),
            )
        if cand_formality == "casual" and target_occasion in ("casual", "weekend"):
            return (
                DimensionEvaluation(
                    dimension="footwear_outfit_compatibility",
                    status=SUPPORTED_COMPATIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=(
                        "request.occasion" if occasion else "preferences.preferred_occasions",
                    ),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=("footwear_formality_compatible_with_occasion",),
                ),
                tuple(consumed_rules),
            )
        if cand_formality == "casual" and target_occasion in ("formal", "black_tie", "formal_social_event"):
            return (
                DimensionEvaluation(
                    dimension="footwear_outfit_compatibility",
                    status=SUPPORTED_INCOMPATIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=(
                        "request.occasion" if occasion else "preferences.preferred_occasions",
                    ),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=("footwear_formality_too_casual_for_occasion",),
                ),
                tuple(consumed_rules),
            )

    # 4. Fail closed on draft / reviewed-only pairing rules
    if ineligible_pairing_items:
        first = ineligible_pairing_items[0]
        return (
            DimensionEvaluation(
                dimension="footwear_outfit_compatibility",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=first.doc_id,
                policy_blockers=(first.eligibility.reason,)
                if first.eligibility.reason
                else (),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
            ),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="footwear_outfit_compatibility",
            status=UNKNOWN,
            missing_candidate_fields=(
                ("bottom_concept",) if not norm_bottom and not bottom_silhouette else ()
            ),
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# 5. Practical & Contextual Suitability
# ---------------------------------------------------------------------------


def evaluate_footwear_practical_suitability(
    *,
    attribute_states: Mapping[str, FootwearAttributeState],
    practical_features: Mapping[str, bool],
    practical_restrictions: str | None,
    occasion: str | None,
    preferred_occasions: tuple[str, ...],
    candidate_occasion: str | None,
    request_budget_cap: float | None,
    request_budget_currency: str | None,
    candidate_price: float | None,
    candidate_currency: str | None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate budget, verified material restrictions, verified capabilities, and formality."""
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
                    dimension="footwear_practical_and_contextual_suitability",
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
                    dimension="footwear_practical_and_contextual_suitability",
                    status=SUPPORTED_INCOMPATIBLE,
                    consumed_personal_fields=("request.request_budget_cap",),
                    reasons=("exceeds_request_budget_cap",),
                ),
                (),
            )

    # Verified material restrictions (upper_material / material) via shared material evaluator
    cand_mats: list[str] = []
    generic_ffo: list[tuple[str, str | None]] = []
    for mat_key in ("upper_material", "material"):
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
        dimension="footwear_practical_and_contextual_suitability",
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

    norm_restr = _norm_key(practical_restrictions) or ""

    # Never assume waterproof, slip_resistant, breathable, or prolonged walking
    for restr_key, feat_key, missing_reason in _PRACTICAL_CAPABILITY_KEYS:
        if restr_key in norm_restr:
            consumed_personal.append("lifestyle.practical_restrictions")
            if feat_key not in practical_features:
                return (
                    DimensionEvaluation(
                        dimension="footwear_practical_and_contextual_suitability",
                        status=UNKNOWN,
                        consumed_personal_fields=tuple(consumed_personal),
                        missing_candidate_fields=(f"practical_features.{feat_key}",),
                        reasons=(missing_reason,),
                    ),
                    (),
                )
            if not bool(practical_features[feat_key]):
                return (
                    DimensionEvaluation(
                        dimension="footwear_practical_and_contextual_suitability",
                        status=SUPPORTED_INCOMPATIBLE,
                        consumed_personal_fields=tuple(consumed_personal),
                        reasons=(f"lacks_required_{feat_key}",),
                    ),
                    (),
                )

    # Formality / occasion match
    target_occasion = occasion or (preferred_occasions[0] if preferred_occasions else None)
    form_state = attribute_states.get("formality")
    cand_formality = (
        form_state.normalized_value
        if form_state is not None and form_state.verified_for_candidate and isinstance(form_state.normalized_value, str)
        else None
    )
    if form_state is not None and form_state.source == "ffo_generic" and form_state.doc_id and cand_formality:
        consumed_knowledge.append(f"{form_state.doc_id}.formality")
        if form_state.doc_id not in consumed_rules:
            consumed_rules.append(form_state.doc_id)

    if target_occasion and (candidate_occasion or cand_formality):
        consumed_personal.append(
            "request.occasion" if occasion else "preferences.preferred_occasions"
        )
        if candidate_occasion == target_occasion or (
            cand_formality == "smart-casual"
            and target_occasion in ("smart_casual", "smart-casual", "office", "casual")
        ) or (
            cand_formality == "casual" and target_occasion in ("casual", "weekend")
        ):
            return (
                DimensionEvaluation(
                    dimension="footwear_practical_and_contextual_suitability",
                    status=SUPPORTED_FEASIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                    consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
                    reasons=("matches_target_occasion_or_formality",),
                ),
                tuple(dict.fromkeys(consumed_rules)),
            )

    if request_budget_cap is not None and candidate_price is not None:
        return (
            DimensionEvaluation(
                dimension="footwear_practical_and_contextual_suitability",
                status=SUPPORTED_FEASIBLE,
                consumed_personal_fields=("request.request_budget_cap",),
                reasons=("within_request_budget_cap",),
            ),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="footwear_practical_and_contextual_suitability",
            status=UNKNOWN,
            missing_personal_fields=("request.occasion", "request.request_budget_cap"),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# 6. Personal Footwear Preference Alignment
# ---------------------------------------------------------------------------


def evaluate_footwear_preference_alignment(
    *,
    attribute_states: Mapping[str, FootwearAttributeState],
    matched_items: Sequence[ResolvedKnowledgeItem],
    knowledge_result: KnowledgeResolutionResult,
    candidate_colors: Sequence[str],
    candidate_aesthetic: str | None,
    preferred_garment_categories: tuple[str, ...],
    excluded_garment_categories: tuple[str, ...],
    preferred_materials: tuple[str, ...],
    excluded_materials: tuple[str, ...],
    preferred_aesthetics: tuple[str, ...],
    disliked_aesthetics: tuple[str, ...],
    preferred_colors: tuple[str, ...],
    disliked_colors: tuple[str, ...],
    cleared_color_preferences: bool,
    learning_controls: LearningControls,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate explicit personal preferences for footwear separately from fit & compatibility."""
    consumed_personal: list[str] = []
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []

    eligible_items = [
        item
        for item in matched_items
        if item.eligibility.eligible and item.eligibility.internal_inspection_allowed
    ]

    color_pref_result = None
    if candidate_colors:
        identities = resolve_color_identities(candidate_colors, knowledge_result)
        color_pref_result = evaluate_color_preference_alignment(
            identities,
            preferred_colors=preferred_colors,
            disliked_colors=disliked_colors,
            knowledge_result=knowledge_result,
            cleared_color_preferences=cleared_color_preferences,
        )
        consumed_rules.extend(
            r for r in color_pref_result.consumed_rules if r not in consumed_rules
        )
        consumed_knowledge.extend(
            kf for kf in color_pref_result.consumed_knowledge_fields if kf not in consumed_knowledge
        )

    verified_mats: set[str] = set()
    for mat_key in ("upper_material", "material"):
        st = attribute_states.get(mat_key)
        if st is not None and st.verified_for_candidate and isinstance(st.normalized_value, str):
            verified_mats.add(st.normalized_value)
            if st.source == "ffo_generic" and st.doc_id:
                consumed_knowledge.append(f"{st.doc_id}.{mat_key}")
                if st.doc_id not in consumed_rules:
                    consumed_rules.append(st.doc_id)

    cat_tokens: set[str] = set()
    for key in ("category", "subcategory"):
        st = attribute_states.get(key)
        if st is not None and st.verified_for_candidate and isinstance(st.normalized_value, str):
            cat_tokens.add(st.normalized_value)

    cand_aesthetics: set[str] = set()
    if candidate_aesthetic:
        na = _norm(candidate_aesthetic)
        if na:
            cand_aesthetics.add(na)
    else:
        for item in eligible_items:
            if item.domain == "aesthetic":
                aname = _norm(item.attributes.get("name")) or _norm(item.identity.canonical_id)
                if aname:
                    cand_aesthetics.add(aname)
                    consumed_knowledge.append(f"{item.doc_id}.name")
                    if item.doc_id and item.doc_id not in consumed_rules:
                        consumed_rules.append(item.doc_id)

    # Dislikes / exclusions first
    if color_pref_result is not None and color_pref_result.dimension.status in (
        SUPPORTED_INCOMPATIBLE,
        CONFLICTING_INFORMATION,
    ):
        return (
            DimensionEvaluation(
                dimension="personal_footwear_preference_alignment",
                status=color_pref_result.dimension.status,
                rule_id=color_pref_result.dimension.rule_id,
                consumed_personal_fields=color_pref_result.dimension.consumed_personal_fields,
                consumed_knowledge_fields=color_pref_result.dimension.consumed_knowledge_fields,
                reasons=color_pref_result.dimension.reasons,
                evidence_notes=color_pref_result.dimension.evidence_notes,
            ),
            tuple(consumed_rules),
        )
    if verified_mats & set(excluded_materials):
        consumed_personal.append("preferences.explicit_style_preferences.excluded_materials")
        return (
            DimensionEvaluation(
                dimension="personal_footwear_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_excluded_material",),
            ),
            tuple(consumed_rules),
        )
    if cat_tokens & set(excluded_garment_categories):
        consumed_personal.append("preferences.excluded_garment_categories")
        return (
            DimensionEvaluation(
                dimension="personal_footwear_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=tuple(consumed_personal),
                reasons=("matches_excluded_footwear_category",),
            ),
            (),
        )
    if cand_aesthetics & set(disliked_aesthetics):
        consumed_personal.append("preferences.explicit_style_preferences.disliked_aesthetics")
        return (
            DimensionEvaluation(
                dimension="personal_footwear_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_disliked_aesthetic",),
            ),
            tuple(consumed_rules),
        )

    # Positive alignment
    positive_reasons: list[str] = []
    evidence_notes: list[str] = []
    if color_pref_result is not None and color_pref_result.dimension.status == SUPPORTED_COMPATIBLE:
        for cpf in color_pref_result.dimension.consumed_personal_fields:
            if cpf not in consumed_personal:
                consumed_personal.append(cpf)
        for reason in color_pref_result.dimension.reasons:
            if reason not in positive_reasons:
                positive_reasons.append(reason)
    if cat_tokens & set(preferred_garment_categories):
        consumed_personal.append("preferences.preferred_garment_categories")
        positive_reasons.append("matches_preferred_footwear_category")
    if verified_mats & set(preferred_materials):
        consumed_personal.append("preferences.explicit_style_preferences.preferred_materials")
        positive_reasons.append("matches_preferred_material")
    if cand_aesthetics & set(preferred_aesthetics):
        consumed_personal.append("preferences.explicit_style_preferences.preferred_aesthetics")
        positive_reasons.append("matches_preferred_aesthetic")

    if positive_reasons:
        return (
            DimensionEvaluation(
                dimension="personal_footwear_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=tuple(positive_reasons),
                evidence_notes=tuple(evidence_notes),
            ),
            tuple(consumed_rules),
        )

    if not learning_controls.enabled:
        evidence_notes.append("learning_paused_explicit_preferences_only")

    return (
        DimensionEvaluation(
            dimension="personal_footwear_preference_alignment",
            status=UNKNOWN,
            missing_personal_fields=("preferences.explicit_style_preferences",),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
            evidence_notes=tuple(evidence_notes),
        ),
        tuple(consumed_rules),
    )


# ---------------------------------------------------------------------------
# 7. Combined Footwear Evaluator
# ---------------------------------------------------------------------------


def evaluate_footwear_candidate(
    *,
    candidate_id: str,
    source_kind: str,
    canonical_id: str | None,
    candidate_attrs: Mapping[str, Any],
    knowledge_concept_queries: Sequence[str],
    matched_items: Sequence[ResolvedKnowledgeItem],
    knowledge_result: KnowledgeResolutionResult,
    ffo_bridge_result: ProductFfoBridgeResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    color_evaluation: ColorEvaluationResult | None = None,
    clothing_sizes: Sequence[Mapping[str, Any]] = (),
    candidate_size_label: str | None = None,
    candidate_brand: str | None = None,
    footwear_dimensions: Mapping[str, Any] = MappingProxyType({}),
    practical_features: Mapping[str, bool] = MappingProxyType({}),
    bottom_concept: str | None = None,
    bottom_silhouette: str | None = None,
    top_concept: str | None = None,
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
    preferred_aesthetics: tuple[str, ...] = (),
    disliked_aesthetics: tuple[str, ...] = (),
    preferred_colors: tuple[str, ...] = (),
    disliked_colors: tuple[str, ...] = (),
    cleared_color_preferences: bool = False,
    learning_controls: LearningControls = LearningControls(),
    is_synthetic: bool = False,
) -> FootwearEvaluationResult:
    """Evaluate one footwear candidate across all 7 non-scored D3.4 dimensions."""
    ident_eval, ident_dim, ident_rules = resolve_footwear_identity(
        canonical_id=canonical_id,
        subcategory=_norm(candidate_attrs.get("subcategory")),
        knowledge_concept_queries=knowledge_concept_queries,
        matched_items=matched_items,
        ffo_bridge_result=ffo_bridge_result,
    )
    attr_states, attr_dim, attr_rules = resolve_footwear_attributes(
        source_kind=source_kind,
        candidate_attrs=candidate_attrs,
        identity_eval=ident_eval,
        matched_items=matched_items,
    )
    fit_dim, fit_d2 = evaluate_footwear_physical_fit_and_comfort(
        attribute_states=attr_states,
        clothing_sizes=clothing_sizes,
        candidate_size_label=candidate_size_label,
        candidate_brand=candidate_brand,
        footwear_dimensions=footwear_dimensions,
        practical_restrictions=practical_restrictions,
        body_evaluation=body_evaluation,
        is_synthetic=is_synthetic,
    )
    compat_dim, compat_rules = evaluate_footwear_outfit_compatibility(
        attribute_states=attr_states,
        matched_items=matched_items,
        color_evaluation=color_evaluation,
        bottom_concept=bottom_concept,
        bottom_silhouette=bottom_silhouette,
        top_concept=top_concept,
        candidate_aesthetic=candidate_aesthetic,
        occasion=occasion,
        preferred_occasions=preferred_occasions,
    )
    prac_dim, prac_rules = evaluate_footwear_practical_suitability(
        attribute_states=attr_states,
        practical_features=practical_features,
        practical_restrictions=practical_restrictions,
        occasion=occasion,
        preferred_occasions=preferred_occasions,
        candidate_occasion=candidate_occasion,
        request_budget_cap=request_budget_cap,
        request_budget_currency=request_budget_currency,
        candidate_price=candidate_price,
        candidate_currency=candidate_currency,
    )
    pref_dim, pref_rules = evaluate_footwear_preference_alignment(
        attribute_states=attr_states,
        matched_items=matched_items,
        knowledge_result=knowledge_result,
        candidate_colors=candidate_colors,
        candidate_aesthetic=candidate_aesthetic,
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
    )

    # Development-only source claims may add bounded clarification, never score or eligibility.
    draft_claims = []
    for item in matched_items:
        if (item.doc_id != RULE_K11_FOOTWEAR_ID or item.lifecycle_status != "draft"
                or item.usage_purpose != "internal_inspection" or not item.eligibility.internal_inspection_allowed
                or item.eligibility.customer_eligible):
            continue
        for claim in item.claims:
            if (claim.claim_id.startswith("draft-r9e2bc-") and claim.support == "limited"
                    and claim.evidence and all(e.resolved and e.kind == "external" and e.locator for e in claim.evidence)):
                draft_claims.append((item, claim))
    if draft_claims:
        dims = [
            ("footwear_physical_fit_and_comfort", fit_dim),
            ("footwear_practical_and_contextual_suitability", prac_dim),
        ]
        for name, dim in dims:
            applicable = []
            for item, claim in draft_claims:
                cid = claim.claim_id
                if cid.endswith("01") and name == "footwear_physical_fit_and_comfort" and (candidate_size_label is None or not footwear_dimensions):
                    applicable.append((item, claim))
                elif cid.endswith("02") and name == "footwear_practical_and_contextual_suitability" and any(x in " ".join(str(v or "").casefold() for v in (occasion, candidate_occasion, candidate_attrs.get("activity"))) for x in ("hike", "trail")):
                    applicable.append((item, claim))
                elif cid.endswith("03") and name == "footwear_practical_and_contextual_suitability" and any(x in (practical_restrictions or "").casefold() for x in ("wet", "ice", "snow", "uneven", "traction")):
                    applicable.append((item, claim))
                elif cid.endswith("04") and name == "footwear_practical_and_contextual_suitability" and not (candidate_attrs.get("upper_material") or candidate_attrs.get("material")):
                    applicable.append((item, claim))
            if applicable:
                fields = tuple(f"{item.doc_id}.claims.{claim.claim_id}.{field}" for item, claim in applicable for field in ("statement", "evidence"))
                updated = replace(dim,
                    consumed_knowledge_fields=tuple(dict.fromkeys((*dim.consumed_knowledge_fields, *fields))),
                    evidence_notes=tuple(dict.fromkeys((*dim.evidence_notes, "conditional_draft_footwear_claims_inform_unknowns"))),
                )
                if name == "footwear_physical_fit_and_comfort": fit_dim = updated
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
                reasons=("no_footwear_knowledge_matched",),
            )
        elif eligible_items:
            elig_dim = DimensionEvaluation(
                dimension="knowledge_eligibility",
                status=SUPPORTED_FEASIBLE,
                rule_id=eligible_items[0].doc_id,
                reasons=("eligible_published_footwear_knowledge",),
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
        dict.fromkeys([*ident_rules, *attr_rules, *compat_rules, *prac_rules, *pref_rules])
    )
    return FootwearEvaluationResult(
        candidate_id=candidate_id,
        classification=classification,
        internal_eligible=internal_eligible,
        customer_eligible=customer_eligible,
        identity_evaluation=ident_eval,
        attribute_states=attr_states,
        footwear_identity_resolution=ident_dim,
        footwear_construction_and_attributes=attr_dim,
        footwear_physical_fit_and_comfort=fit_dim,
        footwear_outfit_compatibility=compat_dim,
        footwear_practical_and_contextual_suitability=prac_dim,
        personal_footwear_preference_alignment=pref_dim,
        knowledge_eligibility=elig_dim,
        color_evaluation=color_evaluation,
        consumed_rules=all_rules,
        d2_connections_used=fit_d2,
    )
