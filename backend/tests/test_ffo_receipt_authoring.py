from __future__ import annotations

from copy import deepcopy

import pytest

from app.data.ffo import corpus
from app.data.ffo.approval_receipt_authoring import attest_approval_bundle
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    descriptive_document_dependencies,
    descriptive_document_digest,
    descriptive_document_sources,
    verify_receipt_bundle_data,
)
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.domain.services.knowledge_resolver import KnowledgeQuery
from tests.test_knowledge_resolver import _guest_context
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.domain.services.knowledge_resolver import KnowledgeQuery
from tests.test_knowledge_resolver import _guest_context
from tests.test_ffo_approval_receipts import _corpus_and_rule, _raw_receipt

_SECRET = b"synthetic-only-da02-receipt-test-secret"


def _anchor(**overrides):
    values = {
        "authority_id": "synthetic-authority",
        "trusted_reviewers": frozenset({"reviewer-a"}),
        "trusted_usage_approvers": frozenset({"usage-approver-b"}),
        "trusted_release_authorizers": frozenset({"release-owner-c"}),
        "trusted_withdrawers": frozenset({"release-owner-c"}),
        "hmac_secret": _SECRET,
        "require_hmac": True,
        "allowed_events": frozenset({"evt-review-001", "evt-usage-001", "evt-release-001"}),
        "test_only": True,
    }
    values.update(overrides)
    return TrustAnchor(**values)


def _decisions(docs, rule):
    receipt = _raw_receipt(docs, rule)
    receipt["corpus_digest"] = corpus.content_digest(docs)
    return {"format_version": 1, "bundle_id": "synthetic-da02", "receipts": [receipt]}


def _document_receipt(doc, docs, index):
    dependencies = descriptive_document_dependencies(doc, index)
    assert dependencies is not None
    review_digest = descriptive_document_digest(doc, index)
    release_digest = descriptive_document_digest(doc, index, release=True)
    sources = descriptive_document_sources(doc, dependencies)
    assert sources is not None
    return {
        "receipt_id": f"synthetic-{doc['doc_id']}-v{doc['version']}",
        "schema_version": 3,
        "doc_id": doc["doc_id"],
        "version": doc["version"],
        "purpose": "explanation",
        "state": "active",
        "corpus_digest": corpus.content_digest(docs),
        "review": {
            "decision": "approved",
            "digest": review_digest,
            "claims": [],
            "document": {
                "reviewer": "reviewer-a",
                "reviewed_at": "2026-12-08T10:00:00Z",
                "approval_event": "evt-review-001",
            },
        },
        "usage": {
            "decision": "approved",
            "digest": review_digest,
            "actor": "usage-approver-b",
            "decided_at": "2026-12-08T10:15:00Z",
            "scope": "Customer-facing descriptive explanation of this exact FFO record.",
            "usage_purpose": "explanation",
            "sources": [
                {"kind": kind, "reference": ref, "locator": locator}
                for kind, ref, locator in sorted(sources)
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


def _published_docs(*doc_ids):
    wanted = set(doc_ids)
    return [deepcopy(doc) for doc in corpus.load_documents() if doc["doc_id"] in wanted]


def _descriptive_decisions(docs, doc_ids=None, *, bundle_id="synthetic-descriptive"):
    index = corpus.build_index(docs)
    selected = [doc for doc in docs if doc_ids is None or doc["doc_id"] in set(doc_ids)]
    return {
        "format_version": 1,
        "bundle_id": bundle_id,
        "receipts": [_document_receipt(doc, docs, index) for doc in selected],
    }


def _attest_documents(docs, *, bundle_id="synthetic-descriptive"):
    return attest_approval_bundle(
        _descriptive_decisions(docs, bundle_id=bundle_id),
        documents=docs, trust_anchor=_anchor(), allow_test_only=True
    )


def test_synthetic_authoring_attests_and_existing_verifier_accepts_exact_purpose():
    docs, rule = _corpus_and_rule()
    anchor = _anchor()
    bundle = attest_approval_bundle(
        _decisions(docs, rule), documents=docs, trust_anchor=anchor, allow_test_only=True
    )
    verified = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=anchor)
    assert verified.bundle_status == "verified"
    assert verified.receipt_purposes == {rule["doc_id"]: "ranking"}
    assert verified.test_only is True


def test_attested_bundle_is_consumed_by_resolver_for_its_exact_purpose_only():
    docs, rule = _corpus_and_rule()
    anchor = _anchor()
    bundle = attest_approval_bundle(
        _decisions(docs, rule), documents=docs, trust_anchor=anchor, allow_test_only=True
    )
    verified = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=anchor)
    c_digest = corpus.content_digest(docs)
    accepted = resolve_domain_knowledge(
        _guest_context(),
        decision_task="synthetic_receipt_acceptance",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", rule_id=rule["doc_id"], usage_purpose="ranking"),),
        corpus_documents=docs,
        receipt_bundle=verified,
        allow_test_only=True,
        expected_corpus_digest=c_digest,
        expected_doc_version=rule["version"],
        usage_purpose="ranking",
    ).knowledge_result.items[0].eligibility
    assert accepted.eligible is True
    assert accepted.receipt_verified is True

    wrong_purpose = resolve_domain_knowledge(
        _guest_context(),
        decision_task="synthetic_wrong_purpose",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", rule_id=rule["doc_id"], usage_purpose="explanation"),),
        corpus_documents=docs,
        receipt_bundle=verified,
        allow_test_only=True,
        expected_corpus_digest=c_digest,
        expected_doc_version=rule["version"],
        usage_purpose="explanation",
    ).knowledge_result.items[0].eligibility
    assert wrong_purpose.reason == "receipt_purpose_mismatch"


def test_canonical_term_receipt_allows_only_isolated_explanation():
    docs = _published_docs("term-denim")
    term = docs[0]
    bundle = _attest_documents(docs)
    verified = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_anchor())
    assert verified.approvals.keys() == {term["doc_id"]}

    explanation = resolve_domain_knowledge(
        _guest_context(), decision_task="term_explanation", domain="garment",
        queries=(KnowledgeQuery(domain="garment", concept="denim", usage_purpose="explanation"),),
        corpus_documents=docs, receipt_bundle=verified, allow_test_only=True,
        expected_corpus_digest=corpus.content_digest(docs), usage_purpose="explanation",
    ).knowledge_result.items[0].eligibility
    assert explanation.eligible is True
    assert explanation.customer_eligible is False
    assert explanation.rankable is False

    ranking = resolve_domain_knowledge(
        _guest_context(), decision_task="term_ranking", domain="garment",
        queries=(KnowledgeQuery(domain="garment", concept="denim", usage_purpose="ranking"),),
        corpus_documents=docs, receipt_bundle=verified, allow_test_only=True,
        expected_corpus_digest=corpus.content_digest(docs), usage_purpose="ranking",
    ).knowledge_result.items[0].eligibility
    assert ranking.eligible is False
    assert ranking.reason == "unsupported_usage"
    assert ranking.rankable is False


def test_alias_receipt_requires_exact_alias_and_approved_canonical_target():
    docs = _published_docs("term-white-sneakers", "alias-white-sneaker")
    index = corpus.build_index(docs)
    alias = next(doc for doc in docs if doc["doc_type"] == "alias")
    assert index["by_canonical"][("term", alias["canonical_id"])]["doc_id"] == "term-white-sneakers"
    bundle = _attest_documents(docs, bundle_id="synthetic-alias")
    verified = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_anchor())
    assert set(verified.approvals) == {"term-white-sneakers", "alias-white-sneaker"}

    resolution = resolve_domain_knowledge(
        _guest_context(), decision_task="alias_explanation", domain="footwear",
        queries=(KnowledgeQuery(domain="footwear", concept="white sneaker", usage_purpose="explanation"),),
        corpus_documents=docs, receipt_bundle=verified, allow_test_only=True,
        expected_corpus_digest=corpus.content_digest(docs), usage_purpose="explanation",
    ).knowledge_result.items[0]
    assert resolution.identity.canonical_id == "white-sneakers"
    assert resolution.identity.alias_used == "white sneaker"
    assert resolution.eligibility.eligible is True
    assert resolution.eligibility.rankable is False
    suitability = resolve_domain_knowledge(
        _guest_context(), decision_task="alias_suitability", domain="footwear",
        queries=(KnowledgeQuery(domain="footwear", concept="white sneaker", usage_purpose="decision_evaluation"),),
        corpus_documents=docs, receipt_bundle=verified, allow_test_only=True,
        expected_corpus_digest=corpus.content_digest(docs), usage_purpose="decision_evaluation",
    ).knowledge_result.items[0].eligibility
    assert suitability.eligible is False
    assert suitability.reason == "unsupported_usage"
    assert suitability.rankable is False

    alias_only_decisions = _descriptive_decisions(
        docs, {"alias-white-sneaker"}, bundle_id="synthetic-alias-only"
    )
    with pytest.raises(ValueError, match="canonical_target_not_approved"):
        attest_approval_bundle(
            alias_only_decisions, documents=docs, trust_anchor=_anchor(), allow_test_only=True
        )


def test_published_relationship_uses_the_same_descriptive_document_contract():
    docs = _published_docs("term-denim", "term-cotton", "rel-denim-made-from-cotton")
    bundle = _attest_documents(docs, bundle_id="synthetic-relationship")
    verified = verify_receipt_bundle_data(bundle, documents=docs, trust_anchor=_anchor())
    assert set(verified.approvals) == {doc["doc_id"] for doc in docs}
    assert all(purpose == "explanation" for purpose in verified.receipt_purposes.values())

    resolution = resolve_domain_knowledge(
        _guest_context(), decision_task="relationship_explanation", domain="garment",
        queries=(KnowledgeQuery(domain="garment", concept="denim", usage_purpose="explanation"),),
        corpus_documents=docs, receipt_bundle=verified, allow_test_only=True,
        expected_corpus_digest=corpus.content_digest(docs), usage_purpose="explanation",
    ).knowledge_result.items[0]
    relation = next(item for item in resolution.relationships if item.doc_id == "rel-denim-made-from-cotton")
    assert relation.endpoints_resolved is True
    assert relation.customer_eligible is False


def test_ambiguous_alias_mapping_fails_closed_at_existing_corpus_boundary():
    docs = _published_docs("term-white-sneakers", "alias-white-sneaker", "term-chelsea-boots")
    alias = next(doc for doc in docs if doc["doc_type"] == "alias")
    conflict = deepcopy(alias)
    conflict["doc_id"] = "alias-white-sneaker-conflict"
    conflict["canonical_id"] = "chelsea-boots"
    docs.append(conflict)
    with pytest.raises(corpus.CorpusError, match="alias collision"):
        corpus.build_index(docs)


@pytest.mark.parametrize("failure", ("version", "source", "reviewer", "usage", "release"))
def test_descriptive_receipts_reject_changed_bindings_and_unauthorized_decisions(failure):
    docs = _published_docs("term-denim")
    decisions = _descriptive_decisions(docs)
    receipt = decisions["receipts"][0]
    if failure == "version":
        receipt["version"] += 1
        expected = "incorrect_document_identity"
    elif failure == "source":
        receipt["usage"]["sources"][0]["reference"] = "changed source"
        expected = "unsupported_usage"
    elif failure == "reviewer":
        receipt["review"]["document"]["reviewer"] = "untrusted-reviewer"
        expected = "untrusted_authority"
    elif failure == "usage":
        receipt["usage"]["actor"] = "untrusted-usage-approver"
        expected = "untrusted_authority"
    else:
        receipt["release"]["actor"] = "usage-approver-b"
        expected = "untrusted_authority"
    with pytest.raises(ValueError, match=expected):
        attest_approval_bundle(
            decisions, documents=docs, trust_anchor=_anchor(), allow_test_only=True
        )


def test_descriptive_stale_and_withdrawn_receipts_fail_closed():
    docs = _published_docs("term-denim")
    decisions = _descriptive_decisions(docs)
    stale = deepcopy(decisions)
    stale["receipts"][0]["review"]["digest"] = "f" * 64
    with pytest.raises(ValueError, match="content_mismatch"):
        attest_approval_bundle(
            stale, documents=docs, trust_anchor=_anchor(), allow_test_only=True
        )

    withdrawn = deepcopy(decisions)
    receipt = withdrawn["receipts"][0]
    receipt["state"] = "withdrawn"
    receipt["withdrawal"] = {
        "actor": "release-owner-c", "withdrawn_at": "2026-12-09T09:00:00Z",
        "reason": "synthetic withdrawal", "approval_event": "evt-release-001",
    }
    signed = attest_approval_bundle(
        withdrawn, documents=docs, trust_anchor=_anchor(), allow_test_only=True
    )
    verified = verify_receipt_bundle_data(signed, documents=docs, trust_anchor=_anchor())
    assert verified.approvals == {}
    assert verified.diagnostics[0].status == "withdrawn"


@pytest.mark.parametrize(
    ("mutate", "anchor", "allow_test_only", "error"),
    [
        (lambda d: d["receipts"][0]["review"]["claims"][0].update(k4_reviewer="unknown"), None, True, "untrusted_authority"),
        (lambda d: d["receipts"][0].pop("usage"), None, True, "malformed_receipt"),
        (lambda d: d["receipts"][0]["release"].update(actor="usage-approver-b"), None, True, "untrusted_authority"),
        (lambda d: d["receipts"][0].update(version=99), None, True, "incorrect_document_identity"),
        (lambda d: d["receipts"][0]["review"]["claims"][0].update(claim_id="wrong"), None, True, "incorrect_claim_identity"),
        (lambda d: d["receipts"][0]["usage"]["sources"].clear(), None, True, "unsupported_usage"),
        (lambda d: d["receipts"][0].update(corpus_digest="f" * 64), None, True, "corpus_digest_mismatch"),
        (lambda d: None, _anchor(test_only=False, allowed_events=None), False, "incomplete_trust_configuration"),
        (lambda d: None, _anchor(), False, "test_only_trust_not_allowed"),
    ],
)
def test_authoring_rejects_missing_or_mismatched_policy_inputs(mutate, anchor, allow_test_only, error):
    docs, rule = _corpus_and_rule()
    decisions = _decisions(docs, rule)
    mutate(decisions)
    with pytest.raises(ValueError, match=error):
        attest_approval_bundle(
            decisions,
            documents=docs,
            trust_anchor=anchor or _anchor(),
            allow_test_only=allow_test_only,
        )


def test_stale_review_and_digest_mismatch_fail_closed():
    docs, rule = _corpus_and_rule()
    decisions = _decisions(docs, rule)
    changed = deepcopy(docs)
    changed[1]["version"] += 1
    with pytest.raises(ValueError, match="corpus_digest_mismatch"):
        attest_approval_bundle(
            decisions, documents=changed, trust_anchor=_anchor(), allow_test_only=True
        )


def test_withdrawal_requires_an_explicit_trusted_withdrawer():
    docs, rule = _corpus_and_rule()
    decisions = _decisions(docs, rule)
    receipt = decisions["receipts"][0]
    receipt.update(state="withdrawn")
    receipt["withdrawal"] = {
        "actor": "release-owner-c",
        "withdrawn_at": "2026-12-09T09:00:00Z",
        "reason": "synthetic withdrawal fixture",
        "approval_event": "evt-release-001",
    }
    with pytest.raises(ValueError, match="missing_withdrawer_authority"):
        attest_approval_bundle(
            decisions,
            documents=docs,
            trust_anchor=_anchor(trusted_withdrawers=frozenset()),
            allow_test_only=True,
        )
