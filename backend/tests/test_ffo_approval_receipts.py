"""K15.3 / K6.3C1 — Deterministic tests for trusted approval receipts and fail-closed gates."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.application.knowledge_gates import (
    inspect_guidance_gate_dormancy,
    resolve_verified_domain_gate,
)
from app.application.reasoning import ReasonFashionQuery
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    load_receipt_bundle,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.services.ffo_reasoning import (
    REASONING_CONTRACT_VERSION,
    FashionReasoningOutput,
    ReasoningConclusion,
)
from app.domain.services.ffo_retrieval import retrieve
from app.domain.services.ffo_semantic import (
    build_semantic_index,
    doc_text,
    hybrid_retrieve,
)
from app.domain.services.trends import DEMAND_SIGNAL_AVAILABLE
from tests.test_ffo_semantic import FakeProvider

_TEST_HMAC_SECRET = b"isolated-test-only-hmac-secret-not-for-production"
_NOW = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)


def _trust_anchor(**overrides) -> TrustAnchor:
    kwargs = {
        "authority_id": "test-authority-1",
        "trusted_reviewers": frozenset({"reviewer-a"}),
        "trusted_usage_approvers": frozenset({"usage-approver-b"}),
        "trusted_release_authorizers": frozenset({"release-owner-c"}),
        "trusted_withdrawers": frozenset({"release-owner-c"}),
        "hmac_secret": _TEST_HMAC_SECRET,
        "require_hmac": True,
        "test_only": True,
    }
    kwargs.update(overrides)
    return TrustAnchor(**kwargs)


def _corpus_and_rule():
    source = next(doc for doc in corpus.load_documents() if doc["doc_id"] == "term-denim")
    source = deepcopy(source)
    source["provenance"]["confidence"] = 0
    rule = {
        "doc_id": "rule-synthetic-k153-denim",
        "doc_type": "rule",
        "status": "published",
        "version": 2,
        "language": "en",
        "provenance": {
            "source": "Synthetic K15.3 fixture",
            "source_type": "INFERRED",
            "confidence": None,
        },
        "payload": {"when": {"fabric": "denim"}, "effect": "Visible denim fold"},
        "claims": [
            {
                "claim_id": "fold",
                "claim_type": "observable_characteristic",
                "statement": "Visible denim fold",
                "support": "supported",
                "evidence": [
                    {"kind": "local", "doc_id": "term-denim"},
                    {
                        "kind": "external",
                        "reference": "https://example.invalid/fixture",
                        "locator": "Figure A",
                    },
                ],
                "applicability": {
                    "scope": "Visible fold geometry",
                    "conditions": {"fabric": "denim"},
                },
                "limitations": ["Lighting can obscure the fold."],
                "review": {
                    "reviewer": "reviewer-a",
                    "document_version": 2,
                    "reviewed_at": "2026-12-08T10:00:00Z",
                },
            }
        ],
    }
    docs = [source, rule]
    return docs, rule


def _raw_receipt(docs, rule, **overrides) -> dict:
    by_id = {d["doc_id"]: d for d in docs}
    review_digest = corpus.qualitative_rule_digest(rule, by_id, release=False)
    release_digest = corpus.qualitative_rule_digest(rule, by_id, release=True)
    receipt = {
        "receipt_id": "rcpt-001",
        "schema_version": 1,
        "doc_id": rule["doc_id"],
        "version": rule["version"],
        "purpose": "ranking",
        "state": "active",
        "corpus_digest": corpus.content_digest(docs),
        "review": {
            "decision": "approved",
            "digest": review_digest,
            "claims": [
                {
                    "claim_id": "fold",
                    "k4_reviewer": "reviewer-a",
                    "reviewed_at": "2026-12-08T10:00:00Z",
                    "qualification_ref": "qual-k4-test-001",
                    "approval_event": "evt-review-001",
                }
            ],
        },
        "usage": {
            "decision": "approved",
            "digest": review_digest,
            "actor": "usage-approver-b",
            "decided_at": "2026-12-08T10:15:00Z",
            "scope": "Customer reasoning may use original prose and citations.",
            "usage_purpose": "ranking",
            "sources": [
                {"kind": "local", "reference": "term-denim", "locator": None},
                {
                    "kind": "external",
                    "reference": "https://example.invalid/fixture",
                    "locator": "Figure A",
                },
            ],
            "approval_event": "evt-usage-001",
        },
        "release": {
            "decision": "authorized",
            "digest": release_digest,
            "actor": "release-owner-c",
            "decided_at": "2026-12-08T10:30:00Z",
            "approval_event": "evt-release-001",
        },
    }
    receipt.update(overrides)
    return receipt


def _signed_bundle(receipts: list[dict], *, format_version: int = 1, anchor: TrustAnchor | None = None):
    raw = {
        "format_version": format_version,
        "bundle_id": "bundle-test-001",
        "receipts": receipts,
    }
    ta = anchor or _trust_anchor()
    assert ta.hmac_secret is not None
    return sign_bundle_for_tests(raw, authority_id=ta.authority_id, hmac_secret=ta.hmac_secret)


# A. No configured receipt bundle
def test_a_no_configured_receipt_bundle_fails_closed():
    res = load_receipt_bundle(None)
    assert res.bundle_status == "unconfigured"
    assert res.approvals == {}
    assert res.is_trusted is False


# B. Missing or empty receipt bundle
def test_b_missing_or_empty_receipt_bundle_fails_closed(tmp_path: Path):
    missing = load_receipt_bundle(tmp_path / "missing.json", trust_anchor=_trust_anchor())
    assert missing.bundle_status == "missing"
    assert missing.approvals == {}
    assert missing.is_trusted is False

    empty_file = tmp_path / "empty.json"
    empty_file.write_text("   ", encoding="utf-8")
    empty_res = load_receipt_bundle(empty_file, trust_anchor=_trust_anchor())
    assert empty_res.bundle_status == "empty"
    assert empty_res.approvals == {}

    empty_list = tmp_path / "empty_list.json"
    empty_list.write_text(
        json.dumps({"format_version": 1, "bundle_id": "b1", "receipts": []}),
        encoding="utf-8",
    )
    empty_list_res = load_receipt_bundle(empty_list, trust_anchor=_trust_anchor())
    assert empty_list_res.bundle_status == "empty"
    assert empty_list_res.approvals == {}


# C. Unsupported bundle version
def test_c_unsupported_bundle_version_fails_closed():
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule)], format_version=99)
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.bundle_status == "unsupported_bundle_version"
    assert res.approvals == {}
    assert res.is_trusted is False


# D. Malformed receipt
def test_d_malformed_receipt_fails_closed():
    docs, _ = _corpus_and_rule()
    bundle = _signed_bundle([{"receipt_id": "bad"}])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.bundle_status == "malformed_receipt"
    assert res.approvals == {}
    assert res.is_trusted is False


# E. Unsupported receipt version
def test_e_unsupported_receipt_version_fails_closed():
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule, schema_version=4)])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.bundle_status == "unsupported_receipt_version"
    assert res.approvals == {}


# F. Missing required approval information
def test_f_missing_required_approval_info_fails_closed():
    docs, rule = _corpus_and_rule()
    rcpt = _raw_receipt(docs, rule)
    rcpt["review"]["claims"][0]["qualification_ref"] = ""
    bundle = _signed_bundle([rcpt])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.bundle_status == "malformed_receipt"
    assert res.approvals == {}


# G. Valid isolated receipt verification + semantic index + reasoning integration
def test_g_valid_isolated_receipt_verification_and_retrieval_integration(tmp_path: Path):
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    path = tmp_path / "receipts.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")

    res = load_receipt_bundle(path, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.bundle_status == "verified"
    assert res.is_trusted is True
    assert res.test_only is True
    assert rule["doc_id"] in res.approvals
    assert res.bundle_digest is not None

    # Retrieval admits the rule only when verified approvals are passed.
    without_approvals = retrieve("denim", documents=docs, published_only=True)
    assert rule["doc_id"] not in {i.doc_id for i in without_approvals.items}

    with_approvals = retrieve(
        "denim", documents=docs, published_only=True, qualitative_approvals=res.approvals
    )
    assert rule["doc_id"] in {i.doc_id for i in with_approvals.items}

    # Semantic index stamps receipt_snapshot_digest and rejects stale receipt snapshots.
    provider = FakeProvider({**{doc_text(d): [1, 0, 0] for d in docs}, "denim": [1, 0, 0]})
    idx = build_semantic_index(
        docs,
        provider,
        qualitative_approvals=res.approvals,
        receipt_snapshot_digest=res.bundle_digest,
    )
    assert idx.receipt_snapshot_digest == res.bundle_digest
    hybrid = hybrid_retrieve(
        "denim",
        documents=docs,
        provider=provider,
        index=idx,
        published_only=True,
        qualitative_approvals=res.approvals,
        receipt_snapshot_digest=res.bundle_digest,
    )
    assert rule["doc_id"] in {i.doc_id for i in hybrid.items}
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve(
            "denim",
            documents=docs,
            provider=provider,
            index=idx,
            published_only=True,
            qualitative_approvals=res.approvals,
            receipt_snapshot_digest="0" * 64,
        )


# H. Incorrect knowledge document identity
def test_h_incorrect_document_identity_rejected():
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule, doc_id="rule-nonexistent")])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "incorrect_document_identity"

    bundle_ver = _signed_bundle([_raw_receipt(docs, rule, version=99)])
    res_ver = verify_receipt_bundle_data(bundle_ver, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res_ver.approvals == {}
    assert res_ver.diagnostics[0].reason == "incorrect_document_identity"


# I. Incorrect claim identity
def test_i_incorrect_claim_identity_rejected():
    docs, rule = _corpus_and_rule()
    rcpt = _raw_receipt(docs, rule)
    rcpt["review"]["claims"][0]["claim_id"] = "wrong-claim"
    res = verify_receipt_bundle_data(
        _signed_bundle([rcpt]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "incorrect_claim_identity"


# J. Content modification after approval
def test_j_content_modification_after_approval_invalidates_receipt():
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    rule["payload"]["effect"] = "Modified denim fold"
    rule["claims"][0]["statement"] = "Modified denim fold"
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "content_mismatch"


# K. Evidence or claim modification after approval
def test_k_evidence_modification_after_approval_invalidates_receipt():
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    rule["claims"][0]["evidence"][1]["locator"] = "Figure B"
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.approvals == {}
    assert res.diagnostics[0].reason in ("content_mismatch", "unsupported_usage")


# L. Usage assessment scope mismatch
def test_l_usage_scope_mismatch_rejected():
    docs, rule = _corpus_and_rule()
    rcpt = _raw_receipt(docs, rule)
    rcpt["usage"]["usage_purpose"] = "explanation"
    res = verify_receipt_bundle_data(
        _signed_bundle([rcpt]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "unsupported_usage"


# M. Untrusted approval authority (including self-approval)
def test_m_untrusted_authority_and_self_approval_rejected():
    docs, rule = _corpus_and_rule()
    rcpt = _raw_receipt(docs, rule)
    rcpt["release"]["actor"] = "unknown-actor"
    res = verify_receipt_bundle_data(
        _signed_bundle([rcpt]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "untrusted_authority"

    # Self-approval: release actor == usage actor even if listed in both sets
    anchor = _trust_anchor(
        trusted_release_authorizers=frozenset({"usage-approver-b", "release-owner-c"})
    )
    rcpt_self = _raw_receipt(docs, rule)
    rcpt_self["release"]["actor"] = "usage-approver-b"
    res_self = verify_receipt_bundle_data(
        _signed_bundle([rcpt_self], anchor=anchor), documents=docs, trust_anchor=anchor, now=_NOW
    )
    assert res_self.approvals == {}
    assert res_self.diagnostics[0].reason == "untrusted_authority"


# N. Invalid or tampered verification material
def test_n_tampered_verification_material_fails_closed():
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    bundle["attestation"]["signature"] = "0" * 64
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.bundle_status == "invalid_verification_material"
    assert res.approvals == {}
    assert res.is_trusted is False


# O. Duplicate receipt identities
def test_o_duplicate_receipt_identities_rejected():
    docs, rule = _corpus_and_rule()
    r1 = _raw_receipt(docs, rule, receipt_id="dup-1")
    r2 = _raw_receipt(docs, rule, receipt_id="dup-1", version=3)
    res = verify_receipt_bundle_data(
        _signed_bundle([r1, r2]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res.bundle_status == "duplicate_receipt_id"
    assert res.approvals == {}


# P. Conflicting approvals for same (doc_id, version)
def test_p_conflicting_approvals_rejected():
    docs, rule = _corpus_and_rule()
    r1 = _raw_receipt(docs, rule, receipt_id="rcpt-1")
    r2 = _raw_receipt(docs, rule, receipt_id="rcpt-2")
    res = verify_receipt_bundle_data(
        _signed_bundle([r1, r2]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res.bundle_status == "conflicting_approvals"
    assert res.approvals == {}


# Q. Expired or withdrawn (tombstone) approvals
def test_q_withdrawn_and_expired_approvals_rejected():
    docs, rule = _corpus_and_rule()
    withdrawn = {
        "receipt_id": "rcpt-withdrawn",
        "schema_version": 1,
        "doc_id": rule["doc_id"],
        "version": rule["version"],
        "purpose": "ranking",
        "state": "withdrawn",
        "withdrawal": {
            "actor": "release-owner-c",
            "withdrawn_at": "2026-12-08T11:00:00Z",
            "reason": "Superseded by updated review",
            "approval_event": "evt-withdraw-001",
        },
    }
    res_w = verify_receipt_bundle_data(
        _signed_bundle([withdrawn]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res_w.approvals == {}
    assert res_w.diagnostics[0].reason == "withdrawn"

    expired = _raw_receipt(docs, rule, expires_at="2026-12-08T11:00:00Z")
    res_e = verify_receipt_bundle_data(
        _signed_bundle([expired]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res_e.approvals == {}
    assert res_e.diagnostics[0].reason == "expired"


# R & S. Draft and reviewed-unpublished knowledge remain customer-ineligible
@pytest.mark.parametrize("status", ["draft", "reviewed", "deprecated"])
def test_r_s_unpublished_knowledge_remains_excluded(status: str):
    docs, rule = _corpus_and_rule()
    rule["status"] = status
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "lifecycle_ineligible"


# T. Missing essential claim support prevents rankable admission
def test_t_limited_or_unsupported_claim_prevents_rankable_admission():
    docs, rule = _corpus_and_rule()
    rule["claims"][0]["support"] = "limited"
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "lifecycle_ineligible"


# U. Missing or stale required claim review prevents approval
def test_u_stale_claim_review_prevents_approval():
    docs, rule = _corpus_and_rule()
    rule["claims"][0]["review"]["document_version"] = 1
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "stale_review"


# V. Explanation-only approval is verified as explanation, never as ranking
def test_v_explanation_only_receipt_keeps_its_usage_purpose():
    docs, rule = _corpus_and_rule()
    rcpt = _raw_receipt(docs, rule, purpose="explanation")
    rcpt["usage"]["usage_purpose"] = "explanation"
    res = verify_receipt_bundle_data(
        _signed_bundle([rcpt]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert set(res.approvals) == {rule["doc_id"]}
    assert res.receipt_purposes == {rule["doc_id"]: "explanation"}
    assert res.diagnostics[0].status == "verified"


def test_conditional_guidance_requires_schema_v2_and_keeps_claim_non_rankable():
    docs, rule = _corpus_and_rule()
    rule["claims"][0]["support"] = "limited"
    by_id = corpus.build_index(docs)["by_id"]
    rcpt = _raw_receipt(docs, rule, schema_version=2, purpose="conditional_guidance")
    rcpt["usage"]["usage_purpose"] = "conditional_guidance"
    result = verify_receipt_bundle_data(
        _signed_bundle([rcpt]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert result.bundle_status == "verified"
    assert result.receipt_purposes == {rule["doc_id"]: "conditional_guidance"}
    assert not corpus.is_rankable(rule, by_id, result.approvals)

    v1 = _raw_receipt(docs, rule, purpose="conditional_guidance")
    v1["usage"]["usage_purpose"] = "conditional_guidance"
    rejected = verify_receipt_bundle_data(
        _signed_bundle([v1]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert rejected.bundle_status == "unsupported_receipt_purpose_for_version"


# W. Usage approval cannot substitute for release authorization
def test_w_missing_release_authorization_rejected():
    docs, rule = _corpus_and_rule()
    rcpt = _raw_receipt(docs, rule)
    del rcpt["release"]
    res = verify_receipt_bundle_data(
        _signed_bundle([rcpt]), documents=docs, trust_anchor=_trust_anchor(), now=_NOW
    )
    assert res.approvals == {}
    assert res.diagnostics[0].reason == "missing_release_authorization"


# X. Fixture approval maps / test_only bundles cannot become trusted production approvals
def test_x_test_only_bundle_cannot_activate_production_gate():
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    res = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_trust_anchor(), now=_NOW)
    assert res.test_only is True
    assert resolve_verified_domain_gate(
        "k9_color", receipt_bundle=res, gate_factory=lambda b: object()
    ) is None


# Y. Missing trust configuration fails closed
def test_y_missing_trust_configuration_fails_closed(tmp_path: Path):
    docs, rule = _corpus_and_rule()
    bundle = _signed_bundle([_raw_receipt(docs, rule)])
    path = tmp_path / "untrusted.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")

    res = load_receipt_bundle(path, documents=docs, trust_anchor=None, now=_NOW)
    assert res.bundle_status == "unavailable_trust_configuration"
    assert res.approvals == {}
    assert res.is_trusted is False


# Z. Ordinary request fields cannot create or override approval authority
def test_z_ordinary_request_fields_cannot_override_approval_authority():
    docs, rule = _corpus_and_rule()

    class NoOpReasoner:
        contract_version = REASONING_CONTRACT_VERSION

        def reason(self, reasoning_input):
            assert all(item.doc_id != rule["doc_id"] for item in reasoning_input.evidence)
            return FashionReasoningOutput(
                answer="ok",
                conclusions=(),
                versions=reasoning_input.versions,
            )

    use_case = ReasonFashionQuery(reasoner=NoOpReasoner(), corpus_documents=docs)
    # Passing arbitrary context keys cannot inject qualitative approvals.
    output = use_case(
        query="denim",
        context={
            "qualitative_approvals": {rule["doc_id"]: "forged"},
            "approval_receipt": {"receipt_id": "forged"},
        },
    )
    assert output.conclusions == ()


# AB. Existing numeric evidence retrieval behavior preserved
def test_ab_numeric_evidence_retrieval_preserved():
    pack = retrieve("denim", published_only=True)
    assert any(item.doc_id == "term-denim" for item in pack.items)


# AC & AE. All seven production guidance domains remain dormant and DEMAND_SIGNAL_AVAILABLE is False
def test_ac_ae_all_seven_guidance_domains_dormant_and_demand_false():
    statuses = inspect_guidance_gate_dormancy()
    assert len(statuses) == 7
    assert all(not s.active and s.reason == "dormant_fail_closed" for s in statuses)
    assert DEMAND_SIGNAL_AVAILABLE is False


# AF. Published and full corpus digests remain unchanged
def test_af_corpus_digests_unchanged():
    docs = corpus.load_documents()
    index = corpus.build_index(docs)
    published = [d for d in docs if corpus.is_customer_evidence(d, index)]
    assert len(docs) == 489
    assert (
        corpus.content_digest(published)
        == "5cf27f67199357dcab759a2adb50fe59ddaa3b55b36a7c2521c9f5dc906e5c07"
    )
    assert (
        corpus.content_digest(docs)
        == "f36119c13072799aa9b5af732a0190f197eaf80e53c92cb6fac47e9775789e81"
    )
