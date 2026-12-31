"""Offline customer-response contract for fixture-eligible grooming decisions."""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.application.grooming_eligible import (
    EligibleGroomingKnowledge, GroomingAdmission, ScopedGroomingKnowledge,
    beard_scope, evaluate_eligible_eyebrow, general_scope,
)
from app.application.grooming_interaction import GroomingInteraction, GroomingSelection
from app.application.grooming_pilot import (
    BEARD_BUDGET, BEARD_TIME, BROW_EVIDENCE, BROW_PRESERVE, COMFORT, CONDITIONAL, CONFLICT, INVENTORY, NEEDS, TIME,
    PRESERVE, PROFESSIONAL, REVERSIBLE, SUPPORTED, WITHHELD, _CONSTRUCTIONS, _SELECTIVE,
)
from app.application.grooming_pilot_context import GroomingContext
from app.domain.ports.repositories import UserProfileRecord

CONTRACT_VERSION = "k8e4.v1"
EVALUATOR_ID = "evaluate_eligible_eyebrow.v1"
SERIALIZER_ID = "serialize_eligible_result.v1"
Status = Literal[
    "guidance", "needs_information", "unavailable_prerequisite", "preservation_conflict",
    "comfort_hold", "unsupported_action", "action_withheld", "knowledge_unavailable",
    "processing_failure",
]
_IDENTITY_KEYS = frozenset({"user_id", "owner_id", "owner", "account_id"})


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GroomingRequest(_Model):
    style_profile: dict = Field(default_factory=dict)
    preferences: dict = Field(default_factory=dict)
    observations: dict = Field(default_factory=dict)
    context: GroomingContext = Field(default_factory=GroomingContext)


class EvidenceRef(_Model):
    claim_id: str
    doc_id: str
    revision: int
    selector: tuple[str, int, str]
    digest: str
    statement: str
    limitations: tuple[str, ...] = ()
    role: Literal["essential", "optional"]
    authorization: Literal["synthetic_only"] = "synthetic_only"


class Preservation(_Model):
    statement: str
    evidence: tuple[EvidenceRef, ...]


class ExplanationNote(_Model):
    statement: str
    evidence: tuple[EvidenceRef, ...]


class ActionStep(_Model):
    activity: str
    regions: tuple[str, ...]
    frequency: str
    required_resources: tuple[str, ...]
    evidence: tuple[EvidenceRef, ...]


class Alternative(_Model):
    status: str
    statement: str
    evidence: tuple[EvidenceRef, ...]


class Clarification(_Model):
    key: str
    question: str


class Withholding(_Model):
    reason: str
    evidence: tuple[EvidenceRef, ...]


class Provenance(_Model):
    source: Literal["synthetic_fixture"] = "synthetic_fixture"
    release_id: str
    corpus_digest: str
    withdrawal_generation: int
    root_doc_id: str
    root_revision: int
    root_digest: str
    root_claim_id: str | None
    scope_capability: str
    scope_purpose: str
    scope_applicability: tuple[str, ...]
    evaluator: Literal["evaluate_eligible_eyebrow.v1"] = EVALUATOR_ID
    serializer: Literal["serialize_eligible_result.v1"] = SERIALIZER_ID
    contract_version: Literal["k8e4.v1"] = CONTRACT_VERSION


class CustomerGroomingResult(_Model):
    contract_version: Literal["k8e4.v1"] = CONTRACT_VERSION
    result_type: Literal["grooming_guidance"] = "grooming_guidance"
    customer_eligible: Literal[False] = False
    authorization: Literal["synthetic_only"] = "synthetic_only"
    objective: str
    region: str
    status: Status
    summary: str
    summary_evidence: tuple[EvidenceRef, ...] = ()
    next_action: tuple[ActionStep, ...] = ()
    must_remain_unchanged: Preservation | None = None
    explanation: tuple[ExplanationNote, ...] = ()
    prerequisites: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    comfort_boundary: str | None = None
    alternative: Alternative | None = None
    unknown: tuple[str, ...] = ()
    next_question: Clarification | None = None
    withholding: Withholding | None = None
    provenance: Provenance


def normalize_request(
    *, style_profile: dict | None = None, preferences: dict | None = None,
    observations: dict | None = None, context: GroomingContext | None = None,
) -> GroomingRequest:
    """Normalize guest-style and owner-style input without owner identity or history."""

    def public(values: dict | None) -> dict:
        return {key: value for key, value in (values or {}).items() if key not in _IDENTITY_KEYS}

    return GroomingRequest(
        style_profile=public(style_profile), preferences=public(preferences),
        observations=public(observations), context=context or GroomingContext(),
    )


def _selector(claim: dict) -> tuple[str, int, str]:
    if selectors := claim.get("selectors"):
        return tuple(selectors[0])
    return claim["doc_id"], claim["revision"], claim["claim_id"]


def _ref(claim: dict) -> EvidenceRef:
    return EvidenceRef(
        claim_id=claim["claim_id"], doc_id=claim["doc_id"], revision=claim["revision"],
        selector=_selector(claim), digest=claim["projection"]["digest"],
        statement=claim["claim"].get("statement", ""),
        limitations=tuple(claim["claim"].get("limitations", ())),
        role="essential" if claim["essential"] else "optional",
    )


def _unique_refs(claims: tuple[dict, ...]) -> tuple[EvidenceRef, ...]:
    refs = {}
    for claim in claims:
        ref = _ref(claim)
        refs.setdefault(ref.selector, ref)
    return tuple(refs.values())


def _identities(value) -> tuple[tuple[str, int, str], ...]:
    if not value:
        return ()
    if isinstance(value[0], str):
        return (tuple(value),)
    return tuple(tuple(selector) for selector in value)


def _claim_for(value, claims) -> dict | None:
    selectors = _identities(value)
    return next(
        (claim for claim in claims if any(selector in claim.get("selectors", ())
                                          for selector in selectors)), None,
    )


def _has(finding: dict, pin) -> bool:
    return any(pin in claim.get("selectors", ()) for claim in finding.get("evidence", ()))


def _status(result: dict) -> Status:
    decision, entry = result["decision"], result["assessment"]
    outcome = decision["outcome"]
    if outcome == "knowledge_unavailable":
        return "knowledge_unavailable"
    if outcome == "clarification":
        return "needs_information"
    if outcome == "preservation_conflict":
        return "preservation_conflict"
    if outcome == "unsupported_objective":
        return "unsupported_action"
    if outcome == "action_withheld":
        findings = entry.get("findings", ())
        if any(finding["status"] == PROFESSIONAL and _has(finding, BROW_EVIDENCE["comfort"])
               for finding in findings):
            return "comfort_hold"
        if any(_has(finding, INVENTORY) for finding in findings):
            return "unavailable_prerequisite"
        return "action_withheld"
    return "guidance"


_SUMMARY = {
    "guidance": "Temporary brow arrangement is supported when the natural arch and outline stay unchanged.",
    "needs_information": "More information is needed before grooming guidance can be given.",
    "unavailable_prerequisite": "The required tool is not available, so the suggested action is withheld.",
    "preservation_conflict": "The requested change conflicts with the stated preservation boundary.",
    "comfort_hold": "The reported discomfort needs professional assessment before further contact.",
    "unsupported_action": "This request is outside the supported reversible eyebrow technique.",
    "action_withheld": "The action is withheld because a required condition is not met.",
    "knowledge_unavailable": "Current knowledge is not available for this request.",
    "processing_failure": "The result could not be prepared.",
}


def _provenance(snapshot: dict) -> Provenance:
    root = snapshot["root"]
    scope = snapshot["scope"]
    return Provenance(
        release_id=snapshot["release_id"], corpus_digest=snapshot["corpus_digest"],
        withdrawal_generation=snapshot["withdrawal_generation"],
        root_doc_id=root[0], root_revision=root[1], root_digest=root[2], root_claim_id=root[3],
        scope_capability=scope[0], scope_purpose=scope[1], scope_applicability=tuple(scope[2]),
    )


def _failure(result: dict, status: Status) -> CustomerGroomingResult:
    decision = result.get("decision", {})
    return CustomerGroomingResult(
        objective=decision.get("wants", {}).get("objective", "eyebrow_refinement"),
        region="brows", status=status, summary=_SUMMARY[status],
        provenance=_provenance(result["provenance"]),
    )


def _build(result: dict, admitted: frozenset) -> CustomerGroomingResult:
    decision, entry = result["decision"], result["assessment"]
    supporting = tuple(entry.get("supporting_claims", ()))
    selectors = {
        selector for claim in supporting for selector in claim.get("selectors", ())
    }
    status = _status(result)
    if status == "knowledge_unavailable":
        return _failure(result, status)
    current = lambda claim: _selector(claim) in admitted
    explanation = tuple(
        ExplanationNote(statement=note["statement"], evidence=_unique_refs((claim,)))
        for note in decision.get("why", ())
        if (claim := _claim_for(note["identity"], supporting)) and current(claim)
    )
    summary_evidence = _unique_refs(tuple(
        claim for claim in supporting
        if current(claim) and (
            BROW_EVIDENCE["arrangement"] in claim.get("selectors", ())
            or BROW_EVIDENCE["preservation"] in claim.get("selectors", ())
        )
    ))
    actions = []
    for action in decision.get("action", ()):
        evidence = _unique_refs(tuple(action.get("evidence", ())))
        if not evidence or not all(ref.selector in admitted for ref in evidence):
            return _failure(result, "knowledge_unavailable")
        actions.append(ActionStep(
            activity=action["activity"], regions=tuple(action.get("regions", ())),
            frequency=action.get("frequency", "as_needed"),
            required_resources=tuple(action.get("required_resources", ())), evidence=evidence,
        ))
    required = decision.get("required_evidence", {})
    if status == "guidance" and any(
        item["present"] and any(selector not in admitted
                                for selector in _identities(item["identity"]))
        for item in required.values() if item["identity"]
    ):
        return _failure(result, "knowledge_unavailable")
    preservation = None
    if preserved := decision.get("must_remain_unchanged"):
        claim = _claim_for(preserved["identity"], supporting)
        if claim and current(claim):
            preservation = Preservation(statement=preserved["statement"],
                                        evidence=_unique_refs((claim,)))
        elif status == "guidance":
            return _failure(result, "knowledge_unavailable")
    alternative = None
    for item in decision.get("alternative", ()):
        evidence = _unique_refs(tuple(item.get("evidence", ())))
        if evidence and all(ref.selector in admitted for ref in evidence):
            alternative = Alternative(status=item["status"], statement=item["reason"],
                                      evidence=evidence)
            break
    withholding = None
    if status not in ("guidance", "knowledge_unavailable"):
        finding = next((item for item in entry.get("findings", ())
                        if item["status"] in (PROFESSIONAL, "known_conflict", "knowledge_unavailable")),
                       None)
        evidence = _unique_refs(tuple(finding.get("evidence", ()))) if finding else ()
        if any(ref.selector not in admitted for ref in evidence):
            return _failure(result, "knowledge_unavailable")
        if reason := decision.get("withheld_reason"):
            withholding = Withholding(reason=reason, evidence=evidence)
    comfort_claim = _claim_for(BROW_EVIDENCE["comfort"], supporting)
    question = result.get("follow_up_questions") or ()
    first = question[0] if question else None
    tools = tuple(sorted({resource for action in actions
                          for resource in action.required_resources}))
    return CustomerGroomingResult(
        objective=decision["wants"]["objective"], region="brows", status=status,
        summary=_SUMMARY[status], summary_evidence=summary_evidence,
        next_action=tuple(actions), must_remain_unchanged=preservation,
        explanation=explanation,
        prerequisites=tuple(decision.get("prerequisites", ())), tools=tools,
        limitations=tuple(decision.get("limitations", ())),
        comfort_boundary=(
            comfort_claim["claim"].get("statement") if comfort_claim and current(comfort_claim)
            else None
        ),
        alternative=alternative, unknown=tuple(decision.get("unknown", ())),
        next_question=Clarification(key=first["key"], question=first["question"]) if first else None,
        withholding=withholding, provenance=_provenance(result["provenance"]),
    )


def serialize_eligible_result(
    result: dict, knowledge: EligibleGroomingKnowledge,
) -> CustomerGroomingResult:
    """Serialize after rechecking current admission; stale essential evidence fails closed."""
    if result.get("scope") != "fixture_eligible_eyebrow_decision":
        raise ValueError("Unsupported result scope")
    if result.get("authorization") != "synthetic_only" or result.get("customer_eligible") is not False:
        raise ValueError("Eligible result must remain synthetic-only")
    try:
        if result.get("provenance") != knowledge.snapshot():
            return _failure(result, "knowledge_unavailable")
        admitted = knowledge.admitted_selectors()
    except Exception:
        return _failure(result, "processing_failure")
    if admitted is None:
        return _failure(result, "knowledge_unavailable")
    return _build(result, admitted)


def evaluate_request(
    knowledge: EligibleGroomingKnowledge, request: GroomingRequest,
) -> CustomerGroomingResult:
    result = evaluate_eligible_eyebrow(
        knowledge, request.style_profile, request.preferences,
        observations=request.observations, context=request.context,
    )
    return serialize_eligible_result(result, knowledge)


# The broader envelope has independent profile, objective and child results.
# Retain the eyebrow-specific k8e4.v1 contract above for existing consumers.
AssessmentStatus = Literal[
    "guidance", "conditional_guidance", "partial_guidance", "needs_information",
    "unavailable_prerequisite", "preservation_conflict", "physical_incompatibility",
    "comfort_hold", "unsupported_action", "action_withheld", "knowledge_unavailable", "explanation_only",
    "processing_failure",
]


class ScopedEvidence(_Model):
    doc_id: str
    revision: int
    claim_id: str
    digest: str
    selectors: tuple[tuple[str, int, str], ...]
    role: Literal["essential", "optional"]
    capability: str
    purpose: str
    applicability: tuple[str, ...]


class ScopedDecisionNote(_Model):
    dimension: str
    outcome: str
    statement: str
    evidence: tuple[ScopedEvidence, ...]


class ScopedAction(_Model):
    activity: str
    regions: tuple[str, ...]
    cadence: str | None = None
    required_resources: tuple[str, ...] = ()
    required: bool
    evidence: tuple[ScopedEvidence, ...]


class ScopedConstructionRegion(_Model):
    region: str
    coverage: str | None = None
    length: str | None = None
    connection: str | None = None
    edge: str | None = None


class ScopedConstruction(_Model):
    regions: tuple[ScopedConstructionRegion, ...]
    evidence: tuple[ScopedEvidence, ...]


class ScopedProvenance(_Model):
    release_id: str
    corpus_digest: str
    withdrawal_generation: int
    root_doc_id: str
    root_revision: int
    root_digest: str
    root_claim_id: str | None
    scope_capability: str
    scope_purpose: str
    scope_applicability: tuple[str, ...]


class ScopedQuestion(Clarification):
    affected: tuple[str, ...]
    answer_target: str


class ContextBasis(_Model):
    requirement: Literal["tool_inventory", "purchase_boundary", "allowance"]
    source: Literal["request_context", "owner_record"]


class GroomingAssessment(_Model):
    result_type: Literal["beard_profile", "general_guidance", "composed_activities", "supporting_information"]
    selection: str
    region: str | None = None
    status: AssessmentStatus
    summary: str
    provenance: ScopedProvenance | None = None
    findings: tuple[ScopedDecisionNote, ...] = ()
    construction: ScopedConstruction | None = None
    context_basis: tuple[ContextBasis, ...] = ()
    actions: tuple[ScopedAction, ...] = ()
    children: tuple["GroomingAssessment", ...] = ()


class EligibleGroomingResponse(_Model):
    contract_version: Literal["k8r4.v1"] = "k8r4.v1"
    authorization: Literal["synthetic_only", "verified_ffo_receipt"] = "synthetic_only"
    customer_eligible: bool = False
    status: AssessmentStatus
    assessments: tuple[GroomingAssessment, ...] = ()
    questions: tuple[ScopedQuestion, ...] = ()
    conditional_guidance: tuple[dict, ...] = ()
    unknown_information: tuple[str, ...] = ()


_KIND = {
    "grooming.beard": "beard_profile", "grooming.direct": "general_guidance",
    "grooming.composed": "composed_activities", "grooming.supporting": "supporting_information",
}
_SUMMARY = {
    "guidance": "The assessment supports this selection within the recorded conditions.",
    "conditional_guidance": "Review the supported findings and their conditions.",
    "partial_guidance": "Some requested activities have usable guidance. Review each activity separately.",
    "needs_information": "More relevant information is needed to complete this assessment.",
    "unavailable_prerequisite": "A required resource or working condition is unavailable.",
    "preservation_conflict": "The requested change conflicts with a protected feature.",
    "physical_incompatibility": "The recorded regional observations do not meet a requirement.",
    "comfort_hold": "Reported discomfort limits the requested activity.",
    "unsupported_action": "The requested action is outside this interpretation.",
    "action_withheld": "The requested action is withheld under the recorded conditions.",
    "knowledge_unavailable": "Eligible evidence is unavailable for this assessment.",
    "processing_failure": "Grooming information could not be prepared.",
}


def _scoped_refs(items, executed, scope, knowledge) -> tuple[ScopedEvidence, ...]:
    refs = {}
    for claim in items:
        if claim not in executed or not knowledge.verified(scope, claim):
            return ()
        identity = claim["projection"]
        key = (identity["doc_id"], identity["revision"], identity["claim_id"])
        refs[key] = ScopedEvidence(
            **{field: identity[field] for field in ("doc_id", "revision", "claim_id", "digest", "role")},
            selectors=tuple(claim["selectors"]), capability=scope.capability,
            purpose=scope.purpose, applicability=scope.applicability,
        )
    return tuple(refs.values())


def _scoped_status(entry, kind, findings, actions, children) -> AssessmentStatus:
    if (entry["status"] == WITHHELD or any(issue["reason"] == "knowledge_unavailable"
                                         for issue in entry.get("knowledge_issues", ()))):
        return "knowledge_unavailable"
    if entry.get("coverage") == "knowledge_only":
        return "unsupported_action"
    if entry.get("coverage") == "unresolved":
        return "unsupported_action"
    if children:
        positive = {"guidance", "conditional_guidance", "partial_guidance"}
        if any(child.status in positive for child in children) and any(child.status not in positive for child in children):
            return "partial_guidance"
        if all(child.status == "knowledge_unavailable" for child in children):
            return "knowledge_unavailable"
    if entry["status"] == PROFESSIONAL:
        return "comfort_hold" if any(COMFORT in ref.selectors for note in findings for ref in note.evidence) else "unsupported_action"
    if entry["status"] == CONFLICT:
        conflicts = [note for note in findings if note.outcome == CONFLICT]
        if any(note.dimension == "preservation"
               or any(set(ref.selectors) & {REVERSIBLE, BROW_PRESERVE, PRESERVE, _SELECTIVE}
                      for ref in note.evidence) for note in conflicts):
            return "preservation_conflict"
        if any(note.dimension == "physical" for note in conflicts):
            return "physical_incompatibility"
        if any(any(INVENTORY in ref.selectors for ref in note.evidence) for note in conflicts):
            return "unavailable_prerequisite"
        return "action_withheld"
    if entry["status"] == NEEDS:
        return "needs_information"
    if actions or findings or children:
        return "guidance" if entry["status"] == SUPPORTED else "conditional_guidance"
    return "knowledge_unavailable"


def _prepare_assessment(entry: dict, knowledge: ScopedGroomingKnowledge, state: GroomingInteraction) -> GroomingAssessment:
    context = state.context
    canonical = entry.get("canonical_id")
    region = entry.get("region")
    selection = canonical or entry["objective"]
    scope = beard_scope(canonical) if canonical else general_scope(selection, region)
    kind = _KIND[scope.capability]
    executed = entry.get("supporting_claims", ())

    def refs(items):
        return _scoped_refs(items, executed, scope, knowledge)

    findings = []
    dimensions = {name: values["findings"] for name, values in entry.get("dimensions", {}).items()}
    if "findings" in entry:
        dimensions["assessment"] = entry["findings"]
    dimensions["transformation_detail"] = [
        {"reason": f"Consider the recorded {change['kind'].replace('_', ' ')} change in {change['region']}.",
         "status": CONDITIONAL, "evidence": change["evidence"]}
        for change in entry.get("transformation", ())
        if change.get("evidence") and entry["status"] in (SUPPORTED, CONDITIONAL)
    ]
    dimensions["alternative"] = [item for item in entry.get("alternatives", ()) if "reason" in item]
    for alternative in entry.get("alternatives", ()):
        target = alternative.get("canonical_id")
        if not target:
            continue
        target_scope = beard_scope(target)
        target_claims = [claim for item in alternative["dimensions"]["physical"]["findings"]
                         for claim in item["evidence"]]
        physical = _scoped_refs(target_claims, target_claims, target_scope, knowledge)
        comparison = refs(alternative["evidence"])
        if physical and comparison:
            findings.append(ScopedDecisionNote(
                dimension="alternative", outcome=CONDITIONAL,
                statement=f"Consider {target.removeprefix('grooming-').replace('-', ' ')} within its assessed conditions.",
                evidence=(*comparison, *physical),
            ))
    for dimension, items in dimensions.items():
        for item in items:
            if evidence := refs(item.get("evidence", ())):
                findings.append(ScopedDecisionNote(dimension=dimension, outcome=item["status"],
                                                   statement=item["reason"], evidence=evidence))
    actions = []
    missing_required_action = False
    if kind == "general_guidance" and entry["status"] in (SUPPORTED, CONDITIONAL):
        for item in (*entry.get("activities", ()), *entry.get("optional_activities", ())):
            if evidence := refs(item.get("evidence", ())):
                actions.append(ScopedAction(
                    activity=item["activity"], regions=tuple(item.get("regions", ())),
                    cadence=item.get("frequency") if context.cadence is not None else None,
                    required_resources=tuple(item.get("required_resources", ())),
                    required=item["required"], evidence=evidence,
                ))
            elif item["required"]:
                missing_required_action = True
    children = tuple(_prepare_assessment(task, knowledge, state) for task in entry.get("tasks", ()))
    status = ("knowledge_unavailable" if missing_required_action
              else _scoped_status(entry, kind, findings, actions, children))
    provenance = knowledge.provenance(scope)
    if provenance is None and status != "unsupported_action":
        status = "knowledge_unavailable"
    construction = None
    if canonical and canonical in _CONSTRUCTIONS and entry.get("construction") and provenance:
        evidence = refs([claim for claim in executed if _CONSTRUCTIONS[canonical] in claim["selectors"]])
        if evidence:
            construction = ScopedConstruction(
                regions=tuple(ScopedConstructionRegion(
                    region=area, **{key: value for key, value in attributes.items()
                                    if key in ("coverage", "length", "connection", "edge")},
                ) for area, attributes in entry["construction"].get("regions", {}).items()),
                evidence=evidence,
            )
    basis = []
    if status != "knowledge_unavailable":
        if context.tools is not None and any(action.required_resources for action in actions):
            basis.append(ContextBasis(requirement="tool_inventory", source="request_context"))
        practical = state.resolved_inputs["practical"]
        pins = {pin for note in findings for ref in note.evidence for pin in ref.selectors}
        if pins & {INVENTORY, BEARD_BUDGET}:
            if practical["max_budget"] == 0:
                basis.append(ContextBasis(requirement="purchase_boundary", source="owner_record"))
            elif context.avoid_purchases is True:
                basis.append(ContextBasis(requirement="purchase_boundary", source="request_context"))
        allowance = {"daily": "daily_styling_minutes", "periodic": "weekly_maintenance_minutes"}.get(context.cadence)
        if allowance and pins & {TIME, BEARD_TIME}:
            if practical[allowance] is not None:
                basis.append(ContextBasis(requirement="allowance", source="owner_record"))
            elif getattr(context, allowance) is not None:
                basis.append(ContextBasis(requirement="allowance", source="request_context"))
    return GroomingAssessment(
        result_type=kind, selection=selection, region=region, status=status, summary=_SUMMARY[status],
        construction=construction, context_basis=tuple(basis),
        findings=tuple(findings) if status != "knowledge_unavailable" else (),
        actions=tuple(actions) if status in ("guidance", "conditional_guidance") else (),
        children=children, provenance=ScopedProvenance(**provenance) if provenance else None,
    )


def _prepare_response(state: GroomingInteraction, knowledge: ScopedGroomingKnowledge) -> EligibleGroomingResponse:
    assessments = tuple(
        _prepare_assessment(entry, knowledge, state)
        for entry in (*state.assessment["beard"], *state.assessment["general"])
    )

    def available(assessment):
        if assessment.status in ("needs_information", "partial_guidance") and assessment.provenance:
            yield assessment.selection
        for child in assessment.children:
            yield from available(child)

    selectable = {key for assessment in assessments for key in available(assessment)}
    questions = tuple(
        ScopedQuestion(key=item.key, question=item.question, affected=tuple(key for key in item.affected if key in selectable),
                       answer_target=item.answer_target)
        for item in state.questions if item.answer_target and selectable.intersection(item.affected)
    )
    statuses = {item.status for item in assessments}
    if len(statuses) == 1:
        status = next(iter(statuses))
    elif statuses & {"guidance", "conditional_guidance", "partial_guidance"}:
        status = "partial_guidance"
    elif questions:
        status = "needs_information"
    else:
        status = "action_withheld"
    return EligibleGroomingResponse(status=status, assessments=assessments, questions=questions)


@dataclass(frozen=True)
class EligibleGroomingInteraction:
    """Offline continuation; the response is the only presentation payload."""

    response: EligibleGroomingResponse
    _admission: GroomingAdmission = field(repr=False)
    _state: GroomingInteraction | None = field(repr=False)

    @classmethod
    def _run(cls, admission, evaluate):
        state = None
        try:
            for _ in range(2):
                knowledge = admission.open()
                state = evaluate(knowledge)
                if knowledge.current():
                    prepared = _prepare_response(state, knowledge)
                    if knowledge.current():
                        return cls(prepared, admission, state)
        except Exception:
            return cls(EligibleGroomingResponse(status="processing_failure"), admission, state)
        return cls(EligibleGroomingResponse(status="knowledge_unavailable"), admission, state)

    @classmethod
    def guest(cls, admission: GroomingAdmission, selection: GroomingSelection, *, observations=None):
        return cls._run(admission, lambda knowledge: GroomingInteraction.guest(
            selection, observations=observations, knowledge=knowledge,
        ))

    @classmethod
    def returning(cls, admission: GroomingAdmission, selection: GroomingSelection, *, owner: UserProfileRecord,
                  observations=None):
        return cls._run(admission, lambda knowledge: GroomingInteraction.returning(
            selection, owner=owner, observations=observations, knowledge=knowledge,
        ))

    def refresh(self) -> "EligibleGroomingInteraction":
        return self._run(self._admission, self._state.refresh) if self._state is not None else self

    def answer(self, key: str, value: object) -> "EligibleGroomingInteraction":
        current = self.refresh()
        if current._state is None:
            return current
        offered = {question.key for question in current.response.questions}
        previously_offered = {question.key for question in self.response.questions}
        if current.response.status in ("knowledge_unavailable", "processing_failure") and key in previously_offered:
            return current
        if key not in offered and key not in current._state._answered:
            raise ValueError("This eligible interaction has not requested that temporary answer.")
        answered = current._state._with_answer(key, value)
        return self._run(self._admission, answered.refresh)
