"""Shared Appearance Evaluation Foundation and Bounded Hair/Grooming Pilot (Module 4 — D2.1).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D2.1):
- Reuses D1 `DecisionContext`, `ContextBuildResult`, `KnowledgeResolver`,
  `CombinedDecisionInput`, `HairstyleConsumerResult`, and `GroomingConsumerResult`.
- Distinguishes aesthetic compatibility, physical/construction feasibility,
  maintenance feasibility, preference alignment, transformation feasibility,
  facial attribute boundary, evidence quality, unknown information,
  unsupported knowledge, ineligible knowledge, conflicting information, and
  unresolved policy dependencies.
- Never combines these dimensions into a numerical suitability score or
  introduces arbitrary weights.
- Never modifies existing production recommendation scoring, ranking, or
  customer-facing contracts.
- Real FFO hair/grooming knowledge remains draft/dormant; real-knowledge
  paths fail closed (`ineligible_knowledge` / `unsupported_knowledge`), while
  explicitly marked `SyntheticConstraintSpec` fixtures verify evaluation
  mechanics in isolated tests.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal

from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services import analysis_rules, grooming_rules
from app.domain.services.context_builder import ContextBuildResult, ResolutionTrace
from app.domain.services.decision_context import DecisionContext, _freeze_value
from app.domain.services.decision_context import AttributeEvidenceSnapshot
from app.domain.services.grooming_consumer import (
    GroomingConsumerResult,
    GroomingJourney,
    evaluate_grooming_from_combined_input,
)
from app.domain.services.hairstyle_consumer import (
    HairstyleConsumerResult,
    evaluate_hairstyle_from_combined_input,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    EligibilityOutcome,
    KnowledgeResolutionTraceEntry,
    ResolvedKnowledgeItem,
)


# ---------------------------------------------------------------------------
# Outcome & Gap Semantics (Task D)
# ---------------------------------------------------------------------------

SUPPORTED_COMPATIBLE = "supported_compatible"
SUPPORTED_INCOMPATIBLE = "supported_incompatible"
SUPPORTED_FEASIBLE = "supported_feasible"
SUPPORTED_CONSTRAINT = "supported_constraint"
CONDITIONAL_FEASIBILITY = "conditional_feasibility"
INFORMATION_AVAILABLE = "information_available"
UNKNOWN = "unknown"
NOT_EVALUATED = "not_evaluated"
UNSUPPORTED_KNOWLEDGE = "unsupported_knowledge"
INELIGIBLE_KNOWLEDGE = "ineligible_knowledge"
CONFLICTING_INFORMATION = "conflicting_information"
POLICY_BLOCKED = "policy_blocked"

VALID_DIMENSION_STATUSES: frozenset[str] = frozenset(
    {
        SUPPORTED_COMPATIBLE,
        SUPPORTED_INCOMPATIBLE,
        SUPPORTED_FEASIBLE,
        SUPPORTED_CONSTRAINT,
        CONDITIONAL_FEASIBILITY,
        INFORMATION_AVAILABLE,
        UNKNOWN,
        NOT_EVALUATED,
        UNSUPPORTED_KNOWLEDGE,
        INELIGIBLE_KNOWLEDGE,
        CONFLICTING_INFORMATION,
        POLICY_BLOCKED,
    }
)

GAP_MISSING_PERSONAL_INFO = "missing_personal_information"
GAP_MISSING_CANDIDATE_CONSTRUCTION = "missing_candidate_construction"
GAP_MISSING_APPLICABLE_PRINCIPLE = "missing_applicable_principle"
GAP_INELIGIBLE_EVIDENCE = "ineligible_supporting_evidence"
GAP_UNRESOLVED_POLICY = "unresolved_policy"


# ---------------------------------------------------------------------------
# Resolved Appearance Input Boundary (Tasks E, F, K, L)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AppearanceMaintenanceInput:
    """Explicit maintenance availability boundary without mutating DecisionContext."""

    maintenance_preference: str | None = None
    practical_restrictions: str | None = None
    available_daily_minutes: int | None = None
    available_weekly_minutes: int | None = None

    def __post_init__(self) -> None:
        if self.available_daily_minutes is not None and self.available_daily_minutes < 0:
            raise ValueError("available_daily_minutes must be >= 0 when provided")
        if self.available_weekly_minutes is not None and self.available_weekly_minutes < 0:
            raise ValueError("available_weekly_minutes must be >= 0 when provided")


@dataclass(frozen=True)
class AppearanceResolvedInputBoundary:
    """Read-only projection of resolved D1 appearance, G1, maintenance, and evidence."""

    # Face + G1
    face_shape: str | None
    forehead_height_category: str | None
    jawline_shape: str | None
    chin_shape: str | None
    cheekbone_prominence: str | None
    hairline_boundary_shape: str | None
    facial_profile_subjects: Mapping[str, Any] | None
    # Hair
    hair_type: str | None
    hair_texture: str | None
    hair_density: str | None
    hair_length_category: str | None
    hair_length_cm: float | None
    hair_color: str | None
    hair_coverage_pattern: str | None
    hair_growth_direction: str | None
    cowlick_present: bool | None
    current_hairstyle_id: str | None
    # Beard & grooming
    beard_present: bool | None
    current_beard_style_id: str | None
    beard_density: str | None
    beard_length_category: str | None
    beard_length_cm: float | None
    beard_color: str | None
    beard_coverage_pattern: str | None
    beard_growth_direction: str | None
    # Skin (boundary only in D2.1)
    skin_tone: str | None
    skin_undertone: str | None
    skin_surface_appearance: str | None
    skin_visible_texture: str | None
    skin_tone_evenness: str | None
    # Body (boundary only in D2.1)
    body_type: str | None
    body_shape: str | None
    height_cm: float | None
    body_proportions: Mapping[str, Any] | None
    # Preferences & maintenance
    preferred_look_ids: frozenset[str]
    excluded_look_ids: frozenset[str]
    appearance_boundaries: str | None
    maintenance: AppearanceMaintenanceInput
    # Evidence & conflicts
    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot]
    explicit_corrections: Mapping[str, Any]

    def __post_init__(self) -> None:
        if self.facial_profile_subjects is not None:
            object.__setattr__(
                self, "facial_profile_subjects", _freeze_value(self.facial_profile_subjects)
            )
        if self.body_proportions is not None:
            object.__setattr__(self, "body_proportions", _freeze_value(self.body_proportions))
        object.__setattr__(
            self, "attribute_evidence", _freeze_value(self.attribute_evidence)
        )
        object.__setattr__(
            self, "explicit_corrections", _freeze_value(self.explicit_corrections)
        )


def build_appearance_input_boundary(
    ctx: DecisionContext,
    *,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
) -> AppearanceResolvedInputBoundary:
    """Project D1 `DecisionContext` into the shared appearance input boundary."""
    app = ctx.appearance
    return AppearanceResolvedInputBoundary(
        face_shape=app.face.face_shape,
        forehead_height_category=app.face.forehead_height_category,
        jawline_shape=app.face.jawline_shape,
        chin_shape=app.face.chin_shape,
        cheekbone_prominence=app.face.cheekbone_prominence,
        hairline_boundary_shape=app.face.hairline_boundary_shape or app.hair.hairline_boundary_shape,
        facial_profile_subjects=app.face.facial_profile_subjects,
        hair_type=app.hair.hair_type,
        hair_texture=app.hair.hair_texture,
        hair_density=app.hair.hair_density,
        hair_length_category=app.hair.hair_length_category,
        hair_length_cm=app.hair.hair_length_cm,
        hair_color=app.hair.hair_color,
        hair_coverage_pattern=app.hair.hair_coverage_pattern,
        hair_growth_direction=app.hair.hair_growth_direction,
        cowlick_present=app.hair.cowlick_present,
        current_hairstyle_id=app.hair.current_hairstyle_id,
        beard_present=app.beard.beard_present,
        current_beard_style_id=app.beard.current_beard_style_id,
        beard_density=app.beard.beard_density,
        beard_length_category=app.beard.beard_length_category,
        beard_length_cm=app.beard.beard_length_cm,
        beard_color=app.beard.beard_color,
        beard_coverage_pattern=app.beard.beard_coverage_pattern,
        beard_growth_direction=app.beard.beard_growth_direction,
        skin_tone=app.skin.skin_tone,
        skin_undertone=app.skin.skin_undertone,
        skin_surface_appearance=app.skin.skin_surface_appearance,
        skin_visible_texture=app.skin.skin_visible_texture,
        skin_tone_evenness=app.skin.skin_tone_evenness,
        body_type=app.body.body_type,
        body_shape=app.body.body_shape,
        height_cm=app.body.height_cm,
        body_proportions=app.body.body_proportions,
        preferred_look_ids=ctx.preferences.preferred_look_ids,
        excluded_look_ids=ctx.preferences.excluded_look_ids,
        appearance_boundaries=ctx.preferences.appearance_boundaries,
        maintenance=AppearanceMaintenanceInput(
            maintenance_preference=ctx.lifestyle.maintenance_preference,
            practical_restrictions=ctx.lifestyle.practical_restrictions,
            available_daily_minutes=available_daily_minutes,
            available_weekly_minutes=available_weekly_minutes,
        ),
        attribute_evidence=ctx.evidence.attribute_evidence,
        explicit_corrections=ctx.evidence.explicit_corrections,
    )


# ---------------------------------------------------------------------------
# Synthetic Test Fixture Contract (Tasks I, J, N — test-only)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SyntheticConstraintSpec:
    """Explicitly isolated synthetic constraint fixture for mechanism verification.

    Never represents real professional fashion advice or authoritative FFO rules.
    """

    fixture_id: str
    candidate_code: str
    domain: Literal["hair", "grooming"]
    min_hair_length_cm: float | None = None
    allowed_hair_densities: tuple[str, ...] = ()
    allowed_hair_textures: tuple[str, ...] = ()
    required_beard_coverage: tuple[str, ...] = ()
    min_beard_length_cm: float | None = None
    requires_beard_growth_capable: bool = False
    required_daily_minutes: int | None = None
    max_daily_minutes: int | None = None
    description: str = ""
    is_synthetic_fixture: Literal[True] = True


# ---------------------------------------------------------------------------
# Shared Appearance Evaluation Contract & Trace (Tasks C, M)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DimensionEvaluation:
    """Immutable evaluation of a single appearance decision dimension."""

    dimension: str
    status: str
    is_synthetic: bool = False
    rule_id: str | None = None
    consumed_personal_fields: tuple[str, ...] = ()
    consumed_knowledge_fields: tuple[str, ...] = ()
    missing_personal_fields: tuple[str, ...] = ()
    missing_candidate_fields: tuple[str, ...] = ()
    policy_blockers: tuple[str, ...] = ()
    evidence_notes: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.status not in VALID_DIMENSION_STATUSES:
            raise ValueError(f"Unsupported dimension status: {self.status!r}")


@dataclass(frozen=True)
class AppearanceEvaluationTrace:
    """Minimal structured trace distinguishing contract inputs, reads, and effects."""

    candidate_id: str
    domain: str
    resolved_personal_fields: Mapping[str, Any]
    relevant_evidence: Mapping[str, Any]
    candidate_knowledge_refs: tuple[str, ...]
    knowledge_identity_resolution: tuple[Mapping[str, Any], ...]
    knowledge_lifecycle: tuple[str, ...]
    knowledge_eligibility: tuple[Mapping[str, Any], ...]
    evaluated_dimensions: tuple[str, ...]
    rules_or_constraints_used: tuple[str, ...]
    selected_outcomes: Mapping[str, str]
    unknown_or_missing_inputs: tuple[str, ...]
    unsupported_rules: tuple[str, ...]
    policy_limitations: tuple[str, ...]
    contract_inputs: tuple[str, ...]
    actual_reads: tuple[str, ...]
    actual_evaluation_effects: tuple[str, ...]
    is_synthetic_evaluation: bool
    original_resolution_trace: ResolutionTrace
    knowledge_resolution_trace: tuple[KnowledgeResolutionTraceEntry, ...]
    score_influence: bool = False
    ranking_influence: bool = False
    explanation_influence: bool = False
    knowledge_origin: str = "none"
    evaluation_mode: str = "blocked_or_unavailable"
    authorization_scope: str = "none"
    test_only: bool = False
    usage_eligible: bool = False
    customer_eligible: bool = False
    decision_influence: Mapping[str, bool] = field(
        default_factory=lambda: {"score": False, "ranking": False, "explanation": False}
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "resolved_personal_fields", _freeze_value(self.resolved_personal_fields)
        )
        object.__setattr__(
            self, "relevant_evidence", _freeze_value(self.relevant_evidence)
        )
        object.__setattr__(
            self,
            "knowledge_identity_resolution",
            tuple(_freeze_value(x) for x in self.knowledge_identity_resolution),
        )
        object.__setattr__(
            self,
            "knowledge_eligibility",
            tuple(_freeze_value(x) for x in self.knowledge_eligibility),
        )
        object.__setattr__(
            self, "selected_outcomes", _freeze_value(self.selected_outcomes)
        )
        object.__setattr__(
            self, "decision_influence", _freeze_value(self.decision_influence)
        )


@dataclass(frozen=True)
class AppearanceCandidateEvaluation:
    """Pure-domain, immutable evaluation of one candidate style without scoring."""

    decision_task: str
    candidate_id: str
    candidate_domain: str
    current_appearance: AppearanceResolvedInputBoundary
    candidate_info: Mapping[str, Any]
    aesthetic_compatibility: DimensionEvaluation
    physical_feasibility: DimensionEvaluation
    maintenance_feasibility: DimensionEvaluation
    preference_alignment: DimensionEvaluation
    transformation_feasibility: DimensionEvaluation
    facial_attribute_boundary: DimensionEvaluation
    applicable_evidence: Mapping[str, AttributeEvidenceSnapshot]
    unknown_or_missing_information: Mapping[str, tuple[str, ...]]
    knowledge_eligibility: tuple[EligibilityOutcome, ...]
    evaluation_limitations: tuple[str, ...]
    unresolved_policy_dependencies: tuple[str, ...]
    overall_outcome: str
    structured_reasons: tuple[str, ...]
    is_synthetic_evaluation: bool
    trace: AppearanceEvaluationTrace
    knowledge_origin: str = "none"
    evaluation_mode: str = "blocked_or_unavailable"
    authorization_scope: str = "none"
    test_only: bool = False
    usage_eligible: bool = False
    customer_eligible: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "candidate_info", _freeze_value(self.candidate_info))
        object.__setattr__(
            self, "applicable_evidence", _freeze_value(self.applicable_evidence)
        )
        object.__setattr__(
            self,
            "unknown_or_missing_information",
            _freeze_value(self.unknown_or_missing_information),
        )


@dataclass(frozen=True)
class AppearancePilotResult:
    """Internal D2.1 pilot result preserving legacy D1 consumer parity intact."""

    decision_task: str
    domain: Literal["hair", "grooming"]
    legacy_consumer_result: HairstyleConsumerResult | GroomingConsumerResult
    candidate_evaluations: tuple[AppearanceCandidateEvaluation, ...]
    input_boundary: AppearanceResolvedInputBoundary
    synthetic_fixtures_used: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Shared Helpers
# ---------------------------------------------------------------------------


_G1_FIELDS: tuple[str, ...] = (
    "forehead_height_category",
    "jawline_shape",
    "chin_shape",
    "cheekbone_prominence",
    "hairline_boundary_shape",
)


def _evaluate_g1_facial_boundary(
    boundary: AppearanceResolvedInputBoundary,
    resolution_trace: ResolutionTrace | None = None,
) -> DimensionEvaluation:
    """Record G1 facial attributes at the boundary without applying harmony rules (Task K)."""
    present: list[str] = []
    missing: list[str] = []
    conflicts: list[str] = []
    evidence_notes: list[str] = []
    for key in _G1_FIELDS:
        val = getattr(boundary, key)
        if val is not None:
            present.append(f"appearance.face.{key}")
        else:
            missing.append(f"appearance.face.{key}")
        ev = boundary.attribute_evidence.get(key) or boundary.attribute_evidence.get(
            f"face.{key}"
        )
        trace_field = (
            (
                resolution_trace.fields.get(key)
                or resolution_trace.fields.get(f"appearance.face.{key}")
            )
            if resolution_trace is not None
            else None
        )
        if (ev is not None and ev.has_conflict) or (
            trace_field is not None and trace_field.has_conflict
        ):
            conflicts.append(key)
        if ev is not None:
            evidence_notes.append(f"{key}:status={ev.status},source={ev.source}")

    reasons = [
        "G1 facial descriptors are preserved at the evaluation boundary; "
        "facial harmony rules are deferred to D2.2 and blocked on APP-01..04 and KE5."
    ]
    if conflicts:
        reasons.append(f"Conflicting facial attribute observations preserved: {conflicts}")

    return DimensionEvaluation(
        dimension="facial_attribute_boundary",
        status=CONFLICTING_INFORMATION if conflicts else NOT_EVALUATED,
        is_synthetic=False,
        rule_id="boundary:g1_facial_attributes",
        consumed_personal_fields=(),
        consumed_knowledge_fields=(),
        missing_personal_fields=tuple(missing),
        missing_candidate_fields=("KE5_face_entities",),
        policy_blockers=("APP-01..04",),
        evidence_notes=tuple(evidence_notes),
        reasons=tuple(reasons),
    )


def _evaluate_preference_alignment(
    candidate_id: str,
    boundary: AppearanceResolvedInputBoundary,
) -> DimensionEvaluation:
    if candidate_id in boundary.excluded_look_ids:
        return DimensionEvaluation(
            dimension="preference_alignment",
            status=SUPPORTED_CONSTRAINT,
            rule_id="preferences.excluded_look_ids",
            consumed_personal_fields=("preferences.excluded_look_ids",),
            reasons=(f"Candidate '{candidate_id}' is explicitly excluded by user preferences.",),
        )
    if candidate_id in boundary.preferred_look_ids:
        return DimensionEvaluation(
            dimension="preference_alignment",
            status=SUPPORTED_COMPATIBLE,
            rule_id="preferences.preferred_look_ids",
            consumed_personal_fields=("preferences.preferred_look_ids",),
            reasons=(f"Candidate '{candidate_id}' is explicitly preferred by user preferences.",),
        )
    return DimensionEvaluation(
        dimension="preference_alignment",
        status=NOT_EVALUATED,
        rule_id="preferences.neutral",
        reasons=(f"No explicit preference or exclusion recorded for '{candidate_id}'.",),
    )


def _evaluate_maintenance(
    candidate_maintenance_text: str,
    boundary: AppearanceResolvedInputBoundary,
    synthetic_spec: SyntheticConstraintSpec | None,
) -> DimensionEvaluation:
    """Evaluate maintenance feasibility separately from aesthetic compatibility (Task L)."""
    daily_mins = boundary.maintenance.available_daily_minutes
    demand_mins = (
        synthetic_spec.required_daily_minutes
        if synthetic_spec is not None and synthetic_spec.required_daily_minutes is not None
        else (synthetic_spec.max_daily_minutes if synthetic_spec is not None else None)
    )
    if synthetic_spec is not None and demand_mins is not None:
        if daily_mins is None:
            return DimensionEvaluation(
                dimension="maintenance_feasibility",
                status=UNKNOWN,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}:maintenance",
                missing_personal_fields=("lifestyle.available_daily_minutes",),
                reasons=(
                    "Available daily maintenance time is unknown; unknown time does not "
                    "establish low maintenance tolerance.",
                ),
            )
        if daily_mins < demand_mins:
            return DimensionEvaluation(
                dimension="maintenance_feasibility",
                status=SUPPORTED_CONSTRAINT,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}:maintenance",
                consumed_personal_fields=("lifestyle.available_daily_minutes",),
                consumed_knowledge_fields=("synthetic.required_daily_minutes",),
                reasons=(
                    f"Synthetic fixture: available_daily_minutes={daily_mins} is below "
                    f"fixture demand {demand_mins}.",
                ),
            )
        return DimensionEvaluation(
            dimension="maintenance_feasibility",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=True,
            rule_id=f"synthetic:{synthetic_spec.fixture_id}:maintenance",
            consumed_personal_fields=("lifestyle.available_daily_minutes",),
            consumed_knowledge_fields=("synthetic.required_daily_minutes",),
            reasons=(
                f"Synthetic fixture: available_daily_minutes={daily_mins} meets "
                f"fixture demand {demand_mins}.",
            ),
        )

    missing_personal: list[str] = []
    if daily_mins is None:
        missing_personal.append("lifestyle.available_daily_minutes")
    if boundary.maintenance.maintenance_preference is None:
        missing_personal.append("lifestyle.maintenance_preference")

    return DimensionEvaluation(
        dimension="maintenance_feasibility",
        status=POLICY_BLOCKED,
        is_synthetic=False,
        rule_id="policy:POL-18",
        missing_personal_fields=tuple(missing_personal),
        missing_candidate_fields=("structured_maintenance_requirements",),
        policy_blockers=("POL-18",),
        reasons=(
            f"Catalog maintenance text ({candidate_maintenance_text!r}) is descriptive only; "
            "executable maintenance enforcement is blocked on POL-18 and structured knowledge.",
        ),
    )


def _find_matching_ffo_items(
    knowledge_items: tuple[ResolvedKnowledgeItem, ...],
    candidate_code: str,
) -> tuple[ResolvedKnowledgeItem, ...]:
    matches: list[ResolvedKnowledgeItem] = []
    for item in knowledge_items:
        if item.knowledge_source != "ffo_corpus":
            continue
        if item.identity.operational_code == candidate_code or (
            item.doc_id and candidate_code.replace("_", "-") in item.doc_id
        ):
            matches.append(item)
    return tuple(matches)


def _overall_outcome(
    aesthetic: DimensionEvaluation,
    physical: DimensionEvaluation,
    maintenance: DimensionEvaluation,
    is_synthetic: bool,
) -> str:
    if not is_synthetic and physical.status in (INELIGIBLE_KNOWLEDGE, UNSUPPORTED_KNOWLEDGE):
        return physical.status
    for status in (
        CONFLICTING_INFORMATION,
        SUPPORTED_CONSTRAINT,
        SUPPORTED_INCOMPATIBLE,
        CONDITIONAL_FEASIBILITY,
        UNKNOWN,
        POLICY_BLOCKED,
        SUPPORTED_FEASIBLE,
        SUPPORTED_COMPATIBLE,
    ):
        if status in (physical.status, maintenance.status, aesthetic.status):
            return status
    return NOT_EVALUATED


def _build_trace_and_eval(
    *,
    decision_task: str,
    candidate_id: str,
    domain: str,
    boundary: AppearanceResolvedInputBoundary,
    candidate_info: Mapping[str, Any],
    aesthetic: DimensionEvaluation,
    physical: DimensionEvaluation,
    maintenance: DimensionEvaluation,
    preference: DimensionEvaluation,
    transformation: DimensionEvaluation,
    facial_boundary: DimensionEvaluation,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    combined_input: CombinedDecisionInput,
    relevant_evidence_keys: tuple[str, ...],
) -> AppearanceCandidateEvaluation:
    dims = (aesthetic, physical, maintenance, preference, transformation, facial_boundary)
    is_synthetic = any(d.is_synthetic for d in dims)

    actual_reads: list[str] = []
    actual_effects: list[str] = []
    rules_used: list[str] = []
    missing_personal: list[str] = []
    missing_candidate: list[str] = []
    policy_blockers: list[str] = []
    reasons: list[str] = []

    for d in dims:
        for f in d.consumed_personal_fields:
            if f not in actual_reads:
                actual_reads.append(f)
        if d.status not in (NOT_EVALUATED, UNSUPPORTED_KNOWLEDGE, INELIGIBLE_KNOWLEDGE):
            actual_effects.append(f"{d.dimension}:{d.status}")
        if d.rule_id and d.rule_id not in rules_used:
            rules_used.append(d.rule_id)
        for f in d.missing_personal_fields:
            if f not in missing_personal:
                missing_personal.append(f)
        for f in d.missing_candidate_fields:
            if f not in missing_candidate:
                missing_candidate.append(f)
        for p in d.policy_blockers:
            if p not in policy_blockers:
                policy_blockers.append(p)
        reasons.extend(d.reasons)

    applicable_evidence = {
        k: v
        for k, v in boundary.attribute_evidence.items()
        if k in relevant_evidence_keys or k.split(".")[-1] in relevant_evidence_keys
    }
    eligibilities = tuple(item.eligibility for item in ffo_items)

    ineligible_evidence_notes: list[str] = []
    for item in ffo_items:
        if not item.eligibility.eligible or not item.eligibility.customer_eligible:
            ineligible_evidence_notes.append(
                f"{item.doc_id or item.requested_concept}:{item.eligibility.reason}"
            )

    unknown_map: dict[str, tuple[str, ...]] = {
        GAP_MISSING_PERSONAL_INFO: tuple(missing_personal),
        GAP_MISSING_CANDIDATE_CONSTRUCTION: tuple(missing_candidate),
        GAP_MISSING_APPLICABLE_PRINCIPLE: (
            ("KE5_face_entities",) if "KE5_face_entities" in missing_candidate else ()
        ),
        GAP_INELIGIBLE_EVIDENCE: tuple(ineligible_evidence_notes),
        GAP_UNRESOLVED_POLICY: tuple(policy_blockers),
    }

    limitations: list[str] = list(combined_input.limitations)
    if not is_synthetic:
        limitations.append("real_ffo_feasibility_knowledge_ineligible_or_unsupported")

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
        knowledge_origin = "synthetic_fixture"
        evaluation_mode = "synthetic"
        authorization_scope = "synthetic_only"
        usage_eligible = False
        customer_eligible = False
    elif is_test_only:
        knowledge_origin = "ffo_corpus" if ffo_items else "operational_catalog"
        evaluation_mode = "isolated_test_only"
        authorization_scope = "isolated_test_only_receipt"
        usage_eligible = bool(ffo_items and all(item.eligibility.eligible for item in ffo_items))
        customer_eligible = False
    else:
        knowledge_origin = "ffo_corpus" if ffo_items else "operational_catalog"
        usage_eligible = bool(ffo_items and all(item.eligibility.eligible for item in ffo_items))
        customer_eligible = bool(
            ffo_items and all(item.eligibility.customer_eligible for item in ffo_items)
        )
        evaluation_mode = (
            "authoritative" if (usage_eligible and customer_eligible) else "blocked_or_unavailable"
        )
        authorization_scope = (
            "authoritative_non_test"
            if any(
                item.eligibility.receipt_verified
                and "test_only_isolated_trust" not in item.eligibility.restrictions
                for item in ffo_items
            )
            else "none"
        )

    trace = AppearanceEvaluationTrace(
        candidate_id=candidate_id,
        domain=domain,
        resolved_personal_fields={
            "face_shape": boundary.face_shape,
            "hair_length_cm": boundary.hair_length_cm,
            "hair_density": boundary.hair_density,
            "hair_texture": boundary.hair_texture,
            "beard_present": boundary.beard_present,
            "beard_length_cm": boundary.beard_length_cm,
            "beard_coverage_pattern": boundary.beard_coverage_pattern,
            "available_daily_minutes": boundary.maintenance.available_daily_minutes,
        },
        relevant_evidence={
            k: {
                "status": v.status,
                "source": v.source,
                "confirmed_by_user": v.confirmed_by_user,
                "has_conflict": v.has_conflict,
            }
            for k, v in applicable_evidence.items()
        },
        candidate_knowledge_refs=tuple(
            item.doc_id or item.requested_concept for item in ffo_items
        ),
        knowledge_identity_resolution=tuple(
            {
                "requested": item.requested_concept,
                "resolution_kind": item.identity.resolution_kind,
                "canonical_id": item.identity.canonical_id,
                "mapping_kind": item.identity.mapping_kind,
            }
            for item in ffo_items
        ),
        knowledge_lifecycle=tuple(
            item.lifecycle_status or "unknown" for item in ffo_items
        ),
        knowledge_eligibility=tuple(
            {
                "eligible": item.eligibility.eligible,
                "customer_eligible": item.eligibility.customer_eligible,
                "reason": item.eligibility.reason,
            }
            for item in ffo_items
        ),
        evaluated_dimensions=tuple(d.dimension for d in dims),
        rules_or_constraints_used=tuple(rules_used),
        selected_outcomes={d.dimension: d.status for d in dims},
        unknown_or_missing_inputs=tuple(missing_personal),
        unsupported_rules=tuple(missing_candidate),
        policy_limitations=tuple(policy_blockers),
        contract_inputs=tuple(
            f"appearance.{k}" for k in ("face.face_shape", "hair", "beard", "skin", "body")
        ),
        actual_reads=tuple(actual_reads),
        actual_evaluation_effects=tuple(actual_effects),
        is_synthetic_evaluation=is_synthetic,
        original_resolution_trace=combined_input.context_result.trace,
        knowledge_resolution_trace=combined_input.knowledge_result.trace,
        score_influence=False,
        ranking_influence=False,
        explanation_influence=False,
        knowledge_origin=knowledge_origin,
        evaluation_mode=evaluation_mode,
        authorization_scope=authorization_scope,
        test_only=is_test_only,
        usage_eligible=usage_eligible,
        customer_eligible=customer_eligible,
        decision_influence={"score": False, "ranking": False, "explanation": False},
    )

    return AppearanceCandidateEvaluation(
        decision_task=decision_task,
        candidate_id=candidate_id,
        candidate_domain=domain,
        current_appearance=boundary,
        candidate_info=candidate_info,
        aesthetic_compatibility=aesthetic,
        physical_feasibility=physical,
        maintenance_feasibility=maintenance,
        preference_alignment=preference,
        transformation_feasibility=transformation,
        facial_attribute_boundary=facial_boundary,
        applicable_evidence=applicable_evidence,
        unknown_or_missing_information=unknown_map,
        knowledge_eligibility=eligibilities,
        evaluation_limitations=tuple(dict.fromkeys(limitations)),
        unresolved_policy_dependencies=tuple(policy_blockers),
        overall_outcome=_overall_outcome(aesthetic, physical, maintenance, is_synthetic),
        structured_reasons=tuple(reasons),
        is_synthetic_evaluation=is_synthetic,
        trace=trace,
        knowledge_origin=knowledge_origin,
        evaluation_mode=evaluation_mode,
        authorization_scope=authorization_scope,
        test_only=is_test_only,
        usage_eligible=usage_eligible,
        customer_eligible=customer_eligible,
    )


# ---------------------------------------------------------------------------
# Bounded Hairstyle Feasibility Pilot (Task I)
# ---------------------------------------------------------------------------


def _evaluate_hair_physical_and_transformation(
    candidate_code: str,
    boundary: AppearanceResolvedInputBoundary,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    synthetic_spec: SyntheticConstraintSpec | None,
) -> tuple[DimensionEvaluation, DimensionEvaluation]:
    if synthetic_spec is None:
        if ffo_items:
            ineligible = [
                item
                for item in ffo_items
                if not item.eligibility.eligible or not item.eligibility.customer_eligible
            ]
            if ineligible:
                return (
                    DimensionEvaluation(
                        dimension="physical_feasibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=False,
                        rule_id="ffo:eligibility_gate",
                        missing_candidate_fields=("eligible_hair_construction_rule",),
                        reasons=(
                            f"FFO hair profile for '{candidate_code}' is ineligible "
                            f"({ineligible[0].eligibility.reason}); draft knowledge cannot "
                            "drive customer evaluation.",
                        ),
                    ),
                    DimensionEvaluation(
                        dimension="transformation_feasibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=False,
                        rule_id="ffo:eligibility_gate",
                        reasons=("Transformation knowledge is draft/ineligible.",),
                    ),
                )
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=UNSUPPORTED_KNOWLEDGE,
                is_synthetic=False,
                rule_id="catalog:no_executable_construction",
                missing_candidate_fields=("hair_construction_requirements",),
                reasons=(
                    f"No eligible executable hair construction rule exists for '{candidate_code}'.",
                ),
            ),
            DimensionEvaluation(
                dimension="transformation_feasibility",
                status=UNSUPPORTED_KNOWLEDGE,
                is_synthetic=False,
                rule_id="catalog:no_transformation_rule",
                reasons=("No eligible hair transformation rule exists.",),
            ),
        )

    consumed: list[str] = []
    missing: list[str] = []
    constraints: list[str] = []
    feasible_notes: list[str] = []
    transform_status = NOT_EVALUATED
    transform_reasons: list[str] = []

    if synthetic_spec.min_hair_length_cm is not None:
        if boundary.hair_length_cm is None:
            missing.append("appearance.hair.hair_length_cm")
        else:
            consumed.append("appearance.hair.hair_length_cm")
            if boundary.hair_length_cm < synthetic_spec.min_hair_length_cm:
                constraints.append(
                    f"Current hair_length_cm={boundary.hair_length_cm} is below "
                    f"synthetic requirement {synthetic_spec.min_hair_length_cm} cm."
                )
                transform_status = UNKNOWN
                transform_reasons.append(
                    "Currently short hair does not establish permanent impossibility; "
                    "hair growth duration/capability is unknown."
                )
            else:
                feasible_notes.append(
                    f"hair_length_cm={boundary.hair_length_cm} meets synthetic "
                    f"minimum {synthetic_spec.min_hair_length_cm} cm."
                )

    if synthetic_spec.allowed_hair_densities:
        if boundary.hair_density is None:
            missing.append("appearance.hair.hair_density")
        else:
            consumed.append("appearance.hair.hair_density")
            if boundary.hair_density.lower() not in synthetic_spec.allowed_hair_densities:
                constraints.append(
                    f"hair_density={boundary.hair_density!r} is outside synthetic "
                    f"allowed {synthetic_spec.allowed_hair_densities}."
                )
            else:
                feasible_notes.append(
                    f"hair_density={boundary.hair_density!r} satisfies synthetic fixture."
                )

    if synthetic_spec.allowed_hair_textures:
        if boundary.hair_texture is None:
            missing.append("appearance.hair.hair_texture")
        else:
            consumed.append("appearance.hair.hair_texture")
            if boundary.hair_texture.lower() not in synthetic_spec.allowed_hair_textures:
                constraints.append(
                    f"hair_texture={boundary.hair_texture!r} is outside synthetic "
                    f"allowed {synthetic_spec.allowed_hair_textures}."
                )
            else:
                feasible_notes.append(
                    f"hair_texture={boundary.hair_texture!r} satisfies synthetic fixture."
                )

    if constraints:
        status = SUPPORTED_CONSTRAINT
    elif missing:
        status = UNKNOWN
    else:
        status = SUPPORTED_FEASIBLE

    phys = DimensionEvaluation(
        dimension="physical_feasibility",
        status=status,
        is_synthetic=True,
        rule_id=f"synthetic:{synthetic_spec.fixture_id}",
        consumed_personal_fields=tuple(consumed),
        consumed_knowledge_fields=("synthetic.hair_constraints",),
        missing_personal_fields=tuple(missing),
        reasons=tuple(constraints or feasible_notes or ("Insufficient personal hair inputs.",)),
    )
    trans = DimensionEvaluation(
        dimension="transformation_feasibility",
        status=transform_status,
        is_synthetic=True,
        rule_id=f"synthetic:{synthetic_spec.fixture_id}:transformation",
        consumed_personal_fields=("appearance.hair.hair_length_cm",)
        if transform_reasons
        else (),
        reasons=tuple(
            transform_reasons
            or ("No transformation constraint triggered for current hair state.",)
        ),
    )
    return phys, trans


def evaluate_hairstyle_feasibility_pilot(
    combined_input: CombinedDecisionInput,
    *,
    knowledge_source: KnowledgeSource,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
    synthetic_constraints: Mapping[str, SyntheticConstraintSpec] | None = None,
) -> AppearancePilotResult:
    """Run D1 hairstyle consumer + D2.1 pure-domain evaluation without altering ranking."""
    legacy_result = evaluate_hairstyle_from_combined_input(
        combined_input,
        knowledge_source=knowledge_source,
        saved_look_records=saved_look_records,
    )
    ctx = combined_input.context_result.context
    boundary = build_appearance_input_boundary(
        ctx,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
    )
    facial_boundary = _evaluate_g1_facial_boundary(
        boundary, combined_input.context_result.trace
    )
    face_canonical = analysis_rules._face_shape(legacy_result.legacy_context.appearance)

    looks = [legacy_result.recommendation.top, *legacy_result.recommendation.alternatives]
    evaluations: list[AppearanceCandidateEvaluation] = []
    fixtures_used: list[str] = []

    for look in looks:
        boost = (
            analysis_rules._BOOSTS.get(look.id, {}).get(face_canonical)
            if face_canonical
            else None
        )
        if face_canonical is None:
            aesthetic = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=UNKNOWN,
                rule_id="analysis_rules._BOOSTS",
                missing_personal_fields=("appearance.face.face_shape",),
                reasons=("Face shape is unknown; compatibility cannot be determined.",),
            )
        elif boost is not None:
            aesthetic = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=SUPPORTED_COMPATIBLE,
                rule_id=f"analysis_rules._BOOSTS[{look.id!r}][{face_canonical!r}]",
                consumed_personal_fields=("appearance.face.face_shape",),
                consumed_knowledge_fields=("catalog.bestFor",),
                reasons=(
                    f"Existing face-shape boost (+{boost:.2f}) supports compatibility "
                    f"for face_shape={face_canonical!r}.",
                ),
            )
        else:
            aesthetic = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=NOT_EVALUATED,
                rule_id="analysis_rules._BOOSTS",
                consumed_personal_fields=("appearance.face.face_shape",),
                reasons=(
                    f"No compatibility boost or incompatibility rule recorded for "
                    f"'{look.id}' with face_shape={face_canonical!r}.",
                ),
            )

        spec = (synthetic_constraints or {}).get(look.id)
        if spec is not None:
            if spec.domain != "hair":
                raise ValueError(f"Synthetic fixture {spec.fixture_id!r} must have domain='hair'")
            fixtures_used.append(spec.fixture_id)

        ffo_items = _find_matching_ffo_items(combined_input.knowledge_result.items, look.id)
        physical, transformation = _evaluate_hair_physical_and_transformation(
            look.id, boundary, ffo_items, spec
        )
        maintenance = _evaluate_maintenance(look.maintenance, boundary, spec)
        preference = _evaluate_preference_alignment(look.id, boundary)

        evaluations.append(
            _build_trace_and_eval(
                decision_task=combined_input.decision_task,
                candidate_id=look.id,
                domain="hair",
                boundary=boundary,
                candidate_info={
                    "id": look.id,
                    "name": look.name,
                    "bestFor": look.bestFor,
                    "maintenance": look.maintenance,
                },
                aesthetic=aesthetic,
                physical=physical,
                maintenance=maintenance,
                preference=preference,
                transformation=transformation,
                facial_boundary=facial_boundary,
                ffo_items=ffo_items,
                combined_input=combined_input,
                relevant_evidence_keys=(
                    "face_shape",
                    "hair_length_cm",
                    "hair_density",
                    "hair_texture",
                    *_G1_FIELDS,
                ),
            )
        )

    return AppearancePilotResult(
        decision_task=combined_input.decision_task,
        domain="hair",
        legacy_consumer_result=legacy_result,
        candidate_evaluations=tuple(evaluations),
        input_boundary=boundary,
        synthetic_fixtures_used=tuple(dict.fromkeys(fixtures_used)),
        limitations=legacy_result.limitations,
    )


# ---------------------------------------------------------------------------
# Bounded Beard & Grooming Feasibility Pilot (Task J)
# ---------------------------------------------------------------------------


def _evaluate_grooming_physical_and_transformation(
    candidate_code: str,
    journey: GroomingJourney,
    boundary: AppearanceResolvedInputBoundary,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    synthetic_spec: SyntheticConstraintSpec | None,
) -> tuple[DimensionEvaluation, DimensionEvaluation]:
    if journey == "grooming":
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=NOT_EVALUATED,
                is_synthetic=False,
                rule_id="journey:general_grooming",
                reasons=(
                    "General grooming journey does not apply beard-specific construction constraints.",
                ),
            ),
            DimensionEvaluation(
                dimension="transformation_feasibility",
                status=NOT_EVALUATED,
                is_synthetic=False,
                rule_id="journey:general_grooming",
                reasons=("General grooming journey has no beard transformation check.",),
            ),
        )

    if synthetic_spec is None:
        if ffo_items:
            ineligible = [
                item
                for item in ffo_items
                if not item.eligibility.eligible or not item.eligibility.customer_eligible
            ]
            if ineligible:
                return (
                    DimensionEvaluation(
                        dimension="physical_feasibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=False,
                        rule_id="ffo:eligibility_gate",
                        missing_candidate_fields=("eligible_grooming_construction_rule",),
                        reasons=(
                            f"FFO grooming profile for '{candidate_code}' is ineligible "
                            f"({ineligible[0].eligibility.reason}); K8 remains dormant.",
                        ),
                    ),
                    DimensionEvaluation(
                        dimension="transformation_feasibility",
                        status=INELIGIBLE_KNOWLEDGE,
                        is_synthetic=False,
                        rule_id="ffo:eligibility_gate",
                        reasons=("Grooming transformation knowledge is draft/ineligible.",),
                    ),
                )
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=UNSUPPORTED_KNOWLEDGE,
                is_synthetic=False,
                rule_id="catalog:no_executable_grooming_construction",
                missing_candidate_fields=("grooming_construction_requirements",),
                reasons=(
                    f"No eligible executable grooming construction rule exists for '{candidate_code}'.",
                ),
            ),
            DimensionEvaluation(
                dimension="transformation_feasibility",
                status=UNSUPPORTED_KNOWLEDGE,
                is_synthetic=False,
                rule_id="catalog:no_grooming_transformation_rule",
                reasons=("No eligible grooming transformation rule exists.",),
            ),
        )

    if boundary.beard_present is None:
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=UNKNOWN,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}:beard_presence",
                missing_personal_fields=("appearance.beard.beard_present",),
                reasons=("Current beard_present state is unknown.",),
            ),
            DimensionEvaluation(
                dimension="transformation_feasibility",
                status=UNKNOWN,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}:growth_unknown",
                missing_personal_fields=("appearance.beard.beard_present",),
                reasons=("Facial hair presence and growth capability are unknown.",),
            ),
        )

    if boundary.beard_present is False:
        return (
            DimensionEvaluation(
                dimension="physical_feasibility",
                status=CONDITIONAL_FEASIBILITY
                if synthetic_spec.requires_beard_growth_capable
                else UNKNOWN,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}:beard_absent",
                consumed_personal_fields=("appearance.beard.beard_present",),
                missing_personal_fields=("appearance.beard.growth_capability",),
                reasons=(
                    "Currently absent beard (beard_present=False, 7 beard details cleared) "
                    "does not establish inability to grow a beard.",
                ),
            ),
            DimensionEvaluation(
                dimension="transformation_feasibility",
                status=UNKNOWN,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}:regrowth_unknown",
                consumed_personal_fields=("appearance.beard.beard_present",),
                missing_personal_fields=("appearance.beard.growth_capability",),
                reasons=(
                    "Currently clean-shaven / beard_present=False leaves regrowth capacity "
                    "and duration unknown without evidence.",
                ),
            ),
        )

    # beard_present is True
    consumed: list[str] = ["appearance.beard.beard_present"]
    missing: list[str] = []
    constraints: list[str] = []
    feasible_notes: list[str] = []
    trans_status = NOT_EVALUATED
    trans_reasons: list[str] = []

    if synthetic_spec.required_beard_coverage:
        if boundary.beard_coverage_pattern is None:
            missing.append("appearance.beard.beard_coverage_pattern")
        else:
            consumed.append("appearance.beard.beard_coverage_pattern")
            if boundary.beard_coverage_pattern.lower() not in synthetic_spec.required_beard_coverage:
                constraints.append(
                    f"beard_coverage_pattern={boundary.beard_coverage_pattern!r} does not "
                    f"meet synthetic requirement {synthetic_spec.required_beard_coverage}."
                )
            else:
                feasible_notes.append(
                    f"beard_coverage_pattern={boundary.beard_coverage_pattern!r} meets synthetic requirement."
                )

    if synthetic_spec.min_beard_length_cm is not None:
        if boundary.beard_length_cm is None:
            missing.append("appearance.beard.beard_length_cm")
        else:
            consumed.append("appearance.beard.beard_length_cm")
            if boundary.beard_length_cm < synthetic_spec.min_beard_length_cm:
                constraints.append(
                    f"beard_length_cm={boundary.beard_length_cm} is below synthetic "
                    f"minimum {synthetic_spec.min_beard_length_cm} cm."
                )
                trans_status = UNKNOWN
                trans_reasons.append(
                    "Shorter current beard length does not predict growth duration."
                )
            else:
                feasible_notes.append(
                    f"beard_length_cm={boundary.beard_length_cm} meets synthetic minimum."
                )

    status = SUPPORTED_CONSTRAINT if constraints else (UNKNOWN if missing else SUPPORTED_FEASIBLE)
    return (
        DimensionEvaluation(
            dimension="physical_feasibility",
            status=status,
            is_synthetic=True,
            rule_id=f"synthetic:{synthetic_spec.fixture_id}",
            consumed_personal_fields=tuple(consumed),
            consumed_knowledge_fields=("synthetic.grooming_constraints",),
            missing_personal_fields=tuple(missing),
            reasons=tuple(constraints or feasible_notes or ("Beard details present.",)),
        ),
        DimensionEvaluation(
            dimension="transformation_feasibility",
            status=trans_status,
            is_synthetic=True,
            rule_id=f"synthetic:{synthetic_spec.fixture_id}:transformation",
            reasons=tuple(trans_reasons or ("No beard transformation blocker triggered.",)),
        ),
    )


def evaluate_grooming_feasibility_pilot(
    combined_input: CombinedDecisionInput,
    *,
    knowledge_source: KnowledgeSource,
    journey: GroomingJourney = "beard",
    requested_beard_style: str = "",
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
    synthetic_constraints: Mapping[str, SyntheticConstraintSpec] | None = None,
) -> AppearancePilotResult:
    """Run D1 grooming consumer + D2.1 pure-domain evaluation without altering ranking."""
    legacy_result = evaluate_grooming_from_combined_input(
        combined_input,
        knowledge_source=knowledge_source,
        journey=journey,
        requested_beard_style=requested_beard_style,
        saved_look_records=saved_look_records,
    )
    ctx = combined_input.context_result.context
    boundary = build_appearance_input_boundary(
        ctx,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
    )
    facial_boundary = _evaluate_g1_facial_boundary(
        boundary, combined_input.context_result.trace
    )
    face_canonical = grooming_rules._face_shape(legacy_result.legacy_context.appearance)

    looks = [legacy_result.recommendation.top, *legacy_result.recommendation.alternatives]
    evaluations: list[AppearanceCandidateEvaluation] = []
    fixtures_used: list[str] = []

    for look in looks:
        boost = (
            grooming_rules._GROOMING_BOOSTS.get(look.id, {}).get(face_canonical)
            if face_canonical
            else None
        )
        if face_canonical is None:
            aesthetic = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=UNKNOWN,
                rule_id="grooming_rules._GROOMING_BOOSTS",
                missing_personal_fields=("appearance.face.face_shape",),
                reasons=("Face shape is unknown; compatibility cannot be determined.",),
            )
        elif boost is not None:
            aesthetic = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=SUPPORTED_COMPATIBLE,
                rule_id=f"grooming_rules._GROOMING_BOOSTS[{look.id!r}][{face_canonical!r}]",
                consumed_personal_fields=("appearance.face.face_shape",),
                consumed_knowledge_fields=("catalog.bestFor",),
                reasons=(
                    f"Existing face-shape boost (+{boost:.2f}) supports compatibility "
                    f"for face_shape={face_canonical!r}.",
                ),
            )
        else:
            aesthetic = DimensionEvaluation(
                dimension="aesthetic_compatibility",
                status=NOT_EVALUATED,
                rule_id="grooming_rules._GROOMING_BOOSTS",
                consumed_personal_fields=("appearance.face.face_shape",),
                reasons=(
                    f"No compatibility boost or incompatibility rule recorded for "
                    f"'{look.id}' with face_shape={face_canonical!r}.",
                ),
            )

        spec = (synthetic_constraints or {}).get(look.id)
        if spec is not None:
            if spec.domain != "grooming":
                raise ValueError(
                    f"Synthetic fixture {spec.fixture_id!r} must have domain='grooming'"
                )
            fixtures_used.append(spec.fixture_id)

        ffo_items = _find_matching_ffo_items(combined_input.knowledge_result.items, look.id)
        physical, transformation = _evaluate_grooming_physical_and_transformation(
            look.id, journey, boundary, ffo_items, spec
        )
        maintenance = _evaluate_maintenance(look.maintenance, boundary, spec)
        preference = _evaluate_preference_alignment(look.id, boundary)

        evaluations.append(
            _build_trace_and_eval(
                decision_task=combined_input.decision_task,
                candidate_id=look.id,
                domain="grooming",
                boundary=boundary,
                candidate_info={
                    "id": look.id,
                    "name": look.name,
                    "bestFor": look.bestFor,
                    "maintenance": look.maintenance,
                    "journey": journey,
                },
                aesthetic=aesthetic,
                physical=physical,
                maintenance=maintenance,
                preference=preference,
                transformation=transformation,
                facial_boundary=facial_boundary,
                ffo_items=ffo_items,
                combined_input=combined_input,
                relevant_evidence_keys=(
                    "face_shape",
                    "beard_present",
                    "beard_coverage_pattern",
                    "beard_length_cm",
                    *_G1_FIELDS,
                ),
            )
        )

    return AppearancePilotResult(
        decision_task=combined_input.decision_task,
        domain="grooming",
        legacy_consumer_result=legacy_result,
        candidate_evaluations=tuple(evaluations),
        input_boundary=boundary,
        synthetic_fixtures_used=tuple(dict.fromkeys(fixtures_used)),
        limitations=legacy_result.limitations,
    )
