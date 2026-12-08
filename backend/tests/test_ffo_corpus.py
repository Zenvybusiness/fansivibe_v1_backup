"""FFO knowledge corpus tests — ingestion/provenance foundation (Phase 2A).

File-backed only: no database, no user data, no prod behavior change.
Covers: valid records (all 4 doc types + shipped seed), invalid records,
duplicate entities, missing provenance, invalid FFO references, version
handling, and read-only KnowledgeService integration.
"""

from __future__ import annotations

import json

import pytest

from app.data.ffo import FFO_VERSION, corpus, list_schemas
from app.data.ffo.validation import corpus_schema_errors
from app.domain.ports.external import KnowledgeError
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def _term(**overrides) -> dict:
    doc = {
        "doc_id": "term-wide-leg-jeans",
        "doc_type": "term",
        "entity_kind": "garment",
        "canonical_id": "wide_leg_jeans",
        "payload": {"category": "bottoms", "subcategory": "wide-leg jeans"},
        "status": "published",
        "version": 1,
        "language": "en",
        "provenance": {
            "source": "seed",
            "source_type": "AUTHORITATIVE",
            "confidence": 0.85,
        },
    }
    doc.update(overrides)
    return doc


def _alias(**overrides) -> dict:
    doc = {
        "doc_id": "alias-baggy-jeans",
        "doc_type": "alias",
        "canonical_id": "wide_leg_jeans",
        "alias": "baggy jeans",
        "status": "published",
        "version": 1,
        "language": "en",
        "provenance": {
            "source": "seed",
            "source_type": "AUTHORITATIVE",
            "confidence": 0.8,
        },
    }
    doc.update(overrides)
    return doc


def test_valid_records_all_types():
    relationship = {
        "doc_id": "rel-a",
        "doc_type": "relationship",
        "rel_type": "PAIRS_WITH",
        "subject": "wide_leg_jeans",
        "object": "fitted_top",
        "status": "reviewed",
        "version": 1,
        "language": "en",
        "provenance": {"source": "seed", "source_type": "AUTHORITATIVE", "confidence": 0.7},
    }
    rule = {
        "doc_id": "rule-a",
        "doc_type": "rule",
        "payload": {"when": {"top": "oversized"}, "effect": "high_volume_outfit"},
        "status": "draft",
        "version": 1,
        "language": "en",
        "provenance": {"source": "seed", "source_type": "AUTHORITATIVE", "confidence": 0.6},
    }
    for doc in (_term(), _alias(), relationship, rule):
        assert corpus.validate_document(doc) == []


def test_shipped_seed_loads_and_indexes_clean():
    docs = corpus.load_documents()
    assert len(docs) >= 50
    index = corpus.build_index(docs)
    assert len(index["by_id"]) == len(docs)
    assert "term-wide-leg-jeans" in index["by_id"]
    assert "alias-baggy-jeans" in index["by_id"]
    assert index["aliases"]["baggy jeans"] == "wide_leg_jeans"
    assert index["versions"] == {doc["doc_id"]: doc["version"] for doc in docs}


def test_null_confidence_drafts_load_and_index_across_all_document_types(tmp_path, monkeypatch):
    from app import main

    term = _term()
    docs = [
        term,
        _alias(),
        _term(doc_id="rel-a", doc_type="relationship", rel_type="PAIRS_WITH",
              subject="wide_leg_jeans", object="fitted_top"),
        _term(doc_id="rule-a", doc_type="rule",
              payload={"when": {"top": "oversized"}, "effect": "high_volume_outfit"}),
    ]
    for doc in docs:
        doc["status"] = "draft"
        doc["provenance"]["confidence"] = None
        (tmp_path / f"{doc['doc_id']}.json").write_text(json.dumps(doc), encoding="utf-8")

    monkeypatch.setattr(corpus, "DOCUMENTS_DIR", tmp_path)
    loaded = corpus.load_documents()
    assert {doc["doc_type"] for doc in loaded} == set(corpus.DOC_TYPES)
    assert corpus.build_index(loaded)["aliases"]["baggy jeans"] == "wide_leg_jeans"
    assert all(doc["provenance"]["confidence"] is None for doc in loaded)
    assert CatalogKnowledgeSource().retrieve_corpus_documents() == loaded
    monkeypatch.setattr(main, "_corpus_ready_cached", None)
    assert main._check_corpus()


@pytest.mark.parametrize("status", corpus.STATUSES)
@pytest.mark.parametrize("confidence", [0, 0.85, 1])
def test_known_confidence_stays_valid(status, confidence):
    doc = _term(status=status)
    doc["provenance"]["confidence"] = confidence
    assert corpus.validate_document(doc) == []
    assert corpus.has_numeric_confidence(doc)


@pytest.mark.parametrize("status", ["reviewed", "published", "deprecated"])
def test_null_confidence_draft_cannot_transition_without_numeric_confidence(status):
    doc = _term(status="draft")
    doc["provenance"]["confidence"] = None
    assert corpus.validate_document(doc) == []
    assert not corpus.has_numeric_confidence(doc)
    assert any("provenance.confidence" in error
               for error in corpus.validate_document(dict(doc, status=status)))


@pytest.mark.parametrize("confidence", [-0.01, 1.01, True, "0.5", float("nan"), float("inf")])
def test_invalid_draft_confidence_is_rejected(confidence):
    doc = _term(status="draft")
    doc["provenance"]["confidence"] = confidence
    assert any("provenance.confidence" in error for error in corpus.validate_document(doc))


def test_draft_confidence_field_is_required():
    doc = _term(status="draft")
    del doc["provenance"]["confidence"]
    assert any("'confidence' is a required property" in error
               for error in corpus.validate_document(doc))


def test_invalid_records_rejected():
    cases = [
        (_term(doc_type="entry"), "doc_type"),
        (_term(status="live"), "status"),
        (_term(version=0), "version"),
        (_term(version=True), "version"),
        (_term(language="english"), "language"),
        (_term(published_at="yesterday"), "published_at"),
        (_term(doc_id="BAD ID!"), "doc_id"),
        (_term(payload={"category": "bottoms"}), "'subcategory' is a required property"),
        (_alias(alias=""), "alias"),
        (_term(entity_kind="nope"), "entity_kind"),
    ]
    for doc, fragment in cases:
        errors = corpus.validate_document(doc)
        assert errors, doc
        assert any(fragment in error for error in errors), errors


@pytest.mark.parametrize(
    ("updates", "path"),
    [
        ({"category": "one-piece"}, "payload.category"),
        ({"subcategory": False}, "payload.subcategory"),
        ({"material": [1]}, "payload.material.0"),
        ({"provenance": []}, "payload.provenance"),
        ({"provenance": {"verified_at": "yesterday"}}, "payload.provenance.verified_at"),
        ({"provenance": {"source_type": "UNREVIEWED"}}, "payload.provenance.source_type"),
    ],
)
def test_term_payload_schema_is_enforced_before_indexing(updates, path):
    term = _term()
    term["payload"].update(updates)
    expected = f"{term['doc_id']}: {path}:"
    assert any(error.startswith(expected) for error in corpus.validate_document(term))
    with pytest.raises(corpus.CorpusError, match=term["doc_id"]):
        corpus.build_index([term])


@pytest.mark.parametrize(
    ("updates", "path"),
    [
        ({"when": []}, "payload.when"),
        ({"effect": " "}, "payload.effect"),
        ({"confidence": 1.1}, "payload.confidence"),
    ],
)
def test_rule_payload_shape_is_checked(updates, path):
    rule = _term(doc_type="rule", payload={"when": {"top": "fitted"}, "effect": "balance"})
    rule["payload"].update(updates)
    expected = f"{rule['doc_id']}: {path}:"
    assert any(error.startswith(expected) for error in corpus.validate_document(rule))


def test_optional_and_extension_values_are_preserved():
    term = _term(region=None, published_at=None, **{"x-ffo-version": FFO_VERSION})
    term["payload"].update(material=[], provenance={"verified_at": None, "confidence": 0})
    term["payload"]["example_extension"] = {"explicit_false": False}
    assert corpus.build_index([term])["by_id"][term["doc_id"]] == term
    missing = _term()
    assert "material" not in corpus.evidence_content(missing)["payload"]
    assert corpus.evidence_content(term)["payload"]["material"] == []


@pytest.mark.parametrize(
    "updates",
    [
        {"doc_id": "term-wide-leg-jeans\n"},
        {"canonical_id": None},
        {"version": 1.0},
        {"x-ffo-version": "unsupported"},
    ],
)
def test_document_identifiers_and_schema_version(updates):
    assert corpus.validate_document(_term(**updates))


def test_registry_schemas_compile():
    for kind in list_schemas():
        assert corpus_schema_errors(kind, None)
    assert corpus_schema_errors("../unknown", {}) == [
        "entity_kind: unregistered FFO schema '../unknown'"
    ]


def test_missing_provenance_rejected():
    assert any("provenance" in e for e in corpus.validate_document(_term(provenance=None)))
    no_source = _term()
    del no_source["provenance"]["source"]
    assert any(
        "provenance: 'source' is a required property" in error
        for error in corpus.validate_document(no_source)
    )
    bad_tier = _term()
    bad_tier["provenance"]["source_type"] = "VIRAL"
    assert any("source_type" in e for e in corpus.validate_document(bad_tier))
    bad_conf = _term()
    bad_conf["provenance"]["confidence"] = 1.5
    assert any("confidence" in e for e in corpus.validate_document(bad_conf))


def test_invalid_ffo_references_rejected():
    assert "entity_kind" in "; ".join(corpus.validate_document(_term(entity_kind="nope")))
    orphan = _alias(canonical_id="ghost_jeans")
    with pytest.raises(corpus.CorpusError, match="unknown term"):
        corpus.build_index([_term(), orphan])
    bad_rel = {
        "doc_id": "rel-x",
        "doc_type": "relationship",
        "rel_type": "VIBES_WITH",
        "subject": "a",
        "object": "b",
        "status": "draft",
        "version": 1,
        "language": "en",
        "provenance": {"source": "s", "source_type": "COMMUNITY", "confidence": 0.5},
    }
    assert any("rel_type" in e for e in corpus.validate_document(bad_rel))


def test_duplicate_entities_rejected():
    with pytest.raises(corpus.CorpusError, match="duplicate doc_id"):
        corpus.build_index([_term(), _term()])
    twin = _term(doc_id="term-wide-leg-jeans-2")
    with pytest.raises(corpus.CorpusError, match="canonical collision"):
        corpus.build_index([_term(), twin])
    rival = _alias(doc_id="alias-loose-jeans", alias="baggy jeans", canonical_id="other")
    other_term = _term(doc_id="term-other", canonical_id="other")
    with pytest.raises(corpus.CorpusError, match="alias collision"):
        corpus.build_index([_term(), other_term, _alias(), rival])


def test_multiple_aliases_may_share_one_target():
    index = corpus.build_index(
        [_term(), _alias(), _alias(doc_id="alias-loose-jeans", alias="loose jeans")]
    )
    assert index["aliases"] == {
        "baggy jeans": "wide_leg_jeans",
        "loose jeans": "wide_leg_jeans",
    }


def test_scoped_resolution_over_shipped_terms():
    index = corpus.build_index(corpus.load_documents())
    assert corpus.resolve_concept(index, "navy").kind == "exact"
    wine = corpus.resolve_concept(index, "  WINE  ", entity_kind="color")
    assert (wine.raw_value, wine.kind, wine.canonical_ids) == ("  WINE  ", "equivalent", ("burgundy",))
    loose = corpus.resolve_concept(index, "loose jeans", entity_kind="garment")
    assert (loose.kind, loose.canonical_ids) == ("related", ("wide_leg_jeans",))
    relaxed = corpus.resolve_concept(index, "relaxed")
    assert (relaxed.kind, relaxed.canonical_ids) == ("ambiguous", ("relaxed", "relaxed-fit"))
    assert corpus.resolve_concept(index, "relaxed", entity_kind="fit").canonical_ids == ("relaxed-fit",)
    assert corpus.resolve_concept(index, "blue", entity_kind="color").kind == "unknown"
    assert corpus.resolve_concept(index, False).raw_value is False
    assert corpus.concept_relationship(index, "denim", "cotton") == "related"


def test_normalized_alias_conflicts_are_scoped():
    other = _term(doc_id="term-other", canonical_id="other")
    alias = _alias(alias="shared")
    with pytest.raises(corpus.CorpusError, match="alias collision"):
        corpus.build_index([_term(), other, alias, _alias(
            doc_id="alias-other", alias=" SHARED ", canonical_id="other",
        )])
    color = _term(doc_id="term-color", canonical_id="other", entity_kind="color", payload={"name": "other"})
    index = corpus.build_index([_term(), color, alias, _alias(
        doc_id="alias-other", alias="shared", canonical_id="other", entity_kind="color",
    )])
    assert "shared" not in index["aliases"]
    assert corpus.resolve_concept(index, "shared").kind == "ambiguous"
    assert corpus.resolve_concept(index, "shared", entity_kind="color").canonical_ids == ("other",)
    with pytest.raises(corpus.CorpusError, match="alias scope"):
        corpus.build_index([_term(), _alias(entity_kind="color")])


def test_relationship_direction_and_external_endpoints():
    parent = _term(doc_id="term-jeans", canonical_id="jeans")
    subtype = _term()
    relation = _term(
        doc_id="rel-wide-jeans", doc_type="relationship", rel_type="IS_A",
        subject="wide_leg_jeans", object="jeans",
    )
    external = dict(relation, doc_id="rel-external", object="outside-corpus")
    index = corpus.build_index([parent, subtype, relation, external])
    assert corpus.concept_relationship(index, "wide_leg_jeans", "jeans") == "broader"
    assert corpus.concept_relationship(index, "jeans", "wide_leg_jeans") == "narrower"
    assert corpus.concept_relationship(index, "wide_leg_jeans", "outside-corpus") is None


@pytest.mark.parametrize("status", ["published", "draft", "reviewed", "deprecated"])
def test_customer_term_alias_and_relationship_endpoints(status):
    current = _term()
    target = _term(doc_id="term-target", canonical_id="target", status=status)
    alias = _alias(canonical_id="target")
    relation = _term(
        doc_id="rel-target", doc_type="relationship", rel_type="IS_A",
        subject="wide_leg_jeans", object="target",
    )
    reverse = dict(relation, doc_id="rel-reverse", subject="target", object="wide_leg_jeans")
    full = corpus.build_index([current, target, alias, relation, reverse])
    scoped = corpus.customer_canonical_index(full)
    assert corpus.resolve_concept(full, "target").kind == "exact"
    assert corpus.resolve_concept(full, "baggy jeans").canonical_ids == ("target",)
    assert corpus.resolve_concept(scoped, "target").kind == (
        "exact" if status == "published" else "unknown"
    )
    assert corpus.resolve_concept(scoped, "baggy jeans").canonical_ids == (
        ("target",) if status == "published" else ()
    )
    assert corpus.concept_relationship(scoped, "target", "wide_leg_jeans") == (
        "ambiguous" if status == "published" else None
    )
    assert all(
        corpus.is_customer_evidence(doc, full) == (status == "published")
        for doc in (alias, relation, reverse)
    )
    expected = target if status in ("published", "deprecated") else None
    assert corpus.lookup_historical_term(full, "target") == expected
    assert corpus.lookup_historical_term(full, "baggy jeans") is None
    assert corpus.lookup_historical_term(full, "TARGET") is None


@pytest.mark.parametrize("status", ["draft", "reviewed", "deprecated"])
def test_ineligible_aliases_and_relationship_rows_do_not_resolve(status):
    parent = _term(doc_id="term-jeans", canonical_id="jeans")
    relation = _term(
        doc_id="rel-parent", doc_type="relationship", rel_type="IS_A",
        subject="wide_leg_jeans", object="jeans", status=status,
    )
    full = corpus.build_index([_term(), parent, _alias(status=status), relation])
    scoped = corpus.customer_canonical_index(full)
    assert corpus.resolve_concept(full, "baggy jeans").kind == "related"
    assert corpus.resolve_concept(scoped, "baggy jeans").kind == "unknown"
    assert corpus.concept_relationship(full, "wide_leg_jeans", "jeans") == "broader"
    assert corpus.concept_relationship(scoped, "wide_leg_jeans", "jeans") is None


def test_customer_canonical_qualification_and_external_endpoints():
    full = corpus.build_index(corpus.load_documents())
    scoped = corpus.customer_canonical_index(full)
    for label in ("navy", " WINE ", "loose jeans", "relaxed", "unrecognized"):
        assert corpus.resolve_concept(scoped, label) == corpus.resolve_concept(full, label)
    assert corpus.concept_relationship(scoped, "denim", "cotton") == "related"
    reviewed_edges = {
        ("grunge", "punk"),
        ("leather-belt", "pleated-trousers"),
        ("quiet-luxury", "minimalist"),
        ("white-sneakers", "dark-denim-jeans"),
        ("trench-coat", "oxford-shirt"),
        ("wide_leg_jeans", "fitted-top"),
    }
    assert {
        (doc["subject"], doc["object"]) for doc in full["by_id"].values()
        if doc["doc_type"] == "relationship" and doc["status"] == "reviewed"
        and corpus.concept_relationship(full, doc["subject"], doc["object"]) is not None
    } == reviewed_edges
    for source, target in reviewed_edges:
        assert corpus.concept_relationship(full, source, target) == "related"
        assert corpus.concept_relationship(scoped, source, target) is None
    # Reviewed relationships with external endpoints and draft relationships stay excluded from customer scope.
    for source, target in (("minimalist", "modernism"), ("streetwear", "hip-hop")):
        assert (source, target) in full["relationships"]
        assert (source, target) not in scoped["relationships"]
        assert corpus.concept_relationship(full, source, target) is None
        assert corpus.concept_relationship(scoped, source, target) is None
    draft_rels = [
        doc for doc in full["by_id"].values()
        if doc["doc_type"] == "relationship" and doc["status"] == "draft"
    ]
    assert draft_rels
    for doc in draft_rels[:5]:
        assert (doc["subject"], doc["object"]) not in scoped["relationships"]
        assert corpus.concept_relationship(scoped, doc["subject"], doc["object"]) is None

    parent = _term(doc_id="term-jeans", canonical_id="jeans")
    relation = _term(
        doc_id="rel-parent", doc_type="relationship", rel_type="IS_A",
        subject="wide_leg_jeans", object="jeans",
    )
    external = dict(relation, doc_id="rel-external", object="outside-corpus")
    full = corpus.build_index([parent, _term(), relation, external])
    scoped = corpus.customer_canonical_index(full)
    assert corpus.concept_relationship(scoped, "wide_leg_jeans", "jeans") == "broader"
    assert corpus.concept_relationship(scoped, "jeans", "wide_leg_jeans") == "narrower"
    assert ("wide_leg_jeans", "outside-corpus") in full["relationships"]
    assert ("wide_leg_jeans", "outside-corpus") not in scoped["relationships"]
    assert corpus.is_customer_evidence(external, full)


def test_customer_alias_ambiguity_is_computed_from_eligible_records():
    garment = _term()
    color = _term(doc_id="term-color", canonical_id="other", entity_kind="color", payload={"name": "other"})
    alias = _alias(alias="shared")
    second = _alias(doc_id="alias-color", canonical_id="other", alias="shared", entity_kind="color")
    full = corpus.build_index([garment, color, alias, second])
    assert corpus.resolve_concept(corpus.customer_canonical_index(full), "shared").kind == "ambiguous"
    full = corpus.build_index([garment, color, alias, dict(second, status="draft")])
    assert corpus.resolve_concept(full, "shared").kind == "ambiguous"
    scoped = corpus.customer_canonical_index(full)
    assert corpus.resolve_concept(scoped, "shared").canonical_ids == ("wide_leg_jeans",)


def test_version_handling():
    assert corpus.validate_document(_term(version=2)) == []
    index = corpus.build_index([_term(version=2), _alias()])
    assert corpus.corpus_versions(index)["term-wide-leg-jeans"] == 2
    with pytest.raises(corpus.CorpusError, match="duplicate doc_id"):
        corpus.build_index([_term(version=1), _term(version=2)])


def test_content_digest_tracks_content_and_preserves_legacy_identity(monkeypatch):
    from app.domain.services.ffo_reasoning import corpus_digest

    term = _term()
    alias = _alias()
    docs = [term, alias]
    current = corpus.content_digest(docs)
    reordered_term = dict(reversed(list(term.items())))
    assert current == corpus.content_digest([alias, reordered_term])
    legacy = corpus_digest(corpus.corpus_versions(corpus.build_index(docs)), FFO_VERSION)
    for edited in (
        dict(term, status="deprecated"),
        dict(term, payload=dict(term["payload"], fit="relaxed")),
        dict(term, provenance=dict(term["provenance"], confidence=0.1)),
        dict(term, claims=[{
            "claim_id": "example", "claim_type": "definition", "statement": "Test definition.",
        }]),
    ):
        changed = [edited, alias]
        assert corpus.content_digest(changed) != current
        assert corpus_digest(corpus.corpus_versions(corpus.build_index(changed)), FFO_VERSION) == legacy

    mapping_kinds = corpus._alias_mapping_kinds()
    monkeypatch.setattr(
        corpus, "_alias_mapping_kinds",
        lambda: {**mapping_kinds, ("baggy jeans", "wide_leg_jeans"): "narrower"},
    )
    assert corpus.content_digest(docs) != current


def test_stale_review_detection_preserves_publication_status():
    old = {
        "claim_id": "old", "claim_type": "definition", "statement": "Test definition.",
        "review": {"reviewer": "test-reviewer", "reviewed_at": "2026-01-01T00:00:00Z",
                   "document_version": 1},
    }
    current = dict(old, claim_id="current", review=dict(old["review"], document_version=2))
    doc = _term(version=2, claims=[old, current])
    assert corpus.validate_document(doc) == []
    assert corpus.stale_claim_review_ids(doc) == ("old",)
    assert corpus.stale_claim_review_ids(_term()) == ()
    assert doc["status"] == "published"


def test_unparsable_file_raises(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(corpus.CorpusError, match="cannot load"):
        corpus.load_documents(tmp_path)


def test_service_integration():
    source = CatalogKnowledgeSource()
    docs = source.retrieve_corpus_documents()
    assert docs == sorted(corpus.load_documents(), key=lambda doc: doc["doc_id"])
    assert [doc["doc_id"] for doc in docs] == sorted(doc["doc_id"] for doc in docs)
    aliases = source.retrieve_corpus_documents(doc_type="alias")
    assert len(aliases) == len(
        [doc for doc in docs if doc["doc_type"] == "alias"]
    )
    assert all(doc["doc_type"] == "alias" for doc in aliases)
    with pytest.raises(KnowledgeError, match="unknown corpus doc_type"):
        source.retrieve_corpus_documents(doc_type="entry")


def test_service_invalid_seed_raises_knowledge_error(tmp_path, monkeypatch):
    bad = _term(doc_type="entry")
    (tmp_path / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    monkeypatch.setattr(corpus, "DOCUMENTS_DIR", tmp_path)
    with pytest.raises(KnowledgeError, match="invalid knowledge corpus"):
        CatalogKnowledgeSource().retrieve_corpus_documents()
