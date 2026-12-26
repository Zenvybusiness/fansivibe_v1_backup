"""Pure-Domain Beard and Grooming Intelligence & Evaluation (Module 4 — D2.4).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Composes:
- D1 `DecisionContext`, `ContextBuildResult`, `KnowledgeResolver`, `CombinedDecisionInput`.
- D1.4B `GroomingConsumerResult` (`evaluate_grooming_from_combined_input`) — exact parity preserved.
- D2.1 `AppearanceResolvedInputBoundary`, `DimensionEvaluation`, 11 statuses, 5 gap categories.
- D2.2 `FacialEvaluationInputBoundary`, `FacialRelationshipEvaluation`, `evaluate_facial_relationships_pilot`.

Guardrails:
- Never invents professional beard or grooming rules, density/coverage thresholds,
  minimum lengths, styling durations, or growth timelines.
- Never infers density from color, coverage from current beard style, exact cm length
  from categorical length, regional observations from general coverage, or future
  growth capability from current beard presence/absence.
- Preserves `beard_present=True` vs `False` (7-field atomic clear) vs `None`, and
  `available_daily_minutes=0` without candidate demand.
- Preserves `journey="beard"` vs `journey="grooming"` separation (`requested_beard_style`
  not applied in general grooming mode).
- Separates knowledge origin, evaluation mode, authorization scope, test-only status,
  usage eligibility, customer eligibility, and decision influence (`score=False`,
  `ranking=False`, `explanation=False`).
- Never introduces a unified numerical beard suitability score or modifies legacy
  `_GROOMING_BOOSTS` ranking.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Literal

from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services import grooming_rules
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
    SUPPORTED_FEASIBLE,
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
from app.domain.services.face_evaluation import (
    FacialEvaluationInputBoundary,
    FacialEvaluationPilotResult,
    FacialRelationshipEvaluation,
    FacialRelationshipQuery,
    SyntheticFacialRelationshipSpec,
    evaluate_facial_relationships_pilot,
)
from app.domain.services.grooming_consumer import (
    _BEARD_STYLE_LOOK_MAP,
    GroomingConsumerResult,
    GroomingJourney,
    evaluate_grooming_from_combined_input,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    EligibilityOutcome,
    KnowledgeResolutionTraceEntry,
    ResolvedKnowledgeItem,
)

BEARD_ATTRIBUTE_FIELDS: tuple[str, ...] = (
    "beard_present",
    "current_beard_style_id",
    "beard_density",
    "beard_length_category",
    "beard_length_cm",
    "beard_color",
    "beard_coverage_pattern",
    "beard_growth_direction",
)

BEARD_DETAIL_FIELDS: tuple[str, ...] = (
    "current_beard_style_id",
    "beard_coverage_pattern",
    "beard_growth_direction",
    "beard_length_cm",
    "beard_density",
    "beard_color",
    "beard_length_category",
)

GROOMING_POLICY_SCOPE: Mapping[str, str] = {
    "APP-03": "Experimental MediaPipe facial_profile proxies pending EXT-07 quality validation.",
    "APP-04": "Detailed facial geometry scoring/ranking deferred pending calibration & approval.",
    "APP-05": "Automated hair/beard attribute extraction from images is unsupported; manual/observed only.",
    "APP-06": "Automated beard coverage, density, and growth-capability inference is unsupported.",
    "APP-07": "Beard construction suitability scoring/ranking deferred pending catalog & K4 readiness.",
    "APP-08": "Skin diagnosis and medical/hormonal assessment are prohibited; non-medical boundaries open.",
    "POL-15": "Structured goal precedence and consumption remain open/inactive.",
    "POL-18": "Cross-feature context & maintenance precedence remain open/inactive.",
    "POL-19": "Negative preference enforcement & alias expansion remain partial/inactive.",
}

_DENSITY_ORDER: Mapping[str, int] = {
    "sparse": 0,
    "medium": 1,
    "dense": 2,
}


# ---------------------------------------------------------------------------
# Resolved Beard Information Boundary (Tasks C, D)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BeardFieldState:
    """Resolved personal beard attribute state preserving evidence and uncertainty."""

    field_name: str
    value: Any
    normalized_value: Any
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
class BeardGroomingInputBoundary:
    """Read-only projection of resolved D1 beard, preference, and goal inputs."""

    fields: Mapping[str, BeardFieldState]
    appearance_boundary: AppearanceResolvedInputBoundary
    beard_present: bool | None
    beard_details_cleared: bool
    requested_beard_style: str
    structured_goals: tuple[Mapping[str, Any], ...]
    desired_changes: tuple[str, ...]
    preserve_characteristics: tuple[str, ...]
    learning_enabled: bool
    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot]
    explicit_corrections: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "fields", _freeze_value(self.fields))
        object.__setattr__(
            self, "structured_goals", tuple(_freeze_value(g) for g in self.structured_goals)
        )
        object.__setattr__(
            self, "attribute_evidence", _freeze_value(self.attribute_evidence)
        )
        object.__setattr__(
            self, "explicit_corrections", _freeze_value(self.explicit_corrections)
        )


def _lookup_beard_evidence(
    evidence_map: Mapping[str, AttributeEvidenceSnapshot],
    key: str,
) -> AttributeEvidenceSnapshot | None:
    if key in evidence_map:
        return evidence_map[key]
    prefixed = f"appearance.beard.{key}"
    if prefixed in evidence_map:
        return evidence_map[prefixed]
    return None


def _lookup_beard_trace(resolution_trace: ResolutionTrace | None, key: str) -> Any:
    if resolution_trace is None:
        return None
    for candidate_key in (
        key,
        f"beard.{key}",
        f"appearance.beard.{key}",
        f"appearance.{key}",
    ):
        entry = resolution_trace.fields.get(candidate_key)
        if entry is not None:
            return entry
    return None


def _normalize_beard_value(key: str, val: Any) -> Any:
    if val is None:
        return None
    if key == "beard_present":
        return val if isinstance(val, bool) else None
    if key == "beard_length_cm":
        return float(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else None
    if isinstance(val, str):
        stripped = val.strip().lower()
        return stripped if stripped else None
    return val


def build_beard_grooming_input(
    combined_input: CombinedDecisionInput,
    *,
    requested_beard_style: str = "",
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
) -> BeardGroomingInputBoundary:
    """Project resolved D1 beard/grooming fields without inferring missing attributes."""
    ctx = combined_input.context_result.context
    trace = combined_input.context_result.trace
    boundary = build_appearance_input_boundary(
        ctx,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
    )
    beard_present = ctx.appearance.beard.beard_present
    fields: dict[str, BeardFieldState] = {}

    for key in BEARD_ATTRIBUTE_FIELDS:
        raw_val = getattr(ctx.appearance.beard, key, None)
        norm_val = _normalize_beard_value(key, raw_val)
        ev = _lookup_beard_evidence(ctx.evidence.attribute_evidence, key)
        trace_entry = _lookup_beard_trace(trace, key)
        corr_present = any(
            k in ctx.evidence.explicit_corrections
            for k in (key, f"appearance.beard.{key}", f"appearance.{key}")
        )
        source = (
            (ev.source or "unknown")
            if ev is not None
            else (getattr(trace_entry, "selected_source", "unknown") if trace_entry is not None else "unknown")
        )
        confirmed = bool(
            (ev is not None and ev.confirmed_by_user)
            or (trace_entry is not None and getattr(trace_entry, "confirmed_by_user", False))
        )
        explicit_corr = bool(
            corr_present or (ev is not None and ev.source == "explicit_correction")
        )
        confidence = ev.confidence if ev is not None else None
        obs_ts = (
            str(ev.observed_at) if ev is not None and getattr(ev, "observed_at", None) is not None else None
        )
        is_stale = bool(
            (ev is not None and ev.status == "stale")
            or (trace_entry is not None and trace_entry.status == "stale")
        )
        has_conflict = bool(
            (ev is not None and ev.has_conflict)
            or (trace_entry is not None and trace_entry.status == "conflicting")
        )
        lims: list[str] = list(ev.limitations) if ev is not None else []
        trace_reason = getattr(trace_entry, "reason", None) if trace_entry is not None else None
        if trace_reason:
            lims.append(trace_reason)

        is_missing = norm_val is None
        if beard_present is False and key in BEARD_DETAIL_FIELDS:
            status = "cleared"
            if "beard_present_false_atomic_clear" not in lims:
                lims.append("Cleared atomically because beard_present=False.")
        elif has_conflict:
            status = "conflicting"
        elif is_missing:
            status = "missing"
        elif is_stale:
            status = "stale"
        else:
            status = "available"

        fields[key] = BeardFieldState(
            field_name=key,
            value=raw_val,
            normalized_value=norm_val,
            source=source,
            confirmed_by_user=confirmed,
            explicit_correction=explicit_corr,
            confidence=confidence,
            observation_timestamp=obs_ts,
            is_stale=is_stale,
            has_conflict=has_conflict,
            limitations=tuple(dict.fromkeys(lims)),
            is_missing=is_missing,
            status=status,
        )

    beard_details_cleared = bool(
        beard_present is False
        and all(fields[k].normalized_value is None for k in BEARD_DETAIL_FIELDS)
    )

    goals_list: list[dict[str, Any]] = []
    for g in (ctx.goals.structured_goals or ()):
        if isinstance(g, Mapping):
            goals_list.append(dict(g))
        else:
            goals_list.append(
                {
                    "category": getattr(g, "category", None),
                    "subject": getattr(g, "subject", None),
                    "desired_outcome": getattr(g, "desired_outcome", None),
                    "desired_changes": getattr(g, "desired_changes", None),
                    "preserve_characteristics": getattr(g, "preserve_characteristics", None),
                    "priority": getattr(g, "priority", None),
                    "status": getattr(g, "status", None),
                }
            )
    goals = tuple(goals_list)
    desired_changes = tuple(
        str(g["desired_changes"])
        for g in goals
        if g.get("desired_changes")
    )
    preserve_chars = tuple(
        str(g["preserve_characteristics"])
        for g in goals
        if g.get("preserve_characteristics")
    )

    return BeardGroomingInputBoundary(
        fields=fields,
        appearance_boundary=boundary,
        beard_present=beard_present,
        beard_details_cleared=beard_details_cleared,
        requested_beard_style=(requested_beard_style or "").strip(),
        structured_goals=goals,
        desired_changes=desired_changes,
        preserve_characteristics=preserve_chars,
        learning_enabled=ctx.history_learning.learning_controls.enabled,
        attribute_evidence=ctx.evidence.attribute_evidence,
        explicit_corrections=ctx.evidence.explicit_corrections,
    )


# ---------------------------------------------------------------------------
# Identity, Synthetic Fixture, Trace & Candidate Contracts (Tasks B, G, P, Q, R, T)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GroomingIdentityMapping:
    """Resolution of an operational grooming candidate to FFO canonical identity."""

    candidate_id: str
    resolution_kind: str
    mapping_kind: str
    canonical_id: str | None = None
    operational_code: str | None = None
    exact_construction_equivalent: bool = False
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class SyntheticGroomingConstraintSpec:
    """Explicitly isolated synthetic fixture for D2.4 mechanic verification only."""

    fixture_id: str
    domain: Literal["grooming"] = "grooming"
    is_synthetic_fixture: bool = True
    required_density: str | None = None
    required_coverage: str | None = None
    required_regions: tuple[str, ...] = ()
    requires_connected_regions: bool = False
    min_length_cm: float | None = None
    max_length_cm: float | None = None
    required_regional_lengths: Mapping[str, float] = field(default_factory=dict)
    required_growth_direction: str | None = None
    required_daily_minutes: int | None = None
    required_weekly_minutes: int | None = None
    general_grooming_applicable: bool | None = None
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.is_synthetic_fixture:
            raise ValueError("SyntheticGroomingConstraintSpec must set is_synthetic_fixture=True")
        if self.domain != "grooming":
            raise ValueError("SyntheticGroomingConstraintSpec must have domain='grooming'")
        object.__setattr__(
            self, "required_regional_lengths", _freeze_value(self.required_regional_lengths)
        )


@dataclass(frozen=True)
class GroomingEvaluationTrace:
    """Complete D2.4 evaluation trace preserving D1 resolution and D2.3 auth metadata."""

    decision_task: str
    journey: GroomingJourney
    candidate_id: str
    identity_mapping: GroomingIdentityMapping
    personal_field_refs: tuple[str, ...]
    resolved_values_used: Mapping[str, Any]
    relevant_evidence: Mapping[str, Any]
    conflict_and_freshness: Mapping[str, Any]
    candidate_construction_refs: tuple[str, ...]
    applicable_rule_ids: tuple[str, ...]
    knowledge_docs_and_revisions: tuple[Mapping[str, Any], ...]
    knowledge_eligibility: tuple[Mapping[str, Any], ...]
    dimension_outcomes: Mapping[str, str]
    missing_information: Mapping[str, tuple[str, ...]]
    policy_restrictions: tuple[str, ...]
    knowledge_origin: str
    evaluation_mode: str
    authorization_scope: str
    test_only: bool
    usage_eligible: bool
    customer_eligible: bool
    classification: Literal["real", "isolated_test_only", "synthetic"]
    synthetic_classification: Literal[
        "real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"
    ]
    is_synthetic_evaluation: bool
    consumed_personal_fields: tuple[str, ...]
    consumed_knowledge_fields: tuple[str, ...]
    decision_influence: Mapping[str, bool]
    score_influence: bool
    ranking_influence: bool
    explanation_influence: bool
    original_resolution_trace: ResolutionTrace
    knowledge_resolution_trace: tuple[KnowledgeResolutionTraceEntry, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "resolved_values_used", _freeze_value(self.resolved_values_used))
        object.__setattr__(self, "relevant_evidence", _freeze_value(self.relevant_evidence))
        object.__setattr__(self, "conflict_and_freshness", _freeze_value(self.conflict_and_freshness))
        object.__setattr__(self, "dimension_outcomes", _freeze_value(self.dimension_outcomes))
        object.__setattr__(self, "missing_information", _freeze_value(self.missing_information))
        object.__setattr__(self, "decision_influence", _freeze_value(self.decision_influence))
        object.__setattr__(
            self,
            "knowledge_docs_and_revisions",
            tuple(_freeze_value(d) for d in self.knowledge_docs_and_revisions),
        )
        object.__setattr__(
            self,
            "knowledge_eligibility",
            tuple(_freeze_value(d) for d in self.knowledge_eligibility),
        )


@dataclass(frozen=True)
class GroomingCandidateEvaluation:
    """Combined 12-dimension D2.4 evaluation for one grooming candidate."""

    decision_task: str
    journey: GroomingJourney
    candidate_id: str
    identity_mapping: GroomingIdentityMapping
    beard_input: BeardGroomingInputBoundary
    facial_relationship_evaluations: tuple[FacialRelationshipEvaluation, ...]
    operational_face_shape_compatibility: DimensionEvaluation
    detailed_facial_relationship: DimensionEvaluation
    current_beard_state: DimensionEvaluation
    density_feasibility: DimensionEvaluation
    coverage_and_connectedness_feasibility: DimensionEvaluation
    length_and_construction_feasibility: DimensionEvaluation
    growth_related_feasibility: DimensionEvaluation
    transformation_feasibility: DimensionEvaluation
    maintenance_feasibility: DimensionEvaluation
    explicit_preference_alignment: DimensionEvaluation
    general_grooming_applicability: DimensionEvaluation
    evidence_and_uncertainty: DimensionEvaluation
    knowledge_eligibility: tuple[EligibilityOutcome, ...]
    missing_information: Mapping[str, tuple[str, ...]]
    evaluation_limitations: tuple[str, ...]
    unresolved_policy_dependencies: tuple[str, ...]
    overall_outcome: str
    knowledge_origin: str
    evaluation_mode: str
    authorization_scope: str
    test_only: bool
    usage_eligible: bool
    customer_eligible: bool
    is_synthetic_evaluation: bool
    synthetic_classification: Literal[
        "real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"
    ]
    trace: GroomingEvaluationTrace

    def __post_init__(self) -> None:
        if self.overall_outcome not in VALID_DIMENSION_STATUSES:
            raise ValueError(f"Invalid overall_outcome: {self.overall_outcome!r}")
        object.__setattr__(self, "missing_information", _freeze_value(self.missing_information))

    @property
    def dimensions(self) -> tuple[DimensionEvaluation, ...]:
        return (
            self.operational_face_shape_compatibility,
            self.detailed_facial_relationship,
            self.current_beard_state,
            self.density_feasibility,
            self.coverage_and_connectedness_feasibility,
            self.length_and_construction_feasibility,
            self.growth_related_feasibility,
            self.transformation_feasibility,
            self.maintenance_feasibility,
            self.explicit_preference_alignment,
            self.general_grooming_applicability,
            self.evidence_and_uncertainty,
        )


@dataclass(frozen=True)
class GroomingIntelligenceResult:
    """Top-level D2.4 pure-domain evaluation output preserving D1.4B parity."""

    decision_task: str
    journey: GroomingJourney
    beard_input: BeardGroomingInputBoundary
    facial_input: FacialEvaluationInputBoundary
    legacy_consumer_result: GroomingConsumerResult
    facial_pilot_result: FacialEvaluationPilotResult
    candidate_evaluations: tuple[GroomingCandidateEvaluation, ...]
    synthetic_fixtures_used: tuple[str, ...]
    limitations: tuple[str, ...]
    policy_blockers: tuple[str, ...]
    is_synthetic_evaluation: bool
    score_influence: bool = False
    ranking_influence: bool = False
    explanation_influence: bool = False


# ---------------------------------------------------------------------------
# Pure-Domain Evaluation Helpers (Tasks E..Q)
# ---------------------------------------------------------------------------


def _resolve_candidate_identity(
    candidate_id: str,
    knowledge_items: tuple[ResolvedKnowledgeItem, ...],
) -> tuple[GroomingIdentityMapping, tuple[ResolvedKnowledgeItem, ...]]:
    matching = tuple(
        item
        for item in knowledge_items
        if item.requested_concept == candidate_id
        or item.identity.operational_code == candidate_id
        or item.identity.canonical_id == candidate_id
        or item.doc_id == candidate_id
    )
    if not matching:
        return (
            GroomingIdentityMapping(
                candidate_id=candidate_id,
                resolution_kind="unmapped_or_unknown",
                mapping_kind="unknown",
                operational_code=candidate_id if not candidate_id.startswith("grooming-") else None,
                canonical_id=candidate_id if candidate_id.startswith("grooming-") else None,
                exact_construction_equivalent=False,
                limitations=("No resolved FFO identity mapping for grooming candidate.",),
            ),
            (),
        )

    primary = matching[0]
    ident = primary.identity
    canonical_id = ident.canonical_id
    if canonical_id:
        seen_ids = {id(item) for item in matching}
        extra = [
            item
            for item in knowledge_items
            if id(item) not in seen_ids
            and (
                item.identity.canonical_id == canonical_id
                or item.doc_id == canonical_id
                or item.requested_concept == canonical_id
            )
        ]
        matching = (*matching, *extra)
    ffo_only = tuple(item for item in matching if item.knowledge_source == "ffo_corpus")
    selected_items = ffo_only if ffo_only else matching
    mapping_kind = ident.mapping_kind or ident.resolution_kind
    exact_equiv = mapping_kind in ("exact_canonical", "exact")
    lims = list(primary.representation_limitations) + list(primary.source_limitations)
    if mapping_kind == "related":
        lims.append(
            "Related operational-to-canonical mapping is not exact construction equivalence; "
            "canonical construction requirements cannot be transferred automatically."
        )
    return (
        GroomingIdentityMapping(
            candidate_id=candidate_id,
            resolution_kind=ident.resolution_kind,
            mapping_kind=mapping_kind,
            canonical_id=ident.canonical_id,
            operational_code=ident.operational_code,
            exact_construction_equivalent=exact_equiv,
            limitations=tuple(dict.fromkeys(lims)),
        ),
        selected_items,
    )


def _evaluate_operational_face_shape(
    candidate_id: str,
    face_shape: str | None,
) -> DimensionEvaluation:
    if face_shape is None:
        return DimensionEvaluation(
            dimension="operational_face_shape_compatibility",
            status=UNKNOWN,
            rule_id="grooming_rules._GROOMING_BOOSTS",
            missing_personal_fields=("appearance.face.face_shape",),
            reasons=("Face shape is unknown; legacy face-shape compatibility cannot be determined.",),
        )
    boost = grooming_rules._GROOMING_BOOSTS.get(candidate_id, {}).get(face_shape)
    if boost is not None:
        return DimensionEvaluation(
            dimension="operational_face_shape_compatibility",
            status=SUPPORTED_COMPATIBLE,
            rule_id=f"grooming_rules._GROOMING_BOOSTS[{candidate_id!r}][{face_shape!r}]",
            consumed_personal_fields=("appearance.face.face_shape",),
            consumed_knowledge_fields=("catalog.bestFor",),
            reasons=(
                f"Legacy face-shape boost (+{boost:.2f}) supports operational compatibility "
                f"for face_shape={face_shape!r}; does not establish beard construction feasibility.",
            ),
        )
    return DimensionEvaluation(
        dimension="operational_face_shape_compatibility",
        status=NOT_EVALUATED,
        rule_id="grooming_rules._GROOMING_BOOSTS",
        consumed_personal_fields=("appearance.face.face_shape",),
        reasons=(
            f"No legacy face-shape boost recorded for '{candidate_id}' with face_shape={face_shape!r}.",
        ),
    )


def _compose_detailed_facial_dimension(
    candidate_id: str,
    facial_evals: tuple[FacialRelationshipEvaluation, ...],
) -> DimensionEvaluation:
    if not facial_evals:
        return DimensionEvaluation(
            dimension="detailed_facial_relationship",
            status=NOT_EVALUATED,
            rule_id="d2_2:no_facial_query",
            reasons=(f"No D2.2 facial relationship query executed for '{candidate_id}'.",),
        )
    primary = facial_evals[0]
    for ev in facial_evals:
        if ev.dimension_evaluation.status in (
            CONFLICTING_INFORMATION,
            POLICY_BLOCKED,
            CONDITIONAL_FEASIBILITY,
            SUPPORTED_INCOMPATIBLE,
            SUPPORTED_COMPATIBLE,
        ):
            primary = ev
            break
    dim = primary.dimension_evaluation
    return DimensionEvaluation(
        dimension="detailed_facial_relationship",
        status=dim.status,
        is_synthetic=dim.is_synthetic,
        rule_id=dim.rule_id,
        consumed_personal_fields=dim.consumed_personal_fields,
        consumed_knowledge_fields=dim.consumed_knowledge_fields,
        missing_personal_fields=dim.missing_personal_fields,
        missing_candidate_fields=dim.missing_candidate_fields,
        policy_blockers=dim.policy_blockers,
        evidence_notes=dim.evidence_notes,
        reasons=dim.reasons,
    )


def _ffo_eligibility_gate_dimension(
    *,
    dimension: str,
    candidate_id: str,
    identity_mapping: GroomingIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    missing_candidate_field: str,
    policy_blockers: tuple[str, ...] = (),
) -> DimensionEvaluation:
    if policy_blockers:
        return DimensionEvaluation(
            dimension=dimension,
            status=POLICY_BLOCKED,
            rule_id=f"policy:{','.join(policy_blockers)}",
            policy_blockers=policy_blockers,
            missing_candidate_fields=(missing_candidate_field,),
            reasons=(
                f"Evaluation of '{dimension}' for '{candidate_id}' is blocked on "
                f"{', '.join(policy_blockers)}.",
            ),
        )
    if ffo_items:
        ineligible = [
            item
            for item in ffo_items
            if not item.eligibility.eligible or not item.eligibility.customer_eligible
        ]
        if ineligible:
            return DimensionEvaluation(
                dimension=dimension,
                status=INELIGIBLE_KNOWLEDGE,
                rule_id="ffo:eligibility_gate",
                missing_candidate_fields=(missing_candidate_field,),
                evidence_notes=tuple(
                    f"{i.doc_id or i.requested_concept}:{i.eligibility.reason}"
                    for i in ineligible
                ),
                reasons=(
                    f"Resolved FFO knowledge for '{candidate_id}' is ineligible "
                    f"({ineligible[0].eligibility.reason}).",
                ),
            )
    if not identity_mapping.exact_construction_equivalent and identity_mapping.mapping_kind == "related":
        return DimensionEvaluation(
            dimension=dimension,
            status=UNSUPPORTED_KNOWLEDGE,
            rule_id="identity:non_exact_related_mapping",
            missing_candidate_fields=(missing_candidate_field,),
            reasons=(
                f"Operational candidate '{candidate_id}' has only a 'related' mapping "
                f"({identity_mapping.canonical_id}); construction requirements cannot be transferred.",
            ),
        )
    return DimensionEvaluation(
        dimension=dimension,
        status=UNSUPPORTED_KNOWLEDGE,
        rule_id="catalog:no_executable_construction",
        missing_candidate_fields=(missing_candidate_field,),
        reasons=(
            f"No eligible structured {dimension} rule exists for '{candidate_id}'.",
        ),
    )


def _evaluate_current_beard_state(
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
) -> DimensionEvaluation:
    if journey == "grooming":
        return DimensionEvaluation(
            dimension="current_beard_state",
            status=NOT_EVALUATED,
            rule_id="journey:general_grooming_mode",
            reasons=("Beard-specific state is not evaluated on the general grooming journey.",),
        )
    bp_state = beard_input.fields["beard_present"]
    if bp_state.has_conflict:
        return DimensionEvaluation(
            dimension="current_beard_state",
            status=CONFLICTING_INFORMATION,
            rule_id="d1_4b:beard_presence_state",
            consumed_personal_fields=("appearance.beard.beard_present",),
            evidence_notes=bp_state.limitations,
            reasons=("Conflicting beard_present observations detected.",),
        )
    if beard_input.beard_present is None:
        return DimensionEvaluation(
            dimension="current_beard_state",
            status=UNKNOWN,
            rule_id="d1_4b:beard_presence_state",
            missing_personal_fields=("appearance.beard.beard_present",),
            reasons=("beard_present is unknown; current beard state cannot be determined.",),
        )
    if beard_input.beard_present is False:
        return DimensionEvaluation(
            dimension="current_beard_state",
            status=CONDITIONAL_FEASIBILITY,
            rule_id="d1_4b:beard_present_false_atomic_clear",
            consumed_personal_fields=("appearance.beard.beard_present",),
            evidence_notes=("7 BEARD_DETAILS atomically cleared; future growth capability remains unknown.",),
            reasons=(
                "User is currently clean-shaven (beard_present=False, 7 BEARD_DETAILS cleared); "
                "this does not establish inability to grow a beard.",
            ),
        )
    return DimensionEvaluation(
        dimension="current_beard_state",
        status=SUPPORTED_FEASIBLE,
        rule_id="d1_4b:beard_present_true",
        consumed_personal_fields=("appearance.beard.beard_present",),
        reasons=("Current beard is present (beard_present=True).",),
    )


def _evaluate_density_feasibility(
    candidate_id: str,
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
    identity_mapping: GroomingIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticGroomingConstraintSpec | None,
) -> DimensionEvaluation:
    if journey == "grooming":
        return DimensionEvaluation(
            dimension="density_feasibility",
            status=NOT_EVALUATED,
            rule_id="journey:general_grooming_mode",
            reasons=("Beard density is not evaluated on the general grooming journey.",),
        )
    field_state = beard_input.fields["beard_density"]
    if field_state.has_conflict:
        return DimensionEvaluation(
            dimension="density_feasibility",
            status=CONFLICTING_INFORMATION,
            rule_id="d2_4:beard_density_conflict",
            consumed_personal_fields=("appearance.beard.beard_density",),
            evidence_notes=field_state.limitations,
            reasons=("Conflicting beard_density observations detected.",),
        )
    if spec is None or spec.required_density is None:
        return _ffo_eligibility_gate_dimension(
            dimension="density_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="construction.required_density",
            policy_blockers=("APP-06", "APP-07"),
        )
    if beard_input.beard_present is False:
        return DimensionEvaluation(
            dimension="density_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:density",
            consumed_personal_fields=("appearance.beard.beard_present",),
            missing_personal_fields=("appearance.beard.beard_density",),
            consumed_knowledge_fields=("synthetic.required_density",),
            reasons=(
                "beard_present=False (BEARD_DETAILS cleared); achievable beard density is unknown.",
            ),
        )
    if field_state.normalized_value is None:
        return DimensionEvaluation(
            dimension="density_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:density",
            missing_personal_fields=("appearance.beard.beard_density",),
            consumed_knowledge_fields=("synthetic.required_density",),
            reasons=("Personal beard_density is unknown.",),
        )
    obs_rank = _DENSITY_ORDER.get(str(field_state.normalized_value))
    req_rank = _DENSITY_ORDER.get(str(spec.required_density).strip().lower())
    if obs_rank is None or req_rank is None:
        return DimensionEvaluation(
            dimension="density_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:density",
            consumed_personal_fields=("appearance.beard.beard_density",),
            consumed_knowledge_fields=("synthetic.required_density",),
            reasons=("Density category cannot be ordered without numerical follicle inference.",),
        )
    if obs_rank >= req_rank:
        return DimensionEvaluation(
            dimension="density_feasibility",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:density",
            consumed_personal_fields=("appearance.beard.beard_density",),
            consumed_knowledge_fields=("synthetic.required_density",),
            reasons=(
                f"Observed beard_density={field_state.normalized_value!r} satisfies synthetic "
                f"requirement {spec.required_density!r}.",
            ),
        )
    return DimensionEvaluation(
        dimension="density_feasibility",
        status=SUPPORTED_CONSTRAINT,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:density",
        consumed_personal_fields=("appearance.beard.beard_density",),
        consumed_knowledge_fields=("synthetic.required_density",),
        reasons=(
            f"Observed beard_density={field_state.normalized_value!r} is below synthetic "
            f"requirement {spec.required_density!r}; future growth capability remains unknown.",
        ),
    )


def _evaluate_coverage_and_connectedness(
    candidate_id: str,
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
    identity_mapping: GroomingIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticGroomingConstraintSpec | None,
) -> DimensionEvaluation:
    if journey == "grooming":
        return DimensionEvaluation(
            dimension="coverage_and_connectedness_feasibility",
            status=NOT_EVALUATED,
            rule_id="journey:general_grooming_mode",
            reasons=("Beard coverage and connectedness are not evaluated on general grooming journey.",),
        )
    cov_state = beard_input.fields["beard_coverage_pattern"]
    if cov_state.has_conflict:
        return DimensionEvaluation(
            dimension="coverage_and_connectedness_feasibility",
            status=CONFLICTING_INFORMATION,
            rule_id="d2_4:beard_coverage_conflict",
            consumed_personal_fields=("appearance.beard.beard_coverage_pattern",),
            evidence_notes=cov_state.limitations,
            reasons=("Conflicting beard_coverage_pattern observations detected.",),
        )
    has_synth_cov = spec is not None and (
        spec.required_coverage is not None
        or bool(spec.required_regions)
        or spec.requires_connected_regions
    )
    if not has_synth_cov:
        return _ffo_eligibility_gate_dimension(
            dimension="coverage_and_connectedness_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="construction.required_regions_and_connectedness",
            policy_blockers=("APP-06", "APP-07"),
        )
    if beard_input.beard_present is False:
        return DimensionEvaluation(
            dimension="coverage_and_connectedness_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:coverage",
            consumed_personal_fields=("appearance.beard.beard_present",),
            missing_personal_fields=("appearance.beard.beard_coverage_pattern",),
            consumed_knowledge_fields=("synthetic.required_coverage",),
            reasons=(
                "beard_present=False (BEARD_DETAILS cleared); permanent coverage capability is unknown.",
            ),
        )
    if cov_state.normalized_value is None:
        return DimensionEvaluation(
            dimension="coverage_and_connectedness_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:coverage",
            missing_personal_fields=("appearance.beard.beard_coverage_pattern",),
            consumed_knowledge_fields=("synthetic.required_coverage",),
            reasons=("Personal beard_coverage_pattern is unknown.",),
        )
    # Regional and connectedness requirements cannot be verified from a single general coverage label.
    if spec.requires_connected_regions or spec.required_regions:
        return DimensionEvaluation(
            dimension="coverage_and_connectedness_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:regional_coverage_gap",
            consumed_personal_fields=("appearance.beard.beard_coverage_pattern",),
            missing_personal_fields=("appearance.beard.regional_observations",),
            consumed_knowledge_fields=("synthetic.required_regions",),
            reasons=(
                "User Model provides only a single general beard_coverage_pattern without "
                "region-by-region or connectedness observations; regional feasibility remains unknown.",
            ),
        )
    if spec.required_coverage == "even" and cov_state.normalized_value != "even":
        return DimensionEvaluation(
            dimension="coverage_and_connectedness_feasibility",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:coverage",
            consumed_personal_fields=("appearance.beard.beard_coverage_pattern",),
            consumed_knowledge_fields=("synthetic.required_coverage",),
            reasons=(
                f"Observed beard_coverage_pattern={cov_state.normalized_value!r} differs from "
                f"synthetic requirement {spec.required_coverage!r}.",
            ),
        )
    return DimensionEvaluation(
        dimension="coverage_and_connectedness_feasibility",
        status=SUPPORTED_FEASIBLE,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:coverage",
        consumed_personal_fields=("appearance.beard.beard_coverage_pattern",),
        consumed_knowledge_fields=("synthetic.required_coverage",),
        reasons=(
            f"Observed beard_coverage_pattern={cov_state.normalized_value!r} satisfies synthetic "
            f"coverage requirement {spec.required_coverage!r}.",
        ),
    )


def _evaluate_length_and_construction(
    candidate_id: str,
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
    identity_mapping: GroomingIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticGroomingConstraintSpec | None,
) -> DimensionEvaluation:
    if journey == "grooming":
        return DimensionEvaluation(
            dimension="length_and_construction_feasibility",
            status=NOT_EVALUATED,
            rule_id="journey:general_grooming_mode",
            reasons=("Beard length construction is not evaluated on the general grooming journey.",),
        )
    cm_state = beard_input.fields["beard_length_cm"]
    cat_state = beard_input.fields["beard_length_category"]
    if cm_state.has_conflict or cat_state.has_conflict:
        return DimensionEvaluation(
            dimension="length_and_construction_feasibility",
            status=CONFLICTING_INFORMATION,
            rule_id="d2_4:beard_length_conflict",
            consumed_personal_fields=(
                "appearance.beard.beard_length_cm",
                "appearance.beard.beard_length_category",
            ),
            evidence_notes=(*cm_state.limitations, *cat_state.limitations),
            reasons=("Conflicting beard length observations detected.",),
        )
    has_synth_len = spec is not None and (
        spec.min_length_cm is not None
        or spec.max_length_cm is not None
        or bool(spec.required_regional_lengths)
    )
    if not has_synth_len:
        return _ffo_eligibility_gate_dimension(
            dimension="length_and_construction_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="construction.required_length",
            policy_blockers=("APP-07",),
        )
    if spec.required_regional_lengths:
        return DimensionEvaluation(
            dimension="length_and_construction_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:regional_length_gap",
            consumed_personal_fields=("appearance.beard.beard_length_cm",),
            missing_personal_fields=("appearance.beard.regional_length_cm",),
            consumed_knowledge_fields=("synthetic.required_regional_lengths",),
            reasons=(
                "Candidate requires regional beard lengths, but only one general beard_length_cm "
                "value exists in the User Model.",
            ),
        )
    if beard_input.beard_present is False:
        return DimensionEvaluation(
            dimension="length_and_construction_feasibility",
            status=CONDITIONAL_FEASIBILITY,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:length_absent",
            consumed_personal_fields=("appearance.beard.beard_present",),
            consumed_knowledge_fields=("synthetic.min_length_cm",),
            reasons=(
                "Currently clean-shaven (beard_present=False); current construction requires "
                "regrowth, while future growth capability remains unknown.",
            ),
        )
    cm_val = cm_state.normalized_value
    if cm_val is None:
        return DimensionEvaluation(
            dimension="length_and_construction_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:length",
            missing_personal_fields=("appearance.beard.beard_length_cm",),
            consumed_knowledge_fields=("synthetic.min_length_cm",),
            reasons=(
                "Measured beard_length_cm is unknown; categorical length is never converted to cm.",
            ),
        )
    if spec.min_length_cm is not None and cm_val < spec.min_length_cm:
        return DimensionEvaluation(
            dimension="length_and_construction_feasibility",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:length",
            consumed_personal_fields=("appearance.beard.beard_length_cm",),
            consumed_knowledge_fields=("synthetic.min_length_cm",),
            reasons=(
                f"Current beard_length_cm={cm_val} is below synthetic min_length_cm={spec.min_length_cm}; "
                "regrowth timeline is not predicted and future feasibility is not impossible.",
            ),
        )
    if spec.max_length_cm is not None and cm_val > spec.max_length_cm:
        return DimensionEvaluation(
            dimension="length_and_construction_feasibility",
            status=CONDITIONAL_FEASIBILITY,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:length",
            consumed_personal_fields=("appearance.beard.beard_length_cm",),
            consumed_knowledge_fields=("synthetic.max_length_cm",),
            reasons=(
                f"Current beard_length_cm={cm_val} exceeds synthetic max_length_cm={spec.max_length_cm}; "
                "cutting/trimming is not automatically recommended without approved guidance.",
            ),
        )
    return DimensionEvaluation(
        dimension="length_and_construction_feasibility",
        status=SUPPORTED_FEASIBLE,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:length",
        consumed_personal_fields=("appearance.beard.beard_length_cm",),
        consumed_knowledge_fields=("synthetic.min_length_cm",),
        reasons=(f"Current beard_length_cm={cm_val} satisfies synthetic length requirement.",),
    )


def _evaluate_growth_related_feasibility(
    candidate_id: str,
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
    identity_mapping: GroomingIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticGroomingConstraintSpec | None,
) -> DimensionEvaluation:
    if journey == "grooming":
        return DimensionEvaluation(
            dimension="growth_related_feasibility",
            status=NOT_EVALUATED,
            rule_id="journey:general_grooming_mode",
            reasons=("Beard growth direction is not evaluated on the general grooming journey.",),
        )
    gd_state = beard_input.fields["beard_growth_direction"]
    if gd_state.has_conflict:
        return DimensionEvaluation(
            dimension="growth_related_feasibility",
            status=CONFLICTING_INFORMATION,
            rule_id="d2_4:beard_growth_direction_conflict",
            consumed_personal_fields=("appearance.beard.beard_growth_direction",),
            evidence_notes=gd_state.limitations,
            reasons=("Conflicting beard_growth_direction observations detected.",),
        )
    if spec is None or spec.required_growth_direction is None:
        return _ffo_eligibility_gate_dimension(
            dimension="growth_related_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="construction.growth_direction_compatibility",
            policy_blockers=("APP-06", "APP-07"),
        )
    if gd_state.normalized_value is None:
        return DimensionEvaluation(
            dimension="growth_related_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:growth_direction",
            missing_personal_fields=("appearance.beard.beard_growth_direction",),
            consumed_knowledge_fields=("synthetic.required_growth_direction",),
            reasons=("beard_growth_direction is unknown; future growth capability is unknown.",),
        )
    if gd_state.normalized_value == spec.required_growth_direction:
        return DimensionEvaluation(
            dimension="growth_related_feasibility",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:growth_direction",
            consumed_personal_fields=("appearance.beard.beard_growth_direction",),
            consumed_knowledge_fields=("synthetic.required_growth_direction",),
            reasons=(
                f"Observed beard_growth_direction={gd_state.normalized_value!r} matches "
                f"synthetic requirement {spec.required_growth_direction!r}.",
            ),
        )
    return DimensionEvaluation(
        dimension="growth_related_feasibility",
        status=SUPPORTED_CONSTRAINT,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:growth_direction",
        consumed_personal_fields=("appearance.beard.beard_growth_direction",),
        consumed_knowledge_fields=("synthetic.required_growth_direction",),
        reasons=(
            f"Observed beard_growth_direction={gd_state.normalized_value!r} differs from "
            f"synthetic requirement {spec.required_growth_direction!r}.",
        ),
    )


def _evaluate_transformation_feasibility(
    candidate_id: str,
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
    length_dim: DimensionEvaluation,
    density_dim: DimensionEvaluation,
    coverage_dim: DimensionEvaluation,
    spec: SyntheticGroomingConstraintSpec | None,
) -> DimensionEvaluation:
    if journey == "grooming":
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=NOT_EVALUATED,
            rule_id="journey:general_grooming_mode",
            reasons=("Beard transformation is not evaluated on the general grooming journey.",),
        )
    if spec is None:
        if beard_input.beard_present is False:
            return DimensionEvaluation(
                dimension="transformation_feasibility",
                status=UNKNOWN,
                rule_id="d2_4:transformation_beard_absent_unknown_growth",
                consumed_personal_fields=("appearance.beard.beard_present",),
                missing_candidate_fields=("transformation.requirements",),
                reasons=(
                    "User is currently clean-shaven (beard_present=False) and candidate "
                    "transformation rules are unavailable; future growth capability is unknown.",
                ),
            )
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=INELIGIBLE_KNOWLEDGE if length_dim.status == INELIGIBLE_KNOWLEDGE else UNSUPPORTED_KNOWLEDGE,
            rule_id="d2_4:transformation_rules_unavailable",
            missing_candidate_fields=("transformation.requirements",),
            reasons=(
                f"No eligible transformation rule exists for '{candidate_id}'; "
                "growth timelines are never predicted.",
            ),
        )
    if beard_input.beard_present is False:
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:transformation",
            consumed_personal_fields=("appearance.beard.beard_present",),
            reasons=(
                "Currently clean-shaven (beard_present=False); transformation feasibility "
                "cannot be assumed because future growth capability is unknown.",
            ),
        )
    if any(d.status == SUPPORTED_CONSTRAINT for d in (length_dim, density_dim, coverage_dim)):
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=CONDITIONAL_FEASIBILITY,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:transformation",
            reasons=(
                "Current state has a construction constraint; transformation depends on "
                "unknown future growth capability rather than permanent impossibility.",
            ),
        )
    if any(d.status == UNKNOWN for d in (length_dim, density_dim, coverage_dim)):
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:transformation",
            reasons=("Insufficient current beard information to evaluate transformation.",),
        )
    return DimensionEvaluation(
        dimension="transformation_feasibility",
        status=SUPPORTED_FEASIBLE,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:transformation",
        reasons=("Current beard state satisfies synthetic construction requirements.",),
    )


def _evaluate_maintenance_feasibility(
    candidate_id: str,
    beard_input: BeardGroomingInputBoundary,
    spec: SyntheticGroomingConstraintSpec | None,
) -> DimensionEvaluation:
    avail_daily = beard_input.appearance_boundary.maintenance.available_daily_minutes
    if spec is None or spec.required_daily_minutes is None:
        # Preserve D2.1/D2.3 rule: available_daily_minutes=0 without candidate demand is NEVER
        # treated as a constraint; it remains policy_blocked (POL-18).
        return DimensionEvaluation(
            dimension="maintenance_feasibility",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-18",
            policy_blockers=("POL-18",),
            missing_candidate_fields=("maintenance.required_daily_minutes",),
            reasons=(
                f"Maintenance feasibility for '{candidate_id}' is blocked on POL-18 and "
                "lacks structured numeric maintenance demand.",
            ),
        )
    if avail_daily is None:
        return DimensionEvaluation(
            dimension="maintenance_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:maintenance",
            missing_personal_fields=("maintenance.available_daily_minutes",),
            consumed_knowledge_fields=("synthetic.required_daily_minutes",),
            reasons=("available_daily_minutes is unknown (None).",),
        )
    if avail_daily >= spec.required_daily_minutes:
        return DimensionEvaluation(
            dimension="maintenance_feasibility",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:maintenance",
            consumed_personal_fields=("maintenance.available_daily_minutes",),
            consumed_knowledge_fields=("synthetic.required_daily_minutes",),
            reasons=(
                f"Available daily minutes ({avail_daily}) meets synthetic demand "
                f"({spec.required_daily_minutes}).",
            ),
        )
    return DimensionEvaluation(
        dimension="maintenance_feasibility",
        status=SUPPORTED_CONSTRAINT,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:maintenance",
        consumed_personal_fields=("maintenance.available_daily_minutes",),
        consumed_knowledge_fields=("synthetic.required_daily_minutes",),
        reasons=(
            f"Available daily minutes ({avail_daily}) is below synthetic demand "
            f"({spec.required_daily_minutes}).",
        ),
    )


def _evaluate_explicit_preference_alignment(
    candidate_id: str,
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
) -> DimensionEvaluation:
    app_b = beard_input.appearance_boundary
    if candidate_id in app_b.excluded_look_ids:
        return DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=SUPPORTED_INCOMPATIBLE,
            rule_id="preferences.excluded_look_ids",
            consumed_personal_fields=("preferences.excluded_look_ids",),
            reasons=(f"Candidate '{candidate_id}' is explicitly excluded by user preferences.",),
        )
    if candidate_id in app_b.preferred_look_ids:
        return DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=SUPPORTED_COMPATIBLE,
            rule_id="preferences.preferred_look_ids",
            consumed_personal_fields=("preferences.preferred_look_ids",),
            reasons=(f"Candidate '{candidate_id}' is explicitly preferred by user preferences.",),
        )
    if journey == "beard" and beard_input.requested_beard_style:
        mapped = _BEARD_STYLE_LOOK_MAP.get(beard_input.requested_beard_style.lower())
        if mapped == candidate_id:
            return DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                rule_id="request.requested_beard_style",
                consumed_personal_fields=("request.requested_beard_style",),
                reasons=(
                    f"Candidate '{candidate_id}' matches explicit beard-journey request "
                    f"({beard_input.requested_beard_style!r}).",
                ),
            )
    if beard_input.structured_goals:
        return DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-15",
            policy_blockers=("POL-15",),
            reasons=("Structured goals are preserved but remain policy-blocked under POL-15.",),
        )
    return DimensionEvaluation(
        dimension="explicit_preference_alignment",
        status=NOT_EVALUATED,
        rule_id="preferences:none_matched",
        reasons=(f"No explicit preference or exclusion recorded for '{candidate_id}'.",),
    )


def _evaluate_general_grooming_applicability(
    candidate_id: str,
    journey: GroomingJourney,
    identity_mapping: GroomingIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticGroomingConstraintSpec | None,
) -> DimensionEvaluation:
    if spec is not None and spec.general_grooming_applicable is not None:
        return DimensionEvaluation(
            dimension="general_grooming_applicability",
            status=SUPPORTED_FEASIBLE if spec.general_grooming_applicable else SUPPORTED_CONSTRAINT,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:general_grooming",
            consumed_knowledge_fields=("synthetic.general_grooming_applicable",),
            reasons=(
                "Synthetic general grooming applicability evaluated without requiring beard inputs.",
            ),
        )
    if journey == "beard":
        return DimensionEvaluation(
            dimension="general_grooming_applicability",
            status=NOT_EVALUATED,
            rule_id="journey:beard_mode",
            reasons=("General grooming applicability is separate from the beard-style journey.",),
        )
    # In general grooming mode without synthetic fixture, real K8 general grooming rules
    # are draft-only and APP-08 / K8 gate remain inactive.
    return _ffo_eligibility_gate_dimension(
        dimension="general_grooming_applicability",
        candidate_id=candidate_id,
        identity_mapping=identity_mapping,
        ffo_items=ffo_items,
        missing_candidate_field="general_grooming.approved_guidance",
        policy_blockers=("APP-08",),
    )


def _evaluate_evidence_and_uncertainty(
    journey: GroomingJourney,
    beard_input: BeardGroomingInputBoundary,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
) -> DimensionEvaluation:
    relevant_keys = (
        ("beard_present",)
        if journey == "grooming"
        else BEARD_ATTRIBUTE_FIELDS
    )
    conflicting = [k for k in relevant_keys if beard_input.fields[k].has_conflict]
    if conflicting:
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=CONFLICTING_INFORMATION,
            rule_id="d2_4:evidence_conflict",
            evidence_notes=tuple(f"conflict:{k}" for k in conflicting),
            reasons=(f"Conflicting personal evidence on: {', '.join(conflicting)}.",),
        )
    ineligible = [
        i for i in ffo_items if not i.eligibility.eligible or not i.eligibility.customer_eligible
    ]
    if ineligible:
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=INELIGIBLE_KNOWLEDGE,
            rule_id="d2_4:knowledge_evidence_gate",
            evidence_notes=tuple(
                f"{i.doc_id or i.requested_concept}:{i.eligibility.reason}"
                for i in ineligible
            ),
            reasons=("Resolved FFO grooming knowledge is ineligible for customer evaluation.",),
        )
    missing = [k for k in relevant_keys if beard_input.fields[k].is_missing]
    if missing:
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=UNKNOWN,
            rule_id="d2_4:missing_personal_evidence",
            missing_personal_fields=tuple(f"appearance.beard.{k}" for k in missing),
            reasons=("One or more personal beard attributes are unknown or cleared.",),
        )
    return DimensionEvaluation(
        dimension="evidence_and_uncertainty",
        status=SUPPORTED_FEASIBLE,
        rule_id="d2_4:personal_evidence_present",
        reasons=("Personal beard evidence is present without conflicts.",),
    )


_DRAFT_GROOMING_GUIDANCE = {
    "draft-draft-r9e1bc-01": ("rule-grooming-beard-construction", "coverage_and_connectedness_feasibility"),
    "draft-draft-r9e1bc-02": ("rule-grooming-beard-construction", "coverage_and_connectedness_feasibility"),
    "draft-draft-r9e1bc-03": ("rule-grooming-maintenance-routine", "maintenance_feasibility"),
    "draft-draft-r9e1bc-04": ("rule-grooming-maintenance-routine", "maintenance_feasibility"),
}
_DRAFT_GROOMING_RULE_IDS = frozenset(rule_id for rule_id, _dimension in _DRAFT_GROOMING_GUIDANCE.values())


def _apply_isolated_draft_grooming_guidance(
    combined_input: CombinedDecisionInput,
    beard_input: BeardGroomingInputBoundary,
    candidate_id: str,
    requested_beard_style: str,
    dims: tuple[DimensionEvaluation, ...],
) -> tuple[tuple[DimensionEvaluation, ...], tuple[ResolvedKnowledgeItem, ...]]:
    """Add source-backed internal clarification without changing eligibility or score."""
    items = {}
    for item in combined_input.knowledge_result.items:
        if (item.doc_id not in _DRAFT_GROOMING_RULE_IDS
                or item.lifecycle_status != "draft"
                or item.usage_purpose != "internal_inspection"
                or not item.eligibility.eligible
                or not item.eligibility.internal_inspection_allowed
                or item.eligibility.customer_eligible):
            continue
        items[item.doc_id] = item

    additions: dict[str, list[tuple[ResolvedKnowledgeItem, Any]]] = {}
    coverage = beard_input.fields["beard_coverage_pattern"]
    for claim_id, (rule_id, dimension) in _DRAFT_GROOMING_GUIDANCE.items():
        item = items.get(rule_id)
        claim = next((c for c in item.claims if c.claim_id == claim_id), None) if item else None
        if (claim is None or claim.support not in ("supported", "limited") or not claim.evidence
                or not all(e.resolved and e.kind == "external" and e.locator for e in claim.evidence)):
            continue
        if claim_id == "draft-draft-r9e1bc-01" and candidate_id != "full_beard":
            continue
        if claim_id == "draft-draft-r9e1bc-02" and (candidate_id != "classic_stubble" or not requested_beard_style):
            continue
        if claim_id == "draft-draft-r9e1bc-03" and beard_input.beard_present is not True:
            continue
        if claim_id == "draft-draft-r9e1bc-04" and candidate_id != "classic_stubble":
            continue
        additions.setdefault(dimension, []).append((item, claim))

    applied_items = {}
    updated = []
    for dim in dims:
        additions_for_dim = additions.get(dim.dimension, ())
        if not additions_for_dim:
            updated.append(dim)
            continue
        consumed_personal = list(dim.consumed_personal_fields)
        missing = list(dim.missing_personal_fields)
        consumed_knowledge = list(dim.consumed_knowledge_fields)
        evidence_notes = list(dim.evidence_notes)
        reasons = list(dim.reasons)
        for item, claim in additions_for_dim:
            applied_items[item.doc_id] = item
            if claim.claim_id == "draft-draft-r9e1bc-01":
                key = "appearance.beard.beard_coverage_pattern"
                if coverage.normalized_value is None:
                    missing.append(key)
                else:
                    consumed_personal.append(key)
            elif claim.claim_id == "draft-draft-r9e1bc-02":
                consumed_personal.append("request.requested_beard_style")
            elif claim.claim_id == "draft-draft-r9e1bc-03":
                minutes = beard_input.appearance_boundary.maintenance.available_daily_minutes
                key = "maintenance.available_daily_minutes"
                if minutes is None:
                    missing.append(key)
                else:
                    consumed_personal.append(key)
            consumed_knowledge.extend((f"{item.doc_id}.{claim.claim_id}.statement",
                                       f"{item.doc_id}.{claim.claim_id}.evidence"))
            evidence_notes.append(f"{item.doc_id}:{claim.claim_id}:draft_internal_only")
            reasons.append(f"Conditional draft guidance: {claim.statement}")
        updated.append(replace(dim,
            consumed_personal_fields=tuple(dict.fromkeys(consumed_personal)),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_knowledge)),
            missing_personal_fields=tuple(dict.fromkeys(missing)),
            evidence_notes=tuple(dict.fromkeys(evidence_notes)),
            reasons=tuple(dict.fromkeys(reasons))))
    return tuple(updated), tuple(applied_items.values())


def _classify_environment(
    *,
    is_synthetic: bool,
    combined_input: CombinedDecisionInput,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    policy_blockers: tuple[str, ...],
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
    """Preserve D2.3 Task B origin / authorization / customer_eligible separation."""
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
        usage_elig = bool(
            ffo_items
            and all(item.eligibility.eligible for item in ffo_items)
            and not policy_blockers
        )
        return (
            "ffo_corpus" if ffo_items else "operational_catalog",
            "isolated_test_only",
            "isolated_test_only_receipt",
            True,
            usage_elig,
            False,
            "isolated_test_only",
            "isolated_test_only_receipt",
        )
    usage_elig = bool(
        ffo_items
        and all(item.eligibility.eligible for item in ffo_items)
        and not policy_blockers
    )
    cust_elig = bool(
        ffo_items
        and all(item.eligibility.customer_eligible for item in ffo_items)
        and not policy_blockers
    )
    eval_mode = "authoritative" if (usage_elig and cust_elig) else "blocked_or_unavailable"
    auth_scope = (
        "authoritative_non_test"
        if any(
            item.eligibility.receipt_verified
            and "test_only_isolated_trust" not in item.eligibility.restrictions
            for item in ffo_items
        )
        else "none"
    )
    return (
        "ffo_corpus" if ffo_items else "operational_catalog",
        eval_mode,
        auth_scope,
        False,
        usage_elig,
        cust_elig,
        "real",
        "real_evaluation",
    )


def _overall_candidate_outcome(dims: Sequence[DimensionEvaluation], is_synthetic: bool) -> str:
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
    if UNKNOWN in statuses:
        return UNKNOWN
    if SUPPORTED_FEASIBLE in statuses or SUPPORTED_COMPATIBLE in statuses:
        return SUPPORTED_FEASIBLE
    return NOT_EVALUATED


# ---------------------------------------------------------------------------
# Public Pure-Domain Entry Point (Tasks B, P, U)
# ---------------------------------------------------------------------------


def evaluate_grooming_intelligence(
    combined_input: CombinedDecisionInput,
    *,
    knowledge_source: KnowledgeSource,
    journey: GroomingJourney = "beard",
    requested_beard_style: str = "",
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
    facial_queries: Sequence[FacialRelationshipQuery] | None = None,
    synthetic_constraints: Mapping[str, SyntheticGroomingConstraintSpec] | None = None,
    synthetic_facial_specs: Mapping[str, SyntheticFacialRelationshipSpec] | None = None,
    allow_authorized_k6_test_eval: bool = False,
) -> GroomingIntelligenceResult:
    """Evaluate D2.4 Beard and Grooming Intelligence without altering D1.4B legacy ranking."""
    legacy_result = evaluate_grooming_from_combined_input(
        combined_input,
        knowledge_source=knowledge_source,
        journey=journey,
        requested_beard_style=requested_beard_style,
        saved_look_records=saved_look_records,
    )
    beard_input = build_beard_grooming_input(
        combined_input,
        requested_beard_style=requested_beard_style,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
    )
    looks = [legacy_result.recommendation.top, *legacy_result.recommendation.alternatives]
    effective_queries = (
        tuple(facial_queries)
        if facial_queries is not None
        else tuple(
            FacialRelationshipQuery(
                relationship_category="face_beard_construction",
                target_facial_attribute="jawline_shape",
                candidate_id=look.id,
            )
            for look in looks
        )
    )
    facial_pilot_result = evaluate_facial_relationships_pilot(
        combined_input,
        queries=effective_queries,
        synthetic_specs=synthetic_facial_specs,
        allow_authorized_k6_test_eval=allow_authorized_k6_test_eval,
    )
    face_canonical = grooming_rules._face_shape(legacy_result.legacy_context.appearance)

    candidate_evals: list[GroomingCandidateEvaluation] = []
    fixtures_used: list[str] = []
    all_limitations: list[str] = list(legacy_result.limitations)
    all_blockers: list[str] = list(facial_pilot_result.policy_blockers)

    for look in looks:
        identity_mapping, ffo_items = _resolve_candidate_identity(
            look.id,
            combined_input.knowledge_result.items,
        )
        spec = (synthetic_constraints or {}).get(look.id)
        if spec is not None:
            fixtures_used.append(spec.fixture_id)

        candidate_facial_evals = tuple(
            ev
            for ev in facial_pilot_result.evaluations
            if ev.candidate_id in (look.id, None)
        )
        op_face = _evaluate_operational_face_shape(look.id, face_canonical)
        det_face = _compose_detailed_facial_dimension(look.id, candidate_facial_evals)
        cur_beard = _evaluate_current_beard_state(journey, beard_input)
        dens_dim = _evaluate_density_feasibility(
            look.id, journey, beard_input, identity_mapping, ffo_items, spec
        )
        cov_dim = _evaluate_coverage_and_connectedness(
            look.id, journey, beard_input, identity_mapping, ffo_items, spec
        )
        len_dim = _evaluate_length_and_construction(
            look.id, journey, beard_input, identity_mapping, ffo_items, spec
        )
        growth_dim = _evaluate_growth_related_feasibility(
            look.id, journey, beard_input, identity_mapping, ffo_items, spec
        )
        trans_dim = _evaluate_transformation_feasibility(
            look.id, journey, beard_input, len_dim, dens_dim, cov_dim, spec
        )
        maint_dim = _evaluate_maintenance_feasibility(look.id, beard_input, spec)
        pref_dim = _evaluate_explicit_preference_alignment(look.id, journey, beard_input)
        gen_dim = _evaluate_general_grooming_applicability(
            look.id, journey, identity_mapping, ffo_items, spec
        )
        ev_dim = _evaluate_evidence_and_uncertainty(journey, beard_input, ffo_items)

        dims = (
            op_face,
            det_face,
            cur_beard,
            dens_dim,
            cov_dim,
            len_dim,
            growth_dim,
            trans_dim,
            maint_dim,
            pref_dim,
            gen_dim,
            ev_dim,
        )
        dims, practical_rule_items = _apply_isolated_draft_grooming_guidance(
            combined_input, beard_input, look.id, requested_beard_style, dims
        )
        by_dimension = {dim.dimension: dim for dim in dims}
        (op_face, det_face, cur_beard, dens_dim, cov_dim, len_dim, growth_dim, trans_dim,
         maint_dim, pref_dim, gen_dim, ev_dim) = (
            by_dimension[dim.dimension]
            for dim in (op_face, det_face, cur_beard, dens_dim, cov_dim, len_dim,
                        growth_dim, trans_dim, maint_dim, pref_dim, gen_dim, ev_dim)
        )
        is_synthetic = spec is not None or any(d.is_synthetic for d in dims)

        missing_personal = tuple(
            dict.fromkeys(f for d in dims for f in d.missing_personal_fields)
        )
        missing_candidate = tuple(
            dict.fromkeys(f for d in dims for f in d.missing_candidate_fields)
        )
        policy_blockers = tuple(
            dict.fromkeys(p for d in dims for p in d.policy_blockers)
        )
        for p in policy_blockers:
            if p not in all_blockers:
                all_blockers.append(p)

        missing_map = {
            GAP_MISSING_PERSONAL_INFO: missing_personal,
            GAP_MISSING_CANDIDATE_CONSTRUCTION: missing_candidate,
            GAP_MISSING_APPLICABLE_PRINCIPLE: tuple(
                d.dimension for d in dims if d.status == UNSUPPORTED_KNOWLEDGE
            ),
            GAP_INELIGIBLE_EVIDENCE: tuple(
                d.dimension for d in dims if d.status == INELIGIBLE_KNOWLEDGE
            ),
            GAP_UNRESOLVED_POLICY: policy_blockers,
        }

        (
            knowledge_origin,
            evaluation_mode,
            authorization_scope,
            is_test_only,
            usage_elig,
            cust_elig,
            classification,
            synth_class,
        ) = _classify_environment(
            is_synthetic=is_synthetic,
            combined_input=combined_input,
            ffo_items=ffo_items,
            policy_blockers=policy_blockers,
        )

        consumed_personal = tuple(
            dict.fromkeys(f for d in dims for f in d.consumed_personal_fields)
        )
        consumed_knowledge = tuple(
            dict.fromkeys(f for d in dims for f in d.consumed_knowledge_fields)
        )
        resolved_used = {
            key: beard_input.fields[key].normalized_value
            for key in BEARD_ATTRIBUTE_FIELDS
            if f"appearance.beard.{key}" in consumed_personal
        }
        relevant_evidence = {
            key: {
                "status": beard_input.fields[key].status,
                "source": beard_input.fields[key].source,
                "confirmed_by_user": beard_input.fields[key].confirmed_by_user,
                "explicit_correction": beard_input.fields[key].explicit_correction,
                "confidence": beard_input.fields[key].confidence,
                "observation_timestamp": beard_input.fields[key].observation_timestamp,
            }
            for key in BEARD_ATTRIBUTE_FIELDS
        }
        conflict_freshness = {
            key: {
                "has_conflict": beard_input.fields[key].has_conflict,
                "is_stale": beard_input.fields[key].is_stale,
                "limitations": beard_input.fields[key].limitations,
            }
            for key in BEARD_ATTRIBUTE_FIELDS
        }

        trace = GroomingEvaluationTrace(
            decision_task=combined_input.decision_task,
            journey=journey,
            candidate_id=look.id,
            identity_mapping=identity_mapping,
            personal_field_refs=tuple(f"appearance.beard.{k}" for k in BEARD_ATTRIBUTE_FIELDS),
            resolved_values_used=resolved_used,
            relevant_evidence=relevant_evidence,
            conflict_and_freshness=conflict_freshness,
            candidate_construction_refs=tuple(
                item.doc_id or item.requested_concept for item in ffo_items
            ),
            applicable_rule_ids=tuple(
                dict.fromkeys((*[d.rule_id for d in dims if d.rule_id],
                               *[item.doc_id for item in practical_rule_items]))
            ),
            knowledge_docs_and_revisions=tuple(
                {
                    "doc_id": item.doc_id,
                    "doc_version": item.doc_version,
                    "lifecycle_status": item.lifecycle_status,
                }
                for item in (*ffo_items, *practical_rule_items)
            ),
            knowledge_eligibility=tuple(
                {
                    "eligible": item.eligibility.eligible,
                    "customer_eligible": item.eligibility.customer_eligible,
                    "rankable": item.eligibility.rankable,
                    "reason": item.eligibility.reason,
                    "restrictions": item.eligibility.restrictions,
                }
                for item in (*ffo_items, *practical_rule_items)
            ),
            dimension_outcomes={d.dimension: d.status for d in dims},
            missing_information=missing_map,
            policy_restrictions=policy_blockers,
            knowledge_origin=knowledge_origin,
            evaluation_mode=evaluation_mode,
            authorization_scope=authorization_scope,
            test_only=is_test_only,
            usage_eligible=usage_elig,
            customer_eligible=cust_elig,
            classification=classification,
            synthetic_classification=synth_class,
            is_synthetic_evaluation=is_synthetic,
            consumed_personal_fields=consumed_personal,
            consumed_knowledge_fields=consumed_knowledge,
            decision_influence={"score": False, "ranking": False, "explanation": False},
            score_influence=False,
            ranking_influence=False,
            explanation_influence=False,
            original_resolution_trace=combined_input.context_result.trace,
            knowledge_resolution_trace=combined_input.knowledge_result.trace,
        )

        candidate_evals.append(
            GroomingCandidateEvaluation(
                decision_task=combined_input.decision_task,
                journey=journey,
                candidate_id=look.id,
                identity_mapping=identity_mapping,
                beard_input=beard_input,
                facial_relationship_evaluations=candidate_facial_evals,
                operational_face_shape_compatibility=op_face,
                detailed_facial_relationship=det_face,
                current_beard_state=cur_beard,
                density_feasibility=dens_dim,
                coverage_and_connectedness_feasibility=cov_dim,
                length_and_construction_feasibility=len_dim,
                growth_related_feasibility=growth_dim,
                transformation_feasibility=trans_dim,
                maintenance_feasibility=maint_dim,
                explicit_preference_alignment=pref_dim,
                general_grooming_applicability=gen_dim,
                evidence_and_uncertainty=ev_dim,
                knowledge_eligibility=tuple(item.eligibility for item in ffo_items),
                missing_information=missing_map,
                evaluation_limitations=tuple(
                    dict.fromkeys((*identity_mapping.limitations, *combined_input.limitations))
                ),
                unresolved_policy_dependencies=policy_blockers,
                overall_outcome=_overall_candidate_outcome(dims, is_synthetic),
                knowledge_origin=knowledge_origin,
                evaluation_mode=evaluation_mode,
                authorization_scope=authorization_scope,
                test_only=is_test_only,
                usage_eligible=usage_elig,
                customer_eligible=cust_elig,
                is_synthetic_evaluation=is_synthetic,
                synthetic_classification=synth_class,
                trace=trace,
            )
        )

    return GroomingIntelligenceResult(
        decision_task=combined_input.decision_task,
        journey=journey,
        beard_input=beard_input,
        facial_input=facial_pilot_result.facial_input,
        legacy_consumer_result=legacy_result,
        facial_pilot_result=facial_pilot_result,
        candidate_evaluations=tuple(candidate_evals),
        synthetic_fixtures_used=tuple(dict.fromkeys(fixtures_used)),
        limitations=tuple(dict.fromkeys(all_limitations)),
        policy_blockers=tuple(all_blockers),
        is_synthetic_evaluation=any(e.is_synthetic_evaluation for e in candidate_evals),
    )
