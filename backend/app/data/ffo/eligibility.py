"""Offline FFO admission for explicitly synthetic snapshots.

The authority callback simulates decisions in tests. This module has no receipt
loader, production authority verifier, or customer eligibility projection.
"""

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Literal, Protocol

from app.data.ffo import corpus

DecisionRole = Literal["review", "usage", "release"]
Purpose = Literal["conditional_guidance", "explanation", "decision_evaluation", "ranking"]
_SYNTHETIC_SOURCE = "Synthetic eligibility fixture"


@dataclass(frozen=True)
class Scope:
    capability: str
    purpose: Purpose
    applicability: tuple[str, ...]


@dataclass(frozen=True)
class Pin:
    document_id: str
    revision: int
    digest: str
    claim_id: str | None = None  # None denotes an exact canonical profile term.


@dataclass(frozen=True)
class Dependency:
    target: Pin
    role: Literal["essential", "optional"]


@dataclass(frozen=True)
class Binding:
    pin: Pin
    scope: Scope
    dependencies: tuple[Dependency, ...] = ()


@dataclass(frozen=True)
class Decision:
    event_id: str
    binding: Binding


@dataclass(frozen=True)
class FixtureRelease:
    release_id: str
    event_id: str
    corpus_digest: str
    withdrawal_generation: int
    members: tuple[Binding, ...]
    roots: frozenset[Binding]
    conflicting: frozenset[Pin] = frozenset()
    synthetic: Literal[True] = True


class SimulatedAuthority(Protocol):
    def __call__(self, role: DecisionRole, event_id: str, subject: Binding | FixtureRelease) -> bool: ...


@dataclass(frozen=True)
class Withdrawals:
    generation: int
    # A tombstone covers the exact revision even if someone changes its body.
    claims: frozenset[tuple[str, int, str | None]] = frozenset()
    releases: frozenset[str] = frozenset()


@dataclass
class Admission:
    projection: dict | None = None
    reason: str | None = None
    omitted_optional: int = 0
    synthetic: Literal[True] = field(default=True, init=False)
    customer_eligible: Literal[False] = field(default=False, init=False)


class FixtureEligibility:
    """Validate scoped bindings over one synthetic corpus snapshot, without caching admission."""

    def __init__(
        self, documents: list[dict], *, release: FixtureRelease,
        reviews: tuple[Decision, ...], usages: tuple[Decision, ...],
        simulate_authority: SimulatedAuthority,
    ) -> None:
        documents = deepcopy(documents)
        self._index = corpus.build_index(documents)
        if release.synthetic is not True or any(
            "-synthetic-" not in doc["doc_id"]
            or doc["provenance"]["source"] != _SYNTHETIC_SOURCE
            for doc in documents
        ):
            raise ValueError("Eligibility fixtures require explicitly synthetic documents and release")
        self._digest = corpus.content_digest(documents)
        self._document_digests = {doc["doc_id"]: corpus.content_digest([doc]) for doc in documents}
        self._release = release
        self._members = {(entry.pin, entry.scope): entry for entry in release.members}
        if len(self._members) != len(release.members) or not release.roots <= set(release.members):
            raise ValueError("Ambiguous release bindings or root outside release")
        self._reviews = self._decisions(reviews)
        self._usages = self._decisions(usages)
        self._simulate_authority = simulate_authority

    @staticmethod
    def _decisions(decisions: tuple[Decision, ...]) -> dict[tuple[Pin, Scope], Decision]:
        keyed = {(d.binding.pin, d.binding.scope): d for d in decisions}
        if len(keyed) != len(decisions):
            raise ValueError("Ambiguous fixture decisions")
        return keyed

    def admit(self, pin: Pin, scope: Scope, *, withdrawals: Withdrawals) -> Admission:
        """Check a release root. Dependency-only pins cannot be promoted to roots by callers."""
        release = self._release
        if scope.purpose not in ("conditional_guidance", "explanation", "decision_evaluation"):
            return Admission(reason="purpose_not_supported")
        if release.release_id in withdrawals.releases:
            return Admission(reason="withdrawn_release")
        if release.withdrawal_generation != withdrawals.generation:
            return Admission(reason="stale_withdrawal_generation")
        if not self._simulate_authority("release", release.event_id, release):
            return Admission(reason="release_not_authorized")
        if release.corpus_digest != self._digest:
            return Admission(reason="stale_release_content")
        binding = self._members.get((pin, scope))
        if binding is None or binding not in release.roots:
            return Admission(reason="root_not_authorized")
        return self._resolve(binding, withdrawals, frozenset())

    def _resolve(self, binding: Binding, withdrawals: Withdrawals, ancestors: frozenset[Pin]) -> Admission:
        pin, scope = binding.pin, binding.scope
        if pin in ancestors:
            return Admission(reason="dependency_cycle")
        if (pin.document_id, pin.revision, pin.claim_id) in withdrawals.claims:
            return Admission(reason="withdrawn_knowledge")
        if pin in self._release.conflicting:
            return Admission(reason="conflicting_knowledge")
        doc = self._index["by_id"].get(pin.document_id)
        if doc is None:
            return Admission(reason="missing_document")
        if type(pin.revision) is not int or pin.revision != doc["version"]:
            return Admission(reason="revision_mismatch")
        if pin.digest != self._document_digests[pin.document_id]:
            return Admission(reason="content_mismatch")
        if not corpus.is_customer_evidence(doc, self._index):
            return Admission(reason="lifecycle_ineligible")
        profile = None
        claim = None
        if pin.claim_id is None:
            if doc["doc_type"] == "term" and not doc["payload"].get("variant_of"):
                profile = doc["payload"].get("profile")
            if profile is None:
                return Admission(reason="profile_not_supported")
        else:
            if doc["doc_type"] != "rule":
                return Admission(reason="claim_document_not_supported")
            claim = next((item for item in doc.get("claims", ()) if item["claim_id"] == pin.claim_id), None)
            if claim is None:
                return Admission(reason="claim_not_found")
            if claim.get("support") not in ("supported", "limited") or not claim.get("evidence"):
                return Admission(reason="unsupported_claim")
            if claim.get("review", {}).get("document_version", pin.revision) != pin.revision:
                return Admission(reason="stale_claim_review")
            if claim["support"] == "limited":
                applicability = claim.get("applicability", {})
                if (scope.purpose != "conditional_guidance" or not scope.applicability
                        or not applicability.get("scope") or not applicability.get("conditions")
                        or not claim.get("limitations")):
                    return Admission(reason="limited_scope_not_supported")

        for role, decisions in (("review", self._reviews), ("usage", self._usages)):
            decision = decisions.get((pin, scope))
            if (decision is None or decision.binding != binding
                    or not self._simulate_authority(role, decision.event_id, binding)):
                return Admission(reason=f"{role}_not_authorized")

        if not self._matches_references(binding.dependencies, claim, profile):
            return Admission(reason="unresolved_dependency_edges")
        children = []
        omitted = 0
        for edge in binding.dependencies:
            dependency = self._members.get((edge.target, scope))
            result = (self._resolve(dependency, withdrawals, ancestors | {pin})
                      if dependency is not None else Admission(reason="dependency_not_authorized"))
            if result.reason == "dependency_cycle":
                return result
            if result.projection is None:
                if edge.role == "essential":
                    return result
                omitted += 1
                continue
            children.append({"role": edge.role, "knowledge": result.projection})
            omitted += result.omitted_optional

        projection = {"doc_id": pin.document_id, "revision": pin.revision, "digest": pin.digest,
                      "dependencies": children}
        if claim is not None:
            projection["claim"] = deepcopy({
                key: claim[key] for key in ("claim_id", "claim_type", "statement", "support", "applicability",
                                           "limitations", "uncertainty") if key in claim
            })
            projection["claim"]["evidence"] = deepcopy([
                ref for ref in claim["evidence"] if ref["kind"] == "external"
            ])
        else:
            projection.update(
                canonical_id=doc["canonical_id"], family=profile["family"],
                construction_class=profile["construction_class"], construction=deepcopy(profile["construction"]),
            )
        return Admission(projection=projection, omitted_optional=omitted)

    @staticmethod
    def _matches_references(dependencies: tuple[Dependency, ...], claim: dict | None, profile: dict | None) -> bool:
        if any(edge.role not in ("essential", "optional") or edge.target.claim_id is None for edge in dependencies):
            return False
        if claim is not None:
            # The corpus only pins a document here. This fixture policy requires a
            # single exact target claim for every cited local document.
            local = {item["doc_id"] for item in claim["evidence"] if item["kind"] == "local"}
            mapped = [edge.target.document_id for edge in dependencies]
            return len(mapped) == len(local) and set(mapped) == local
        refs = {
            (ref["doc_id"], ref["revision"], ref["claim_id"], "essential" if ref["essential"] else "optional")
            for ref in profile["claim_references"]
        }
        mapped = {(edge.target.document_id, edge.target.revision, edge.target.claim_id, edge.role)
                  for edge in dependencies}
        return len(mapped) == len(dependencies) and mapped == refs
