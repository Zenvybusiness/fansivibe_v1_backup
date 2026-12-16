"""Pure-Domain Hairstyle Intelligence, Construction Feasibility & Appearance Evaluation (Module 4 — D2.3).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Composes:
- D1 `DecisionContext`, `ContextBuildResult`, `KnowledgeResolver`, `CombinedDecisionInput`.
- D1.4A `HairstyleConsumerResult` (`evaluate_hairstyle_from_combined_input`) — exact parity preserved.
- D2.1 `AppearanceResolvedInputBoundary`, `DimensionEvaluation`, 11 statuses, 5 gap categories.
- D2.2 `FacialEvaluationInputBoundary`, `FacialRelationshipEvaluation`, `evaluate_facial_relationships_pilot`.

Guardrails:
- Never invents professional hairstyle construction rules, minimum lengths,
  texture/density thresholds, styling durations, or growth timelines.
- Never infers texture from color, density from hair type, exact cm length
  from categorical length, or growth capability from current length.
- Preserves `cowlick_present=True` vs `False` vs `None` and `available_daily_minutes=0`
  without candidate demand.
- Separates knowledge origin, evaluation mode, authorization scope, test-only status,
  usage eligibility, customer eligibility, and decision influence (`score=False`,
  `ranking=False`, `explanation=False`).
- Never introduces a unified numerical hairstyle suitability score or modifies
  legacy `_BOOSTS` ranking.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services import analysis_rules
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

HAIR_ATTRIBUTE_FIELDS: tuple[str, ...] = (
    "hair_type",
    "hair_texture",
    "hair_density",
    "hair_length_category",
    "hair_length_cm",
    "hair_color",
    "hairline_boundary_shape",
    "hair_coverage_pattern",
    "hair_growth_direction",
    "cowlick_present",
    "current_hairstyle_id",
)

HAIR_POLICY_SCOPE: Mapping[str, str] = {
    "APP-01": "True forehead and hairline extraction unsupported; G1 descriptors are manual only.",
    "APP-04": "Detailed facial geometry scoring/ranking deferred pending calibration & approval.",
    "APP-05": "Automated hair attribute extraction from images is unsupported; manual/observed only.",
    "APP-07": "Hair construction suitability scoring/ranking deferred pending catalog & K4 readiness.",
    "POL-15": "Structured goal precedence and consumption remain open/inactive.",
    "POL-18": "Cross-feature context & maintenance precedence remain open/inactive.",
    "POL-19": "Negative preference enforcement & alias expansion remain partial/inactive.",
}


# ---------------------------------------------------------------------------
# Resolved Hair Information Boundary (Task D)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HairFieldState:
    """Resolved personal hair attribute state preserving evidence and uncertainty."""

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
class HairEvaluationInputBoundary:
    """Read-only projection of resolved D1 hair, preference, and goal inputs."""

    fields: Mapping[str, HairFieldState]
    appearance_boundary: AppearanceResolvedInputBoundary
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


def _lookup_hair_evidence(
    boundary: AppearanceResolvedInputBoundary, key: str
) -> AttributeEvidenceSnapshot | None:
    return (
        boundary.attribute_evidence.get(key)
        or boundary.attribute_evidence.get(f"hair.{key}")
        or boundary.attribute_evidence.get(f"appearance.hair.{key}")
        or boundary.attribute_evidence.get(f"face.{key}")
        or boundary.attribute_evidence.get(f"appearance.face.{key}")
    )


def _lookup_hair_trace(resolution_trace: ResolutionTrace | None, key: str) -> Any:
    if resolution_trace is None:
        return None
    return (
        resolution_trace.fields.get(key)
        or resolution_trace.fields.get(f"hair.{key}")
        or resolution_trace.fields.get(f"appearance.hair.{key}")
        or resolution_trace.fields.get(f"face.{key}")
        or resolution_trace.fields.get(f"appearance.face.{key}")
    )


def _normalize_hair_value(key: str, val: Any) -> Any:
    if val is None:
        return None
    if key == "cowlick_present":
        return bool(val)
    if key == "hair_length_cm":
        return float(val)
    if isinstance(val, str):
        return val.strip().lower()
    return val


def build_hair_evaluation_input(
    combined_input: CombinedDecisionInput,
    *,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
) -> HairEvaluationInputBoundary:
    """Project `CombinedDecisionInput` into a read-only hair evaluation boundary."""
    ctx = combined_input.context_result.context
    resolution_trace = combined_input.context_result.trace
    boundary = build_appearance_input_boundary(
        ctx,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
    )

    states: dict[str, HairFieldState] = {}
    for key in HAIR_ATTRIBUTE_FIELDS:
        val = getattr(boundary, key)
        norm = _normalize_hair_value(key, val)
        ev = _lookup_hair_evidence(boundary, key)
        tr = _lookup_hair_trace(resolution_trace, key)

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
            or f"hair.{key}" in boundary.explicit_corrections
            or f"appearance.hair.{key}" in boundary.explicit_corrections
            or f"face.{key}" in boundary.explicit_corrections
            or f"appearance.face.{key}" in boundary.explicit_corrections
        )
        confirmed = bool(
            (ev is not None and ev.confirmed_by_user)
            or (tr is not None and getattr(tr, "confirmed_by_user", False))
        )
        source = (
            (ev.source or "unknown")
            if ev is not None
            else (getattr(tr, "selected_source", "unknown") if tr is not None else "unknown")
        )
        confidence = ev.confidence if ev is not None else None
        obs_ts = (
            str(ev.observed_at) if ev is not None and ev.observed_at is not None else None
        )
        limitations = ev.limitations if ev is not None else ()
        status = ev.status if ev is not None else ("unknown" if val is None else "estimated")
        is_missing = val is None

        states[key] = HairFieldState(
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

    hair_goals_list: list[dict[str, Any]] = []
    for g in (ctx.goals.structured_goals or ()):
        if isinstance(g, Mapping):
            cat = g.get("category")
            if cat in ("hair", "hairstyle", None):
                hair_goals_list.append(dict(g))
        else:
            cat = getattr(g, "category", None)
            if cat in ("hair", "hairstyle", None):
                hair_goals_list.append(
                    {
                        "category": cat,
                        "desiredOutcome": getattr(g, "desired_outcome", None),
                        "desiredChanges": getattr(g, "desired_changes", None),
                        "preserveCharacteristics": getattr(g, "preserve_characteristics", None),
                    }
                )
    hair_goals = tuple(hair_goals_list)
    desired_changes = tuple(
        str(g["desiredChanges"])
        for g in hair_goals
        if g.get("desiredChanges")
    )
    preserve_chars = tuple(
        str(g["preserveCharacteristics"])
        for g in hair_goals
        if g.get("preserveCharacteristics")
    )

    return HairEvaluationInputBoundary(
        fields=states,
        appearance_boundary=boundary,
        structured_goals=hair_goals,
        desired_changes=desired_changes,
        preserve_characteristics=preserve_chars,
        learning_enabled=ctx.history_learning.learning_controls.enabled,
        attribute_evidence=boundary.attribute_evidence,
        explicit_corrections=boundary.explicit_corrections,
    )


# ---------------------------------------------------------------------------
# Identity & Synthetic Fixture Contracts (Tasks F, Q)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HairstyleIdentityMapping:
    """Distinguishes exact canonical, operational, related, unmapped, and ambiguous."""

    candidate_id: str
    resolution_kind: str
    mapping_kind: str
    canonical_id: str | None = None
    operational_code: str | None = None
    exact_construction_equivalent: bool = False
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class SyntheticHairstyleConstraintSpec:
    """Strictly isolated synthetic fixture for D2.3 mechanism verification.

    Never represents real professional advice or authoritative FFO rules.
    """

    fixture_id: str
    candidate_id: str
    allowed_textures: tuple[str, ...] = ()
    allowed_densities: tuple[str, ...] = ()
    min_length_cm: float | None = None
    regional_length_requirements: Mapping[str, float] = field(default_factory=dict)
    required_volume: str | None = None
    incompatible_cowlick: bool | None = None
    allowed_growth_directions: tuple[str, ...] = ()
    allowed_hairlines: tuple[str, ...] = ()
    required_daily_minutes: int | None = None
    requires_app_policy: str | None = None
    requires_pol_policy: str | None = None
    description: str = ""
    is_synthetic_fixture: Literal[True] = True

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "regional_length_requirements",
            _freeze_value(self.regional_length_requirements),
        )


# ---------------------------------------------------------------------------
# Trace & Combined Hairstyle Evaluation Contracts (Tasks O, S)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HairstyleEvaluationTrace:
    """Structured D2.3 trace preserving origin, authorization, reads, and effects."""

    decision_task: str
    candidate_id: str
    identity_mapping: HairstyleIdentityMapping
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
    score_influence: Literal[False]
    ranking_influence: Literal[False]
    explanation_influence: Literal[False]
    original_resolution_trace: ResolutionTrace
    knowledge_resolution_trace: tuple[KnowledgeResolutionTraceEntry, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "resolved_values_used", _freeze_value(self.resolved_values_used)
        )
        object.__setattr__(
            self, "relevant_evidence", _freeze_value(self.relevant_evidence)
        )
        object.__setattr__(
            self, "conflict_and_freshness", _freeze_value(self.conflict_and_freshness)
        )
        object.__setattr__(
            self, "dimension_outcomes", _freeze_value(self.dimension_outcomes)
        )
        object.__setattr__(
            self, "missing_information", _freeze_value(self.missing_information)
        )
        object.__setattr__(
            self, "decision_influence", _freeze_value(self.decision_influence)
        )


@dataclass(frozen=True)
class HairstyleCandidateEvaluation:
    """Combined 10-dimension pure-domain hairstyle evaluation without scoring."""

    decision_task: str
    candidate_id: str
    identity_mapping: HairstyleIdentityMapping
    hair_input: HairEvaluationInputBoundary
    facial_relationship_evaluations: tuple[FacialRelationshipEvaluation, ...]
    operational_face_shape_compatibility: DimensionEvaluation
    detailed_facial_relationship: DimensionEvaluation
    texture_feasibility: DimensionEvaluation
    density_and_volume_feasibility: DimensionEvaluation
    length_construction_feasibility: DimensionEvaluation
    hairline_and_growth_feasibility: DimensionEvaluation
    transformation_feasibility: DimensionEvaluation
    maintenance_feasibility: DimensionEvaluation
    preference_alignment: DimensionEvaluation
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
    trace: HairstyleEvaluationTrace

    def __post_init__(self) -> None:
        if self.overall_outcome not in VALID_DIMENSION_STATUSES:
            raise ValueError(f"Unsupported outcome: {self.overall_outcome!r}")
        object.__setattr__(
            self, "missing_information", _freeze_value(self.missing_information)
        )


@dataclass(frozen=True)
class HairstyleIntelligenceResult:
    """Combined D2.3 internal hairstyle intelligence result preserving D1.4A parity."""

    decision_task: str
    hair_input: HairEvaluationInputBoundary
    facial_input: FacialEvaluationInputBoundary
    legacy_consumer_result: HairstyleConsumerResult
    facial_pilot_result: FacialEvaluationPilotResult
    candidate_evaluations: tuple[HairstyleCandidateEvaluation, ...]
    synthetic_fixtures_used: tuple[str, ...]
    limitations: tuple[str, ...]
    policy_blockers: tuple[str, ...]
    is_synthetic_evaluation: bool


# ---------------------------------------------------------------------------
# Pure-Domain Evaluation Helpers (Tasks F..O)
# ---------------------------------------------------------------------------


def _resolve_candidate_identity(
    candidate_id: str,
    knowledge_items: tuple[ResolvedKnowledgeItem, ...],
) -> tuple[HairstyleIdentityMapping, tuple[ResolvedKnowledgeItem, ...]]:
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
            HairstyleIdentityMapping(
                candidate_id=candidate_id,
                resolution_kind="unmapped_or_unknown",
                mapping_kind="unknown",
                operational_code=candidate_id if not candidate_id.startswith("hair-") else None,
                canonical_id=candidate_id if candidate_id.startswith("hair-") else None,
                exact_construction_equivalent=False,
                limitations=("No resolved FFO identity mapping for candidate.",),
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
        HairstyleIdentityMapping(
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
            rule_id="analysis_rules._BOOSTS",
            missing_personal_fields=("appearance.face.face_shape",),
            reasons=("Face shape is unknown; legacy face-shape compatibility cannot be determined.",),
        )
    boost = analysis_rules._BOOSTS.get(candidate_id, {}).get(face_shape)
    if boost is not None:
        return DimensionEvaluation(
            dimension="operational_face_shape_compatibility",
            status=SUPPORTED_COMPATIBLE,
            rule_id=f"analysis_rules._BOOSTS[{candidate_id!r}][{face_shape!r}]",
            consumed_personal_fields=("appearance.face.face_shape",),
            consumed_knowledge_fields=("catalog.bestFor",),
            reasons=(
                f"Legacy face-shape boost (+{boost:.2f}) supports operational compatibility "
                f"for face_shape={face_shape!r}; does not establish construction feasibility.",
            ),
        )
    return DimensionEvaluation(
        dimension="operational_face_shape_compatibility",
        status=NOT_EVALUATED,
        rule_id="analysis_rules._BOOSTS",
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
    identity_mapping: HairstyleIdentityMapping,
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


def _evaluate_texture_feasibility(
    candidate_id: str,
    hair_input: HairEvaluationInputBoundary,
    identity_mapping: HairstyleIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticHairstyleConstraintSpec | None,
) -> DimensionEvaluation:
    field_state = hair_input.fields["hair_texture"]
    if field_state.has_conflict:
        return DimensionEvaluation(
            dimension="texture_feasibility",
            status=CONFLICTING_INFORMATION,
            is_synthetic=spec is not None,
            rule_id="evidence:conflict",
            reasons=("Conflicting observations preserved for hair_texture.",),
        )
    if spec is None or not spec.allowed_textures:
        return _ffo_eligibility_gate_dimension(
            dimension="texture_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="candidate_texture_requirements",
        )
    if field_state.is_missing:
        return DimensionEvaluation(
            dimension="texture_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            missing_personal_fields=("appearance.hair.hair_texture",),
            reasons=("Personal hair_texture is unknown; missing texture is not incompatibility.",),
        )
    allowed = tuple(t.lower() for t in spec.allowed_textures)
    if field_state.normalized_value in allowed:
        return DimensionEvaluation(
            dimension="texture_feasibility",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            consumed_personal_fields=("appearance.hair.hair_texture",),
            consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.allowed_textures",),
            reasons=(
                f"hair_texture={field_state.normalized_value!r} satisfies synthetic fixture.",
            ),
        )
    return DimensionEvaluation(
        dimension="texture_feasibility",
        status=SUPPORTED_CONSTRAINT,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}",
        consumed_personal_fields=("appearance.hair.hair_texture",),
        consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.allowed_textures",),
        reasons=(
            f"hair_texture={field_state.normalized_value!r} differs from synthetic "
            f"allowed_textures={allowed}; styling transformation not assumed.",
        ),
    )


def _evaluate_density_and_volume_feasibility(
    candidate_id: str,
    hair_input: HairEvaluationInputBoundary,
    identity_mapping: HairstyleIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticHairstyleConstraintSpec | None,
) -> DimensionEvaluation:
    density_state = hair_input.fields["hair_density"]
    if density_state.has_conflict:
        return DimensionEvaluation(
            dimension="density_and_volume_feasibility",
            status=CONFLICTING_INFORMATION,
            is_synthetic=spec is not None,
            rule_id="evidence:conflict",
            reasons=("Conflicting observations preserved for hair_density.",),
        )
    if spec is None or (not spec.allowed_densities and spec.required_volume is None):
        return _ffo_eligibility_gate_dimension(
            dimension="density_and_volume_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="candidate_density_and_volume_requirements",
        )
    if spec.required_volume is not None and not spec.allowed_densities:
        return DimensionEvaluation(
            dimension="density_and_volume_feasibility",
            status=UNSUPPORTED_KNOWLEDGE,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            missing_candidate_fields=("achievable_volume_mapping",),
            reasons=(
                f"Candidate visual volume '{spec.required_volume}' cannot be inferred from "
                "natural hair_density alone without supported styling-volume knowledge.",
            ),
        )
    if density_state.is_missing:
        return DimensionEvaluation(
            dimension="density_and_volume_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            missing_personal_fields=("appearance.hair.hair_density",),
            reasons=("Personal hair_density is unknown.",),
        )
    allowed = tuple(d.lower() for d in spec.allowed_densities)
    if density_state.normalized_value in allowed:
        return DimensionEvaluation(
            dimension="density_and_volume_feasibility",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            consumed_personal_fields=("appearance.hair.hair_density",),
            consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.allowed_densities",),
            reasons=(
                f"hair_density={density_state.normalized_value!r} satisfies synthetic fixture.",
            ),
        )
    return DimensionEvaluation(
        dimension="density_and_volume_feasibility",
        status=SUPPORTED_CONSTRAINT,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}",
        consumed_personal_fields=("appearance.hair.hair_density",),
        consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.allowed_densities",),
        reasons=(
            f"hair_density={density_state.normalized_value!r} is outside synthetic "
            f"allowed_densities={allowed}.",
        ),
    )


def _evaluate_length_construction_feasibility(
    candidate_id: str,
    hair_input: HairEvaluationInputBoundary,
    identity_mapping: HairstyleIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticHairstyleConstraintSpec | None,
) -> DimensionEvaluation:
    length_cm_state = hair_input.fields["hair_length_cm"]
    if length_cm_state.has_conflict:
        return DimensionEvaluation(
            dimension="length_construction_feasibility",
            status=CONFLICTING_INFORMATION,
            is_synthetic=spec is not None,
            rule_id="evidence:conflict",
            reasons=("Conflicting observations preserved for hair_length_cm.",),
        )
    if spec is None or (spec.min_length_cm is None and not spec.regional_length_requirements):
        return _ffo_eligibility_gate_dimension(
            dimension="length_construction_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="candidate_length_requirements",
        )
    if spec.regional_length_requirements:
        return DimensionEvaluation(
            dimension="length_construction_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            consumed_personal_fields=(
                ("appearance.hair.hair_length_cm",) if not length_cm_state.is_missing else ()
            ),
            missing_personal_fields=("appearance.hair.regional_lengths",),
            reasons=(
                "Candidate specifies regional length requirements "
                f"({dict(spec.regional_length_requirements)}); a single general hair_length_cm "
                "value is insufficient and regional measurements are not fabricated.",
            ),
        )
    if length_cm_state.is_missing:
        return DimensionEvaluation(
            dimension="length_construction_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            missing_personal_fields=("appearance.hair.hair_length_cm",),
            reasons=(
                "hair_length_cm is unknown; categorical hair_length_category is not converted "
                "into an exact centimeter measurement.",
            ),
        )
    if float(length_cm_state.normalized_value) < float(spec.min_length_cm):
        return DimensionEvaluation(
            dimension="length_construction_feasibility",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}",
            consumed_personal_fields=("appearance.hair.hair_length_cm",),
            consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.min_length_cm",),
            reasons=(
                f"Current hair_length_cm={length_cm_state.normalized_value} is below synthetic "
                f"minimum {spec.min_length_cm} cm (immediate constraint only; not permanent impossibility).",
            ),
        )
    return DimensionEvaluation(
        dimension="length_construction_feasibility",
        status=SUPPORTED_FEASIBLE,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}",
        consumed_personal_fields=("appearance.hair.hair_length_cm",),
        consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.min_length_cm",),
        reasons=(
            f"Current hair_length_cm={length_cm_state.normalized_value} meets synthetic "
            f"minimum {spec.min_length_cm} cm.",
        ),
    )


def _evaluate_hairline_and_growth_feasibility(
    candidate_id: str,
    hair_input: HairEvaluationInputBoundary,
    identity_mapping: HairstyleIdentityMapping,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticHairstyleConstraintSpec | None,
) -> DimensionEvaluation:
    cowlick_state = hair_input.fields["cowlick_present"]
    growth_state = hair_input.fields["hair_growth_direction"]
    hairline_state = hair_input.fields["hairline_boundary_shape"]

    if any(s.has_conflict for s in (cowlick_state, growth_state, hairline_state)):
        return DimensionEvaluation(
            dimension="hairline_and_growth_feasibility",
            status=CONFLICTING_INFORMATION,
            is_synthetic=spec is not None,
            rule_id="evidence:conflict",
            reasons=("Conflicting observations preserved for hairline/growth/cowlick.",),
        )
    if spec is None or (
        spec.incompatible_cowlick is None
        and not spec.allowed_growth_directions
        and not spec.allowed_hairlines
    ):
        return _ffo_eligibility_gate_dimension(
            dimension="hairline_and_growth_feasibility",
            candidate_id=candidate_id,
            identity_mapping=identity_mapping,
            ffo_items=ffo_items,
            missing_candidate_field="candidate_hairline_and_growth_requirements",
            policy_blockers=("APP-05", "APP-07"),
        )

    consumed: list[str] = []
    missing: list[str] = []
    constraints: list[str] = []

    if spec.incompatible_cowlick is not None:
        if cowlick_state.is_missing:
            missing.append("appearance.hair.cowlick_present")
        else:
            consumed.append("appearance.hair.cowlick_present")
            if bool(cowlick_state.normalized_value) is bool(spec.incompatible_cowlick):
                constraints.append(
                    f"cowlick_present={cowlick_state.normalized_value} triggers synthetic constraint."
                )

    if spec.allowed_growth_directions:
        if growth_state.is_missing:
            missing.append("appearance.hair.hair_growth_direction")
        else:
            consumed.append("appearance.hair.hair_growth_direction")
            if growth_state.normalized_value not in tuple(
                g.lower() for g in spec.allowed_growth_directions
            ):
                constraints.append(
                    f"hair_growth_direction={growth_state.normalized_value!r} outside synthetic fixture."
                )

    if spec.allowed_hairlines:
        if hairline_state.is_missing:
            missing.append("appearance.face.hairline_boundary_shape")
        else:
            consumed.append("appearance.face.hairline_boundary_shape")
            if hairline_state.normalized_value not in tuple(
                h.lower() for h in spec.allowed_hairlines
            ):
                constraints.append(
                    f"hairline_boundary_shape={hairline_state.normalized_value!r} outside synthetic fixture."
                )

    if constraints:
        status = SUPPORTED_CONSTRAINT
        reason = "; ".join(constraints)
    elif missing:
        status = UNKNOWN
        reason = "Required hairline/growth/cowlick observation is missing/unknown."
    else:
        status = SUPPORTED_FEASIBLE
        reason = "Hairline, growth direction, and cowlick state satisfy synthetic fixture."

    return DimensionEvaluation(
        dimension="hairline_and_growth_feasibility",
        status=status,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}",
        consumed_personal_fields=tuple(consumed),
        consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.hairline_growth",),
        missing_personal_fields=tuple(missing),
        reasons=(reason,),
    )


def _evaluate_transformation_feasibility(
    candidate_id: str,
    hair_input: HairEvaluationInputBoundary,
    length_dim: DimensionEvaluation,
    texture_dim: DimensionEvaluation,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    spec: SyntheticHairstyleConstraintSpec | None,
) -> DimensionEvaluation:
    current_style = hair_input.fields["current_hairstyle_id"]
    if spec is None:
        if ffo_items and any(
            not i.eligibility.eligible or not i.eligibility.customer_eligible for i in ffo_items
        ):
            return DimensionEvaluation(
                dimension="transformation_feasibility",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id="ffo:eligibility_gate",
                missing_candidate_fields=("eligible_transformation_rule",),
                reasons=("Transformation knowledge is draft/ineligible.",),
            )
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=UNSUPPORTED_KNOWLEDGE,
            rule_id="catalog:no_transformation_rule",
            missing_candidate_fields=("candidate_transformation_requirements",),
            reasons=(
                f"No eligible transformation rule exists for current={current_style.normalized_value!r} "
                f"-> desired={candidate_id!r}.",
            ),
        )

    if length_dim.status == SUPPORTED_CONSTRAINT or texture_dim.status == SUPPORTED_CONSTRAINT:
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:transformation",
            consumed_personal_fields=(
                ("appearance.hair.current_hairstyle_id",)
                if not current_style.is_missing
                else ()
            ),
            reasons=(
                "Current hair state has a synthetic construction constraint; future "
                "transformation feasibility (growth duration, styling/cut reachability) is unknown.",
            ),
        )
    if current_style.is_missing:
        return DimensionEvaluation(
            dimension="transformation_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:transformation",
            missing_personal_fields=("appearance.hair.current_hairstyle_id",),
            reasons=("current_hairstyle_id is unknown; transformation delta cannot be established.",),
        )
    return DimensionEvaluation(
        dimension="transformation_feasibility",
        status=NOT_EVALUATED,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:transformation",
        consumed_personal_fields=("appearance.hair.current_hairstyle_id",),
        reasons=(
            f"No transformation constraint triggered from current={current_style.normalized_value!r} "
            f"to '{candidate_id}'; haircut is not assumed.",
        ),
    )


def _evaluate_maintenance_feasibility(
    candidate_id: str,
    hair_input: HairEvaluationInputBoundary,
    spec: SyntheticHairstyleConstraintSpec | None,
) -> DimensionEvaluation:
    daily_mins = hair_input.appearance_boundary.maintenance.available_daily_minutes
    req_mins = spec.required_daily_minutes if spec is not None else None

    if req_mins is None:
        return DimensionEvaluation(
            dimension="maintenance_feasibility",
            status=POLICY_BLOCKED,
            is_synthetic=False,
            rule_id="policy:POL-18",
            missing_candidate_fields=("required_daily_minutes",),
            policy_blockers=("POL-18",),
            reasons=(
                "Candidate maintenance duration is not numerically defined in authorized FFO "
                "knowledge, and POL-18 is inactive; zero styling time is never treated as "
                "incompatible without an applicable candidate demand.",
            ),
        )
    if daily_mins is None:
        return DimensionEvaluation(
            dimension="maintenance_feasibility",
            status=UNKNOWN,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:maintenance",
            missing_personal_fields=("lifestyle.available_daily_minutes",),
            reasons=("User available_daily_minutes is unknown.",),
        )
    if daily_mins < req_mins:
        return DimensionEvaluation(
            dimension="maintenance_feasibility",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=True,
            rule_id=f"synthetic:{spec.fixture_id}:maintenance",
            consumed_personal_fields=("lifestyle.available_daily_minutes",),
            consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.required_daily_minutes",),
            reasons=(
                f"available_daily_minutes={daily_mins} is below synthetic demand "
                f"required_daily_minutes={req_mins}.",
            ),
        )
    return DimensionEvaluation(
        dimension="maintenance_feasibility",
        status=SUPPORTED_FEASIBLE,
        is_synthetic=True,
        rule_id=f"synthetic:{spec.fixture_id}:maintenance",
        consumed_personal_fields=("lifestyle.available_daily_minutes",),
        consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}.required_daily_minutes",),
        reasons=(
            f"available_daily_minutes={daily_mins} satisfies synthetic demand "
            f"required_daily_minutes={req_mins}.",
        ),
    )


def _evaluate_preference_alignment(
    candidate_id: str,
    hair_input: HairEvaluationInputBoundary,
) -> DimensionEvaluation:
    boundary = hair_input.appearance_boundary
    if candidate_id in boundary.excluded_look_ids:
        return DimensionEvaluation(
            dimension="preference_alignment",
            status=SUPPORTED_INCOMPATIBLE,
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
            reasons=(
                f"Candidate '{candidate_id}' is explicitly preferred by user; "
                "preference does not establish physical feasibility.",
            ),
        )
    if hair_input.structured_goals:
        return DimensionEvaluation(
            dimension="preference_alignment",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-15",
            policy_blockers=("POL-15",),
            reasons=(
                "Broader structured goal alignment is preserved at boundary but blocked on POL-15.",
            ),
        )
    return DimensionEvaluation(
        dimension="preference_alignment",
        status=NOT_EVALUATED,
        rule_id="preferences:neutral",
        reasons=(f"No explicit preference or exclusion recorded for '{candidate_id}'.",),
    )


def _evaluate_evidence_and_uncertainty(
    hair_input: HairEvaluationInputBoundary,
) -> DimensionEvaluation:
    conflicts: list[str] = []
    missing: list[str] = []
    stale: list[str] = []
    present: list[str] = []
    for key, st in hair_input.fields.items():
        ref = f"appearance.hair.{key}"
        if st.has_conflict:
            conflicts.append(ref)
        if st.is_stale:
            stale.append(ref)
        if st.is_missing:
            missing.append(ref)
        else:
            present.append(ref)
    if conflicts:
        status = CONFLICTING_INFORMATION
        reason = f"Conflicting observations preserved for: {', '.join(conflicts)}."
    elif missing and not present:
        status = UNKNOWN
        reason = "All hair attributes are missing/unknown."
    elif stale or missing:
        status = CONDITIONAL_FEASIBILITY
        reason = (
            f"Present fields ({len(present)}), missing fields ({len(missing)}), "
            f"stale fields ({len(stale)})."
        )
    else:
        status = SUPPORTED_FEASIBLE
        reason = "All 11 hair attributes resolved without conflicts or staleness."
    return DimensionEvaluation(
        dimension="evidence_and_uncertainty",
        status=status,
        missing_personal_fields=tuple(missing),
        evidence_notes=tuple(f"stale:{s}" for s in stale),
        reasons=(reason,),
    )


def _classify_environment(
    *,
    is_synthetic: bool,
    combined_input: CombinedDecisionInput,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    policy_blockers: tuple[str, ...],
) -> tuple[str, str, str, bool, bool, bool, Literal["real", "isolated_test_only", "synthetic"], Literal["real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"]]:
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
# Public Pure-Domain Entry Point (Tasks C, O, U)
# ---------------------------------------------------------------------------


def evaluate_hairstyle_intelligence(
    combined_input: CombinedDecisionInput,
    *,
    knowledge_source: KnowledgeSource,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
    facial_queries: Sequence[FacialRelationshipQuery] | None = None,
    synthetic_constraints: Mapping[str, SyntheticHairstyleConstraintSpec] | None = None,
    synthetic_facial_specs: Mapping[str, SyntheticFacialRelationshipSpec] | None = None,
    allow_authorized_k6_test_eval: bool = False,
) -> HairstyleIntelligenceResult:
    """Evaluate D2.3 Hairstyle Intelligence without altering D1.4A legacy ranking."""
    legacy_result = evaluate_hairstyle_from_combined_input(
        combined_input,
        knowledge_source=knowledge_source,
        saved_look_records=saved_look_records,
    )
    hair_input = build_hair_evaluation_input(
        combined_input,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
    )

    looks = [legacy_result.recommendation.top, *legacy_result.recommendation.alternatives]
    effective_facial_queries = (
        tuple(facial_queries)
        if facial_queries is not None
        else tuple(
            FacialRelationshipQuery(
                relationship_category="face_hairstyle_construction",
                candidate_id=look.id,
                target_facial_attribute="forehead_height_category",
                rule_id="rule-hair-fringe-brow-coverage",
                requires_app_policies=("APP-01", "APP-04"),
            )
            for look in looks
        )
    )
    facial_pilot_result = evaluate_facial_relationships_pilot(
        combined_input,
        queries=effective_facial_queries,
        synthetic_specs=synthetic_facial_specs,
        allow_authorized_k6_test_eval=allow_authorized_k6_test_eval,
    )

    face_canonical = analysis_rules._face_shape(legacy_result.legacy_context.appearance)
    candidate_evals: list[HairstyleCandidateEvaluation] = []
    fixtures_used: list[str] = []
    all_blockers: list[str] = list(facial_pilot_result.policy_blockers)
    all_limitations: list[str] = list(legacy_result.limitations)

    for look in looks:
        spec = (synthetic_constraints or {}).get(look.id)
        if spec is not None:
            fixtures_used.append(spec.fixture_id)

        identity_mapping, ffo_items = _resolve_candidate_identity(
            look.id, combined_input.knowledge_result.items
        )
        candidate_facial_evals = tuple(
            ev
            for ev in facial_pilot_result.evaluations
            if ev.candidate_id == look.id
        )

        op_face = _evaluate_operational_face_shape(look.id, face_canonical)
        det_face = _compose_detailed_facial_dimension(look.id, candidate_facial_evals)
        texture_dim = _evaluate_texture_feasibility(
            look.id, hair_input, identity_mapping, ffo_items, spec
        )
        density_dim = _evaluate_density_and_volume_feasibility(
            look.id, hair_input, identity_mapping, ffo_items, spec
        )
        length_dim = _evaluate_length_construction_feasibility(
            look.id, hair_input, identity_mapping, ffo_items, spec
        )
        hairline_dim = _evaluate_hairline_and_growth_feasibility(
            look.id, hair_input, identity_mapping, ffo_items, spec
        )
        transform_dim = _evaluate_transformation_feasibility(
            look.id, hair_input, length_dim, texture_dim, ffo_items, spec
        )
        maint_dim = _evaluate_maintenance_feasibility(look.id, hair_input, spec)
        pref_dim = _evaluate_preference_alignment(look.id, hair_input)
        ev_dim = _evaluate_evidence_and_uncertainty(hair_input)

        dims = (
            op_face,
            det_face,
            texture_dim,
            density_dim,
            length_dim,
            hairline_dim,
            transform_dim,
            maint_dim,
            pref_dim,
            ev_dim,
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
            key: hair_input.fields[key].normalized_value
            for key in HAIR_ATTRIBUTE_FIELDS
            if f"appearance.hair.{key}" in consumed_personal
            or f"appearance.face.{key}" in consumed_personal
        }
        relevant_evidence = {
            key: {
                "status": hair_input.fields[key].status,
                "source": hair_input.fields[key].source,
                "confirmed_by_user": hair_input.fields[key].confirmed_by_user,
                "explicit_correction": hair_input.fields[key].explicit_correction,
                "confidence": hair_input.fields[key].confidence,
                "observation_timestamp": hair_input.fields[key].observation_timestamp,
            }
            for key in HAIR_ATTRIBUTE_FIELDS
        }
        conflict_freshness = {
            key: {
                "has_conflict": hair_input.fields[key].has_conflict,
                "is_stale": hair_input.fields[key].is_stale,
                "limitations": hair_input.fields[key].limitations,
            }
            for key in HAIR_ATTRIBUTE_FIELDS
        }

        trace = HairstyleEvaluationTrace(
            decision_task=combined_input.decision_task,
            candidate_id=look.id,
            identity_mapping=identity_mapping,
            personal_field_refs=tuple(f"appearance.hair.{k}" for k in HAIR_ATTRIBUTE_FIELDS),
            resolved_values_used=resolved_used,
            relevant_evidence=relevant_evidence,
            conflict_and_freshness=conflict_freshness,
            candidate_construction_refs=tuple(
                item.doc_id or item.requested_concept for item in ffo_items
            ),
            applicable_rule_ids=tuple(
                dict.fromkeys(d.rule_id for d in dims if d.rule_id)
            ),
            knowledge_docs_and_revisions=tuple(
                {
                    "doc_id": item.doc_id,
                    "doc_version": item.doc_version,
                    "lifecycle_status": item.lifecycle_status,
                }
                for item in ffo_items
            ),
            knowledge_eligibility=tuple(
                {
                    "eligible": item.eligibility.eligible,
                    "customer_eligible": item.eligibility.customer_eligible,
                    "rankable": item.eligibility.rankable,
                    "reason": item.eligibility.reason,
                    "restrictions": item.eligibility.restrictions,
                }
                for item in ffo_items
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
            HairstyleCandidateEvaluation(
                decision_task=combined_input.decision_task,
                candidate_id=look.id,
                identity_mapping=identity_mapping,
                hair_input=hair_input,
                facial_relationship_evaluations=candidate_facial_evals,
                operational_face_shape_compatibility=op_face,
                detailed_facial_relationship=det_face,
                texture_feasibility=texture_dim,
                density_and_volume_feasibility=density_dim,
                length_construction_feasibility=length_dim,
                hairline_and_growth_feasibility=hairline_dim,
                transformation_feasibility=transform_dim,
                maintenance_feasibility=maint_dim,
                preference_alignment=pref_dim,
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

    return HairstyleIntelligenceResult(
        decision_task=combined_input.decision_task,
        hair_input=hair_input,
        facial_input=facial_pilot_result.facial_input,
        legacy_consumer_result=legacy_result,
        facial_pilot_result=facial_pilot_result,
        candidate_evaluations=tuple(candidate_evals),
        synthetic_fixtures_used=tuple(dict.fromkeys(fixtures_used)),
        limitations=tuple(dict.fromkeys(all_limitations)),
        policy_blockers=tuple(all_blockers),
        is_synthetic_evaluation=any(e.is_synthetic_evaluation for e in candidate_evals),
    )
