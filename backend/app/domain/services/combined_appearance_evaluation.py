"""Combined Appearance Harmony and Cross-Domain Evaluation Composition (Module 4 — D2.7).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D2.7):
- Composes D2.2 (Face), D2.3 (Hairstyle), D2.4 (Beard & Grooming),
  D2.5 (Skin), and D2.6 (Body) from one verified shared personal context.
- Preserves all independent compatibility, feasibility, maintenance,
  transformation, preference, evidence, and uncertainty outcomes.
- Never invents cross-domain fashion rules, hair-beard balancing formulas,
  skin-tone color lookup tables, or garment fit allowances.
- Never introduces an aggregate attractiveness score or suitability percentage.
- Never widens authorization (`customer_eligible`, `usage_eligible`,
  `explanation_eligible`) across mixed or test-only components.
- Never modifies existing production recommendation scoring or ranking.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Literal

from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import FavoriteTransition
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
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
    VALID_DIMENSION_STATUSES,
    AppearanceResolvedInputBoundary,
    DimensionEvaluation,
    build_appearance_input_boundary,
)
from app.domain.services.body_evaluation import (
    BodyAppearanceResult,
    BodyCandidateEvaluation,
    BodyEvaluationTrace,
    GarmentCandidateQuery,
    SyntheticBodyGarmentConstraintSpec,
    evaluate_body_appearance_intelligence,
)
from app.domain.services.context_builder import (
    ContextBuildResult,
    OwnerIsolationError,
    ResolutionTrace,
)
from app.domain.services.goal_evaluation import GoalCandidateContext
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    PersonalizationEvaluationResult,
    evaluate_personalization,
)
from app.domain.services.decision_context import DecisionContext, _freeze_value
from app.domain.services.face_evaluation import (
    FacialEvaluationInputBoundary,
    FacialEvaluationPilotResult,
    FacialEvaluationTrace,
    FacialRelationshipEvaluation,
    FacialRelationshipQuery,
    SyntheticFacialRelationshipSpec,
    build_facial_evaluation_input,
    evaluate_facial_relationships_pilot,
)
from app.domain.services.grooming_consumer import GroomingJourney
from app.domain.services.grooming_evaluation import (
    GroomingCandidateEvaluation,
    GroomingEvaluationTrace,
    GroomingIntelligenceResult,
    SyntheticGroomingConstraintSpec,
    evaluate_grooming_intelligence,
)
from app.domain.services.hairstyle_evaluation import (
    HairstyleCandidateEvaluation,
    HairstyleEvaluationTrace,
    HairstyleIntelligenceResult,
    SyntheticHairstyleConstraintSpec,
    evaluate_hairstyle_intelligence,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeResolutionTraceEntry,
)
from app.domain.services.skin_evaluation import (
    ColorCandidateQuery,
    SkinAppearanceResult,
    SkinCandidateEvaluation,
    SkinEvaluationTrace,
    SyntheticSkinColorConstraintSpec,
    evaluate_skin_appearance_intelligence,
)


class CombinedAppearanceContextError(ValueError):
    """Raised when combined appearance inputs have incompatible snapshots or bindings."""


# ---------------------------------------------------------------------------
# Cross-Domain Query & Synthetic Fixture Contracts (Tasks B, H, P)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HairBeardRelationshipQuery:
    """Explicit query for hair-beard harmony relationship evaluation."""

    hairstyle_candidate_id: str
    beard_candidate_id: str
    relationship_id: str = "rel-hair-beard-harmony"
    rule_id: str | None = "rule-general-grooming-combined-appearance"


@dataclass(frozen=True)
class SyntheticHairBeardRelationshipSpec:
    """Isolated synthetic fixture for hair-beard composition mechanics only."""

    fixture_id: str
    hairstyle_candidate_id: str
    beard_candidate_id: str
    relationship_id: str = "synthetic-hair-beard-harmony"
    compatible: bool = True
    reason: str = ""
    is_synthetic_fixture: Literal[True] = True


@dataclass(frozen=True)
class CombinedAppearanceRequest:
    """Immutable combined appearance evaluation request (Task B).

    Distinguishes requested candidate components from optional/unrequested
    domains without requiring all five appearance domains in every request.
    """

    decision_task: str = "combined_appearance_evaluation"
    include_face: bool = False
    facial_queries: tuple[FacialRelationshipQuery, ...] = ()
    include_hairstyle: bool = False
    hairstyle_candidate_ids: tuple[str, ...] = ()
    include_grooming: bool = False
    beard_candidate_ids: tuple[str, ...] = ()
    grooming_journey: GroomingJourney = "beard"
    requested_beard_style: str = ""
    include_skin: bool = False
    color_queries: tuple[ColorCandidateQuery, ...] = ()
    include_body: bool = False
    garment_queries: tuple[GarmentCandidateQuery, ...] = ()
    hair_beard_queries: tuple[HairBeardRelationshipQuery, ...] = ()
    available_daily_minutes: int | None = None
    available_weekly_minutes: int | None = None
    saved_look_records: tuple[SavedLookRecord, ...] | None = None

    @property
    def hairstyle_requested(self) -> bool:
        return self.include_hairstyle or bool(self.hairstyle_candidate_ids)

    @property
    def grooming_requested(self) -> bool:
        return self.include_grooming or bool(self.beard_candidate_ids)

    @property
    def skin_requested(self) -> bool:
        return self.include_skin or bool(self.color_queries)

    @property
    def body_requested(self) -> bool:
        return self.include_body or bool(self.garment_queries)

    @property
    def face_requested(self) -> bool:
        return self.include_face or bool(self.facial_queries)


@dataclass(frozen=True)
class CombinedAppearanceInputBoundary:
    """Verified shared personal + candidate input boundary for D2.7 (Tasks B, C)."""

    decision_task: str
    context_result: ContextBuildResult
    appearance_boundary: AppearanceResolvedInputBoundary
    facial_boundary: FacialEvaluationInputBoundary
    request: CombinedAppearanceRequest
    domain_inputs: Mapping[str, CombinedDecisionInput]

    def __post_init__(self) -> None:
        object.__setattr__(self, "domain_inputs", _freeze_value(self.domain_inputs))


# ---------------------------------------------------------------------------
# Cross-Domain & Combined Outcome Contracts (Tasks E, H, L, M, O, R)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CrossDomainRelationshipEvaluation:
    """Evaluation of one explicit cross-domain appearance relationship."""

    relationship_type: Literal[
        "face_hairstyle",
        "face_beard",
        "face_general_grooming",
        "hair_beard_harmony",
        "skin_color",
        "body_garment",
    ]
    relationship_id: str
    source_domain: str
    target_domain: str
    source_candidate_id: str | None
    target_candidate_id: str | None
    dimension_evaluation: DimensionEvaluation
    knowledge_origin: str
    evaluation_mode: str
    authorization_scope: str
    test_only: bool
    usage_eligible: bool
    customer_eligible: bool
    explanation_eligible: bool
    is_synthetic: bool
    synthetic_classification: Literal[
        "real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"
    ]
    policy_blockers: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class CombinedPracticalAndPreferenceSummary:
    """Preserved preferences, goals, and non-additive maintenance boundaries (Task L)."""

    preferred_look_ids: tuple[str, ...]
    excluded_look_ids: tuple[str, ...]
    requested_beard_style: str
    preferred_colors: tuple[str, ...]
    disliked_colors: tuple[str, ...]
    preferred_fits: tuple[str, ...]
    structured_goals_status: str
    structured_goals_policy_blockers: tuple[str, ...]
    maintenance_preference: str | None
    available_daily_minutes: int | None
    available_weekly_minutes: int | None
    hairstyle_maintenance_status: str
    grooming_maintenance_status: str
    combined_maintenance_composition_status: str
    combined_maintenance_notes: tuple[str, ...]


@dataclass(frozen=True)
class CombinedAuthorizationSummary:
    """Mixed-result authorization summary without widening eligibility (Task O)."""

    per_domain_eligibility: Mapping[str, Mapping[str, Any]]
    combined_usage_eligible: bool
    combined_customer_eligible: bool
    combined_explanation_eligible: bool
    any_test_only: bool
    any_synthetic: bool
    any_ineligible: bool
    safeguard_notes: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "per_domain_eligibility", _freeze_value(self.per_domain_eligibility)
        )


@dataclass(frozen=True)
class CombinedAppearanceOutcomeSummary:
    """Non-scored explicit outcome collections across evaluated domains (Task M)."""

    overall_status: str
    supported_findings: tuple[str, ...]
    current_constraints: tuple[str, ...]
    missing_information: tuple[str, ...]
    unsupported_relationships: tuple[str, ...]
    ineligible_knowledge: tuple[str, ...]
    policy_restrictions: tuple[str, ...]
    unrequested_dimensions: tuple[str, ...]
    evaluation_classifications: tuple[str, ...]
    has_relevant_conflict: bool
    has_unrelated_conflict: bool

    def __post_init__(self) -> None:
        if self.overall_status not in VALID_DIMENSION_STATUSES:
            raise ValueError(f"Unsupported overall_status: {self.overall_status!r}")


@dataclass(frozen=True)
class CombinedAppearanceEvaluationTrace:
    """Minimal composition trace linking shared context, evaluators, and outcomes (Task R)."""

    decision_task: str
    shared_context_owner_id: str | None
    shared_context_is_authenticated: bool
    task_request_context: Mapping[str, Any]
    component_candidates: Mapping[str, tuple[str, ...]]
    individual_evaluation_refs: Mapping[str, str]
    relationship_identities: tuple[str, ...]
    relationship_endpoints: tuple[Mapping[str, Any], ...]
    relevant_evidence: Mapping[str, Any]
    knowledge_doc_refs: tuple[str, ...]
    rule_and_claim_refs: tuple[str, ...]
    policy_restrictions: tuple[str, ...]
    consumed_personal_fields: tuple[str, ...]
    knowledge_origin: Mapping[str, str]
    authorization_scope: Mapping[str, str]
    classifications: tuple[str, ...]
    outcomes: Mapping[str, str]
    preserved_uncertainty: tuple[str, ...]
    original_resolution_trace: ResolutionTrace
    knowledge_resolution_traces: tuple[KnowledgeResolutionTraceEntry, ...]
    facial_traces: tuple[FacialEvaluationTrace, ...]
    hairstyle_traces: tuple[HairstyleEvaluationTrace, ...]
    grooming_traces: tuple[GroomingEvaluationTrace, ...]
    skin_traces: tuple[SkinEvaluationTrace, ...]
    body_traces: tuple[BodyEvaluationTrace, ...]
    score_influence: Literal[False] = False
    ranking_influence: Literal[False] = False
    explanation_influence: Literal[False] = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "task_request_context", _freeze_value(self.task_request_context)
        )
        object.__setattr__(
            self, "component_candidates", _freeze_value(self.component_candidates)
        )
        object.__setattr__(
            self,
            "individual_evaluation_refs",
            _freeze_value(self.individual_evaluation_refs),
        )
        object.__setattr__(self, "relevant_evidence", _freeze_value(self.relevant_evidence))
        object.__setattr__(self, "knowledge_origin", _freeze_value(self.knowledge_origin))
        object.__setattr__(
            self, "authorization_scope", _freeze_value(self.authorization_scope)
        )
        object.__setattr__(self, "outcomes", _freeze_value(self.outcomes))


@dataclass(frozen=True)
class CombinedAppearanceHarmonyResult:
    """Top-level pure-domain D2.7 Combined Appearance Harmony composition result."""

    decision_task: str
    input_boundary: CombinedAppearanceInputBoundary
    facial_result: FacialEvaluationPilotResult | None
    hairstyle_result: HairstyleIntelligenceResult | None
    grooming_result: GroomingIntelligenceResult | None
    skin_result: SkinAppearanceResult | None
    body_result: BodyAppearanceResult | None
    cross_domain_relationships: tuple[CrossDomainRelationshipEvaluation, ...]
    practical_and_preferences: CombinedPracticalAndPreferenceSummary
    authorization_summary: CombinedAuthorizationSummary
    outcome_summary: CombinedAppearanceOutcomeSummary
    trace: CombinedAppearanceEvaluationTrace
    limitations: tuple[str, ...]
    personalization_evaluation: PersonalizationEvaluationResult | None = None
    score_influence: Literal[False] = False
    ranking_influence: Literal[False] = False
    explanation_influence: Literal[False] = False


# ---------------------------------------------------------------------------
# Shared Owner & Snapshot Consistency Verification (Task C)
# ---------------------------------------------------------------------------


def verify_shared_context_consistency(
    base_context_result: ContextBuildResult,
    domain_inputs: Mapping[str, CombinedDecisionInput],
    *,
    precomputed_face_result: FacialEvaluationPilotResult | None = None,
) -> None:
    """Verify all domain inputs share the exact same owner, snapshot, and trace.

    Prevents combining results from different owners, guest/authenticated
    mismatches, or incompatible personal/request snapshots even when owner_id matches.
    """
    base_ctx: DecisionContext = base_context_result.context
    base_trace: ResolutionTrace = base_context_result.trace

    for domain_key, combined in domain_inputs.items():
        other_ctx = combined.context_result.context
        other_trace = combined.context_result.trace

        if other_ctx.owner != base_ctx.owner:
            raise OwnerIsolationError(
                f"OwnerScope mismatch for domain {domain_key!r}: "
                f"expected {base_ctx.owner!r}, got {other_ctx.owner!r}"
            )
        if other_ctx != base_ctx:
            raise CombinedAppearanceContextError(
                f"Incompatible DecisionContext snapshot for domain {domain_key!r}; "
                "cannot combine evaluations from different personal or request snapshots."
            )
        if other_trace != base_trace:
            raise CombinedAppearanceContextError(
                f"Incompatible ResolutionTrace for domain {domain_key!r}; "
                "explicit corrections, evidence, or request traces do not match."
            )

    if precomputed_face_result is not None:
        expected_boundary = build_appearance_input_boundary(base_ctx)
        expected_facial = build_facial_evaluation_input(expected_boundary, base_trace)
        if precomputed_face_result.facial_input != expected_facial:
            raise CombinedAppearanceContextError(
                "Precomputed FacialEvaluationPilotResult does not match the shared "
                "personal snapshot and ResolutionTrace."
            )


def build_combined_appearance_input(
    context_result: ContextBuildResult,
    *,
    request: CombinedAppearanceRequest,
    domain_inputs: Mapping[str, CombinedDecisionInput],
    precomputed_face_result: FacialEvaluationPilotResult | None = None,
) -> CombinedAppearanceInputBoundary:
    """Build and verify the immutable D2.7 shared combined appearance input."""
    verify_shared_context_consistency(
        context_result,
        domain_inputs,
        precomputed_face_result=precomputed_face_result,
    )
    appearance_boundary = build_appearance_input_boundary(
        context_result.context,
        available_daily_minutes=request.available_daily_minutes,
        available_weekly_minutes=request.available_weekly_minutes,
    )
    facial_boundary = build_facial_evaluation_input(
        appearance_boundary, context_result.trace
    )
    return CombinedAppearanceInputBoundary(
        decision_task=request.decision_task,
        context_result=context_result,
        appearance_boundary=appearance_boundary,
        facial_boundary=facial_boundary,
        request=request,
        domain_inputs=dict(domain_inputs),
    )


# ---------------------------------------------------------------------------
# Pure-Domain Composition Helpers (Tasks D..R)
# ---------------------------------------------------------------------------


def _empty_combined_input(
    context_result: ContextBuildResult, decision_task: str, domain: str
) -> CombinedDecisionInput:
    from app.domain.services.knowledge_resolver import KnowledgeResolutionResult

    kr = KnowledgeResolutionResult(
        decision_task=decision_task,
        domain=domain,
        usage_purpose="decision_evaluation",
        ffo_version="unknown",
        catalog_knowledge_version="unknown",
        snapshot_digest=None,
        items=(),
        trace=(),
        metadata_warnings=(),
        limitations=("no_domain_knowledge_input_supplied",),
        test_only_authorization=False,
    )
    return CombinedDecisionInput(
        context_result=context_result,
        knowledge_result=kr,
        decision_task=decision_task,
        unresolved_policies=context_result.trace.unresolved_policies,
        missing_information=(),
        limitations=kr.limitations,
    )


def _matching_facial_evals_for_queries(
    precomputed: FacialEvaluationPilotResult | None,
    queries: Sequence[FacialRelationshipQuery],
) -> bool:
    if precomputed is None or not queries:
        return False
    available = {
        (
            ev.relationship_category,
            ev.dimension_evaluation.rule_id,
            ev.candidate_id,
            ev.target_facial_attribute,
        )
        for ev in precomputed.evaluations
    }
    for q in queries:
        key = (
            q.relationship_category,
            q.rule_id,
            q.candidate_id,
            q.target_facial_attribute,
        )
        if key not in available:
            return False
    return True


def _precomputed_face_matches_trusted(
    precomputed: FacialEvaluationPilotResult,
    trusted: FacialEvaluationPilotResult,
    queries: Sequence[FacialRelationshipQuery],
) -> bool:
    """Verify precomputed facial result matches all material trusted bindings (Task L)."""
    if not _matching_facial_evals_for_queries(precomputed, queries):
        return False
    if precomputed.decision_task != trusted.decision_task:
        return False
    if precomputed.facial_input != trusted.facial_input:
        return False
    if precomputed.is_synthetic_evaluation != trusted.is_synthetic_evaluation:
        return False
    if precomputed.policy_blockers != trusted.policy_blockers:
        return False
    if len(precomputed.evaluations) != len(trusted.evaluations):
        return False

    pre_by_key = {
        (
            ev.relationship_category,
            ev.dimension_evaluation.rule_id,
            ev.candidate_id,
            ev.target_facial_attribute,
        ): ev
        for ev in precomputed.evaluations
    }
    for t_ev in trusted.evaluations:
        key = (
            t_ev.relationship_category,
            t_ev.dimension_evaluation.rule_id,
            t_ev.candidate_id,
            t_ev.target_facial_attribute,
        )
        p_ev = pre_by_key.get(key)
        if p_ev is None:
            return False
        if (
            p_ev.dimension_evaluation != t_ev.dimension_evaluation
            or p_ev.overall_outcome != t_ev.overall_outcome
            or p_ev.is_synthetic_evaluation != t_ev.is_synthetic_evaluation
            or p_ev.synthetic_classification != t_ev.synthetic_classification
            or p_ev.unresolved_policy_dependencies != t_ev.unresolved_policy_dependencies
            or p_ev.knowledge_origin != t_ev.knowledge_origin
            or p_ev.evaluation_mode != t_ev.evaluation_mode
            or p_ev.authorization_scope != t_ev.authorization_scope
            or p_ev.test_only != t_ev.test_only
            or p_ev.usage_eligible != t_ev.usage_eligible
            or p_ev.customer_eligible != t_ev.customer_eligible
            or p_ev.trace.knowledge_doc_refs != t_ev.trace.knowledge_doc_refs
            or p_ev.trace.rule_id != t_ev.trace.rule_id
            or p_ev.trace.eligibility_result != t_ev.trace.eligibility_result
            or p_ev.trace.policy_restriction != t_ev.trace.policy_restriction
            or p_ev.trace.classification != t_ev.trace.classification
        ):
            return False
        if p_ev.trace.rule_id:
            p_entries = tuple(
                (e.resolved_identity, e.applicable_version, e.eligibility_result, e.rejection_or_unresolved_reason)
                for e in p_ev.trace.knowledge_resolution_trace
                if e.resolved_identity == p_ev.trace.rule_id or p_ev.trace.rule_id in e.rule_references
            )
            t_entries = tuple(
                (e.resolved_identity, e.applicable_version, e.eligibility_result, e.rejection_or_unresolved_reason)
                for e in t_ev.trace.knowledge_resolution_trace
                if e.resolved_identity == t_ev.trace.rule_id or t_ev.trace.rule_id in e.rule_references
            )
            if p_entries != t_entries:
                return False
    return True


def _compose_face_hairstyle_relationships(
    hairstyle_result: HairstyleIntelligenceResult,
) -> list[CrossDomainRelationshipEvaluation]:
    rels: list[CrossDomainRelationshipEvaluation] = []
    for ce in hairstyle_result.candidate_evaluations:
        rels.append(
            CrossDomainRelationshipEvaluation(
                relationship_type="face_hairstyle",
                relationship_id=f"face-hairstyle:{ce.candidate_id}",
                source_domain="face",
                target_domain="hairstyle",
                source_candidate_id="personal_face",
                target_candidate_id=ce.candidate_id,
                dimension_evaluation=ce.detailed_facial_relationship,
                knowledge_origin=ce.knowledge_origin,
                evaluation_mode=ce.evaluation_mode,
                authorization_scope=ce.authorization_scope,
                test_only=ce.test_only,
                usage_eligible=ce.usage_eligible,
                customer_eligible=ce.customer_eligible,
                explanation_eligible=False,
                is_synthetic=ce.is_synthetic_evaluation,
                synthetic_classification=ce.synthetic_classification,
                policy_blockers=ce.detailed_facial_relationship.policy_blockers,
                limitations=ce.evaluation_limitations,
            )
        )
    return rels


def _compose_face_grooming_relationships(
    grooming_result: GroomingIntelligenceResult,
) -> list[CrossDomainRelationshipEvaluation]:
    rels: list[CrossDomainRelationshipEvaluation] = []
    rel_type: Literal["face_beard", "face_general_grooming"] = (
        "face_beard"
        if grooming_result.journey == "beard"
        else "face_general_grooming"
    )
    for ce in grooming_result.candidate_evaluations:
        dim = (
            ce.detailed_facial_relationship
            if grooming_result.journey == "beard"
            else ce.general_grooming_applicability
        )
        rels.append(
            CrossDomainRelationshipEvaluation(
                relationship_type=rel_type,
                relationship_id=f"{rel_type}:{ce.candidate_id}",
                source_domain="face",
                target_domain=f"grooming:{grooming_result.journey}",
                source_candidate_id="personal_face",
                target_candidate_id=ce.candidate_id,
                dimension_evaluation=dim,
                knowledge_origin=ce.knowledge_origin,
                evaluation_mode=ce.evaluation_mode,
                authorization_scope=ce.authorization_scope,
                test_only=ce.test_only,
                usage_eligible=ce.usage_eligible,
                customer_eligible=ce.customer_eligible,
                explanation_eligible=False,
                is_synthetic=ce.is_synthetic_evaluation,
                synthetic_classification=ce.synthetic_classification,
                policy_blockers=dim.policy_blockers,
                limitations=ce.evaluation_limitations,
            )
        )
    return rels


def _evaluate_hair_beard_harmony(
    queries: Sequence[HairBeardRelationshipQuery],
    *,
    hairstyle_result: HairstyleIntelligenceResult | None,
    grooming_result: GroomingIntelligenceResult | None,
    grooming_combined_input: CombinedDecisionInput | None,
    synthetic_specs: Mapping[tuple[str, str], SyntheticHairBeardRelationshipSpec] | None,
) -> list[CrossDomainRelationshipEvaluation]:
    rels: list[CrossDomainRelationshipEvaluation] = []
    hair_ids = (
        {c.candidate_id for c in hairstyle_result.candidate_evaluations}
        if hairstyle_result is not None
        else set()
    )
    beard_ids = (
        {c.candidate_id for c in grooming_result.candidate_evaluations}
        if grooming_result is not None and grooming_result.journey == "beard"
        else set()
    )

    for q in queries:
        pair_key = (q.hairstyle_candidate_id, q.beard_candidate_id)
        spec = (synthetic_specs or {}).get(pair_key)

        if q.hairstyle_candidate_id not in hair_ids or q.beard_candidate_id not in beard_ids:
            dim = DimensionEvaluation(
                dimension="hair_beard_harmony",
                status=NOT_EVALUATED,
                rule_id=q.rule_id,
                missing_candidate_fields=("hair_or_beard_candidate_missing_from_request",),
                reasons=("both_hairstyle_and_beard_candidates_must_be_evaluated_for_harmony",),
            )
            rels.append(
                CrossDomainRelationshipEvaluation(
                    relationship_type="hair_beard_harmony",
                    relationship_id=q.relationship_id,
                    source_domain="hairstyle",
                    target_domain="beard",
                    source_candidate_id=q.hairstyle_candidate_id,
                    target_candidate_id=q.beard_candidate_id,
                    dimension_evaluation=dim,
                    knowledge_origin="none",
                    evaluation_mode="not_evaluated",
                    authorization_scope="none",
                    test_only=False,
                    usage_eligible=False,
                    customer_eligible=False,
                    explanation_eligible=False,
                    is_synthetic=False,
                    synthetic_classification="real_evaluation",
                )
            )
            continue

        if spec is not None:
            status = SUPPORTED_COMPATIBLE if spec.compatible else SUPPORTED_INCOMPATIBLE
            dim = DimensionEvaluation(
                dimension="hair_beard_harmony",
                status=status,
                is_synthetic=True,
                rule_id=spec.relationship_id,
                consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}",),
                reasons=(spec.reason or "isolated_synthetic_hair_beard_harmony",),
            )
            rels.append(
                CrossDomainRelationshipEvaluation(
                    relationship_type="hair_beard_harmony",
                    relationship_id=q.relationship_id,
                    source_domain="hairstyle",
                    target_domain="beard",
                    source_candidate_id=q.hairstyle_candidate_id,
                    target_candidate_id=q.beard_candidate_id,
                    dimension_evaluation=dim,
                    knowledge_origin="synthetic_fixture",
                    evaluation_mode="synthetic_fixture",
                    authorization_scope="isolated_synthetic_only",
                    test_only=True,
                    usage_eligible=False,
                    customer_eligible=False,
                    explanation_eligible=False,
                    is_synthetic=True,
                    synthetic_classification="isolated_synthetic_fixture",
                )
            )
            continue

        # Real mode: inspect grooming FFO items for rule_id
        matching_items = tuple(
            item
            for item in (
                grooming_combined_input.knowledge_result.items
                if grooming_combined_input is not None
                else ()
            )
            if item.doc_id == q.rule_id
        )
        if matching_items and any(not it.eligibility.eligible for it in matching_items):
            dim = DimensionEvaluation(
                dimension="hair_beard_harmony",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=q.rule_id,
                policy_blockers=("APP-04", "APP-07"),
                reasons=("hair_beard_combined_rule_is_draft_or_ineligible",),
            )
            rels.append(
                CrossDomainRelationshipEvaluation(
                    relationship_type="hair_beard_harmony",
                    relationship_id=q.relationship_id,
                    source_domain="hairstyle",
                    target_domain="beard",
                    source_candidate_id=q.hairstyle_candidate_id,
                    target_candidate_id=q.beard_candidate_id,
                    dimension_evaluation=dim,
                    knowledge_origin="ffo_corpus",
                    evaluation_mode="blocked_or_unavailable",
                    authorization_scope="none",
                    test_only=False,
                    usage_eligible=False,
                    customer_eligible=False,
                    explanation_eligible=False,
                    is_synthetic=False,
                    synthetic_classification="real_evaluation",
                    policy_blockers=("APP-04", "APP-07"),
                    limitations=("no_executable_hair_beard_harmony_formula",),
                )
            )
        else:
            dim = DimensionEvaluation(
                dimension="hair_beard_harmony",
                status=UNSUPPORTED_KNOWLEDGE,
                rule_id=q.rule_id,
                policy_blockers=("APP-04", "APP-07"),
                reasons=("no_executable_hair_beard_harmony_rule_or_formula",),
            )
            rels.append(
                CrossDomainRelationshipEvaluation(
                    relationship_type="hair_beard_harmony",
                    relationship_id=q.relationship_id,
                    source_domain="hairstyle",
                    target_domain="beard",
                    source_candidate_id=q.hairstyle_candidate_id,
                    target_candidate_id=q.beard_candidate_id,
                    dimension_evaluation=dim,
                    knowledge_origin="none",
                    evaluation_mode="blocked_or_unavailable",
                    authorization_scope="none",
                    test_only=False,
                    usage_eligible=False,
                    customer_eligible=False,
                    explanation_eligible=False,
                    is_synthetic=False,
                    synthetic_classification="real_evaluation",
                    policy_blockers=("APP-04", "APP-07"),
                    limitations=("no_executable_hair_beard_harmony_formula",),
                )
            )
    return rels


def _compose_skin_color_relationships(
    skin_result: SkinAppearanceResult,
) -> list[CrossDomainRelationshipEvaluation]:
    rels: list[CrossDomainRelationshipEvaluation] = []
    for ce in skin_result.candidate_evaluations:
        rels.append(
            CrossDomainRelationshipEvaluation(
                relationship_type="skin_color",
                relationship_id=f"skin-color:{ce.candidate_id}",
                source_domain="skin",
                target_domain="color",
                source_candidate_id="personal_skin",
                target_candidate_id=ce.candidate_id,
                dimension_evaluation=ce.skin_color_relationship,
                knowledge_origin=ce.knowledge_origin,
                evaluation_mode=ce.evaluation_mode,
                authorization_scope=ce.authorization_scope,
                test_only=ce.test_only,
                usage_eligible=ce.usage_eligible,
                customer_eligible=ce.customer_eligible,
                explanation_eligible=ce.explanation_eligible,
                is_synthetic=ce.skin_color_relationship.is_synthetic,
                synthetic_classification=(
                    "isolated_synthetic_fixture"
                    if ce.skin_color_relationship.is_synthetic
                    else (
                        "isolated_test_only_receipt"
                        if ce.test_only
                        else "real_evaluation"
                    )
                ),
                policy_blockers=ce.policy_blockers,
                limitations=ce.limitations,
            )
        )
    return rels


def _compose_body_garment_relationships(
    body_result: BodyAppearanceResult,
) -> list[CrossDomainRelationshipEvaluation]:
    rels: list[CrossDomainRelationshipEvaluation] = []
    for ce in body_result.candidate_evaluations:
        rels.append(
            CrossDomainRelationshipEvaluation(
                relationship_type="body_garment",
                relationship_id=f"body-garment:{ce.candidate_id}",
                source_domain="body",
                target_domain="garment",
                source_candidate_id="personal_body",
                target_candidate_id=ce.candidate_id,
                dimension_evaluation=ce.physical_garment_fit_feasibility,
                knowledge_origin=ce.knowledge_origin,
                evaluation_mode=ce.evaluation_mode,
                authorization_scope=ce.authorization_scope,
                test_only=ce.test_only,
                usage_eligible=ce.usage_eligible,
                customer_eligible=ce.customer_eligible,
                explanation_eligible=ce.explanation_eligible,
                is_synthetic=(
                    ce.physical_garment_fit_feasibility.is_synthetic
                    or ce.silhouette_relationship_evaluation.is_synthetic
                ),
                synthetic_classification=(
                    "isolated_synthetic_fixture"
                    if (
                        ce.physical_garment_fit_feasibility.is_synthetic
                        or ce.silhouette_relationship_evaluation.is_synthetic
                    )
                    else (
                        "isolated_test_only_receipt"
                        if ce.test_only
                        else "real_evaluation"
                    )
                ),
                policy_blockers=ce.policy_blockers,
                limitations=ce.limitations,
            )
        )
    return rels


def _collect_all_dimensions(
    *,
    face_result: FacialEvaluationPilotResult | None,
    hairstyle_result: HairstyleIntelligenceResult | None,
    grooming_result: GroomingIntelligenceResult | None,
    skin_result: SkinAppearanceResult | None,
    body_result: BodyAppearanceResult | None,
    cross_rels: Sequence[CrossDomainRelationshipEvaluation],
) -> list[tuple[str, DimensionEvaluation]]:
    dims: list[tuple[str, DimensionEvaluation]] = []
    if face_result is not None:
        for ev in face_result.evaluations:
            dims.append((f"face:{ev.candidate_id}", ev.dimension_evaluation))
    if hairstyle_result is not None:
        for ce in hairstyle_result.candidate_evaluations:
            for d in (
                ce.operational_face_shape_compatibility,
                ce.detailed_facial_relationship,
                ce.texture_feasibility,
                ce.density_and_volume_feasibility,
                ce.length_construction_feasibility,
                ce.hairline_and_growth_feasibility,
                ce.transformation_feasibility,
                ce.maintenance_feasibility,
                ce.preference_alignment,
                ce.evidence_and_uncertainty,
            ):
                dims.append((f"hairstyle:{ce.candidate_id}", d))
    if grooming_result is not None:
        for ce in grooming_result.candidate_evaluations:
            for d in ce.dimensions:
                dims.append((f"grooming:{ce.candidate_id}", d))
    if skin_result is not None:
        for ce in skin_result.candidate_evaluations:
            for d in ce.dimensions:
                dims.append((f"skin:{ce.candidate_id}", d))
    if body_result is not None:
        for ce in body_result.candidate_evaluations:
            for d in (
                ce.body_type_and_shape_information,
                ce.measurement_information,
                ce.derived_proportion_information,
                ce.torso_leg_appearance,
                ce.shoulder_appearance,
                ce.posture_appearance_and_non_medical_boundary,
                ce.physical_garment_fit_feasibility,
                ce.silhouette_relationship_evaluation,
                ce.explicit_fit_preference_alignment,
                ce.evidence_and_uncertainty,
                ce.policy_restrictions,
            ):
                dims.append((f"body:{ce.candidate_id}", d))
    for rel in cross_rels:
        dims.append((f"cross:{rel.relationship_id}", rel.dimension_evaluation))
    return dims


# ---------------------------------------------------------------------------
# Public Pure-Domain Entry Point (Tasks E..T)
# ---------------------------------------------------------------------------


def evaluate_combined_appearance_harmony(
    boundary: CombinedAppearanceInputBoundary,
    *,
    knowledge_source: KnowledgeSource,
    precomputed_face_result: FacialEvaluationPilotResult | None = None,
    synthetic_facial_specs: Mapping[str, SyntheticFacialRelationshipSpec] | None = None,
    synthetic_hairstyle_constraints: Mapping[str, SyntheticHairstyleConstraintSpec] | None = None,
    synthetic_grooming_constraints: Mapping[str, SyntheticGroomingConstraintSpec] | None = None,
    synthetic_skin_constraints: Mapping[str, SyntheticSkinColorConstraintSpec] | None = None,
    synthetic_body_constraints: Mapping[str, SyntheticBodyGarmentConstraintSpec] | None = None,
    synthetic_hair_beard_specs: Mapping[tuple[str, str], SyntheticHairBeardRelationshipSpec] | None = None,
    allow_authorized_k6_test_eval: bool = False,
    allow_authorized_k9_test_eval: bool = False,
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
    dismissed_suggestions: Mapping[str, Sequence[str]] | None = None,
    removed_preferences: Mapping[str, Sequence[str]] | None = None,
    evaluation_time: datetime | None = None,
) -> CombinedAppearanceHarmonyResult:
    """Compose D2.2–D2.6 into one non-scored Combined Appearance Harmony evaluation."""
    req = boundary.request
    ctx_result = boundary.context_result
    ctx = ctx_result.context
    eval_refs: dict[str, str] = {}

    # 1. Face evaluation (reuse precomputed only if all material bindings match trusted recomputation)
    face_result: FacialEvaluationPilotResult | None = None
    extra_face_limitations: list[str] = []
    if req.face_requested:
        face_input = boundary.domain_inputs.get("face") or _empty_combined_input(
            ctx_result, req.decision_task, "face"
        )
        trusted_face_result = evaluate_facial_relationships_pilot(
            face_input,
            queries=req.facial_queries,
            synthetic_specs=synthetic_facial_specs,
            allow_authorized_k6_test_eval=allow_authorized_k6_test_eval,
        )
        if precomputed_face_result is not None and _precomputed_face_matches_trusted(
            precomputed_face_result, trusted_face_result, req.facial_queries
        ):
            face_result = precomputed_face_result
            eval_refs["face"] = "reused"
        else:
            face_result = trusted_face_result
            eval_refs["face"] = "newly_executed"
            if precomputed_face_result is not None:
                extra_face_limitations.append(
                    "precomputed_face_result_rejected_due_to_material_binding_mismatch"
                )
    else:
        eval_refs["face"] = "not_requested"

    # 2. Hairstyle evaluation (D2.3)
    hairstyle_result: HairstyleIntelligenceResult | None = None
    if req.hairstyle_requested:
        hair_input = boundary.domain_inputs.get("hair") or _empty_combined_input(
            ctx_result, req.decision_task, "hair"
        )
        hair_facial_queries = tuple(
            q
            for q in req.facial_queries
            if q.relationship_category == "face_hairstyle_construction"
        ) or None
        hairstyle_result = evaluate_hairstyle_intelligence(
            hair_input,
            knowledge_source=knowledge_source,
            saved_look_records=req.saved_look_records,
            available_daily_minutes=req.available_daily_minutes,
            available_weekly_minutes=req.available_weekly_minutes,
            facial_queries=hair_facial_queries,
            synthetic_constraints=synthetic_hairstyle_constraints,
            synthetic_facial_specs=synthetic_facial_specs,
            allow_authorized_k6_test_eval=allow_authorized_k6_test_eval,
        )
        if req.hairstyle_candidate_ids:
            wanted = set(req.hairstyle_candidate_ids)
            filtered = tuple(
                ce
                for ce in hairstyle_result.candidate_evaluations
                if ce.candidate_id in wanted
            )
            hairstyle_result = HairstyleIntelligenceResult(
                decision_task=hairstyle_result.decision_task,
                hair_input=hairstyle_result.hair_input,
                facial_input=hairstyle_result.facial_input,
                legacy_consumer_result=hairstyle_result.legacy_consumer_result,
                facial_pilot_result=hairstyle_result.facial_pilot_result,
                candidate_evaluations=filtered,
                synthetic_fixtures_used=hairstyle_result.synthetic_fixtures_used,
                limitations=hairstyle_result.limitations,
                policy_blockers=hairstyle_result.policy_blockers,
                is_synthetic_evaluation=hairstyle_result.is_synthetic_evaluation,
            )
        eval_refs["hairstyle"] = "newly_executed"
    else:
        eval_refs["hairstyle"] = "not_requested"

    # 3. Beard & General Grooming evaluation (D2.4)
    grooming_result: GroomingIntelligenceResult | None = None
    if req.grooming_requested:
        grooming_input = boundary.domain_inputs.get("grooming") or _empty_combined_input(
            ctx_result, req.decision_task, "grooming"
        )
        # Never apply requested_beard_style to general grooming journey (Task G)
        effective_beard_style = (
            req.requested_beard_style if req.grooming_journey == "beard" else ""
        )
        grooming_facial_queries = tuple(
            q
            for q in req.facial_queries
            if q.relationship_category == "face_beard_construction"
        ) or None
        grooming_result = evaluate_grooming_intelligence(
            grooming_input,
            knowledge_source=knowledge_source,
            journey=req.grooming_journey,
            requested_beard_style=effective_beard_style,
            saved_look_records=req.saved_look_records,
            available_daily_minutes=req.available_daily_minutes,
            available_weekly_minutes=req.available_weekly_minutes,
            facial_queries=grooming_facial_queries,
            synthetic_constraints=synthetic_grooming_constraints,
            synthetic_facial_specs=synthetic_facial_specs,
            allow_authorized_k6_test_eval=allow_authorized_k6_test_eval,
        )
        if req.beard_candidate_ids:
            wanted_b = set(req.beard_candidate_ids)
            filtered_b = tuple(
                ce
                for ce in grooming_result.candidate_evaluations
                if ce.candidate_id in wanted_b
            )
            grooming_result = GroomingIntelligenceResult(
                decision_task=grooming_result.decision_task,
                journey=grooming_result.journey,
                beard_input=grooming_result.beard_input,
                facial_input=grooming_result.facial_input,
                legacy_consumer_result=grooming_result.legacy_consumer_result,
                facial_pilot_result=grooming_result.facial_pilot_result,
                candidate_evaluations=filtered_b,
                synthetic_fixtures_used=grooming_result.synthetic_fixtures_used,
                limitations=grooming_result.limitations,
                policy_blockers=grooming_result.policy_blockers,
                is_synthetic_evaluation=grooming_result.is_synthetic_evaluation,
            )
        eval_refs["grooming"] = "newly_executed"
    else:
        eval_refs["grooming"] = "not_requested"

    # 4. Skin appearance evaluation (D2.5)
    skin_result: SkinAppearanceResult | None = None
    if req.skin_requested:
        skin_input = boundary.domain_inputs.get("color") or _empty_combined_input(
            ctx_result, req.decision_task, "color"
        )
        skin_result = evaluate_skin_appearance_intelligence(
            skin_input,
            color_queries=req.color_queries or None,
            synthetic_constraints=synthetic_skin_constraints,
            allow_authorized_k9_test_eval=allow_authorized_k9_test_eval,
        )
        eval_refs["skin"] = "newly_executed"
    else:
        eval_refs["skin"] = "not_requested"

    # 5. Body appearance evaluation (D2.6)
    body_result: BodyAppearanceResult | None = None
    if req.body_requested:
        body_input = boundary.domain_inputs.get("garment") or _empty_combined_input(
            ctx_result, req.decision_task, "garment"
        )
        body_result = evaluate_body_appearance_intelligence(
            body_input,
            garment_queries=req.garment_queries or None,
            synthetic_constraints=synthetic_body_constraints,
        )
        eval_refs["body"] = "newly_executed"
    else:
        eval_refs["body"] = "not_requested"

    # 6. Cross-domain relationship composition (Tasks F..K)
    cross_rels: list[CrossDomainRelationshipEvaluation] = []
    if hairstyle_result is not None:
        cross_rels.extend(_compose_face_hairstyle_relationships(hairstyle_result))
    if grooming_result is not None:
        cross_rels.extend(_compose_face_grooming_relationships(grooming_result))
    if req.hair_beard_queries:
        cross_rels.extend(
            _evaluate_hair_beard_harmony(
                req.hair_beard_queries,
                hairstyle_result=hairstyle_result,
                grooming_result=grooming_result,
                grooming_combined_input=boundary.domain_inputs.get("grooming"),
                synthetic_specs=synthetic_hair_beard_specs,
            )
        )
    if skin_result is not None:
        cross_rels.extend(_compose_skin_color_relationships(skin_result))
    if body_result is not None:
        cross_rels.extend(_compose_body_garment_relationships(body_result))

    # 7. Practical constraints & preferences (Task L)
    hair_maint_status = (
        hairstyle_result.candidate_evaluations[0].maintenance_feasibility.status
        if hairstyle_result and hairstyle_result.candidate_evaluations
        else NOT_EVALUATED
    )
    groom_maint_status = (
        grooming_result.candidate_evaluations[0].maintenance_feasibility.status
        if grooming_result and grooming_result.candidate_evaluations
        else NOT_EVALUATED
    )
    combined_maint_status = (
        UNSUPPORTED_KNOWLEDGE
        if (hairstyle_result is not None and grooming_result is not None)
        else NOT_EVALUATED
    )
    practical_summary = CombinedPracticalAndPreferenceSummary(
        preferred_look_ids=tuple(sorted(ctx.preferences.preferred_look_ids)),
        excluded_look_ids=tuple(sorted(ctx.preferences.excluded_look_ids)),
        requested_beard_style=(
            req.requested_beard_style if req.grooming_journey == "beard" else ""
        ),
        preferred_colors=tuple(ctx.preferences.explicit_style_preferences.preferred_colors or ()),
        disliked_colors=tuple(ctx.preferences.explicit_style_preferences.disliked_colors or ()),
        preferred_fits=tuple(ctx.preferences.preferred_fits or ()),
        structured_goals_status=(
            POLICY_BLOCKED if ctx.goals.structured_goals else NOT_EVALUATED
        ),
        structured_goals_policy_blockers=(("POL-15",) if ctx.goals.structured_goals else ()),
        maintenance_preference=boundary.appearance_boundary.maintenance.maintenance_preference,
        available_daily_minutes=req.available_daily_minutes,
        available_weekly_minutes=req.available_weekly_minutes,
        hairstyle_maintenance_status=hair_maint_status,
        grooming_maintenance_status=groom_maint_status,
        combined_maintenance_composition_status=combined_maint_status,
        combined_maintenance_notes=(
            "hairstyle_and_beard_maintenance_minutes_never_summed_without_supported_overlap_semantics",
        ),
    )

    # 8. Mixed-result authorization summary (Task O)
    per_domain_elig: dict[str, dict[str, Any]] = {}
    any_test = False
    any_synth = False
    any_inelig = False
    all_cust_elig = True
    any_usage_elig = False
    evaluated_domain_count = 0

    def _record_domain_elig(name: str, items: Sequence[Any]) -> None:
        nonlocal any_test, any_synth, any_inelig, all_cust_elig, any_usage_elig, evaluated_domain_count
        if not items:
            return
        evaluated_domain_count += 1
        d_test = any(getattr(x, "test_only", False) for x in items)
        d_synth = any(
            getattr(x, "is_synthetic_evaluation", False)
            or getattr(x, "is_synthetic", False)
            for x in items
        )
        d_usage = all(getattr(x, "usage_eligible", False) for x in items)
        d_cust = all(getattr(x, "customer_eligible", False) for x in items)
        d_expl = all(getattr(x, "explanation_eligible", False) for x in items)
        any_test = any_test or d_test
        any_synth = any_synth or d_synth
        any_inelig = any_inelig or (not d_usage)
        all_cust_elig = all_cust_elig and d_cust and (not d_test) and (not d_synth)
        any_usage_elig = any_usage_elig or d_usage
        per_domain_elig[name] = {
            "knowledge_origin": items[0].knowledge_origin,
            "evaluation_mode": items[0].evaluation_mode,
            "authorization_scope": items[0].authorization_scope,
            "test_only": d_test,
            "usage_eligible": d_usage,
            "customer_eligible": d_cust,
            "explanation_eligible": d_expl,
        }

    if face_result is not None:
        _record_domain_elig("face", face_result.evaluations)
    if hairstyle_result is not None:
        _record_domain_elig("hairstyle", hairstyle_result.candidate_evaluations)
    if grooming_result is not None:
        _record_domain_elig("grooming", grooming_result.candidate_evaluations)
    if skin_result is not None:
        _record_domain_elig("skin", skin_result.candidate_evaluations)
    if body_result is not None:
        _record_domain_elig("body", body_result.candidate_evaluations)
    for rel in cross_rels:
        if rel.is_synthetic:
            any_synth = True
        if rel.test_only:
            any_test = True
        if not rel.usage_eligible:
            any_inelig = True
        if not rel.customer_eligible:
            all_cust_elig = False

    auth_summary = CombinedAuthorizationSummary(
        per_domain_eligibility=per_domain_elig,
        combined_usage_eligible=bool(any_usage_elig and not any_inelig),
        combined_customer_eligible=bool(
            evaluated_domain_count > 0 and all_cust_elig and not any_inelig
        ),
        combined_explanation_eligible=False,
        any_test_only=any_test,
        any_synthetic=any_synth,
        any_ineligible=any_inelig,
        safeguard_notes=(
            "mixed_authorization_never_widens_individual_or_combined_eligibility",
        ),
    )

    # 9. Outcome summary (Tasks M, N)
    all_dims = _collect_all_dimensions(
        face_result=face_result,
        hairstyle_result=hairstyle_result,
        grooming_result=grooming_result,
        skin_result=skin_result,
        body_result=body_result,
        cross_rels=cross_rels,
    )
    supported_findings = tuple(
        f"{owner}:{d.dimension}={d.status}"
        for owner, d in all_dims
        if d.status in (SUPPORTED_COMPATIBLE, SUPPORTED_FEASIBLE, INFORMATION_AVAILABLE)
    )
    current_constraints = tuple(
        f"{owner}:{d.dimension}={d.status}"
        for owner, d in all_dims
        if d.status in (SUPPORTED_CONSTRAINT, SUPPORTED_INCOMPATIBLE)
    )
    missing_info = tuple(
        f"{owner}:{d.dimension}"
        for owner, d in all_dims
        if d.status == UNKNOWN
    )
    unsupported_rels = tuple(
        f"{owner}:{d.dimension}"
        for owner, d in all_dims
        if d.status == UNSUPPORTED_KNOWLEDGE
    )
    ineligible_know = tuple(
        f"{owner}:{d.dimension}"
        for owner, d in all_dims
        if d.status == INELIGIBLE_KNOWLEDGE
    )
    policy_rest = tuple(
        dict.fromkeys(
            p
            for _, d in all_dims
            for p in d.policy_blockers
        )
    )
    unrequested_dims = tuple(
        dom
        for dom, status in eval_refs.items()
        if status == "not_requested"
    )
    classifications: list[str] = []
    for rel in cross_rels:
        if rel.synthetic_classification not in classifications:
            classifications.append(rel.synthetic_classification)
    if not classifications:
        classifications.append(
            "isolated_synthetic_fixture" if any_synth else "real_evaluation"
        )

    statuses = {d.status for _, d in all_dims}
    has_conflict = CONFLICTING_INFORMATION in statuses
    if has_conflict:
        overall = CONFLICTING_INFORMATION
    elif POLICY_BLOCKED in statuses and not any_synth:
        overall = POLICY_BLOCKED
    elif INELIGIBLE_KNOWLEDGE in statuses and not any_synth:
        overall = INELIGIBLE_KNOWLEDGE
    elif UNSUPPORTED_KNOWLEDGE in statuses and not any_synth:
        overall = UNSUPPORTED_KNOWLEDGE
    elif SUPPORTED_CONSTRAINT in statuses or SUPPORTED_INCOMPATIBLE in statuses:
        overall = SUPPORTED_CONSTRAINT
    elif UNKNOWN in statuses:
        overall = UNKNOWN
    elif INFORMATION_AVAILABLE in statuses:
        overall = INFORMATION_AVAILABLE
    elif SUPPORTED_FEASIBLE in statuses or SUPPORTED_COMPATIBLE in statuses:
        overall = SUPPORTED_FEASIBLE
    else:
        overall = NOT_EVALUATED

    outcome_summary = CombinedAppearanceOutcomeSummary(
        overall_status=overall,
        supported_findings=supported_findings,
        current_constraints=current_constraints,
        missing_information=missing_info,
        unsupported_relationships=unsupported_rels,
        ineligible_knowledge=ineligible_know,
        policy_restrictions=policy_rest,
        unrequested_dimensions=unrequested_dims,
        evaluation_classifications=tuple(classifications),
        has_relevant_conflict=has_conflict,
        has_unrelated_conflict=any(
            ftrace.has_conflict for ftrace in ctx_result.trace.fields.values()
        )
        and not has_conflict,
    )

    # 10. Trace assembly (Task R)
    all_consumed = tuple(
        dict.fromkeys(
            f for _, d in all_dims for f in d.consumed_personal_fields
        )
    )
    kr_traces = tuple(
        tr
        for di in boundary.domain_inputs.values()
        for tr in di.knowledge_result.trace
    )
    doc_refs = tuple(
        dict.fromkeys(
            it.doc_id
            for di in boundary.domain_inputs.values()
            for it in di.knowledge_result.items
            if it.doc_id is not None
        )
    )
    rule_refs = tuple(
        dict.fromkeys(
            d.rule_id
            for _, d in all_dims
            if d.rule_id is not None
        )
    )
    trace = CombinedAppearanceEvaluationTrace(
        decision_task=req.decision_task,
        shared_context_owner_id=ctx.owner.owner_id,
        shared_context_is_authenticated=ctx.owner.is_authenticated,
        task_request_context={
            "occasion": ctx.request.occasion,
            "weather": ctx.request.weather,
            "requested_beard_style": effective_beard_style if req.grooming_requested else "",
        },
        component_candidates={
            "hairstyle": tuple(
                c.candidate_id
                for c in (hairstyle_result.candidate_evaluations if hairstyle_result else ())
            ),
            "grooming": tuple(
                c.candidate_id
                for c in (grooming_result.candidate_evaluations if grooming_result else ())
            ),
            "skin_color": tuple(
                c.candidate_id
                for c in (skin_result.candidate_evaluations if skin_result else ())
            ),
            "body_garment": tuple(
                c.candidate_id
                for c in (body_result.candidate_evaluations if body_result else ())
            ),
        },
        individual_evaluation_refs=eval_refs,
        relationship_identities=tuple(r.relationship_id for r in cross_rels),
        relationship_endpoints=tuple(
            {
                "relationship_id": r.relationship_id,
                "source_domain": r.source_domain,
                "target_domain": r.target_domain,
                "source_candidate_id": r.source_candidate_id,
                "target_candidate_id": r.target_candidate_id,
            }
            for r in cross_rels
        ),
        relevant_evidence={
            k: {
                "source": v.selected_source,
                "confidence": (
                    v.source_evidence.confidence if v.source_evidence is not None else None
                ),
                "is_stale": v.is_stale,
                "has_conflict": v.has_conflict,
            }
            for k, v in ctx_result.trace.fields.items()
            if k.startswith("appearance.")
        },
        knowledge_doc_refs=doc_refs,
        rule_and_claim_refs=rule_refs,
        policy_restrictions=policy_rest,
        consumed_personal_fields=all_consumed,
        knowledge_origin={k: v["knowledge_origin"] for k, v in per_domain_elig.items()},
        authorization_scope={
            k: v["authorization_scope"] for k, v in per_domain_elig.items()
        },
        classifications=tuple(classifications),
        outcomes={f"{owner}:{d.dimension}": d.status for owner, d in all_dims},
        preserved_uncertainty=missing_info,
        original_resolution_trace=ctx_result.trace,
        knowledge_resolution_traces=kr_traces,
        facial_traces=tuple(
            ev.trace for ev in (face_result.evaluations if face_result else ())
        ),
        hairstyle_traces=tuple(
            ce.trace
            for ce in (hairstyle_result.candidate_evaluations if hairstyle_result else ())
        ),
        grooming_traces=tuple(
            ce.trace
            for ce in (grooming_result.candidate_evaluations if grooming_result else ())
        ),
        skin_traces=tuple(
            ce.trace
            for ce in (skin_result.candidate_evaluations if skin_result else ())
        ),
        body_traces=tuple(
            ce.trace
            for ce in (body_result.candidate_evaluations if body_result else ())
        ),
    )

    all_limitations: list[str] = list(ctx_result.trace.limitations)
    for lim in extra_face_limitations:
        if lim not in all_limitations:
            all_limitations.append(lim)
    for di in boundary.domain_inputs.values():
        for lim in di.limitations:
            if lim not in all_limitations:
                all_limitations.append(lim)
    for rel in cross_rels:
        for lim in rel.limitations:
            if lim not in all_limitations:
                all_limitations.append(lim)

    d2_domains: list[str] = []
    if face_result is not None:
        d2_domains.append("face")
    if hairstyle_result is not None:
        d2_domains.append("hairstyle")
    if grooming_result is not None:
        d2_domains.append("grooming")
    if skin_result is not None:
        d2_domains.append("skin")
    if body_result is not None:
        d2_domains.append("body")
    d2_phys_status: str | None = None
    d2_phys_blockers: list[str] = []
    for _, dim in all_dims:
        if "feasibility" in dim.dimension or "physical" in dim.dimension:
            if dim.status == POLICY_BLOCKED:
                d2_phys_status = POLICY_BLOCKED
                d2_phys_blockers.extend(dim.policy_blockers)
            elif dim.status == SUPPORTED_INCOMPATIBLE and d2_phys_status != POLICY_BLOCKED:
                d2_phys_status = SUPPORTED_INCOMPATIBLE
    d2_look_ids: list[str] = []
    hair_look_ids: list[str] = []
    grooming_look_ids: list[str] = []
    if hairstyle_result is not None:
        for hid in req.hairstyle_candidate_ids:
            if hid:
                if hid not in d2_look_ids:
                    d2_look_ids.append(hid)
                if hid not in hair_look_ids:
                    hair_look_ids.append(hid)
        for h_ce in hairstyle_result.candidate_evaluations:
            if h_ce.candidate_id:
                if h_ce.candidate_id not in d2_look_ids:
                    d2_look_ids.append(h_ce.candidate_id)
                if h_ce.candidate_id not in hair_look_ids:
                    hair_look_ids.append(h_ce.candidate_id)
    if grooming_result is not None:
        if grooming_result.journey == "beard":
            for bid in req.beard_candidate_ids:
                if bid:
                    if bid not in d2_look_ids:
                        d2_look_ids.append(bid)
                    if bid not in grooming_look_ids:
                        grooming_look_ids.append(bid)
        for g_ce in grooming_result.candidate_evaluations:
            if g_ce.candidate_id:
                if g_ce.candidate_id not in d2_look_ids:
                    d2_look_ids.append(g_ce.candidate_id)
                if g_ce.candidate_id not in grooming_look_ids:
                    grooming_look_ids.append(g_ce.candidate_id)

    d2_goal_candidate = GoalCandidateContext(
        candidate_id=req.decision_task,
        candidate_kind="look",
        look_id=d2_look_ids[0] if d2_look_ids else None,
        d2_domains_evaluated=tuple(d2_domains),
        physical_feasibility_status=d2_phys_status,
        physical_feasibility_blockers=tuple(dict.fromkeys(d2_phys_blockers)),
    )

    d2_comp_pref_statuses: list[str] = []
    if hair_look_ids and grooming_look_ids:
        pref_lids = set(ctx.preferences.preferred_look_ids or ())
        excl_lids = set(ctx.preferences.excluded_look_ids or ())
        h_pref = (
            SUPPORTED_INCOMPATIBLE
            if any(lid in excl_lids for lid in hair_look_ids)
            else (SUPPORTED_COMPATIBLE if any(lid in pref_lids for lid in hair_look_ids) else UNKNOWN)
        )
        g_pref = (
            SUPPORTED_INCOMPATIBLE
            if any(lid in excl_lids for lid in grooming_look_ids)
            else (
                SUPPORTED_COMPATIBLE
                if (
                    any(lid in pref_lids for lid in grooming_look_ids)
                    or (
                        grooming_result is not None
                        and grooming_result.journey == "beard"
                        and req.requested_beard_style
                        and req.requested_beard_style.strip().lower() in {x.lower() for x in grooming_look_ids}
                    )
                )
                else UNKNOWN
            )
        )
        d2_comp_pref_statuses = [h_pref, g_pref]

    d2_pref_candidate: PersonalizationCandidateInput | None = None
    if d2_look_ids:
        if grooming_result is not None and hairstyle_result is None:
            d2_cand_kind = "beard" if grooming_result.journey == "beard" else "grooming"
        elif hairstyle_result is not None and grooming_result is None:
            d2_cand_kind = "hairstyle"
        else:
            d2_cand_kind = "beard" if (grooming_result is not None and grooming_result.journey == "beard") else "look"
        d2_pref_candidate = PersonalizationCandidateInput(
            candidate_id=d2_look_ids[0],
            candidate_kind=d2_cand_kind,
            look_id=d2_look_ids[0],
            look_ids=tuple(d2_look_ids),
            grooming_journey=grooming_result.journey if grooming_result is not None else None,
            component_preference_statuses=tuple(d2_comp_pref_statuses),
        )
    elif grooming_result is not None:
        d2_pref_candidate = PersonalizationCandidateInput(
            candidate_id=req.decision_task,
            candidate_kind="beard" if grooming_result.journey == "beard" else "grooming",
            grooming_journey=grooming_result.journey,
        )

    personalization_eval = evaluate_personalization(
        boundary.context_result,
        d2_pref_candidate,
        wardrobe_items=wardrobe_items,
        saved_look_records=req.saved_look_records,
        feedback_records=feedback_records,
        wear_records=wear_records,
        discovery_events=discovery_events,
        behavioral_evidence=behavioral_evidence,
        favorite_transitions=favorite_transitions,
        evaluation_time=evaluation_time,
        goal_candidate=d2_goal_candidate,
        requested_beard_style=req.requested_beard_style or None,
        dismissed_suggestions=dismissed_suggestions,
        removed_preferences=removed_preferences,
        decision_task=f"{req.decision_task}:personalization",
    )

    return CombinedAppearanceHarmonyResult(
        decision_task=req.decision_task,
        input_boundary=boundary,
        facial_result=face_result,
        hairstyle_result=hairstyle_result,
        grooming_result=grooming_result,
        skin_result=skin_result,
        body_result=body_result,
        cross_domain_relationships=tuple(cross_rels),
        practical_and_preferences=practical_summary,
        authorization_summary=auth_summary,
        outcome_summary=outcome_summary,
        trace=trace,
        limitations=tuple(all_limitations),
        personalization_evaluation=personalization_eval,
    )
