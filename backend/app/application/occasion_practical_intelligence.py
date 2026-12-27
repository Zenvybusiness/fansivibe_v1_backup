"""Internal K13.2 occasion, lifestyle, and practical decision and interaction intelligence.

Evaluates actual customer situations, dress requirements, practical constraints,
environmental conditions, conflicts, actual alternatives, and bounded clarification
over K13.1 structured knowledge, the seven-subject User Model, and K9-K12 findings.

K13 is an internal situational & practical evaluator, not an outfit generator,
ranking engine, packing optimizer, or live weather/HTTP integration.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import re
from typing import Any, Mapping

from app.application import aesthetic_intelligence as k12
from app.application import color_intelligence as k9
from app.application import garment_intelligence as k10
from app.application import outfit_intelligence as k11
from app.data.ffo import corpus, occasion_practical_access as k13_access
from app.domain.owner_context import OwnerContext
from app.domain.practical_constraints import CURRENCIES

EVALUATION_VERSION = "k13.2.v1"
K13_SUBJECTS = k13_access.K13_SUBJECTS

EVALUATION_PURPOSES = (
    "general_contextual_guidance",
    "individual_garment_evaluation",
    "complete_outfit_evaluation",
    "anchored_or_partial_outfit_evaluation",
    "contextual_comparison",
    "multi_context_evaluation",
    "practical_alternative_evaluation",
)

OVERALL_STATUSES = (
    "supported",
    "supported_with_conditions",
    "needs_information",
    "conflict",
    "blocked",
    "no_alternative",
    "knowledge_unavailable",
)

OVERALL_STATUS_PRECEDENCE = (
    "blocked",
    "conflict",
    "knowledge_unavailable",
    "needs_information",
    "no_alternative",
    "supported_with_conditions",
    "supported",
)

USER_MODEL_SUBJECTS = (
    "understanding_the_person",
    "goals_and_desired_change",
    "preferences_and_style_identity",
    "lifestyle_context_and_constraints",
    "evidence_confidence_and_uncertainty",
    "corrections_history_and_evolution",
    "behavioral_learning",
)

_ESSENTIAL_SUBJECTS = frozenset({
    "occasion_and_context_fundamentals",
    "occasion_taxonomy_and_relationships",
    "dress_code_intelligence",
    "contextual_evidence_uncertainty_and_evolution",
})

_HARD_REQUIREMENT_SOURCES = frozenset({
    "explicit_host_requirement",
    "explicit_employer_requirement",
    "explicit_venue_requirement",
    "customer_personal_boundary",
    "confirmed_recurring_requirement",
    "temporary_requirement",
    "safety_or_protective_requirement",
})

_WORKPLACE_OCCASIONS = frozenset({
    "daily-work", "office", "interview", "meeting", "presentation",
    "remote-work", "customer-facing", "outdoor-work", "industrial",
})

_SOCIAL_FESTIVE_CULTURAL_OCCASIONS = frozenset({
    "date", "dinner", "party", "social-gathering", "celebration",
    "wedding", "festival", "ceremony", "formal-social-event",
})

_RESTRICTIVE_FITS = frozenset({"tight", "skinny", "bodycon", "compression", "restrictive"})
_RELAXED_FITS = frozenset({"relaxed", "loose", "oversized", "wide", "boxy", "non_restrictive"})
_OWNED_STATES = frozenset({"verified_owned", "self_reported_owned"})
_UNAVAILABLE_STATES = frozenset({"in_laundry", "needs_repair", "in_storage", "packed_elsewhere"})

_OCCASION_DEFAULT_CONVENTION = {
    "interview": "business_professional",
    "office": "business_casual",
    "meeting": "business_casual",
    "presentation": "business_casual",
    "daily-work": "business_casual",
    "remote-work": "smart_casual",
    "wedding": "semi_formal",
    "formal-social-event": "formal",
    "ceremony": "semi_formal",
    "dinner": "smart_casual",
    "date": "smart_casual",
    "party": "smart_casual",
    "casual-outing": "casual",
}

_FORMAL_CONSTRUCTIONS = frozenset({"tailored", "structured", "suiting", "lapel", "pleated", "pressed", "crisp"})
_CASUAL_CONSTRUCTIONS = frozenset({"knit", "jersey", "fleece", "distressed", "raw_hem", "unstructured"})
_FORMAL_DRESS_CODES = frozenset({
    "business_professional", "business_formal", "semi_formal", "cocktail_attire", "formal", "black_tie",
})


def _norm(value: object) -> str:
    return " ".join(str(value or "").casefold().replace("-", " ").replace("_", " ").split())


def _slug(value: object) -> str:
    return _norm(value).replace(" ", "-")


def _unique_strs(values: Any) -> tuple[str, ...]:
    out: list[str] = []
    seen: set[str] = set()
    for val in values or ():
        if isinstance(val, str) and val.strip() and val not in seen:
            seen.add(val)
            out.append(val)
    return tuple(out)


def _unique_dicts(items: Any) -> tuple[dict[str, Any], ...]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items or ():
        if not isinstance(item, Mapping):
            continue
        key = repr(sorted((str(k), repr(v)) for k, v in item.items()))
        if key not in seen:
            seen.add(key)
            out.append(dict(item))
    return tuple(out)


@dataclass(frozen=True)
class OccasionKnowledgeEligibility:
    synthetic_internal: bool = False
    customer_eligible: bool = False
    unavailable_doc_ids: frozenset[str] = frozenset()
    unavailable_claim_ids: frozenset[tuple[str, str]] = frozenset()
    unavailable_evidence_doc_ids: frozenset[str] = frozenset()
    withdrawn_doc_ids: frozenset[str] = frozenset()
    stale_doc_ids: frozenset[str] = frozenset()
    expected_revisions: tuple[tuple[str, int], ...] = ()
    expected_digests: tuple[tuple[str, str], ...] = ()
    authorized_claims: frozenset[tuple[str, str]] = frozenset()
    capability: str = "occasion_practical_guidance"
    required_capability: str | None = None
    purpose: str = "conditional_guidance"
    required_purpose: str | None = None
    usage_scope: str = "internal_evaluation"
    required_usage_scope: str | None = None

    @classmethod
    def internal(cls) -> OccasionKnowledgeEligibility:
        return cls(synthetic_internal=True)


@dataclass(frozen=True)
class ExplicitRequirement:
    requirement_id: str
    source: str
    category: str
    value: str
    hard: bool = True
    details: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WeatherContext:
    kind: str = "unknown"  # observation | forecast | climate | season | unknown
    location: str | None = None
    timestamp: str | None = None
    validity_period: str | None = None
    is_stale: bool = False
    temperature_c: float | None = None
    conditions: tuple[str, ...] = ()
    exposure: str | None = None  # indoor | outdoor | mixed | unknown


@dataclass(frozen=True)
class PracticalGarmentItem:
    item_id: str | None = None
    name: str | None = None
    category: str | None = None
    subcategory: str | None = None
    role: str | None = None
    colors: tuple[str, ...] = ()
    material: str | None = None
    construction: str | None = None
    fit: str | None = None
    silhouette: str | None = None
    detailing: str | None = None
    finish: str | None = None
    coverage: str | None = None
    formality_signals: tuple[str, ...] = ()
    aesthetics: tuple[str, ...] = ()
    weather_protection: tuple[str, ...] = ()
    movement_ease: str | None = None
    footwear_support: str | None = None
    preparation_minutes: int | None = None
    already_prepared: bool | None = None
    care_instructions: tuple[str, ...] = ()
    maintenance_effort: str | None = None
    ownership_state: str = "unknown"
    owned: bool | None = None
    availability_state: str = "unknown"
    available: bool | None = None
    price: float | None = None
    currency: str | None = None
    requires_purchase: bool | None = None
    optional_item: bool = False
    evidence_source: str = "unknown"
    properties: Mapping[str, Any] = field(default_factory=dict)

    def effective_id(self) -> str:
        return self.item_id or self.name or self.subcategory or self.category or ""

    def effective_ownership_state(self) -> str:
        if self.ownership_state != "unknown":
            return self.ownership_state
        if self.owned is True:
            return "verified_owned" if self.evidence_source in {"confirmed", "repository", "wardrobe"} else "self_reported_owned"
        if self.owned is False:
            return "catalog_item"
        return "unknown"

    def effective_availability_state(self) -> str:
        if self.availability_state != "unknown":
            return self.availability_state
        if self.available is True:
            return "available"
        if self.available is False:
            return "unavailable"
        return "unknown"


@dataclass(frozen=True)
class PracticalAlternativeSpec:
    alternative_id: str
    kind: str = "replacement"
    items: tuple[PracticalGarmentItem, ...] = ()
    replaces_item_ids: tuple[str, ...] = ()
    removes_item_ids: tuple[str, ...] = ()
    adds_items: tuple[PracticalGarmentItem, ...] = ()
    conceptual_only: bool = False
    tradeoffs: tuple[str, ...] = ()


@dataclass(frozen=True)
class MultiContextSpec:
    context_id: str
    occasion: str | None = None
    operational_vocabulary: str | None = None
    operational_code: str | None = None
    activity: str | None = None
    venue: str | None = None
    location: str | None = None
    exposure: str | None = None
    explicit_requirements: tuple[ExplicitRequirement, ...] = ()
    weather: WeatherContext | None = None
    preparation_time_minutes: int | None = None
    duration_hours: float | None = None


@dataclass(frozen=True)
class PracticalUserContext:
    owner_context: OwnerContext | None = None
    daily_routine: str | None = None
    work_environment: tuple[str, ...] | None = None
    regular_activities: tuple[str, ...] | None = None
    comfort_requirements: tuple[str, ...] | None = None
    dress_requirements: tuple[str, ...] | None = None
    lifestyle_note: str | None = None
    practical_restrictions: str | None = None
    appearance_boundaries: str | None = None
    personal_boundaries: tuple[str, ...] = ()
    preferred_colors: tuple[str, ...] = ()
    disliked_colors: tuple[str, ...] = ()
    color_exclusions: tuple[str, ...] = ()
    preferred_aesthetics: tuple[str, ...] = ()
    disliked_aesthetics: tuple[str, ...] = ()
    preferred_fits: tuple[str, ...] = ()
    goals: tuple[str, ...] = ()
    desired_expression: str | None = None
    min_budget: float | None = None
    max_budget: float | None = None
    budget_currency: str | None = None
    soft_budget_preference: float | None = None
    daily_styling_minutes: int | None = None
    weekly_maintenance_minutes: int | None = None
    maintenance_preference: str | None = None
    confirmed_occupation: str | None = None
    source: str = "guest"
    evidence_states: Mapping[str, str] = field(default_factory=dict)
    behavioral_signals: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_owner(cls, profile: object, wardrobe: tuple[object, ...] = ()) -> PracticalUserContext:
        profile_map = profile if isinstance(profile, Mapping) else getattr(profile, "__dict__", {})
        preferences = profile_map.get("preferences") if isinstance(profile_map.get("preferences"), Mapping) else {}
        owner_ctx = OwnerContext.from_preferences(dict(preferences))
        garment_ctx = k10.GarmentUserContext.from_owner(profile, wardrobe)
        raw_boundaries = preferences.get("personal_boundaries") or ()
        boundaries = tuple(str(b).strip() for b in raw_boundaries if isinstance(b, str) and b.strip())
        return cls(
            owner_context=owner_ctx,
            daily_routine=owner_ctx.daily_routine,
            work_environment=owner_ctx.work_environment,
            regular_activities=owner_ctx.regular_activities,
            comfort_requirements=owner_ctx.comfort_requirements,
            dress_requirements=owner_ctx.dress_requirements,
            lifestyle_note=owner_ctx.lifestyle_note,
            practical_restrictions=garment_ctx.practical_restrictions,
            appearance_boundaries=garment_ctx.appearance_boundaries,
            personal_boundaries=boundaries,
            preferred_fits=garment_ctx.preferred_fits,
            goals=garment_ctx.goals,
            min_budget=owner_ctx.min_budget,
            max_budget=owner_ctx.max_budget,
            budget_currency=owner_ctx.budget_currency,
            daily_styling_minutes=owner_ctx.daily_styling_minutes,
            weekly_maintenance_minutes=owner_ctx.weekly_maintenance_minutes,
            maintenance_preference=preferences.get("maintenance_preference"),
            confirmed_occupation=preferences.get("confirmed_occupation"),
            source="returning_owner",
        )


@dataclass(frozen=True)
class OccasionPracticalRequest:
    purpose: str = "complete_outfit_evaluation"
    occasion: str | None = None
    operational_vocabulary: str | None = None
    operational_code: str | None = None
    activity: str | None = None
    venue: str | None = None
    location: str | None = None
    exposure: str | None = None
    date_or_time: str | None = None
    cultural_or_regional_context: str | None = None
    explicit_requirements: tuple[ExplicitRequirement, ...] = ()
    desired_expression: str | None = None
    temporary_practical_requirements: tuple[str, ...] = ()
    weather: WeatherContext | None = None
    preparation_time_minutes: int | None = None
    duration_hours: float | None = None
    trip_duration_days: int | None = None
    contexts: tuple[MultiContextSpec, ...] = ()
    items: tuple[PracticalGarmentItem, ...] = ()
    selected_item_ids: tuple[str, ...] = ()
    preserved_item_ids: tuple[str, ...] = ()
    alternatives: tuple[PracticalAlternativeSpec, ...] = ()
    inventory_completeness: str = "unknown"
    max_budget: float | None = None
    budget_currency: str | None = None
    soft_budget_cap: float | None = None
    owned_only: bool = False
    no_purchase: bool = False
    no_acquisition: bool = False
    user_context: PracticalUserContext = field(default_factory=PracticalUserContext)
    temporary_context: Mapping[str, Any] = field(default_factory=dict)
    k9_findings: tuple[Any, ...] = ()
    k10_findings: tuple[Any, ...] = ()
    k11_findings: tuple[Any, ...] = ()
    k12_findings: tuple[Any, ...] = ()
    run_lower_evaluators: bool = False
    knowledge_eligibility: OccasionKnowledgeEligibility = field(default_factory=OccasionKnowledgeEligibility)
    evaluation_index: Mapping[str, Any] | None = None


def decision_request_context(request: OccasionPracticalRequest) -> dict[str, Any]:
    """Project only request-scoped answers into the existing D1 RequestContext wire shape."""
    return {
        "occasion": request.occasion,
        "activity": request.activity,
        "request_budget_cap": request.max_budget,
        "request_budget_currency": request.budget_currency,
        "request_styling_minutes": request.preparation_time_minutes,
        "answer_provenance": tuple(
            {"question_id": question_id, "value": value, "source": "temporary_clarification"}
            for question_id, value in (request.temporary_context.get("clarification_answers", {}) or {}).items()
        ),
    }


@dataclass(frozen=True)
class PracticalConflict:
    conflict_id: str
    category: str
    severity: str  # hard | conditional | uncertainty
    statement: str
    involved_sources: tuple[str, ...] = ()
    involved_item_ids: tuple[str, ...] = ()
    resolution_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "conflict_id": self.conflict_id,
            "category": self.category,
            "severity": self.severity,
            "statement": self.statement,
            "involved_sources": list(self.involved_sources),
            "involved_item_ids": list(self.involved_item_ids),
            "resolution_note": self.resolution_note,
        }


@dataclass(frozen=True)
class PracticalAlternativeEvaluation:
    alternative_id: str
    kind: str
    status: str
    conceptual_only: bool
    preserved_items: tuple[str, ...] = ()
    replaced_items: tuple[str, ...] = ()
    added_items: tuple[str, ...] = ()
    removed_items: tuple[str, ...] = ()
    actual_improvement: tuple[str, ...] = ()
    remaining_limitations: tuple[str, ...] = ()
    conflicts: tuple[PracticalConflict, ...] = ()
    claim_refs: tuple[dict[str, Any], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "alternative_id": self.alternative_id,
            "kind": self.kind,
            "status": self.status,
            "conceptual_only": self.conceptual_only,
            "preserved_items": list(self.preserved_items),
            "replaced_items": list(self.replaced_items),
            "added_items": list(self.added_items),
            "removed_items": list(self.removed_items),
            "actual_improvement": list(self.actual_improvement),
            "remaining_limitations": list(self.remaining_limitations),
            "conflicts": [c.to_dict() for c in self.conflicts],
            "claim_refs": list(self.claim_refs),
        }


@dataclass(frozen=True)
class OccasionPracticalEvaluation:
    contract_version: str
    evaluation_purpose: str
    overall_status: str
    summary: str
    resolved_occasion: Mapping[str, Any]
    relevant_requirements: Mapping[str, Any]
    subject_findings: Mapping[str, k10.GarmentDimension]
    actual_information_consumed: tuple[str, ...]
    information_available_but_unused: tuple[str, ...]
    missing_information: Mapping[str, tuple[str, ...]]
    contextual_suitability_findings: tuple[k10.GarmentFinding, ...]
    practical_feasibility_findings: tuple[k10.GarmentFinding, ...]
    conflicts: tuple[PracticalConflict, ...]
    conditional_limitations: tuple[str, ...]
    actual_alternative_evaluations: tuple[PracticalAlternativeEvaluation, ...]
    multi_context_findings: Mapping[str, Any]
    preserved_item_identities: tuple[str, ...]
    clarification_questions: tuple[k10.GarmentQuestion, ...]
    claim_references: tuple[dict[str, Any], ...]
    evidence_references: tuple[dict[str, Any], ...]
    knowledge_eligibility_state: Mapping[str, Any]
    contextual_information_scope: Mapping[str, Any]
    user_model_consumption: tuple[dict[str, Any], ...]
    lower_evaluator_consumption: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_version": self.contract_version,
            "evaluation_purpose": self.evaluation_purpose,
            "overall_status": self.overall_status,
            "summary": self.summary,
            "resolved_occasion": dict(self.resolved_occasion),
            "relevant_requirements": dict(self.relevant_requirements),
            "subject_findings": {k: v.to_dict() for k, v in self.subject_findings.items()},
            "actual_information_consumed": list(self.actual_information_consumed),
            "information_available_but_unused": list(self.information_available_but_unused),
            "missing_information": {k: list(v) for k, v in self.missing_information.items()},
            "contextual_suitability_findings": [f.to_dict() for f in self.contextual_suitability_findings],
            "practical_feasibility_findings": [f.to_dict() for f in self.practical_feasibility_findings],
            "conflicts": [c.to_dict() for c in self.conflicts],
            "conditional_limitations": list(self.conditional_limitations),
            "actual_alternative_evaluations": [a.to_dict() for a in self.actual_alternative_evaluations],
            "multi_context_findings": dict(self.multi_context_findings),
            "preserved_item_identities": list(self.preserved_item_identities),
            "clarification_questions": [q.to_dict() for q in self.clarification_questions],
            "claim_references": list(self.claim_references),
            "evidence_references": list(self.evidence_references),
            "knowledge_eligibility_state": dict(self.knowledge_eligibility_state),
            "contextual_information_scope": dict(self.contextual_information_scope),
            "user_model_consumption": list(self.user_model_consumption),
            "lower_evaluator_consumption": dict(self.lower_evaluator_consumption),
        }


def _claim_eligible(
    ref: Mapping[str, Any],
    index: Mapping[str, Any],
    eligibility: OccasionKnowledgeEligibility,
) -> tuple[bool, str | None]:
    inner = ref.get("reference") if isinstance(ref.get("reference"), Mapping) else ref
    doc_id = str(inner.get("doc_id") or "")
    claim_id = str(inner.get("claim_id") or "")
    doc = (index.get("by_id") or {}).get(doc_id)
    if doc is None:
        return False, "missing_document"
    if doc_id in eligibility.withdrawn_doc_ids:
        return False, "withdrawn"
    if doc_id in eligibility.stale_doc_ids:
        return False, "stale"
    if doc_id in eligibility.unavailable_doc_ids or (doc_id, claim_id) in eligibility.unavailable_claim_ids:
        return False, "unavailable"
    expected_rev = dict(eligibility.expected_revisions).get(doc_id)
    if expected_rev is not None and doc.get("version") != expected_rev:
        return False, "revision_mismatch"
    expected_digest = dict(eligibility.expected_digests).get(doc_id)
    if expected_digest is not None and corpus.content_digest([doc]) != expected_digest:
        return False, "digest_mismatch"
    if eligibility.required_capability and eligibility.capability != eligibility.required_capability:
        return False, "capability_mismatch"
    if eligibility.required_purpose and eligibility.purpose != eligibility.required_purpose:
        return False, "purpose_mismatch"
    if eligibility.required_usage_scope and eligibility.usage_scope != eligibility.required_usage_scope:
        return False, "usage_scope_mismatch"
    for ev in ref.get("evidence") or ():
        if ev.get("kind") == "local" and ev.get("doc_id") in eligibility.unavailable_evidence_doc_ids:
            return False, "unavailable_evidence"
    if eligibility.synthetic_internal:
        return True, None
    # Customer guidance requires explicit binding to document, revision, digest, claim, capability, purpose, and usage scope.
    if (
        eligibility.customer_eligible
        and ref.get("customer_eligible") is True
        and (doc_id, claim_id) in eligibility.authorized_claims
        and doc_id in dict(eligibility.expected_revisions)
        and doc_id in dict(eligibility.expected_digests)
        and bool(eligibility.required_capability)
        and bool(eligibility.required_purpose)
        and bool(eligibility.required_usage_scope)
    ):
        return True, None
    return False, "not_customer_eligible"


def _subject_claim_bundle(
    index: Mapping[str, Any],
    subject: str,
    eligibility: OccasionKnowledgeEligibility,
) -> tuple[bool, tuple[dict[str, Any], ...], tuple[dict[str, Any], ...], str | None]:
    raw_claims = k13_access.claim_refs(index, subject)
    if not raw_claims:
        return False, (), (), "missing_claims"
    eligible_claims: list[dict[str, Any]] = []
    evidence: list[dict[str, Any]] = []
    reasons: list[str] = []
    for ref in raw_claims:
        ok, reason = _claim_eligible(ref, index, eligibility)
        if ok:
            eligible_claims.append(ref)
            evidence.extend(ref.get("evidence") or ())
        elif reason:
            reasons.append(reason)
    if not eligible_claims:
        return False, (), (), reasons[0] if reasons else "ineligible"
    return True, tuple(eligible_claims), _unique_dicts(evidence), None


def _resolve_occasion_context(
    index: Mapping[str, Any],
    request: OccasionPracticalRequest,
) -> dict[str, Any]:
    if request.operational_vocabulary and request.operational_code:
        op = k13_access.resolve_operational_occasion(index, request.operational_vocabulary, request.operational_code)
        if op.get("canonical_id"):
            return {
                "query": request.occasion or request.operational_code,
                "operational_vocabulary": request.operational_vocabulary,
                "operational_code": request.operational_code,
                "mapping_kind": op["mapping_kind"],
                "canonical_id": op["canonical_id"],
                "dress_code_id": op.get("dress_code_id"),
                "legacy_code": op.get("legacy_code"),
                "resolution": "operational_mapped",
                "ambiguous": op["mapping_kind"] == "ambiguous_mapping",
                "identity": op.get("identity"),
            }
        return {
            "query": request.occasion or request.operational_code,
            "operational_vocabulary": request.operational_vocabulary,
            "operational_code": request.operational_code,
            "mapping_kind": op.get("mapping_kind", "unsupported_mapping"),
            "canonical_id": None,
            "dress_code_id": op.get("dress_code_id"),
            "resolution": "ambiguous" if op.get("mapping_kind") == "ambiguous_mapping" else "unsupported",
            "ambiguous": op.get("mapping_kind") == "ambiguous_mapping",
            "identity": None,
        }

    if request.occasion:
        res = k13_access.resolve_occasion(index, request.occasion)
        return {
            "query": request.occasion,
            "operational_vocabulary": None,
            "operational_code": None,
            "mapping_kind": "direct",
            "canonical_id": res.get("canonical_id"),
            "possible_interpretations": res.get("possible_interpretations", ()),
            "resolution": res.get("resolution", "unknown"),
            "ambiguous": res.get("resolution") == "ambiguous",
            "identity": res.get("identity"),
        }

    return {
        "query": None,
        "operational_vocabulary": None,
        "operational_code": None,
        "mapping_kind": "none",
        "canonical_id": None,
        "resolution": "unknown",
        "ambiguous": False,
        "identity": None,
    }


def _collect_requirements(
    index: Mapping[str, Any],
    request: OccasionPracticalRequest,
    resolved_occasion: Mapping[str, Any],
) -> dict[str, Any]:
    explicit_situational: list[ExplicitRequirement] = []
    personal_boundaries: list[ExplicitRequirement] = []
    safety_requirements: list[ExplicitRequirement] = []
    recurring_requirements: list[ExplicitRequirement] = []
    temporary_requirements: list[ExplicitRequirement] = []
    generic_conventions: list[ExplicitRequirement] = []
    soft_preferences: list[ExplicitRequirement] = []

    for req in request.explicit_requirements:
        if req.source in {"explicit_host_requirement", "explicit_employer_requirement", "explicit_venue_requirement"}:
            explicit_situational.append(req)
        elif req.source == "customer_personal_boundary":
            personal_boundaries.append(req)
        elif req.source == "safety_or_protective_requirement" or _norm(req.value) == "protective_clothing_required":
            safety_requirements.append(req)
        elif req.source == "confirmed_recurring_requirement":
            recurring_requirements.append(req)
        elif req.source == "temporary_requirement":
            temporary_requirements.append(req)
        elif req.source == "generic_occasion_convention":
            generic_conventions.append(req)
        else:
            soft_preferences.append(req)

    for idx, b in enumerate(request.user_context.personal_boundaries):
        personal_boundaries.append(ExplicitRequirement(
            requirement_id=f"user_boundary_{idx}",
            source="customer_personal_boundary",
            category="boundary",
            value=b,
            hard=True,
        ))

    for idx, dc in enumerate(request.user_context.dress_requirements or ()):
        if dc == "protective_clothing_required":
            safety_requirements.append(ExplicitRequirement(
                requirement_id=f"owner_safety_{idx}",
                source="safety_or_protective_requirement",
                category="safety",
                value=dc,
                hard=True,
            ))
        else:
            recurring_requirements.append(ExplicitRequirement(
                requirement_id=f"owner_dress_{idx}",
                source="confirmed_recurring_requirement",
                category="dress_code",
                value=dc,
                hard=True,
            ))

    for idx, cr in enumerate(request.user_context.comfort_requirements or ()):
        personal_boundaries.append(ExplicitRequirement(
            requirement_id=f"owner_comfort_{idx}",
            source="customer_personal_boundary",
            category="comfort",
            value=cr,
            hard=True,
        ))

    for idx, tr in enumerate(request.temporary_practical_requirements):
        temporary_requirements.append(ExplicitRequirement(
            requirement_id=f"temp_req_{idx}",
            source="temporary_requirement",
            category="practical",
            value=tr,
            hard=True,
        ))

    cid = resolved_occasion.get("canonical_id")
    if cid and cid in _OCCASION_DEFAULT_CONVENTION and not (explicit_situational or recurring_requirements):
        generic_conventions.append(ExplicitRequirement(
            requirement_id=f"convention_{cid}",
            source="generic_occasion_convention",
            category="dress_code",
            value=_OCCASION_DEFAULT_CONVENTION[cid],
            hard=False,
        ))

    if request.desired_expression:
        soft_preferences.append(ExplicitRequirement(
            requirement_id="desired_expression",
            source="optional_aesthetic_preference",
            category="aesthetic",
            value=request.desired_expression,
            hard=False,
        ))

    dc_policy = k13_access.dress_code_requirements(index).get("precedence_policy") or {}
    return {
        "explicit_situational": tuple(explicit_situational),
        "personal_boundaries": tuple(personal_boundaries),
        "safety_requirements": tuple(safety_requirements),
        "recurring_requirements": tuple(recurring_requirements),
        "temporary_requirements": tuple(temporary_requirements),
        "generic_conventions": tuple(generic_conventions),
        "soft_preferences": tuple(soft_preferences),
        "precedence_policy": dc_policy,
    }


def _item_formality_assessment(item: PracticalGarmentItem) -> tuple[str, list[str]]:
    """Assess garment formality from construction, material, detailing, and signals—not category alone."""
    signals = {_norm(s) for s in item.formality_signals}
    construction = _norm(item.construction)
    material = _norm(item.material)
    detailing = _norm(item.detailing)
    reasons: list[str] = []

    if not any([construction, material, detailing, signals, item.silhouette, item.finish]):
        return "unknown", ["Garment construction, material, and detailing are unknown; category alone cannot establish formality."]

    formal_hits = 0
    casual_hits = 0
    if construction in _FORMAL_CONSTRUCTIONS or "tailored" in construction or "structured" in construction:
        formal_hits += 1
        reasons.append(f"construction:{item.construction}")
    if construction in _CASUAL_CONSTRUCTIONS:
        casual_hits += 1
        reasons.append(f"construction:{item.construction}")
    if any(s in signals for s in ("formal", "business_formal", "business_professional", "tailored", "dress_code_formal")):
        formal_hits += 1
    if any(s in signals for s in ("casual", "sporty", "distressed")):
        casual_hits += 1
    if "distressed" in detailing or "ripped" in detailing or "graphic" in detailing:
        casual_hits += 1
        reasons.append(f"detailing:{item.detailing}")
    if material in {"silk", "wool", "worsted wool", "linen_tailored", "cashmere"}:
        formal_hits += 1
        reasons.append(f"material:{item.material}")
    elif material in {"fleece", "denim", "jersey", "sweatshirt"}:
        casual_hits += 1
        reasons.append(f"material:{item.material}")

    if formal_hits > 0 and casual_hits == 0:
        return "elevated_or_formal", reasons
    if casual_hits > 0 and formal_hits == 0:
        return "casual", reasons
    if formal_hits > 0 and casual_hits > 0:
        return "mixed", reasons
    return "smart_or_neutral", reasons


def _effective_budget(request: OccasionPracticalRequest) -> tuple[float | None, str | None, str]:
    if request.max_budget is not None:
        return request.max_budget, request.budget_currency or request.user_context.budget_currency, "temporary_task_information"
    if request.user_context.max_budget is not None:
        return request.user_context.max_budget, request.user_context.budget_currency, "confirmed_persistent"
    return None, request.budget_currency or request.user_context.budget_currency, "missing"


def _evaluate_budget_and_resources(
    request: OccasionPracticalRequest,
    items: tuple[PracticalGarmentItem, ...],
) -> tuple[str, list[str], list[PracticalConflict], dict[str, Any]]:
    conflicts: list[PracticalConflict] = []
    notes: list[str] = []
    max_budget, currency, budget_scope = _effective_budget(request)
    owned_only = request.owned_only
    no_purchase = request.no_purchase
    no_acquisition = request.no_acquisition

    required_subtotals: dict[str, float] = {}
    optional_subtotals: dict[str, float] = {}
    unknown_price_items: list[str] = []
    unowned_items: list[str] = []
    unavailable_items: list[str] = []

    for item in items:
        iid = item.effective_id() or "unnamed_item"
        own = item.effective_ownership_state()
        avail = item.effective_availability_state()

        if own in _OWNED_STATES:
            if avail in _UNAVAILABLE_STATES or avail == "unavailable":
                unavailable_items.append(iid)
                conflicts.append(PracticalConflict(
                    conflict_id=f"unavailable_{iid}",
                    category="ownership_or_availability_conflict",
                    severity="hard",
                    statement=f"Owned item '{iid}' is currently {avail} and cannot be treated as immediately usable.",
                    involved_sources=("wardrobe_availability",),
                    involved_item_ids=(iid,),
                ))
        elif own in {"catalog_item", "saved_item", "favorite_item", "illustrative_item", "unowned"}:
            unowned_items.append(iid)
            if owned_only:
                conflicts.append(PracticalConflict(
                    conflict_id=f"owned_only_{iid}",
                    category="ownership_or_availability_conflict",
                    severity="hard",
                    statement=f"Unowned item '{iid}' ({own}) conflicts with owned-only requirement.",
                    involved_sources=("owned_only",),
                    involved_item_ids=(iid,),
                ))
            if no_acquisition:
                conflicts.append(PracticalConflict(
                    conflict_id=f"no_acquisition_{iid}",
                    category="ownership_or_availability_conflict",
                    severity="hard",
                    statement=f"Unowned item '{iid}' conflicts with explicit no-acquisition requirement.",
                    involved_sources=("no_acquisition",),
                    involved_item_ids=(iid,),
                ))
            if no_purchase and (item.requires_purchase is True or (item.price is not None and item.price > 0)):
                conflicts.append(PracticalConflict(
                    conflict_id=f"no_purchase_{iid}",
                    category="budget_conflict",
                    severity="hard",
                    statement=f"Purchasable item '{iid}' conflicts with explicit no-purchase requirement.",
                    involved_sources=("no_purchase",),
                    involved_item_ids=(iid,),
                ))
            if item.price is None:
                unknown_price_items.append(iid)
            else:
                cur = item.currency or "UNKNOWN_CURRENCY"
                bucket = optional_subtotals if item.optional_item else required_subtotals
                bucket[cur] = bucket.get(cur, 0.0) + float(item.price)
        else:
            # Unknown ownership
            if owned_only:
                unknown_price_items.append(iid)

    # Currency & budget checks
    if len(required_subtotals) > 1:
        conflicts.append(PracticalConflict(
            conflict_id="mixed_currency",
            category="budget_conflict",
            severity="hard",
            statement=f"Mixed currencies ({', '.join(sorted(required_subtotals))}) cannot be silently combined.",
            involved_sources=("item_currencies",),
        ))

    if max_budget is not None:
        for cur, total in required_subtotals.items():
            if cur == "UNKNOWN_CURRENCY" or not currency or cur != currency:
                conflicts.append(PracticalConflict(
                    conflict_id=f"currency_mismatch_{cur}",
                    category="budget_conflict",
                    severity="uncertainty",
                    statement=f"Item currency '{cur}' cannot be compared against budget currency '{currency or 'unspecified'}' without conversion.",
                    involved_sources=("budget_currency",),
                ))
            elif total > max_budget:
                conflicts.append(PracticalConflict(
                    conflict_id=f"over_budget_{cur}",
                    category="budget_conflict",
                    severity="hard",
                    statement=f"Required purchase subtotal {cur} {total:.2f} exceeds maximum budget {cur} {max_budget:.2f}.",
                    involved_sources=(budget_scope,),
                ))
        if max_budget == 0 and unowned_items and not (owned_only or no_acquisition):
            notes.append("Zero monetary budget (0) permits free unowned items unless owned-only or no-acquisition is also required.")

    if unknown_price_items and not owned_only:
        notes.append(f"Affordability cannot be verified because price is unknown for: {', '.join(unknown_price_items)}.")

    if request.inventory_completeness != "complete":
        notes.append("Inventory completeness is partial or unknown; no definitive wardrobe gap can be claimed.")

    status = "conflict" if any(c.severity == "hard" for c in conflicts) else (
        "needs_information" if (unknown_price_items or any(c.severity == "uncertainty" for c in conflicts)) else (
            "supported_with_conditions" if notes else "supported"
        )
    )
    summary = {
        "max_budget": max_budget,
        "budget_currency": currency,
        "budget_scope": budget_scope,
        "required_purchase_subtotals": required_subtotals,
        "optional_purchase_subtotals": optional_subtotals,
        "unknown_price_items": tuple(unknown_price_items),
        "unavailable_items": tuple(unavailable_items),
    }
    return status, notes, conflicts, summary


def _evaluate_weather(
    request: OccasionPracticalRequest,
    items: tuple[PracticalGarmentItem, ...],
) -> tuple[str, list[str], list[PracticalConflict]]:
    weather = request.weather
    exposure = request.exposure or (weather.exposure if weather else None) or "unknown"
    notes: list[str] = []
    conflicts: list[PracticalConflict] = []

    if weather is None or weather.kind == "unknown":
        if exposure == "outdoor":
            return "needs_information", ["Outdoor exposure is specified, but weather observation/forecast is missing."], []
        return "needs_information", ["Weather observation or forecast is missing; environmental suitability remains conditional."], []

    if weather.is_stale:
        return "needs_information", ["Supplied weather data is stale and cannot be treated as current conditions."], []

    if weather.location and request.location and _norm(weather.location) != _norm(request.location):
        return "needs_information", [
            f"Weather observation/forecast location '{weather.location}' does not match request location '{request.location}'."
        ], []

    if weather.kind == "self_reported":
        notes.append("Weather context is temporary customer-reported information, not a verified provider observation.")

    conds = {_norm(c) for c in weather.conditions}
    if exposure == "indoor":
        notes.append("Indoor context limits direct exposure to outdoor rain/wind; indoor climate control remains unverified.")
        return "supported_with_conditions", notes, conflicts

    if "rain" in conds:
        waterproof_items = [i.effective_id() for i in items if "waterproof" in {_norm(p) for p in i.weather_protection}]
        if not waterproof_items and items:
            notes.append("Rain is indicated; material name alone does not prove waterproofing and no verified waterproof item is present.")
    if "heat" in conds or "humidity" in conds:
        breathable_items = [i.effective_id() for i in items if "breathable" in {_norm(p) for p in i.weather_protection}]
        if items and not breathable_items:
            notes.append("Hot/humid conditions indicated; natural fiber name alone does not prove breathability.")
    if "cold" in conds:
        insulated_items = [i.effective_id() for i in items if "insulated" in {_norm(p) for p in i.weather_protection}]
        if items and not insulated_items:
            notes.append("Cold conditions indicated; garment insulation is unverified from category alone.")

    return ("supported_with_conditions" if notes else "supported"), notes, conflicts


def _evaluate_comfort_and_time(
    request: OccasionPracticalRequest,
    items: tuple[PracticalGarmentItem, ...],
) -> tuple[str, str, list[str], list[str], list[PracticalConflict]]:
    comfort_notes: list[str] = []
    time_notes: list[str] = []
    conflicts: list[PracticalConflict] = []
    uc = request.user_context

    needs_non_restrictive = (
        "non_restrictive_fit" in (uc.comfort_requirements or ())
        or "freedom_of_movement" in (uc.comfort_requirements or ())
        or any("tight" in _norm(b) or "restrictive" in _norm(b) for b in uc.personal_boundaries)
    )
    prolonged_standing_or_walking = (
        uc.daily_routine == "mostly_standing"
        or "walking" in (uc.regular_activities or ())
        or any(k in _norm(request.activity) for k in ("walk", "stand", "commut"))
        or any("walk" in _norm(t) or "stand" in _norm(t) for t in request.temporary_practical_requirements)
    )

    for item in items:
        iid = item.effective_id() or "unnamed_item"
        fit_norm = _norm(item.fit)
        if needs_non_restrictive and (fit_norm in _RESTRICTIVE_FITS or _norm(item.movement_ease) == "restrictive"):
            conflicts.append(PracticalConflict(
                conflict_id=f"fit_boundary_{iid}",
                category="personal_boundary_conflict",
                severity="hard",
                statement=f"Item '{iid}' ({item.fit or item.movement_ease}) conflicts with non-restrictive fit requirement.",
                involved_sources=("comfort_requirements",),
                involved_item_ids=(iid,),
            ))
        if prolonged_standing_or_walking and _norm(item.role) in {"footwear", "shoes"}:
            if not item.footwear_support or item.footwear_support == "unknown":
                comfort_notes.append(f"Prolonged walking/standing indicated, but actual comfort/support of '{iid}' cannot be guaranteed from category.")
            elif _norm(item.footwear_support) == "unsupportive" or _norm(item.movement_ease) == "restrictive":
                conflicts.append(PracticalConflict(
                    conflict_id=f"footwear_movement_{iid}",
                    category="movement_or_functional_conflict",
                    severity="hard",
                    statement=f"Footwear '{iid}' ({item.footwear_support}) has an explicit functional limitation conflicting with prolonged walking/standing.",
                    involved_sources=("movement_requirement",),
                    involved_item_ids=(iid,),
                ))
            elif _norm(item.footwear_support) == "heeled" or "heel" in _norm(item.subcategory) or "heel" in _norm(item.name):
                comfort_notes.append(
                    f"Footwear '{iid}' carries a heel label, which alone does not establish discomfort or insufficient support; walking comfort remains conditional."
                )

    if prolonged_standing_or_walking and not any(_norm(i.role) in {"footwear", "shoes"} for i in items):
        comfort_notes.append("Walking/standing requirement makes footwear support and movement ease essential.")

    # Time & maintenance: distinguish temporary hard deadline from recurring styling preference
    if request.preparation_time_minutes is not None:
        effective_prep_minutes = request.preparation_time_minutes
        for item in items:
            iid = item.effective_id() or "unnamed_item"
            if item.already_prepared is True:
                time_notes.append(f"Item '{iid}' is already prepared.")
            elif item.preparation_minutes is not None and item.preparation_minutes > effective_prep_minutes:
                conflicts.append(PracticalConflict(
                    conflict_id=f"prep_time_{iid}",
                    category="time_and_effort_conflict",
                    severity="hard",
                    statement=f"Item '{iid}' requires {item.preparation_minutes} min preparation, exceeding available {effective_prep_minutes} min.",
                    involved_sources=("temporary_preparation_time",),
                    involved_item_ids=(iid,),
                ))
            elif item.preparation_minutes is None:
                time_notes.append(f"Preparation duration for '{iid}' is unknown and cannot be assumed to fit {effective_prep_minutes} min.")
    elif uc.daily_styling_minutes is not None:
        pref_minutes = uc.daily_styling_minutes
        for item in items:
            iid = item.effective_id() or "unnamed_item"
            if item.already_prepared is True:
                time_notes.append(f"Item '{iid}' is already prepared.")
            elif item.preparation_minutes is not None and item.preparation_minutes > pref_minutes:
                time_notes.append(
                    f"Item '{iid}' requires {item.preparation_minutes} min preparation, exceeding recurring styling preference ({pref_minutes} min); actual preparation time for this occasion is unknown."
                )
            elif item.preparation_minutes is None:
                time_notes.append(f"Actual preparation time for this occasion and preparation duration for '{iid}' are unknown; recurring styling preference is {pref_minutes} min.")
        if not time_notes:
            time_notes.append(f"Actual preparation time for this occasion is unknown; recurring styling preference ({pref_minutes} min) is treated as soft context.")
    else:
        effective_prep_minutes = None

    if items and any(not i.care_instructions for i in items):
        time_notes.append("Garment care instructions are unknown for one or more items and remain unknown.")

    comfort_status = "conflict" if any(c.category in {"personal_boundary_conflict", "movement_or_functional_conflict"} for c in conflicts) else (
        "supported_with_conditions" if comfort_notes else ("supported" if items else "needs_information")
    )
    time_status = "conflict" if any(c.category == "time_and_effort_conflict" for c in conflicts) else (
        "supported_with_conditions" if time_notes else ("supported" if request.preparation_time_minutes is not None else "needs_information")
    )
    return comfort_status, time_status, comfort_notes, time_notes, conflicts


def _evaluate_dress_codes_and_conflicts(
    index: Mapping[str, Any],
    reqs: Mapping[str, Any],
    items: tuple[PracticalGarmentItem, ...],
) -> tuple[str, str, list[PracticalConflict], list[str]]:
    conflicts: list[PracticalConflict] = []
    notes: list[str] = []

    hard_dress_reqs = list(reqs["explicit_situational"]) + list(reqs["recurring_requirements"]) + list(reqs["safety_requirements"])
    dc_values = [_slug(r.value).replace("-", "_") for r in hard_dress_reqs if r.category in {"dress_code", "safety", "coverage"}]

    # Check if multiple explicit situational/recurring dress codes conflict with each other
    distinct_dc = set(dc_values)
    if len(distinct_dc) > 1:
        conflicts.append(PracticalConflict(
            conflict_id="conflicting_hard_dress_codes",
            category="dress_requirement_conflict",
            severity="hard",
            statement=f"Multiple hard dress requirements ({', '.join(sorted(distinct_dc))}) must be evaluated together and conflict.",
            involved_sources=tuple(r.source for r in hard_dress_reqs),
        ))

    # Check host/employer/venue vs personal boundary
    boundaries = reqs["personal_boundaries"]
    for hr in hard_dress_reqs:
        for b in boundaries:
            if ("coverage" in _norm(b.value) or "modest" in _norm(b.value)) and _norm(hr.value) in {"cocktail attire", "sleeveless"}:
                conflicts.append(PracticalConflict(
                    conflict_id=f"boundary_vs_{hr.requirement_id}",
                    category="personal_boundary_conflict",
                    severity="hard",
                    statement=f"Explicit requirement '{hr.value}' ({hr.source}) conflicts with personal boundary '{b.value}'.",
                    involved_sources=(hr.source, b.source),
                ))

    if any(_norm(r.value) == "protective_clothing_required" for r in reqs["safety_requirements"]):
        notes.append("Protective clothing required: fashion metadata cannot certify PPE or regulatory compliance.")

    # Formality check on items
    formality_statuses: list[str] = []
    for item in items:
        iid = item.effective_id() or "unnamed_item"
        f_level, f_reasons = _item_formality_assessment(item)
        formality_statuses.append(f_level)
        if f_level == "unknown":
            notes.extend(f_reasons)
        elif f_level == "casual" and any(dc in _FORMAL_DRESS_CODES for dc in distinct_dc):
            conflicts.append(PracticalConflict(
                conflict_id=f"dress_code_casual_{iid}",
                category="dress_requirement_conflict",
                severity="hard",
                statement=f"Item '{iid}' has casual characteristics ({', '.join(f_reasons)}) conflicting with formal dress requirement.",
                involved_sources=("dress_code",),
                involved_item_ids=(iid,),
            ))

    if not items and distinct_dc:
        notes.append("Dress code requirements identified, but no garments supplied to verify compliance.")

    dc_status = "conflict" if any(c.category in {"dress_requirement_conflict", "personal_boundary_conflict"} for c in conflicts) else (
        "needs_information" if (not items or "unknown" in formality_statuses) else (
            "supported_with_conditions" if notes else "supported"
        )
    )
    formality_status = "conflict" if any(c.category == "dress_requirement_conflict" for c in conflicts) else (
        "needs_information" if (not items or "unknown" in formality_statuses) else "supported"
    )
    return dc_status, formality_status, conflicts, notes


def _evaluate_alternatives(
    index: Mapping[str, Any],
    request: OccasionPracticalRequest,
    reqs: Mapping[str, Any],
) -> tuple[tuple[PracticalAlternativeEvaluation, ...], bool]:
    if not request.alternatives:
        return (), False

    preserved_ids = set(request.preserved_item_ids) | set(request.selected_item_ids)
    evals: list[PracticalAlternativeEvaluation] = []
    any_valid = False

    for alt in request.alternatives:
        if alt.conceptual_only:
            evals.append(PracticalAlternativeEvaluation(
                alternative_id=alt.alternative_id,
                kind=alt.kind,
                status="supported_with_conditions",
                conceptual_only=True,
                remaining_limitations=("Conceptual guidance only; not an executable garment alternative.",),
            ))
            continue

        base_items = {i.effective_id(): i for i in request.items if i.effective_id()}
        replaced = tuple(rid for rid in alt.replaces_item_ids if rid in base_items)
        removed = tuple(rid for rid in alt.removes_item_ids if rid in base_items)

        alt_conflicts: list[PracticalConflict] = []
        for pid in preserved_ids:
            if pid in replaced or pid in removed:
                alt_conflicts.append(PracticalConflict(
                    conflict_id=f"preserved_conflict_{pid}",
                    category="selected_garment_preservation_conflict",
                    severity="hard",
                    statement=f"Alternative '{alt.alternative_id}' modifies preserved/selected item '{pid}'.",
                    involved_item_ids=(pid,),
                ))

        candidate_items = [
            i for iid, i in base_items.items()
            if iid not in replaced and iid not in removed
        ] + list(alt.items) + list(alt.adds_items)
        cand_tuple = tuple(candidate_items)

        _, _, dc_conflicts, _ = _evaluate_dress_codes_and_conflicts(index, reqs, cand_tuple)
        _, _, budget_conflicts, _ = _evaluate_budget_and_resources(request, cand_tuple)
        _, _, _, _, comfort_time_conflicts = _evaluate_comfort_and_time(request, cand_tuple)

        all_conflicts = tuple(alt_conflicts + dc_conflicts + budget_conflicts + comfort_time_conflicts)
        hard_conflicts = [c for c in all_conflicts if c.severity == "hard"]
        status = "conflict" if hard_conflicts else "supported"
        if not hard_conflicts:
            any_valid = True

        evals.append(PracticalAlternativeEvaluation(
            alternative_id=alt.alternative_id,
            kind=alt.kind,
            status=status,
            conceptual_only=False,
            preserved_items=tuple(i.effective_id() for i in cand_tuple if i.effective_id() in preserved_ids),
            replaced_items=replaced,
            added_items=tuple(i.effective_id() for i in list(alt.items) + list(alt.adds_items) if i.effective_id()),
            removed_items=removed,
            actual_improvement=alt.tradeoffs if not hard_conflicts else (),
            remaining_limitations=("Hard practical conflict remains in alternative.",) if hard_conflicts else (),
            conflicts=all_conflicts,
        ))

    no_valid_alt = len(request.alternatives) > 0 and not any_valid
    return tuple(evals), no_valid_alt


def _evaluate_multi_context(
    index: Mapping[str, Any],
    request: OccasionPracticalRequest,
) -> dict[str, Any]:
    if not request.contexts:
        return {"active": False, "trip_duration_days": request.trip_duration_days, "contexts": []}

    context_results: list[dict[str, Any]] = []
    conflicts: list[str] = []
    for ctx in request.contexts:
        sub_req = replace(
            request,
            purpose="complete_outfit_evaluation",
            occasion=ctx.occasion,
            operational_vocabulary=ctx.operational_vocabulary,
            operational_code=ctx.operational_code,
            activity=ctx.activity,
            venue=ctx.venue,
            exposure=ctx.exposure,
            explicit_requirements=ctx.explicit_requirements,
            weather=ctx.weather or request.weather,
            preparation_time_minutes=ctx.preparation_time_minutes or request.preparation_time_minutes,
            duration_hours=ctx.duration_hours,
            contexts=(),
            alternatives=(),
        )
        sub_eval = evaluate_occasion_practical(sub_req)
        context_results.append({
            "context_id": ctx.context_id,
            "occasion": sub_eval.resolved_occasion.get("canonical_id") or ctx.occasion,
            "status": sub_eval.overall_status,
            "conflicts": [c.statement for c in sub_eval.conflicts],
        })
        if sub_eval.overall_status == "conflict":
            conflicts.append(f"Context '{ctx.context_id}' has practical conflicts.")

    statuses = {r["status"] for r in context_results}
    overall = "conflict" if "conflict" in statuses else (
        "needs_information" if "needs_information" in statuses else (
            "supported_with_conditions" if "supported_with_conditions" in statuses or len(statuses) > 1 else "supported"
        )
    )
    notes: list[str] = []
    if request.trip_duration_days is not None and request.trip_duration_days > 1:
        care_items = [
            i.effective_id() or "unnamed_item"
            for i in request.items
            if any(k in _norm(c) for c in i.care_instructions for k in ("dry_clean", "hand_wash", "delicate"))
        ]
        no_laundry = any("no_laundry" in _norm(t) or "no laundry" in _norm(t) for t in request.temporary_practical_requirements)
        if care_items:
            notes.append(
                f"Multi-day trip ({request.trip_duration_days} days) includes special-care items ({', '.join(care_items)}); care/rewear feasibility is conditional."
            )
            if overall == "supported":
                overall = "supported_with_conditions"
        if no_laundry and request.items and len(request.items) < request.trip_duration_days:
            single_wear_required = any(
                "single wear" in _norm(t) or "daily fresh" in _norm(t)
                for t in request.temporary_practical_requirements
            )
            if single_wear_required:
                conflicts.append(
                    f"Available item count ({len(request.items)}) is fewer than {request.trip_duration_days}-day trip duration with explicit single-wear and no-laundry requirements."
                )
                overall = "conflict"
            else:
                notes.append(
                    f"Multi-day trip ({request.trip_duration_days} days) with no laundry access and {len(request.items)} supplied item(s); rewear suitability without cleaning is conditional and packing sufficiency is not claimed."
                )
                if overall == "supported":
                    overall = "supported_with_conditions"
        notes.append(f"Trip duration ({request.trip_duration_days} days) evaluated without claiming packing sufficiency.")
    elif request.trip_duration_days is not None:
        notes.append(f"Trip duration ({request.trip_duration_days} days) preserved as contextual constraint; packing sufficiency is not claimed.")

    return {
        "active": True,
        "overall_status": overall,
        "trip_duration_days": request.trip_duration_days,
        "contexts": context_results,
        "cross_context_conflicts": conflicts,
        "limitations": notes,
    }


def _user_model_consumption_report(request: OccasionPracticalRequest) -> tuple[dict[str, Any], ...]:
    uc = request.user_context
    has_owner = uc.owner_context is not None
    return (
        {
            "subject": "understanding_the_person",
            "field": "confirmed_occupation",
            "classification": "projected_context_only" if uc.confirmed_occupation else "unknown",
        },
        {
            "subject": "goals_and_desired_change",
            "field": "goals_and_desired_expression",
            "classification": "actually_consumed" if (uc.goals or request.desired_expression or uc.desired_expression) else "unknown",
        },
        {
            "subject": "preferences_and_style_identity",
            "field": "preferred_aesthetics",
            "classification": "actually_consumed" if uc.preferred_aesthetics else "unknown",
        },
        {
            "subject": "preferences_and_style_identity",
            "field": "preferred_fits_and_colors",
            "classification": "available_but_unused" if (uc.preferred_fits or uc.preferred_colors) else "unknown",
        },
        {
            "subject": "lifestyle_context_and_constraints",
            "field": "structured_lifestyle_budget_and_time",
            "classification": "actually_consumed" if (uc.daily_routine or uc.regular_activities or uc.comfort_requirements or uc.dress_requirements or uc.max_budget is not None or uc.daily_styling_minutes is not None) else ("projected_context_only" if has_owner else "unknown"),
        },
        {
            "subject": "lifestyle_context_and_constraints",
            "field": "lifestyleNote_and_practicalRestrictions",
            "classification": "provided_uninterpreted" if (uc.lifestyle_note or uc.practical_restrictions) else "not_applicable",
        },
        {
            "subject": "evidence_confidence_and_uncertainty",
            "field": "source_and_temporary_scope",
            "classification": "actually_consumed",
        },
        {
            "subject": "corrections_history_and_evolution",
            "field": "temporary_context",
            "classification": "temporary_task_information" if request.temporary_context else "not_applicable",
        },
        {
            "subject": "behavioral_learning",
            "field": "behavioral_signals",
            "classification": "available_but_unused" if uc.behavioral_signals else "not_applicable",
        },
    )


def _clarification_questions(
    request: OccasionPracticalRequest,
    resolved_occasion: Mapping[str, Any],
    reqs: Mapping[str, Any],
    conflicts: tuple[PracticalConflict, ...],
) -> tuple[k10.GarmentQuestion, ...]:
    answered = set(request.temporary_context.get("answered_questions", ()))
    questions: list[k10.GarmentQuestion] = []

    if not request.occasion:
        questions.append(k10.GarmentQuestion(
            question_id="specify_occasion",
            prompt="What is the occasion or setting?",
            reason="The requested setting changes applicable context requirements.",
            affects=("occasion_taxonomy_and_relationships", "dress_code_intelligence"),
            kind="text",
        ))

    if resolved_occasion.get("ambiguous"):
        questions.append(k10.GarmentQuestion(
            question_id="clarify_occasion_meaning",
            prompt="Does this label refer to a dress code requirement or a specific occasion?",
            reason="Ambiguous occasion label changes contextual requirements.",
            affects=("occasion_taxonomy_and_relationships", "dress_code_intelligence"),
            kind="choice",
            options=("dress_code", "specific_occasion"),
        ))

    if not (reqs["explicit_situational"] or reqs["recurring_requirements"]):
        questions.append(k10.GarmentQuestion(
            question_id="specify_dress_code",
            prompt="Is there a specified dress code for this occasion?",
            reason="Explicit dress requirements take precedence over generic occasion conventions.",
            affects=("dress_code_intelligence",),
            kind="text",
        ))

    if (request.exposure is None or request.exposure == "unknown") and (request.weather is None or request.weather.exposure in (None, "unknown")):
        questions.append(k10.GarmentQuestion(
            question_id="indoor_or_outdoor",
            prompt="Will you be indoors or outdoors?",
            reason="Environmental exposure determines weather and footwear suitability.",
            affects=("weather_climate_and_seasonal_intelligence",),
            kind="choice",
            options=("indoor", "outdoor", "mixed"),
        ))

    if request.max_budget is None and request.user_context.max_budget is None and not (request.owned_only or request.no_purchase):
        questions.append(k10.GarmentQuestion(
            question_id="clarify_budget",
            prompt="What is your maximum budget and currency (for example, 5000 INR), or do you want wardrobe-only options?",
            reason="Price feasibility cannot be checked without an amount and currency.",
            affects=("budget_and_affordability_intelligence",),
            kind="text",
        ))

    if any(i.effective_availability_state() == "unknown" and i.effective_ownership_state() in _OWNED_STATES for i in request.items):
        questions.append(k10.GarmentQuestion(
            question_id="confirm_garment_availability",
            prompt="Is this garment currently available to wear?",
            reason="Ownership does not prove immediate availability.",
            affects=("wardrobe_availability_and_resource_intelligence",),
            kind="choice",
            options=("available", "unavailable"),
        ))

    return tuple(q for q in questions if q.question_id not in answered)[:3]


def _consume_lower_evaluator_findings(
    request: OccasionPracticalRequest,
) -> tuple[list[PracticalConflict], list[str], dict[str, int]]:
    """Consume K9-K12 findings so lower-level conflicts and limitations affect K13 decisions."""
    lower_conflicts: list[PracticalConflict] = []
    lower_notes: list[str] = []
    counts = {
        "k9": len(request.k9_findings),
        "k10": len(request.k10_findings),
        "k11": len(request.k11_findings),
        "k12": len(request.k12_findings),
    }
    for layer, findings in (
        ("k9", request.k9_findings),
        ("k10", request.k10_findings),
        ("k11", request.k11_findings),
        ("k12", request.k12_findings),
    ):
        for idx, entry in enumerate(findings):
            status = _norm(entry.get("status") or entry.get("overall_status")) if isinstance(entry, Mapping) else _norm(getattr(entry, "status", None) or getattr(entry, "overall_status", None))
            statement = (entry.get("statement") or entry.get("summary")) if isinstance(entry, Mapping) else (getattr(entry, "statement", None) or getattr(entry, "summary", None))
            limitations = (entry.get("limitations") or entry.get("conditional_limitations") or ()) if isinstance(entry, Mapping) else (getattr(entry, "limitations", ()) or getattr(entry, "conditional_limitations", ()) or ())
            raw_conflicts = (entry.get("conflicts") or entry.get("explicit_conflicts") or ()) if isinstance(entry, Mapping) else (getattr(entry, "conflicts", ()) or getattr(entry, "explicit_conflicts", ()) or ())
            if status in {"conflict", "blocked"} or raw_conflicts:
                msg = str(statement or (raw_conflicts[0] if raw_conflicts else f"{layer.upper()} finding reported {status}."))
                lower_conflicts.append(PracticalConflict(
                    conflict_id=f"{layer}_finding_{idx}",
                    category="lower_evaluator_conflict",
                    severity="hard",
                    statement=msg,
                    involved_sources=(layer,),
                ))
            elif status in {"supported_with_conditions", "needs_information"} and statement:
                lower_notes.append(f"{layer.upper()}: {statement}")
            for lim in limitations:
                if lim:
                    lower_notes.append(f"{layer.upper()}: {lim}")
    return lower_conflicts, lower_notes, counts


def evaluate_occasion_practical(request: OccasionPracticalRequest) -> OccasionPracticalEvaluation:
    """Execute bounded K13.2 occasion, lifestyle, and practical evaluation."""
    index = dict(request.evaluation_index) if request.evaluation_index is not None else corpus.build_index(corpus.load_documents())
    resolved_occasion = _resolve_occasion_context(index, request)
    reqs = _collect_requirements(index, request, resolved_occasion)

    # Knowledge eligibility per subject
    subject_dimensions: dict[str, k10.GarmentDimension] = {}
    all_claims: list[dict[str, Any]] = []
    all_evidence: list[dict[str, Any]] = []
    ineligible_essential: list[str] = []
    omitted_optional: list[str] = []

    eligibility_map: dict[str, tuple[bool, tuple[dict[str, Any], ...], tuple[dict[str, Any], ...], str | None]] = {}
    for subject in K13_SUBJECTS:
        ok, claims, ev, reason = _subject_claim_bundle(index, subject, request.knowledge_eligibility)
        eligibility_map[subject] = (ok, claims, ev, reason)
        if ok:
            all_claims.extend(claims)
            all_evidence.extend(ev)
        elif subject in _ESSENTIAL_SUBJECTS:
            ineligible_essential.append(f"{subject}:{reason}")
        else:
            omitted_optional.append(subject)

    if ineligible_essential:
        for subject in K13_SUBJECTS:
            ok, claims, ev, reason = eligibility_map[subject]
            subject_dimensions[subject] = k10.GarmentDimension(
                status="knowledge_unavailable" if not ok else "supported_with_conditions",
                findings=(),
                limitations=(f"Essential K13 knowledge ineligible ({', '.join(ineligible_essential)}).",),
                claim_refs=claims if ok else (),
                evidence_refs=ev if ok else (),
            )
        return OccasionPracticalEvaluation(
            contract_version=EVALUATION_VERSION,
            evaluation_purpose=request.purpose,
            overall_status="knowledge_unavailable",
            summary="Essential K13 knowledge is ineligible under current eligibility policy.",
            resolved_occasion=resolved_occasion,
            relevant_requirements=reqs,
            subject_findings=subject_dimensions,
            actual_information_consumed=(),
            information_available_but_unused=(),
            missing_information={"essential": tuple(ineligible_essential), "optional": ()},
            contextual_suitability_findings=(),
            practical_feasibility_findings=(),
            conflicts=(),
            conditional_limitations=("Knowledge eligibility failed closed.",),
            actual_alternative_evaluations=(),
            multi_context_findings={"active": False},
            preserved_item_identities=tuple(dict.fromkeys(request.preserved_item_ids + request.selected_item_ids)),
            clarification_questions=(),
            claim_references=(),
            evidence_references=(),
            knowledge_eligibility_state={"customer_eligible": False, "synthetic_internal": request.knowledge_eligibility.synthetic_internal, "ineligible_essential": ineligible_essential},
            contextual_information_scope={"user_state_mutated": False, "temporary_scope": True},
            user_model_consumption=_user_model_consumption_report(request),
            lower_evaluator_consumption={"k9": len(request.k9_findings), "k10": len(request.k10_findings), "k11": len(request.k11_findings), "k12": len(request.k12_findings)},
        )

    # Core evaluations
    dc_status, formality_status, dc_conflicts, dc_notes = _evaluate_dress_codes_and_conflicts(index, reqs, request.items)
    budget_status, budget_notes, budget_conflicts, budget_summary = _evaluate_budget_and_resources(request, request.items)
    weather_status, weather_notes, weather_conflicts = _evaluate_weather(request, request.items)
    comfort_status, time_status, comfort_notes, time_notes, ct_conflicts = _evaluate_comfort_and_time(request, request.items)
    alt_evals, no_valid_alt = _evaluate_alternatives(index, request, reqs)
    multi_ctx = _evaluate_multi_context(index, request)
    lower_conflicts, lower_notes, lower_counts = _consume_lower_evaluator_findings(request)

    all_conflicts = tuple(dc_conflicts + budget_conflicts + weather_conflicts + ct_conflicts + lower_conflicts)
    cid = resolved_occasion.get("canonical_id")

    # Build findings for all 16 subjects
    def _make_dim(subj: str, status: str, stmt: str, lims: tuple[str, ...] = ()) -> k10.GarmentDimension:
        ok, claims, ev, reason = eligibility_map[subj]
        if not ok:
            return k10.GarmentDimension(status="knowledge_unavailable", limitations=(f"Optional subject omitted ({reason}).",))
        finding = k10.GarmentFinding(subject=subj, status=status, statement=stmt, claim_refs=claims, evidence_refs=ev, limitations=lims)
        return k10.GarmentDimension(status=status, findings=(finding,), limitations=lims, claim_refs=claims, evidence_refs=ev)

    subject_dimensions["occasion_and_context_fundamentals"] = _make_dim(
        "occasion_and_context_fundamentals",
        "supported" if cid else "needs_information",
        f"Evaluated purpose '{request.purpose}' with occasion resolution '{resolved_occasion['resolution']}'.",
    )
    subject_dimensions["occasion_taxonomy_and_relationships"] = _make_dim(
        "occasion_taxonomy_and_relationships",
        "needs_information" if resolved_occasion.get("ambiguous") or not cid else "supported",
        f"Resolved occasion '{resolved_occasion.get('query')}' -> canonical '{cid}' ({resolved_occasion.get('mapping_kind')}).",
    )
    subject_dimensions["dress_code_intelligence"] = _make_dim(
        "dress_code_intelligence", dc_status,
        "Evaluated explicit situational, recurring, and safety dress requirements together without unsupported hierarchy.",
        tuple(dc_notes),
    )
    subject_dimensions["formality_and_situational_appropriateness"] = _make_dim(
        "formality_and_situational_appropriateness", formality_status,
        "Evaluated garment formality from construction, material, detailing, and signals rather than category alone.",
    )
    prof_status = "supported_with_conditions" if (cid in _WORKPLACE_OCCASIONS or request.user_context.work_environment) else "not_applicable"
    subject_dimensions["professional_and_workplace_intelligence"] = _make_dim(
        "professional_and_workplace_intelligence",
        "supported_with_conditions" if prof_status != "not_applicable" else "supported_with_conditions",
        "Professional context evaluated without inferring occupation from temporary selection or formality from interview/remote labels.",
    )
    social_note = "Cultural claims requiring review are not promoted without eligibility."
    subject_dimensions["social_festive_and_cultural_occasions"] = _make_dim(
        "social_festive_and_cultural_occasions",
        "supported_with_conditions" if (cid in _SOCIAL_FESTIVE_CULTURAL_OCCASIONS or request.cultural_or_regional_context) else "supported_with_conditions",
        "Social/festive/cultural context evaluated without inferring identity or inventing restrictions.",
        (social_note,),
    )
    has_lifestyle = any([
        request.user_context.daily_routine, request.user_context.work_environment,
        request.user_context.regular_activities, request.user_context.comfort_requirements,
    ])
    subject_dimensions["lifestyle_and_daily_routine_intelligence"] = _make_dim(
        "lifestyle_and_daily_routine_intelligence",
        "supported" if has_lifestyle else "needs_information",
        "Structured OwnerContext lifestyle fields evaluated; free-text notes remain uninterpreted.",
    )
    subject_dimensions["weather_climate_and_seasonal_intelligence"] = _make_dim(
        "weather_climate_and_seasonal_intelligence", weather_status,
        "Environmental conditions evaluated with strict separation of observation, forecast, climate, and exposure.",
        tuple(weather_notes),
    )
    subject_dimensions["comfort_movement_and_functional_intelligence"] = _make_dim(
        "comfort_movement_and_functional_intelligence", comfort_status,
        "Movement, fit boundaries, and footwear functionality evaluated separately from visual suitability.",
        tuple(comfort_notes),
    )
    subject_dimensions["time_effort_and_maintenance_intelligence"] = _make_dim(
        "time_effort_and_maintenance_intelligence", time_status,
        "Request preparation time evaluated separately from recurring styling/maintenance effort and unknown care.",
        tuple(time_notes),
    )
    subject_dimensions["budget_and_affordability_intelligence"] = _make_dim(
        "budget_and_affordability_intelligence", budget_status,
        "Budget, currency, zero-budget, owned-only, and no-purchase semantics evaluated distinctly.",
        tuple(budget_notes),
    )
    subject_dimensions["wardrobe_availability_and_resource_intelligence"] = _make_dim(
        "wardrobe_availability_and_resource_intelligence",
        "conflict" if budget_summary["unavailable_items"] else ("supported_with_conditions" if request.items else "needs_information"),
        "Ownership and immediate availability evaluated separately; partial inventory prevents definitive gap claims.",
    )
    subject_dimensions["travel_and_multi_context_intelligence"] = _make_dim(
        "travel_and_multi_context_intelligence",
        multi_ctx.get("overall_status", "supported_with_conditions") if multi_ctx.get("active") else "supported_with_conditions",
        "Multi-context evaluation checks each context independently and preserves trip duration without packing optimization.",
        tuple(multi_ctx.get("limitations", ())),
    )
    subject_dimensions["personal_goals_preferences_and_adaptation"] = _make_dim(
        "personal_goals_preferences_and_adaptation",
        "supported_with_conditions" if (request.desired_expression or request.user_context.preferred_aesthetics or request.user_context.goals) else "needs_information",
        "Personal goals and desired expression adapted alongside hard practical requirements.",
    )
    subject_dimensions["practical_conflicts_tradeoffs_and_alternatives"] = _make_dim(
        "practical_conflicts_tradeoffs_and_alternatives",
        "no_alternative" if no_valid_alt else ("conflict" if all_conflicts else "supported"),
        f"Detected {len(all_conflicts)} practical conflict(s) and evaluated {len(alt_evals)} alternative(s).",
    )
    subject_dimensions["contextual_evidence_uncertainty_and_evolution"] = _make_dim(
        "contextual_evidence_uncertainty_and_evolution",
        "supported",
        "Evidence sources, temporary scope, and UserState non-mutation invariants preserved.",
    )

    # Overall status
    if any(c.severity == "hard" for c in all_conflicts) or multi_ctx.get("overall_status") == "conflict":
        overall_status = "conflict"
    elif no_valid_alt:
        overall_status = "no_alternative"
    elif any(d.status == "needs_information" for d in subject_dimensions.values()):
        overall_status = "needs_information"
    elif any(d.status == "supported_with_conditions" for d in subject_dimensions.values()):
        overall_status = "supported_with_conditions"
    else:
        overall_status = "supported"

    missing_essential: list[str] = []
    if not cid:
        missing_essential.append("canonical_occasion")
    if request.weather is None or request.weather.is_stale or request.weather.kind == "unknown":
        missing_essential.append("current_weather")
    if not request.items and request.purpose != "general_contextual_guidance":
        missing_essential.append("garment_items")

    questions = _clarification_questions(request, resolved_occasion, reqs, all_conflicts)
    consumed: list[str] = []
    if request.occasion or request.operational_code:
        consumed.append("occasion_context")
    if request.items:
        consumed.append("garment_items")
    if request.weather is not None:
        consumed.append("weather_context")
    if has_lifestyle:
        consumed.append("structured_lifestyle")
    if budget_summary["max_budget"] is not None or request.owned_only or request.no_purchase or request.no_acquisition:
        consumed.append("budget_and_ownership_constraints")
    if any(lower_counts.values()):
        consumed.append("lower_evaluator_findings")
    if request.user_context.daily_styling_minutes is not None:
        consumed.append("daily_styling_minutes")

    unused: list[str] = []
    if request.user_context.lifestyle_note or request.user_context.practical_restrictions:
        unused.append("free_text_lifestyle_or_practical_notes")
    if request.user_context.behavioral_signals:
        unused.append("behavioral_signals")

    return OccasionPracticalEvaluation(
        contract_version=EVALUATION_VERSION,
        evaluation_purpose=request.purpose,
        overall_status=overall_status,
        summary=f"K13.2 evaluation ({overall_status}) for occasion '{cid or resolved_occasion.get('query') or 'unspecified'}'.",
        resolved_occasion=resolved_occasion,
        relevant_requirements=reqs,
        subject_findings=subject_dimensions,
        actual_information_consumed=tuple(consumed),
        information_available_but_unused=tuple(unused),
        missing_information={"essential": tuple(missing_essential), "optional": ()},
        contextual_suitability_findings=tuple(
            f for s in ("occasion_and_context_fundamentals", "dress_code_intelligence", "formality_and_situational_appropriateness")
            for f in subject_dimensions[s].findings
        ),
        practical_feasibility_findings=tuple(
            f for s in ("weather_climate_and_seasonal_intelligence", "comfort_movement_and_functional_intelligence", "time_effort_and_maintenance_intelligence", "budget_and_affordability_intelligence", "wardrobe_availability_and_resource_intelligence")
            for f in subject_dimensions[s].findings
        ),
        conflicts=all_conflicts,
        conditional_limitations=tuple(dict.fromkeys(dc_notes + budget_notes + weather_notes + comfort_notes + time_notes + lower_notes)),
        actual_alternative_evaluations=alt_evals,
        multi_context_findings=multi_ctx,
        preserved_item_identities=tuple(dict.fromkeys(request.preserved_item_ids + request.selected_item_ids)),
        clarification_questions=questions,
        claim_references=_unique_dicts(all_claims),
        evidence_references=_unique_dicts(all_evidence),
        knowledge_eligibility_state={
            "customer_eligible": False,
            "synthetic_internal": request.knowledge_eligibility.synthetic_internal,
            "omitted_optional_subjects": omitted_optional,
        },
        contextual_information_scope={
            "user_state_mutated": False,
            "temporary_scope": True,
            "one_time_event_does_not_confirm_preference": True,
        },
        user_model_consumption=_user_model_consumption_report(request),
        lower_evaluator_consumption=lower_counts,
    )


@dataclass(frozen=True)
class OccasionPracticalInteraction:
    request: OccasionPracticalRequest
    evaluation: OccasionPracticalEvaluation
    answers: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(cls, request: OccasionPracticalRequest) -> OccasionPracticalInteraction:
        return cls(request=request, evaluation=evaluate_occasion_practical(request))

    def answer(self, question_id: str, value: str) -> OccasionPracticalInteraction:
        question = next((q for q in self.evaluation.clarification_questions if q.question_id == question_id), None)
        if question is None:
            raise ValueError(f"Unknown or unasked question: {question_id}")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Answer must be non-empty.")
        if question.kind == "choice" and question.options and value not in question.options:
            raise ValueError(f"Unsupported answer '{value}' for {question_id}.")

        req = self.request
        temp = dict(req.temporary_context)
        answered = list(temp.get("answered_questions", ()))
        answered.append(question_id)
        temp["answered_questions"] = answered
        clarification_answers = dict(temp.get("clarification_answers", {}) or {})
        clarification_answers[question_id] = value
        temp["clarification_answers"] = clarification_answers

        if question_id == "specify_occasion":
            req = replace(req, occasion=value.strip(), temporary_context=temp)
        elif question_id == "indoor_or_outdoor":
            req = replace(req, exposure=value, temporary_context=temp)
        elif question_id == "clarify_budget":
            if value.strip().casefold() in {"wardrobe only", "existing wardrobe only", "no purchase"}:
                temp["request_budget_source"] = "temporary_clarification"
                req = replace(req, owned_only=True, no_purchase=True, temporary_context=temp)
                return OccasionPracticalInteraction(req, evaluate_occasion_practical(req), self.answers + ((question_id, value),))
            match = re.fullmatch(r"\s*(\d+(?:\.\d{1,2})?)\s+([A-Za-z]{3})\s*", value)
            amount = float(match.group(1)) if match else -1
            currency = match.group(2).upper() if match else ""
            if amount < 0 or amount > 1_000_000 or currency not in CURRENCIES:
                raise ValueError("Enter a non-negative amount up to 1000000 and a supported currency code.")
            temp["request_budget_source"] = "temporary_clarification"
            req = replace(req, max_budget=amount, budget_currency=currency, temporary_context=temp)
        elif question_id == "specify_dress_code":
            new_req = ExplicitRequirement(
                requirement_id="clarified_dress_code",
                source="temporary_requirement",
                category="dress_code",
                value=value,
                hard=True,
            )
            req = replace(req, explicit_requirements=req.explicit_requirements + (new_req,), temporary_context=temp)
        elif question_id == "clarify_occasion_meaning":
            temp["occasion_disambiguation"] = value
            req = replace(req, temporary_context=temp)
        elif question_id == "confirm_garment_availability":
            updated_items = tuple(
                replace(i, availability_state=value) if i.effective_availability_state() == "unknown" else i
                for i in req.items
            )
            req = replace(req, items=updated_items, temporary_context=temp)
        else:
            req = replace(req, temporary_context=temp)

        return OccasionPracticalInteraction(
            request=req,
            evaluation=evaluate_occasion_practical(req),
            answers=self.answers + ((question_id, value),),
        )

    def correct_requirement(
        self,
        *,
        exposure: str | None = None,
        max_budget: float | None = None,
        owned_only: bool | None = None,
        preparation_time_minutes: int | None = None,
    ) -> OccasionPracticalInteraction:
        req = self.request
        if exposure is not None:
            req = replace(req, exposure=exposure)
        if max_budget is not None:
            req = replace(req, max_budget=max_budget)
        if owned_only is not None:
            req = replace(req, owned_only=owned_only)
        if preparation_time_minutes is not None:
            req = replace(req, preparation_time_minutes=preparation_time_minutes)
        return OccasionPracticalInteraction(
            request=req,
            evaluation=evaluate_occasion_practical(req),
            answers=self.answers,
        )


__all__ = [
    "EVALUATION_PURPOSES",
    "EVALUATION_VERSION",
    "ExplicitRequirement",
    "K13_SUBJECTS",
    "MultiContextSpec",
    "OVERALL_STATUSES",
    "OVERALL_STATUS_PRECEDENCE",
    "OccasionKnowledgeEligibility",
    "OccasionPracticalEvaluation",
    "OccasionPracticalInteraction",
    "OccasionPracticalRequest",
    "PracticalAlternativeEvaluation",
    "PracticalAlternativeSpec",
    "PracticalConflict",
    "PracticalGarmentItem",
    "PracticalUserContext",
    "USER_MODEL_SUBJECTS",
    "WeatherContext",
    "evaluate_occasion_practical",
    "decision_request_context",
]
