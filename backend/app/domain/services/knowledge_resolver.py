"""Pure-domain Shared Knowledge Resolution and Eligibility Foundation (Module 4 — D1.3).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Connects resolved Stage-1 `DecisionContext` / `ContextBuildResult` inputs
to existing Module 3 Fashion Knowledge (`app.data.ffo.*`) and operational
catalog contracts (`KnowledgeSource` port) while preserving lifecycle,
claim/evidence, snapshot/receipt, and customer-eligibility restrictions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any

from app.data import catalog
from app.data.ffo import (
    FFO_VERSION,
    aesthetic_access,
    color_access,
    corpus,
    garment_access,
    grooming_access,
    occasion_practical_access,
    outfit_access,
    trend_access,
)
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.decision_context import (
    DecisionContext,
    KnowledgeMetadataSnapshot,
    _freeze_value,
)

SUPPORTED_DOMAINS: tuple[str, ...] = (
    "face",
    "hair",
    "grooming",
    "color",
    "garment",
    "footwear",
    "accessory",
    "outfit",
    "aesthetic",
    "occasion",
    "trend",
)

USAGE_PURPOSES: tuple[str, ...] = (
    "internal_inspection",
    "ranking",
    "explanation",
    "decision_evaluation",
    "conditional_guidance",
)

_DOMAIN_ENTITY_KINDS: dict[str, tuple[str, ...]] = {
    "face": ("face",),
    "hair": ("hair",),
    "grooming": ("grooming",),
    "color": ("color",),
    "garment": ("garment", "garment_construction", "fit", "silhouette", "material", "textile", "pattern"),
    "footwear": ("footwear",),
    "accessory": ("accessory", "bag", "jewelry"),
    "outfit": ("outfit", "garment", "footwear", "accessory"),
    "aesthetic": ("aesthetic", "culture"),
    "occasion": ("occasion", "climate"),
    "trend": (),
}

# Mirrors CatalogKnowledgeSource operational-to-FFO related associations
# without importing infrastructure.
_OPERATIONAL_HAIRSTYLE_RELATED: dict[str, tuple[str, str]] = {
    "textured_quiff": (
        "hair-textured-quiff",
        "Catalog copy does not establish full regional construction of the canonical hair profile.",
    ),
    "classic_pompadour": (
        "hair-classic-pompadour",
        "Catalog copy does not establish full regional construction of the canonical hair profile.",
    ),
}

_OPERATIONAL_GROOMING_RELATED: dict[str, tuple[str, str]] = {
    "structured_goatee": (
        "grooming-classic-goatee",
        "Chin framing is shared; upper-lip coverage and the exact perimeter are unresolved.",
    ),
    "classic_stubble": (
        "grooming-stubble",
        "The 3 mm catalog target describes stubble; overlapping length ranges do not establish a named variant.",
    ),
    "full_beard": (
        "grooming-full-beard",
        "Full-beard framing is shared; the catalog does not establish regional coverage or moustache connection.",
    ),
    "goatee_with_mustache": (
        "grooming-goatee-with-moustache",
        "Both combine chin and upper-lip hair; the catalog does not specify mouth-corner connection.",
    ),
}


# ---------------------------------------------------------------------------
# Authorization & Query Contracts
# ---------------------------------------------------------------------------


_TRUSTED_AUTH_TOKEN = object()


@dataclass(frozen=True)
class TrustedKnowledgeAuthorization:
    """Explicit gate and receipt-bundle authorization supplied by application composition.

    Never constructed from `KnowledgeMetadataSnapshot`. Fail-closed by default:
    `gate_active=False` and `receipt_bundle=None`. Direct construction without
    the trusted application verification boundary cannot activate `gate_active`.
    """

    domain: str
    purpose: str = "decision_evaluation"
    gate_active: bool = False
    receipt_bundle: ReceiptBundleResult | None = None
    allow_test_only: bool = False
    isolated_inspection: bool = False
    expected_corpus_digest: str | None = None
    expected_doc_version: int | None = None
    _verification_token: object | None = field(default=None, repr=False, compare=False)


def issue_verified_authorization(
    *,
    domain: str,
    purpose: str,
    receipt_bundle: ReceiptBundleResult,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
) -> TrustedKnowledgeAuthorization:
    """Issue a verified `TrustedKnowledgeAuthorization` from an already-verified gate."""
    if receipt_bundle.bundle_status != "verified" or not receipt_bundle.is_trusted:
        raise ValueError("Cannot issue verified authorization from untrusted receipt bundle")
    if receipt_bundle.test_only and not allow_test_only:
        raise ValueError("Cannot issue verified authorization for test_only bundle without allow_test_only")
    if not receipt_bundle.approvals:
        raise ValueError("Cannot issue verified authorization from empty receipt approvals")
    return TrustedKnowledgeAuthorization(
        domain=domain,
        purpose=purpose,
        gate_active=True,
        receipt_bundle=receipt_bundle,
        allow_test_only=allow_test_only,
        isolated_inspection=isolated_inspection,
        expected_corpus_digest=expected_corpus_digest,
        expected_doc_version=expected_doc_version,
        _verification_token=_TRUSTED_AUTH_TOKEN,
    )


@dataclass(frozen=True)
class KnowledgeQuery:
    """Explicit bounded query for knowledge resolution."""

    domain: str
    concept: str | None = None
    catalog_code: str | None = None
    entity_kind: str | None = None
    rule_id: str | None = None
    subject: str | None = None
    usage_purpose: str = "decision_evaluation"
    include_relationships: bool = True
    include_claims: bool = True

    def __post_init__(self) -> None:
        if self.domain not in SUPPORTED_DOMAINS:
            raise ValueError(f"Unsupported knowledge domain: {self.domain!r}")
        if self.usage_purpose not in USAGE_PURPOSES:
            raise ValueError(f"Unsupported usage purpose: {self.usage_purpose!r}")


# ---------------------------------------------------------------------------
# Immutable Result & Trace Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IdentityResolutionRecord:
    """Canonical, alias, or operational identity resolution outcome."""

    raw_query: object
    resolution_kind: str
    canonical_id: str | None = None
    candidate_ids: tuple[str, ...] = ()
    entity_kind: str | None = None
    alias_used: str | None = None
    operational_code: str | None = None
    mapping_kind: str | None = None


@dataclass(frozen=True)
class RuleReferenceRecord:
    """Immutable reference to an existing FFO rule without executing it."""

    doc_id: str
    revision: int
    status: str
    subject: str | None = None
    when: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    effect: str | None = None
    customer_eligible: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "when", _freeze_value(self.when))


@dataclass(frozen=True)
class RelationshipReferenceRecord:
    """Immutable reference to an existing FFO relationship document."""

    doc_id: str
    revision: int
    status: str
    rel_type: str
    role: str | None
    direction: str
    subject: str
    object: str
    related_id: str
    related_entity_kind: str | None
    endpoints_resolved: bool
    customer_eligible: bool = False


@dataclass(frozen=True)
class EvidenceReferenceRecord:
    """Immutable evidence reference preserving source availability and status."""

    kind: str
    reference: str
    locator: str | None = None
    resolved: bool = False
    source_status: str | None = None
    source_revision: int | None = None


@dataclass(frozen=True)
class ClaimReferenceRecord:
    """Immutable claim reference preserving support, review, and usage restrictions."""

    doc_id: str
    document_version: int
    claim_id: str
    claim_type: str | None
    role: str | None
    statement: str
    support: str
    reviewed: bool
    review_document_version: int | None
    review_stale: bool
    applicability: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    evidence: tuple[EvidenceReferenceRecord, ...] = ()
    limitations: tuple[str, ...] = ()
    usage_restrictions: tuple[str, ...] = ()


@dataclass(frozen=True)
class EligibilityOutcome:
    """Purpose-specific lifecycle, review, receipt, and gate eligibility outcome."""

    requested_purpose: str
    eligible: bool
    customer_eligible: bool
    rankable: bool
    explanation_eligible: bool
    internal_inspection_allowed: bool
    gate_active: bool
    receipt_verified: bool
    reason: str
    restrictions: tuple[str, ...] = ()
    conditional_guidance_eligible: bool = False


@dataclass(frozen=True)
class ResolvedKnowledgeItem:
    """Typed, immutable, bounded resolved knowledge payload for one query."""

    requested_concept: str
    identity: IdentityResolutionRecord
    resolution_status: str
    domain: str
    knowledge_source: str
    doc_id: str | None
    doc_type: str | None
    doc_version: int | None
    attributes: Mapping[str, Any]
    rules: tuple[RuleReferenceRecord, ...]
    relationships: tuple[RelationshipReferenceRecord, ...]
    claims: tuple[ClaimReferenceRecord, ...]
    evidence_available: bool
    lifecycle_status: str | None
    usage_purpose: str
    eligibility: EligibilityOutcome
    source_limitations: tuple[str, ...] = ()
    snapshot_digest: str | None = None
    representation_limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "attributes", _freeze_value(self.attributes))


@dataclass(frozen=True)
class KnowledgeResolutionTraceEntry:
    """Structured D7/D8-ready trace entry for one knowledge resolution request."""

    requested_knowledge: str
    domain: str
    resolved_identity: str | None
    source: str
    applicable_version: str
    retrieval_result: str
    resolved: bool
    available: bool
    eligible: bool
    consumed_by_evaluator: bool
    referenced_attributes: tuple[str, ...]
    rule_references: tuple[str, ...]
    relationship_references: tuple[str, ...]
    claim_reference_count: int
    eligibility_result: str
    rejection_or_unresolved_reason: str | None
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class KnowledgeResolutionResult:
    """Immutable output of `KnowledgeResolver.resolve`."""

    decision_task: str
    domain: str
    usage_purpose: str
    ffo_version: str
    catalog_knowledge_version: str
    snapshot_digest: str | None
    items: tuple[ResolvedKnowledgeItem, ...]
    trace: tuple[KnowledgeResolutionTraceEntry, ...]
    metadata_warnings: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    test_only_authorization: bool = False


@dataclass(frozen=True)
class CombinedDecisionInput:
    """Combined Stage-1 personal context + resolved knowledge boundary for D1.4+.

    Keeps personal evidence (`context_result`) and reusable fashion knowledge
    (`knowledge_result`) strictly separate without merging confidence scores
    or mutating either component.
    """

    context_result: ContextBuildResult
    knowledge_result: KnowledgeResolutionResult
    decision_task: str
    unresolved_policies: tuple[str, ...] = ()
    missing_information: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


def _extract_context(
    context_or_result: DecisionContext | ContextBuildResult,
) -> tuple[DecisionContext, ContextBuildResult | None]:
    if isinstance(context_or_result, ContextBuildResult):
        return context_or_result.context, context_or_result
    return context_or_result, None


def _inspect_non_authoritative_metadata(
    metadata: KnowledgeMetadataSnapshot,
    snapshot_digest: str | None,
) -> tuple[str, ...]:
    """Verify caller metadata is never treated as authorization; record warnings."""
    warnings: list[str] = []
    if metadata.receipt_verified:
        warnings.append("non_authoritative_metadata_flag_ignored:receipt_verified")
    if metadata.customer_guidance_eligible:
        warnings.append("non_authoritative_metadata_flag_ignored:customer_guidance_eligible")
    if not metadata.published_only_enforced:
        warnings.append("non_authoritative_metadata_flag_ignored:published_only_enforced")
    if (
        metadata.corpus_digest
        and snapshot_digest
        and metadata.corpus_digest != snapshot_digest
    ):
        warnings.append("metadata_corpus_digest_mismatch")
    return tuple(warnings)


def _bundle_is_usable(
    auth: TrustedKnowledgeAuthorization | None,
    *,
    snapshot_digest: str | None,
    requested_purpose: str,
) -> tuple[bool, str | None]:
    """Validate bundle-level trust, test_only, digest, and purpose without mutating."""
    if auth is None:
        return False, "missing_trusted_gate"
    bundle = auth.receipt_bundle
    if bundle is not None and bundle.test_only and not auth.allow_test_only:
        return False, "test_only_receipt_outside_isolated_scope"
    if not auth.gate_active:
        return False, "missing_trusted_gate"
    if auth._verification_token is not _TRUSTED_AUTH_TOKEN:
        return False, "unverified_direct_authorization"
    if bundle is None:
        return False, "missing_receipt_bundle"
    if bundle.bundle_status != "verified" or not bundle.is_trusted:
        return False, f"untrusted_receipt_bundle:{bundle.bundle_status}"
    if not bundle.approvals:
        return False, "empty_receipt_approvals"
    if not snapshot_digest:
        return False, "missing_snapshot_binding"
    if auth.expected_corpus_digest and auth.expected_corpus_digest != snapshot_digest:
        return False, "snapshot_digest_mismatch"
    if auth.purpose != requested_purpose:
        return False, "usage_purpose_mismatch"
    return True, None


def _descriptive_receipt_status(
    doc: dict[str, Any], *, auth: TrustedKnowledgeAuthorization,
    requested_purpose: str,
) -> tuple[bool, str]:
    """Require an exact explanation receipt for one descriptive FFO document."""
    bundle = auth.receipt_bundle
    assert bundle is not None
    matching = [item for item in bundle.diagnostics if item.doc_id == doc["doc_id"]]
    current = [item for item in matching if item.version == doc.get("version")]
    for item in current:
        if item.status in ("withdrawn", "expired", "rejected"):
            return False, f"receipt_{item.reason}"
    if matching and not current:
        return False, "receipt_version_mismatch"
    if doc["doc_id"] not in bundle.approvals:
        return False, "no_approval_receipt_for_document"
    if bundle.receipt_purposes.get(doc["doc_id"]) != requested_purpose:
        return False, "receipt_purpose_mismatch"
    return True, "verified"


def _descriptive_eligibility(
    doc: dict[str, Any], index: Mapping[str, Any], *, requested_purpose: str,
    auth: TrustedKnowledgeAuthorization | None, snapshot_digest: str | None,
    alias_doc_id: str | None = None,
) -> EligibilityOutcome:
    bundle_ok, bundle_reason = _bundle_is_usable(
        auth, snapshot_digest=snapshot_digest, requested_purpose=requested_purpose
    )
    if not bundle_ok:
        reason = bundle_reason or "missing_trusted_gate"
        return EligibilityOutcome(
            requested_purpose=requested_purpose, eligible=False,
            customer_eligible=False, rankable=False, explanation_eligible=False,
            internal_inspection_allowed=True, gate_active=False, receipt_verified=False,
            reason=reason, restrictions=("descriptive_document_requires_exact_receipt",),
        )
    assert auth is not None and auth.receipt_bundle is not None
    if requested_purpose != "explanation":
        return EligibilityOutcome(
            requested_purpose=requested_purpose, eligible=False,
            customer_eligible=False, rankable=False, explanation_eligible=False,
            internal_inspection_allowed=True, gate_active=False, receipt_verified=False,
            reason="unsupported_usage", restrictions=("descriptive_receipts_are_explanation_only",),
        )
    approved, reason = _descriptive_receipt_status(
        doc, auth=auth, requested_purpose=requested_purpose
    )
    if approved and alias_doc_id is not None:
        alias_doc = index["by_id"].get(alias_doc_id)
        if alias_doc is None or alias_doc.get("doc_type") != "alias":
            approved, reason = False, "alias_identity_not_found"
        else:
            approved, reason = _descriptive_receipt_status(
                alias_doc, auth=auth, requested_purpose=requested_purpose
            )
    test_only = auth.receipt_bundle.test_only
    customer_eligible = bool(approved and not test_only)
    return EligibilityOutcome(
        requested_purpose=requested_purpose, eligible=approved,
        customer_eligible=customer_eligible, rankable=False,
        explanation_eligible=customer_eligible, internal_inspection_allowed=True,
        gate_active=approved, receipt_verified=approved,
        reason="verified_descriptive_explanation" if approved else reason,
        restrictions=(("test_only_isolated_trust",) if approved and test_only else ())
        if approved else ("descriptive_document_requires_exact_receipt",),
    )


def _evaluate_doc_eligibility(
    doc: dict[str, Any],
    index: Mapping[str, Any],
    *,
    requested_purpose: str,
    auth: TrustedKnowledgeAuthorization | None,
    snapshot_digest: str | None,
    evaluation_time: datetime | None,
    alias_doc_id: str | None = None,
) -> EligibilityOutcome:
    """Enforce DEC-032 / K15.3 / KP3.1R lifecycle and purpose-specific eligibility."""
    status = doc.get("status")
    doc_id = doc.get("doc_id", "")
    doc_version = doc.get("version")
    by_id = index["by_id"]

    if requested_purpose == "internal_inspection":
        isolated_ok = bool(auth and auth.isolated_inspection)
        is_pub = corpus.is_published(doc)
        if is_pub or isolated_ok:
            return EligibilityOutcome(
                requested_purpose=requested_purpose,
                eligible=True,
                customer_eligible=False,
                rankable=False,
                explanation_eligible=False,
                internal_inspection_allowed=True,
                gate_active=bool(auth and auth.gate_active),
                receipt_verified=False,
                reason="isolated_inspection_allowed" if not is_pub else "published_internal_inspection",
                restrictions=("internal_inspection_only", "not_customer_eligible"),
            )
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="isolated_inspection_required_for_non_published",
            restrictions=("draft_or_reviewed_excluded",),
        )

    # Customer / decision purposes: ranking, explanation, decision_evaluation, conditional_guidance
    if status == "draft":
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=bool(auth and auth.isolated_inspection),
            gate_active=False,
            receipt_verified=False,
            reason="draft_not_eligible",
            restrictions=("draft_excluded_from_customer_eligibility",),
        )
    if status == "reviewed":
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=bool(auth and auth.isolated_inspection),
            gate_active=False,
            receipt_verified=False,
            reason="reviewed_not_published",
            restrictions=("reviewed_without_publication_excluded",),
        )
    if status == "deprecated":
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="deprecated_not_eligible",
            restrictions=("deprecated_excluded",),
        )

    if not corpus.is_customer_evidence(doc, index):
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="lifecycle_dependency_not_published",
            restrictions=("canonical_dependency_not_published",),
        )

    if auth is not None and auth.expected_doc_version is not None and auth.expected_doc_version != doc_version:
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="document_version_mismatch",
            restrictions=("document_version_mismatch",),
        )

    if doc.get("doc_type") in ("term", "alias", "relationship"):
        return _descriptive_eligibility(
            doc, index, requested_purpose=requested_purpose, auth=auth,
            snapshot_digest=snapshot_digest, alias_doc_id=alias_doc_id,
        )

    # Numeric terms/docs without qualitative rule gates:
    # They satisfy corpus.is_customer_evidence & has_numeric_confidence,
    # while production K8-K14 guidance gates remain dormant unless explicitly active.
    if doc.get("doc_type") != "rule" or corpus.has_numeric_confidence(doc):
        bundle_ok, bundle_reason = _bundle_is_usable(
            auth, snapshot_digest=snapshot_digest, requested_purpose=requested_purpose
        )
        # Numeric published term: corpus-level rankable is True, but gate_active
        # reflects whether an actual trusted gate was supplied.
        is_test_bundle = bool(
            auth is not None
            and auth.receipt_bundle is not None
            and auth.receipt_bundle.test_only
        )
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=True if corpus.has_numeric_confidence(doc) else bundle_ok,
            customer_eligible=bool(bundle_ok and not is_test_bundle),
            rankable=corpus.is_rankable(doc, by_id, None),
            explanation_eligible=bool(bundle_ok and not is_test_bundle),
            internal_inspection_allowed=True,
            gate_active=bundle_ok,
            receipt_verified=False,
            reason="published_numeric_corpus_record" if bundle_ok else (bundle_reason or "published_corpus_dormant_gate"),
            restrictions=(("test_only_isolated_trust",) if (bundle_ok and is_test_bundle) else ())
            if bundle_ok
            else ("dormant_production_guidance_gate",),
        )

    # Qualitative rule document: must pass K15.3 receipt + review + usage + release
    bundle_ok, bundle_reason = _bundle_is_usable(
        auth, snapshot_digest=snapshot_digest, requested_purpose=requested_purpose
    )
    if not bundle_ok:
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason=bundle_reason or "missing_trusted_gate",
            restrictions=("qualitative_rule_requires_verified_receipt_and_gate",),
        )

    assert auth is not None and auth.receipt_bundle is not None
    bundle = auth.receipt_bundle
    # Check diagnostics for withdrawn/expired/rejected on this doc_id
    matching_diags = [d for d in bundle.diagnostics if d.doc_id == doc_id]
    for diag in matching_diags:
        if diag.status in ("withdrawn", "expired", "rejected"):
            return EligibilityOutcome(
                requested_purpose=requested_purpose,
                eligible=False,
                customer_eligible=False,
                rankable=False,
                explanation_eligible=False,
                internal_inspection_allowed=False,
                gate_active=False,
                receipt_verified=False,
                reason=f"receipt_{diag.reason}",
                restrictions=(f"receipt_diagnostic:{diag.status}:{diag.reason}",),
            )
    if matching_diags and all(d.version != doc_version for d in matching_diags):
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="receipt_version_mismatch",
            restrictions=("receipt_version_mismatch",),
        )

    approval = bundle.approvals.get(doc_id)
    if approval is None:
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="no_approval_receipt_for_document",
            restrictions=("missing_document_approval_receipt",),
        )

    if bundle.receipt_purposes.get(doc_id) != requested_purpose:
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="receipt_purpose_mismatch",
            restrictions=("receipt_usage_purpose_mismatch",),
        )

    rankable = requested_purpose == "ranking" and corpus.is_rankable(doc, by_id, {doc_id: approval})
    if requested_purpose == "ranking" and not rankable:
        return EligibilityOutcome(
            requested_purpose=requested_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="qualitative_rule_not_rankable",
            restrictions=("review_usage_release_or_support_check_failed",),
        )

    return EligibilityOutcome(
        requested_purpose=requested_purpose,
        eligible=True,
        customer_eligible=(requested_purpose != "conditional_guidance" and not bundle.test_only),
        rankable=rankable,
        explanation_eligible=(requested_purpose == "explanation") and not bundle.test_only,
        internal_inspection_allowed=True,
        gate_active=True,
        receipt_verified=True,
        reason="verified_receipt_and_gate",
        restrictions=("test_only_isolated_trust",) if bundle.test_only else (),
        conditional_guidance_eligible=requested_purpose == "conditional_guidance",
    )


def _extract_claims(
    doc: dict[str, Any],
    index: Mapping[str, Any],
    *,
    role: str | None = None,
) -> tuple[ClaimReferenceRecord, ...]:
    """Extract bounded claim and evidence references without promoting limited claims."""
    doc_id = doc.get("doc_id", "")
    doc_version = int(doc.get("version", 1))
    stale_ids = set(corpus.stale_claim_review_ids(doc))
    records: list[ClaimReferenceRecord] = []

    for claim in doc.get("claims", ()) or ():
        cid = claim.get("claim_id", "")
        support = str(claim.get("support") or "unknown")
        review = claim.get("review")
        reviewed = bool(isinstance(review, dict) and review.get("reviewer"))
        review_ver = review.get("document_version") if isinstance(review, dict) else None
        review_stale = cid in stale_ids

        ev_records: list[EvidenceReferenceRecord] = []
        for ref in claim.get("evidence") or ():
            if ref.get("kind") == "local":
                target_id = str(ref.get("doc_id") or "")
                target = index["by_id"].get(target_id)
                ev_records.append(
                    EvidenceReferenceRecord(
                        kind="local",
                        reference=target_id,
                        locator=ref.get("locator"),
                        resolved=target is not None,
                        source_status=target.get("status") if target else None,
                        source_revision=target.get("version") if target else None,
                    )
                )
            else:
                ev_records.append(
                    EvidenceReferenceRecord(
                        kind=str(ref.get("kind") or "external"),
                        reference=str(ref.get("reference") or ""),
                        locator=ref.get("locator"),
                        resolved=bool(ref.get("locator")),
                        source_status=None,
                        source_revision=None,
                    )
                )

        restrictions: list[str] = []
        if support == "limited":
            restrictions.append("limited_support_requires_conditional_applicability")
        elif support != "supported":
            restrictions.append(f"support_status:{support}")
        if not reviewed:
            restrictions.append("unreviewed_claim")
        if review_stale:
            restrictions.append("stale_claim_review")
        if not ev_records:
            restrictions.append("no_evidence_attached")

        records.append(
            ClaimReferenceRecord(
                doc_id=doc_id,
                document_version=doc_version,
                claim_id=cid,
                claim_type=claim.get("claim_type"),
                role=role,
                statement=str(claim.get("statement") or ""),
                support=support,
                reviewed=reviewed,
                review_document_version=review_ver,
                review_stale=review_stale,
                applicability=_freeze_value(claim.get("applicability") or {}),
                evidence=tuple(ev_records),
                limitations=tuple(str(x) for x in (claim.get("limitations") or ())),
                usage_restrictions=tuple(restrictions),
            )
        )
    return tuple(records)


def _extract_relationships(
    index: Mapping[str, Any],
    canonical_id: str,
    *,
    requested_purpose: str,
    auth: TrustedKnowledgeAuthorization | None,
    snapshot_digest: str | None,
) -> tuple[RelationshipReferenceRecord, ...]:
    """Bounded direct relationship lookup (no unrestricted graph traversal)."""
    terms = index["by_canonical"]
    records: list[RelationshipReferenceRecord] = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if doc.get("doc_type") != "relationship":
            continue
        subj = doc.get("subject", "")
        obj = doc.get("object", "")
        if canonical_id not in (subj, obj):
            continue
        outgoing = subj == canonical_id
        other_id = obj if outgoing else subj
        other_term = terms.get(("term", other_id))
        subj_resolved = ("term", subj) in terms
        obj_resolved = ("term", obj) in terms
        relationship_eligible = False
        if (
            requested_purpose == "explanation"
            and auth is not None
            and auth.receipt_bundle is not None
            and not auth.receipt_bundle.test_only
            and _bundle_is_usable(auth, snapshot_digest=snapshot_digest,
                                  requested_purpose=requested_purpose)[0]
        ):
            endpoints = (terms.get(("term", subj)), terms.get(("term", obj)))
            relationship_eligible = (
                all(endpoint is not None for endpoint in endpoints)
                and _descriptive_receipt_status(
                    doc, auth=auth, requested_purpose=requested_purpose
                )[0]
                and all(
                    endpoint["doc_id"] in auth.receipt_bundle.approvals
                    and auth.receipt_bundle.receipt_purposes.get(endpoint["doc_id"]) == "explanation"
                    for endpoint in endpoints if endpoint is not None
                )
            )
        records.append(
            RelationshipReferenceRecord(
                doc_id=doc["doc_id"],
                revision=int(doc["version"]),
                status=doc["status"],
                rel_type=doc["rel_type"],
                role=doc.get("role"),
                direction="outgoing" if outgoing else "incoming",
                subject=subj,
                object=obj,
                related_id=other_id,
                related_entity_kind=other_term.get("entity_kind") if other_term else None,
                endpoints_resolved=subj_resolved and obj_resolved,
                customer_eligible=relationship_eligible,
            )
        )
    return tuple(records)


def _extract_rules_for_domain(
    index: Mapping[str, Any],
    domain: str,
    rule_id: str | None = None,
    subject: str | None = None,
) -> tuple[RuleReferenceRecord, ...]:
    """Retrieve bounded rule references without executing or interpreting text."""
    candidate_ids: list[str] = []
    if rule_id:
        candidate_ids.append(rule_id)
    elif subject:
        if domain == "garment" and subject in garment_access.SUBJECT_RULES:
            candidate_ids.append(garment_access.SUBJECT_RULES[subject])
        elif domain in ("outfit", "footwear", "accessory") and subject in outfit_access.SUBJECT_RULES:
            candidate_ids.append(outfit_access.SUBJECT_RULES[subject])
        elif domain == "aesthetic" and subject in aesthetic_access.SUBJECT_RULES:
            candidate_ids.append(aesthetic_access.SUBJECT_RULES[subject])
        elif domain == "occasion" and subject in occasion_practical_access.SUBJECT_RULES:
            candidate_ids.append(occasion_practical_access.SUBJECT_RULES[subject])
        elif domain == "trend" and subject in trend_access.SUBJECT_RULES:
            candidate_ids.append(trend_access.SUBJECT_RULES[subject])
    elif domain == "color":
        candidate_ids.append(color_access.PALETTE_RULE_ID)
    elif domain == "trend":
        candidate_ids.extend(sorted(set(trend_access.SUBJECT_RULES.values())))

    records: list[RuleReferenceRecord] = []
    for rid in candidate_ids:
        doc = index["by_id"].get(rid)
        if doc is None or doc.get("doc_type") != "rule":
            continue
        payload = doc.get("payload") or {}
        records.append(
            RuleReferenceRecord(
                doc_id=doc["doc_id"],
                revision=int(doc["version"]),
                status=doc["status"],
                subject=subject,
                when=payload.get("when") or {},
                effect=payload.get("effect"),
                customer_eligible=corpus.is_rankable(doc, index["by_id"], None),
            )
        )
    return tuple(records)


def _bounded_term_attributes(doc: dict[str, Any], domain: str) -> dict[str, Any]:
    """Return bounded domain payload attributes without copying the whole corpus."""
    payload = doc.get("payload") or {}
    attrs: dict[str, Any] = {}
    for key in (
        "name",
        "characteristic_description",
        "category",
        "subcategory",
        "family",
        "semantic_family",
        "temperature",
        "finish",
        "fit",
        "physical_fit",
        "silhouette",
        "cut",
        "length",
        "volume",
        "neckline",
        "collar",
        "sleeve",
        "pattern",
        "layering",
        "formality",
        "material",
        "upper_material",
        "metal",
        "scale",
        "use_case",
        "shape",
        "dimensions",
        "capacity",
        "adjustable",
        "color",
        "sole_type",
        "sole_construction",
        "closure",
        "toe_shape",
        "heel_type",
        "heel_height",
        "heel_construction",
        "shaft_height",
        "ankle_coverage",
        "comfort",
        "activity",
        "construction",
        "drape",
        "weight",
        "thickness",
        "stretch",
        "structure",
        "texture",
        "warmth",
        "durability",
        "breathability",
        "water_resistance",
        "care",
        "typical_use",
        "composition",
        "fiber",
        "season",
        "climate",
        "catalog_batch",
        "catalog_classification",
        "variant_of",
        "construction_notes",
        "relationships",
    ):
        if key in payload:
            attrs[key] = payload[key]
    if "profile" in payload and isinstance(payload["profile"], dict):
        prof = payload["profile"]
        for pkey in ("family", "construction_class", "construction", "variation_axes"):
            if pkey in prof:
                attrs[pkey] = prof[pkey]
    if domain == "color" and doc.get("canonical_id") in color_access.OPERATIONAL_COLOR_CODES:
        attrs["operational_database_code"] = doc.get("canonical_id")
    return attrs


# ---------------------------------------------------------------------------
# Pure-Domain KnowledgeResolver
# ---------------------------------------------------------------------------


class KnowledgeResolver:
    """Pure-domain shared knowledge resolver for Module 4 (D1.3)."""

    @staticmethod
    def resolve(
        context_or_result: DecisionContext | ContextBuildResult,
        *,
        decision_task: str,
        queries: Sequence[KnowledgeQuery],
        corpus_index: Mapping[str, Any],
        operational_source: KnowledgeSource | None = None,
        authorization: TrustedKnowledgeAuthorization | None = None,
        snapshot_digest: str | None = None,
        evaluation_time: datetime | None = None,
    ) -> KnowledgeResolutionResult:
        """Resolve requested fashion knowledge for a resolved DecisionContext."""
        context, _ = _extract_context(context_or_result)
        metadata_warnings = _inspect_non_authoritative_metadata(
            context.knowledge, snapshot_digest
        )

        # If metadata digest conflicts with actual snapshot_digest, ensure
        # any receipt-backed authorization fails closed.
        effective_auth = authorization
        if "metadata_corpus_digest_mismatch" in metadata_warnings and authorization is not None:
            effective_auth = TrustedKnowledgeAuthorization(
                domain=authorization.domain,
                purpose=authorization.purpose,
                gate_active=False,
                receipt_bundle=authorization.receipt_bundle,
                allow_test_only=authorization.allow_test_only,
                isolated_inspection=authorization.isolated_inspection,
                expected_corpus_digest=authorization.expected_corpus_digest,
                expected_doc_version=authorization.expected_doc_version,
            )

        items: list[ResolvedKnowledgeItem] = []
        traces: list[KnowledgeResolutionTraceEntry] = []
        all_limitations: list[str] = []

        for query in queries:
            item, trace = _resolve_single_query(
                query=query,
                corpus_index=corpus_index,
                operational_source=operational_source,
                authorization=effective_auth,
                snapshot_digest=snapshot_digest,
                evaluation_time=evaluation_time,
            )
            items.append(item)
            traces.append(trace)
            for lim in item.representation_limitations + item.source_limitations:
                if lim not in all_limitations:
                    all_limitations.append(lim)

        primary_domain = queries[0].domain if queries else "general"
        primary_purpose = queries[0].usage_purpose if queries else "decision_evaluation"

        is_test_only_auth = bool(
            authorization is not None
            and authorization.receipt_bundle is not None
            and authorization.receipt_bundle.test_only
            and authorization.allow_test_only
        )
        return KnowledgeResolutionResult(
            decision_task=decision_task,
            domain=primary_domain,
            usage_purpose=primary_purpose,
            ffo_version=FFO_VERSION,
            catalog_knowledge_version=catalog.KNOWLEDGE_VERSION,
            snapshot_digest=snapshot_digest,
            items=tuple(items),
            trace=tuple(traces),
            metadata_warnings=metadata_warnings,
            limitations=tuple(all_limitations),
            test_only_authorization=is_test_only_auth,
        )

    @staticmethod
    def build_combined_input(
        context_result: ContextBuildResult,
        knowledge_result: KnowledgeResolutionResult,
    ) -> CombinedDecisionInput:
        """Compose `ContextBuildResult` and `KnowledgeResolutionResult` for D1.4+."""
        missing: list[str] = []
        for attr_id, ftrace in context_result.trace.fields.items():
            if ftrace.is_unknown:
                missing.append(attr_id)
        for item in knowledge_result.items:
            if item.resolution_status != "resolved":
                missing.append(f"knowledge:{item.domain}:{item.requested_concept}")

        combined_lims = tuple(
            dict.fromkeys(
                context_result.trace.limitations + knowledge_result.limitations
            )
        )
        return CombinedDecisionInput(
            context_result=context_result,
            knowledge_result=knowledge_result,
            decision_task=knowledge_result.decision_task,
            unresolved_policies=context_result.trace.unresolved_policies,
            missing_information=tuple(missing),
            limitations=combined_lims,
        )


def _resolve_single_query(
    *,
    query: KnowledgeQuery,
    corpus_index: Mapping[str, Any],
    operational_source: KnowledgeSource | None,
    authorization: TrustedKnowledgeAuthorization | None,
    snapshot_digest: str | None,
    evaluation_time: datetime | None,
) -> tuple[ResolvedKnowledgeItem, KnowledgeResolutionTraceEntry]:
    domain = query.domain
    raw_req = query.concept or query.catalog_code or query.rule_id or query.subject or domain
    rep_limitations: list[str] = []
    source_limitations: list[str] = []

    # Domain-level representation & dormancy notes
    if domain == "accessory":
        rep_limitations.append("m4_8_accessory_construction_unrepresentable_in_schema")
    elif domain == "footwear":
        rep_limitations.append("m4_3_footwear_payload_unused_by_k11_subtypes")
    elif domain == "aesthetic":
        rep_limitations.append("k12_aesthetic_visual_characteristics_draft_only")
    elif domain == "trend":
        rep_limitations.append("k14_demand_signal_unavailable_and_draft_only")

    # 1. Operational catalog code lookup (hairstyle, grooming, occasion, color, fit)
    if query.catalog_code is not None:
        return _resolve_operational_code(
            query=query,
            corpus_index=corpus_index,
            operational_source=operational_source,
            snapshot_digest=snapshot_digest,
            rep_limitations=tuple(rep_limitations),
        )

    # 2. Explicit rule_id or subject-level rule lookup (e.g., K14 trends, K10/K11/K12/K13 rules)
    if query.rule_id is not None or (query.subject is not None and query.concept is None):
        return _resolve_rule_query(
            query=query,
            corpus_index=corpus_index,
            authorization=authorization,
            snapshot_digest=snapshot_digest,
            evaluation_time=evaluation_time,
            rep_limitations=tuple(rep_limitations),
        )

    # 3. Canonical concept / alias resolution in FFO corpus
    allowed_kinds = (
        (query.entity_kind,) if query.entity_kind else _DOMAIN_ENTITY_KINDS.get(domain, ())
    )
    concept_val = query.concept or ""

    # Check scoped resolution first
    scoped_res = (
        corpus.resolve_concept(corpus_index, concept_val, entity_kind=allowed_kinds[0])
        if len(allowed_kinds) == 1
        else _resolve_across_kinds(corpus_index, concept_val, allowed_kinds)
    )

    if scoped_res.kind == "unknown" and concept_val:
        # Check if it exists in another domain -> cross_domain_mismatch
        unscoped = corpus.resolve_concept(corpus_index, concept_val)
        if unscoped.kind not in ("unknown",):
            other_id = unscoped.canonical_ids[0] if unscoped.canonical_ids else None
            other_term = (
                corpus_index["by_canonical"].get(("term", other_id))
                if other_id
                else None
            )
            other_kind = other_term.get("entity_kind") if other_term else None
            ident = IdentityResolutionRecord(
                raw_query=concept_val,
                resolution_kind="cross_domain_mismatch",
                canonical_id=None,
                candidate_ids=unscoped.canonical_ids,
                entity_kind=other_kind,
            )
            elig = EligibilityOutcome(
                requested_purpose=query.usage_purpose,
                eligible=False,
                customer_eligible=False,
                rankable=False,
                explanation_eligible=False,
                internal_inspection_allowed=False,
                gate_active=False,
                receipt_verified=False,
                reason="cross_domain_identity_mismatch",
                restrictions=("cross_domain_identity_mismatch",),
            )
            item = ResolvedKnowledgeItem(
                requested_concept=raw_req,
                identity=ident,
                resolution_status="cross_domain_mismatch",
                domain=domain,
                knowledge_source="ffo_corpus",
                doc_id=None,
                doc_type=None,
                doc_version=None,
                attributes={},
                rules=(),
                relationships=(),
                claims=(),
                evidence_available=False,
                lifecycle_status=None,
                usage_purpose=query.usage_purpose,
                eligibility=elig,
                source_limitations=("cross_domain_identity_mismatch",),
                snapshot_digest=snapshot_digest,
                representation_limitations=tuple(rep_limitations),
            )
            trace = KnowledgeResolutionTraceEntry(
                requested_knowledge=raw_req,
                domain=domain,
                resolved_identity=None,
                source="ffo_corpus",
                applicable_version=FFO_VERSION,
                retrieval_result="unresolved",
                resolved=False,
                available=False,
                eligible=False,
                consumed_by_evaluator=False,
                referenced_attributes=(),
                rule_references=(),
                relationship_references=(),
                claim_reference_count=0,
                eligibility_result=elig.reason,
                rejection_or_unresolved_reason="cross_domain_identity_mismatch",
                limitations=tuple(rep_limitations) + ("cross_domain_identity_mismatch",),
            )
            return item, trace

    if scoped_res.kind in ("unknown", "ambiguous"):
        status_str = "ambiguous" if scoped_res.kind == "ambiguous" else "unresolved"
        ident = IdentityResolutionRecord(
            raw_query=concept_val,
            resolution_kind=scoped_res.kind,
            canonical_id=None,
            candidate_ids=scoped_res.canonical_ids,
            entity_kind=allowed_kinds[0] if len(allowed_kinds) == 1 else None,
        )
        elig = EligibilityOutcome(
            requested_purpose=query.usage_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason=f"concept_{status_str}",
            restrictions=(f"concept_{status_str}",),
        )
        item = ResolvedKnowledgeItem(
            requested_concept=raw_req,
            identity=ident,
            resolution_status=status_str,
            domain=domain,
            knowledge_source="ffo_corpus",
            doc_id=None,
            doc_type=None,
            doc_version=None,
            attributes={},
            rules=(),
            relationships=(),
            claims=(),
            evidence_available=False,
            lifecycle_status=None,
            usage_purpose=query.usage_purpose,
            eligibility=elig,
            source_limitations=(f"concept_{status_str}",),
            snapshot_digest=snapshot_digest,
            representation_limitations=tuple(rep_limitations),
        )
        trace = KnowledgeResolutionTraceEntry(
            requested_knowledge=raw_req,
            domain=domain,
            resolved_identity=None,
            source="ffo_corpus",
            applicable_version=FFO_VERSION,
            retrieval_result="unresolved",
            resolved=False,
            available=False,
            eligible=False,
            consumed_by_evaluator=False,
            referenced_attributes=(),
            rule_references=(),
            relationship_references=(),
            claim_reference_count=0,
            eligibility_result=elig.reason,
            rejection_or_unresolved_reason=f"concept_{status_str}",
            limitations=tuple(rep_limitations) + (f"concept_{status_str}",),
        )
        return item, trace

    # Resolved to a canonical term
    canonical_id = scoped_res.canonical_ids[0]
    term_doc = corpus_index["by_canonical"][("term", canonical_id)]
    doc_status = term_doc.get("status")
    alias_matches = corpus.alias_documents_for_concept(
        corpus_index, concept_val, canonical_id, entity_kind=term_doc["entity_kind"]
    )
    alias_doc_id = (
        alias_matches[0]["doc_id"] if len(alias_matches) == 1
        else "__ambiguous_alias__" if len(alias_matches) > 1
        else "__missing_alias_document__" if scoped_res.kind not in ("exact", "equivalent")
        else None
    )
    alias_used = concept_val if alias_doc_id is not None else None
    if doc_status == "deprecated":
        res_status = "deprecated"
        res_kind = "deprecated"
    else:
        res_status = "resolved"
        res_kind = scoped_res.kind

    ident = IdentityResolutionRecord(
        raw_query=concept_val,
        resolution_kind=res_kind,
        canonical_id=canonical_id,
        candidate_ids=scoped_res.canonical_ids,
        entity_kind=term_doc.get("entity_kind"),
        alias_used=alias_used,
        mapping_kind=scoped_res.kind if alias_used else None,
    )
    elig = _evaluate_doc_eligibility(
        term_doc,
        corpus_index,
        requested_purpose=query.usage_purpose,
        auth=authorization,
        snapshot_digest=snapshot_digest,
        evaluation_time=evaluation_time,
        alias_doc_id=alias_doc_id,
    )
    attrs = _bounded_term_attributes(term_doc, domain)
    rels = _extract_relationships(
        corpus_index, canonical_id, requested_purpose=query.usage_purpose,
        auth=authorization, snapshot_digest=snapshot_digest,
    ) if query.include_relationships else ()
    rules = _extract_rules_for_domain(corpus_index, domain, subject=query.subject)
    claims = _extract_claims(term_doc, corpus_index) if query.include_claims else ()

    if domain == "color":
        rep_limitations.append("palette_structured_member_lists_not_in_corpus")

    item = ResolvedKnowledgeItem(
        requested_concept=raw_req,
        identity=ident,
        resolution_status=res_status,
        domain=domain,
        knowledge_source="ffo_corpus",
        doc_id=term_doc["doc_id"],
        doc_type=term_doc["doc_type"],
        doc_version=int(term_doc["version"]),
        attributes=attrs,
        rules=rules,
        relationships=rels,
        claims=claims,
        evidence_available=any(bool(c.evidence) for c in claims),
        lifecycle_status=doc_status,
        usage_purpose=query.usage_purpose,
        eligibility=elig,
        source_limitations=tuple(source_limitations),
        snapshot_digest=snapshot_digest,
        representation_limitations=tuple(rep_limitations),
    )
    trace = KnowledgeResolutionTraceEntry(
        requested_knowledge=raw_req,
        domain=domain,
        resolved_identity=canonical_id,
        source="ffo_corpus",
        applicable_version=f"ffo:{FFO_VERSION}/doc:v{term_doc['version']}",
        retrieval_result="retrieved" if res_status == "resolved" else res_status,
        resolved=res_status == "resolved",
        available=True,
        eligible=elig.eligible,
        consumed_by_evaluator=False,
        referenced_attributes=tuple(sorted(attrs.keys())),
        rule_references=tuple(r.doc_id for r in rules),
        relationship_references=tuple(r.doc_id for r in rels),
        claim_reference_count=len(claims),
        eligibility_result=elig.reason,
        rejection_or_unresolved_reason=None if elig.eligible else elig.reason,
        limitations=tuple(rep_limitations),
    )
    return item, trace


def _resolve_across_kinds(
    corpus_index: Mapping[str, Any],
    concept_val: str,
    allowed_kinds: tuple[str, ...],
) -> corpus.ConceptResolution:
    if not allowed_kinds:
        return corpus.ConceptResolution(concept_val, "unknown")
    matches: dict[str, str] = {}
    for kind in allowed_kinds:
        res = corpus.resolve_concept(corpus_index, concept_val, entity_kind=kind)
        if res.kind == "ambiguous":
            return res
        if res.canonical_ids:
            matches[res.canonical_ids[0]] = res.kind
    if not matches:
        return corpus.ConceptResolution(concept_val, "unknown")
    if len(matches) > 1:
        return corpus.ConceptResolution(concept_val, "ambiguous", tuple(sorted(matches)))
    cid = next(iter(matches))
    return corpus.ConceptResolution(concept_val, matches[cid], (cid,))


def _resolve_operational_code(
    *,
    query: KnowledgeQuery,
    corpus_index: Mapping[str, Any],
    operational_source: KnowledgeSource | None,
    snapshot_digest: str | None,
    rep_limitations: tuple[str, ...],
) -> tuple[ResolvedKnowledgeItem, KnowledgeResolutionTraceEntry]:
    code = query.catalog_code or ""
    domain = query.domain
    op_found = False
    op_attrs: dict[str, Any] = {}
    related_ffo_id: str | None = None
    mapping_note: str | None = None

    if domain == "hair" and operational_source is not None:
        look = operational_source.lookup_hairstyle_look(code)
        if look is not None:
            op_found = True
            op_attrs = {"id": look.id, "name": look.name, "maintenance": look.maintenance}
            if code in _OPERATIONAL_HAIRSTYLE_RELATED:
                related_ffo_id, mapping_note = _OPERATIONAL_HAIRSTYLE_RELATED[code]
    elif domain == "grooming" and operational_source is not None and hasattr(operational_source, "lookup_grooming_look"):
        look = operational_source.lookup_grooming_look(code)  # type: ignore[attr-defined]
        if look is not None:
            op_found = True
            op_attrs = {"id": look.id, "name": look.name, "maintenance": look.maintenance}
            if code in _OPERATIONAL_GROOMING_RELATED:
                related_ffo_id, mapping_note = _OPERATIONAL_GROOMING_RELATED[code]
    elif domain == "occasion":
        entry = next((e for e in catalog.KNOWLEDGE_OCCASIONS if e["code"] == code), None)
        if entry is not None:
            op_found = True
            op_attrs = {"code": entry["code"], "label": entry["label"]}
            occ_res = occasion_practical_access.resolve_operational_occasion(
                corpus_index, "KNOWLEDGE_OCCASIONS", code
            )
            if occ_res.get("canonical_id"):
                related_ffo_id = occ_res["canonical_id"]
    elif domain == "color" and code in color_access.OPERATIONAL_COLOR_CODES:
        op_found = True
        op_attrs = {"database_code": code}
        if ("term", code) in corpus_index["by_canonical"]:
            related_ffo_id = code
    elif domain == "garment":
        fit_res = garment_access.resolve_operational_fit(corpus_index, code, source="profile")
        if fit_res.get("identity") is not None:
            op_found = True
            op_attrs = {"operational_fit": code}
            related_ffo_id = fit_res["canonical_ids"][0]

    if not op_found:
        ident = IdentityResolutionRecord(
            raw_query=code,
            resolution_kind="unknown",
            operational_code=code,
        )
        elig = EligibilityOutcome(
            requested_purpose=query.usage_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="unknown_operational_catalog_code",
            restrictions=("unknown_operational_catalog_code",),
        )
        item = ResolvedKnowledgeItem(
            requested_concept=code,
            identity=ident,
            resolution_status="unresolved",
            domain=domain,
            knowledge_source="operational_catalog",
            doc_id=None,
            doc_type=None,
            doc_version=None,
            attributes={},
            rules=(),
            relationships=(),
            claims=(),
            evidence_available=False,
            lifecycle_status=None,
            usage_purpose=query.usage_purpose,
            eligibility=elig,
            source_limitations=("unknown_operational_catalog_code",),
            snapshot_digest=snapshot_digest,
            representation_limitations=rep_limitations,
        )
        trace = KnowledgeResolutionTraceEntry(
            requested_knowledge=code,
            domain=domain,
            resolved_identity=None,
            source="operational_catalog",
            applicable_version=f"catalog:{catalog.KNOWLEDGE_VERSION}",
            retrieval_result="unresolved",
            resolved=False,
            available=False,
            eligible=False,
            consumed_by_evaluator=False,
            referenced_attributes=(),
            rule_references=(),
            relationship_references=(),
            claim_reference_count=0,
            eligibility_result=elig.reason,
            rejection_or_unresolved_reason="unknown_operational_catalog_code",
            limitations=rep_limitations,
        )
        return item, trace

    src_lims = ["operational_catalog_distinct_from_ffo"]
    if mapping_note:
        src_lims.append(mapping_note)
    if related_ffo_id is None:
        src_lims.append("unmapped_operational_catalog_item")

    ident = IdentityResolutionRecord(
        raw_query=code,
        resolution_kind="operational_mapping" if related_ffo_id else "operational_catalog",
        canonical_id=related_ffo_id,
        candidate_ids=(related_ffo_id,) if related_ffo_id else (),
        operational_code=code,
        mapping_kind="related" if mapping_note else ("exact" if related_ffo_id else None),
    )
    elig = EligibilityOutcome(
        requested_purpose=query.usage_purpose,
        eligible=True,
        customer_eligible=True,
        rankable=True,
        explanation_eligible=False,
        internal_inspection_allowed=True,
        gate_active=False,
        receipt_verified=False,
        reason="operational_catalog_compatible",
        restrictions=("operational_catalog_does_not_grant_ffo_evidence_eligibility",),
    )
    src_name = "ffo_corpus+operational_catalog" if related_ffo_id else "operational_catalog"
    item = ResolvedKnowledgeItem(
        requested_concept=code,
        identity=ident,
        resolution_status="resolved",
        domain=domain,
        knowledge_source=src_name,
        doc_id=None,
        doc_type="operational_catalog",
        doc_version=None,
        attributes=op_attrs,
        rules=(),
        relationships=(),
        claims=(),
        evidence_available=False,
        lifecycle_status="operational_catalog",
        usage_purpose=query.usage_purpose,
        eligibility=elig,
        source_limitations=tuple(src_lims),
        snapshot_digest=snapshot_digest,
        representation_limitations=rep_limitations,
    )
    trace = KnowledgeResolutionTraceEntry(
        requested_knowledge=code,
        domain=domain,
        resolved_identity=related_ffo_id or code,
        source=src_name,
        applicable_version=f"catalog:{catalog.KNOWLEDGE_VERSION}",
        retrieval_result="retrieved",
        resolved=True,
        available=True,
        eligible=True,
        consumed_by_evaluator=False,
        referenced_attributes=tuple(sorted(op_attrs.keys())),
        rule_references=(),
        relationship_references=(),
        claim_reference_count=0,
        eligibility_result=elig.reason,
        rejection_or_unresolved_reason=None,
        limitations=tuple(src_lims) + rep_limitations,
    )
    return item, trace


def _resolve_rule_query(
    *,
    query: KnowledgeQuery,
    corpus_index: Mapping[str, Any],
    authorization: TrustedKnowledgeAuthorization | None,
    snapshot_digest: str | None,
    evaluation_time: datetime | None,
    rep_limitations: tuple[str, ...],
) -> tuple[ResolvedKnowledgeItem, KnowledgeResolutionTraceEntry]:
    rules = _extract_rules_for_domain(
        corpus_index, query.domain, rule_id=query.rule_id, subject=query.subject
    )
    raw_req = query.rule_id or query.subject or query.domain
    if not rules:
        ident = IdentityResolutionRecord(raw_query=raw_req, resolution_kind="unknown")
        elig = EligibilityOutcome(
            requested_purpose=query.usage_purpose,
            eligible=False,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=False,
            gate_active=False,
            receipt_verified=False,
            reason="rule_not_found",
            restrictions=("rule_not_found",),
        )
        item = ResolvedKnowledgeItem(
            requested_concept=raw_req,
            identity=ident,
            resolution_status="unresolved",
            domain=query.domain,
            knowledge_source="ffo_corpus",
            doc_id=None,
            doc_type=None,
            doc_version=None,
            attributes={},
            rules=(),
            relationships=(),
            claims=(),
            evidence_available=False,
            lifecycle_status=None,
            usage_purpose=query.usage_purpose,
            eligibility=elig,
            source_limitations=("rule_not_found",),
            snapshot_digest=snapshot_digest,
            representation_limitations=rep_limitations,
        )
        trace = KnowledgeResolutionTraceEntry(
            requested_knowledge=raw_req,
            domain=query.domain,
            resolved_identity=None,
            source="ffo_corpus",
            applicable_version=FFO_VERSION,
            retrieval_result="unresolved",
            resolved=False,
            available=False,
            eligible=False,
            consumed_by_evaluator=False,
            referenced_attributes=(),
            rule_references=(),
            relationship_references=(),
            claim_reference_count=0,
            eligibility_result=elig.reason,
            rejection_or_unresolved_reason="rule_not_found",
            limitations=rep_limitations,
        )
        return item, trace

    primary_rule = rules[0]
    rule_doc = corpus_index["by_id"][primary_rule.doc_id]
    elig = _evaluate_doc_eligibility(
        rule_doc,
        corpus_index,
        requested_purpose=query.usage_purpose,
        auth=authorization,
        snapshot_digest=snapshot_digest,
        evaluation_time=evaluation_time,
    )
    claims = _extract_claims(rule_doc, corpus_index) if query.include_claims else ()
    rule_payload = rule_doc.get("payload") or {}
    attrs = {"when": primary_rule.when, "effect": primary_rule.effect}
    if "formulas" in rule_payload:
        attrs["formulas"] = rule_payload["formulas"]
    if "profiles" in rule_payload:
        attrs["profiles"] = rule_payload["profiles"]
    ident = IdentityResolutionRecord(
        raw_query=raw_req,
        resolution_kind="exact",
        canonical_id=primary_rule.doc_id,
        candidate_ids=(primary_rule.doc_id,),
        entity_kind=rule_doc.get("entity_kind"),
    )
    item = ResolvedKnowledgeItem(
        requested_concept=raw_req,
        identity=ident,
        resolution_status="resolved",
        domain=query.domain,
        knowledge_source="ffo_corpus",
        doc_id=primary_rule.doc_id,
        doc_type="rule",
        doc_version=primary_rule.revision,
        attributes=attrs,
        rules=rules,
        relationships=(),
        claims=claims,
        evidence_available=any(bool(c.evidence) for c in claims),
        lifecycle_status=primary_rule.status,
        usage_purpose=query.usage_purpose,
        eligibility=elig,
        source_limitations=(),
        snapshot_digest=snapshot_digest,
        representation_limitations=rep_limitations,
    )
    trace = KnowledgeResolutionTraceEntry(
        requested_knowledge=raw_req,
        domain=query.domain,
        resolved_identity=primary_rule.doc_id,
        source="ffo_corpus",
        applicable_version=f"ffo:{FFO_VERSION}/doc:v{primary_rule.revision}",
        retrieval_result="retrieved",
        resolved=True,
        available=True,
        eligible=elig.eligible,
        consumed_by_evaluator=False,
        referenced_attributes=tuple(sorted(attrs.keys())),
        rule_references=tuple(r.doc_id for r in rules),
        relationship_references=(),
        claim_reference_count=len(claims),
        eligibility_result=elig.reason,
        rejection_or_unresolved_reason=None if elig.eligible else elig.reason,
        limitations=rep_limitations,
    )
    return item, trace
