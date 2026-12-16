"""Garment Intelligence (Module 4 — D3.3).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D3.3):
- Reuses D1 `KnowledgeResolver`, `ProductFfoBridgeResult`, D2.6
  `BodyAppearanceResult`, D3.2 `ColorEvaluationResult`, and D2
  `DimensionEvaluation` / `VALID_DIMENSION_STATUSES`.
- Evaluates canonical garment identity (`exact`, `equivalent`, `related`,
  `narrower`, `ambiguous`, `unknown`) without transferring unsupported
  construction requirements between non-equivalent identities.
- Separates actual `product` / `wardrobe` / `outfit` attributes from
  `ffo_generic` canonical knowledge, `inferred` information, and `unknown`
  information. Missing candidate material on a product or wardrobe item
  never promotes generic FFO material (e.g. `leather` on `chelsea-boots`)
  to a verified property of that item.
- Enforces `POL-13` (body proportion/posture silhouette) and `POL-14`
  (physical garment fit requires candidate garment dimensions and
  authorized fit semantics; never inferred from body shape or size labels).
- Consumes eligible published FFO garment knowledge (`rule-fitted-wide-balanced`,
  `rel-denim-made-from-cotton`, published garment/fit/silhouette/material/pattern
  terms) while failing closed on draft/reviewed/deprecated knowledge and
  isolating `test_only` receipts.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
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
from app.domain.services.body_evaluation import (
    BODY_MEASUREMENT_FIELDS,
    BodyAppearanceResult,
)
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

RULE_FITTED_WIDE_BALANCED_ID = "rule-fitted-wide-balanced"
REL_DENIM_MADE_FROM_COTTON_ID = "rel-denim-made-from-cotton"
RULE_BODY_TO_GARMENT_ID = "rule-body-to-garment-relationship"
RULE_K11_GARMENT_COMBINATION_ID = "rule-k11-garment-combination"

GARMENT_EVALUATION_DIMENSIONS: tuple[str, ...] = (
    "garment_identity_resolution",
    "garment_construction_and_attributes",
    "body_and_physical_fit",
    "silhouette_and_compatibility",
    "material_and_practical_suitability",
    "personal_garment_preference_alignment",
    "knowledge_eligibility",
)

SUPPORTED_GARMENT_ATTRIBUTES: tuple[str, ...] = (
    "category",
    "subcategory",
    "garment_family",
    "construction",
    "cut",
    "fit",
    "silhouette",
    "length",
    "volume",
    "neckline",
    "collar",
    "sleeve",
    "material",
    "pattern",
    "formality",
    "layering",
)

_NON_EQUIVALENT_MAPPING_KINDS = frozenset({"related", "narrower", "approximate", "ambiguous", "unknown"})
_OPERATIONAL_SOURCE_KINDS = frozenset({"catalog_product", "wardrobe_item"})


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
class GarmentAttributeState:
    """Resolved provenance-preserving state for one garment attribute."""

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
class GarmentIdentityEvaluation:
    """Resolved canonical garment identity and mapping-restriction state."""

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
class GarmentEvaluationResult:
    """Non-scored, dimension-separated Garment Intelligence output (D3.3)."""

    candidate_id: str
    classification: str
    internal_eligible: bool
    customer_eligible: bool
    identity_evaluation: GarmentIdentityEvaluation
    attribute_states: Mapping[str, GarmentAttributeState]
    garment_identity_resolution: DimensionEvaluation
    garment_construction_and_attributes: DimensionEvaluation
    body_and_physical_fit: DimensionEvaluation
    silhouette_and_compatibility: DimensionEvaluation
    material_and_practical_suitability: DimensionEvaluation
    personal_garment_preference_alignment: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    color_evaluation: ColorEvaluationResult | None
    consumed_rules: tuple[str, ...]
    consumed_personal_fields: tuple[str, ...]
    d2_connections_used: tuple[str, ...]
    unknown_or_missing_inputs: tuple[str, ...]
    policy_or_knowledge_blockers: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "attribute_states", _freeze_value(self.attribute_states))


# ---------------------------------------------------------------------------
# Identity & Attribute Resolution
# ---------------------------------------------------------------------------


def _find_primary_garment_item(
    *,
    canonical_id: str | None,
    subcategory: str | None,
    knowledge_concept_queries: Sequence[str],
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[str | None, ResolvedKnowledgeItem | None]:
    """Find the primary garment/footwear/material/fit concept item if any."""
    candidates_in_order: list[str] = []
    for raw in (canonical_id, subcategory, *knowledge_concept_queries):
        norm = _norm(raw)
        if norm and norm not in candidates_in_order:
            candidates_in_order.append(norm)

    for q in candidates_in_order:
        q_key = _norm_key(q)
        for item in matched_items:
            if item.doc_type == "rule":
                continue
            req_norm = _norm(item.requested_concept)
            canon_norm = _norm(item.identity.canonical_id)
            if req_norm == q or canon_norm == q or _norm_key(canon_norm) == q_key:
                return q, item
    for item in matched_items:
        if item.doc_type != "rule" and item.identity.entity_kind in (
            "garment",
            "footwear",
            "accessory",
            "bag",
            "jewelry",
            "material",
            "textile",
        ):
            return _norm(item.requested_concept), item
    return (candidates_in_order[0] if candidates_in_order else None), None


def resolve_garment_identity(
    *,
    canonical_id: str | None,
    subcategory: str | None,
    knowledge_concept_queries: Sequence[str],
    matched_items: Sequence[ResolvedKnowledgeItem],
    ffo_bridge_result: ProductFfoBridgeResult | None = None,
) -> tuple[GarmentIdentityEvaluation, DimensionEvaluation]:
    """Resolve canonical garment identity while preserving mapping restrictions."""
    raw_query, item = _find_primary_garment_item(
        canonical_id=canonical_id,
        subcategory=subcategory,
        knowledge_concept_queries=knowledge_concept_queries,
        matched_items=matched_items,
    )

    if item is None:
        # Check ffo_bridge_result for non-exact or unmapped hints without fabricating FFO doc eligibility
        if ffo_bridge_result is not None and ffo_bridge_result.concepts:
            primary_bridge = ffo_bridge_result.concepts[0]
            restricted = primary_bridge.mapping_kind in _NON_EQUIVALENT_MAPPING_KINDS
            ident = GarmentIdentityEvaluation(
                raw_query=raw_query or primary_bridge.raw_value,
                canonical_id=primary_bridge.canonical_id,
                entity_kind=primary_bridge.entity_kind,
                resolution_kind=primary_bridge.mapping_kind,
                mapping_restricted=restricted,
                doc_id=None,
                lifecycle_status=None,
                eligible=False,
                customer_eligible=False,
                internal_inspection_allowed=False,
                eligibility_reason="bridge_only_no_resolved_ffo_item",
                is_test_only=False,
            )
            dim = DimensionEvaluation(
                dimension="garment_identity_resolution",
                status=SUPPORTED_CONSTRAINT if restricted else UNKNOWN,
                missing_candidate_fields=("knowledge_items",),
                reasons=(
                    "non_exact_bridge_mapping_restricted"
                    if restricted
                    else GAP_MISSING_APPLICABLE_PRINCIPLE,
                ),
            )
            return ident, dim

        ident = GarmentIdentityEvaluation(
            raw_query=raw_query,
            canonical_id=None,
            entity_kind=None,
            resolution_kind="unknown",
            mapping_restricted=True,
            doc_id=None,
            lifecycle_status=None,
            eligible=False,
            customer_eligible=False,
            internal_inspection_allowed=False,
            eligibility_reason="no_matching_garment_concept",
            is_test_only=False,
        )
        dim = DimensionEvaluation(
            dimension="garment_identity_resolution",
            status=UNKNOWN,
            missing_candidate_fields=("canonical_id",) if not raw_query else (),
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        )
        return ident, dim

    res_kind = item.identity.resolution_kind
    # Check if bridge recorded a narrower/related/ambiguous mapping for the same concept
    if ffo_bridge_result is not None:
        for bm in ffo_bridge_result.concepts:
            if (
                _norm_key(bm.canonical_id) == _norm_key(item.identity.canonical_id)
                and bm.mapping_kind in _NON_EQUIVALENT_MAPPING_KINDS
                and res_kind in ("exact", "equivalent")
            ):
                res_kind = bm.mapping_kind
                break

    restricted = res_kind in _NON_EQUIVALENT_MAPPING_KINDS
    is_test_only = "test_only_isolated_trust" in item.eligibility.restrictions
    ident = GarmentIdentityEvaluation(
        raw_query=raw_query,
        canonical_id=item.identity.canonical_id,
        entity_kind=item.identity.entity_kind,
        resolution_kind=res_kind,
        mapping_restricted=restricted,
        doc_id=item.doc_id,
        lifecycle_status=item.lifecycle_status,
        eligible=item.eligibility.eligible,
        customer_eligible=item.eligibility.customer_eligible,
        internal_inspection_allowed=item.eligibility.internal_inspection_allowed,
        eligibility_reason=item.eligibility.reason,
        is_test_only=is_test_only,
    )

    if is_test_only:
        return ident, DimensionEvaluation(
            dimension="garment_identity_resolution",
            status=POLICY_BLOCKED,
            consumed_knowledge_fields=(item.doc_id,) if item.doc_id else (),
            policy_blockers=("test_only_receipt_isolated_from_customer",),
            reasons=(item.eligibility.reason or "test_only_isolated",),
        )
    if res_kind == "ambiguous":
        return ident, DimensionEvaluation(
            dimension="garment_identity_resolution",
            status=CONFLICTING_INFORMATION,
            reasons=("ambiguous_garment_identity_mapping",),
        )
    if res_kind == "unknown":
        return ident, DimensionEvaluation(
            dimension="garment_identity_resolution",
            status=UNKNOWN,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        )
    if not item.eligibility.eligible:
        return ident, DimensionEvaluation(
            dimension="garment_identity_resolution",
            status=INELIGIBLE_KNOWLEDGE,
            consumed_knowledge_fields=(item.doc_id,) if item.doc_id else (),
            policy_blockers=(item.eligibility.reason or "ineligible_knowledge",),
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )
    if restricted:
        return ident, DimensionEvaluation(
            dimension="garment_identity_resolution",
            status=SUPPORTED_CONSTRAINT,
            rule_id=item.doc_id,
            consumed_knowledge_fields=(f"{item.doc_id}.canonical_id",) if item.doc_id else (),
            reasons=(f"non_equivalent_garment_mapping:{res_kind}",),
            evidence_notes=("construction_requirements_not_transferred_across_non_equivalent_mapping",),
        )
    return ident, DimensionEvaluation(
        dimension="garment_identity_resolution",
        status=SUPPORTED_FEASIBLE,
        rule_id=item.doc_id,
        consumed_knowledge_fields=(f"{item.doc_id}.canonical_id",) if item.doc_id else (),
        reasons=(f"garment_identity_resolved:{res_kind}",),
    )


def resolve_garment_attributes(
    *,
    source_kind: str,
    candidate_attrs: Mapping[str, Any],
    identity_eval: GarmentIdentityEvaluation,
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[Mapping[str, GarmentAttributeState], DimensionEvaluation, tuple[str, ...]]:
    """Resolve garment attributes while separating candidate-specific vs generic FFO knowledge."""
    is_operational = source_kind in _OPERATIONAL_SOURCE_KINDS
    cand_source: Literal["product", "wardrobe", "outfit", "ffo_generic"] = (
        "product"
        if source_kind == "catalog_product"
        else "wardrobe"
        if source_kind == "wardrobe_item"
        else "outfit"
        if source_kind == "outfit_combination"
        else "ffo_generic"
    )

    eligible_non_rule_items = [
        item
        for item in matched_items
        if item.doc_type != "rule"
        and item.eligibility.eligible
        and item.eligibility.internal_inspection_allowed
    ]

    states: dict[str, GarmentAttributeState] = {}
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []
    conflicts: list[str] = []
    missing_attrs: list[str] = []

    for attr in SUPPORTED_GARMENT_ATTRIBUTES:
        raw_cand = candidate_attrs.get(attr)
        if attr in ("material", "construction"):
            norm_cand: str | tuple[str, ...] | None = _norm_seq(raw_cand) or None
        else:
            norm_cand = _norm(raw_cand)

        # Look up generic FFO attribute from eligible matched items (only if identity mapping is not restricted)
        generic_val: str | tuple[str, ...] | None = None
        generic_doc_id: str | None = None
        if not identity_eval.mapping_restricted or attr in ("fit", "silhouette", "pattern", "material"):
            for item in eligible_non_rule_items:
                # For non-equivalent primary garment identity, do not transfer garment construction defaults
                if (
                    identity_eval.mapping_restricted
                    and item.doc_id == identity_eval.doc_id
                    and attr in ("construction", "cut", "length", "volume", "neckline", "collar", "sleeve", "layering", "material")
                ):
                    continue
                if attr in item.attributes:
                    raw_ffo = item.attributes.get(attr)
                    if attr in ("material", "construction"):
                        parsed = _norm_seq(raw_ffo)
                        generic_val = parsed[0] if len(parsed) == 1 else (parsed or None)
                    else:
                        generic_val = _norm(raw_ffo)
                    if generic_val is not None:
                        generic_doc_id = item.doc_id
                        break
                # Special mappings for FFO payload keys
                if attr == "garment_family" and "family" in item.attributes:
                    generic_val = _norm(item.attributes.get("family"))
                    if generic_val is not None:
                        generic_doc_id = item.doc_id
                        break
                if attr == "fit" and item.identity.entity_kind == "fit" and "name" in item.attributes:
                    generic_val = _norm(item.attributes.get("name"))
                    if generic_val is not None:
                        generic_doc_id = item.doc_id
                        break
                if attr == "silhouette" and item.identity.entity_kind == "silhouette" and "name" in item.attributes:
                    generic_val = _norm(item.attributes.get("name"))
                    if generic_val is not None:
                        generic_doc_id = item.doc_id
                        break
                if attr == "pattern" and item.identity.entity_kind == "pattern" and "name" in item.attributes:
                    generic_val = _norm(item.attributes.get("name"))
                    if generic_val is not None:
                        generic_doc_id = item.doc_id
                        break
                if attr == "material" and item.identity.entity_kind in ("material", "textile") and "name" in item.attributes:
                    generic_val = _norm(item.attributes.get("name"))
                    if generic_val is not None:
                        generic_doc_id = item.doc_id
                        break

        if norm_cand is not None:
            cand_cmp = set(norm_cand) if isinstance(norm_cand, tuple) else {norm_cand}
            gen_cmp = (
                set(generic_val)
                if isinstance(generic_val, tuple)
                else ({generic_val} if generic_val is not None else set())
            )
            has_conflict = bool(gen_cmp and not (cand_cmp & gen_cmp))
            conflict_detail = (
                f"candidate_{attr}={norm_cand!r}_differs_from_ffo_generic={generic_val!r}"
                if has_conflict
                else None
            )
            if has_conflict:
                conflicts.append(attr)
            if generic_doc_id:
                consumed_knowledge.append(f"{generic_doc_id}.{attr}")
                if generic_doc_id not in consumed_rules:
                    consumed_rules.append(generic_doc_id)
            states[attr] = GarmentAttributeState(
                attribute_name=attr,
                raw_value=raw_cand,
                normalized_value=norm_cand[0] if isinstance(norm_cand, tuple) and len(norm_cand) == 1 else norm_cand,
                source=cand_source,
                verified_for_candidate=True,
                generic_ffo_value=generic_val,
                conflict=has_conflict,
                conflict_detail=conflict_detail,
                doc_id=generic_doc_id,
                eligibility_status="eligible_internal" if generic_doc_id else None,
            )
        elif generic_val is not None:
            # CRITICAL (D3.3): For operational products/wardrobe items, generic FFO attributes
            # (especially typical material like 'leather' on 'chelsea-boots') are NOT verified
            # properties of the actual product! Only ffo_concept evaluation treats them as
            # verified for the abstract concept itself.
            verified = not is_operational
            consumed_knowledge.append(f"{generic_doc_id}.{attr}")
            if generic_doc_id and generic_doc_id not in consumed_rules:
                consumed_rules.append(generic_doc_id)
            states[attr] = GarmentAttributeState(
                attribute_name=attr,
                raw_value=generic_val,
                normalized_value=generic_val,
                source="ffo_generic",
                verified_for_candidate=verified,
                generic_ffo_value=generic_val,
                conflict=False,
                doc_id=generic_doc_id,
                eligibility_status="eligible_internal",
            )
        else:
            missing_attrs.append(attr)
            states[attr] = GarmentAttributeState(
                attribute_name=attr,
                raw_value=None,
                normalized_value=None,
                source="unknown",
                verified_for_candidate=False,
            )

    verified_count = sum(1 for st in states.values() if st.verified_for_candidate)
    if conflicts:
        dim = DimensionEvaluation(
            dimension="garment_construction_and_attributes",
            status=CONFLICTING_INFORMATION,
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
            missing_candidate_fields=tuple(missing_attrs),
            reasons=tuple(f"attribute_conflict:{a}" for a in conflicts),
            evidence_notes=("candidate_specific_attribute_preserved_over_ffo_generic",),
        )
    elif verified_count > 0:
        dim = DimensionEvaluation(
            dimension="garment_construction_and_attributes",
            status=INFORMATION_AVAILABLE,
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
            missing_candidate_fields=tuple(missing_attrs),
            reasons=("verified_garment_attributes_resolved",),
            evidence_notes=(
                ("generic_ffo_attributes_kept_separate_from_unverified_product_fields",)
                if is_operational
                else ()
            ),
        )
    else:
        dim = DimensionEvaluation(
            dimension="garment_construction_and_attributes",
            status=UNKNOWN,
            missing_candidate_fields=tuple(missing_attrs),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )

    return MappingProxyType(states), dim, tuple(consumed_rules)


# ---------------------------------------------------------------------------
# Body & Physical Fit Integration (D2.6 + POL-13 / POL-14)
# ---------------------------------------------------------------------------


def evaluate_body_and_physical_fit(
    *,
    fashion_category: str,
    body_evaluation: BodyAppearanceResult | None,
    clothing_sizes: tuple[Mapping[str, Any], ...],
    garment_measurements_cm: Mapping[str, float],
    ease_allowance_cm: Mapping[str, float],
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate physical garment fit while enforcing POL-14 and D2.6 boundaries."""
    if fashion_category in ("color_palette", "aesthetic"):
        return (
            DimensionEvaluation(
                dimension="body_and_physical_fit",
                status=NOT_EVALUATED,
                reasons=("physical_fit_not_applicable_to_color_or_aesthetic",),
            ),
            (),
        )

    if fashion_category == "accessory":
        return (
            DimensionEvaluation(
                dimension="body_and_physical_fit",
                status=UNSUPPORTED_KNOWLEDGE,
                policy_blockers=("m4_8_accessory_construction_unrepresentable_in_schema",),
                reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
            ),
            (),
        )

    d2_used: list[str] = []
    consumed_personal: list[str] = []
    missing_cand: list[str] = []

    if not garment_measurements_cm:
        missing_cand.append("candidate.garment_measurements_cm")
    if not ease_allowance_cm:
        missing_cand.append("candidate.ease_allowance_cm")

    if body_evaluation is not None:
        d2_used.append("d2_6_body_evaluation.physical_garment_fit_feasibility")
        for fname in (
            "body_type",
            "body_shape",
            "torso_leg_proportion",
            "shoulder_slope",
            "usual_posture_appearance",
        ):
            fstate = body_evaluation.body_input.fields.get(fname)
            if fstate is not None and fstate.status == "available":
                consumed_personal.append(f"appearance.body.{fname}")
        for mname in BODY_MEASUREMENT_FIELDS:
            mstate = body_evaluation.body_input.fields.get(mname)
            if mstate is not None and mstate.status == "available":
                consumed_personal.append(f"appearance.body.{mname}")
        for pname, pstate in body_evaluation.body_input.derived_proportions.items():
            if pstate.status == "available":
                consumed_personal.append(f"appearance.body.proportions.{pname}")

        # Check if any D2.6 body candidate evaluation exists
        if body_evaluation.candidate_evaluations:
            fit_dim = body_evaluation.candidate_evaluations[0].physical_garment_fit_feasibility
            return (
                DimensionEvaluation(
                    dimension="body_and_physical_fit",
                    status=fit_dim.status,
                    consumed_personal_fields=tuple(dict.fromkeys([*consumed_personal, *fit_dim.consumed_personal_fields])),
                    missing_personal_fields=fit_dim.missing_personal_fields,
                    missing_candidate_fields=tuple(dict.fromkeys([*missing_cand, *fit_dim.missing_candidate_fields])),
                    policy_blockers=fit_dim.policy_blockers,
                    reasons=fit_dim.reasons,
                    evidence_notes=("connected_d2_6_physical_fit_boundary",),
                ),
                tuple(d2_used),
            )

        return (
            DimensionEvaluation(
                dimension="body_and_physical_fit",
                status=POLICY_BLOCKED,
                rule_id="policy:POL-14_size_and_fit_blocked",
                consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
                missing_candidate_fields=tuple(missing_cand),
                policy_blockers=("POL-14", "KE9A_physical_fit_rules_draft_only"),
                reasons=(
                    "Physical garment fit cannot be inferred from body shape, measurements, "
                    "or size labels alone without candidate garment dimensions and published "
                    "fit/ease semantics (POL-14).",
                ),
                evidence_notes=("connected_d2_6_body_evaluation_no_candidate_queries",),
            ),
            tuple(d2_used),
        )

    if not clothing_sizes:
        return (
            DimensionEvaluation(
                dimension="body_and_physical_fit",
                status=UNKNOWN,
                missing_personal_fields=("lifestyle.clothing_sizes", "body_evaluation"),
                missing_candidate_fields=tuple(missing_cand),
                reasons=(GAP_MISSING_PERSONAL_INFO,),
            ),
            (),
        )

    # Size labels alone cannot establish physical fit under POL-14
    return (
        DimensionEvaluation(
            dimension="body_and_physical_fit",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-14_size_and_fit_blocked",
            consumed_personal_fields=("lifestyle.clothing_sizes",),
            missing_candidate_fields=tuple(missing_cand),
            policy_blockers=("POL-14",),
            reasons=(
                "Physical garment fit is blocked under POL-14: size labels alone cannot "
                "establish physical fit without garment measurement charts and ease rules.",
            ),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# Silhouette & Outfit Compatibility (rule-fitted-wide-balanced + POL-13)
# ---------------------------------------------------------------------------


def evaluate_silhouette_and_compatibility(
    *,
    fashion_category: str,
    top_fit: str | None,
    bottom_silhouette: str | None,
    top_concept: str | None,
    bottom_concept: str | None,
    matched_items: Sequence[ResolvedKnowledgeItem],
    body_evaluation: BodyAppearanceResult | None,
) -> tuple[DimensionEvaluation, tuple[str, ...], tuple[str, ...]]:
    """Evaluate silhouette and garment compatibility using eligible published rules."""
    d2_used: list[str] = []
    consumed_rules: list[str] = []

    # Fail closed if an ineligible rule was explicitly queried
    for item in matched_items:
        if item.doc_type == "rule" and not item.eligibility.eligible:
            return (
                DimensionEvaluation(
                    dimension="silhouette_and_compatibility",
                    status=INELIGIBLE_KNOWLEDGE,
                    consumed_knowledge_fields=(item.doc_id,) if item.doc_id else (),
                    policy_blockers=(item.eligibility.reason or "ineligible_rule",),
                    reasons=(GAP_INELIGIBLE_EVIDENCE,),
                ),
                (),
                (),
            )

    if fashion_category == "outfit":
        for item in matched_items:
            if (
                item.doc_id == RULE_FITTED_WIDE_BALANCED_ID
                and item.eligibility.eligible
                and item.eligibility.internal_inspection_allowed
            ):
                when = item.attributes.get("when") or {}
                effect = item.attributes.get("effect")
                req_top = _norm(when.get("top"))
                req_bottom = _norm(when.get("bottom"))

                cand_top = _norm(top_fit)
                cand_bottom = _norm(bottom_silhouette)
                consumed_fields = [f"{item.doc_id}.when", f"{item.doc_id}.effect"]

                # Derive from eligible component terms if explicit top_fit/bottom_silhouette omitted
                if not cand_top and top_concept:
                    tc_norm = _norm(top_concept)
                    for m_item in matched_items:
                        if (
                            m_item.doc_type != "rule"
                            and m_item.eligibility.eligible
                            and m_item.eligibility.internal_inspection_allowed
                            and (_norm(m_item.requested_concept) == tc_norm or _norm(m_item.identity.canonical_id) == tc_norm)
                        ):
                            derived_fit = _norm(m_item.attributes.get("fit"))
                            if derived_fit:
                                cand_top = derived_fit
                                consumed_fields.append(f"{m_item.doc_id}.fit")
                                if m_item.doc_id and m_item.doc_id not in consumed_rules:
                                    consumed_rules.append(m_item.doc_id)
                                break

                if not cand_bottom and bottom_concept:
                    bc_norm = _norm(bottom_concept)
                    for m_item in matched_items:
                        if (
                            m_item.doc_type != "rule"
                            and m_item.eligibility.eligible
                            and m_item.eligibility.internal_inspection_allowed
                            and (_norm(m_item.requested_concept) == bc_norm or _norm(m_item.identity.canonical_id) == bc_norm)
                        ):
                            derived_sil = _norm(m_item.attributes.get("silhouette"))
                            if derived_sil:
                                cand_bottom = derived_sil
                                consumed_fields.append(f"{m_item.doc_id}.silhouette")
                                if m_item.doc_id and m_item.doc_id not in consumed_rules:
                                    consumed_rules.append(m_item.doc_id)
                                break

                if not cand_top or not cand_bottom:
                    missing = []
                    if not cand_top:
                        missing.append("top_fit")
                    if not cand_bottom:
                        missing.append("bottom_silhouette")
                    return (
                        DimensionEvaluation(
                            dimension="silhouette_and_compatibility",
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
                            dimension="silhouette_and_compatibility",
                            status=SUPPORTED_COMPATIBLE,
                            rule_id=item.doc_id,
                            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_fields)),
                            reasons=(f"ffo_rule_matched:{effect or 'balanced_volume'}",),
                            evidence_notes=(
                                ("internal_published_ffo_consumption_customer_gate_dormant",)
                                if not item.eligibility.customer_eligible
                                else ()
                            ),
                        ),
                        tuple(dict.fromkeys(consumed_rules)),
                        (),
                    )

                return (
                    DimensionEvaluation(
                        dimension="silhouette_and_compatibility",
                        status=UNKNOWN,
                        rule_id=item.doc_id,
                        consumed_knowledge_fields=(f"{item.doc_id}.when",),
                        reasons=("outfit_rule_precondition_not_met",),
                    ),
                    (),
                    (),
                )

    if fashion_category == "garment" and body_evaluation is not None:
        d2_used.append("d2_6_body_evaluation.silhouette_relationship")
        if body_evaluation.candidate_evaluations:
            sil_dim = body_evaluation.candidate_evaluations[0].silhouette_relationship_evaluation
            return (
                DimensionEvaluation(
                    dimension="silhouette_and_compatibility",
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
                dimension="silhouette_and_compatibility",
                status=POLICY_BLOCKED,
                rule_id="policy:POL-13_body_proportion_posture_blocked",
                policy_blockers=("POL-13", "KE9A_silhouette_rules_draft_only"),
                reasons=(
                    "Body proportion and posture silhouette compatibility is blocked under POL-13.",
                ),
                evidence_notes=("connected_d2_6_body_evaluation_no_candidate_queries",),
            ),
            (),
            tuple(d2_used),
        )

    return (
        DimensionEvaluation(
            dimension="silhouette_and_compatibility",
            status=UNKNOWN,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        ),
        (),
        (),
    )


# ---------------------------------------------------------------------------
# Material & Practical Suitability
# ---------------------------------------------------------------------------


def _verified_candidate_materials(
    attribute_states: Mapping[str, GarmentAttributeState],
    matched_items: Sequence[ResolvedKnowledgeItem],
) -> tuple[set[str], set[str], tuple[str, ...], tuple[str, ...]]:
    """Return (verified_mats, generic_associated_mats, consumed_fields, consumed_rules).

    Generic MADE_FROM relationships (e.g. `rel-denim-made-from-cotton`) are kept
    strictly separate from verified candidate composition: they never prove that
    every denim garment contains cotton or is pure cotton.
    """
    mat_state = attribute_states.get("material")
    if mat_state is None or not mat_state.verified_for_candidate or mat_state.normalized_value is None:
        return set(), set(), (), ()

    cand_mats: tuple[str, ...]
    if isinstance(mat_state.normalized_value, tuple):
        cand_mats = mat_state.normalized_value
    else:
        cand_mats = (mat_state.normalized_value,)

    generic_ffo: tuple[tuple[str, str | None], ...] = ()
    if mat_state.source == "ffo_generic" and mat_state.generic_ffo_value:
        gval = mat_state.generic_ffo_value
        if isinstance(gval, tuple):
            generic_ffo = tuple((v, mat_state.doc_id) for v in gval if isinstance(v, str))
        elif isinstance(gval, str):
            generic_ffo = ((gval, mat_state.doc_id),)

    comp = resolve_material_composition(
        source_kind="ffo_concept" if mat_state.source == "ffo_generic" else "catalog_product",
        candidate_materials=cand_mats,
        generic_ffo_materials=generic_ffo,
        matched_items=matched_items,
    )
    consumed_fields = list(comp.consumed_knowledge_fields)
    consumed_rules = list(comp.consumed_rules)
    if mat_state.source == "ffo_generic" and mat_state.doc_id:
        f_ref = f"{mat_state.doc_id}.material"
        if f_ref not in consumed_fields:
            consumed_fields.insert(0, f_ref)
        if mat_state.doc_id not in consumed_rules:
            consumed_rules.insert(0, mat_state.doc_id)

    return (
        set(comp.verified_tokens),
        set(comp.generic_made_from_materials),
        tuple(dict.fromkeys(consumed_fields)),
        tuple(dict.fromkeys(consumed_rules)),
    )


def evaluate_material_and_practical_suitability(
    *,
    attribute_states: Mapping[str, GarmentAttributeState],
    matched_items: Sequence[ResolvedKnowledgeItem],
    practical_restrictions: str | None,
    occasion: str | None,
    preferred_occasions: tuple[str, ...],
    candidate_occasion: str | None,
    request_budget_cap: float | None,
    request_budget_currency: str | None,
    candidate_price: float | None,
    candidate_currency: str | None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate verified material restrictions, formality/occasion, and budget."""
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
                    dimension="material_and_practical_suitability",
                    status=CONFLICTING_INFORMATION,
                    consumed_personal_fields=("request.request_budget_cap", "request.request_budget_currency"),
                    reasons=("budget_currency_mismatch",),
                ),
                (),
            )
        if candidate_price > request_budget_cap:
            return (
                DimensionEvaluation(
                    dimension="material_and_practical_suitability",
                    status=SUPPORTED_INCOMPATIBLE,
                    consumed_personal_fields=("request.request_budget_cap",),
                    reasons=("exceeds_request_budget_cap",),
                ),
                (),
            )

    verified_mats, generic_associated_mats, mat_fields, mat_rules = _verified_candidate_materials(
        attribute_states, matched_items
    )
    consumed_knowledge.extend(mat_fields)
    consumed_rules.extend(mat_rules)

    mat_state = attribute_states.get("material")
    generic_ffo_mats: tuple[tuple[str, str | None], ...] = (
        ((str(mat_state.generic_ffo_value), mat_state.doc_id),)
        if mat_state is not None and mat_state.generic_ffo_value is not None
        else ()
    )
    comp_for_restr = resolve_material_composition(
        source_kind="ffo_concept" if (mat_state is not None and mat_state.source == "ffo_generic") else "catalog_product",
        candidate_materials=tuple(verified_mats) if (mat_state is not None and mat_state.verified_for_candidate) else (),
        generic_ffo_materials=generic_ffo_mats,
        matched_items=matched_items,
    )
    restr_dim, restr_rules = evaluate_material_practical_restrictions(
        dimension="material_and_practical_suitability",
        composition_state=comp_for_restr,
        practical_restrictions=practical_restrictions,
    )
    if restr_dim is not None:
        return restr_dim, tuple(dict.fromkeys([*consumed_rules, *restr_rules]))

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
        consumed_personal.append("request.occasion" if occasion else "preferences.preferred_occasions")
        if candidate_occasion == target_occasion or (
            cand_formality == "smart-casual" and target_occasion in ("smart_casual", "smart-casual", "office", "casual")
        ):
            return (
                DimensionEvaluation(
                    dimension="material_and_practical_suitability",
                    status=SUPPORTED_FEASIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=tuple(consumed_personal),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=("matches_target_occasion_or_formality",),
                ),
                tuple(consumed_rules),
            )

    if request_budget_cap is not None and candidate_price is not None:
        return (
            DimensionEvaluation(
                dimension="material_and_practical_suitability",
                status=SUPPORTED_FEASIBLE,
                consumed_personal_fields=("request.request_budget_cap",),
                reasons=("within_request_budget_cap",),
            ),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="material_and_practical_suitability",
            status=UNKNOWN,
            missing_personal_fields=("request.occasion", "request.weather", "request.request_budget_cap"),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# Personal Garment Preference Alignment
# ---------------------------------------------------------------------------


def evaluate_garment_preference_alignment(
    *,
    attribute_states: Mapping[str, GarmentAttributeState],
    matched_items: Sequence[ResolvedKnowledgeItem],
    knowledge_result: KnowledgeResolutionResult | None,
    candidate_colors: Sequence[str],
    candidate_aesthetic: str | None,
    preferred_garment_categories: tuple[str, ...],
    excluded_garment_categories: tuple[str, ...],
    preferred_fits: tuple[str, ...],
    preferred_materials: tuple[str, ...],
    excluded_materials: tuple[str, ...],
    preferred_patterns: tuple[str, ...],
    disliked_patterns: tuple[str, ...],
    preferred_aesthetics: tuple[str, ...],
    disliked_aesthetics: tuple[str, ...],
    preferred_colors: tuple[str, ...],
    disliked_colors: tuple[str, ...],
    cleared_color_preferences: bool = False,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate explicit personal preferences independently from physical fit & compatibility."""
    consumed_personal: list[str] = []
    consumed_knowledge: list[str] = []
    consumed_rules: list[str] = []

    eligible_items = [
        item
        for item in matched_items
        if item.eligibility.eligible and item.eligibility.internal_inspection_allowed
    ]

    # Color preferences via D3.2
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
        consumed_rules.extend(r for r in color_pref_result.consumed_rules if r not in consumed_rules)
        consumed_knowledge.extend(
            kf for kf in color_pref_result.consumed_knowledge_fields if kf not in consumed_knowledge
        )

    verified_mats, generic_associated_mats, mat_fields, mat_rules = _verified_candidate_materials(
        attribute_states, matched_items
    )
    consumed_knowledge.extend(f for f in mat_fields if f not in consumed_knowledge)
    consumed_rules.extend(r for r in mat_rules if r not in consumed_rules)

    cat_state = attribute_states.get("category")
    cand_category = (
        cat_state.normalized_value
        if cat_state is not None and cat_state.verified_for_candidate and isinstance(cat_state.normalized_value, str)
        else None
    )

    fit_state = attribute_states.get("fit")
    cand_fits: set[str] = set()
    if fit_state is not None and fit_state.verified_for_candidate and isinstance(fit_state.normalized_value, str):
        cand_fits.add(fit_state.normalized_value)
        if fit_state.source == "ffo_generic" and fit_state.doc_id:
            consumed_knowledge.append(f"{fit_state.doc_id}.name")
            if fit_state.doc_id not in consumed_rules:
                consumed_rules.append(fit_state.doc_id)

    pat_state = attribute_states.get("pattern")
    cand_patterns: set[str] = set()
    if pat_state is not None and pat_state.verified_for_candidate and isinstance(pat_state.normalized_value, str):
        cand_patterns.add(pat_state.normalized_value)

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

    # Check exclusions / dislikes first (fail-closed)
    if color_pref_result is not None and color_pref_result.dimension.status in (
        SUPPORTED_INCOMPATIBLE,
        CONFLICTING_INFORMATION,
    ):
        return (
            DimensionEvaluation(
                dimension="personal_garment_preference_alignment",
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
                dimension="personal_garment_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_excluded_material",),
            ),
            tuple(consumed_rules),
        )
    if generic_associated_mats & set(excluded_materials):
        consumed_personal.append("preferences.explicit_style_preferences.excluded_materials")
        return (
            DimensionEvaluation(
                dimension="personal_garment_preference_alignment",
                status=UNKNOWN,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                missing_candidate_fields=("material_composition",),
                reasons=("generic_composition_relationship_unverified_for_product",),
                evidence_notes=("generic_made_from_relationship_does_not_prove_product_composition",),
            ),
            tuple(consumed_rules),
        )
    if cand_patterns & set(disliked_patterns):
        consumed_personal.append("preferences.disliked_patterns")
        return (
            DimensionEvaluation(
                dimension="personal_garment_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=tuple(consumed_personal),
                reasons=("matches_disliked_pattern",),
            ),
            tuple(consumed_rules),
        )
    if cand_aesthetics & set(disliked_aesthetics):
        consumed_personal.append("preferences.explicit_style_preferences.disliked_aesthetics")
        return (
            DimensionEvaluation(
                dimension="personal_garment_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=tuple(consumed_personal),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_disliked_aesthetic",),
            ),
            tuple(consumed_rules),
        )
    if cand_category and cand_category in excluded_garment_categories:
        consumed_personal.append("preferences.excluded_garment_categories")
        return (
            DimensionEvaluation(
                dimension="personal_garment_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=tuple(consumed_personal),
                reasons=("matches_excluded_garment_category",),
            ),
            (),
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
        for note in color_pref_result.dimension.evidence_notes:
            if note not in evidence_notes:
                evidence_notes.append(note)
    if cand_category and cand_category in preferred_garment_categories:
        consumed_personal.append("preferences.preferred_garment_categories")
        positive_reasons.append("matches_preferred_garment_category")
    if verified_mats & set(preferred_materials):
        consumed_personal.append("preferences.explicit_style_preferences.preferred_materials")
        positive_reasons.append("matches_preferred_material")
    if cand_fits & set(preferred_fits):
        consumed_personal.append("preferences.preferred_fits")
        positive_reasons.append("matches_preferred_fit")
    if cand_patterns & set(preferred_patterns):
        consumed_personal.append("preferences.preferred_patterns")
        positive_reasons.append("matches_preferred_pattern")
    if cand_aesthetics & set(preferred_aesthetics):
        consumed_personal.append("preferences.explicit_style_preferences.preferred_aesthetics")
        positive_reasons.append("matches_preferred_aesthetic")

    if positive_reasons:
        return (
            DimensionEvaluation(
                dimension="personal_garment_preference_alignment",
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
        and cleared_color_preferences
        and color_pref_result.dimension.status == UNKNOWN
    ):
        return (
            DimensionEvaluation(
                dimension="personal_garment_preference_alignment",
                status=UNKNOWN,
                missing_personal_fields=color_pref_result.dimension.missing_personal_fields,
                reasons=color_pref_result.dimension.reasons,
                evidence_notes=color_pref_result.dimension.evidence_notes,
            ),
            tuple(consumed_rules),
        )

    return (
        DimensionEvaluation(
            dimension="personal_garment_preference_alignment",
            status=UNKNOWN,
            missing_personal_fields=("relevant_explicit_preferences",),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# Public Pure-Domain Entrypoint
# ---------------------------------------------------------------------------


def evaluate_garment_candidate(
    *,
    candidate_id: str,
    fashion_category: str,
    source_kind: str = "ffo_concept",
    canonical_id: str | None = None,
    candidate_attrs: Mapping[str, Any] = MappingProxyType({}),
    knowledge_concept_queries: Sequence[str] = (),
    matched_items: Sequence[ResolvedKnowledgeItem] = (),
    knowledge_result: KnowledgeResolutionResult | None = None,
    ffo_bridge_result: ProductFfoBridgeResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    color_evaluation: ColorEvaluationResult | None = None,
    clothing_sizes: tuple[Mapping[str, Any], ...] = (),
    garment_measurements_cm: Mapping[str, float] = MappingProxyType({}),
    ease_allowance_cm: Mapping[str, float] = MappingProxyType({}),
    top_fit: str | None = None,
    bottom_silhouette: str | None = None,
    top_concept: str | None = None,
    bottom_concept: str | None = None,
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
    preferred_fits: tuple[str, ...] = (),
    preferred_materials: tuple[str, ...] = (),
    excluded_materials: tuple[str, ...] = (),
    preferred_patterns: tuple[str, ...] = (),
    disliked_patterns: tuple[str, ...] = (),
    preferred_aesthetics: tuple[str, ...] = (),
    disliked_aesthetics: tuple[str, ...] = (),
    preferred_colors: tuple[str, ...] = (),
    disliked_colors: tuple[str, ...] = (),
    cleared_color_preferences: bool = False,
    learning_controls: LearningControls | None = None,
    is_synthetic: bool = False,
) -> GarmentEvaluationResult:
    """Evaluate one garment, footwear, material, accessory, or outfit candidate."""
    _ = learning_controls  # Preserved on contract; history learning never activated without consent

    identity_eval, identity_dim = resolve_garment_identity(
        canonical_id=canonical_id,
        subcategory=_norm(candidate_attrs.get("subcategory")),
        knowledge_concept_queries=knowledge_concept_queries,
        matched_items=matched_items,
        ffo_bridge_result=ffo_bridge_result,
    )

    attr_states, attr_dim, attr_rules = resolve_garment_attributes(
        source_kind=source_kind,
        candidate_attrs=candidate_attrs,
        identity_eval=identity_eval,
        matched_items=matched_items,
    )

    fit_dim, fit_d2 = evaluate_body_and_physical_fit(
        fashion_category=fashion_category,
        body_evaluation=body_evaluation,
        clothing_sizes=clothing_sizes,
        garment_measurements_cm=garment_measurements_cm,
        ease_allowance_cm=ease_allowance_cm,
        matched_items=matched_items,
    )

    sil_dim, sil_rules, sil_d2 = evaluate_silhouette_and_compatibility(
        fashion_category=fashion_category,
        top_fit=top_fit,
        bottom_silhouette=bottom_silhouette,
        top_concept=top_concept,
        bottom_concept=bottom_concept,
        matched_items=matched_items,
        body_evaluation=body_evaluation,
    )

    prac_dim, prac_rules = evaluate_material_and_practical_suitability(
        attribute_states=attr_states,
        matched_items=matched_items,
        practical_restrictions=practical_restrictions,
        occasion=occasion,
        preferred_occasions=preferred_occasions,
        candidate_occasion=_norm(candidate_occasion),
        request_budget_cap=request_budget_cap,
        request_budget_currency=request_budget_currency,
        candidate_price=candidate_price,
        candidate_currency=candidate_currency,
    )

    pref_dim, pref_rules = evaluate_garment_preference_alignment(
        attribute_states=attr_states,
        matched_items=matched_items,
        knowledge_result=knowledge_result,
        candidate_colors=candidate_colors,
        candidate_aesthetic=candidate_aesthetic,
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
    )

    # Knowledge eligibility classification
    if is_synthetic:
        classification = "synthetic"
        internal_eligible = False
        customer_eligible = False
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=True,
            reasons=("isolated_synthetic_garment_fixture_not_real_ffo",),
        )
    elif not matched_items or all(i.identity.resolution_kind == "unknown" for i in matched_items):
        classification = "real"
        internal_eligible = False
        customer_eligible = False
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=UNKNOWN,
            missing_candidate_fields=("knowledge_items",),
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        )
    elif any("test_only_isolated_trust" in i.eligibility.restrictions for i in matched_items):
        classification = "isolated_test_only"
        internal_eligible = all(
            i.eligibility.eligible and i.eligibility.internal_inspection_allowed
            for i in matched_items
        )
        customer_eligible = False
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=POLICY_BLOCKED,
            consumed_knowledge_fields=tuple(i.doc_id for i in matched_items if i.doc_id),
            policy_blockers=("test_only_receipt_isolated_from_customer",),
            reasons=("test_only_isolated_trust",),
        )
    elif any(not i.eligibility.eligible for i in matched_items):
        classification = "real"
        internal_eligible = False
        customer_eligible = False
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=INELIGIBLE_KNOWLEDGE,
            consumed_knowledge_fields=tuple(i.doc_id for i in matched_items if i.doc_id),
            policy_blockers=tuple(
                sorted({i.eligibility.reason for i in matched_items if i.eligibility.reason})
            ),
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )
    else:
        classification = "real"
        internal_eligible = all(
            i.eligibility.eligible and i.eligibility.internal_inspection_allowed
            for i in matched_items
        )
        customer_eligible = all(i.eligibility.customer_eligible for i in matched_items)
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_FEASIBLE if customer_eligible else SUPPORTED_CONSTRAINT,
            consumed_knowledge_fields=tuple(i.doc_id for i in matched_items if i.doc_id),
            policy_blockers=() if customer_eligible else ("dormant_production_guidance_gate",),
            reasons=tuple(
                sorted({i.eligibility.reason for i in matched_items if i.eligibility.reason})
            ),
        )

    all_dims = (identity_dim, attr_dim, fit_dim, sil_dim, prac_dim, pref_dim, elig_dim)
    consumed_rules = tuple(
        dict.fromkeys([
            *([identity_eval.doc_id] if identity_eval.doc_id and identity_eval.eligible else []),
            *attr_rules,
            *sil_rules,
            *prac_rules,
            *pref_rules,
        ])
    )
    consumed_personal = tuple(
        dict.fromkeys([f for d in all_dims for f in d.consumed_personal_fields])
    )
    d2_used = tuple(dict.fromkeys([*fit_d2, *sil_d2]))
    unknown_missing = tuple(
        dict.fromkeys(
            [
                *[f"personal:{f}" for d in all_dims for f in d.missing_personal_fields],
                *[f"candidate:{f}" for d in all_dims for f in d.missing_candidate_fields],
            ]
        )
    )
    blockers = tuple(dict.fromkeys([b for d in all_dims for b in d.policy_blockers]))

    return GarmentEvaluationResult(
        candidate_id=candidate_id,
        classification=classification,
        internal_eligible=internal_eligible,
        customer_eligible=customer_eligible,
        identity_evaluation=identity_eval,
        attribute_states=attr_states,
        garment_identity_resolution=identity_dim,
        garment_construction_and_attributes=attr_dim,
        body_and_physical_fit=fit_dim,
        silhouette_and_compatibility=sil_dim,
        material_and_practical_suitability=prac_dim,
        personal_garment_preference_alignment=pref_dim,
        knowledge_eligibility=elig_dim,
        color_evaluation=color_evaluation,
        consumed_rules=consumed_rules,
        consumed_personal_fields=consumed_personal,
        d2_connections_used=d2_used,
        unknown_or_missing_inputs=unknown_missing,
        policy_or_knowledge_blockers=blockers,
    )
