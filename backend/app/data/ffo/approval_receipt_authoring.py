"""Fail-closed authoring for the existing FFO approval receipt bundle."""

from __future__ import annotations

import hmac
from hashlib import sha256
from typing import Any

from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    canonical_bundle_payload,
    verify_receipt_bundle_data,
)


def attest_approval_bundle(
    decisions: dict[str, Any],
    *,
    documents: list[dict],
    trust_anchor: TrustAnchor,
    allow_test_only: bool = False,
) -> dict[str, Any]:
    """Attest an already-recorded decision bundle only after FFO verifies it.

    The caller supplies an externally provisioned trust anchor. This function
    never creates authority, decisions, keys, or publication state.
    """
    if trust_anchor.test_only and not allow_test_only:
        raise ValueError("test_only_trust_not_allowed")
    if not isinstance(decisions, dict):
        raise ValueError("invalid_decision_bundle_shape")
    if (
        not isinstance(trust_anchor.authority_id, str)
        or not trust_anchor.authority_id.strip()
        or not trust_anchor.require_hmac
        or not trust_anchor.hmac_secret
        or not trust_anchor.trusted_reviewers
        or not trust_anchor.trusted_usage_approvers
        or not trust_anchor.trusted_release_authorizers
        or not trust_anchor.allowed_events
    ):
        raise ValueError("incomplete_trust_configuration")
    if set(decisions) != {"format_version", "bundle_id", "receipts"}:
        raise ValueError("invalid_decision_bundle_shape")

    expected_corpus_digest = corpus.content_digest(documents)
    receipts = decisions.get("receipts")
    if not isinstance(receipts, list) or not receipts:
        raise ValueError("empty_decision_bundle")
    for receipt in receipts:
        if not isinstance(receipt, dict):
            raise ValueError("malformed_receipt")
        if receipt.get("state") == "withdrawn" and not trust_anchor.trusted_withdrawers:
            raise ValueError("missing_withdrawer_authority")
        if receipt.get("corpus_digest") != expected_corpus_digest:
            raise ValueError("corpus_digest_mismatch")

    raw_bundle = dict(decisions)
    raw_bundle["attestation"] = {
        "algorithm": "hmac-sha256",
        "authority_id": trust_anchor.authority_id,
        "signature": hmac.new(
            trust_anchor.hmac_secret,
            canonical_bundle_payload(raw_bundle),
            sha256,
        ).hexdigest(),
    }
    result = verify_receipt_bundle_data(
        raw_bundle, documents=documents, trust_anchor=trust_anchor
    )
    accepted = {"verified", "withdrawn"}
    if (
        result.bundle_status != "verified"
        or len(result.diagnostics) != len(receipts)
        or any(item.status not in accepted for item in result.diagnostics)
    ):
        reasons = ",".join(item.reason for item in result.diagnostics) or result.bundle_status
        raise ValueError(f"receipt_bundle_rejected:{reasons}")
    return raw_bundle
