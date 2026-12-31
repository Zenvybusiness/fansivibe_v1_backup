"""K6.3C1 / K15.3 — Trusted qualitative approval receipt verification.

This module implements the versioned receipt contract, content-bound digest
verification, bundle loading, and fail-closed trust-chain verification
boundary proposed under K6.3C1.

Important governance and production-safety boundaries:
- No production trust anchor or signing material is configured here.
- Default runtime loading fails closed with empty approvals.
- Isolated tests must supply an explicit `TrustAnchor(test_only=True, ...)`.
- Fixture approval maps (`QualitativeRuleApproval`) cannot bypass receipt
  verification when using this loader.
- Existing K6.3B (`corpus.qualitative_rule_reviewed`, `corpus.is_rankable`)
  and DEC-032/DEC-033/DEC-034 remain authoritative.
"""

from __future__ import annotations

import hmac
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal

from app.data.ffo import corpus

SUPPORTED_BUNDLE_FORMAT_VERSIONS = (1,)
SUPPORTED_RECEIPT_SCHEMA_VERSIONS = (1, 2, 3)
VALID_RECEIPT_STATES = ("active", "withdrawn")
VALID_PURPOSES = ("ranking", "explanation", "conditional_guidance")

Purpose = Literal["ranking", "explanation", "conditional_guidance"]
ReceiptState = Literal["active", "withdrawn"]


@dataclass(frozen=True)
class ClaimReviewBinding:
    """Binds one essential claim to a qualified K4 review and event."""

    claim_id: str
    k4_reviewer: str
    reviewed_at: str
    qualification_ref: str
    approval_event: str


@dataclass(frozen=True)
class DocumentReviewBinding:
    """Authorized non-professional content review for descriptive documents."""

    reviewer: str
    reviewed_at: str
    approval_event: str


@dataclass(frozen=True)
class ReviewDecision:
    """Qualified review decision over the full rule content."""

    decision: Literal["approved"]
    digest: str
    claims: tuple[ClaimReviewBinding, ...]
    document: DocumentReviewBinding | None = None


@dataclass(frozen=True)
class SourceBinding:
    """Source reference verified by the usage decision."""

    kind: Literal["local", "external"]
    reference: str
    locator: str | None = None


@dataclass(frozen=True)
class UsageDecision:
    """Content-bound usage assessment for a specific purpose and scope."""

    decision: Literal["approved"]
    digest: str
    actor: str
    decided_at: str
    scope: str
    usage_purpose: Purpose
    sources: tuple[SourceBinding, ...]
    approval_event: str


@dataclass(frozen=True)
class ReleaseDecision:
    """Separate release authorization decision over the published artifact."""

    decision: Literal["authorized"]
    digest: str
    actor: str
    decided_at: str
    approval_event: str


@dataclass(frozen=True)
class WithdrawalRecord:
    """Controlled tombstone superseding an active receipt."""

    actor: str
    withdrawn_at: str
    reason: str
    approval_event: str


@dataclass(frozen=True)
class ApprovalReceipt:
    """Versioned K6.3C1 qualitative approval receipt."""

    receipt_id: str
    schema_version: int
    doc_id: str
    version: int
    purpose: Purpose
    state: ReceiptState
    corpus_digest: str | None = None
    review: ReviewDecision | None = None
    usage: UsageDecision | None = None
    release: ReleaseDecision | None = None
    withdrawal: WithdrawalRecord | None = None
    expires_at: str | None = None


@dataclass(frozen=True)
class DocumentApproval:
    """Content-bound document approval used for descriptive explanation only."""

    review_digest: str
    usage_digest: str
    release_digest: str


@dataclass(frozen=True)
class TrustAnchor:
    """Explicit trust configuration for receipt bundle verification.

    Production deployments have no configured trust anchor (`None`) until
    external repository controls, qualified review registers, and CI/artifact
    provenance are verified. Tests supply explicit `test_only=True` anchors.
    """

    authority_id: str
    trusted_reviewers: frozenset[str]
    trusted_usage_approvers: frozenset[str]
    trusted_release_authorizers: frozenset[str]
    trusted_withdrawers: frozenset[str] = frozenset()
    hmac_secret: bytes | None = None
    require_hmac: bool = True
    allowed_events: frozenset[str] | None = None
    test_only: bool = True


@dataclass(frozen=True)
class ReceiptDiagnostic:
    """Internal diagnostic record for one receipt evaluation."""

    receipt_id: str | None
    doc_id: str | None
    version: int | None
    status: str
    reason: str


@dataclass(frozen=True)
class ReceiptBundleResult:
    """Result of loading and verifying a trusted receipt bundle."""

    bundle_status: str
    bundle_digest: str | None
    approvals: dict[str, corpus.QualitativeRuleApproval | DocumentApproval]
    diagnostics: tuple[ReceiptDiagnostic, ...]
    receipt_purposes: dict[str, Purpose] = field(default_factory=dict)
    is_trusted: bool = False
    test_only: bool = False


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_sha256_hex(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(ch in "0123456789abcdef" for ch in value)
    )


def _parse_iso_timestamp(value: Any) -> datetime | None:
    if not _is_non_empty_str(value):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def canonical_bundle_payload(raw_bundle: dict[str, Any]) -> bytes:
    """Canonical JSON bytes over bundle content excluding the attestation."""
    payload = {
        "format_version": raw_bundle.get("format_version"),
        "bundle_id": raw_bundle.get("bundle_id"),
        "receipts": raw_bundle.get("receipts"),
    }
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def sign_bundle_for_tests(
    raw_bundle: dict[str, Any],
    *,
    authority_id: str,
    hmac_secret: bytes,
) -> dict[str, Any]:
    """Create a deterministic HMAC-SHA256 attestation for isolated tests only."""
    sig = hmac.new(hmac_secret, canonical_bundle_payload(raw_bundle), sha256).hexdigest()
    signed = dict(raw_bundle)
    signed["attestation"] = {
        "algorithm": "hmac-sha256",
        "authority_id": authority_id,
        "signature": sig,
    }
    return signed


def receipt_snapshot_digest(receipts: list[dict[str, Any]] | tuple[dict[str, Any], ...]) -> str:
    """Canonical digest over validated receipts and tombstones for index compatibility."""
    canonical = json.dumps(
        list(receipts), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return sha256(canonical.encode("utf-8")).hexdigest()


def descriptive_document_dependencies(doc: dict, index: dict) -> tuple[dict, ...] | None:
    """Return published canonical term dependencies for supported descriptive docs."""
    if doc.get("doc_type") == "term":
        return ()
    if doc.get("doc_type") == "alias":
        target = index["by_canonical"].get(("term", doc.get("canonical_id")))
        if (
            target is None
            or not corpus.is_published(target)
            or doc.get("entity_kind") not in (None, target.get("entity_kind"))
        ):
            return None
        return (target,)
    if doc.get("doc_type") == "relationship":
        targets = tuple(
            index["by_canonical"].get(("term", doc.get(endpoint)))
            for endpoint in ("subject", "object")
        )
        if any(target is None or not corpus.is_published(target) for target in targets):
            return None
        if targets[0]["doc_id"] == targets[1]["doc_id"]:
            return None
        return tuple(sorted(targets, key=lambda item: item["doc_id"]))
    return None


def descriptive_document_digest(doc: dict, index: dict, *, release: bool = False) -> str:
    """Bind a descriptive receipt to one document and its canonical dependencies."""
    dependencies = descriptive_document_dependencies(doc, index)
    if dependencies is None:
        raise ValueError("unsupported_descriptive_document_dependencies")
    document = dict(doc)
    if not release:
        document.pop("status", None)
        document.pop("published_at", None)
    snapshot = {
        "purpose": "ffo-descriptive-release/1" if release else "ffo-descriptive-review/1",
        "document": document,
        "dependencies": [dict(item) for item in dependencies],
    }
    canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def descriptive_document_sources(doc: dict, dependencies: tuple[dict, ...]) -> set[tuple[str, str, str | None]] | None:
    """Expected exact provenance and canonical dependency source bindings."""
    provenance_source = (doc.get("provenance") or {}).get("source")
    if not _is_non_empty_str(provenance_source):
        return None
    return {
        ("external", provenance_source, None),
        *(("local", dependency["doc_id"], None) for dependency in dependencies),
    }


def _parse_receipt(raw: Any) -> tuple[ApprovalReceipt | None, str | None]:
    """Strictly parse and validate one raw receipt dict. Returns (receipt, error_code)."""
    if not isinstance(raw, dict):
        return None, "malformed_receipt"

    receipt_id = raw.get("receipt_id")
    if not _is_non_empty_str(receipt_id):
        return None, "malformed_receipt"

    schema_version = raw.get("schema_version")
    if isinstance(schema_version, bool) or not isinstance(schema_version, int):
        return None, "malformed_receipt"
    if schema_version not in SUPPORTED_RECEIPT_SCHEMA_VERSIONS:
        return None, "unsupported_receipt_version"

    doc_id = raw.get("doc_id")
    version = raw.get("version")
    if (
        not _is_non_empty_str(doc_id)
        or isinstance(version, bool)
        or not isinstance(version, int)
        or version < 1
    ):
        return None, "malformed_receipt"

    purpose = raw.get("purpose")
    if purpose not in VALID_PURPOSES:
        return None, "malformed_receipt"
    if schema_version == 1 and purpose == "conditional_guidance":
        return None, "unsupported_receipt_purpose_for_version"

    state = raw.get("state")
    if state not in VALID_RECEIPT_STATES:
        return None, "malformed_receipt"

    corpus_digest = raw.get("corpus_digest")
    if corpus_digest is not None and not _is_sha256_hex(corpus_digest):
        return None, "malformed_receipt"

    expires_at = raw.get("expires_at")
    if expires_at is not None and _parse_iso_timestamp(expires_at) is None:
        return None, "malformed_receipt"

    if state == "withdrawn":
        raw_w = raw.get("withdrawal")
        if not isinstance(raw_w, dict):
            return None, "malformed_receipt"
        actor = raw_w.get("actor")
        withdrawn_at = raw_w.get("withdrawn_at")
        reason = raw_w.get("reason")
        approval_event = raw_w.get("approval_event")
        if (
            not _is_non_empty_str(actor)
            or _parse_iso_timestamp(withdrawn_at) is None
            or not _is_non_empty_str(reason)
            or not _is_non_empty_str(approval_event)
        ):
            return None, "malformed_receipt"
        return (
            ApprovalReceipt(
                receipt_id=receipt_id,
                schema_version=schema_version,
                doc_id=doc_id,
                version=version,
                purpose=purpose,
                state="withdrawn",
                corpus_digest=corpus_digest,
                withdrawal=WithdrawalRecord(
                    actor=actor,
                    withdrawn_at=withdrawn_at,
                    reason=reason,
                    approval_event=approval_event,
                ),
                expires_at=expires_at,
            ),
            None,
        )

    # state == "active"
    raw_review = raw.get("review")
    raw_usage = raw.get("usage")
    if not isinstance(raw_review, dict) or not isinstance(raw_usage, dict):
        return None, "malformed_receipt"

    raw_claims = raw_review.get("claims")
    raw_document_review = raw_review.get("document")
    if (
        raw_review.get("decision") != "approved"
        or not _is_sha256_hex(raw_review.get("digest"))
        or not isinstance(raw_claims, list)
        or (schema_version < 3 and not raw_claims)
        or (schema_version == 3 and (bool(raw_claims) == (raw_document_review is not None)))
    ):
        return None, "malformed_receipt"

    claims: list[ClaimReviewBinding] = []
    for raw_claim in raw_claims:
        if not isinstance(raw_claim, dict):
            return None, "malformed_receipt"
        cid = raw_claim.get("claim_id")
        reviewer = raw_claim.get("k4_reviewer")
        reviewed_at = raw_claim.get("reviewed_at")
        qual_ref = raw_claim.get("qualification_ref")
        event = raw_claim.get("approval_event")
        if (
            not _is_non_empty_str(cid)
            or not _is_non_empty_str(reviewer)
            or _parse_iso_timestamp(reviewed_at) is None
            or not _is_non_empty_str(qual_ref)
            or not _is_non_empty_str(event)
        ):
            return None, "malformed_receipt"
        claims.append(
            ClaimReviewBinding(
                claim_id=cid,
                k4_reviewer=reviewer,
                reviewed_at=reviewed_at,
                qualification_ref=qual_ref,
                approval_event=event,
            )
        )

    document_review: DocumentReviewBinding | None = None
    if raw_document_review is not None:
        if schema_version != 3 or not isinstance(raw_document_review, dict):
            return None, "malformed_receipt"
        reviewer = raw_document_review.get("reviewer")
        reviewed_at = raw_document_review.get("reviewed_at")
        approval_event = raw_document_review.get("approval_event")
        if (
            not _is_non_empty_str(reviewer)
            or _parse_iso_timestamp(reviewed_at) is None
            or not _is_non_empty_str(approval_event)
        ):
            return None, "malformed_receipt"
        document_review = DocumentReviewBinding(
            reviewer=reviewer,
            reviewed_at=reviewed_at,
            approval_event=approval_event,
        )

    if (
        raw_usage.get("decision") != "approved"
        or not _is_sha256_hex(raw_usage.get("digest"))
        or not _is_non_empty_str(raw_usage.get("actor"))
        or _parse_iso_timestamp(raw_usage.get("decided_at")) is None
        or not _is_non_empty_str(raw_usage.get("scope"))
        or raw_usage.get("usage_purpose") not in VALID_PURPOSES
        or not _is_non_empty_str(raw_usage.get("approval_event"))
        or not isinstance(raw_usage.get("sources"), list)
    ):
        return None, "malformed_receipt"

    sources: list[SourceBinding] = []
    for raw_src in raw_usage["sources"]:
        if not isinstance(raw_src, dict):
            return None, "malformed_receipt"
        kind = raw_src.get("kind")
        ref = raw_src.get("reference")
        locator = raw_src.get("locator")
        if kind not in ("local", "external") or not _is_non_empty_str(ref):
            return None, "malformed_receipt"
        if locator is not None and not _is_non_empty_str(locator):
            return None, "malformed_receipt"
        sources.append(SourceBinding(kind=kind, reference=ref, locator=locator))

    review = ReviewDecision(
        decision="approved",
        digest=raw_review["digest"],
        claims=tuple(claims),
        document=document_review,
    )
    usage = UsageDecision(
        decision="approved",
        digest=raw_usage["digest"],
        actor=raw_usage["actor"],
        decided_at=raw_usage["decided_at"],
        scope=raw_usage["scope"],
        usage_purpose=raw_usage["usage_purpose"],
        sources=tuple(sources),
        approval_event=raw_usage["approval_event"],
    )
    if schema_version == 1 and usage.usage_purpose == "conditional_guidance":
        return None, "unsupported_receipt_purpose_for_version"

    release: ReleaseDecision | None = None
    raw_release = raw.get("release")
    if raw_release is not None:
        if not isinstance(raw_release, dict):
            return None, "malformed_receipt"
        if (
            raw_release.get("decision") != "authorized"
            or not _is_sha256_hex(raw_release.get("digest"))
            or not _is_non_empty_str(raw_release.get("actor"))
            or _parse_iso_timestamp(raw_release.get("decided_at")) is None
            or not _is_non_empty_str(raw_release.get("approval_event"))
        ):
            return None, "malformed_receipt"
        release = ReleaseDecision(
            decision="authorized",
            digest=raw_release["digest"],
            actor=raw_release["actor"],
            decided_at=raw_release["decided_at"],
            approval_event=raw_release["approval_event"],
        )

    return (
        ApprovalReceipt(
            receipt_id=receipt_id,
            schema_version=schema_version,
            doc_id=doc_id,
            version=version,
            purpose=purpose,
            state="active",
            corpus_digest=corpus_digest,
            review=review,
            usage=usage,
            release=release,
            expires_at=expires_at,
        ),
        None,
    )


def _verify_trust_attestation(
    raw_bundle: dict[str, Any],
    trust_anchor: TrustAnchor | None,
) -> str | None:
    """Verify bundle-level trust anchor and HMAC attestation. Returns error_code or None."""
    if trust_anchor is None:
        return "unavailable_trust_configuration"
    if not trust_anchor.require_hmac:
        return None
    if trust_anchor.hmac_secret is None:
        return "unavailable_trust_configuration"
    att = raw_bundle.get("attestation")
    if not isinstance(att, dict):
        return "invalid_verification_material"
    if (
        att.get("algorithm") != "hmac-sha256"
        or att.get("authority_id") != trust_anchor.authority_id
        or not _is_sha256_hex(att.get("signature"))
    ):
        return "invalid_verification_material"
    expected = hmac.new(
        trust_anchor.hmac_secret, canonical_bundle_payload(raw_bundle), sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, att["signature"]):
        return "invalid_verification_material"
    return None


def _evaluate_receipt(
    receipt: ApprovalReceipt,
    *,
    docs_by_id: dict[str, dict],
    corpus_index: dict,
    corpus_digest_value: str | None,
    trust_anchor: TrustAnchor,
    now: datetime,
) -> tuple[corpus.QualitativeRuleApproval | DocumentApproval | None, ReceiptDiagnostic]:
    """Verify one parsed receipt against trust anchor and live corpus snapshot."""
    rid = receipt.receipt_id
    doc_id = receipt.doc_id
    version = receipt.version

    if receipt.state == "withdrawn":
        assert receipt.withdrawal is not None
        if (
            trust_anchor.trusted_withdrawers
            and receipt.withdrawal.actor not in trust_anchor.trusted_withdrawers
        ):
            return None, ReceiptDiagnostic(
                rid, doc_id, version, "rejected", "untrusted_authority"
            )
        return None, ReceiptDiagnostic(rid, doc_id, version, "withdrawn", "withdrawn")

    if receipt.expires_at is not None:
        exp = _parse_iso_timestamp(receipt.expires_at)
        if exp is None or now >= exp:
            return None, ReceiptDiagnostic(rid, doc_id, version, "expired", "expired")

    assert receipt.review is not None and receipt.usage is not None

    # Trust-chain authority checks (reviewers, usage approver, release authorizer).
    reviewers = {c.k4_reviewer for c in receipt.review.claims}
    if receipt.review.document is not None:
        reviewers.add(receipt.review.document.reviewer)
    if not reviewers <= trust_anchor.trusted_reviewers:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "untrusted_authority"
        )
    if receipt.usage.actor not in trust_anchor.trusted_usage_approvers:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "untrusted_authority"
        )
    if trust_anchor.allowed_events is not None:
        events = {c.approval_event for c in receipt.review.claims} | {
            receipt.usage.approval_event
        }
        if receipt.review.document is not None:
            events.add(receipt.review.document.approval_event)
        if receipt.release is not None:
            events.add(receipt.release.approval_event)
        if not events <= trust_anchor.allowed_events:
            return None, ReceiptDiagnostic(
                rid, doc_id, version, "rejected", "untrusted_authority"
            )

    if receipt.release is None:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "missing_release_authorization"
        )

    if receipt.release.actor not in trust_anchor.trusted_release_authorizers:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "untrusted_authority"
        )

    # Separation of duties: curator/reviewer/usage-approver cannot self-authorize release.
    if (
        receipt.release.actor == receipt.usage.actor
        or receipt.release.actor in reviewers
    ):
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "untrusted_authority"
        )

    if receipt.usage.usage_purpose != receipt.purpose:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "unsupported_usage"
        )

    if receipt.corpus_digest is not None and corpus_digest_value is not None:
        if receipt.corpus_digest != corpus_digest_value:
            return None, ReceiptDiagnostic(
                rid, doc_id, version, "rejected", "content_mismatch"
            )

    doc = docs_by_id.get(doc_id)
    if doc is None or doc.get("version") != version:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "incorrect_document_identity"
        )

    if not corpus.is_published(doc):
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "lifecycle_ineligible"
        )

    if corpus.stale_claim_review_ids(doc):
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "stale_review"
        )

    if receipt.review.document is not None:
        if (
            receipt.schema_version != 3
            or doc.get("doc_type") not in ("term", "alias", "relationship")
            or receipt.purpose != "explanation"
        ):
            return None, ReceiptDiagnostic(
                rid, doc_id, version, "rejected", "unsupported_usage"
            )
        if receipt.corpus_digest is None or receipt.corpus_digest != corpus_digest_value:
            return None, ReceiptDiagnostic(
                rid, doc_id, version, "rejected", "content_mismatch"
            )
        dependencies = descriptive_document_dependencies(doc, corpus_index)
        expected_sources = (
            descriptive_document_sources(doc, dependencies)
            if dependencies is not None else None
        )
        receipt_sources = {
            (source.kind, source.reference, source.locator)
            for source in receipt.usage.sources
        }
        if expected_sources is None or receipt_sources != expected_sources:
            return None, ReceiptDiagnostic(
                rid, doc_id, version, "rejected", "unsupported_usage"
            )
        expected_review_digest = descriptive_document_digest(doc, corpus_index, release=False)
        expected_release_digest = descriptive_document_digest(doc, corpus_index, release=True)
        if (
            receipt.review.digest != expected_review_digest
            or receipt.usage.digest != expected_review_digest
            or receipt.release.digest != expected_release_digest
        ):
            return None, ReceiptDiagnostic(
                rid, doc_id, version, "rejected", "content_mismatch"
            )
        approval = DocumentApproval(
            review_digest=receipt.review.digest,
            usage_digest=receipt.usage.digest,
            release_digest=receipt.release.digest,
        )
        return approval, ReceiptDiagnostic(rid, doc_id, version, "verified", "verified")

    if doc.get("doc_type") != "rule":
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "unsupported_document_review"
        )

    doc_claims = {c["claim_id"]: c for c in doc.get("claims", ()) if "claim_id" in c}
    receipt_claim_ids = [c.claim_id for c in receipt.review.claims]
    if len(receipt_claim_ids) != len(set(receipt_claim_ids)) or set(receipt_claim_ids) != set(doc_claims):
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "incorrect_claim_identity"
        )

    # Verify usage source bindings match the document's claim evidence references.
    doc_sources = {
        (
            ref["kind"],
            ref["doc_id"] if ref["kind"] == "local" else ref["reference"],
            ref.get("locator"),
        )
        for claim in doc.get("claims", ())
        for ref in (claim.get("evidence") or ())
    }
    receipt_sources = {(s.kind, s.reference, s.locator) for s in receipt.usage.sources}
    if receipt_sources != doc_sources:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "unsupported_usage"
        )

    # Verify content-bound review, usage, and release digests against corpus.qualitative_rule_digest.
    expected_review_digest = corpus.qualitative_rule_digest(doc, docs_by_id, release=False)
    if (
        receipt.review.digest != expected_review_digest
        or receipt.usage.digest != expected_review_digest
    ):
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "content_mismatch"
        )

    expected_release_digest = corpus.qualitative_rule_digest(doc, docs_by_id, release=True)
    if receipt.release.digest != expected_release_digest:
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "content_mismatch"
        )

    approval = corpus.QualitativeRuleApproval(
        review_digest=receipt.review.digest,
        usage_digest=receipt.usage.digest,
        release_digest=receipt.release.digest,
    )
    if not corpus.qualitative_rule_reviewed(doc, docs_by_id, approval):
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "lifecycle_ineligible"
        )
    if receipt.purpose == "ranking" and not corpus.is_rankable(doc, docs_by_id, {doc_id: approval}):
        return None, ReceiptDiagnostic(
            rid, doc_id, version, "rejected", "lifecycle_ineligible"
        )

    return approval, ReceiptDiagnostic(rid, doc_id, version, "verified", "verified")


def verify_receipt_bundle_data(
    raw_bundle: Any,
    *,
    documents: list[dict] | None = None,
    trust_anchor: TrustAnchor | None = None,
    now: datetime | None = None,
) -> ReceiptBundleResult:
    """Verify an already-parsed receipt bundle structure against corpus and trust anchor.

    Always fails closed: returns empty approvals on any bundle, trust, or
    structural error.
    """
    if not isinstance(raw_bundle, dict):
        return ReceiptBundleResult(
            bundle_status="invalid_bundle",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )

    fmt_ver = raw_bundle.get("format_version")
    if isinstance(fmt_ver, bool) or not isinstance(fmt_ver, int):
        return ReceiptBundleResult(
            bundle_status="invalid_bundle",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )
    if fmt_ver not in SUPPORTED_BUNDLE_FORMAT_VERSIONS:
        return ReceiptBundleResult(
            bundle_status="unsupported_bundle_version",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )

    if not _is_non_empty_str(raw_bundle.get("bundle_id")) or not isinstance(
        raw_bundle.get("receipts"), list
    ):
        return ReceiptBundleResult(
            bundle_status="invalid_bundle",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )

    raw_receipts = raw_bundle["receipts"]
    if not raw_receipts:
        return ReceiptBundleResult(
            bundle_status="empty",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )

    trust_err = _verify_trust_attestation(raw_bundle, trust_anchor)
    if trust_err is not None:
        return ReceiptBundleResult(
            bundle_status=trust_err,
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )
    assert trust_anchor is not None

    parsed_receipts: list[ApprovalReceipt] = []
    seen_receipt_ids: set[str] = set()
    seen_doc_versions: set[tuple[str, int]] = set()
    for raw_item in raw_receipts:
        receipt, err = _parse_receipt(raw_item)
        if err is not None or receipt is None:
            return ReceiptBundleResult(
                bundle_status=err or "malformed_receipt",
                bundle_digest=None,
                approvals={},
                diagnostics=(),
            )
        if receipt.receipt_id in seen_receipt_ids:
            return ReceiptBundleResult(
                bundle_status="duplicate_receipt_id",
                bundle_digest=None,
                approvals={},
                diagnostics=(),
            )
        seen_receipt_ids.add(receipt.receipt_id)
        dv_key = (receipt.doc_id, receipt.version)
        if dv_key in seen_doc_versions:
            return ReceiptBundleResult(
                bundle_status="conflicting_approvals",
                bundle_digest=None,
                approvals={},
                diagnostics=(),
            )
        seen_doc_versions.add(dv_key)
        parsed_receipts.append(receipt)

    docs = documents if documents is not None else corpus.load_documents()
    index = corpus.build_index(docs)
    docs_by_id = index["by_id"]
    c_digest = corpus.content_digest(docs)
    check_now = now if now is not None else datetime.now(timezone.utc)

    approvals: dict[str, corpus.QualitativeRuleApproval] = {}
    receipt_purposes: dict[str, Purpose] = {}
    diagnostics: list[ReceiptDiagnostic] = []
    for receipt in parsed_receipts:
        approval, diag = _evaluate_receipt(
            receipt,
            docs_by_id=docs_by_id,
            corpus_index=index,
            corpus_digest_value=c_digest,
            trust_anchor=trust_anchor,
            now=check_now,
        )
        diagnostics.append(diag)
        if approval is not None:
            approvals[receipt.doc_id] = approval
            receipt_purposes[receipt.doc_id] = receipt.purpose

    for position, receipt in enumerate(parsed_receipts):
        doc = docs_by_id.get(receipt.doc_id)
        if (
            doc is None
            or diagnostics[position].status != "verified"
            or receipt.version != doc.get("version")
            or not isinstance(approvals.get(receipt.doc_id), DocumentApproval)
        ):
            continue
        if doc.get("doc_type") not in ("alias", "relationship"):
            continue
        dependencies = descriptive_document_dependencies(doc, index)
        if dependencies is not None and all(
            dependency["doc_id"] in approvals
            and receipt_purposes.get(dependency["doc_id"]) == "explanation"
            for dependency in dependencies
        ):
            continue
        approvals.pop(receipt.doc_id, None)
        receipt_purposes.pop(receipt.doc_id, None)
        reason = (
            "canonical_target_not_approved"
            if doc.get("doc_type") == "alias"
            else "relationship_endpoint_not_approved"
        )
        diagnostics[position] = ReceiptDiagnostic(
            receipt.receipt_id, receipt.doc_id, receipt.version, "rejected", reason
        )

    return ReceiptBundleResult(
        bundle_status="verified",
        bundle_digest=receipt_snapshot_digest(raw_receipts),
        approvals=approvals,
        diagnostics=tuple(diagnostics),
        receipt_purposes=receipt_purposes,
        is_trusted=True,
        test_only=trust_anchor.test_only,
    )


def load_receipt_bundle(
    bundle_path: Path | None = None,
    *,
    documents: list[dict] | None = None,
    trust_anchor: TrustAnchor | None = None,
    now: datetime | None = None,
) -> ReceiptBundleResult:
    """Load and verify a receipt bundle from an explicit path.

    Default behavior (`bundle_path=None` or `trust_anchor=None`) fails closed
    with empty approvals and never falls back to fixture approval maps.
    """
    if bundle_path is None:
        return ReceiptBundleResult(
            bundle_status="unconfigured",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )
    if not bundle_path.exists() or not bundle_path.is_file():
        return ReceiptBundleResult(
            bundle_status="missing",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )
    try:
        raw_text = bundle_path.read_text(encoding="utf-8")
        if not raw_text.strip():
            return ReceiptBundleResult(
                bundle_status="empty",
                bundle_digest=None,
                approvals={},
                diagnostics=(),
            )
        raw_bundle = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return ReceiptBundleResult(
            bundle_status="invalid_bundle",
            bundle_digest=None,
            approvals={},
            diagnostics=(),
        )
    return verify_receipt_bundle_data(
        raw_bundle,
        documents=documents,
        trust_anchor=trust_anchor,
        now=now,
    )
