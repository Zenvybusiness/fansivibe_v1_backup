"""Fixture-only approvals for the rule publication compatibility pilot."""

from copy import deepcopy
from dataclasses import replace

import pytest

from app.ai.ollama_reasoner import OllamaFashionReasoner, ReasoningExecutionError
from app.ai.reasoning_prompt import serialize_evidence_item
from app.application.reasoning import ReasonFashionQuery, build_case_input
from app.data.ffo import corpus
from app.domain.services.ffo_reasoning import (
    REASONING_CONTRACT_VERSION,
    FashionReasoningOutput,
    ReasoningConclusion,
    ReasoningContractError,
    ReasoningEvidence,
    validate_input,
)
from app.domain.services.ffo_retrieval import retrieve
from app.domain.services.ffo_semantic import build_semantic_index, doc_text, hybrid_retrieve, semantic_search
from tests.test_ffo_semantic import FakeProvider


@pytest.fixture
def pilot():
    source = next(doc for doc in corpus.load_documents() if doc["doc_id"] == "term-denim")
    source["provenance"]["confidence"] = 0
    rule = {
        "doc_id": "rule-synthetic-denim-fold",
        "doc_type": "rule",
        "status": "published",
        "version": 2,
        "language": "en",
        "provenance": {"source": "Synthetic fixture", "source_type": "INFERRED", "confidence": None},
        "payload": {"when": {"fabric": "denim"}, "effect": "Visible denim fold"},
        "claims": [{
            "claim_id": "fold",
            "claim_type": "observable_characteristic",
            "statement": "Visible denim fold",
            "support": "supported",
            "evidence": [
                {"kind": "local", "doc_id": "term-denim"},
                {"kind": "external", "reference": "https://example.invalid/fixture", "locator": "Figure A"},
            ],
            "applicability": {"scope": "Visible fold geometry", "conditions": {"fabric": "denim"}},
            "limitations": ["Lighting can obscure the fold."],
            "review": {"reviewer": "Synthetic reviewer", "document_version": 2,
                       "reviewed_at": "2026-12-04T00:00:00Z"},
        }],
    }
    docs = [source, rule]
    return docs, rule, _approve(docs, rule)


def _approve(docs, rule):
    by_id = {doc["doc_id"]: doc for doc in docs}
    digest = corpus.qualitative_rule_digest(rule, by_id)
    return {rule["doc_id"]: corpus.QualitativeRuleApproval(
        review_digest=digest,
        usage_digest=digest,
        release_digest=corpus.qualitative_rule_digest(rule, by_id, release=True),
    )}


def test_reviewed_limited_and_deprecated_qualitative_rules_are_unranked(pilot):
    docs, rule, _ = pilot
    for status in ("draft", "reviewed", "published", "deprecated"):
        rule["status"] = status
        rule["claims"][0]["support"] = "limited"
        approvals = _approve(docs, rule)
        by_id = corpus.build_index(docs)["by_id"]
        assert corpus.qualitative_rule_reviewed(rule, by_id, approvals[rule["doc_id"]]) == (
            status != "draft"
        )
        assert not corpus.is_rankable(rule, by_id, approvals)


@pytest.mark.parametrize("change", [
    "no_review", "stale_revision", "statement", "effect", "evidence", "conditions",
    "limits", "source_body", "source_unpublished", "missing_usage", "missing_release",
])
def test_invalid_approval_or_changed_content_is_unranked(pilot, change):
    docs, rule, approvals = pilot
    claim = rule["claims"][0]
    if change == "no_review":
        del claim["review"]
    elif change == "stale_revision":
        rule["version"] += 1
    elif change == "statement":
        claim["statement"] = rule["payload"]["effect"] = "Different denim fold"
    elif change == "effect":
        rule["payload"]["effect"] = "Different denim fold"
    elif change == "evidence":
        claim["evidence"][1]["locator"] = "Figure B"
    elif change == "conditions":
        rule["payload"]["when"]["view"] = "side"
        claim["applicability"]["conditions"]["view"] = "side"
    elif change == "limits":
        claim["limitations"] = ["Different limitation."]
    elif change == "source_body":
        docs[0]["provenance"]["source"] = "Changed at the same version"
    elif change == "source_unpublished":
        docs[0]["status"] = "draft"
    elif change == "missing_usage":
        approvals[rule["doc_id"]] = replace(approvals[rule["doc_id"]], usage_digest="")
    elif change == "missing_release":
        approvals[rule["doc_id"]] = replace(approvals[rule["doc_id"]], release_digest=None)

    assert rule["doc_id"] not in {
        item.doc_id for item in retrieve("denim", documents=docs, published_only=True,
                                         qualitative_approvals=approvals).items
    }


def test_mixed_retrieval_fresh_prebuilt_and_fallback(pilot):
    docs, rule, approvals = pilot
    provider = FakeProvider({**{doc_text(doc): [1, 0, 0] for doc in docs}, "denim": [1, 0, 0]})
    ordinary = build_semantic_index(docs, provider)
    assert rule["doc_id"] not in ordinary.entries
    approved = build_semantic_index(docs, provider, qualitative_approvals=approvals)
    assert semantic_search("denim", approved, provider) == [(rule["doc_id"], 1.0), ("term-denim", 1.0)]
    for options in ({"provider": provider}, {"provider": provider, "index": approved},
                    {"provider": FakeProvider(fail_on=("denim",))}, {}):
        pack = hybrid_retrieve(
            "denim", documents=docs, published_only=True, qualitative_approvals=approvals,
            **options,
        )
        assert [(item.doc_id, item.confidence) for item in pack.items] == [
            ("term-denim", 0.0), (rule["doc_id"], None),
        ]
        assert ReasoningEvidence.from_hybrid(pack.items[1]).confidence is None
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve("denim", documents=docs, index=ordinary, provider=provider,
                        published_only=True, qualitative_approvals=approvals)
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve("denim", documents=docs, index=approved, provider=provider,
                        published_only=True)


def test_qualitative_parse_prompt_and_final_reference_admission(pilot, monkeypatch):
    from app.application import reasoning

    docs, rule, approvals = pilot
    case = {"query": "denim", "expected_intent": "explain"}
    raw = build_case_input(case, documents=docs, qualitative_approvals=approvals)
    evidence = validate_input(raw).evidence[1]
    assert evidence.confidence is None and evidence.to_dict()["provenance"]["confidence"] is None
    prompt = serialize_evidence_item(evidence)
    for expected in ("Numerical provenance confidence: unassessed", "observable_characteristic",
                     '"support": "supported"', '"fabric": "denim"', "Figure A",
                     "Lighting can obscure the fold."):
        assert expected in prompt
    omitted = deepcopy(raw)
    del omitted["evidence"][1]["provenance"]["confidence"]
    with pytest.raises(ReasoningContractError, match="confidence.*required"):
        validate_input(omitted)

    effect = rule["payload"]["effect"]
    conclusion = ReasoningConclusion(statement=effect, evidence_ids=(rule["doc_id"],),
                                     ffo_refs=(effect,))
    adapter = OllamaFashionReasoner()

    class MockReasoner:
        contract_version = REASONING_CONTRACT_VERSION

        def reason(self, reasoning_input):
            proposed = FashionReasoningOutput(answer=effect, conclusions=(conclusion,),
                                              versions=reasoning_input.versions)
            records = [{"subject_ref": effect, "atomic_claims": [
                {"statement": effect, "cited_doc_ids": [rule["doc_id"]]},
            ]}]
            allowed = any(item.doc_id == rule["doc_id"] for item in reasoning_input.evidence)
            admitted, _ = adapter._apply_admission(proposed, reasoning_input, records)
            if allowed:
                selected = adapter._select_refs(admitted, reasoning_input)
                adapter._check_ffo_refs(selected, reasoning_input)
                assert selected.conclusions == (conclusion,)
                return selected
            assert not admitted.conclusions
            with pytest.raises(ReasoningExecutionError, match="unpermitted FFO references"):
                adapter._check_ffo_refs(proposed, reasoning_input)
            return admitted

    with_approval = ReasonFashionQuery(reasoner=MockReasoner(), corpus_documents=docs,
                                       qualitative_approvals=approvals)
    assert with_approval(query="denim").conclusions == (conclusion,)

    def stale_retrieval(query, *, documents, published_only, qualitative_approvals):
        # Simulate an approved retrieval hit reaching assembly after approval is lost.
        return retrieve(query, documents=documents, published_only=published_only,
                        qualitative_approvals=approvals)

    monkeypatch.setattr(reasoning, "retrieve", stale_retrieval)
    without = ReasonFashionQuery(reasoner=MockReasoner(), corpus_documents=docs)
    assert not without(query="denim").conclusions
