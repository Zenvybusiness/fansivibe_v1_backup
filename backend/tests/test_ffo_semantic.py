"""Phase 2D tests — semantic + hybrid retrieval with fake embeddings.

No model downloads, no network, no database, no user data. The fake
provider serves controlled vectors; every ordering assertion is exact.
"""

from __future__ import annotations

import pytest

from app.data.ffo import FFO_VERSION, corpus
from app.domain.ports.embeddings import EmbeddingError
from app.domain.services.ffo_retrieval import retrieve
from app.domain.services.ffo_semantic import (
    build_semantic_index,
    doc_text,
    hybrid_retrieve,
    semantic_search,
)


K8A2_RULES = {
    "rule-grooming-growth-requirements",
    "rule-grooming-growth-uncertainty",
    "rule-grooming-facial-visual-effects",
}
K8A3_RULES = {
    "rule-grooming-maintenance-routine",
    "rule-grooming-trim-technique-and-tools",
    "rule-grooming-maintenance-practicality",
    "rule-grooming-transformations",
    "rule-grooming-constrained-alternatives",
}


class FakeProvider:
    """Controlled test double: exact-text vector map, zero default (skipped)."""

    model_id = "fake-test"
    model_version = "v0"

    def __init__(self, vectors=None, fail_on=()):
        self.vectors = dict(vectors or {})
        self.fail_on = set(fail_on)
        self.calls = []

    def embed_text(self, text):
        self.calls.append(text)
        if text in self.fail_on:
            raise EmbeddingError("provider down")
        return list(self.vectors.get(text, [0.0, 0.0, 0.0]))

    def embed_texts(self, texts):
        return [self.embed_text(text) for text in texts]


def _docs():
    return corpus.load_documents()


def _by_id(doc_id):
    return next(d for d in _docs() if d["doc_id"] == doc_id)


def test_new_draft_profiles_do_not_embed_and_invalidate_the_previous_snapshot():
    docs = _docs()
    profiles = [d for d in docs if d["doc_type"] == "term" and d.get("entity_kind") == "hair"]
    profile_ids = {d["doc_id"] for d in profiles}
    assert {
        "term-hair-textured-quiff",
        "term-hair-classic-pompadour",
        "term-hair-french-crop",
        "term-hair-graduated-bob",
        "term-hair-cornrows",
        "term-hair-two-strand-twists",
        "term-hair-ponytail",
    } <= profile_ids
    provider = FakeProvider()
    previous = build_semantic_index([d for d in docs if d["doc_id"] not in profile_ids], provider)
    provider.calls.clear()
    internal = build_semantic_index(docs, provider)
    assert profile_ids.isdisjoint(internal.entries)
    assert {doc_text(d) for d in profiles}.isdisjoint(provider.calls)
    pack = hybrid_retrieve("ponytail", documents=docs, provider=provider, published_only=True)
    assert profile_ids.isdisjoint(item.doc_id for item in pack.items)
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve("ponytail", documents=docs, provider=provider, index=previous, published_only=True)


def test_customer_hybrid_excludes_published_edges_with_unpublished_dependencies():
    term = _by_id("term-denim")
    cotton = _by_id("term-cotton")
    relation = _by_id("rel-denim-made-from-cotton")
    alias = next(doc for doc in _docs() if doc["doc_type"] == "alias")
    alias = dict(alias, canonical_id="denim", entity_kind="textile", alias="denim preview")
    docs = [dict(term, status="draft"), cotton, relation, alias]
    blocked = {term["doc_id"], relation["doc_id"], alias["doc_id"]}
    provider = FakeProvider({
        **{doc_text(doc): [1.0, 0.0, 0.0] for doc in docs},
        "cotton": [1.0, 0.0, 0.0],
    })
    legacy_index = build_semantic_index(docs, provider)
    assert blocked <= set(legacy_index.entries)
    provider.calls.clear()
    lexical = retrieve("denim", documents=docs, published_only=True)
    assert blocked.isdisjoint(item.doc_id for item in lexical.items)
    fresh = hybrid_retrieve("cotton", documents=docs, provider=provider, published_only=True)
    assert blocked.isdisjoint(item.doc_id for item in fresh.items)
    assert {doc_text(doc) for doc in docs if doc["doc_id"] in blocked}.isdisjoint(provider.calls)
    prebuilt = hybrid_retrieve(
        "cotton", documents=docs, provider=provider, index=legacy_index, published_only=True,
    )
    assert blocked.isdisjoint(item.doc_id for item in prebuilt.items)


def test_shipped_facial_styling_and_hairstyle_drafts_are_inspectable_but_unranked(monkeypatch):
    from app.domain import style_preferences
    from app.infrastructure.external.knowledge import CatalogKnowledgeSource

    expected_ids = {
        "rule-hair-crown-side-volume",
        "rule-hair-fringe-brow-coverage",
        "rule-eyewear-rim-geometry",
        "rule-eyewear-dispensing-fit",
        "rule-beard-volume-placement",
        "rule-beard-edge-boundaries",
        "rule-hair-beard-sideburn-transition",
        "rule-hair-face-framing-layer-endpoint",
        "rule-hair-part-placement",
        "rule-eyewear-rim-prominence",
        "rule-eyewear-visible-bridge-lines",
        "rule-beard-moustache-lip-edge",
        "rule-hair-eyewear-fringe-rim-overlap",
        "rule-neckline-contrast-below-jaw",
        "rule-grooming-growth-requirements",
        "rule-grooming-growth-uncertainty",
        "rule-grooming-facial-visual-effects",
        "rule-grooming-maintenance-routine",
        "rule-grooming-trim-technique-and-tools",
        "rule-grooming-maintenance-practicality",
        "rule-grooming-transformations",
        "rule-grooming-constrained-alternatives",
        "rule-general-grooming-appearance-and-objectives",
        "rule-general-grooming-brows",
        "rule-general-grooming-sideburns",
        "rule-general-grooming-facial-and-neck-boundaries",
        "rule-general-grooming-skin-comfort",
        "rule-general-grooming-combined-appearance",
        "rule-general-grooming-practice-face-and-neck",
        "rule-general-grooming-practice-brows-and-sideburns",
        "rule-general-grooming-practice-tools",
        "rule-general-grooming-practice-products-and-comfort",
        "rule-general-grooming-practice-routines-and-constraints",
        "rule-hairstyle-short-buzz-crew-construction",
        "rule-hairstyle-short-caesar-fringe",
        "rule-hairstyle-crop-textured-top-construction",
        "rule-hairstyle-lifted-quiff-construction",
        "rule-hairstyle-lifted-pompadour-construction",
        "rule-hairstyle-parted-curtain-fringe-construction",
        "rule-hairstyle-swept-back-finish-construction",
        "rule-hairstyle-natural-texture-dry-shape",
        "rule-hairstyle-natural-sculpted-tapered-afro",
        "rule-hairstyle-short-textured-pixie-variation",
        "rule-hairstyle-bob-lob-perimeter-variation",
        "rule-hairstyle-layered-shag-and-long-perimeter",
        "rule-hairstyle-braided-cornrow-feed-in",
        "rule-hairstyle-twists-and-starter-loc-distinction",
        "rule-hairstyle-brush-cut-upright-top",
        "rule-hairstyle-short-crown-whorl-assessment",
        "rule-hairstyle-french-crop-caesar-differentiation",
        "rule-hairstyle-natural-wave-curl-drying-arrangement",
        "rule-hairstyle-natural-rounded-curly-layer-layout",
        "rule-hairstyle-natural-rounded-afro-perimeter-choice",
        "rule-hairstyle-pixie-connected-head-following-profile",
        "rule-hairstyle-pixie-long-fringe-sweep-and-ear",
        "rule-hairstyle-pixie-growout-bixie-nape-bulk",
        "rule-hairstyle-bob-graduation-nape-weight",
        "rule-hairstyle-bob-angle-versus-side-asymmetry",
        "rule-hairstyle-bob-lob-curly-dry-endpoint",
        "rule-hairstyle-braid-individual-parting-grid",
        "rule-hairstyle-braid-knotless-first-feed",
        "rule-hairstyle-braid-cornrow-path-and-tail",
        "rule-hairstyle-braid-french-dutch-crossing",
        "rule-hairstyle-braid-extension-care-and-takedown",
        "rule-hairstyle-twist-row-versus-free-hanging",
        "rule-hairstyle-twist-passion-extension-base",
        "rule-hairstyle-loc-starter-method-and-grid",
        "rule-hairstyle-loc-maintenance-arrangement-and-removal",
        "rule-hairstyle-ponytail-anchor-and-regional-reach",
        "rule-hairstyle-bun-wrap-twist-and-loop-anchors",
        "rule-hairstyle-updo-section-pins-and-partial-finish",
        "rule-hairstyle-feasibility-regional-dry-reach-and-section-volume",
        "rule-hairstyle-feasibility-daily-direction-reset-and-lift",
        "rule-hairstyle-feasibility-product-function-and-restyling",
        "rule-hairstyle-feasibility-drying-tools-and-heat-budget",
        "rule-hairstyle-feasibility-texture-aware-cleansing-and-refresh",
        "rule-hairstyle-feasibility-outline-transition-and-top-upkeep",
        "rule-hairstyle-feasibility-dry-fringe-perimeter-and-layer-upkeep",
        "rule-hairstyle-feasibility-humidity-and-activity-finish-check",
        "rule-hairstyle-feasibility-installed-style-work-and-wear-cycle",
        "rule-hairstyle-feasibility-reversible-anchor-and-restyling-plan",
        "rule-hairstyle-transformation-short-top-retention-and-side-reconnection",
        "rule-hairstyle-transformation-crop-to-quiff-to-backward-lift",
        "rule-hairstyle-transformation-part-to-sweep-without-cutting",
        "rule-hairstyle-transformation-natural-outline-volume-before-cutting",
        "rule-hairstyle-transformation-pixie-front-retention-to-bixie-or-bob",
        "rule-hairstyle-transformation-bob-to-lob-and-perimeter-preserving-layers",
        "rule-hairstyle-transformation-shag-and-long-layers-face-frame-choice",
        "rule-hairstyle-transformation-loose-hair-to-braids-or-removable-twists",
        "rule-hairstyle-transformation-temporary-twist-or-loc-commitment",
        "rule-hairstyle-transformation-partial-up-to-whole-anchor-or-bun",
        "rule-hairstyle-layered-medium-shag-crown-fringe-join",
        "rule-hairstyle-layered-long-front-guide-overdirection",
        "rule-hairstyle-layered-fine-perimeter-and-dense-underlayer",
        "rule-hairstyle-crop-fringe-length-edge-feasibility",
        "rule-hairstyle-brushed-up-undercut-regions",
        "rule-hairstyle-fade-placement-and-endpoint",
        "rule-hairstyle-lifted-style-dry-hold-check",
        "rule-hairstyle-classic-natural-side-part-profile",
        "rule-hairstyle-parted-reversible-fringe-variation",
        "rule-hairstyle-slick-back-front-to-crown-length",
        "rule-hairstyle-swept-connected-versus-disconnected",
        "rule-hairstyle-arranged-ponytail-and-bun",
    }
    docs = _docs()
    doc_ids = {doc["doc_id"] for doc in docs}
    # Strip dependent profiles and later rules that cite removed draft rules.
    without_profiles = [
        doc for doc in docs if not (doc["doc_type"] == "term" and doc.get("entity_kind") == "hair")
    ]
    baseline = [
        doc for doc in without_profiles
        if doc["doc_id"] not in expected_ids
        and not any(
            ref.get("kind") == "local" and ref.get("doc_id") in expected_ids
            for claim in doc.get("claims", [])
            for ref in (claim.get("evidence") or ())
        )
    ]
    current_index = corpus.build_index(docs)
    rule_only_index = corpus.build_index(without_profiles)
    baseline_index = corpus.build_index(baseline)
    drafts = [doc for doc in CatalogKnowledgeSource().retrieve_corpus_documents("rule")
              if doc["doc_id"] in expected_ids]
    assert {doc["doc_id"] for doc in drafts} == expected_ids
    for doc in drafts:
        assert doc["status"] == "draft"
        general_grooming = doc["doc_id"].startswith("rule-general-grooming-")
        assert doc["provenance"]["confidence"] is None
        assert doc["claims"]
        for claim in doc["claims"]:
            assert "review" not in claim
            if general_grooming and claim["support"] == "unknown":
                assert claim["evidence"] is None
                continue
            assert claim["evidence"]
            if general_grooming or doc["doc_id"] in K8A2_RULES | K8A3_RULES:
                assert all(
                    (
                        ref["kind"] == "local"
                        and ref["doc_id"] in doc_ids
                    )
                    or (
                        ref["kind"] == "external"
                        and ref["reference"].startswith("https://")
                        and ref["locator"]
                    )
                    for ref in claim["evidence"]
                )
            else:
                assert all(
                    ref["kind"] == "external"
                    and ref["reference"].startswith("https://")
                    and ref["locator"]
                    for ref in claim["evidence"]
                )
        if "visual_goal" in doc["payload"]["when"] or doc["doc_id"].startswith("rule-hairstyle-"):
            assert doc["claims"][0]["statement"] == doc["payload"]["effect"]
            assert doc["claims"][0]["applicability"]["conditions"] == doc["payload"]["when"]

    # Rules never change authoring maps, and the profile terms do not change customer maps.
    for section in ("by_canonical", "aliases", "labels", "relationships"):
        assert rule_only_index[section] == baseline_index[section]
    assert corpus.customer_canonical_index(current_index) == corpus.customer_canonical_index(baseline_index)
    options = style_preferences.catalog.__wrapped__()
    monkeypatch.setattr(style_preferences, "load_documents", lambda: baseline)
    assert style_preferences.catalog.__wrapped__() == options

    provider = FakeProvider()
    index = build_semantic_index(docs, provider)
    assert expected_ids.isdisjoint(index.entries)
    assert {doc_text(doc) for doc in drafts}.isdisjoint(provider.calls)
    assert index.content_digest == corpus.content_digest(docs)
    previous = build_semantic_index(baseline, provider)
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve("denim", documents=docs, index=previous, provider=provider)

    # Give the draft IDs high-scoring vectors to exercise the prebuilt-hit guard.
    provider.vectors["denim"] = [1.0, 0.0, 0.0]
    for doc_id in expected_ids:
        index.entries[doc_id] = {
            "vector": (1.0, 0.0, 0.0),
            "doc_version": current_index["versions"][doc_id],
        }
    for published_only in (False, True):
        assert retrieve("", documents=docs, published_only=published_only).items == retrieve(
            "", documents=baseline, published_only=published_only,
        ).items
        lexical = retrieve("denim", documents=docs, published_only=published_only)
        assert lexical.items == retrieve(
            "denim", documents=baseline, published_only=published_only,
        ).items
        assert "term-denim" in {item.doc_id for item in lexical.items}
        for pack in (
            hybrid_retrieve("denim", documents=docs, published_only=published_only,
                            provider=provider),
            hybrid_retrieve("denim", documents=docs, published_only=published_only,
                            index=index, provider=provider),
            hybrid_retrieve("denim", documents=docs, published_only=published_only),
        ):
            assert expected_ids.isdisjoint(item.doc_id for item in pack.items)
            assert "term-denim" in {item.doc_id for item in pack.items}


@pytest.mark.parametrize("mode", ["prebuilt", "build", "provider_failure", "lexical_only"])
def test_published_only_retrieval_covers_semantic_and_fallback(mode):
    published = _by_id("term-denim")
    others = [
        dict(published, doc_id=f"term-denim-{status}", canonical_id=f"denim-{status}", status=status)
        for status in ("draft", "reviewed", "deprecated")
    ]
    others[0]["provenance"] = dict(published["provenance"], confidence=None)
    docs = [published, *others]
    provider = FakeProvider(
        vectors={**{doc_text(doc): [1.0, 0.0, 0.0] for doc in docs}, "denim": [1.0, 0.0, 0.0]},
        fail_on=("denim",) if mode == "provider_failure" else (),
    )
    index = build_semantic_index(docs, provider) if mode == "prebuilt" else None
    if index is not None:
        assert others[0]["doc_id"] not in index.entries
        assert doc_text(others[0]) not in provider.calls
        # A prebuilt index can contain an ineligible hit. Filter by the validated corpus.
        index.entries[others[0]["doc_id"]] = index.entries[published["doc_id"]]
    pack = hybrid_retrieve(
        "denim", documents=docs, published_only=True, index=index,
        provider=None if mode == "lexical_only" else provider,
    )
    assert [item.doc_id for item in pack.items] == ["term-denim"]
    assert pack.semantic["fallback"] == (mode in ("provider_failure", "lexical_only"))
    if mode == "build":
        assert provider.calls == [doc_text(published), "denim"]


def test_internal_hybrid_keeps_numeric_evidence_and_stamps_unranked_drafts():
    published = _by_id("term-denim")
    published["provenance"]["confidence"] = 0
    draft = dict(published, doc_id="term-denim-draft", canonical_id="denim-draft",
                 status="draft", provenance=dict(published["provenance"], confidence=None))
    docs = [published, draft]
    provider = FakeProvider({doc_text(published): [1.0, 0.0, 0.0], "denim": [1.0, 0.0, 0.0]})
    index = build_semantic_index(docs, provider)
    assert list(index.entries) == [published["doc_id"]]
    assert index.content_digest == corpus.content_digest(docs)
    assert not build_semantic_index([draft], provider).entries
    pack = hybrid_retrieve("denim", documents=docs, provider=provider, index=index)
    assert [(item.doc_id, item.confidence, item.semantic_score) for item in pack.items] == [
        (published["doc_id"], 0.0, 1.0)
    ]


def test_semantic_index_rejects_previous_schema_with_same_document_revisions(monkeypatch):
    from app.domain.services.ffo_reasoning import corpus_digest

    docs = [_by_id("term-denim")]
    provider = FakeProvider()
    load_schema = corpus.load_schema

    def previous_schema(name):
        schema = load_schema(name)
        if name == "knowledge_document":
            schema["allOf"].pop(0)
            confidence = schema["$defs"]["provenance"]["properties"]["confidence"]
            confidence["type"] = "number"
            del confidence["description"]
        return schema

    versions = corpus.corpus_versions(corpus.build_index(docs))
    with monkeypatch.context() as previous:
        previous.setattr(corpus, "load_schema", previous_schema)
        index = build_semantic_index(docs, provider)
        legacy = corpus_digest(versions, FFO_VERSION)

    assert corpus.content_digest(docs) != index.content_digest
    assert corpus_digest(corpus.corpus_versions(corpus.build_index(docs)), FFO_VERSION) == legacy
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve("denim", documents=docs, provider=provider, index=index)


def test_semantic_index_rejects_changed_content_at_same_revision():
    doc = _by_id("term-denim")
    provider = FakeProvider()
    index = build_semantic_index([doc], provider)
    amended = dict(doc, payload=dict(doc["payload"], durability="amended"))
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve("denim", documents=[amended], provider=provider, index=index)


def test_embedding_provider_contract():
    provider = FakeProvider(vectors={"hi": [1.0, 0.0, 0.0]})
    assert (provider.model_id, provider.model_version) == ("fake-test", "v0")
    assert provider.embed_text("hi") == [1.0, 0.0, 0.0]
    assert provider.embed_texts(["hi", "yo"]) == [[1.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
    assert provider.calls == ["hi", "hi", "yo"]  # default batches via embed_text


def test_embedding_dimension_validation():
    docs = [_by_id("term-denim"), _by_id("term-cotton")]
    provider = FakeProvider(
        vectors={doc_text(docs[0]): [1.0, 0.0, 0.0], doc_text(docs[1]): [1.0, 0.0]}
    )
    with pytest.raises(ValueError, match="ragged embedding dims"):
        build_semantic_index(docs, provider)


def test_semantic_exact_neighbor_retrieval():
    docs = _docs()
    provider = FakeProvider(vectors={doc_text(_by_id("term-denim")): [1.0, 0.0, 0.0]})
    index = build_semantic_index(docs, provider)
    searcher = FakeProvider(vectors={"denim query": [1.0, 0.0, 0.0]})
    assert semantic_search("denim query", index, searcher) == [("term-denim", 1.0)]


def test_semantic_similarity_ordering():
    docs = [_by_id("term-denim"), _by_id("term-cotton"), _by_id("term-silk")]
    provider = FakeProvider(
        vectors={
            doc_text(docs[0]): [1.0, 0.0, 0.0],
            doc_text(docs[1]): [1.0, 1.0, 0.0],
            doc_text(docs[2]): [0.0, 1.0, 0.0],
        }
    )
    index = build_semantic_index(docs, provider)
    searcher = FakeProvider(vectors={"q": [1.0, 0.0, 0.0]})
    assert semantic_search("q", index, searcher) == [
        ("term-denim", 1.0),
        ("term-cotton", 0.707107),
    ]


def test_empty_embedding_handling():
    docs = [_by_id("term-denim")]
    full = FakeProvider(vectors={doc_text(docs[0]): [1.0, 0.0, 0.0]})
    index = build_semantic_index(docs, full)
    assert semantic_search("q", index, FakeProvider()) == []  # empty query vector
    assert semantic_search("q", index, full) == []  # unmapped -> zero default
    empty_index = build_semantic_index(docs, FakeProvider())
    assert semantic_search("q", empty_index, full) == []  # empty entry vector


def test_unavailable_provider_fallback():
    down = FakeProvider(fail_on={"denim"})
    with pytest.raises(EmbeddingError):
        semantic_search("denim", build_semantic_index(_docs(), FakeProvider()), down)
    pack = hybrid_retrieve("denim", provider=FakeProvider(fail_on={"denim"}))
    assert pack.metadata["fallback"] is True
    assert [item.doc_id for item in pack.items] == [
        item.doc_id for item in retrieve("denim").items
    ]
    assert all(item.semantic_score is None for item in pack.items)


def test_embedding_version_metadata():
    index = build_semantic_index(_docs(), FakeProvider())
    assert (index.model_id, index.model_version) == ("fake-test", "v0")
    assert index.ffo_version == FFO_VERSION == "1.0"
    assert index.entries["term-denim"]["doc_version"] == 1
    other = FakeProvider()
    other.model_id = "other-model"
    with pytest.raises(ValueError, match="!= provider"):
        hybrid_retrieve("denim", provider=other, index=index)
    stale = build_semantic_index(_docs(), FakeProvider())
    evolved = [dict(d, version=2) if d["doc_id"] == "term-denim" else d for d in _docs()]
    with pytest.raises(ValueError, match="stale"):
        hybrid_retrieve("denim", provider=FakeProvider(), index=stale, documents=evolved)


def test_corpus_version_metadata():
    pack = hybrid_retrieve("denim", provider=FakeProvider())
    assert pack.corpus["ffo_version"] == "1.0"
    expected = corpus.corpus_versions(corpus.build_index(_docs()))
    assert pack.corpus["document_count"] == len(expected)
    assert pack.corpus["versions"] == expected
    assert pack.to_dict()["corpus"]["versions"] == expected


def test_lexical_only_fallback():
    pack = hybrid_retrieve("denim", provider=None)
    assert pack.metadata["fallback"] is True
    assert pack.semantic == {"model_id": None, "model_version": None, "fallback": True}
    assert [item.doc_id for item in pack.items] == [
        item.doc_id for item in retrieve("denim").items
    ]
    assert all(
        item.semantic_score is None and item.lexical_score is not None
        for item in pack.items
    )


def test_semantic_only_candidate():
    provider = FakeProvider(vectors={doc_text(_by_id("term-denim")): [0.0, 1.0, 0.0]})
    searcher = FakeProvider(vectors={"zzzqqq": [0.0, 1.0, 0.0]})
    index = build_semantic_index(_docs(), provider)
    pack = hybrid_retrieve("zzzqqq", provider=searcher, index=index)
    assert [(item.doc_id, item.semantic_score) for item in pack.items] == [
        ("term-denim", 1.0)
    ]
    only = pack.items[0]
    assert only.lexical_score is None and only.lexical_reason is None
    assert only.matched_terms == ()
    assert only.semantic_reason == "cosine_similarity 1.0000"


def test_hybrid_candidate_union():
    provider = FakeProvider(vectors={doc_text(_by_id("term-silk")): [1.0, 0.0, 0.0]})
    searcher = FakeProvider(vectors={"denim": [1.0, 0.0, 0.0]})
    index = build_semantic_index(_docs(), provider)
    pack = hybrid_retrieve("denim", provider=searcher, index=index)
    ids = [item.doc_id for item in pack.items]
    assert ids[:4] == [item.doc_id for item in retrieve("denim").items]
    assert "term-silk" in ids
    assert pack.metadata["lexical_hits"] == 4
    assert pack.metadata["semantic_hits"] == 1


def test_duplicate_candidate_deduplication():
    provider = FakeProvider(vectors={doc_text(_by_id("term-denim")): [1.0, 0.0, 0.0]})
    searcher = FakeProvider(vectors={"denim": [1.0, 0.0, 0.0]})
    index = build_semantic_index(_docs(), provider)
    pack = hybrid_retrieve("denim", provider=searcher, index=index)
    denim = next(item for item in pack.items if item.doc_id == "term-denim")
    assert pack.items[0].doc_id == "term-denim"
    assert (denim.lexical_score, denim.lexical_reason) == (700, "exact_canonical")
    assert denim.semantic_score == 1.0
    assert [item.doc_id for item in pack.items].count("term-denim") == 1


def test_deterministic_ordering():
    kwargs = {"provider": FakeProvider(), "limit": 5}
    assert hybrid_retrieve("denim", **kwargs).to_dict() == hybrid_retrieve(
        "denim", **kwargs
    ).to_dict()


def test_provenance_preservation():
    doc = _by_id("term-denim")
    pack = hybrid_retrieve("denim", provider=FakeProvider())
    result = next(item for item in pack.items if item.doc_id == "term-denim")
    assert result.provenance == doc["provenance"]
    assert result.confidence == float(doc["provenance"]["confidence"])
    assert result.status == doc["status"]
