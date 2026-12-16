"""Pure-Domain Face Intelligence & Supported Facial Relationship Evaluation (D2.2).

Boundary:
- Pure Python only (no FastAPI, no SQLAlchemy, no HTTP, no infrastructure imports).
- Reuses `AppearanceResolvedInputBoundary` (D2.1), `DimensionEvaluation` (D2.1),
  `DecisionContext` / `ResolutionTrace` (D1.1/D1.2), and `CombinedDecisionInput` (D1.3).
- Preserves legacy `analysis_rules._BOOSTS` and `grooming_rules._GROOMING_BOOSTS`
  unchanged as a separate legacy operational face-shape compatibility mechanism.
- Enforces APP-01..04, DEC-032, DEC-033, and DEC-034 fail-closed boundaries.
- Never invents facial harmony rules, never fabricates numerical measurements or
  beauty/attractiveness scores, and never treats synthetic fixtures as real advice.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from app.domain.facial_profile import normalize_facial_shape
from app.domain.services.appearance_evaluation import (
    CONDITIONAL_FEASIBILITY,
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
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    VALID_DIMENSION_STATUSES,
    AppearanceResolvedInputBoundary,
    DimensionEvaluation,
    build_appearance_input_boundary,
)
from app.domain.services.context_builder import ResolutionTrace
from app.domain.services.decision_context import AttributeEvidenceSnapshot, _freeze_value
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeResolutionTraceEntry,
    ResolvedKnowledgeItem,
)

FACIAL_ATTRIBUTE_FIELDS: tuple[str, ...] = (
    "face_shape",
    "forehead_height_category",
    "jawline_shape",
    "chin_shape",
    "cheekbone_prominence",
    "hairline_boundary_shape",
)

SUPPORTED_RELATIONSHIP_CATEGORIES: tuple[str, ...] = (
    "face_hairstyle_construction",
    "face_beard_construction",
    "facial_contour_visual_balance",
    "facial_proportion_relationship",
)

APP_POLICY_SCOPE: Mapping[str, str] = {
    "APP-01": "True forehead and hairline extraction unsupported; G1 descriptors are manual only.",
    "APP-02": "Anatomical cheekbone width extraction unsupported; G1 prominence is manual only.",
    "APP-03": "Experimental MediaPipe facial_profile proxies pending EXT-07 quality validation.",
    "APP-04": "Detailed facial geometry scoring/ranking deferred pending calibration & approval.",
}

_EXPERIMENTAL_PROPORTION_KEYS: tuple[str, ...] = (
    "face_proportions",
    "face_width_length",
    "jawline_chin",
    "cheekbones",
    "facial_symmetry",
)


# ---------------------------------------------------------------------------
# Shared Facial Input Boundary & Proportion Representation (Tasks C, D)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FacialFieldState:
    """Resolved personal facial attribute state with provenance & uncertainty."""

    field_name: str
    value: Any
    normalized_value: str | None
    source: str
    confirmed_by_user: bool
    explicit_correction: bool
    confidence: float | None
    observation_timestamp: str | None
    is_stale: bool
    has_conflict: bool
    limitations: tuple[str, ...]
    is_missing: bool
    status: str


@dataclass(frozen=True)
class FacialProportionSummary:
    """Distinguishes measurements, categorical descriptors, experimental ratios, and gaps."""

    explicitly_supplied_measurements: tuple[str, ...] = ()
    observed_categorical_descriptors: Mapping[str, str] = field(default_factory=dict)
    derived_supported_ratios: Mapping[str, Any] = field(default_factory=dict)
    unsupported_or_missing_proportions: tuple[str, ...] = ()
    experimental_only: bool = True
    calibrated: bool = False
    limitations: tuple[str, ...] = (
        "No calibrated anatomical facial measurements exist in User Model.",
        "facial_profile_subjects ratios are experimental uncalibrated image-space proxies (APP-03).",
        "Categorical G1 descriptors are not geometric measurements (APP-01/APP-02).",
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "observed_categorical_descriptors",
            _freeze_value(self.observed_categorical_descriptors),
        )
        object.__setattr__(
            self,
            "derived_supported_ratios",
            _freeze_value(self.derived_supported_ratios),
        )


@dataclass(frozen=True)
class FacialEvaluationInputBoundary:
    """Read-only facial projection reusing AppearanceResolvedInputBoundary."""

    fields: Mapping[str, FacialFieldState]
    facial_profile_subjects: Mapping[str, Any] | None
    proportion_summary: FacialProportionSummary
    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot]
    explicit_corrections: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "fields", _freeze_value(self.fields))
        if self.facial_profile_subjects is not None:
            object.__setattr__(
                self,
                "facial_profile_subjects",
                _freeze_value(self.facial_profile_subjects),
            )
        object.__setattr__(
            self, "attribute_evidence", _freeze_value(self.attribute_evidence)
        )
        object.__setattr__(
            self, "explicit_corrections", _freeze_value(self.explicit_corrections)
        )


def _lookup_evidence(
    boundary: AppearanceResolvedInputBoundary, key: str
) -> AttributeEvidenceSnapshot | None:
    return (
        boundary.attribute_evidence.get(key)
        or boundary.attribute_evidence.get(f"face.{key}")
        or boundary.attribute_evidence.get(f"appearance.face.{key}")
    )


def _lookup_trace_field(
    resolution_trace: ResolutionTrace | None, key: str
) -> Any:
    if resolution_trace is None:
        return None
    return (
        resolution_trace.fields.get(key)
        or resolution_trace.fields.get(f"face.{key}")
        or resolution_trace.fields.get(f"appearance.face.{key}")
    )


def build_facial_evaluation_input(
    boundary: AppearanceResolvedInputBoundary,
    resolution_trace: ResolutionTrace | None = None,
) -> FacialEvaluationInputBoundary:
    """Project `AppearanceResolvedInputBoundary` into a typed facial boundary."""
    field_states: dict[str, FacialFieldState] = {}
    categorical_descriptors: dict[str, str] = {}

    for key in FACIAL_ATTRIBUTE_FIELDS:
        val = getattr(boundary, key)
        norm = normalize_facial_shape(val) if key == "face_shape" and val is not None else (
            str(val) if val is not None else None
        )
        ev = _lookup_evidence(boundary, key)
        tr = _lookup_trace_field(resolution_trace, key)

        has_conflict = bool(
            (ev is not None and ev.has_conflict)
            or (tr is not None and getattr(tr, "has_conflict", False))
        )
        is_stale = bool(
            (ev is not None and (ev.is_stale or ev.status == "outdated"))
            or (tr is not None and getattr(tr, "is_stale", False))
        )
        explicit_correction = (
            key in boundary.explicit_corrections
            or f"face.{key}" in boundary.explicit_corrections
            or f"appearance.face.{key}" in boundary.explicit_corrections
        )
        confirmed = bool(
            (ev is not None and ev.confirmed_by_user)
            or (tr is not None and getattr(tr, "confirmed_by_user", False))
        )
        source = (ev.source or "unknown") if ev is not None else (
            getattr(tr, "selected_source", "unknown") if tr is not None else "unknown"
        )
        confidence = ev.confidence if ev is not None else None
        obs_ts = (
            str(ev.observed_at) if ev is not None and ev.observed_at is not None else None
        )
        limitations = ev.limitations if ev is not None else ()
        status = ev.status if ev is not None else ("unknown" if val is None else "estimated")
        is_missing = val is None

        if val is not None and norm is not None:
            categorical_descriptors[key] = norm

        field_states[key] = FacialFieldState(
            field_name=key,
            value=val,
            normalized_value=norm,
            source=source,
            confirmed_by_user=confirmed,
            explicit_correction=explicit_correction,
            confidence=confidence,
            observation_timestamp=obs_ts,
            is_stale=is_stale,
            has_conflict=has_conflict,
            limitations=limitations,
            is_missing=is_missing,
            status=status,
        )

    derived_ratios: dict[str, Any] = {}
    missing_proportions: list[str] = []
    subjects = boundary.facial_profile_subjects or {}
    for subj_key in _EXPERIMENTAL_PROPORTION_KEYS:
        subj_val = subjects.get(subj_key)
        if subj_val is not None:
            derived_ratios[subj_key] = subj_val
        else:
            missing_proportions.append(subj_key)

    proportion_summary = FacialProportionSummary(
        explicitly_supplied_measurements=(),
        observed_categorical_descriptors=categorical_descriptors,
        derived_supported_ratios=derived_ratios,
        unsupported_or_missing_proportions=tuple(missing_proportions),
    )

    return FacialEvaluationInputBoundary(
        fields=field_states,
        facial_profile_subjects=boundary.facial_profile_subjects,
        proportion_summary=proportion_summary,
        attribute_evidence=boundary.attribute_evidence,
        explicit_corrections=boundary.explicit_corrections,
    )


# ---------------------------------------------------------------------------
# Isolated Synthetic Facial Relationship Fixture (Task K — test-only)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SyntheticFacialRelationshipSpec:
    """Explicitly isolated synthetic fixture for facial relationship mechanism tests.

    Never represents real professional fashion advice, authoritative FFO rules,
    or validated anatomical compatibility.
    """

    fixture_id: str
    relationship_category: str
    candidate_id: str
    required_facial_attribute: str
    compatible_values: tuple[str, ...] = ()
    incompatible_values: tuple[str, ...] = ()
    requires_app_policy: str | None = None
    description: str = ""
    is_synthetic_fixture: Literal[True] = True

    def __post_init__(self) -> None:
        if self.relationship_category not in SUPPORTED_RELATIONSHIP_CATEGORIES:
            raise ValueError(
                f"Unsupported relationship_category: {self.relationship_category!r}"
            )
        if self.required_facial_attribute not in FACIAL_ATTRIBUTE_FIELDS:
            raise ValueError(
                f"Unsupported required_facial_attribute: {self.required_facial_attribute!r}"
            )


# ---------------------------------------------------------------------------
# Shared Facial Relationship Evaluation Contract & Trace (Tasks F, M)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FacialRelationshipQuery:
    """Declarative specification of a facial relationship evaluation request."""

    relationship_category: str
    candidate_id: str
    target_facial_attribute: str
    rule_id: str | None = None
    requires_app_policies: tuple[str, ...] = ("APP-01..04",)


@dataclass(frozen=True)
class FacialEvaluationTrace:
    """Minimal structured trace distinguishing supplied vs consumed facial & knowledge fields."""

    decision_task: str
    candidate_id: str
    relationship_category: str
    facial_field_refs: tuple[str, ...]
    resolved_values_used: Mapping[str, Any]
    relevant_evidence: Mapping[str, Any]
    selected_sources: Mapping[str, str]
    conflict_and_freshness: Mapping[str, Any]
    knowledge_doc_refs: tuple[str, ...]
    rule_id: str | None
    relationship_refs: tuple[str, ...]
    eligibility_result: tuple[Mapping[str, Any], ...]
    evaluation_dimension: str
    evaluated_outcome: str
    missing_information: Mapping[str, tuple[str, ...]]
    policy_restriction: tuple[str, ...]
    classification: Literal["real", "isolated_test_only", "synthetic"]
    is_synthetic_evaluation: bool
    consumed_personal_fields: tuple[str, ...]
    consumed_knowledge_fields: tuple[str, ...]
    score_influence: Literal[False]
    ranking_influence: Literal[False]
    explanation_influence: Literal[False]
    original_resolution_trace: ResolutionTrace
    knowledge_resolution_trace: tuple[KnowledgeResolutionTraceEntry, ...]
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
            self, "resolved_values_used", _freeze_value(self.resolved_values_used)
        )
        object.__setattr__(
            self, "relevant_evidence", _freeze_value(self.relevant_evidence)
        )
        object.__setattr__(
            self, "selected_sources", _freeze_value(self.selected_sources)
        )
        object.__setattr__(
            self, "conflict_and_freshness", _freeze_value(self.conflict_and_freshness)
        )
        object.__setattr__(
            self, "missing_information", _freeze_value(self.missing_information)
        )
        object.__setattr__(
            self, "decision_influence", _freeze_value(self.decision_influence)
        )


@dataclass(frozen=True)
class FacialRelationshipEvaluation:
    """Pure-domain outcome for one facial relationship evaluation."""

    relationship_category: str
    candidate_id: str
    target_facial_attribute: str
    facial_information_state: Literal["available", "missing", "conflicting"]
    relationship_knowledge_state: Literal[
        "available_eligible", "missing", "ineligible", "unsupported"
    ]
    policy_state: Literal["authorized", "blocked"]
    dimension_evaluation: DimensionEvaluation
    overall_outcome: str
    is_synthetic_evaluation: bool
    synthetic_classification: Literal[
        "real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"
    ]
    evaluation_limitations: tuple[str, ...]
    unresolved_policy_dependencies: tuple[str, ...]
    trace: FacialEvaluationTrace
    knowledge_origin: str = "none"
    evaluation_mode: str = "blocked_or_unavailable"
    authorization_scope: str = "none"
    test_only: bool = False
    usage_eligible: bool = False
    customer_eligible: bool = False

    def __post_init__(self) -> None:
        if self.overall_outcome not in VALID_DIMENSION_STATUSES:
            raise ValueError(f"Unsupported outcome: {self.overall_outcome!r}")


@dataclass(frozen=True)
class FacialEvaluationPilotResult:
    """Bounded D2.2 internal facial evaluation result."""

    decision_task: str
    facial_input: FacialEvaluationInputBoundary
    legacy_face_shape_compatibility_preserved: bool
    evaluations: tuple[FacialRelationshipEvaluation, ...]
    limitations: tuple[str, ...]
    policy_blockers: tuple[str, ...]
    is_synthetic_evaluation: bool


# ---------------------------------------------------------------------------
# Pure-Domain Facial Relationship Evaluator (Tasks E, F, G, H, J, K, L, M)
# ---------------------------------------------------------------------------


def _find_matching_rules(
    knowledge_items: tuple[ResolvedKnowledgeItem, ...],
    rule_id: str | None,
) -> tuple[ResolvedKnowledgeItem, ...]:
    if not rule_id:
        return ()
    return tuple(
        item
        for item in knowledge_items
        if item.doc_id == rule_id or item.requested_concept == rule_id
    )


def _evaluate_single_relationship(
    *,
    decision_task: str,
    query: FacialRelationshipQuery,
    facial_input: FacialEvaluationInputBoundary,
    combined_input: CombinedDecisionInput,
    synthetic_spec: SyntheticFacialRelationshipSpec | None = None,
    allow_authorized_k6_test_eval: bool = False,
) -> FacialRelationshipEvaluation:
    attr = query.target_facial_attribute
    field_state = facial_input.fields.get(attr)
    if field_state is None:
        raise ValueError(f"Unsupported facial attribute: {attr!r}")

    personal_field_ref = f"appearance.face.{attr}"

    # 1. Determine personal facial information state (never overwrite confirmed or discard unrelated)
    if field_state.has_conflict:
        facial_info_state: Literal["available", "missing", "conflicting"] = "conflicting"
    elif field_state.is_missing:
        facial_info_state = "missing"
    else:
        facial_info_state = "available"

    # 2. Check synthetic fixture mode (strictly isolated, never customer-eligible)
    if synthetic_spec is not None:
        if (
            synthetic_spec.candidate_id != query.candidate_id
            or synthetic_spec.required_facial_attribute != attr
            or synthetic_spec.relationship_category != query.relationship_category
        ):
            raise ValueError("SyntheticFacialRelationshipSpec does not match query.")

        if synthetic_spec.requires_app_policy:
            dim = DimensionEvaluation(
                dimension="facial_relationship",
                status=POLICY_BLOCKED,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}",
                policy_blockers=(synthetic_spec.requires_app_policy,),
                reasons=(
                    f"Synthetic fixture blocked by {synthetic_spec.requires_app_policy}.",
                ),
            )
            policy_state: Literal["authorized", "blocked"] = "blocked"
            rel_knowledge_state: Literal[
                "available_eligible", "missing", "ineligible", "unsupported"
            ] = "available_eligible"
            missing_map = {
                GAP_MISSING_PERSONAL_INFO: (),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (),
                GAP_INELIGIBLE_EVIDENCE: (),
                GAP_UNRESOLVED_POLICY: (synthetic_spec.requires_app_policy,),
            }
        elif facial_info_state == "conflicting":
            dim = DimensionEvaluation(
                dimension="facial_relationship",
                status=CONFLICTING_INFORMATION,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}",
                consumed_personal_fields=(personal_field_ref,),
                consumed_knowledge_fields=(f"synthetic:{synthetic_spec.fixture_id}",),
                reasons=(
                    f"Synthetic fixture: conflicting observations preserved for {attr}.",
                ),
            )
            policy_state = "authorized"
            rel_knowledge_state = "available_eligible"
            missing_map = {
                GAP_MISSING_PERSONAL_INFO: (),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (),
                GAP_INELIGIBLE_EVIDENCE: (),
                GAP_UNRESOLVED_POLICY: (),
            }
        elif facial_info_state == "missing":
            dim = DimensionEvaluation(
                dimension="facial_relationship",
                status=UNKNOWN,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}",
                missing_personal_fields=(personal_field_ref,),
                reasons=(
                    f"Synthetic fixture: '{attr}' is missing/unknown; "
                    "missing observation is never treated as incompatibility.",
                ),
            )
            policy_state = "authorized"
            rel_knowledge_state = "available_eligible"
            missing_map = {
                GAP_MISSING_PERSONAL_INFO: (personal_field_ref,),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (),
                GAP_INELIGIBLE_EVIDENCE: (),
                GAP_UNRESOLVED_POLICY: (),
            }
        else:
            norm_val = field_state.normalized_value
            if norm_val in synthetic_spec.incompatible_values:
                status = SUPPORTED_INCOMPATIBLE
                reason = (
                    f"Synthetic fixture ({synthetic_spec.fixture_id}): "
                    f"{attr}={norm_val!r} is outside fixture compatibility."
                )
            elif (
                not synthetic_spec.compatible_values
                or norm_val in synthetic_spec.compatible_values
            ):
                status = SUPPORTED_COMPATIBLE
                reason = (
                    f"Synthetic fixture ({synthetic_spec.fixture_id}): "
                    f"{attr}={norm_val!r} matches synthetic fixture."
                )
            else:
                status = NOT_EVALUATED
                reason = (
                    f"Synthetic fixture ({synthetic_spec.fixture_id}): "
                    f"{attr}={norm_val!r} not covered by fixture."
                )
            dim = DimensionEvaluation(
                dimension="facial_relationship",
                status=status,
                is_synthetic=True,
                rule_id=f"synthetic:{synthetic_spec.fixture_id}",
                consumed_personal_fields=(personal_field_ref,),
                consumed_knowledge_fields=(
                    f"synthetic:{synthetic_spec.fixture_id}.{attr}",
                ),
                reasons=(reason,),
            )
            policy_state = "authorized"
            rel_knowledge_state = "available_eligible"
            missing_map = {
                GAP_MISSING_PERSONAL_INFO: (),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (),
                GAP_INELIGIBLE_EVIDENCE: (),
                GAP_UNRESOLVED_POLICY: (),
            }

        return _assemble_eval_and_trace(
            decision_task=decision_task,
            query=query,
            field_state=field_state,
            facial_info_state=facial_info_state,
            rel_knowledge_state=rel_knowledge_state,
            policy_state=policy_state,
            dim=dim,
            matched_items=(),
            missing_map=missing_map,
            combined_input=combined_input,
            is_synthetic=True,
            rule_id=f"synthetic:{synthetic_spec.fixture_id}",
        )

    # 3. Real-mode K6 & Policy Evaluation (fail-closed)
    matched_items = _find_matching_rules(
        combined_input.knowledge_result.items, query.rule_id
    )
    eligibilities = tuple(item.eligibility for item in matched_items)
    ineligible_notes = tuple(
        f"{item.doc_id or item.requested_concept}:{item.eligibility.reason}"
        for item in matched_items
        if not item.eligibility.eligible or not item.eligibility.customer_eligible
    )

    if not matched_items:
        rel_knowledge_state = "missing"
    elif all(e.eligible and e.rankable for e in eligibilities):
        rel_knowledge_state = "available_eligible"
    else:
        rel_knowledge_state = "ineligible"

    # Conflict in personal observation is always preserved honestly
    if facial_info_state == "conflicting":
        dim = DimensionEvaluation(
            dimension="facial_relationship",
            status=CONFLICTING_INFORMATION,
            is_synthetic=False,
            rule_id=query.rule_id or f"policy:{','.join(query.requires_app_policies)}",
            consumed_personal_fields=(),
            consumed_knowledge_fields=(),
            policy_blockers=query.requires_app_policies,
            reasons=(
                f"Conflicting observations preserved for {attr}; "
                "not discarded or overwritten.",
            ),
        )
        return _assemble_eval_and_trace(
            decision_task=decision_task,
            query=query,
            field_state=field_state,
            facial_info_state=facial_info_state,
            rel_knowledge_state=rel_knowledge_state,
            policy_state="blocked" if query.requires_app_policies else "authorized",
            dim=dim,
            matched_items=matched_items,
            missing_map={
                GAP_MISSING_PERSONAL_INFO: (),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (
                    ("KE5_face_entities",) if not matched_items else ()
                ),
                GAP_INELIGIBLE_EVIDENCE: ineligible_notes,
                GAP_UNRESOLVED_POLICY: query.requires_app_policies,
            },
            combined_input=combined_input,
            is_synthetic=False,
            rule_id=query.rule_id,
        )

    # Policy check (APP-01..04)
    if query.requires_app_policies:
        dim = DimensionEvaluation(
            dimension="facial_relationship",
            status=POLICY_BLOCKED,
            is_synthetic=False,
            rule_id=query.rule_id or f"policy:{','.join(query.requires_app_policies)}",
            consumed_personal_fields=(),
            consumed_knowledge_fields=(),
            missing_personal_fields=(
                (personal_field_ref,) if facial_info_state == "missing" else ()
            ),
            missing_candidate_fields=(
                ("KE5_face_entities",) if not matched_items else ()
            ),
            policy_blockers=query.requires_app_policies,
            reasons=(
                f"Real facial relationship evaluation for '{attr}' is blocked on "
                f"{', '.join(query.requires_app_policies)} and K6/KE5 readiness.",
            ),
        )
        return _assemble_eval_and_trace(
            decision_task=decision_task,
            query=query,
            field_state=field_state,
            facial_info_state=facial_info_state,
            rel_knowledge_state=rel_knowledge_state,
            policy_state="blocked",
            dim=dim,
            matched_items=matched_items,
            missing_map={
                GAP_MISSING_PERSONAL_INFO: (
                    (personal_field_ref,) if facial_info_state == "missing" else ()
                ),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (
                    ("KE5_face_entities",) if not matched_items else ()
                ),
                GAP_INELIGIBLE_EVIDENCE: ineligible_notes,
                GAP_UNRESOLVED_POLICY: query.requires_app_policies,
            },
            combined_input=combined_input,
            is_synthetic=False,
            rule_id=query.rule_id,
        )

    # Knowledge availability & eligibility check (DEC-032 / DEC-033 / DEC-034)
    if not matched_items:
        dim = DimensionEvaluation(
            dimension="facial_relationship",
            status=UNSUPPORTED_KNOWLEDGE,
            is_synthetic=False,
            rule_id=query.rule_id,
            missing_personal_fields=(
                (personal_field_ref,) if facial_info_state == "missing" else ()
            ),
            missing_candidate_fields=("KE5_face_entities",),
            reasons=(
                f"No applicable facial relationship rule found for '{query.candidate_id}'.",
            ),
        )
        return _assemble_eval_and_trace(
            decision_task=decision_task,
            query=query,
            field_state=field_state,
            facial_info_state=facial_info_state,
            rel_knowledge_state="missing",
            policy_state="authorized",
            dim=dim,
            matched_items=matched_items,
            missing_map={
                GAP_MISSING_PERSONAL_INFO: (
                    (personal_field_ref,) if facial_info_state == "missing" else ()
                ),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: ("KE5_face_entities",),
                GAP_INELIGIBLE_EVIDENCE: (),
                GAP_UNRESOLVED_POLICY: (),
            },
            combined_input=combined_input,
            is_synthetic=False,
            rule_id=query.rule_id,
        )

    if rel_knowledge_state == "ineligible":
        dim = DimensionEvaluation(
            dimension="facial_relationship",
            status=INELIGIBLE_KNOWLEDGE,
            is_synthetic=False,
            rule_id=query.rule_id,
            missing_personal_fields=(
                (personal_field_ref,) if facial_info_state == "missing" else ()
            ),
            evidence_notes=ineligible_notes,
            reasons=(
                f"Resolved K6 rule '{query.rule_id}' is ineligible for decision evaluation "
                "(draft, unreviewed, or missing verified receipt).",
            ),
        )
        return _assemble_eval_and_trace(
            decision_task=decision_task,
            query=query,
            field_state=field_state,
            facial_info_state=facial_info_state,
            rel_knowledge_state="ineligible",
            policy_state="authorized",
            dim=dim,
            matched_items=matched_items,
            missing_map={
                GAP_MISSING_PERSONAL_INFO: (
                    (personal_field_ref,) if facial_info_state == "missing" else ()
                ),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (),
                GAP_INELIGIBLE_EVIDENCE: ineligible_notes,
                GAP_UNRESOLVED_POLICY: (),
            },
            combined_input=combined_input,
            is_synthetic=False,
            rule_id=query.rule_id,
        )

    # Personal information missing -> unknown (never incompatible)
    if facial_info_state == "missing":
        dim = DimensionEvaluation(
            dimension="facial_relationship",
            status=UNKNOWN,
            is_synthetic=False,
            rule_id=query.rule_id,
            missing_personal_fields=(personal_field_ref,),
            reasons=(
                f"Personal facial attribute '{attr}' is missing/unknown.",
            ),
        )
        return _assemble_eval_and_trace(
            decision_task=decision_task,
            query=query,
            field_state=field_state,
            facial_info_state="missing",
            rel_knowledge_state="available_eligible",
            policy_state="authorized",
            dim=dim,
            matched_items=matched_items,
            missing_map={
                GAP_MISSING_PERSONAL_INFO: (personal_field_ref,),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (),
                GAP_INELIGIBLE_EVIDENCE: (),
                GAP_UNRESOLVED_POLICY: (),
            },
            combined_input=combined_input,
            is_synthetic=False,
            rule_id=query.rule_id,
        )

    # Authorized K6 qualitative rule evaluation (isolated test-only verified receipt)
    if not allow_authorized_k6_test_eval:
        dim = DimensionEvaluation(
            dimension="facial_relationship",
            status=INELIGIBLE_KNOWLEDGE,
            is_synthetic=False,
            rule_id=query.rule_id,
            reasons=("K6 qualitative evaluation not authorized in this context.",),
        )
        return _assemble_eval_and_trace(
            decision_task=decision_task,
            query=query,
            field_state=field_state,
            facial_info_state=facial_info_state,
            rel_knowledge_state="ineligible",
            policy_state="authorized",
            dim=dim,
            matched_items=matched_items,
            missing_map={
                GAP_MISSING_PERSONAL_INFO: (),
                GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
                GAP_MISSING_APPLICABLE_PRINCIPLE: (),
                GAP_INELIGIBLE_EVIDENCE: ("authorization_not_granted",),
                GAP_UNRESOLVED_POLICY: (),
            },
            combined_input=combined_input,
            is_synthetic=False,
            rule_id=query.rule_id,
        )

    doc_refs = tuple(item.doc_id or item.requested_concept for item in matched_items)
    dim = DimensionEvaluation(
        dimension="facial_relationship",
        status=CONDITIONAL_FEASIBILITY,
        is_synthetic=False,
        rule_id=query.rule_id,
        consumed_personal_fields=(personal_field_ref,),
        consumed_knowledge_fields=tuple(f"ffo:{ref}.payload.effect" for ref in doc_refs),
        reasons=(
            f"Authorized qualitative K6 observation for '{attr}' using {doc_refs} "
            "(qualitative conditional effect only; no numerical facial score).",
        ),
    )
    return _assemble_eval_and_trace(
        decision_task=decision_task,
        query=query,
        field_state=field_state,
        facial_info_state="available",
        rel_knowledge_state="available_eligible",
        policy_state="authorized",
        dim=dim,
        matched_items=matched_items,
        missing_map={
            GAP_MISSING_PERSONAL_INFO: (),
            GAP_MISSING_CANDIDATE_CONSTRUCTION: (),
            GAP_MISSING_APPLICABLE_PRINCIPLE: (),
            GAP_INELIGIBLE_EVIDENCE: (),
            GAP_UNRESOLVED_POLICY: (),
        },
        combined_input=combined_input,
        is_synthetic=False,
        rule_id=query.rule_id,
    )


def _assemble_eval_and_trace(
    *,
    decision_task: str,
    query: FacialRelationshipQuery,
    field_state: FacialFieldState,
    facial_info_state: Literal["available", "missing", "conflicting"],
    rel_knowledge_state: Literal[
        "available_eligible", "missing", "ineligible", "unsupported"
    ],
    policy_state: Literal["authorized", "blocked"],
    dim: DimensionEvaluation,
    matched_items: tuple[ResolvedKnowledgeItem, ...],
    missing_map: Mapping[str, tuple[str, ...]],
    combined_input: CombinedDecisionInput,
    is_synthetic: bool,
    rule_id: str | None,
) -> FacialRelationshipEvaluation:
    attr = query.target_facial_attribute
    resolved_used = (
        {attr: field_state.normalized_value}
        if f"appearance.face.{attr}" in dim.consumed_personal_fields
        else {}
    )
    is_test_only = bool(
        not is_synthetic
        and (
            combined_input.knowledge_result.test_only_authorization
            or any(
                "test_only_isolated_trust" in item.eligibility.restrictions
                for item in matched_items
            )
        )
    )
    if is_synthetic:
        knowledge_origin = "synthetic_fixture"
        evaluation_mode = "synthetic"
        authorization_scope = "synthetic_only"
        usage_eligible = False
        customer_eligible = False
        classification: Literal["real", "isolated_test_only", "synthetic"] = "synthetic"
        synthetic_classification: Literal[
            "real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"
        ] = "isolated_synthetic_fixture"
    elif is_test_only:
        knowledge_origin = "ffo_rule" if matched_items else "none"
        evaluation_mode = "isolated_test_only"
        authorization_scope = "isolated_test_only_receipt"
        usage_eligible = bool(
            matched_items
            and all(item.eligibility.eligible for item in matched_items)
            and policy_state == "authorized"
        )
        customer_eligible = False
        classification = "isolated_test_only"
        synthetic_classification = "isolated_test_only_receipt"
    else:
        knowledge_origin = "ffo_rule" if matched_items else "none"
        usage_eligible = bool(
            matched_items
            and all(item.eligibility.eligible for item in matched_items)
            and policy_state == "authorized"
        )
        customer_eligible = bool(
            matched_items
            and all(item.eligibility.customer_eligible for item in matched_items)
            and policy_state == "authorized"
        )
        evaluation_mode = (
            "authoritative" if (usage_eligible and customer_eligible) else "blocked_or_unavailable"
        )
        authorization_scope = (
            "authoritative_non_test"
            if any(
                item.eligibility.receipt_verified
                and "test_only_isolated_trust" not in item.eligibility.restrictions
                for item in matched_items
            )
            else "none"
        )
        classification = "real"
        synthetic_classification = "real_evaluation"

    decision_influence = {"score": False, "ranking": False, "explanation": False}

    trace = FacialEvaluationTrace(
        decision_task=decision_task,
        candidate_id=query.candidate_id,
        relationship_category=query.relationship_category,
        facial_field_refs=(f"appearance.face.{attr}",),
        resolved_values_used=resolved_used,
        relevant_evidence={
            attr: {
                "status": field_state.status,
                "source": field_state.source,
                "confirmed_by_user": field_state.confirmed_by_user,
                "explicit_correction": field_state.explicit_correction,
                "confidence": field_state.confidence,
                "observation_timestamp": field_state.observation_timestamp,
            }
        },
        selected_sources={attr: field_state.source},
        conflict_and_freshness={
            attr: {
                "has_conflict": field_state.has_conflict,
                "is_stale": field_state.is_stale,
                "limitations": field_state.limitations,
            }
        },
        knowledge_doc_refs=tuple(
            item.doc_id or item.requested_concept for item in matched_items
        ),
        rule_id=rule_id,
        relationship_refs=(query.relationship_category,),
        eligibility_result=tuple(
            {
                "eligible": item.eligibility.eligible,
                "customer_eligible": item.eligibility.customer_eligible,
                "rankable": item.eligibility.rankable,
                "reason": item.eligibility.reason,
                "restrictions": item.eligibility.restrictions,
            }
            for item in matched_items
        ),
        evaluation_dimension=dim.dimension,
        evaluated_outcome=dim.status,
        missing_information=missing_map,
        policy_restriction=dim.policy_blockers,
        classification=classification,
        is_synthetic_evaluation=is_synthetic,
        consumed_personal_fields=dim.consumed_personal_fields,
        consumed_knowledge_fields=dim.consumed_knowledge_fields,
        score_influence=False,
        ranking_influence=False,
        explanation_influence=False,
        original_resolution_trace=combined_input.context_result.trace,
        knowledge_resolution_trace=combined_input.knowledge_result.trace,
        knowledge_origin=knowledge_origin,
        evaluation_mode=evaluation_mode,
        authorization_scope=authorization_scope,
        test_only=is_test_only,
        usage_eligible=usage_eligible,
        customer_eligible=customer_eligible,
        decision_influence=decision_influence,
    )
    return FacialRelationshipEvaluation(
        relationship_category=query.relationship_category,
        candidate_id=query.candidate_id,
        target_facial_attribute=attr,
        facial_information_state=facial_info_state,
        relationship_knowledge_state=rel_knowledge_state,
        policy_state=policy_state,
        dimension_evaluation=dim,
        overall_outcome=dim.status,
        is_synthetic_evaluation=is_synthetic,
        synthetic_classification=synthetic_classification,
        evaluation_limitations=combined_input.limitations,
        unresolved_policy_dependencies=dim.policy_blockers,
        trace=trace,
        knowledge_origin=knowledge_origin,
        evaluation_mode=evaluation_mode,
        authorization_scope=authorization_scope,
        test_only=is_test_only,
        usage_eligible=usage_eligible,
        customer_eligible=customer_eligible,
    )


def evaluate_facial_relationships_pilot(
    combined_input: CombinedDecisionInput,
    *,
    queries: Sequence[FacialRelationshipQuery],
    synthetic_specs: Mapping[str, SyntheticFacialRelationshipSpec] | None = None,
    allow_authorized_k6_test_eval: bool = False,
) -> FacialEvaluationPilotResult:
    """Evaluate bounded facial feature relationships without modifying legacy scoring."""
    boundary = build_appearance_input_boundary(combined_input.context_result.context)
    facial_input = build_facial_evaluation_input(
        boundary, combined_input.context_result.trace
    )

    evals: list[FacialRelationshipEvaluation] = []
    all_blockers: list[str] = []
    for q in queries:
        key = f"{q.relationship_category}:{q.candidate_id}:{q.target_facial_attribute}"
        spec = (
            (synthetic_specs.get(key) or synthetic_specs.get(q.candidate_id))
            if synthetic_specs is not None
            else None
        )
        ev = _evaluate_single_relationship(
            decision_task=combined_input.decision_task,
            query=q,
            facial_input=facial_input,
            combined_input=combined_input,
            synthetic_spec=spec,
            allow_authorized_k6_test_eval=allow_authorized_k6_test_eval,
        )
        evals.append(ev)
        for p in ev.unresolved_policy_dependencies:
            if p not in all_blockers:
                all_blockers.append(p)

    return FacialEvaluationPilotResult(
        decision_task=combined_input.decision_task,
        facial_input=facial_input,
        legacy_face_shape_compatibility_preserved=True,
        evaluations=tuple(evals),
        limitations=combined_input.limitations,
        policy_blockers=tuple(all_blockers),
        is_synthetic_evaluation=any(e.is_synthetic_evaluation for e in evals),
    )
