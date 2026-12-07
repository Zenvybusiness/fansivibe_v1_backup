from copy import deepcopy

import pytest

from app.api.routers.users import _current_appearance_options
from app.data.ffo import corpus
from app.domain.services.ffo_bridge import VERIFIED_FFO_ALIASES, VERIFIED_FFO_TERMS
from app.domain.services.ffo_retrieval import retrieve
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


PROFILE_NAMES = {
    "textured-quiff", "classic-pompadour", "french-crop", "graduated-bob",
    "cornrows", "two-strand-twists", "ponytail",
}


@pytest.fixture
def profile_with_rules():
    docs = {doc["doc_id"]: doc for doc in corpus.load_documents()}
    term = docs["term-hair-textured-quiff"]
    refs = term["payload"]["profile"]["claim_references"]
    return term, [docs[ref["doc_id"]] for ref in refs]


def test_legacy_hair_term_and_draft_confidence(profile_with_rules):
    term, rules = profile_with_rules
    assert corpus.validate_document(dict(term, payload={"style": "legacy"})) == []
    corpus.build_index([term, *rules])
    for status in ("reviewed", "published", "deprecated"):
        assert any("confidence" in e for e in corpus.validate_document(dict(term, status=status)))


@pytest.mark.parametrize(("field", "value", "error"), [
    ("construction", {"regions": {"front": {"direction": "unknown-direction"}}}, "direction"),
    ("construction", {"regions": {"eyebrow": {"length": "compact"}}}, "eyebrow"),
    ("construction", {"regions": {"front": {"length": 5}}}, "length"),
    ("variation_axes", ["unknown-axis"], "variation_axes"),
    ("variation_axes", "finish", "variation_axes"),
    ("invented_field", True, "invented_field"),
])
def test_typed_profile_rejects_invalid_fields(profile_with_rules, field, value, error):
    term, _ = profile_with_rules
    term["payload"]["profile"][field] = value
    assert any(error in e for e in corpus.validate_document(term))


@pytest.mark.parametrize(("field", "value", "error"), [
    ("doc_id", "rule-missing", "unknown document"),
    ("claim_id", "missing", "unknown claim"),
    ("revision", 2, "stale or invalid revision"),
    ("revision", "1", "revision"),
    ("role", "unrecognized", "role"),
])
def test_reference_validation(profile_with_rules, field, value, error):
    term, rules = profile_with_rules
    term["payload"]["profile"]["claim_references"][-1][field] = value
    with pytest.raises(corpus.CorpusError, match=error):
        corpus.build_index([term, *rules])


def test_duplicate_even_across_roles_and_profile_self_reference(profile_with_rules):
    term, rules = profile_with_rules
    refs = term["payload"]["profile"]["claim_references"]
    refs.append(dict(refs[0], role="practicality"))
    with pytest.raises(corpus.CorpusError, match="duplicate claim reference"):
        corpus.build_index([term, *rules])
    refs.pop()
    refs[-1]["doc_id"] = term["doc_id"]
    with pytest.raises(corpus.CorpusError, match="reference itself"):
        corpus.build_index([term, *rules])


def test_invalid_kind_wrong_role_and_cycle(profile_with_rules):
    term, rules = profile_with_rules
    refs = term["payload"]["profile"]["claim_references"]
    legacy = dict(term, doc_id="term-hair-legacy", canonical_id="hair-legacy", payload={"style": "legacy"})
    other = deepcopy(term)
    other["payload"]["profile"]["claim_references"][-1]["doc_id"] = legacy["doc_id"]
    with pytest.raises(corpus.CorpusError, match="compatible rule"):
        corpus.build_index([other, legacy, *rules])
    other = deepcopy(term)
    other["payload"]["profile"]["claim_references"][0] = dict(
        refs[-1], role="construction", essential=True,
    )
    with pytest.raises(corpus.CorpusError, match="requires a construction claim"):
        corpus.build_index([other, *rules])
    rules[0]["claims"][0]["evidence"].append({"kind": "local", "doc_id": term["doc_id"]})
    with pytest.raises(corpus.CorpusError, match="cyclic profile evidence"):
        corpus.build_index([term, *rules])


def test_actual_profiles_are_internal_only():
    docs = corpus.load_documents()
    full = corpus.build_index(docs)
    current = corpus.customer_canonical_index(full)
    profiles = [d for d in docs if d["doc_type"] == "term" and d.get("entity_kind") == "hair"]
    assert {d["canonical_id"] for d in profiles if not d["payload"].get("catalog_batch")} == {
        f"hair-{name}" for name in PROFILE_NAMES
    }
    assert len(current["by_canonical"]) == len(VERIFIED_FFO_TERMS) == 54
    assert len(current["aliases"]) == len(VERIFIED_FFO_ALIASES) == 10
    customer_hits = {item.doc_id for item in retrieve("", documents=docs, published_only=True).items}
    for term in profiles:
        assert term["status"] == "draft" and term["provenance"]["confidence"] is None
        identity = term["canonical_id"]
        assert corpus.resolve_concept(full, identity, entity_kind="hair").kind == "exact"
        assert corpus.resolve_concept(current, term["payload"]["name"], entity_kind="hair").kind == "unknown"
        assert corpus.lookup_historical_term(full, identity) is None
        assert identity not in VERIFIED_FFO_TERMS
        assert term["doc_id"] not in customer_hits
    codes = ["textured_quiff", "classic_pompadour", "side_part", "brushed_up_undercut"]
    source = CatalogKnowledgeSource()
    assert [look.id for look in source.retrieve_hairstyle_looks()] == codes
    assert list(_current_appearance_options()["currentHairstyleId"]) == codes
    assert all(source.lookup_hairstyle_look(code).id == code for code in codes)
