from copy import deepcopy

import pytest

from app.data.ffo import corpus, grooming_access
from app.infrastructure.external import knowledge


@pytest.fixture(scope="module")
def index():
    return corpus.build_index(corpus.load_documents())


@pytest.fixture
def source(monkeypatch, index):
    monkeypatch.setattr(knowledge, "_load_corpus_index", lambda: index)
    return knowledge.CatalogKnowledgeSource()


def claim_by_id(result, claim_id):
    return next(item for item in result["claims"] if item["claim_id"] == claim_id)


def test_all_38_profiles_are_exact_and_ordered(source, index):
    profiles = source.retrieve_internal_grooming_profiles()
    expected = sorted(canonical for (_, canonical), term in index["by_canonical"].items()
                      if term.get("entity_kind") == "grooming")
    assert len(expected) == 38
    assert [profile["canonical_id"] for profile in profiles] == expected
    assert all(profile["complete"] for profile in profiles)
    assert source.lookup_internal_grooming_profile("Short Boxed Beard") is None
    assert source.lookup_internal_grooming_profile("hair-french-crop") is None


def test_short_boxed_construction_growth_and_guidance(source):
    result = source.lookup_internal_grooming_profile("grooming-short-boxed-beard")
    assert result["construction"]["regions"]["overall"]["length"] == "short"
    assert result["construction"]["regions"]["neckline"]["edge"] == "defined"
    assert claim_by_id(result, "boxed-beard-construction")["essential"]
    assert claim_by_id(result, "full-beard-regional-requirement")["revision"] == 2
    assert claim_by_id(result, "lower-outline-shape")["applicability"] == "conditional"
    assert claim_by_id(result, "maintenance-routine-is-customer-specific")["role"] == "maintenance"
    assert claim_by_id(result, "neckline-landmark-not-universal")["claim"]["limitations"]


def test_friendly_chops_preserve_the_connected_moustache(source):
    result = source.lookup_internal_grooming_profile("grooming-friendly-mutton-chops")
    assert result["variant_of"]["canonical_id"] == "grooming-mutton-chops"
    assert result["construction"]["regions"]["moustache"]["connection"] == "connected"
    assert claim_by_id(result, "friendly-mutton-chops-construction")["applicability"] == "construction"
    assert any(issue["claim_id"] == "mutton-chops-construction" for issue in result["issues"])
    assert "Friendly mutton chops retain" in claim_by_id(result, "narrower-styles-clear-specific-regions")["claim"]["statement"]


def test_goatees_keep_distinct_regions_and_uncertainty(source):
    classic = source.lookup_internal_grooming_profile("grooming-classic-goatee")
    circle = source.lookup_internal_grooming_profile("grooming-circle-beard")
    van_dyke = source.lookup_internal_grooming_profile("grooming-van-dyke-beard")
    assert classic["construction"]["regions"]["moustache"]["coverage"] == "none"
    assert classic["terminology_uncertainty"]
    assert circle["construction"]["regions"]["moustache"]["connection"] == "connected"
    assert van_dyke["construction"]["regions"]["moustache"]["connection"] == "disconnected"
    assert claim_by_id(classic, "goatee-regional-requirement")["applicability"] == "conditional"


def test_horseshoe_extensions_and_excluded_neckline(source):
    result = source.lookup_internal_grooming_profile("grooming-horseshoe-moustache")
    assert result["construction"]["regions"]["connectors"]["coverage"] == "partial"
    claim = claim_by_id(result, "moustache-regional-requirement")
    assert "two vertical cheek strips" in claim["claim"]["statement"]
    assert not any("neckline" in claim["claim_id"] for claim in result["claims"])


def test_clean_shaven_excludes_retained_hair_maintenance(source):
    result = source.lookup_internal_grooming_profile("grooming-clean-shaven")
    assert result["construction"]["regions"]["overall"]["coverage"] == "none"
    assert claim_by_id(result, "clean-shaven-does-not-prove-capacity")["claim"]["limitations"]
    assert claim_by_id(result, "manual-shave-for-close-finish")["applicability"] == "conditional"
    assert not any(claim["role"] == "maintenance" for claim in result["claims"])


def test_independent_brow_grooming_and_region_guard(source):
    result = source.retrieve_internal_general_grooming(objective="eyebrow_refinement", region="brows")
    assert "canonical_id" not in result
    assert claim_by_id(result, "preserve-arch-while-tidying")["revision"] == 1
    assert claim_by_id(result, "brow-trim-or-removal-is-precision-work")["claim"]["limitations"]
    mismatch = source.retrieve_internal_general_grooming(objective="eyebrow_refinement", region="chin")
    assert mismatch["claims"] == [] and mismatch["issues"][0]["reason"] == "unresolved_objective_region"


def test_independent_sideburn_refinement_and_sideburn_profile(source):
    result = source.retrieve_internal_general_grooming(region="sideburns")
    assert claim_by_id(result, "sideburn-edge-keep-endpoint")["role"] == "technique"
    assert not any("brow" in claim["claim_id"] for claim in result["claims"])
    sideburns = source.lookup_internal_grooming_profile("grooming-sideburns")
    assert sideburns["construction"]["regions"]["chin"]["coverage"] == "none"
    assert claim_by_id(sideburns, "sideburns-family-construction")["essential"]


def test_general_routines_have_no_beard_identity(source):
    result = source.retrieve_internal_general_grooming(objective="routine")
    conditions = claim_by_id(result, "compose-only-needed-activities")["claim"]["applicability"]["conditions"]
    assert "canonical_id" not in result and "construction" not in result
    assert set(conditions["frequency"]) == {"daily", "periodic", "as_needed"}
    assert "tolerated comfort products" in conditions["optional"]
    assert claim_by_id(result, "zero-budget-and-tool-inventory")["applicability"] == "conditional"


def test_technique_and_tool_conditions_remain_explicit(source):
    electric = claim_by_id(source.retrieve_internal_general_grooming(objective="clean_shaven"), "electric-shave-by-device-mode")
    assert "confirmed device use mode" in electric["claim"]["applicability"]["conditions"]["requires"]
    tools = claim_by_id(source.retrieve_internal_general_grooming(objective="tools"), "tool-care-follows-model-and-use")
    assert tools["applicability"] == "conditional"
    assert "permitted cleaning method" in tools["claim"]["applicability"]["conditions"]["requires"]


def test_exact_revision_two_claims_keep_source_and_evidence(source):
    for rule, claim_id in [
        ("growth-requirements", "sideburns-and-mutton-chops-regional-requirement"),
        ("transformations", "narrower-styles-clear-specific-regions"),
    ]:
        result = source.lookup_internal_grooming_claim(f"rule-grooming-{rule}", 2, claim_id)
        claim = result["claim"]
        assert result["issue"] is None and claim["revision"] == 2
        assert claim["document_status"] == "draft" and not claim["review_current"]
        assert claim["claim"]["applicability"]["conditions"] and claim["claim"]["evidence"]


def test_missing_essential_fails_closed(index):
    fixture = deepcopy(index)
    document = fixture["by_id"]["rule-grooming-beard-construction"]
    document["claims"] = [claim for claim in document["claims"] if claim["claim_id"] != "boxed-beard-construction"]
    profile = grooming_access.grooming_profile(fixture, "grooming-short-boxed-beard")
    assert not profile["complete"] and profile["construction"] is None and profile["claims"] == []
    assert profile["issues"][0]["reason"] == "missing_claim" and profile["issues"][0]["essential"]


def test_stale_revision_does_not_fall_back(source, index):
    result = source.lookup_internal_grooming_claim("rule-grooming-growth-requirements", 1, "moustache-regional-requirement")
    assert result["claim"] is None and result["issue"]["reason"] == "stale_revision"
    fixture = deepcopy(index)
    fixture["by_id"]["rule-grooming-goatee-construction"]["version"] = 2
    profile = grooming_access.grooming_profile(fixture, "grooming-classic-goatee")
    assert not profile["complete"] and profile["issues"][0]["reason"] == "stale_revision"


def test_missing_optional_support_is_explained(index):
    fixture = deepcopy(index)
    document = fixture["by_id"]["rule-grooming-beard-construction"]
    document["claims"] = [claim for claim in document["claims"] if claim["claim_id"] != "full-beard-family"]
    profile = grooming_access.grooming_profile(fixture, "grooming-short-boxed-beard")
    assert profile["complete"]
    assert any(issue["claim_id"] == "full-beard-family" and issue["reason"] == "missing_claim"
               and not issue["essential"] for issue in profile["issues"])


def test_conflicting_region_and_essential_claim_fail_closed(index, source):
    fixture = deepcopy(index)
    term = fixture["by_canonical"]["term", "grooming-friendly-mutton-chops"]
    term["payload"]["profile"]["construction"]["regions"]["moustache"] = {"coverage": "none"}
    result = grooming_access.grooming_profile(fixture, "grooming-friendly-mutton-chops")
    assert not result["complete"] and result["construction"] is None
    assert result["issues"][0]["reason"] == "conflicting_construction_evidence"
    soul_patch = source.lookup_internal_grooming_profile("grooming-soul-patch")
    assert soul_patch["construction"]["regions"]["under_lip"]["coverage"] == "full"
    assert soul_patch["construction"]["regions"]["chin"]["coverage"] == "none"


def test_unknown_knowledge_is_returned_with_null_evidence(source):
    result = source.retrieve_internal_general_grooming(objective="combined_minimal")
    unknown = claim_by_id(result, "missing-evidence-blocks-specific-guidance")
    assert unknown["applicability"] == "unresolved"
    assert unknown["claim"]["support"] == "unknown" and unknown["claim"]["evidence"] is None
    assert unknown["claim"]["limitations"] and not unknown["customer_eligible"]


def test_draft_ineligible_and_isolated_published_positive(source, index):
    canonical = "grooming-clean-shaven"
    profile = source.lookup_internal_grooming_profile(canonical)
    assert not profile["customer_eligible"] and all(not claim["customer_eligible"] for claim in profile["claims"])
    assert ("term", canonical) not in corpus.customer_canonical_index(index)["by_canonical"]
    fixture = deepcopy(index)
    for doc_id in ("term-grooming-clean-shaven", "rule-grooming-stubble-construction"):
        document = fixture["by_id"][doc_id]
        document["status"] = "published"
        document["provenance"]["confidence"] = 0.7
    assert grooming_access.grooming_profile(fixture, canonical)["customer_eligible"]
    fixture["by_id"]["rule-grooming-stubble-construction"]["status"] = "reviewed"
    assert not grooming_access.grooming_profile(fixture, canonical)["customer_eligible"]


def test_operational_ids_and_only_related_associations(source):
    looks = source.retrieve_grooming_looks()
    assert [look.id for look in looks] == [
        "structured_goatee", "classic_stubble", "full_beard", "goatee_with_mustache",
    ]
    for look in looks:
        inspected = source.inspect_grooming_look_association(look.id)
        assert inspected["look"] == look == source.lookup_grooming_look(look.id)
        assert inspected["association"]["qualification"] == "related"
        assert inspected["association"]["reason"]
    assert source.inspect_grooming_look_association("grooming-full-beard") is None
