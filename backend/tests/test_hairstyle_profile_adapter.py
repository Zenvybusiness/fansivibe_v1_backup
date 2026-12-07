from copy import deepcopy

import pytest

from app.api.routers.users import _current_appearance_options
from app.data.ffo import corpus
from app.domain.ports.external import KnowledgeError
from app.domain.services.analysis_rules import recommend_hairstyle
from app.domain.value_objects import AppearanceProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource, _project_hairstyle_profile


@pytest.fixture
def source():
    return CatalogKnowledgeSource()


def test_actual_profile_views_preserve_all_39_claims(source):
    index = corpus.build_index(corpus.load_documents())
    views = [view for view in source.retrieve_internal_hairstyle_profiles() if not view.get("catalog_batch")]
    assert [view["canonical_id"] for view in views] == [
        "hair-classic-pompadour", "hair-cornrows", "hair-french-crop",
        "hair-graduated-bob", "hair-ponytail", "hair-textured-quiff", "hair-two-strand-twists",
    ]
    assert sum(len(view["claims"]) for view in views) == 39
    for view in views:
        identity = view["canonical_id"]
        assert source.lookup_internal_hairstyle_profile(identity) == view
        term = index["by_canonical"]["term", identity]
        profile = term["payload"]["profile"]
        assert view["construction"] == profile["construction"]
        assert view["variation_axes"] == profile["variation_axes"]
        assert view["construction_class"] == profile["construction_class"]
        assert view["status"] == "draft" and view["revision"] == 1
        assert view["provenance"] == term["provenance"]
        assert view["provenance"]["confidence"] is None
        for projected, ref in zip(view["claims"], profile["claim_references"], strict=True):
            assert {key: projected[key] for key in ref} == ref
            rule = index["by_id"][ref["doc_id"]]
            assert projected["revision"] == rule["version"]
            assert projected["document_status"] == rule["status"]
            assert projected["document_provenance"] == rule["provenance"]
            assert projected["claim"] == next(
                claim for claim in rule["claims"] if claim["claim_id"] == ref["claim_id"]
            )
        assert _project_hairstyle_profile(index, identity, eligibility_preview=True) is None
    for absent in ("denim", "ponytail", "Ponytail", "hair-unknown", "hair-PONYTAIL"):
        assert source.lookup_internal_hairstyle_profile(absent) is None


@pytest.fixture
def synthetic_snapshot():
    """Isolated positive eligibility fixture, with no production release meaning."""
    docs = {doc["doc_id"]: doc for doc in corpus.load_documents()}
    term = deepcopy(docs["term-hair-ponytail"])
    term.update(doc_id="term-hair-synthetic", canonical_id="hair-synthetic", status="published")
    provenance = {"source": "Synthetic fixture", "source_type": "INFERRED", "confidence": 0.5}
    term["provenance"] = provenance
    rules = []
    for ref in term["payload"]["profile"]["claim_references"]:
        rule = deepcopy(docs[ref["doc_id"]])
        rule["doc_id"] += "-synthetic"
        rule.update(status="published", provenance=dict(provenance))
        ref["doc_id"] = rule["doc_id"]
        rules.append(rule)
    return term, rules


@pytest.mark.parametrize("status", ["draft", "reviewed", "deprecated"])
def test_eligibility_preview_excludes_noncurrent_terms(synthetic_snapshot, status):
    term, rules = synthetic_snapshot
    term["status"] = status
    index = corpus.build_index([term, *rules])
    assert _project_hairstyle_profile(index, "hair-synthetic")["status"] == status
    assert _project_hairstyle_profile(index, "hair-synthetic", eligibility_preview=True) is None


@pytest.mark.parametrize("essential", [True, False])
@pytest.mark.parametrize("change", ["missing", "stale", "unpublished", "missing-claim"])
def test_enrichment_preview_dependency_fallback(synthetic_snapshot, essential, change):
    term, rules = synthetic_snapshot
    index = corpus.build_index([term, *rules])
    preview = _project_hairstyle_profile(index, "hair-synthetic", eligibility_preview=True)
    assert len(preview["claims"]) == len(rules)
    ref = next(r for r in term["payload"]["profile"]["claim_references"] if r["essential"] is essential)
    target = index["by_id"][ref["doc_id"]]
    # Change the isolated snapshot after strict loading to exercise projection
    # fallback without loosening the corpus integrity contract.
    if change == "missing":
        del index["by_id"][target["doc_id"]]
    elif change == "stale":
        target["version"] += 1
    elif change == "missing-claim":
        target["claims"] = []
    else:
        target["status"] = "reviewed"
    preview = _project_hairstyle_profile(index, "hair-synthetic", eligibility_preview=True)
    if essential:
        assert preview is None
    else:
        assert len(preview["claims"]) == len(rules) - 1
        assert target["doc_id"] not in {claim["doc_id"] for claim in preview["claims"]}


def test_preview_rechecks_rule_approval_on_each_projection(synthetic_snapshot):
    term, rules = synthetic_snapshot
    rule = rules[0]
    rule["provenance"]["confidence"] = None
    claim = rule["claims"][0]
    claim["support"] = "supported"
    claim["review"] = {
        "reviewer": "Synthetic fixture reviewer", "document_version": rule["version"],
        "reviewed_at": "2026-12-04T00:00:00Z",
    }
    index = corpus.build_index([term, *rules])
    by_id = index["by_id"]
    digest = corpus.qualitative_rule_digest(rule, by_id)
    approvals = {rule["doc_id"]: corpus.QualitativeRuleApproval(
        review_digest=digest, usage_digest=digest,
        release_digest=corpus.qualitative_rule_digest(rule, by_id, release=True),
    )}
    assert _project_hairstyle_profile(
        index, "hair-synthetic", eligibility_preview=True, qualitative_approvals=approvals,
    ) is not None
    approvals.clear()
    assert _project_hairstyle_profile(
        index, "hair-synthetic", eligibility_preview=True, qualitative_approvals=approvals,
    ) is None


def test_internal_association_keeps_catalog_and_recommendation_paths(source, monkeypatch):
    baseline = source.retrieve_hairstyle_looks()
    appearance = AppearanceProfile(faceShape="oval")
    expected = recommend_hairstyle(source, appearance)
    expected_codes = ["textured_quiff", "classic_pompadour", "side_part", "brushed_up_undercut"]
    assert [look.id for look in baseline] == expected_codes
    assert list(_current_appearance_options()["currentHairstyleId"]) == expected_codes
    for look in baseline:
        comparison = source.inspect_hairstyle_look_association(look.id)
        assert comparison["look"] == look
        association = comparison["association"]
        if look.id in expected_codes[:2]:
            assert association["qualification"] == "related"
            assert association["profile"]["status"] == "draft"
            assert association["profile"]["canonical_id"] == f"hair-{look.id.replace('_', '-')}"
        else:
            assert association is None
    assert source.inspect_hairstyle_look_association("missing") is None
    docs = [d for d in corpus.load_documents() if d["doc_id"] != "term-hair-textured-quiff"]
    monkeypatch.setattr(corpus, "load_documents", lambda: docs)
    assert source.inspect_hairstyle_look_association("textured_quiff") == {
        "look": baseline[0], "association": None,
    }
    assert source.retrieve_hairstyle_looks() == baseline
    assert recommend_hairstyle(source, appearance) == expected


def test_invalid_corpus_is_not_silently_repaired(source, monkeypatch):
    docs = [d for d in corpus.load_documents() if d["doc_id"] != "rule-hairstyle-arranged-ponytail-and-bun"]
    monkeypatch.setattr(corpus, "load_documents", lambda: docs)
    with pytest.raises(KnowledgeError, match="unknown document"):
        source.lookup_internal_hairstyle_profile("hair-ponytail")
    assert source.lookup_hairstyle_look("textured_quiff").id == "textured_quiff"
