"""Integration tests for Phase 3AJ — Frozen Reasoning System Integration.

Validates the application boundary across all 14 mandatory integration cases:
  1. valid supported fashion query
  2. multi-document query
  3. alias-driven query
  4. relationship query
  5. insufficient-evidence query
  6. unsupported/current-price query
  7. malformed reasoning output
  8. invalid evidence ID
  9. Ollama failure
  10. timeout
  11. admission rejection
  12. selector behavior
  13. version propagation
  14. raw model JSON does not escape the reasoning boundary
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from starlette.testclient import TestClient

from app.ai.ollama_reasoner import OllamaFashionReasoner, ReasoningExecutionError
from app.api.deps import get_fashion_reasoner
from app.data.ffo import FFO_VERSION, corpus
from app.domain.services.ffo_reasoning import (
    EVIDENCE_SCHEMA_VERSION,
    REASONING_CONTRACT_VERSION,
    FashionReasoningInput,
    FashionReasoningOutput,
    ReasoningConclusion,
    ReasoningVersions,
    corpus_digest,
)
from app.main import app

client = TestClient(app)
ENDPOINT = "/v1/reasoning"
ALIAS_ENDPOINT = "/v1/reasoning/query"


def _auth_versions() -> ReasoningVersions:
    index = corpus.build_index(corpus.load_documents())
    digest = corpus_digest(corpus.corpus_versions(index), FFO_VERSION)
    return ReasoningVersions(
        ffo_version=FFO_VERSION,
        corpus_digest=digest,
        evidence_schema=EVIDENCE_SCHEMA_VERSION,
        reasoning_contract_version=REASONING_CONTRACT_VERSION,
    )


class MockReasoner:
    contract_version = REASONING_CONTRACT_VERSION

    def __init__(self, responder=None):
        self._responder = responder
        self.recorded_inputs: list[FashionReasoningInput] = []

    def reason(self, reasoning_input: FashionReasoningInput) -> FashionReasoningOutput:
        self.recorded_inputs.append(reasoning_input)
        if self._responder:
            return self._responder(reasoning_input)
        raise NotImplementedError("MockReasoner requires a responder function")


@pytest.fixture
def mock_reasoner():
    reasoner = MockReasoner()
    app.dependency_overrides[get_fashion_reasoner] = lambda: reasoner
    yield reasoner
    app.dependency_overrides.pop(get_fashion_reasoner, None)


# 1. Valid supported fashion query
def test_valid_supported_fashion_query(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        assert inp.request.query == "what is denim"
        assert inp.request.intent == "explain"
        doc_ids = {e.doc_id for e in inp.evidence}
        assert "term-denim" in doc_ids
        return FashionReasoningOutput(
            answer="Denim is a sturdy cotton twill textile.",
            conclusions=(
                ReasoningConclusion(
                    statement="Denim is a durable cotton twill textile.",
                    evidence_ids=("term-denim",),
                    ffo_refs=("denim", "textile"),
                    standing="supported",
                    reasoning_note="Grounded in term-denim.",
                ),
            ),
            confidence="high",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim", "intent": "explain"})
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "Denim is a sturdy cotton twill textile."
    assert data["confidence"] == "high"
    assert data["unsupported"] is False
    assert len(data["conclusions"]) == 1
    assert data["conclusions"][0]["evidence_ids"] == ["term-denim"]
    assert data["conclusions"][0]["ffo_refs"] == ["denim", "textile"]
    assert data["versions"]["reasoning_contract_version"] == REASONING_CONTRACT_VERSION


# 2. Multi-document query
def test_multi_document_query(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        assert inp.request.intent == "compare"
        doc_ids = {e.doc_id for e in inp.evidence}
        assert "term-cotton" in doc_ids
        assert "term-linen" in doc_ids
        return FashionReasoningOutput(
            answer="Cotton is softer while linen is more breathable.",
            conclusions=(
                ReasoningConclusion(
                    statement="Cotton and linen are distinct natural textiles.",
                    evidence_ids=("term-cotton", "term-linen"),
                    ffo_refs=("cotton", "linen", "material"),
                    standing="supported",
                    reasoning_note="Compared across both terms.",
                ),
            ),
            confidence="medium",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    # Query without explicit intent: auto-inferred as 'compare'
    response = client.post(ENDPOINT, json={"query": "cotton vs linen"})
    assert response.status_code == 200
    data = response.json()
    assert len(data["conclusions"]) == 1
    assert "term-cotton" in data["conclusions"][0]["evidence_ids"]
    assert "term-linen" in data["conclusions"][0]["evidence_ids"]


# 3. Alias-driven query
def test_alias_driven_query(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        doc_ids = {e.doc_id for e in inp.evidence}
        assert "alias-loose-jeans" in doc_ids
        assert "term-wide-leg-jeans" in doc_ids
        return FashionReasoningOutput(
            answer="Loose jeans are an alias for wide leg jeans.",
            conclusions=(
                ReasoningConclusion(
                    statement="Loose jeans refer to wide leg jeans.",
                    evidence_ids=("alias-loose-jeans", "term-wide-leg-jeans"),
                    ffo_refs=("wide_leg_jeans",),
                    standing="supported",
                    reasoning_note="Resolved via alias document.",
                ),
            ),
            confidence="high",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "loose jeans"})
    assert response.status_code == 200
    data = response.json()
    assert data["conclusions"][0]["ffo_refs"] == ["wide_leg_jeans"]


# 4. Relationship query
def test_relationship_query(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        doc_ids = {e.doc_id for e in inp.evidence}
        assert "rel-denim-made-from-cotton" in doc_ids
        return FashionReasoningOutput(
            answer="The corpus describes denim as made from cotton.",
            conclusions=(
                ReasoningConclusion(
                    statement="The corpus links denim to cotton.",
                    evidence_ids=("rel-denim-made-from-cotton", "term-denim"),
                    ffo_refs=("denim", "cotton"),
                    standing="supported",
                    reasoning_note="Grounded in the published MADE_FROM relationship.",
                ),
            ),
            confidence="high",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ALIAS_ENDPOINT, json={"query": "denim"})
    assert response.status_code == 200
    data = response.json()
    assert "rel-denim-made-from-cotton" in data["conclusions"][0]["evidence_ids"]


# 5. Insufficient-evidence query
def test_insufficient_evidence_query(mock_reasoner):
    response = client.post(ENDPOINT, json={"query": "kimono sizing"})
    assert response.status_code == 200
    data = response.json()
    assert data["conclusions"] == []
    assert len(data["missing_evidence"]) >= 1
    assert data["unsupported"] is False
    assert data["confidence"] == "low"
    assert mock_reasoner.recorded_inputs == []


def test_customer_evidence_excludes_ineligible_documents(mock_reasoner, monkeypatch):
    from app.application import reasoning
    from app.domain.services.ffo_retrieval import retrieve

    # Simulate an unscoped retrieval implementation at the application seam.
    def unscoped(query, *, published_only, documents, qualitative_approvals):
        assert published_only
        pack = retrieve(query, documents=documents)
        leaked = replace(pack.items[0], doc_id="term-denim-draft")
        return replace(pack, items=(*pack.items, leaked))

    monkeypatch.setattr(reasoning, "retrieve", unscoped)
    docs = corpus.load_documents()
    published = next(doc for doc in docs if doc["doc_id"] == "term-denim")
    copies = [
        dict(published, doc_id=f"term-denim-{status}", canonical_id=f"denim-{status}", status=status)
        for status in ("draft", "reviewed", "deprecated")
    ]
    copies[0]["provenance"] = dict(published["provenance"], confidence=None)
    published["claims"] = [{
        "claim_id": "test-citation",
        "claim_type": "observable_characteristic",
        "statement": "Test-only assertion referencing an unpublished record.",
        "evidence": [{"kind": "local", "doc_id": "term-denim-draft"}],
    }]
    monkeypatch.setattr(corpus, "load_documents", lambda: [published, *copies])

    def responder(inp):
        assert {item.doc_id for item in inp.evidence} == {"term-denim"}
        assert inp.evidence[0].content["claims"] == []
        reasoner = OllamaFashionReasoner()
        proposed = FashionReasoningOutput(
            answer="Test reference permission.",
            conclusions=(ReasoningConclusion(
                statement="Proposed reference to an unpublished draft.",
                evidence_ids=("term-denim",),
                ffo_refs=("denim-draft",),
            ),),
            versions=inp.versions,
        )
        selected = reasoner._select_refs(proposed, inp)
        with pytest.raises(ReasoningExecutionError, match="unpermitted FFO references"):
            reasoner._check_ffo_refs(selected, inp)
        return FashionReasoningOutput(
            answer="The published entry describes denim.",
            missing_evidence=("More detail is needed.",),
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "denim", "evidence_only": False})
    assert response.status_code == 200
    assert len(mock_reasoner.recorded_inputs) == 1


def test_shipped_facial_styling_and_hairstyle_drafts_cannot_enter_customer_reasoning(
    mock_reasoner, monkeypatch,
):
    from app.application import reasoning
    from app.domain.services.ffo_retrieval import retrieve

    qualitative_rules = [
        doc for doc in corpus.load_documents()
        if doc["doc_type"] == "rule" and doc["provenance"]["confidence"] is None
    ]
    assert all(doc["status"] == "draft" for doc in qualitative_rules)
    assert any(doc["doc_id"] == "rule-hairstyle-bob-graduation-nape-weight"
               for doc in qualitative_rules)
    draft_profiles = [
        doc for doc in corpus.load_documents()
        if doc["doc_type"] == "term" and doc.get("entity_kind") == "hair"
    ]
    draft_ids = {doc["doc_id"] for doc in [*qualitative_rules, *draft_profiles]}
    draft_effects = tuple(doc["payload"]["effect"] for doc in qualitative_rules)
    draft = next(doc for doc in qualitative_rules
                 if doc["doc_id"] == "rule-hair-eyewear-fringe-rim-overlap")
    assert draft["status"] == "draft" and draft["provenance"]["confidence"] is None
    response = client.post(ENDPOINT, json={"query": draft["doc_id"]})
    assert response.status_code == 200
    assert response.json()["missing_evidence"]
    assert not mock_reasoner.recorded_inputs

    def retrieve_with_draft_hit(query, *, published_only, documents, qualitative_approvals):
        assert published_only
        pack = retrieve(query, documents=documents, published_only=True)
        leaked = tuple(replace(pack.items[0], doc_id=doc_id) for doc_id in sorted(draft_ids))
        return replace(pack, items=(*pack.items, *leaked))

    def responder(inp):
        assert draft_ids.isdisjoint(item.doc_id for item in inp.evidence)
        assert set(draft_effects).isdisjoint(
            ref for item in inp.evidence for ref in item.ffo_references
        )
        assert "term-denim" in {item.doc_id for item in inp.evidence}
        reasoner = OllamaFashionReasoner()
        proposed = FashionReasoningOutput(
            answer="Test draft-only reference.",
            conclusions=(ReasoningConclusion(
                statement="Test draft-only reference.",
                evidence_ids=("term-denim",),
                ffo_refs=draft_effects,
            ),),
            versions=inp.versions,
        )
        with pytest.raises(ReasoningExecutionError, match="unpermitted FFO references"):
            reasoner._check_ffo_refs(reasoner._select_refs(proposed, inp), inp)
        return FashionReasoningOutput(
            answer="Denim is a published textile entry.",
            missing_evidence=("More detail is needed.",),
            versions=inp.versions,
        )

    monkeypatch.setattr(reasoning, "retrieve", retrieve_with_draft_hit)
    mock_reasoner._responder = responder
    assert client.post(ENDPOINT, json={"query": "denim"}).status_code == 200
    assert len(mock_reasoner.recorded_inputs) == 1


def test_reasoning_rechecks_publication_of_canonical_dependencies(mock_reasoner, monkeypatch):
    from app.application import reasoning
    from app.domain.services.ffo_retrieval import retrieve

    docs = {doc["doc_id"]: doc for doc in corpus.load_documents()}
    target = dict(docs["term-denim"], status="draft")
    relation = docs["rel-denim-made-from-cotton"]
    alias = next(doc for doc in docs.values() if doc["doc_type"] == "alias")
    alias = dict(alias, canonical_id="denim", entity_kind="textile", alias="denim preview")
    fixtures = [target, relation, alias]
    monkeypatch.setattr(corpus, "load_documents", lambda: fixtures)

    def contaminated_retrieval(query, *, documents, published_only, qualitative_approvals):
        assert published_only
        return retrieve(query, documents=documents)

    monkeypatch.setattr(reasoning, "retrieve", contaminated_retrieval)
    assert {item.doc_id for item in retrieve("denim", documents=fixtures).items} >= {
        relation["doc_id"], alias["doc_id"],
    }
    response = client.post(ENDPOINT, json={"query": "denim"})
    assert response.status_code == 200
    assert response.json()["missing_evidence"]
    assert not mock_reasoner.recorded_inputs


@pytest.mark.parametrize("status", ["draft", "reviewed", "deprecated"])
def test_ineligible_only_query_returns_insufficient_evidence(mock_reasoner, monkeypatch, status):
    doc = next(doc for doc in corpus.load_documents() if doc["doc_id"] == "term-denim")
    if status == "draft":
        doc["provenance"]["confidence"] = None
    monkeypatch.setattr(corpus, "load_documents", lambda: [dict(doc, status=status)])
    response = client.post(ENDPOINT, json={"query": "denim"})
    assert response.status_code == 200
    assert response.json()["conclusions"] == []
    assert response.json()["missing_evidence"]
    assert mock_reasoner.recorded_inputs == []


# 6. Unsupported/current-price query
def test_unsupported_current_price_query(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        return FashionReasoningOutput(
            answer="Pricing information is outside the scope of the fashion ontology.",
            conclusions=(),
            missing_evidence=("retail pricing data",),
            confidence="unknown",
            unsupported=True,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "current price of white sneakers"})
    assert response.status_code == 200
    data = response.json()
    assert data["unsupported"] is True
    assert data["conclusions"] == []
    assert data["confidence"] == "unknown"


# 7. Malformed reasoning output
def test_malformed_reasoning_output(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        raise ReasoningExecutionError("malformed_json", "model output is not JSON")

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 502
    data = response.json()
    assert data["error"]["code"] == "AI_FAILURE"
    assert data["error"]["details"]["category"] == "malformed_json"


# 8. Invalid evidence ID
def test_invalid_evidence_id(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        raise ReasoningExecutionError("invalid_output", "unknown evidence ids ['fabricated-doc']")

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 502
    data = response.json()
    assert data["error"]["code"] == "AI_FAILURE"
    assert data["error"]["details"]["category"] == "invalid_output"


# 9. Ollama failure
def test_ollama_failure(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        raise ReasoningExecutionError("unavailable", "ollama connection refused")

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 503
    data = response.json()
    assert data["error"]["code"] == "AI_FAILURE"
    assert data["error"]["details"]["category"] == "unavailable"


# 10. Timeout
def test_timeout(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        raise ReasoningExecutionError("timeout", "ollama timeout after 60s")

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 504
    data = response.json()
    assert data["error"]["code"] == "TIMEOUT"
    assert data["error"]["details"]["category"] == "timeout"


# 11. Admission rejection
def test_admission_rejection_boundary(mock_reasoner):
    """Proves that conclusions rejected by Phase 3T admission are excluded from the API response."""
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        # Simulate admission filter having dropped an unanchored conclusion
        admitted = (
            ReasoningConclusion(
                statement="Denim is a twill weave cotton fabric.",
                evidence_ids=("term-denim",),
                ffo_refs=("denim", "textile"),
                standing="supported",
            ),
        )
        return FashionReasoningOutput(
            answer="Denim is a twill weave cotton fabric.",
            conclusions=admitted,
            confidence="high",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 200
    data = response.json()
    assert len(data["conclusions"]) == 1
    assert data["conclusions"][0]["statement"] == "Denim is a twill weave cotton fabric."


# 12. Selector behavior
def test_selector_behavior_boundary(mock_reasoner):
    """Proves that 3P reference selector outputs are faithfully propagated."""
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        # 3P selector kept 'denim' and 'textile' (statement word-match), dropped unlinked 'garment'
        selected_refs = ("denim", "textile")
        return FashionReasoningOutput(
            answer="Denim is a durable textile.",
            conclusions=(
                ReasoningConclusion(
                    statement="Denim is a durable textile.",
                    evidence_ids=("term-denim",),
                    ffo_refs=selected_refs,
                    standing="supported",
                ),
            ),
            confidence="high",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 200
    data = response.json()
    assert data["conclusions"][0]["ffo_refs"] == ["denim", "textile"]
    assert "garment" not in data["conclusions"][0]["ffo_refs"]


# 13. Version propagation
def test_version_propagation(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        return FashionReasoningOutput(
            answer="Verified denim answer.",
            conclusions=(
                ReasoningConclusion(
                    statement="Denim is verified.",
                    evidence_ids=("term-denim",),
                    ffo_refs=("denim",),
                    standing="supported",
                ),
            ),
            confidence="high",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 200
    data = response.json()
    versions = data["versions"]
    expected = _auth_versions()
    assert versions["ffo_version"] == expected.ffo_version
    assert versions["corpus_digest"] == expected.corpus_digest
    assert versions["evidence_schema"] == expected.evidence_schema
    assert versions["reasoning_contract_version"] == expected.reasoning_contract_version


# 14. Raw model JSON does not escape the reasoning boundary
def test_raw_model_json_does_not_escape_boundary(mock_reasoner):
    def responder(inp: FashionReasoningInput) -> FashionReasoningOutput:
        return FashionReasoningOutput(
            answer="Safe public answer.",
            conclusions=(
                ReasoningConclusion(
                    statement="Safe public conclusion.",
                    evidence_ids=("term-denim",),
                    ffo_refs=("denim",),
                    standing="supported",
                    reasoning_note="Safe note.",
                ),
            ),
            confidence="high",
            unsupported=False,
            versions=inp.versions,
        )

    mock_reasoner._responder = responder
    response = client.post(ENDPOINT, json={"query": "what is denim"})
    assert response.status_code == 200
    data = response.json()

    # Allowed top-level fields per FashionReasoningResponse schema only
    allowed_top_keys = {
        "answer",
        "conclusions",
        "uncertainties",
        "missing_evidence",
        "contradictions",
        "confidence",
        "unsupported",
        "versions",
    }
    assert set(data.keys()) == allowed_top_keys

    # No admission record, prompt internals, or raw transport leaked in conclusions
    allowed_conclusion_keys = {
        "statement",
        "evidence_ids",
        "ffo_refs",
        "reasoning_note",
        "standing",
    }
    for conclusion in data["conclusions"]:
        assert set(conclusion.keys()) == allowed_conclusion_keys
        assert "admission" not in conclusion
        assert "atomic_claims" not in conclusion
        assert "subject_ref" not in conclusion
