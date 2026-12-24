"""Body Appearance Intelligence, Proportions and Garment Relationship Boundary (Module 4 — D2.6).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D2.6):
- Reuses D1 `DecisionContext`, `ContextBuildResult`, `KnowledgeResolver`,
  `CombinedDecisionInput`, and D2.1 `AppearanceResolvedInputBoundary`,
  `DimensionEvaluation`.
- Projects `body_type`, `body_shape`, all 11 positive-cm measurement fields,
  `torso_leg_proportion`, `shoulder_slope`, `usual_posture_appearance`, and
  `body_proportions` (`compute_body_proportions` / `manual_cm_ratio_v1`)
  without creating a second persistent BodyProfile or duplicating ContextBuilder.
- Keeps information availability (`INFORMATION_AVAILABLE`) strictly separate
  from physical garment fit feasibility (`SUPPORTED_FEASIBLE`) and silhouette
  compatibility (`SUPPORTED_COMPATIBLE`).
- Enforces strict non-medical posture boundaries: never diagnoses spinal,
  musculoskeletal, orthopedic, or mobility conditions, and never recommends
  posture correction exercises or medical treatments.
- Enforces `POL-13` (body proportion/posture evaluation) and `POL-14`
  (size conversion & physical fit scoring) fail-closed in real mode.
- Preserves D2.3 / D2.4 / D2.5 authorization separation (`real`,
  `isolated_test_only`, `synthetic`) and fail-closed mixed-FFO gating.
- Never introduces an aggregate body suitability score, attractiveness
  ranking, ideal-body target, or customer-facing recommendation mutation.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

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
    AppearanceResolvedInputBoundary,
    DimensionEvaluation,
    build_appearance_input_boundary,
)
from app.domain.services.context_builder import ResolutionTrace
from app.domain.services.decision_context import (
    AttributeEvidenceSnapshot,
    DecisionContext,
    _freeze_value,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    ResolvedKnowledgeItem,
)
from app.domain.skin_body_profile import (
    CHOICES as SKIN_BODY_CHOICES,
    MEASUREMENTS as SKIN_BODY_MEASUREMENTS,
    body_proportions as compute_body_proportions,
    positive_cm,
)
from app.domain.style_scalars import _STYLE_SCALARS

# ---------------------------------------------------------------------------
# Supported Vocabularies & Non-Medical Guard Constants
# ---------------------------------------------------------------------------

BODY_MEASUREMENT_FIELDS: tuple[str, ...] = tuple(sorted(SKIN_BODY_MEASUREMENTS))

BODY_CATEGORICAL_FIELDS: tuple[str, ...] = (
    "body_type",
    "body_shape",
    "torso_leg_proportion",
    "shoulder_slope",
    "usual_posture_appearance",
)

ALL_BODY_FIELDS: tuple[str, ...] = (
    "body_type",
    "body_shape",
    *BODY_MEASUREMENT_FIELDS,
    "torso_leg_proportion",
    "shoulder_slope",
    "usual_posture_appearance",
)

SUPPORTED_BODY_TYPES: frozenset[str] = _STYLE_SCALARS["body_type"].choices or frozenset()
SUPPORTED_BODY_SHAPES: frozenset[str] = frozenset(SKIN_BODY_CHOICES["bodyShape"])
SUPPORTED_TORSO_LEG_PROPORTIONS: frozenset[str] = frozenset(
    SKIN_BODY_CHOICES["torsoLegProportion"]
)
SUPPORTED_SHOULDER_SLOPES: frozenset[str] = frozenset(SKIN_BODY_CHOICES["shoulderSlope"])
SUPPORTED_POSTURE_APPEARANCES: frozenset[str] = frozenset(
    SKIN_BODY_CHOICES["usualPostureAppearance"]
)

_SUPPORTED_CATEGORICALS: Mapping[str, frozenset[str]] = {
    "body_type": SUPPORTED_BODY_TYPES,
    "body_shape": SUPPORTED_BODY_SHAPES,
    "torso_leg_proportion": SUPPORTED_TORSO_LEG_PROPORTIONS,
    "shoulder_slope": SUPPORTED_SHOULDER_SLOPES,
    "usual_posture_appearance": SUPPORTED_POSTURE_APPEARANCES,
}

DERIVED_PROPORTION_SPECS: tuple[tuple[str, str, str], ...] = (
    ("waistToHipCircumference", "waist_circumference_cm", "hip_circumference_cm"),
    ("chestToWaistCircumference", "chest_circumference_cm", "waist_circumference_cm"),
    ("shoulderWidthToHeight", "shoulder_width_cm", "height_cm"),
)

ALLOWED_BODY_EVALUATION_SCOPES: frozenset[str] = frozenset(
    {
        "garment_fit_and_silhouette",
        "body_garment_relationship",
        "visual_drape_observation",
        "non_medical_appearance_observation",
    }
)

PROHIBITED_BODY_MEDICAL_TERMS: frozenset[str] = frozenset(
    {
        "scoliosis",
        "kyphosis",
        "lordosis",
        "spinal",
        "spine_disorder",
        "musculoskeletal",
        "orthopedic",
        "injury",
        "injuries",
        "mobility_disorder",
        "diagnosis",
        "diagnose",
        "medical_treatment",
        "medical_condition",
        "physical_therapy",
        "posture_correction_exercise",
        "chiropractic",
        "surgery",
        "clinical",
        "pathology",
    }
)

# ---------------------------------------------------------------------------
# Pure-Domain Input, Query, Fixture, Trace & Result Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BodyFieldState:
    """Resolved state and evidence for one personal body attribute or measurement."""

    field_name: str
    raw_value: Any
    normalized_value: str | float | None
    status: Literal[
        "available",
        "missing",
        "cleared",
        "conflicting",
        "invalid_measurement",
        "unsupported_legacy",
    ]
    is_unsupported_legacy: bool
    is_invalid_measurement: bool
    unit: str | None
    source: str | None
    confirmed_by_user: bool
    explicit_correction: bool
    explicit_clear: bool
    confidence: str | None
    observation_timestamp: str | None
    is_stale: bool
    has_conflict: bool
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class DerivedProportionState:
    """Derived body proportion ratio state and input provenance."""

    proportion_key: str
    value: float | None
    method: str | None
    numerator_field: str
    denominator_field: str
    status: Literal[
        "available",
        "missing_input",
        "invalid_denominator",
        "conflicting_input",
    ]
    is_stale: bool
    has_conflict: bool
    source_limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class BodyAppearanceInputBoundary:
    """Immutable pure-domain body appearance boundary projected from DecisionContext."""

    appearance_boundary: AppearanceResolvedInputBoundary
    fields: Mapping[str, BodyFieldState]
    derived_proportions: Mapping[str, DerivedProportionState]
    preferred_fits: tuple[str, ...]
    clothing_sizes: tuple[Mapping[str, Any], ...]
    appearance_goals: str | None
    structured_goals: tuple[Mapping[str, Any], ...]
    desired_changes: tuple[str, ...]
    preserve_characteristics: tuple[str, ...]
    appearance_boundaries: str | None
    practical_restrictions: str | None
    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot]
    explicit_corrections: Mapping[str, Any]
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "fields", _freeze_value(self.fields))
        object.__setattr__(
            self, "derived_proportions", _freeze_value(self.derived_proportions)
        )
        object.__setattr__(
            self,
            "clothing_sizes",
            tuple(_freeze_value(s) for s in self.clothing_sizes),
        )
        object.__setattr__(
            self,
            "structured_goals",
            tuple(_freeze_value(g) for g in self.structured_goals),
        )
        object.__setattr__(
            self, "attribute_evidence", _freeze_value(self.attribute_evidence)
        )
        object.__setattr__(
            self, "explicit_corrections", _freeze_value(self.explicit_corrections)
        )


@dataclass(frozen=True)
class GarmentCandidateQuery:
    """Candidate garment identity & metadata for physical fit / silhouette boundary."""

    candidate_id: str
    canonical_garment_id: str | None = None
    garment_category: str | None = None
    construction: str | None = None
    fit_classification: str | None = None
    silhouette: str | None = None
    material: str | None = None
    stretch: str | None = None
    garment_length_cm: float | None = None
    garment_width_cm: float | None = None
    garment_measurements_cm: Mapping[str, float] = field(default_factory=dict)
    ease_allowance_cm: Mapping[str, float] = field(default_factory=dict)
    size_label: str | None = None
    size_system: str | None = None
    brand: str | None = None
    available_sizes: tuple[str, ...] = ()
    requested_scope: str = "garment_fit_and_silhouette"
    requested_medical_or_treatment: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "garment_measurements_cm",
            _freeze_value(self.garment_measurements_cm),
        )
        object.__setattr__(
            self,
            "ease_allowance_cm",
            _freeze_value(self.ease_allowance_cm),
        )


@dataclass(frozen=True)
class SyntheticBodyGarmentConstraintSpec:
    """Isolated synthetic test fixture for verifying generic measurement mechanics only.

    Never represents real apparel sizing, ease standards, or authoritative FFO rules.
    """

    fixture_id: str
    candidate_id: str
    measurement_point: str | None = None
    candidate_garment_cm: float | None = None
    min_ease_cm: float | None = None
    max_ease_cm: float | None = None
    target_silhouette: str | None = None
    description: str = ""
    is_synthetic_fixture: Literal[True] = True
    principle_label: str = "synthetic_generic_comparison_mechanic"


@dataclass(frozen=True)
class BodyEvaluationTrace:
    """Structured pure-domain trace for a single body evaluation candidate/query."""

    decision_task: str
    candidate_id: str
    personal_field_refs: tuple[str, ...]
    resolved_values_used: Mapping[str, Any]
    relevant_evidence: Mapping[str, Mapping[str, Any]]
    selected_sources: Mapping[str, str | None]
    confirmation_states: Mapping[str, bool]
    explicit_correction_states: Mapping[str, bool]
    conflict_and_freshness: Mapping[str, Mapping[str, Any]]
    derived_proportion_provenance: Mapping[str, Mapping[str, Any]]
    candidate_construction_refs: tuple[str, ...]
    applicable_knowledge_docs: tuple[str, ...]
    applicable_claims_or_rules: tuple[str, ...]
    knowledge_origin: str
    evaluation_mode: str
    authorization_scope: str
    test_only: bool
    usage_eligible: bool
    customer_eligible: bool
    explanation_eligible: bool
    classification: Literal["real", "isolated_test_only", "synthetic"]
    synthetic_classification: Literal[
        "real_evaluation",
        "isolated_test_only_receipt",
        "isolated_synthetic_fixture",
    ]
    dimensions_evaluated: tuple[str, ...]
    missing_or_unknown_info: Mapping[str, tuple[str, ...]]
    policy_restrictions: tuple[str, ...]
    consumed_personal_fields: tuple[str, ...]
    consumed_knowledge_fields: tuple[str, ...]
    score_influence: bool = False
    ranking_influence: bool = False
    explanation_influence: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "resolved_values_used", _freeze_value(self.resolved_values_used)
        )
        object.__setattr__(
            self, "relevant_evidence", _freeze_value(self.relevant_evidence)
        )
        object.__setattr__(
            self, "selected_sources", _freeze_value(self.selected_sources)
        )
        object.__setattr__(
            self, "confirmation_states", _freeze_value(self.confirmation_states)
        )
        object.__setattr__(
            self,
            "explicit_correction_states",
            _freeze_value(self.explicit_correction_states),
        )
        object.__setattr__(
            self, "conflict_and_freshness", _freeze_value(self.conflict_and_freshness)
        )
        object.__setattr__(
            self,
            "derived_proportion_provenance",
            _freeze_value(self.derived_proportion_provenance),
        )
        object.__setattr__(
            self, "missing_or_unknown_info", _freeze_value(self.missing_or_unknown_info)
        )


@dataclass(frozen=True)
class BodyCandidateEvaluation:
    """Non-scored multi-dimensional body appearance evaluation for one candidate/query."""

    candidate_id: str
    overall_status: str
    body_type_and_shape_information: DimensionEvaluation
    measurement_information: DimensionEvaluation
    derived_proportion_information: DimensionEvaluation
    torso_leg_appearance: DimensionEvaluation
    shoulder_appearance: DimensionEvaluation
    posture_appearance_and_non_medical_boundary: DimensionEvaluation
    physical_garment_fit_feasibility: DimensionEvaluation
    silhouette_relationship_evaluation: DimensionEvaluation
    explicit_fit_preference_alignment: DimensionEvaluation
    evidence_and_uncertainty: DimensionEvaluation
    policy_restrictions: DimensionEvaluation
    knowledge_origin: str
    evaluation_mode: str
    authorization_scope: str
    test_only: bool
    usage_eligible: bool
    customer_eligible: bool
    explanation_eligible: bool
    policy_blockers: tuple[str, ...]
    limitations: tuple[str, ...]
    trace: BodyEvaluationTrace


@dataclass(frozen=True)
class BodyAppearanceResult:
    """Top-level pure-domain D2.6 Body Appearance Intelligence result."""

    decision_task: str
    body_input: BodyAppearanceInputBoundary
    candidate_evaluations: tuple[BodyCandidateEvaluation, ...]
    original_resolution_trace: ResolutionTrace
    knowledge_resolution_trace: tuple[Any, ...]
    limitations: tuple[str, ...] = ()
    score_influence: bool = False
    ranking_influence: bool = False
    explanation_influence: bool = False


# ---------------------------------------------------------------------------
# Evidence, Normalization & Input Boundary Builder (Tasks B, C, D, E, F, G)
# ---------------------------------------------------------------------------


def _lookup_body_evidence(
    evidence_map: Mapping[str, AttributeEvidenceSnapshot],
    key: str,
) -> AttributeEvidenceSnapshot | None:
    return (
        evidence_map.get(key)
        or evidence_map.get(f"appearance.body.{key}")
        or evidence_map.get(f"body.{key}")
    )


def _lookup_body_trace(trace: ResolutionTrace, key: str) -> Any:
    return trace.fields.get(key) or trace.fields.get(f"appearance.body.{key}")


def _normalize_body_field(
    key: str, val: Any
) -> tuple[str | float | None, bool, bool]:
    """Return (normalized_value, is_unsupported_legacy, is_invalid_measurement)."""
    if val is None:
        return None, False, False
    if key in SKIN_BODY_MEASUREMENTS:
        parsed = positive_cm(val)
        if parsed is None:
            return None, False, True
        return parsed, False, False
    if not isinstance(val, str):
        return None, True, False
    cleaned = val.strip().lower()
    if not cleaned:
        return None, False, False
    choices = _SUPPORTED_CATEGORICALS[key]
    if cleaned in choices:
        return cleaned, False, False
    return None, True, False


def build_body_appearance_input(
    combined_input: CombinedDecisionInput,
) -> BodyAppearanceInputBoundary:
    """Project D1 DecisionContext into an immutable BodyAppearanceInputBoundary."""
    ctx: DecisionContext = combined_input.context_result.context
    app_boundary = build_appearance_input_boundary(ctx)
    trace = combined_input.context_result.trace
    evidence_map = ctx.evidence.attribute_evidence
    corrections = ctx.evidence.explicit_corrections
    cleared_set = frozenset(getattr(ctx.evidence, "explicit_clears", ()) or ())
    body_snap = ctx.appearance.body

    raw_values: Mapping[str, Any] = {
        "body_type": body_snap.body_type,
        "body_shape": body_snap.body_shape,
        "height_cm": body_snap.height_cm,
        "shoulder_width_cm": body_snap.shoulder_width_cm,
        "chest_circumference_cm": body_snap.chest_circumference_cm,
        "waist_circumference_cm": body_snap.waist_circumference_cm,
        "hip_circumference_cm": body_snap.hip_circumference_cm,
        "neck_circumference_cm": body_snap.neck_circumference_cm,
        "upper_arm_circumference_cm": body_snap.upper_arm_circumference_cm,
        "thigh_circumference_cm": body_snap.thigh_circumference_cm,
        "inseam_cm": body_snap.inseam_cm,
        "arm_length_cm": body_snap.arm_length_cm,
        "torso_length_cm": body_snap.torso_length_cm,
        "foot_length_cm": getattr(body_snap, "foot_length_cm", None),
        "torso_leg_proportion": body_snap.torso_leg_proportion,
        "shoulder_slope": body_snap.shoulder_slope,
        "usual_posture_appearance": body_snap.usual_posture_appearance,
    }

    fields: dict[str, BodyFieldState] = {}
    boundary_limitations: list[str] = list(combined_input.limitations)

    for key in ALL_BODY_FIELDS:
        ev = _lookup_body_evidence(evidence_map, key)
        tr = _lookup_body_trace(trace, key)
        explicit_corr = bool(
            key in corrections
            or f"appearance.body.{key}" in corrections
            or (tr is not None and getattr(tr, "status", None) == "corrected")
        )
        explicit_clr = bool(
            key in cleared_set
            or f"appearance.body.{key}" in cleared_set
            or (
                tr is not None
                and (
                    getattr(tr, "is_explicitly_cleared", False)
                    or getattr(tr, "status", None) == "cleared"
                )
            )
        )
        raw_val = raw_values[key]
        if (
            raw_val is None
            and not explicit_clr
            and not explicit_corr
            and tr is not None
            and getattr(tr, "raw_value", None) is not None
        ):
            raw_val = tr.raw_value

        norm_val, is_unsupported, is_invalid_meas = _normalize_body_field(key, raw_val)
        has_conflict = bool(
            (ev is not None and ev.has_conflict)
            or (tr is not None and getattr(tr, "has_conflict", False))
        )
        is_stale = bool(ev is not None and ev.is_stale)
        source = (
            ev.source
            if ev is not None
            else (getattr(tr, "source", None) if tr else None)
        )
        confirmed = bool(ev.confirmed_by_user) if ev is not None else False
        confidence = ev.confidence if ev is not None else None
        raw_obs_ts = ev.observed_at if ev is not None else None
        obs_ts = (
            raw_obs_ts.isoformat()
            if hasattr(raw_obs_ts, "isoformat")
            else (str(raw_obs_ts) if raw_obs_ts is not None else None)
        )

        field_lims: list[str] = []
        if ev is not None and ev.limitations:
            field_lims.extend(ev.limitations)
        if has_conflict:
            field_lims.append("conflicting_observation")
        if is_stale:
            field_lims.append("stale_observation")
        if is_unsupported:
            field_lims.append(f"unsupported_legacy_{key}")
            if f"unsupported_legacy_{key}" not in boundary_limitations:
                boundary_limitations.append(f"unsupported_legacy_{key}")
        if is_invalid_meas:
            field_lims.append(f"invalid_measurement_{key}")
            if f"invalid_measurement_{key}" not in boundary_limitations:
                boundary_limitations.append(f"invalid_measurement_{key}")
        if source and "image" in source.lower():
            field_lims.append("uncalibrated_image_observation_limitation")

        if has_conflict:
            status: Literal[
                "available",
                "missing",
                "cleared",
                "conflicting",
                "invalid_measurement",
                "unsupported_legacy",
            ] = "conflicting"
        elif explicit_clr and norm_val is None:
            status = "cleared"
        elif is_invalid_meas:
            status = "invalid_measurement"
        elif is_unsupported:
            status = "unsupported_legacy"
        elif norm_val is not None:
            status = "available"
        else:
            status = "missing"

        fields[key] = BodyFieldState(
            field_name=key,
            raw_value=raw_val,
            normalized_value=norm_val,
            status=status,
            is_unsupported_legacy=is_unsupported,
            is_invalid_measurement=is_invalid_meas,
            unit="cm" if key in SKIN_BODY_MEASUREMENTS else None,
            source=source,
            confirmed_by_user=confirmed,
            explicit_correction=explicit_corr,
            explicit_clear=explicit_clr,
            confidence=confidence,
            observation_timestamp=obs_ts,
            is_stale=is_stale,
            has_conflict=has_conflict,
            limitations=tuple(dict.fromkeys(field_lims)),
        )

    # Derived proportions via existing compute_body_proportions (manual_cm_ratio_v1)
    valid_measurements_for_ratio = {
        m_key: fields[m_key].normalized_value
        for m_key in BODY_MEASUREMENT_FIELDS
        if fields[m_key].status == "available"
        and isinstance(fields[m_key].normalized_value, float)
    }
    computed_ratios = compute_body_proportions(valid_measurements_for_ratio)
    derived_states: dict[str, DerivedProportionState] = {}
    for prop_key, num_field, den_field in DERIVED_PROPORTION_SPECS:
        num_st = fields[num_field]
        den_st = fields[den_field]
        src_lims = tuple(dict.fromkeys((*num_st.limitations, *den_st.limitations)))
        prop_stale = bool(num_st.is_stale or den_st.is_stale)
        prop_conflict = bool(num_st.has_conflict or den_st.has_conflict)
        if prop_conflict:
            derived_states[prop_key] = DerivedProportionState(
                proportion_key=prop_key,
                value=None,
                method=None,
                numerator_field=num_field,
                denominator_field=den_field,
                status="conflicting_input",
                is_stale=prop_stale,
                has_conflict=True,
                source_limitations=src_lims,
            )
        elif den_st.is_invalid_measurement or (
            isinstance(den_st.raw_value, (int, float))
            and not isinstance(den_st.raw_value, bool)
            and (not math.isfinite(float(den_st.raw_value)) or float(den_st.raw_value) <= 0)
        ):
            derived_states[prop_key] = DerivedProportionState(
                proportion_key=prop_key,
                value=None,
                method=None,
                numerator_field=num_field,
                denominator_field=den_field,
                status="invalid_denominator",
                is_stale=prop_stale,
                has_conflict=False,
                source_limitations=src_lims,
            )
        elif prop_key in computed_ratios:
            entry = computed_ratios[prop_key]
            derived_states[prop_key] = DerivedProportionState(
                proportion_key=prop_key,
                value=entry["value"],
                method=entry["method"],
                numerator_field=num_field,
                denominator_field=den_field,
                status="available",
                is_stale=prop_stale,
                has_conflict=False,
                source_limitations=src_lims,
            )
        else:
            derived_states[prop_key] = DerivedProportionState(
                proportion_key=prop_key,
                value=None,
                method=None,
                numerator_field=num_field,
                denominator_field=den_field,
                status="missing_input",
                is_stale=prop_stale,
                has_conflict=False,
                source_limitations=src_lims,
            )

    preferred_fits = tuple(
        str(f).strip().lower()
        for f in (ctx.preferences.preferred_fits or ())
        if str(f).strip()
    )
    clothing_sizes = tuple(
        dict(s) for s in (getattr(ctx.lifestyle, "clothing_sizes", None) or ())
    )
    structured_goals_raw = ctx.goals.structured_goals or ()
    structured_goals = tuple(
        {
            "goal_id": getattr(g, "goal_id", None),
            "category": getattr(g, "category", None),
            "target": getattr(g, "target", None),
            "priority": getattr(g, "priority", None),
            "note": getattr(g, "note", None),
        }
        for g in structured_goals_raw
    )
    desired_changes = tuple(
        str(c)
        for g in structured_goals_raw
        for c in ((getattr(g, "desired_changes", None),) if isinstance(getattr(g, "desired_changes", None), str) else (getattr(g, "desired_changes", None) or ()))
        if c
    )
    preserve_characteristics = tuple(
        str(c)
        for g in structured_goals_raw
        for c in ((getattr(g, "preserve_characteristics", None),) if isinstance(getattr(g, "preserve_characteristics", None), str) else (getattr(g, "preserve_characteristics", None) or ()))
        if c
    )

    return BodyAppearanceInputBoundary(
        appearance_boundary=app_boundary,
        fields=fields,
        derived_proportions=derived_states,
        preferred_fits=preferred_fits,
        clothing_sizes=clothing_sizes,
        appearance_goals=ctx.goals.appearance_goals,
        structured_goals=structured_goals,
        desired_changes=desired_changes,
        preserve_characteristics=preserve_characteristics,
        appearance_boundaries=ctx.preferences.appearance_boundaries,
        practical_restrictions=ctx.lifestyle.practical_restrictions,
        attribute_evidence=ctx.evidence.attribute_evidence,
        explicit_corrections=ctx.evidence.explicit_corrections,
        limitations=tuple(dict.fromkeys(boundary_limitations)),
    )


# ---------------------------------------------------------------------------
# Dimension Evaluators (Tasks C, D, E, F, G, H, J, K, L, M, N)
# ---------------------------------------------------------------------------


def _evaluate_body_type_and_shape(
    body_input: BodyAppearanceInputBoundary,
) -> DimensionEvaluation:
    bt = body_input.fields["body_type"]
    bs = body_input.fields["body_shape"]
    consumed: list[str] = []
    missing: list[str] = []
    notes: list[str] = []

    for st in (bt, bs):
        ref = f"appearance.body.{st.field_name}"
        if st.status == "conflicting":
            consumed.append(ref)
            notes.append(f"{st.field_name}:conflict")
        elif st.status == "available":
            consumed.append(ref)
            notes.append(f"{st.field_name}:{st.normalized_value}")
        elif st.status == "unsupported_legacy":
            consumed.append(ref)
            missing.append(ref)
            notes.append(f"{st.field_name}:unsupported_legacy")
        else:
            missing.append(ref)
            notes.append(f"{st.field_name}:{st.status}")

    if bt.has_conflict or bs.has_conflict:
        return DimensionEvaluation(
            dimension="body_type_and_shape_information",
            status=CONFLICTING_INFORMATION,
            rule_id="personal:body_type_or_shape_conflict",
            consumed_personal_fields=tuple(consumed),
            missing_personal_fields=tuple(missing),
            evidence_notes=tuple(notes),
            reasons=(
                "Conflicting observation recorded for body_type or body_shape; "
                "explicit confirmation required.",
            ),
        )
    if bt.status == "available" or bs.status == "available":
        return DimensionEvaluation(
            dimension="body_type_and_shape_information",
            status=INFORMATION_AVAILABLE,
            rule_id="personal:body_type_and_shape_available",
            consumed_personal_fields=tuple(consumed),
            missing_personal_fields=tuple(missing),
            evidence_notes=tuple(notes),
            reasons=(
                "Descriptive body_type/body_shape information is available "
                "(information availability only; not garment fit or suitability).",
            ),
        )
    return DimensionEvaluation(
        dimension="body_type_and_shape_information",
        status=UNKNOWN,
        rule_id="personal:body_type_and_shape_missing",
        consumed_personal_fields=tuple(consumed),
        missing_personal_fields=tuple(missing),
        evidence_notes=tuple(notes),
        reasons=("Body type and body shape are missing, cleared, or unsupported.",),
    )


def _evaluate_measurement_information(
    body_input: BodyAppearanceInputBoundary,
) -> DimensionEvaluation:
    consumed: list[str] = []
    missing: list[str] = []
    notes: list[str] = []
    has_conflict = False
    available_count = 0

    for m_key in BODY_MEASUREMENT_FIELDS:
        st = body_input.fields[m_key]
        ref = f"appearance.body.{m_key}"
        if st.status == "conflicting":
            has_conflict = True
            consumed.append(ref)
            notes.append(f"{m_key}:conflict")
        elif st.status == "available":
            available_count += 1
            consumed.append(ref)
            notes.append(f"{m_key}:cm")
        elif st.status == "invalid_measurement":
            consumed.append(ref)
            missing.append(ref)
            notes.append(f"{m_key}:invalid_measurement")
        else:
            missing.append(ref)
            notes.append(f"{m_key}:{st.status}")

    if has_conflict:
        status = CONFLICTING_INFORMATION
    elif available_count > 0:
        status = INFORMATION_AVAILABLE
    else:
        status = UNKNOWN

    return DimensionEvaluation(
        dimension="measurement_information",
        status=status,
        rule_id="personal:body_measurements_cm",
        consumed_personal_fields=tuple(consumed),
        missing_personal_fields=tuple(missing),
        evidence_notes=tuple(notes),
        reasons=(
            f"{available_count} of {len(BODY_MEASUREMENT_FIELDS)} positive-cm "
            "body measurement(s) available (does not establish physical garment fit).",
        ),
    )


def _evaluate_derived_proportions(
    body_input: BodyAppearanceInputBoundary,
) -> DimensionEvaluation:
    consumed: list[str] = []
    missing: list[str] = []
    notes: list[str] = []
    has_conflict = False
    available_count = 0

    for prop_key, num_field, den_field in DERIVED_PROPORTION_SPECS:
        st = body_input.derived_proportions[prop_key]
        if st.status == "conflicting_input":
            has_conflict = True
            notes.append(f"{prop_key}:conflicting_input")
            consumed.extend(
                (f"appearance.body.{num_field}", f"appearance.body.{den_field}")
            )
        elif st.status == "available":
            available_count += 1
            notes.append(f"{prop_key}:{st.method}")
            consumed.extend(
                (f"appearance.body.{num_field}", f"appearance.body.{den_field}")
            )
        else:
            notes.append(f"{prop_key}:{st.status}")
            missing.extend(
                (f"appearance.body.{num_field}", f"appearance.body.{den_field}")
            )

    if has_conflict:
        status = CONFLICTING_INFORMATION
    elif available_count > 0:
        status = INFORMATION_AVAILABLE
    else:
        status = UNKNOWN

    return DimensionEvaluation(
        dimension="derived_proportion_information",
        status=status,
        rule_id="derived:manual_cm_ratio_v1",
        consumed_personal_fields=tuple(dict.fromkeys(consumed)),
        missing_personal_fields=tuple(dict.fromkeys(missing)),
        evidence_notes=tuple(notes),
        reasons=(
            "Derived body proportions computed via manual_cm_ratio_v1 from valid "
            "positive-cm pairs only (descriptive only; no ideal proportion target).",
        ),
    )


def _evaluate_categorical_body_descriptor(
    field_state: BodyFieldState,
    dimension: str,
) -> DimensionEvaluation:
    ref = f"appearance.body.{field_state.field_name}"
    if field_state.status == "conflicting":
        return DimensionEvaluation(
            dimension=dimension,
            status=CONFLICTING_INFORMATION,
            rule_id=f"personal:{field_state.field_name}_conflict",
            consumed_personal_fields=(ref,),
            evidence_notes=field_state.limitations,
            reasons=(
                f"Conflicting observations recorded for '{field_state.field_name}'.",
            ),
        )
    if field_state.status == "available":
        return DimensionEvaluation(
            dimension=dimension,
            status=INFORMATION_AVAILABLE,
            rule_id=f"personal:{field_state.field_name}_available",
            consumed_personal_fields=(ref,),
            evidence_notes=field_state.limitations,
            reasons=(
                f"Observed categorical descriptor '{field_state.field_name}' = "
                f"'{field_state.normalized_value}' is available (information only).",
            ),
        )
    return DimensionEvaluation(
        dimension=dimension,
        status=UNKNOWN,
        rule_id=f"personal:{field_state.field_name}_{field_state.status}",
        missing_personal_fields=(ref,),
        evidence_notes=field_state.limitations,
        reasons=(f"Descriptor '{field_state.field_name}' is {field_state.status}.",),
    )


def _is_medical_body_scope_request(query: GarmentCandidateQuery) -> bool:
    if query.requested_medical_or_treatment:
        return True
    scope_norm = (query.requested_scope or "").strip().lower()
    if scope_norm and scope_norm not in ALLOWED_BODY_EVALUATION_SCOPES:
        return True
    text = " ".join(
        part
        for part in (
            query.candidate_id,
            query.requested_scope,
            query.construction or "",
        )
        if part
    ).lower()
    return any(term in text for term in PROHIBITED_BODY_MEDICAL_TERMS)


def _evaluate_posture_and_non_medical_boundary(
    body_input: BodyAppearanceInputBoundary,
    query: GarmentCandidateQuery,
) -> DimensionEvaluation:
    posture = body_input.fields["usual_posture_appearance"]
    ref = "appearance.body.usual_posture_appearance"
    if _is_medical_body_scope_request(query):
        return DimensionEvaluation(
            dimension="posture_appearance_and_non_medical_boundary",
            status=POLICY_BLOCKED,
            rule_id="policy:non_medical_posture_boundary",
            consumed_personal_fields=(ref,) if posture.status == "available" else (),
            policy_blockers=("non_medical_boundary",),
            evidence_notes=posture.limitations,
            reasons=(
                "Medical, spinal, musculoskeletal, mobility, or posture-correction "
                "assessment is strictly prohibited outside non-medical drape scope.",
            ),
        )
    if posture.status == "conflicting":
        return DimensionEvaluation(
            dimension="posture_appearance_and_non_medical_boundary",
            status=CONFLICTING_INFORMATION,
            rule_id="personal:usual_posture_appearance_conflict",
            consumed_personal_fields=(ref,),
            evidence_notes=posture.limitations,
            reasons=("Conflicting observations recorded for usual_posture_appearance.",),
        )
    if posture.status == "available":
        return DimensionEvaluation(
            dimension="posture_appearance_and_non_medical_boundary",
            status=INFORMATION_AVAILABLE,
            rule_id="personal:usual_posture_appearance_non_medical",
            consumed_personal_fields=(ref,),
            evidence_notes=posture.limitations,
            reasons=(
                f"Non-medical visual posture descriptor '{posture.normalized_value}' "
                "is available (ordinary drape observation only; no medical inference).",
            ),
        )
    return DimensionEvaluation(
        dimension="posture_appearance_and_non_medical_boundary",
        status=UNKNOWN,
        rule_id=f"personal:usual_posture_appearance_{posture.status}",
        missing_personal_fields=(ref,),
        evidence_notes=posture.limitations,
        reasons=(f"Posture descriptor is {posture.status}.",),
    )


def _evaluate_physical_garment_fit(
    body_input: BodyAppearanceInputBoundary,
    query: GarmentCandidateQuery,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    *,
    spec: SyntheticBodyGarmentConstraintSpec | None,
    medical_blocked: bool,
) -> DimensionEvaluation:
    if medical_blocked:
        return DimensionEvaluation(
            dimension="physical_garment_fit_feasibility",
            status=POLICY_BLOCKED,
            rule_id="policy:non_medical_posture_boundary",
            policy_blockers=("non_medical_boundary",),
            reasons=("Medical or treatment request is blocked.",),
        )

    if spec is not None and spec.measurement_point is not None:
        m_key = spec.measurement_point
        body_st = body_input.fields.get(m_key)
        body_ref = f"appearance.body.{m_key}"
        if body_st is None or body_st.status in ("missing", "cleared", "invalid_measurement"):
            return DimensionEvaluation(
                dimension="physical_garment_fit_feasibility",
                status=UNKNOWN,
                rule_id=f"synthetic:{spec.fixture_id}",
                is_synthetic=True,
                missing_personal_fields=(body_ref,),
                reasons=(
                    f"Synthetic comparison requires valid '{m_key}', which is "
                    f"{body_st.status if body_st else 'missing'}.",
                ),
            )
        if body_st.status == "conflicting":
            return DimensionEvaluation(
                dimension="physical_garment_fit_feasibility",
                status=CONFLICTING_INFORMATION,
                rule_id=f"synthetic:{spec.fixture_id}",
                is_synthetic=True,
                consumed_personal_fields=(body_ref,),
                reasons=(f"Personal measurement '{m_key}' has conflicting observations.",),
            )
        if spec.candidate_garment_cm is None:
            return DimensionEvaluation(
                dimension="physical_garment_fit_feasibility",
                status=UNKNOWN,
                rule_id=f"synthetic:{spec.fixture_id}",
                is_synthetic=True,
                consumed_personal_fields=(body_ref,),
                missing_candidate_fields=(f"candidate.garment_measurements_cm.{m_key}",),
                reasons=("Candidate garment dimension is missing for synthetic comparison.",),
            )
        ease_cm = float(spec.candidate_garment_cm) - float(body_st.normalized_value)
        min_ease = spec.min_ease_cm if spec.min_ease_cm is not None else 0.0
        max_ease = spec.max_ease_cm
        feasible = ease_cm >= min_ease and (max_ease is None or ease_cm <= max_ease)
        return DimensionEvaluation(
            dimension="physical_garment_fit_feasibility",
            status=SUPPORTED_FEASIBLE if feasible else SUPPORTED_CONSTRAINT,
            rule_id=f"synthetic:{spec.fixture_id}",
            is_synthetic=True,
            consumed_personal_fields=(body_ref,),
            consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}",),
            reasons=(
                f"Isolated synthetic generic comparison: ease={ease_cm:.2f} cm "
                f"({'within' if feasible else 'outside'} synthetic fixture bounds; "
                "not real apparel sizing or fit advice).",
            ),
        )

    # Real-mode fail-closed: POL-14 + missing/ineligible FFO + missing garment dims
    missing_cand: list[str] = []
    if not query.garment_measurements_cm and query.garment_length_cm is None and query.garment_width_cm is None:
        missing_cand.append("candidate.garment_measurements_cm")
    if not query.ease_allowance_cm:
        missing_cand.append("candidate.ease_allowance_cm")
    if not query.construction:
        missing_cand.append("candidate.construction")

    return DimensionEvaluation(
        dimension="physical_garment_fit_feasibility",
        status=POLICY_BLOCKED,
        rule_id="policy:POL-14_size_and_fit_blocked",
        missing_candidate_fields=tuple(missing_cand),
        policy_blockers=("POL-14",),
        reasons=(
            "Physical garment fit and size conversion are blocked under POL-14 "
            "and require matching garment measurement charts, ease allowances, "
            "and published KE9A/K10 knowledge (size labels alone cannot establish fit).",
        ),
    )


def _evaluate_silhouette_relationship(
    body_input: BodyAppearanceInputBoundary,
    query: GarmentCandidateQuery,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    *,
    spec: SyntheticBodyGarmentConstraintSpec | None,
    medical_blocked: bool,
) -> DimensionEvaluation:
    if medical_blocked:
        return DimensionEvaluation(
            dimension="silhouette_relationship_evaluation",
            status=POLICY_BLOCKED,
            rule_id="policy:non_medical_posture_boundary",
            policy_blockers=("non_medical_boundary",),
            reasons=("Medical or treatment request is blocked.",),
        )

    if spec is not None and spec.target_silhouette is not None:
        return DimensionEvaluation(
            dimension="silhouette_relationship_evaluation",
            status=SUPPORTED_COMPATIBLE,
            rule_id=f"synthetic:{spec.fixture_id}",
            is_synthetic=True,
            consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}",),
            reasons=(
                f"Isolated synthetic silhouette fixture '{spec.target_silhouette}' "
                "evaluated (not real D3 fashion silhouette guidance).",
            ),
        )

    if any(not item.eligibility.customer_eligible for item in ffo_items):
        return DimensionEvaluation(
            dimension="silhouette_relationship_evaluation",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-13_and_ineligible_k10",
            policy_blockers=("POL-13",),
            reasons=(
                "Body proportion/posture silhouette evaluation is blocked under "
                "POL-13 and draft/ineligible K10 rules (D3 Fashion Intelligence).",
            ),
        )

    return DimensionEvaluation(
        dimension="silhouette_relationship_evaluation",
        status=POLICY_BLOCKED,
        rule_id="policy:POL-13_body_proportion_posture_blocked",
        policy_blockers=("POL-13",),
        reasons=(
            "Body proportion and posture silhouette evaluation is blocked under POL-13.",
        ),
    )


def _evaluate_fit_preference_alignment(
    body_input: BodyAppearanceInputBoundary,
    query: GarmentCandidateQuery,
) -> DimensionEvaluation:
    fit_cls = (query.fit_classification or "").strip().lower()
    if fit_cls and fit_cls in body_input.preferred_fits:
        return DimensionEvaluation(
            dimension="explicit_fit_preference_alignment",
            status=SUPPORTED_COMPATIBLE,
            rule_id="preference:explicit_preferred_fit",
            consumed_personal_fields=("preferences.preferred_fits",),
            reasons=(
                f"Candidate fit '{fit_cls}' aligns with explicit preferred_fits "
                "(preference alignment only; does not establish physical fit).",
            ),
        )
    if body_input.structured_goals or body_input.desired_changes:
        return DimensionEvaluation(
            dimension="explicit_fit_preference_alignment",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-15_structured_goals",
            policy_blockers=("POL-15",),
            reasons=("Structured appearance goals enforcement is blocked under POL-15.",),
        )
    if body_input.appearance_boundaries:
        return DimensionEvaluation(
            dimension="explicit_fit_preference_alignment",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-19_appearance_boundaries",
            policy_blockers=("POL-19",),
            reasons=("Appearance boundaries enforcement is blocked under POL-19.",),
        )
    return DimensionEvaluation(
        dimension="explicit_fit_preference_alignment",
        status=NOT_EVALUATED,
        rule_id="preference:no_matching_explicit_fit_preference",
        reasons=("No matching explicit fit preference applies to this candidate.",),
    )


def _evaluate_evidence_and_uncertainty(
    body_input: BodyAppearanceInputBoundary,
) -> DimensionEvaluation:
    notes: list[str] = []
    consumed: list[str] = []
    missing: list[str] = []
    has_conflict = False

    for key in ALL_BODY_FIELDS:
        st = body_input.fields[key]
        ref = f"appearance.body.{key}"
        if st.has_conflict:
            has_conflict = True
            notes.append(f"{key}:conflict")
            consumed.append(ref)
        elif st.status in ("missing", "cleared", "unsupported_legacy", "invalid_measurement"):
            notes.append(f"{key}:{st.status}")
            missing.append(ref)
        else:
            consumed.append(ref)
            conf_tag = st.confidence or "unknown_confidence"
            conf_state = "confirmed" if st.confirmed_by_user else "unconfirmed"
            notes.append(f"{key}:{conf_state}:{conf_tag}")
            if st.is_stale:
                notes.append(f"{key}:stale")
            if st.explicit_correction:
                notes.append(f"{key}:explicit_correction")

    if has_conflict:
        status = CONFLICTING_INFORMATION
    elif all(
        body_input.fields[k].status
        in ("missing", "cleared", "unsupported_legacy", "invalid_measurement")
        for k in ALL_BODY_FIELDS
    ):
        status = UNKNOWN
    else:
        status = INFORMATION_AVAILABLE

    return DimensionEvaluation(
        dimension="evidence_and_uncertainty",
        status=status,
        rule_id="evidence:body_attribute_summary",
        consumed_personal_fields=tuple(consumed),
        missing_personal_fields=tuple(missing),
        evidence_notes=tuple(notes),
        reasons=("Preserved source, confirmation, confidence, staleness, and conflict metadata.",),
    )


def _evaluate_policy_restrictions(
    *,
    is_synthetic: bool,
    medical_blocked: bool,
    policy_blockers: tuple[str, ...],
) -> DimensionEvaluation:
    if medical_blocked or policy_blockers:
        return DimensionEvaluation(
            dimension="policy_restrictions",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-13_POL-14_enforcement",
            policy_blockers=policy_blockers or ("POL-13", "POL-14"),
            reasons=(
                "Applicable policy restrictions enforced fail-closed "
                f"({', '.join(policy_blockers)}).",
            ),
        )
    if is_synthetic:
        return DimensionEvaluation(
            dimension="policy_restrictions",
            status=SUPPORTED_CONSTRAINT,
            rule_id="synthetic:policy_guard_active",
            is_synthetic=True,
            reasons=("Synthetic fixture evaluated with non-medical guard active.",),
        )
    return DimensionEvaluation(
        dimension="policy_restrictions",
        status=POLICY_BLOCKED,
        rule_id="policy:POL-13_POL-14_default_blocked",
        policy_blockers=("POL-13", "POL-14"),
        reasons=("POL-13 and POL-14 remain inactive/blocked for customer decisions.",),
    )


def _classify_environment(
    *,
    is_synthetic: bool,
    combined_input: CombinedDecisionInput,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
) -> tuple[
    str,
    str,
    str,
    bool,
    bool,
    bool,
    Literal["real", "isolated_test_only", "synthetic"],
    Literal["real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"],
]:
    is_test_only = bool(
        not is_synthetic
        and (
            combined_input.knowledge_result.test_only_authorization
            or any(
                "test_only_isolated_trust" in item.eligibility.restrictions
                for item in ffo_items
            )
        )
    )
    if is_synthetic:
        return (
            "synthetic_fixture",
            "synthetic",
            "synthetic_only",
            False,
            False,
            False,
            "synthetic",
            "isolated_synthetic_fixture",
        )
    if is_test_only:
        return (
            "ffo_corpus",
            "isolated_test_only_receipt",
            "isolated_test_only_receipt",
            True,
            False,
            False,
            "isolated_test_only",
            "isolated_test_only_receipt",
        )
    has_cust = any(item.eligibility.customer_eligible for item in ffo_items)
    has_usage = any(
        item.eligibility.customer_eligible and item.eligibility.knowledge_eligible
        for item in ffo_items
    )
    return (
        "ffo_corpus" if ffo_items else "none",
        "real_authoritative" if has_cust else "blocked_or_unavailable",
        "authoritative_published" if has_cust else "blocked_or_unavailable",
        False,
        has_usage,
        has_cust,
        "real",
        "real_evaluation",
    )


def _overall_body_outcome(dims: Sequence[DimensionEvaluation], is_synthetic: bool) -> str:
    statuses = {d.status for d in dims}
    if CONFLICTING_INFORMATION in statuses:
        return CONFLICTING_INFORMATION
    if not is_synthetic:
        if POLICY_BLOCKED in statuses:
            return POLICY_BLOCKED
        if INELIGIBLE_KNOWLEDGE in statuses:
            return INELIGIBLE_KNOWLEDGE
        if UNSUPPORTED_KNOWLEDGE in statuses:
            return UNSUPPORTED_KNOWLEDGE
    if SUPPORTED_CONSTRAINT in statuses:
        return SUPPORTED_CONSTRAINT
    if SUPPORTED_FEASIBLE in statuses:
        return SUPPORTED_FEASIBLE
    if SUPPORTED_COMPATIBLE in statuses:
        return SUPPORTED_COMPATIBLE
    if UNKNOWN in statuses:
        return UNKNOWN
    if INFORMATION_AVAILABLE in statuses:
        return INFORMATION_AVAILABLE
    return NOT_EVALUATED


# ---------------------------------------------------------------------------
# Public Pure-Domain Entry Point
# ---------------------------------------------------------------------------


def evaluate_body_appearance_intelligence(
    combined_input: CombinedDecisionInput,
    *,
    garment_queries: Sequence[GarmentCandidateQuery] | None = None,
    synthetic_constraints: Mapping[str, SyntheticBodyGarmentConstraintSpec] | None = None,
) -> BodyAppearanceResult:
    """Evaluate D2.6 Body Appearance Intelligence without modifying legacy scoring."""
    body_input = build_body_appearance_input(combined_input)
    ffo_items = tuple(
        item
        for item in combined_input.knowledge_result.items
        if item.doc_id is not None or item.doc_type in ("term", "rule", "relationship", "alias")
    )
    queries = tuple(
        garment_queries
        or (GarmentCandidateQuery(candidate_id="garment-baseline-check"),)
    )
    synth_map = dict(synthetic_constraints or {})

    evaluations: list[BodyCandidateEvaluation] = []
    for query in queries:
        spec = synth_map.get(query.candidate_id)
        is_synthetic = spec is not None
        medical_blocked = _is_medical_body_scope_request(query)

        d_type_shape = _evaluate_body_type_and_shape(body_input)
        d_meas = _evaluate_measurement_information(body_input)
        d_prop = _evaluate_derived_proportions(body_input)
        d_torso_leg = _evaluate_categorical_body_descriptor(
            body_input.fields["torso_leg_proportion"], "torso_leg_appearance"
        )
        d_shoulder = _evaluate_categorical_body_descriptor(
            body_input.fields["shoulder_slope"], "shoulder_appearance"
        )
        d_posture = _evaluate_posture_and_non_medical_boundary(body_input, query)
        d_fit = _evaluate_physical_garment_fit(
            body_input,
            query,
            ffo_items,
            spec=spec,
            medical_blocked=medical_blocked,
        )
        d_sil = _evaluate_silhouette_relationship(
            body_input,
            query,
            ffo_items,
            spec=spec,
            medical_blocked=medical_blocked,
        )
        d_pref = _evaluate_fit_preference_alignment(body_input, query)
        d_ev = _evaluate_evidence_and_uncertainty(body_input)

        raw_blockers: list[str] = []
        for dim in (d_posture, d_fit, d_sil, d_pref):
            for b in dim.policy_blockers:
                if b not in raw_blockers:
                    raw_blockers.append(b)
        d_policy = _evaluate_policy_restrictions(
            is_synthetic=is_synthetic,
            medical_blocked=medical_blocked,
            policy_blockers=tuple(raw_blockers),
        )

        all_dims = (
            d_type_shape,
            d_meas,
            d_prop,
            d_torso_leg,
            d_shoulder,
            d_posture,
            d_fit,
            d_sil,
            d_pref,
            d_ev,
            d_policy,
        )

        (
            k_origin,
            eval_mode,
            auth_scope,
            test_only,
            usage_elig,
            cust_elig,
            classification,
            synth_class,
        ) = _classify_environment(
            is_synthetic=is_synthetic,
            combined_input=combined_input,
            ffo_items=ffo_items,
        )
        expl_elig = bool(cust_elig and not test_only and not is_synthetic)

        consumed_personal = tuple(
            dict.fromkeys(f for dim in all_dims for f in dim.consumed_personal_fields)
        )
        consumed_knowledge = tuple(
            dict.fromkeys(f for dim in all_dims for f in dim.consumed_knowledge_fields)
        )
        missing_info = {
            dim.dimension: dim.missing_personal_fields + dim.missing_candidate_fields
            for dim in all_dims
            if dim.missing_personal_fields or dim.missing_candidate_fields
        }

        trace = BodyEvaluationTrace(
            decision_task=combined_input.decision_task,
            candidate_id=query.candidate_id,
            personal_field_refs=tuple(f"appearance.body.{k}" for k in ALL_BODY_FIELDS),
            resolved_values_used={
                k: body_input.fields[k].normalized_value for k in ALL_BODY_FIELDS
            },
            relevant_evidence={
                k: {
                    "source": body_input.fields[k].source,
                    "confirmed": body_input.fields[k].confirmed_by_user,
                    "confidence": body_input.fields[k].confidence,
                    "explicit_correction": body_input.fields[k].explicit_correction,
                    "explicit_clear": body_input.fields[k].explicit_clear,
                }
                for k in ALL_BODY_FIELDS
            },
            selected_sources={k: body_input.fields[k].source for k in ALL_BODY_FIELDS},
            confirmation_states={
                k: body_input.fields[k].confirmed_by_user for k in ALL_BODY_FIELDS
            },
            explicit_correction_states={
                k: body_input.fields[k].explicit_correction for k in ALL_BODY_FIELDS
            },
            conflict_and_freshness={
                k: {
                    "has_conflict": body_input.fields[k].has_conflict,
                    "is_stale": body_input.fields[k].is_stale,
                }
                for k in ALL_BODY_FIELDS
            },
            derived_proportion_provenance={
                p_key: {
                    "value": p_st.value,
                    "method": p_st.method,
                    "status": p_st.status,
                    "numerator": p_st.numerator_field,
                    "denominator": p_st.denominator_field,
                }
                for p_key, p_st in body_input.derived_proportions.items()
            },
            candidate_construction_refs=tuple(
                x
                for x in (
                    query.canonical_garment_id,
                    query.construction,
                    query.fit_classification,
                    query.silhouette,
                )
                if x
            ),
            applicable_knowledge_docs=tuple(item.doc_id for item in ffo_items),
            applicable_claims_or_rules=tuple(
                item.doc_id for item in ffo_items if item.doc_type == "rule"
            ),
            knowledge_origin=k_origin,
            evaluation_mode=eval_mode,
            authorization_scope=auth_scope,
            test_only=test_only,
            usage_eligible=usage_elig,
            customer_eligible=cust_elig,
            explanation_eligible=expl_elig,
            classification=classification,
            synthetic_classification=synth_class,
            dimensions_evaluated=tuple(dim.dimension for dim in all_dims),
            missing_or_unknown_info=missing_info,
            policy_restrictions=tuple(raw_blockers),
            consumed_personal_fields=consumed_personal,
            consumed_knowledge_fields=consumed_knowledge,
            score_influence=False,
            ranking_influence=False,
            explanation_influence=False,
        )

        evaluations.append(
            BodyCandidateEvaluation(
                candidate_id=query.candidate_id,
                overall_status=_overall_body_outcome(all_dims, is_synthetic),
                body_type_and_shape_information=d_type_shape,
                measurement_information=d_meas,
                derived_proportion_information=d_prop,
                torso_leg_appearance=d_torso_leg,
                shoulder_appearance=d_shoulder,
                posture_appearance_and_non_medical_boundary=d_posture,
                physical_garment_fit_feasibility=d_fit,
                silhouette_relationship_evaluation=d_sil,
                explicit_fit_preference_alignment=d_pref,
                evidence_and_uncertainty=d_ev,
                policy_restrictions=d_policy,
                knowledge_origin=k_origin,
                evaluation_mode=eval_mode,
                authorization_scope=auth_scope,
                test_only=test_only,
                usage_eligible=usage_elig,
                customer_eligible=cust_elig,
                explanation_eligible=expl_elig,
                policy_blockers=tuple(raw_blockers),
                limitations=body_input.limitations,
                trace=trace,
            )
        )

    return BodyAppearanceResult(
        decision_task=combined_input.decision_task,
        body_input=body_input,
        candidate_evaluations=tuple(evaluations),
        original_resolution_trace=combined_input.context_result.trace,
        knowledge_resolution_trace=combined_input.knowledge_result.trace,
        limitations=body_input.limitations,
        score_influence=False,
        ranking_influence=False,
        explanation_influence=False,
    )
