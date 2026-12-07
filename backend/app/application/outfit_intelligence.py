"""Internal complete-outfit decision intelligence over K11.1, K9, K10, and M2."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Mapping

from app.application import color_intelligence as k9
from app.application import garment_intelligence as k10
from app.data.ffo import corpus, garment_access, outfit_access
from app.domain.learning_controls import LearningControls
from app.domain.services.analysis_rules import FeedbackContext

EVALUATION_VERSION = "k11.2.v1"
OVERALL_STATUSES = (
    "supported", "supported_with_conditions", "needs_information", "conflict",
    "blocked", "no_alternative", "knowledge_unavailable",
)
OVERALL_STATUS_PRECEDENCE = (
    "blocked", "conflict", "knowledge_unavailable", "needs_information",
    "no_alternative", "supported_with_conditions", "supported",
)
K11_SUBJECTS = outfit_access.K11_SUBJECTS
INFORMATION_STATES = ("confirmed", "observed", "estimated", "accepted_estimate", "unknown")

SUBJECT_CLAIM_IDS = {
    "outfit_fundamentals_composition": ("complete-outfit-not-fixed-slots", "flexible-roles", "multiple-layers-and-accessories"),
    "garment_combination": ("top-bottom-conditional", "main-outer-layered-with", "full-body-with-outer-layer", "bottom-footwear-conditional", "construction-conflicts", "compatible-alternatives-not-equivalent"),
    "outfit_color_coordination": ("color-role-reuse", "visual-continuity", "color-substitution-preserves-direction"),
    "fit_silhouette_proportion": ("upper-lower-volume", "fitted-relaxed-conditional", "structured-flowing-conditional", "length-waist-hem-shoulder", "proportion-emphasis-contrast"),
    "layering": ("layer-ordering-conditional", "open-closed-layers", "length-hem-neckline-sleeve", "bulk-ease-movement", "add-remove-layer-conditional"),
    "material_texture_pattern": ("surface-and-weight-relationships", "solid-patterned-coordination", "pattern-scale-direction-repetition", "material-pattern-identity-separation"),
    "footwear": ("footwear-role-conditional", "construction-and-coverage", "hem-color-material-movement", "footwear-alternatives-not-equivalent"),
    "accessories": ("functional-decorative-purpose", "placement-scale-emphasis", "multiple-accessory-coordination", "accessory-substitution-removal", "conditional-examples"),
    "complete_appearance": ("eyewear-facial-styling-direction", "neckline-hair-jewelry", "grooming-aesthetic-direction", "personal-color-combined-emphasis"),
    "style_identity_aesthetic": ("aesthetic-direction-conditional", "garment-roles-formality", "style-preserving-substitution", "aesthetic-transformation-conditional"),
    "occasion_lifestyle_practical": ("requirements-condition-composition", "hard-and-conditional-requirements-distinct", "actual-requirements-remain-authoritative"),
    "outfit_templates_formulas": ("formula-conditional-not-owned",),
    "wardrobe_based_creation": ("anchor-preserve-selected", "required-optional-missing", "reuse-rotation-gaps-upgrades", "no-purchase-and-alternatives"),
    "refinement_transformation_alternatives": ("transformation-requires-reevaluation",),
    "evidence_confidence_limitations": ("evidence-classes", "independent-findings-not-percentages", "ranking-score-not-calibrated-confidence", "unknown-not-verified-compatible", "conflict-and-limitations"),
    "feedback_history_learning": ("interaction-and-reaction-levels", "no-single-event-permanent-preference", "combination-vs-garment-feedback", "correction-and-reversal"),
}

SUPPORTED_USER_MODEL_FIELDS = (
    "preferred_colors", "disliked_colors", "color_exclusions", "preferred_aesthetics", "disliked_aesthetics",
    "style_identity", "preferred_materials", "excluded_materials", "preferred_patterns", "disliked_patterns",
    "preferred_garment_categories", "excluded_garment_categories", "preferred_fits", "preferred_fits_by_category",
    "preferred_silhouettes", "occasion", "dress_requirements", "comfort_requirements", "daily_routine",
    "work_environment", "regular_activities", "goals", "desired_outcome", "desired_changes", "preserve",
    "acceptable_tradeoffs", "priority", "success_criteria", "min_budget", "max_budget", "budget_currency",
    "no_purchase", "ownership", "availability", "temporary_requirements", "appearance_boundaries",
    "practical_restrictions", "learning_controls", "feedback", "saved", "worn", "clothing_sizes", "measurements",
    "body_shape", "source", "conflicts",
)


@dataclass(frozen=True)
class CompleteOutfitItem(k10.GarmentItem):
    role: str | None = None
    information_state: str = "unknown"
    provenance: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()


@dataclass(frozen=True)
class KnowledgeEligibility:
    synthetic_internal: bool = False
    customer_eligible: bool = False
    unavailable_doc_ids: frozenset[str] = frozenset()
    unavailable_claim_ids: frozenset[tuple[str, str]] = frozenset()
    unavailable_evidence_doc_ids: frozenset[str] = frozenset()
    withdrawn_doc_ids: frozenset[str] = frozenset()
    stale_doc_ids: frozenset[str] = frozenset()
    expected_revisions: tuple[tuple[str, int], ...] = ()

    @classmethod
    def internal(cls) -> KnowledgeEligibility:
        return cls(synthetic_internal=True)


@dataclass(frozen=True)
class FeedbackEvent:
    event_type: str
    item_ids: tuple[str, ...] = ()
    combination_item_ids: tuple[str, ...] = ()
    occasion: str | None = None
    dimension: str | None = None
    explicit_persistent: bool = False
    temporary: bool = False
    correction: bool = False
    reversal: bool = False
    value: str | None = None
    attribution: str | None = None

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass(frozen=True)
class CompleteOutfitRequest:
    current_items: tuple[CompleteOutfitItem, ...] = ()
    formula_id: str | None = None
    desired_direction: str | None = None
    desired_outcome: str | None = None
    desired_changes: tuple[str, ...] = ()
    preserve: tuple[str, ...] = ()
    acceptable_tradeoffs: tuple[str, ...] = ()
    priority: str | None = None
    success_criteria: tuple[str, ...] = ()
    pinned_item_ids: tuple[str, ...] = ()
    selected_item_ids: tuple[str, ...] = ()
    preserved_item_ids: tuple[str, ...] = ()
    occasion: str | None = None
    dress_requirements: tuple[str, ...] = ()
    comfort_requirements: tuple[str, ...] = ()
    practical_restrictions: str | None = None
    appearance_boundaries: str | None = None
    temporary_context: Mapping[str, Any] = field(default_factory=dict)
    temporary_requirements: tuple[str, ...] = ()
    hard_requirements: tuple[str, ...] = ()
    no_purchase: bool = False
    owned_only: bool = False
    availability: Mapping[str, bool] = field(default_factory=dict)
    max_budget: float | None = None
    min_budget: float | None = None
    budget_currency: str | None = None
    weather_context: str | None = None
    palette: str | None = None
    user_context: k10.GarmentUserContext = field(default_factory=k10.GarmentUserContext)
    color_context: k9.ColorUserContext = field(default_factory=k9.ColorUserContext)
    alternatives: tuple[OutfitAlternativeSpec, ...] = ()
    feedback_context: FeedbackContext | None = None
    feedback_events: tuple[FeedbackEvent, ...] = ()
    learning_controls: LearningControls = field(default_factory=LearningControls)
    knowledge_eligibility: KnowledgeEligibility = field(default_factory=KnowledgeEligibility)
    evaluation_index: Mapping[str, Any] | None = None
    k9_gate: k9.ColorKnowledgeGate | None = None
    k10_gate: k10.GarmentKnowledgeGate | None = None
    disliked_aesthetics: tuple[str, ...] | None = None
    include_k12_aesthetic: bool = False
    k12_eligibility: KnowledgeEligibility | None = None

    @classmethod
    def from_owner(cls, profile: object, wardrobe: tuple[object, ...] = (), **overrides: Any) -> CompleteOutfitRequest:
        profile_mapping = profile if isinstance(profile, Mapping) else getattr(profile, "__dict__", {})
        preferences = profile_mapping.get("preferences") if isinstance(profile_mapping.get("preferences"), Mapping) else {}
        user_context = k10.GarmentUserContext.from_owner(profile, wardrobe)
        color_context = k9.ColorUserContext.from_owner(profile, wardrobe)
        values = dict(overrides)
        values.setdefault("user_context", user_context)
        values.setdefault("color_context", color_context)
        values.setdefault("disliked_aesthetics", user_context.disliked_aesthetics)
        values.setdefault("learning_controls", LearningControls.from_preferences(dict(preferences or {})))
        return cls(**values)


@dataclass(frozen=True)
class OutfitAlternativeSpec:
    kind: str
    alternative_id: str
    item: CompleteOutfitItem | None = None
    replaces_item_id: str | None = None
    removes_item_id: str | None = None
    preserve: tuple[str, ...] = ()
    tradeoffs: tuple[str, ...] = ()
    changes: tuple[str, ...] = ()
    requires_purchase: bool = False
    available: bool | None = None
    owned: bool | None = None
    unowned: bool = False


@dataclass(frozen=True)
class OutfitAlternative:
    alternative_id: str
    kind: str
    status: str
    changes: tuple[str, ...] = ()
    preserves: tuple[str, ...] = ()
    tradeoffs: tuple[str, ...] = ()
    unresolved_requirements: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()
    evaluation: dict | None = None

    def to_dict(self) -> dict:
        return {
            "alternative_id": self.alternative_id, "kind": self.kind, "status": self.status,
            "changes": list(self.changes), "preserves": list(self.preserves), "tradeoffs": list(self.tradeoffs),
            "unresolved_requirements": list(self.unresolved_requirements), "conflicts": list(self.conflicts),
            "claim_refs": list(self.claim_refs), "evidence_refs": list(self.evidence_refs), "evaluation": self.evaluation,
        }


@dataclass(frozen=True)
class CompleteOutfitEvaluation:
    evaluation_version: str
    overall_status: str
    summary: str
    resolved_outfit_items: tuple[dict, ...]
    composition_roles: tuple[dict, ...]
    applicable_formula: dict | None
    dimensions: Mapping[str, k10.GarmentDimension]
    physical_feasibility_findings: tuple[k10.GarmentFinding, ...]
    visual_coordination_findings: tuple[k10.GarmentFinding, ...]
    practical_suitability_findings: tuple[k10.GarmentFinding, ...]
    personalization_findings: tuple[k10.GarmentFinding, ...]
    context_findings: tuple[k10.GarmentFinding, ...]
    missing_required_roles: tuple[str, ...]
    optional_additions: tuple[str, ...]
    conflicts: tuple[str, ...]
    blocked: tuple[str, ...]
    alternatives: tuple[OutfitAlternative, ...]
    clarification_questions: tuple[k10.GarmentQuestion, ...]
    limitations: tuple[str, ...]
    claim_references: tuple[dict, ...]
    evidence_references: tuple[dict, ...]
    knowledge_eligibility: Mapping[str, Any]
    information_consumption: tuple[dict, ...]
    learning_boundary: Mapping[str, Any]

    def to_dict(self) -> dict:
        return {
            "evaluation_version": self.evaluation_version, "overall_status": self.overall_status,
            "summary": self.summary, "resolved_outfit_items": list(self.resolved_outfit_items),
            "composition_roles": list(self.composition_roles), "applicable_formula": self.applicable_formula,
            "dimensions": {key: value.to_dict() for key, value in self.dimensions.items()},
            "physical_feasibility_findings": [f.to_dict() for f in self.physical_feasibility_findings],
            "visual_coordination_findings": [f.to_dict() for f in self.visual_coordination_findings],
            "practical_suitability_findings": [f.to_dict() for f in self.practical_suitability_findings],
            "personalization_findings": [f.to_dict() for f in self.personalization_findings],
            "context_findings": [f.to_dict() for f in self.context_findings],
            "missing_required_roles": list(self.missing_required_roles), "optional_additions": list(self.optional_additions),
            "conflicts": list(self.conflicts), "blocked": list(self.blocked),
            "alternatives": [a.to_dict() for a in self.alternatives],
            "clarification_questions": [q.to_dict() for q in self.clarification_questions],
            "limitations": list(self.limitations), "claim_references": list(self.claim_references),
            "evidence_references": list(self.evidence_references), "knowledge_eligibility": dict(self.knowledge_eligibility),
            "information_consumption": list(self.information_consumption), "learning_boundary": dict(self.learning_boundary),
        }


def _norm(value: object) -> str:
    return " ".join(str(value or "").casefold().replace("-", " ").replace("_", " ").split())


def _id(item: CompleteOutfitItem) -> str:
    return item.item_id or item.name or ""


def _prop(item: CompleteOutfitItem, key: str) -> object:
    return (item.properties or {}).get(key)


def _role(item: CompleteOutfitItem) -> str:
    if item.role:
        resolved = outfit_access.resolve_composition_role(item.role)
        if resolved.get("canonical_id"):
            return str(resolved["canonical_id"])
    category = _norm(item.category)
    if category == "tops":
        return "top"
    if category == "bottoms":
        return "bottom"
    if category == "outerwear":
        return "outer_layer"
    if category == "footwear":
        return "footwear"
    return ""


def _is_accessory(item: CompleteOutfitItem) -> bool:
    return _norm(item.category) in {"accessories", "accessory"}


def _is_footwear(item: CompleteOutfitItem) -> bool:
    return _norm(item.category) in {"footwear", "shoes", "shoe"} or _role(item) == "footwear"


def default_index() -> dict:
    return k9.default_index()


def _claim_refs(subject: str, claim_ids: tuple[str, ...] | None = None, request: CompleteOutfitRequest | None = None) -> tuple[dict, ...]:
    eligibility = request.knowledge_eligibility if request else KnowledgeEligibility.internal()
    index = request.evaluation_index if request and request.evaluation_index is not None else default_index()
    rule_id = outfit_access.SUBJECT_RULES[subject]
    doc = index["by_id"].get(rule_id)
    if doc is None:
        return ()
    wanted = set(claim_ids or SUBJECT_CLAIM_IDS.get(subject, ()))
    refs = []
    for claim in doc.get("claims") or ():
        if wanted and claim["claim_id"] not in wanted:
            continue
        resolved = garment_access.claim_reference(index, rule_id, claim["claim_id"])
        if not _knowledge_available(resolved, eligibility, index):
            continue
        reference = resolved.get("reference") or {}
        refs.append({
            "doc_id": reference.get("doc_id"), "revision": reference.get("revision"),
            "claim_id": reference.get("claim_id"), "customer_eligible": False, "source": "k11_draft_internal",
        })
    return tuple(refs)


def _claim_refs_strict(subject: str, claim_ids: tuple[str, ...], request: CompleteOutfitRequest, optional_claim_ids: tuple[str, ...] = ()) -> tuple[dict, ...]:
    refs = _claim_refs(subject, claim_ids + optional_claim_ids, request)
    available_ids = {ref.get("claim_id") for ref in refs}
    if not set(claim_ids).issubset(available_ids):
        return ()
    return refs


def _knowledge_available(resolved: Mapping[str, Any], eligibility: KnowledgeEligibility, index: Mapping[str, Any]) -> bool:
    if resolved.get("issue"):
        return False
    reference = resolved.get("reference") or {}
    doc_id = reference.get("doc_id")
    claim_id = reference.get("claim_id")
    if not doc_id or not claim_id:
        return False
    if doc_id in eligibility.unavailable_doc_ids or doc_id in eligibility.withdrawn_doc_ids or doc_id in eligibility.stale_doc_ids:
        return False
    if (doc_id, claim_id) in eligibility.unavailable_claim_ids:
        return False
    doc = index["by_id"].get(doc_id)
    if doc is None or doc.get("status") in {"withdrawn", "retired", "deprecated"}:
        return False
    if not (eligibility.synthetic_internal or eligibility.customer_eligible or reference.get("customer_eligible")):
        return False
    expected = dict(eligibility.expected_revisions)
    if doc_id in expected and reference.get("revision") != expected[doc_id]:
        return False
    for evidence in resolved.get("evidence") or ():
        if evidence.get("kind") != "local":
            continue
        evidence_doc_id = evidence.get("doc_id")
        if evidence_doc_id in eligibility.unavailable_doc_ids or evidence_doc_id in eligibility.unavailable_evidence_doc_ids:
            return False
        if evidence_doc_id in eligibility.withdrawn_doc_ids or evidence_doc_id in eligibility.stale_doc_ids:
            return False
        if evidence_doc_id in expected and evidence.get("revision") != expected[evidence_doc_id]:
            return False
        if evidence.get("status") in {"withdrawn", "retired", "deprecated"} or evidence.get("resolved") is False:
            return False
    return True


def _finding(subject: str, status: str, statement: str, claim_refs: tuple[dict, ...] = (), *, conditions: tuple[str, ...] = (), limitations: tuple[str, ...] = ()) -> k10.GarmentFinding:
    return k10.GarmentFinding(subject=subject, status=status, statement=statement, claim_refs=claim_refs, evidence_refs=claim_refs, conditions=conditions, limitations=limitations)


def _dimension(subject: str, status: str, statement: str, claim_refs: tuple[dict, ...], *, conditions: tuple[str, ...] = (), limitations: tuple[str, ...] = (), extra: tuple[k10.GarmentFinding, ...] = ()) -> k10.GarmentDimension:
    if not claim_refs:
        finding = _finding(subject, "knowledge_unavailable", "Required K11.1 claims are missing, stale, withdrawn, ineligible, or outside explicit internal evaluation.", limitations=("No verified K11 conclusion can be emitted.",))
        return k10.GarmentDimension(status="knowledge_unavailable", findings=(finding,), claim_refs=(), evidence_refs=(), conditions=(), limitations=finding.limitations)
    finding = _finding(subject, status, statement, claim_refs, conditions=conditions, limitations=limitations)
    extra_claims = tuple(claim for extra_finding in extra for claim in extra_finding.claim_refs)
    extra_evidence = tuple(claim for extra_finding in extra for claim in extra_finding.evidence_refs)
    return k10.GarmentDimension(status=status, findings=(finding, *extra), conditions=conditions, limitations=limitations, claim_refs=claim_refs + extra_claims, evidence_refs=claim_refs + extra_evidence)


def _applicable_formula(request: CompleteOutfitRequest) -> outfit_access.FlexibleOutfitFormula | None:
    index = request.evaluation_index or default_index()
    formulas = {formula.formula_id: formula for formula in outfit_access.reusable_outfit_formulas(index)}
    if request.formula_id:
        return formulas.get(request.formula_id)
    roles = {_role(item) for item in request.current_items}
    if "full_body_garment" in roles:
        return formulas.get("full-body-garment-outfit")
    if "traditional_component" in roles:
        return formulas.get("traditional-multi-piece")
    if "intermediate_layer" in roles or "outer_layer" in roles:
        return formulas.get("layered-outfit")
    change = _norm(" ".join((request.desired_direction or request.desired_outcome or "", *request.desired_changes)))
    if "formal" in change:
        return formulas.get("more-formal-separates")
    if "relaxed" in change or "casual" in change:
        return formulas.get("relaxed-casual")
    return formulas.get("everyday-separates")


def _role_satisfies(provided: set[str], required_role: str) -> bool:
    aliases = {
        "top": {"top", "main_garment", "base_garment", "full_body_garment", "traditional_component"},
        "bottom": {"bottom", "full_body_garment", "traditional_component"},
        "main_garment": {"main_garment", "top", "bottom", "full_body_garment", "traditional_component", "base_garment"},
        "base_garment": {"base_garment", "top", "main_garment"},
        "full_body_garment": {"full_body_garment"}, "traditional_component": {"traditional_component"},
    }
    return required_role in provided or bool(provided & aliases.get(required_role, {required_role}))


def _formula_dict(formula: outfit_access.FlexibleOutfitFormula | None) -> dict | None:
    if formula is None:
        return None
    return {
        "formula_id": formula.formula_id, "name": formula.name, "intended_purpose": formula.intended_purpose,
        "roles": [role.__dict__.copy() for role in formula.roles],
        "permitted_substitutions": {key: list(value) for key, value in formula.permitted_substitutions.items()},
        "conditional_context": list(formula.conditional_context), "practical_limitations": list(formula.practical_limitations),
        "evidence_refs": list(formula.evidence_refs),
    }


def _conflicts(request: CompleteOutfitRequest) -> tuple[str, ...]:
    conflicts = list(request.user_context.conflicts)
    excluded_colors = {_norm(v) for v in request.color_context.color_exclusions or ()}
    excluded_materials = {_norm(v) for v in request.user_context.excluded_materials or ()}
    excluded_categories = {_norm(v) for v in request.user_context.excluded_categories or ()}
    for item in request.current_items:
        name = _id(item)
        if _norm(item.color) in excluded_colors:
            conflicts.append(f"Explicit color exclusion conflicts with {name}.")
        if _norm(item.material) in excluded_materials:
            conflicts.append(f"Explicit material exclusion conflicts with {name}.")
        if _norm(item.category) in excluded_categories or _norm(item.subcategory) in excluded_categories:
            conflicts.append(f"Explicit category exclusion conflicts with {name}.")
        if (request.no_purchase or request.owned_only) and item.owned is False:
            conflicts.append(f"Unowned item conflicts with no-purchase/owned-only: {name}.")
        if request.availability.get(name) is False or item.available is False:
            conflicts.append(f"Verified unavailable item conflicts: {name}.")
    return tuple(dict.fromkeys(str(c) for c in conflicts if c))


def _blocked(request: CompleteOutfitRequest, conflicts: tuple[str, ...]) -> tuple[str, ...]:
    blocked = [c for c in conflicts if any(word in _norm(c) for word in ("exclusion", "no purchase", "owned only", "unowned"))]
    blocked.extend(request.hard_requirements)
    return tuple(dict.fromkeys(blocked))


def _feedback_findings(request: CompleteOutfitRequest, claim_refs: tuple[dict, ...]) -> tuple[k10.GarmentFinding, ...]:
    findings = []
    for event in request.feedback_events:
        kind = _norm(event.event_type).replace(" ", "_")
        ids = event.item_ids or event.combination_item_ids
        if kind in {"disliked", "dislike", "combination_disliked", "disliked_combination"}:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Disliked combination evidence is combination-specific; it does not imply each garment was disliked.", claim_refs, conditions=("Attribution scope remains combination.",)))
        elif kind in {"saved", "save", "look_saved"}:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Saved outfit evidence does not imply actual wear, liking, or permanent preference.", claim_refs))
        elif kind in {"worn", "wear", "actual_wear"}:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Actual wear evidence does not prove satisfaction or permanent preference.", claim_refs, conditions=("Comfort/satisfaction requires separate evidence.",)))
        elif kind in {"comfort", "comfort_feedback"}:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Comfort feedback is scoped to the named garment/fit experience unless wider scope is explicit.", claim_refs, conditions=(event.dimension or "comfort",)))
        elif kind in {"correction", "reversal"} or event.correction or event.reversal:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Correction/reversal can supersede evidence only within verified scope; attribution is retained.", claim_refs))
        elif kind == "viewed":
            findings.append(_finding("feedback_history_learning", "needs_information", "Viewed evidence is weaker than saved, liked, disliked, worn, comfort, or explicit preference.", claim_refs))
        elif kind in {"liked", "like"}:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Like evidence remains scoped to its verified target; no permanent preference is inferred from one event.", claim_refs))
        if event.temporary and not event.explicit_persistent:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Temporary evidence does not update persistent preference.", claim_refs))
        if ids:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Feedback attribution is limited to supplied target IDs; no individual attribution is inferred.", claim_refs))
    if request.feedback_context:
        if request.learning_controls.enabled:
            findings.append(_finding("feedback_history_learning", "supported_with_conditions", "Supplied combination history can inform bounded re-evaluation only when learning controls allow it; no permanent inference from one event.", claim_refs))
        else:
            findings.append(_finding("feedback_history_learning", "blocked", "Learning controls disable behavioral evidence.", claim_refs))
    return tuple(findings)


def _k9_result(request: CompleteOutfitRequest) -> k9.ColorEvaluation:
    index = request.evaluation_index or default_index()
    gate = request.k9_gate or k9.ColorKnowledgeGate.internal(index)
    items = tuple(
        k9.ColorWardrobeItem(color=item.color or "", item_id=item.item_id, name=item.name, role=_role(item) or item.category, category=item.category, material=item.material, finish=_prop(item, "finish"), available=item.available, owned=item.owned, price=item.price, currency=item.currency)
        for item in request.current_items if item.color
    )
    base = request.color_context
    context = replace(
        base,
        color_exclusions=tuple(base.color_exclusions or ()),
        dress_requirements=tuple(base.dress_requirements or ()) + tuple(request.dress_requirements or ()),
        no_purchase=base.no_purchase or request.no_purchase,
        min_budget=request.min_budget if request.min_budget is not None else base.min_budget,
        max_budget=request.max_budget if request.max_budget is not None else base.max_budget,
        budget_currency=request.budget_currency or base.budget_currency,
    )
    return k9.evaluate_color(
        k9.ColorRequest(
            items=items, palette=request.palette, occasion=request.occasion,
            dress_requirements=tuple(base.dress_requirements or ()) + tuple(request.dress_requirements or ()) or None, desired_effect=request.desired_direction,
            exclusions=list(context.color_exclusions or ()) or None, wants_alternatives=bool(request.temporary_context.get("wants_alternatives")),
            temporary_preferred_colors=request.temporary_context.get("preferred_colors"),
            temporary_disliked_colors=request.temporary_context.get("disliked_colors"),
            keep_item_id=request.temporary_context.get("keep_item_id"), preference_mode=request.temporary_context.get("preference_mode", "merge"),
        ),
        context=context, gate=gate, index=index,
    )


def _k10_results(request: CompleteOutfitRequest) -> tuple[tuple[k10.GarmentEvaluation, ...], tuple[dict, ...], tuple[dict, ...]]:
    index = request.evaluation_index or default_index()
    gate = request.k10_gate or k10.GarmentKnowledgeGate.internal(index)
    base = request.user_context
    context = replace(
        base,
        dress_requirements=tuple(base.dress_requirements or ()) + tuple(request.dress_requirements or ()),
        comfort_requirements=tuple(base.comfort_requirements or ()) + tuple(request.comfort_requirements or ()),
        practical_restrictions=request.practical_restrictions or base.practical_restrictions,
        appearance_boundaries=request.appearance_boundaries or base.appearance_boundaries,
        no_purchase=base.no_purchase or request.no_purchase,
        min_budget=request.min_budget if request.min_budget is not None else base.min_budget,
        max_budget=request.max_budget if request.max_budget is not None else base.max_budget,
        budget_currency=request.budget_currency or base.budget_currency,
    )
    occasion = request.occasion
    preserve = tuple(request.preserve) + tuple(request.pinned_item_ids)
    results = []
    claims = []
    evidence = []
    cache: dict[str, k10.GarmentEvaluation] = {}
    for item in request.current_items:
        key = repr(sorted(item.to_dict().items(), key=lambda pair: str(pair[0])))
        if key not in cache:
            cache[key] = k10.evaluate_garment(
                k10.GarmentRequest(
                    items=(item,), occasion=occasion, preserve=preserve, wants_alternatives=True,
                    temporary_preferred_fit=request.temporary_context.get("preferred_fit"),
                    temporary_dress_requirements=tuple(request.temporary_context.get("dress_requirements") or ()) + tuple(request.temporary_requirements or ()),
                    temporary_comfort_requirements=tuple(request.temporary_context.get("comfort_requirements") or ()),
                ),
                context=context, gate=gate, index=index,
            )
        result = cache[key]
        results.append(result)
        for dimension in result.dimensions.values():
            claims.extend(dimension.claim_refs)
            evidence.extend(dimension.evidence_refs)
    return tuple(results), tuple(claims), tuple(evidence)


def _convert_color(color_dimension: k9.ColorDimension | None, subject: str, k11_refs: tuple[dict, ...]) -> tuple[k10.GarmentFinding, ...]:
    if color_dimension is None:
        return ()
    return tuple(_finding(subject, f.status, f.statement, k11_refs + f.claim_refs, conditions=f.conditions, limitations=f.limitations) for f in color_dimension.findings)


def _unique(values: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for value in values:
        key = repr(sorted(value.items(), key=lambda pair: str(pair[0])))
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def _information_consumption(request: CompleteOutfitRequest) -> tuple[dict, ...]:
    rows = []
    context_fields = set(request.user_context.__dict__)
    color_fields = set(request.color_context.__dict__)
    for name in SUPPORTED_USER_MODEL_FIELDS:
        value = getattr(request, name, None) if hasattr(request, name) else request.user_context.__dict__.get(name, request.color_context.__dict__.get(name))
        available = bool(value)
        if name == "occasion":
            available = bool(request.occasion or context_fields & {name})
        if name == "learning_controls":
            available = bool(request.learning_controls)
        if name == "feedback":
            available = bool(request.feedback_events or request.feedback_context)
        if name in {"saved", "worn"}:
            available = any(_norm(event.event_type) in ({name, "saved"} if name == "saved" else {"worn", "wear", "actual_wear"}) for event in request.feedback_events)
        if name in {"practical_restrictions", "appearance_boundaries"}:
            consumption = "provided_uninterpreted" if available else "unavailable"
        elif name in {"source", "conflicts", "information_state"}:
            consumption = "projected_context_only" if available else "unavailable"
        elif name in {"saved", "worn", "feedback"} and not request.current_items:
            consumption = "not_applicable"
        elif available:
            consumption = "actually_consumed"
        else:
            consumption = "unavailable"
        rows.append({"field": name, "available": available, "consumption": consumption, "scope": "temporary" if name in request.temporary_context else "supplied_or_confirmed", "limitations": []})
    rows.extend([
        {"field": "appearance_boundaries", "available": bool(request.appearance_boundaries or request.user_context.appearance_boundaries), "consumption": "provided_uninterpreted", "scope": "explicit", "limitations": ["Not converted to hard filters."]},
        {"field": "practical_restrictions", "available": bool(request.practical_restrictions or request.user_context.practical_restrictions), "consumption": "provided_uninterpreted", "scope": "explicit", "limitations": ["Unreliable free text remains uninterpreted."]},
        {"field": "preferredPatterns", "available": bool(request.user_context.preferred_patterns), "consumption": "actually_consumed", "scope": "supplied", "limitations": []},
        {"field": "dislikedPatterns", "available": bool(request.temporary_context.get("dislikedPatterns")), "consumption": "actually_consumed", "scope": "supplied", "limitations": []},
    ])
    return tuple(rows)


def evaluate_complete_outfit(request: CompleteOutfitRequest) -> CompleteOutfitEvaluation:
    index = request.evaluation_index or default_index()
    eligibility = request.knowledge_eligibility
    items = request.current_items
    roles = {_role(item) for item in items if _role(item)}
    if any(_is_accessory(item) for item in items):
        roles.add("accessory")
    if any(_is_footwear(item) for item in items):
        roles.add("footwear")
    formula = _applicable_formula(request)
    missing_required = []
    optional_additions = []
    if formula:
        for requirement in formula.roles:
            if _role_satisfies(roles, requirement.role):
                continue
            if requirement.required:
                missing_required.append(requirement.role)
            else:
                optional_additions.append(requirement.role)

    conflicts = list(_conflicts(request))
    blocked = list(_blocked(request, tuple(conflicts)))
    k9_result = _k9_result(request)
    k10_results, k10_claims, k10_evidence = _k10_results(request)
    knowledge_available = bool(_claim_refs("outfit_fundamentals_composition", ("complete-outfit-not-fixed-slots",), request))
    dimensions: dict[str, k10.GarmentDimension] = {}

    def dim(subject: str, status: str, statement: str, claim_ids: tuple[str, ...] | None = None, *, conditions: tuple[str, ...] = (), limitations: tuple[str, ...] = (), extra: tuple[k10.GarmentFinding, ...] = ()) -> None:
        dimensions[subject] = _dimension(subject, status, statement, _claim_refs(subject, claim_ids, request), conditions=conditions, limitations=limitations, extra=extra)

    composition_status = "blocked" if blocked else "conflict" if conflicts else "needs_information" if missing_required or not items else "supported_with_conditions" if optional_additions else "supported"
    composition_refs = _claim_refs_strict("outfit_fundamentals_composition", ("complete-outfit-not-fixed-slots",), request, ("flexible-roles", "multiple-layers-and-accessories"))
    dimensions["outfit_fundamentals_composition"] = _dimension("outfit_fundamentals_composition", composition_status, "Complete-outfit structure is evaluated against flexible required/optional roles; missing optional roles don’t make an outfit incomplete.", composition_refs, conditions=tuple(missing_required), limitations=("Conceptual roles aren’t operational wardrobe categories.",))

    combination_extra = tuple(f for result in k10_results for f in result.dimensions.get("construction", k10.GarmentDimension(status="unknown")).findings)[:4]
    dim("garment_combination", "supported_with_conditions" if items else "needs_information", "Relevant relationships are checked separately for physical feasibility, visual coordination, practical suitability, and aesthetic interpretation; unknown relationships remain unknown.", SUBJECT_CLAIM_IDS["garment_combination"], conditions=("Only verified construction details can rule in/out conflicts.",), extra=combination_extra)

    color_refs = _claim_refs("outfit_color_coordination", request=request)
    color_extra = _convert_color(k9_result.dimensions.get("preferences"), "outfit_color_coordination", color_refs)
    color_extra += _convert_color(k9_result.dimensions.get("composition"), "outfit_color_coordination", color_refs)
    color_extra += _convert_color(k9_result.dimensions.get("relationships"), "outfit_color_coordination", color_refs)
    color_extra += _convert_color(k9_result.dimensions.get("material_lighting"), "outfit_color_coordination", color_refs)
    known_colors = [item.color for item in items if item.color]
    dim("outfit_color_coordination", "supported_with_conditions" if known_colors else "needs_information", "K9 is reused for color identity, relationships, palette, repetition, contrast, material/finish, and alternatives; missing color isn’t verified harmony.", SUBJECT_CLAIM_IDS["outfit_color_coordination"], extra=color_extra[:12])

    fit_items = [item for item in items if item.fit or item.silhouette or _prop(item, "proportion") or _prop(item, "length")]
    fit_extra = tuple(
        replace(f, subject="fit_silhouette_proportion")
        for result in k10_results
        for dim_name in ("fit", "silhouette")
        for f in result.dimensions.get(dim_name, k10.GarmentDimension(status="unknown")).findings
        if f.status != "unknown"
    )[:6]
    dim("fit_silhouette_proportion", "supported_with_conditions" if fit_items else "needs_information", "Fit, silhouette, visual proportion, physical fit, length, waist, hem, shoulder, volume, structure/flow, emphasis, contrast remain independent; no measurement/physical-fit inference.", SUBJECT_CLAIM_IDS["fit_silhouette_proportion"], conditions=("Appropriate verified evidence is required.",), extra=fit_extra)

    layers = [item for item in items if _norm(item.category) == "outerwear" or _role(item) in {"outer_layer", "intermediate_layer", "base_garment"} or _norm(item.subcategory) in {"intermediate layer", "base layer", "outer layer"}]
    ease_info = [item for item in items if _prop(item, "ease") or _prop(item, "available_garment_ease") or _prop(item, "thickness") or _prop(item, "bulk") or item.construction]
    layer_conditions = ["Visual layering can be assessed separately from physical feasibility."]
    if layers and not ease_info:
        layer_conditions.append("Insufficient ease/bulk/construction evidence; physical layering feasibility remains conditional.")
    dim("layering", "supported_with_conditions" if layers else "needs_information", "Base/intermediate/outer order, collar, neckline, sleeve, cuff, hem, length, open/closed, ease, bulk, movement, temperature, ventilation, add/remove are checked only when supplied.", SUBJECT_CLAIM_IDS["layering"], conditions=tuple(layer_conditions), limitations=("No thermal/weather-safety/comfort guarantee.",))

    material_items = [item for item in items if item.material or item.textile or _prop(item, "finish") or _prop(item, "weight")]
    pattern_items = [item for item in items if item.pattern]
    material_conditions = ("Unknown pattern does not become solid.",) if any(not item.pattern for item in items) else ()
    material_extra = tuple(
        replace(f, subject="material_texture_pattern")
        for result in k10_results
        for dim_name in ("materials", "pattern_surface")
        for f in result.dimensions.get(dim_name, k10.GarmentDimension(status="unknown")).findings
        if f.status != "unknown"
    )[:6]
    dim("material_texture_pattern", "supported_with_conditions" if material_items or pattern_items else "needs_information", "Actual material, textile, surface, finish, weight, pattern scale/direction, repetition/contrast, mixed patterns checked; fiber alone doesn’t prove physical properties.", SUBJECT_CLAIM_IDS["material_texture_pattern"], conditions=material_conditions, extra=material_extra)

    footwear_items = [item for item in items if _is_footwear(item)]
    footwear_known = []
    for item in footwear_items:
        subtype = item.subcategory or _prop(item, "subcategory") or item.name
        if subtype and (outfit_access.resolve_footwear_concept(index, str(subtype)).get("canonical_id") or outfit_access.resolve_footwear_concept(index, str(subtype)).get("canonical_ids")):
            footwear_known.append(str(subtype))
    hem_known = [item for item in footwear_items if _prop(item, "hem_relationship") or _prop(item, "hem")] + [item for item in items if _prop(item, "hem_relationship") or _prop(item, "hem")]
    dim("footwear", "supported_with_conditions" if footwear_items else "needs_information", "Explicit footwear subtype; role, hem, formality, color, material, coverage, activity, practicality, replacement, trade-offs checked when supplied; generic footwear stays generic.", SUBJECT_CLAIM_IDS["footwear"], conditions=tuple(["Hem relationship not supplied; conditional only."] if footwear_items and not hem_known else []), limitations=("No shoe size/support/walking comfort/safety/physical-fit/availability inference.",))

    accessory_items = [item for item in items if _is_accessory(item)]
    accessory_known = []
    for item in accessory_items:
        subtype = item.subcategory or _prop(item, "subcategory")
        if subtype and outfit_access.resolve_accessory_concept(index, str(subtype)).get("canonical_id"):
            accessory_known.append(str(subtype))
    dim("accessories", "supported_with_conditions" if accessory_items else "needs_information", "Functional/decorative purpose, placement, scale, emphasis, color, material, construction, formality, multiple coordination, add/replace/remove, explicit subtype checked; generic accessories stay unresolved.", SUBJECT_CLAIM_IDS["accessories"], conditions=("Accessory subtype/purpose unresolved." if accessory_items and not accessory_known else "",), limitations=("No universal count/prescription/protective performance/comfort/safety/invented requirement.",))
    dimensions["accessories"] = replace(dimensions["accessories"], conditions=tuple(c for c in dimensions["accessories"].conditions if c))

    appearance_evidence = [getattr(request.user_context, key, None) or request.temporary_context.get(key) for key in ("hair_color", "beard_color", "eye_color", "skin_tone")]
    appearance_evidence.extend(request.temporary_context.get(key) for key in ("hair", "grooming", "makeup", "eyewear"))
    k9_appearance = k9_result.dimensions.get("appearance_coordination")
    dim("complete_appearance", "supported_with_conditions" if any(appearance_evidence) else "knowledge_unavailable", "Only supported relationships among clothing, eyewear, neckline, hair, grooming, jewelry, personal color, aesthetic, formality, occasion, emphasis are evaluated; unavailable appearance remains withheld.", SUBJECT_CLAIM_IDS["complete_appearance"], limitations=("K7 on hold; no new face/hair/beard/makeup engine; no attractiveness/body-shape/gender/personality/social-status/prescription inference.",), extra=_convert_color(k9_appearance, "complete_appearance", _claim_refs("complete_appearance", request=request))[:4])

    requested_aesthetic = request.temporary_context.get("desired_direction") or request.desired_direction or request.desired_outcome or request.user_context.style_identity
    if "disliked_aesthetics" in request.temporary_context:
        disliked_aesthetics = tuple(request.temporary_context.get("disliked_aesthetics") or ())
    elif request.disliked_aesthetics is not None:
        disliked_aesthetics = request.disliked_aesthetics
    elif request.user_context.disliked_aesthetics is not None:
        disliked_aesthetics = request.user_context.disliked_aesthetics
    else:
        disliked_aesthetics = ()
    aesthetic_conflicts = [a for a in disliked_aesthetics if requested_aesthetic and _norm(a) == _norm(requested_aesthetic)]
    if aesthetic_conflicts:
        conflicts.append(f"Requested aesthetic '{requested_aesthetic}' conflicts with disliked aesthetic ({', '.join(aesthetic_conflicts)}); soft dislike disclosed.")
    style_status = "conflict" if aesthetic_conflicts else "supported_with_conditions" if requested_aesthetic or request.user_context.aesthetics or items else "needs_information"
    style_extra = _convert_color(k9_result.dimensions.get("preferences"), "style_identity_aesthetic", _claim_refs("style_identity_aesthetic", request=request))[:3] + tuple(
        replace(f, subject="style_identity_aesthetic")
        for result in k10_results
        for f in result.dimensions.get("preferences", k10.GarmentDimension(status="unknown")).findings
        if f.status not in {"unknown", "not_applicable"}
    )[:4]
    if request.include_k12_aesthetic:
        from app.application import aesthetic_intelligence as k12
        k12_items = tuple(
            k12.AestheticItem(
                item_id=item.item_id,
                name=item.name,
                category=item.category,
                subcategory=item.subcategory or _prop(item, "subcategory"),
                role=_role(item) or None,
                color=item.color,
                material=item.material,
                texture=_prop(item, "texture"),
                pattern=item.pattern,
                construction=item.construction,
                fit=item.fit,
                silhouette=item.silhouette,
                owned=item.owned,
                price=item.price,
                currency=item.currency,
                available=item.available,
                information_state=item.information_state,
            )
            for item in items
        )
        k12_uc = k12.AestheticUserContext(
            self_described_style=request.user_context.style_identity,
            preferred_aesthetics=request.user_context.aesthetics or None,
            disliked_aesthetics=disliked_aesthetics if ("disliked_aesthetics" in request.temporary_context or request.disliked_aesthetics is not None or request.user_context.disliked_aesthetics is not None) else None,
            explicit_exclusions=tuple(r for r in request.hard_requirements if isinstance(r, str)),
            desired_expression=request.desired_direction or request.desired_outcome,
            temporary_direction=request.temporary_context.get("desired_direction"),
            confirmed_fit_preferences=request.user_context.preferred_fits,
            goals=request.user_context.goals,
            appearance_boundaries=request.appearance_boundaries or request.user_context.appearance_boundaries,
            practical_restrictions=request.practical_restrictions or request.user_context.practical_restrictions,
            no_purchase=request.no_purchase or request.user_context.no_purchase,
            owned_only=request.owned_only,
            max_budget=request.max_budget if request.max_budget is not None else request.user_context.max_budget,
            budget_currency=request.budget_currency or request.user_context.budget_currency,
            source=request.user_context.source,
        )
        k12_req = k12.AestheticEvaluationRequest(
            purpose="outfit_evaluation",
            items=k12_items,
            target_aesthetics=(requested_aesthetic,) if requested_aesthetic else (),
            desired_expression=request.desired_direction or request.desired_outcome,
            pinned_item_ids=request.pinned_item_ids,
            selected_item_ids=request.selected_item_ids,
            preserved_item_ids=request.preserved_item_ids,
            preserve=request.preserve,
            no_purchase=request.no_purchase,
            owned_only=request.owned_only,
            max_budget=request.max_budget,
            budget_currency=request.budget_currency,
            occasion=request.occasion,
            temporary_context=request.temporary_context,
            user_context=k12_uc,
            knowledge_eligibility=request.k12_eligibility or request.knowledge_eligibility,
            evaluation_index=index,
        )
        k12_eval = k12.evaluate_aesthetic(k12_req)
        k12_findings = tuple(
            replace(f, subject="style_identity_aesthetic")
            for f in (
                k12_eval.personal_alignment_findings
                + k12_eval.desired_expression_findings
                + k12_eval.blending_and_coherence_findings
            )
        ) or (k10.GarmentFinding(
            subject="style_identity_aesthetic",
            status=k12_eval.overall_status,
            statement=k12_eval.summary,
            claim_refs=k12_eval.claim_references[:6],
        ),)
        style_status = "conflict" if aesthetic_conflicts else k12_eval.overall_status
        dimensions["style_identity_aesthetic"] = k10.GarmentDimension(
            status=style_status,
            findings=k12_findings + style_extra,
            claim_refs=k12_eval.claim_references[:8],
            evidence_refs=k12_eval.claim_references[:8],
            conditions=tuple(request.preserve),
            limitations=k12_eval.limitations[:4],
        )
    else:
        dim("style_identity_aesthetic", style_status, "Aesthetic direction, mixed/contrast, signature/support/accent, formality, style-preserving substitution, transformation; permanent identity not inferred.", SUBJECT_CLAIM_IDS["style_identity_aesthetic"], conditions=tuple(request.preserve), limitations=("No K12; name alone doesn’t prove consistency.",), extra=style_extra)

    max_budget = request.max_budget if request.max_budget is not None else request.user_context.max_budget
    no_purchase = request.no_purchase or request.user_context.no_purchase
    occasion_status = "supported_with_conditions" if request.occasion or request.dress_requirements or request.comfort_requirements or max_budget is not None or no_purchase else "needs_information"
    context_conditions = []
    if not request.dress_requirements and not request.user_context.dress_requirements:
        context_conditions.append("No verified dress code; unknown dress requirement.")
    if max_budget is None:
        context_conditions.append("Budget unknown; no affordability inferred.")
    if not request.occasion:
        context_conditions.append("Occasion unknown.")
    if not no_purchase:
        context_conditions.append("No-purchase not asserted.")
    dim("occasion_lifestyle_practical", occasion_status, "Occasion, explicit dress, activity, movement, comfort, temperature, weather, maintenance, preparation, budget/currency, availability, ownership, no-purchase, boundaries, conflict, unsupported interpretation checked independently.", SUBJECT_CLAIM_IDS["occasion_lifestyle_practical"], conditions=tuple(context_conditions), limitations=("Unknown dress code can’t verify occasion; incompatible currencies aren’t converted; no K13; uninterpreted restrictions aren’t hard filters.",))

    dim("outfit_templates_formulas", "supported_with_conditions" if formula else "knowledge_unavailable", "Applicable K11.1 formula checked for required/optional roles, permitted substitutions, context, limitations, evidence; formula doesn’t imply owned/available/affordable/physical-fit.", ("formula-conditional-not-owned",), conditions=tuple(missing_required))

    protected = set(request.pinned_item_ids) | set(request.preserved_item_ids)
    if any("preserve" in _norm(phrase) or phrase == "keep_selected" for phrase in request.preserve):
        protected.update(request.selected_item_ids)
    dim("wardrobe_based_creation", "supported_with_conditions" if items else "needs_information", "Actual supplied candidates checked for anchor, preserved garments, required/optional roles, reuse, alternatives, no-purchase, required vs optional gaps, targeted upgrades, rotation; ownership isn’t preference; no invented garment.", SUBJECT_CLAIM_IDS["wardrobe_based_creation"], conditions=("No-purchase mode active.",) if no_purchase else (), limitations=("Availability separate; no verified owned invention.",))

    dim("refinement_transformation_alternatives", "supported_with_conditions" if request.alternatives or request.desired_changes or request.desired_direction else "needs_information", "Refinement/transformation/alternative checks preserve explicitly protected items and requirements, permitted changes, trade-offs, evidence, unresolved requirements; actual alternatives are re-evaluated.", ("transformation-requires-reevaluation",), conditions=tuple(request.desired_changes))
    dim("evidence_confidence_limitations", "supported_with_conditions", "Independent findings include verified facts, conditional guidance, insufficient evidence, unknown, conflict, blocked, knowledge unavailable, not applicable, claim/evidence refs, limitations; no arbitrary numerical confidence.", SUBJECT_CLAIM_IDS["evidence_confidence_limitations"])

    feedback_refs = _claim_refs("feedback_history_learning", request=request)
    feedback_findings = _feedback_findings(request, feedback_refs)
    feedback_status = "supported_with_conditions" if request.feedback_events or request.feedback_context else "needs_information"
    if request.feedback_events and not request.learning_controls.enabled:
        feedback_status = "blocked"
    dimensions["feedback_history_learning"] = _dimension("feedback_history_learning", feedback_status, "Viewed/saved/liked/disliked/worn/garment/combination/occasion/comfort evidence attributed; temporary vs explicit persistent; correction/reversal; no automatic permanent learning.", feedback_refs, conditions=("No single event proves permanent preference.",))
    if feedback_findings:
        dimensions["feedback_history_learning"] = replace(dimensions["feedback_history_learning"], findings=feedback_findings, claim_refs=feedback_refs, evidence_refs=feedback_refs)

    alternatives = tuple(_evaluate_alternative(request, spec) for spec in request.alternatives if spec is not None)
    all_claims = list(_unique([claim for dimension in dimensions.values() for claim in dimension.claim_refs]))
    all_claims.extend(list(k10_claims))
    all_claims.extend(list(k9_result.evidence))
    all_claims.extend(claim for alternative in alternatives for claim in alternative.claim_refs)
    all_evidence = list(_unique(list(k10_evidence) + [claim for dimension in dimensions.values() for claim in dimension.evidence_refs]))
    all_evidence.extend(list(k9_result.evidence))
    all_evidence.extend(claim for alternative in alternatives for claim in alternative.evidence_refs)

    dimension_statuses = [dimension.status for dimension in dimensions.values()]
    required_claims_available = knowledge_available and (eligibility.synthetic_internal or eligibility.customer_eligible)
    if blocked:
        overall = "blocked"
    elif conflicts:
        overall = "conflict"
    elif not required_claims_available:
        overall = "knowledge_unavailable"
    elif missing_required:
        overall = "needs_information"
    elif request.alternatives and not any(a.status in {"supported", "supported_with_conditions"} for a in alternatives):
        overall = "no_alternative"
    elif any(status == "supported_with_conditions" for status in dimension_statuses) or optional_additions:
        overall = "supported_with_conditions"
    elif all(status == "supported" for status in dimension_statuses):
        overall = "supported"
    else:
        overall = "supported_with_conditions"

    limitations = sorted({limitation for dimension in dimensions.values() for limitation in dimension.limitations})
    questions = _questions(request, missing_required, conflicts, blocked)
    summary = {
        "supported": "Complete outfit supported for supplied evidence.",
        "supported_with_conditions": "Complete outfit supported with conditions or unknown optional details.",
        "needs_information": "More verified information is needed.", "conflict": "A conflict affects evaluation.",
        "blocked": "A verified hard requirement or explicit restriction blocks the outfit.",
        "no_alternative": "No suitable supplied alternative; nothing is invented.",
        "knowledge_unavailable": "Required claims/evaluation knowledge unavailable; affected conclusions withheld.",
    }[overall]

    return CompleteOutfitEvaluation(
        evaluation_version=EVALUATION_VERSION, overall_status=overall, summary=summary,
        resolved_outfit_items=tuple(item.to_dict() for item in items),
        composition_roles=tuple({"item_id": _id(item), "name": item.name, "role": _role(item) or None, "operational_category": item.category, "status": "provided" if _role(item) else "unknown", "information_state": item.information_state} for item in items),
        applicable_formula=_formula_dict(formula), dimensions=dimensions,
        physical_feasibility_findings=tuple(f for d in dimensions.values() for f in d.findings if f.subject in {"fit_silhouette_proportion", "layering", "garment_combination"}),
        visual_coordination_findings=tuple(f for d in dimensions.values() for f in d.findings if f.subject in {"outfit_color_coordination", "fit_silhouette_proportion", "material_texture_pattern", "style_identity_aesthetic", "layering", "accessories", "footwear"}),
        practical_suitability_findings=tuple(f for d in dimensions.values() for f in d.findings if f.subject in {"occasion_lifestyle_practical", "wardrobe_based_creation", "feedback_history_learning", "layering"}),
        personalization_findings=tuple(f for key in ("style_identity_aesthetic", "feedback_history_learning", "occasion_lifestyle_practical") for f in dimensions[key].findings),
        context_findings=tuple(f for key in ("occasion_lifestyle_practical", "outfit_fundamentals_composition") for f in dimensions[key].findings),
        missing_required_roles=tuple(missing_required), optional_additions=tuple(optional_additions), conflicts=tuple(conflicts), blocked=tuple(blocked),
        alternatives=alternatives, clarification_questions=tuple(questions), limitations=tuple(limitations),
        claim_references=tuple(_unique(all_claims)), evidence_references=tuple(_unique(all_evidence)),
        knowledge_eligibility={"synthetic_internal": eligibility.synthetic_internal, "customer_eligible": False, "published": False, "k11_1_draft_support_limited": True, "unavailable_doc_ids": sorted(eligibility.unavailable_doc_ids), "unavailable_claim_ids": sorted(eligibility.unavailable_claim_ids), "withdrawn_doc_ids": sorted(eligibility.withdrawn_doc_ids), "stale_doc_ids": sorted(eligibility.stale_doc_ids), "required_claims_available": required_claims_available, "no_customer_authorization_inferred": True},
        information_consumption=_information_consumption(request),
        learning_boundary={"temporary_only": True, "persisted": False, "automatic_learning": False, "durable_updates": 0, "writes": 0, "no_permanent_preference_inference": True, "learning_controls_enabled": request.learning_controls.enabled, "learning_controls_cutoff": request.learning_controls.cutoff.isoformat() if request.learning_controls.cutoff else None, "saved_does_not_equal_worn": True, "worn_does_not_equal_liked": True},
    )


def _questions(request: CompleteOutfitRequest, missing_required: list[str], conflicts: list[str], blocked: list[str]) -> tuple[k10.GarmentQuestion, ...]:
    questions = []
    accessory_unknown = any(_is_accessory(item) and not (item.subcategory or _prop(item, "subcategory")) for item in request.current_items)
    purchase_unknown = request.max_budget is None and not request.no_purchase and request.user_context.max_budget is None and not request.user_context.no_purchase
    dress_unknown = not request.dress_requirements and not request.user_context.dress_requirements
    layer_unknown = any(_norm(item.category) == "outerwear" for item in request.current_items) and not any(_prop(item, "ease") for item in request.current_items)
    if not request.pinned_item_ids and not request.preserved_item_ids and not request.selected_item_ids:
        questions.append(k10.GarmentQuestion("which_garment_unchanged", "Which garment must remain unchanged?", "Preservation cannot be verified.", ("garment_combination", "wardrobe_based_creation"), "text"))
    if accessory_unknown:
        questions.append(k10.GarmentQuestion("accessory_functional_decorative", "Is this accessory functional or decorative?", "Accessory purpose/subtype unknown.", ("accessories",), "choice", ("functional", "decorative")))
    if not request.desired_direction and not request.desired_outcome and not request.desired_changes:
        questions.append(k10.GarmentQuestion("desired_direction", "Is the desired direction more formal or simply more structured?", "Desired change unclear.", ("style_identity_aesthetic", "refinement_transformation_alternatives"), "choice", ("more_formal", "more_structured")))
    if purchase_unknown:
        questions.append(k10.GarmentQuestion("purchase_allowed", "Is purchasing allowed?", "No-purchase versus purchase permission unknown.", ("wardrobe_based_creation", "occasion_lifestyle_practical"), "choice", ("yes", "no")))
    if layer_unknown:
        questions.append(k10.GarmentQuestion("layer_comfortable_over_existing", "Is this layer comfortable over the existing garment?", "Physical layering ease insufficiently evidenced.", ("layering",), "choice", ("yes", "no")))
    if dress_unknown:
        questions.append(k10.GarmentQuestion("occasion_dress_requirement", "Does the occasion have a specific dress requirement?", "Dress requirement unknown; occasion suitability can’t be verified.", ("occasion_lifestyle_practical",), "text"))
    answered = set(request.temporary_context.get("answered_questions", ()))
    return tuple(question for question in questions if question.question_id not in answered)[:3]


def _apply_alternative(request: CompleteOutfitRequest, spec: OutfitAlternativeSpec) -> CompleteOutfitRequest:
    items = list(request.current_items)
    removes = spec.removes_item_id or (spec.replaces_item_id if spec.kind in {"replacement", "replace", "footwear_replacement", "accessory_replacement", "more_formal", "more-casual"} else None)
    replaced = False
    if removes:
        output = []
        for item in items:
            if _id(item) == removes:
                replaced = True
                if spec.item is not None and spec.kind in {"replacement", "replace", "footwear_replacement", "accessory_replacement", "more_formal", "more-casual"}:
                    output.append(spec.item)
            else:
                output.append(item)
        items = output
    if spec.item is not None and not replaced:
        items.append(spec.item)
    return replace(request, current_items=tuple(items), alternatives=())


def _evaluate_alternative(request: CompleteOutfitRequest, spec: OutfitAlternativeSpec) -> OutfitAlternative:
    if spec.kind in {"no_alternative", "none"}:
        return no_alternative(spec.alternative_id)
    protected = set(request.pinned_item_ids) | set(request.preserved_item_ids)
    if any("preserve" in _norm(phrase) or phrase == "keep_selected" for phrase in request.preserve + spec.preserve):
        protected.update(request.selected_item_ids)
    conflicts = []
    removes = spec.removes_item_id or spec.replaces_item_id
    if removes and removes in protected:
        conflicts.append(f"Preserved/pinned garment would change: {removes}.")
    no_purchase = request.no_purchase or request.owned_only or request.user_context.no_purchase
    if no_purchase and (spec.requires_purchase or spec.unowned or spec.owned is False or (spec.item is not None and spec.item.owned is False)):
        conflicts.append("No-purchase requirement would be violated.")
    if conflicts:
        status = "blocked" if any("No-purchase" in c for c in conflicts) else "conflict"
        return OutfitAlternative(spec.alternative_id, spec.kind, status, spec.changes, tuple(request.preserve + spec.preserve), spec.tradeoffs, (), tuple(conflicts))

    revised = _apply_alternative(request, spec)
    revised_eval = evaluate_complete_outfit(revised)
    revised_conflicts = list(revised_eval.conflicts) + list(revised_eval.blocked) + conflicts
    revised_ids = {_id(item) for item in revised.current_items}
    for pid in protected:
        if pid not in revised_ids:
            revised_conflicts.append(f"Preserved/pinned garment missing: {pid}.")
    unresolved = list(revised_eval.missing_required_roles)
    if revised_conflicts:
        status = "blocked" if revised_eval.blocked else "conflict"
    elif revised_eval.overall_status == "knowledge_unavailable":
        status = "knowledge_unavailable"
    elif revised_eval.overall_status == "needs_information":
        status = "needs_information"
    else:
        status = revised_eval.overall_status
    return OutfitAlternative(
        alternative_id=spec.alternative_id, kind=spec.kind, status=status, changes=spec.changes,
        preserves=tuple(request.preserve + spec.preserve), tradeoffs=tuple(spec.tradeoffs + revised_eval.limitations[:3]),
        unresolved_requirements=tuple(dict.fromkeys(unresolved)), conflicts=tuple(dict.fromkeys(str(c) for c in revised_conflicts if c)),
        claim_refs=revised_eval.claim_references[:12], evidence_refs=revised_eval.evidence_references[:12], evaluation=revised_eval.to_dict(),
    )


@dataclass(frozen=True)
class OutfitInteraction:
    request: CompleteOutfitRequest
    evaluation: CompleteOutfitEvaluation
    answers: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(cls, request: CompleteOutfitRequest) -> OutfitInteraction:
        return cls(request=request, evaluation=evaluate_complete_outfit(request))

    def answer(self, question_id: str, value: str) -> OutfitInteraction:
        question = next((q for q in self.evaluation.clarification_questions if q.question_id == question_id), None)
        if question is None:
            raise ValueError(f"Unknown question: {question_id}")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Answer must be non-empty.")
        if question.kind == "choice" and question.options and value not in question.options:
            raise ValueError("Unsupported answer.")
        request = self.request
        temporary = dict(request.temporary_context)
        answered = list(temporary.get("answered_questions", ()))
        answered.append(question_id)
        temporary["answered_questions"] = answered
        if question_id == "which_garment_unchanged":
            valid_ids = {_id(item) for item in request.current_items if _id(item)} | {item.name for item in request.current_items if item.name}
            if value not in valid_ids:
                raise ValueError("Unknown garment.")
            request = replace(request, pinned_item_ids=tuple(dict.fromkeys(request.pinned_item_ids + (value,))), temporary_context=temporary)
        elif question_id == "accessory_functional_decorative":
            output = []
            found = False
            for item in request.current_items:
                if _is_accessory(item) and not (item.subcategory or _prop(item, "subcategory")):
                    found = True
                    properties = dict(item.properties or {})
                    properties["purpose"] = value
                    output.append(replace(item, properties=properties))
                else:
                    output.append(item)
            if not found:
                raise ValueError("No unresolved accessory.")
            request = replace(request, current_items=tuple(output), temporary_context=temporary)
        elif question_id == "desired_direction":
            request = replace(request, desired_direction=value, temporary_context=temporary)
        elif question_id == "purchase_allowed":
            request = replace(request, no_purchase=value == "no", temporary_context=temporary)
        elif question_id == "layer_comfortable_over_existing":
            output = []
            for item in request.current_items:
                if _norm(item.category) == "outerwear":
                    properties = dict(item.properties or {})
                    properties["comfort_over_existing"] = value == "yes"
                    output.append(replace(item, properties=properties))
                else:
                    output.append(item)
            request = replace(request, current_items=tuple(output), temporary_context=temporary)
        elif question_id == "occasion_dress_requirement":
            request = replace(request, dress_requirements=tuple(dict.fromkeys(request.dress_requirements + (value,))), temporary_context=temporary)
        else:
            raise ValueError("Unsupported question.")
        return OutfitInteraction(request=request, evaluation=evaluate_complete_outfit(request), answers=self.answers + ((question_id, value),))

    def correct_item(self, item_id: str, **changes: Any) -> OutfitInteraction:
        allowed = set(CompleteOutfitItem.__dataclass_fields__)
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"Unsupported correction fields: {sorted(unknown)}")
        output = []
        found = False
        for item in self.request.current_items:
            if _id(item) == item_id or item.name == item_id:
                found = True
                output.append(replace(item, **changes))
            else:
                output.append(item)
        if not found:
            raise ValueError(f"Unknown item: {item_id}")
        request = replace(self.request, current_items=tuple(output), alternatives=())
        return OutfitInteraction(request=request, evaluation=evaluate_complete_outfit(request), answers=self.answers)


def answer_clarification(request_or_interaction: CompleteOutfitRequest | OutfitInteraction, question_id: str, value: str) -> OutfitInteraction:
    interaction = request_or_interaction if isinstance(request_or_interaction, OutfitInteraction) else OutfitInteraction.create(request_or_interaction)
    return interaction.answer(question_id, value)


def correct_item(request_or_interaction: CompleteOutfitRequest | OutfitInteraction, item_id: str, **changes: Any) -> OutfitInteraction:
    interaction = request_or_interaction if isinstance(request_or_interaction, OutfitInteraction) else OutfitInteraction.create(request_or_interaction)
    return interaction.correct_item(item_id, **changes)


def evaluate_alternative(request: CompleteOutfitRequest, alternative: OutfitAlternativeSpec) -> OutfitAlternative:
    return _evaluate_alternative(request, alternative)


def no_alternative(alternative_id: str = "none") -> OutfitAlternative:
    return OutfitAlternative(alternative_id, "none", "no_alternative", (), (), (), ("No suitable supplied alternative.",), (), evaluation=None)


__all__ = [
    "CompleteOutfitEvaluation", "CompleteOutfitItem", "CompleteOutfitRequest", "EVALUATION_VERSION",
    "FeedbackEvent", "K11_SUBJECTS", "KnowledgeEligibility", "OutfitAlternative", "OutfitAlternativeSpec",
    "OutfitInteraction", "OVERALL_STATUS_PRECEDENCE", "OVERALL_STATUSES", "SUPPORTED_USER_MODEL_FIELDS",
    "SUBJECT_CLAIM_IDS", "answer_clarification", "correct_item", "evaluate_alternative", "evaluate_complete_outfit",
    "no_alternative",
]
