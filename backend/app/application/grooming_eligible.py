"""Fixture-only bridge from admitted FFO claims to the internal grooming evaluator."""

from dataclasses import dataclass
from typing import Callable, Mapping

from app.application.grooming_pilot import (
    BROW_EVIDENCE, CONDITIONAL, CONFLICT, NEEDS, PROFESSIONAL, WITHHELD,
    COMFORT, PRESERVE, REGROWTH, ROUTINE, TOOL_CARE, BROW_PRESERVE,
    _ACTIONS, _CONSTRUCTIONS, _ELECTRIC, _MANUAL, _SELECTIVE, _SUPPORTING, evaluate_grooming,
)
from app.application.grooming_pilot_context import GroomingContext
from app.data.ffo.grooming_access import _CROSS_REGION, _GENERAL, _REGIONAL_OBJECTIVES
from app.data.ffo.eligibility import Admission, FixtureEligibility, Pin, Scope, Withdrawals

Selector = tuple[str, int, str]
_PACKS = {
    ("eyebrow_refinement", "brows"): None,
    ("tools", None): frozenset({"tool-care-follows-model-and-use"}),
    ("skin_comfort", None): frozenset({
        "recurring-discomfort-limits-contact", "stop-on-recurring-discomfort",
    }),
    ("products", None): frozenset({
        "recurring-discomfort-limits-contact", "stop-on-recurring-discomfort",
    }),
}


def _project_claims(root: dict, selectors: Mapping) -> list[dict]:
    claims = []

    def walk(projection: dict, role: str) -> None:
        claim = projection.get("claim")
        if claim is not None:
            identity = (projection["doc_id"], claim["claim_id"])
            claims.append({
                "doc_id": projection["doc_id"],
                "revision": projection["revision"],
                "claim_id": claim["claim_id"],
                "claim": claim,
                "essential": role == "essential",
                "selectors": list(selectors.get(identity, ())),
                "projection": {
                    "doc_id": projection["doc_id"], "revision": projection["revision"],
                    "digest": projection["digest"], "claim_id": claim["claim_id"], "role": role,
                },
                "authorization": "synthetic_only",
            })
        for edge in projection.get("dependencies", ()):
            walk(edge["knowledge"], role if role == "optional" else edge["role"])

    walk(root, "essential")
    return claims


class EligibleGroomingKnowledge:
    """Expose only exact admitted claims under the evaluator's selector identities."""

    def __init__(
        self, boundary: FixtureEligibility, *, scope: Scope, root: Pin,
        selectors: Mapping[tuple[str, str], tuple[Selector, ...]],
        withdrawals: Callable[[], Withdrawals],
    ) -> None:
        self.boundary = boundary
        self.scope = scope
        self.root = root
        self._selectors = dict(selectors)
        self._withdrawals = withdrawals

    def _claims(self) -> tuple[list[dict] | None, list[dict]]:
        admission: Admission = self.boundary.admit(
            self.root, self.scope, withdrawals=self._withdrawals(),
        )
        if admission.projection is None:
            return None, [{"reason": admission.reason or "knowledge_unavailable"}]
        claims = _project_claims(admission.projection, self._selectors)
        issues = []
        if admission.omitted_optional:
            issues.append({"reason": "optional_claims_omitted", "count": admission.omitted_optional})
        return claims, issues

    def retrieve_internal_general_grooming(
        self, *, objective: str | None = None, region: str | None = None,
    ) -> dict:
        key = (objective, region)
        if key not in _PACKS:
            return {"objective": objective, "region": region, "claims": [],
                    "issues": [{"reason": "unsupported_objective"}], "customer_eligible": False}
        claims, issues = self._claims()
        if claims is None:
            return {"objective": objective, "region": region, "claims": [],
                    "issues": issues, "customer_eligible": False}
        wanted = _PACKS[key]
        if wanted is not None:
            claims = [item for item in claims if item["claim_id"] in wanted]
            issues = [issue for issue in issues if issue["reason"] != "optional_claims_omitted"]
        return {"objective": objective, "region": region, "claims": claims,
                "issues": issues, "customer_eligible": False}

    def lookup_internal_grooming_claim(self, doc_id: str, revision: int, claim_id: str) -> dict:
        claims, issues = self._claims()
        for item in claims or ():
            if (doc_id, revision, claim_id) in item["selectors"]:
                return {"claim": item, "issue": None}
        reason = issues[0]["reason"] if issues else "claim_not_in_eligible_projection"
        return {"claim": None, "issue": {
            "reason": reason, "doc_id": doc_id, "revision": revision, "claim_id": claim_id,
        }}

    def lookup_internal_grooming_profile(self, canonical_id: str) -> dict | None:
        return None

    def snapshot(self) -> dict:
        release, withdrawals = self.boundary._release, self._withdrawals()
        return {
            "release_id": release.release_id, "corpus_digest": release.corpus_digest,
            "withdrawal_generation": withdrawals.generation,
            "root": (
                self.root.document_id, self.root.revision, self.root.digest, self.root.claim_id,
            ),
            "scope": (
                self.scope.capability, self.scope.purpose, self.scope.applicability,
            ),
        }

    def admitted_selectors(self) -> frozenset[Selector] | None:
        claims, _ = self._claims()
        if claims is None:
            return None
        return frozenset(selector for item in claims for selector in item["selectors"])


def _outcome(entry: dict, preservation_conflict: bool, comfort_held: bool) -> str:
    blocking = [
        issue for issue in entry.get("knowledge_issues", ())
        if issue["reason"] != "optional_claims_omitted"
    ]
    if entry["status"] == WITHHELD or blocking:
        return "knowledge_unavailable"
    if entry["status"] == PROFESSIONAL:
        return "action_withheld" if comfort_held else "unsupported_objective"
    if entry["status"] == CONFLICT:
        return "preservation_conflict" if preservation_conflict else "action_withheld"
    if entry["status"] == NEEDS:
        return "clarification"
    if entry.get("activities"):
        return "conditional_arrangement_guidance"
    return "leave_unchanged"


def _decision(entry: dict, result: dict) -> dict:
    claims = [*entry.get("supporting_claims", ()), *entry.get("projected_only_claims", ())]
    preservation = BROW_EVIDENCE["preservation"]
    conflict = any(
        finding["status"] == CONFLICT
        and any(preservation in claim.get("selectors", ()) for claim in finding["evidence"])
        for finding in entry.get("findings", ())
    )
    comfort_held = any(
        finding["status"] == PROFESSIONAL
        and any(BROW_EVIDENCE["comfort"] in claim.get("selectors", ()) for claim in finding["evidence"])
        for finding in entry.get("findings", ())
    )
    required = {}
    for name, pin in BROW_EVIDENCE.items():
        item = next((claim for claim in claims if pin in claim.get("selectors", ())), None)
        required[name] = {
            "claim_id": pin[2], "present": item is not None,
            "statement": item["claim"].get("statement") if item else None,
            "identity": item["selectors"] if item else [],
        }
    outcome = _outcome(entry, conflict, comfort_held)
    held = next(
        (finding["reason"] for finding in entry.get("findings", ())
         if finding["status"] in (WITHHELD, CONFLICT, PROFESSIONAL, NEEDS)),
        None,
    )
    return {
        "outcome": outcome,
        "wants": {
            "objective": "eyebrow_refinement", "region": "brows",
            "desired_finish": result["inputs"]["temporary"].get("desired_finish"),
            "protected": result["inputs"]["protected"],
        },
        "known": {
            "appearance": result["inputs"]["appearance"],
            "practical": result["inputs"]["practical"],
            "temporary": result["inputs"]["temporary"],
        },
        "unknown": [gap["key"] for gap in entry.get("missing_information", ())],
        "action": entry.get("activities", []),
        "why": [
            {"claim_id": claim["claim_id"], "doc_id": claim["doc_id"], "revision": claim["revision"],
             "statement": claim["claim"].get("statement"), "identity": claim.get("selectors", [])}
            for claim in entry.get("supporting_claims", ())
        ],
        "must_remain_unchanged": (
            {
                "claim_id": preservation[2],
                "statement": required["preservation"]["statement"],
                "identity": required["preservation"]["identity"],
            }
            if required["preservation"]["present"] else None
        ),
        "required_evidence": required,
        "prerequisites": sorted({
            resource for activity in entry.get("activities", ())
            for resource in activity.get("required_resources", ())
        }),
        "limitations": sorted({
            limitation for claim in claims for limitation in claim["claim"].get("limitations", ())
        }),
        "alternative": entry.get("alternatives", []),
        "next_question": (
            result["follow_up_questions"][0]["question"] if result["follow_up_questions"] else None
        ),
        "withheld_reason": held,
    }


def evaluate_eligible_eyebrow(
    knowledge: EligibleGroomingKnowledge, style_profile: dict, preferences: dict, *,
    observations: dict | None = None, context: GroomingContext | None = None,
) -> dict:
    result = evaluate_grooming(
        style_profile, preferences, observations=observations,
        context=context or GroomingContext(), knowledge=knowledge,
        general=(("eyebrow_refinement", "brows"),),
    )
    entry = result["general"][0]
    return {
        "scope": "fixture_eligible_eyebrow_decision", "customer_eligible": False,
        "authorization": "synthetic_only", "provenance": knowledge.snapshot(),
        "decision": _decision(entry, result),
        "assessment": entry, "follow_up_questions": result["follow_up_questions"],
        "inputs": result["inputs"],
    }


@dataclass(frozen=True)
class GroomingGrant:
    """An explicitly configured synthetic root and its evaluator selector bindings."""

    root: Pin
    selectors: Mapping[tuple[str, str], tuple[Selector, ...]]


def general_scope(objective: str, region: str | None) -> Scope:
    if objective in _SUPPORTING:
        capability = "grooming.supporting"
    elif objective in ("combined_minimal", "routine"):
        capability = "grooming.composed"
    else:
        capability = "grooming.direct"
    return Scope(capability, "conditional_guidance", (objective,) if region is None else (objective, region))


def beard_scope(canonical_id: str) -> Scope:
    return Scope("grooming.beard", "conditional_guidance", (canonical_id,))


class GroomingAdmission:
    """Trusted synthetic configuration. Each evaluation opens a fresh scoped reader."""

    def __init__(self, boundary: FixtureEligibility, grants: Mapping[Scope, GroomingGrant],
                 withdrawals: Callable[[], Withdrawals]) -> None:
        self._boundary = boundary
        self._grants = {scope: GroomingGrant(grant.root, dict(grant.selectors)) for scope, grant in grants.items()}
        self._withdrawals = withdrawals

    def open(self) -> "ScopedGroomingKnowledge":
        return ScopedGroomingKnowledge(self._boundary, self._grants, self._withdrawals)


class ScopedGroomingKnowledge:
    """Per-evaluation reader and witness. No unrestricted knowledge accessor is present."""

    def __init__(self, boundary, grants, withdrawals) -> None:
        self._boundary = boundary
        self._grants = grants
        self._withdrawals = withdrawals
        self._initial = withdrawals()
        self._seen: dict[Scope, Admission] = {}
        self._changed = False

    def _admit(self, scope: Scope, withdrawals: Withdrawals) -> Admission:
        grant = self._grants.get(scope)
        if grant is None or (grant.root.claim_id is None) != (scope.capability == "grooming.beard"):
            return Admission(reason="scope_not_authorized")
        return self._boundary.admit(grant.root, scope, withdrawals=withdrawals)

    def _read(self, scope: Scope) -> tuple[dict, list[dict]]:
        current = self._withdrawals()
        admission = self._admit(scope, current)
        if current != self._initial or admission != self._seen.setdefault(scope, admission):
            self._changed = True
        if admission.projection is None:
            return {}, []
        claims = _project_claims(admission.projection, self._grants[scope].selectors)
        mapped = {}
        for item in claims:
            item["scope"] = scope
            for selector in item["selectors"]:
                identity = (item["doc_id"], item["revision"], item["claim_id"])
                if selector[2] != item["claim_id"] or mapped.setdefault(selector, identity) != identity:
                    return {}, []
        return admission.projection, claims

    def current(self) -> bool:
        """Re-admit accessed roots before delivering any prepared response."""
        now = self._withdrawals()
        if self._changed or now != self._initial:
            return False
        return (all(self._admit(scope, now) == prior for scope, prior in self._seen.items())
                and self._withdrawals() == now)

    def provenance(self, scope: Scope) -> dict | None:
        prior = self._seen.get(scope)
        if prior is None or prior.projection is None:
            return None
        root = self._grants[scope].root
        release = self._boundary._release
        return {
            "release_id": release.release_id, "corpus_digest": release.corpus_digest,
            "withdrawal_generation": self._initial.generation,
            "root_doc_id": root.document_id, "root_revision": root.revision, "root_digest": root.digest,
            "root_claim_id": root.claim_id, "scope_capability": scope.capability,
            "scope_purpose": scope.purpose, "scope_applicability": scope.applicability,
        }

    def verified(self, scope: Scope, claim: dict) -> bool:
        prior = self._seen.get(scope)
        if claim.get("scope") != scope or prior is None or prior.projection is None:
            return False
        return any(
            all(claim.get(key) == admitted.get(key) for key in
                ("doc_id", "revision", "claim_id", "claim", "projection", "selectors", "essential"))
            for admitted in _project_claims(prior.projection, self._grants[scope].selectors)
        )

    def retrieve_internal_general_grooming(self, *, objective=None, region=None) -> dict:
        return self.retrieve_scoped_general(objective=objective, region=region, requested_objective=objective,
                                            requested_region=region)

    def retrieve_scoped_general(self, *, objective, region, requested_objective, requested_region) -> dict:
        if requested_objective not in _GENERAL or (requested_region is not None and (
            requested_region not in _REGIONAL_OBJECTIVES
            or requested_objective not in _REGIONAL_OBJECTIVES[requested_region] + _CROSS_REGION
        )):
            return {"objective": objective, "region": region, "claims": [],
                    "issues": [{"reason": "unresolved_objective_region"}], "customer_eligible": False}
        scope = general_scope(requested_objective, requested_region)
        _, claims = self._read(scope)
        selectors = {pin for item in claims for pin in item["selectors"]}
        # The same scope supplies all auxiliary reads for one evaluator leaf.
        # A separately selected child starts its own scope in the pilot.
        if scope.capability == "grooming.direct":
            required = {COMFORT}
            if requested_objective != "skin_comfort":
                required.add(TOOL_CARE)
            if requested_objective in _ACTIONS:
                required.add(_ACTIONS[requested_objective][1])
            if requested_objective == "eyebrow_refinement":
                required.add(BROW_PRESERVE)
            if requested_objective == "selective_removal":
                required.add(_SELECTIVE)
            if requested_objective in ("clean_shaven", "selective_removal") and not selectors & {_MANUAL, _ELECTRIC}:
                claims = []
            if not required <= selectors:
                claims = []
        elif scope.capability == "grooming.composed" and ROUTINE not in selectors:
            claims = []
        return {"objective": objective, "region": region, "claims": claims,
                "issues": [] if claims else [{"reason": "knowledge_unavailable"}],
                "customer_eligible": False, "eligible_only": True}

    def lookup_internal_grooming_profile(self, canonical_id: str) -> dict | None:
        profile, claims = self._read(beard_scope(canonical_id))
        if profile.get("canonical_id") != canonical_id:
            return None
        pins = {pin for item in claims for pin in item["selectors"]}
        if canonical_id in _CONSTRUCTIONS and not {COMFORT, PRESERVE, REGROWTH} <= pins:
            return None
        return {**profile, "complete": True, "claims": claims, "issues": [], "eligible_only": True}

    def lookup_scoped_grooming_claim(self, canonical_id: str, doc_id: str, revision: int, claim_id: str) -> dict:
        _, claims = self._read(beard_scope(canonical_id))
        claim = next((item for item in claims if (doc_id, revision, claim_id) in item["selectors"]), None)
        return {"claim": claim, "issue": None}
