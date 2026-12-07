"""K8R.1 shared construction coverage for the remaining beard profiles."""

from copy import deepcopy

import pytest

from app.application.grooming_pilot import CONDITIONAL, CONFLICT, SUPPORTED, WITHHELD
from app.infrastructure.external import knowledge
from tests.test_grooming_pilot import index, run, source


NEW_PROFILES = {
    "grooming-stubble": ("rule-grooming-stubble-construction", "stubble-family-construction", None),
    "grooming-designer-stubble": ("rule-grooming-stubble-construction", "designer-stubble-construction", "grooming-stubble"),
    "grooming-bandholz-beard": ("rule-grooming-beard-construction", "bandholz-beard-construction", "grooming-full-beard"),
    "grooming-chin-curtain-beard": ("rule-grooming-beard-construction", "chin-curtain-construction", None),
    "grooming-chin-strap-beard": ("rule-grooming-beard-construction", "chin-strap-construction", None),
    "grooming-ducktail-beard": ("rule-grooming-beard-construction", "ducktail-beard-construction", "grooming-full-beard"),
    "grooming-garibaldi-beard": ("rule-grooming-beard-construction", "garibaldi-beard-construction", "grooming-full-beard"),
    "grooming-long-boxed-beard": ("rule-grooming-beard-construction", "boxed-beard-construction", "grooming-full-beard"),
    "grooming-rounded-beard": ("rule-grooming-beard-construction", "rounded-beard-construction", "grooming-full-beard"),
    "grooming-squared-beard": ("rule-grooming-beard-construction", "squared-beard-construction", "grooming-full-beard"),
    "grooming-verdi-beard": ("rule-grooming-beard-construction", "verdi-beard-construction", "grooming-full-beard"),
    "grooming-anchor-beard": ("rule-grooming-goatee-construction", "anchor-construction", None),
    "grooming-balbo-beard": ("rule-grooming-goatee-construction", "balbo-construction", None),
    "grooming-extended-goatee": ("rule-grooming-goatee-construction", "extended-goatee-construction", None),
    "grooming-chevron-moustache": ("rule-grooming-moustache-construction", "chevron-moustache-construction", "grooming-natural-moustache"),
    "grooming-english-moustache": ("rule-grooming-moustache-construction", "english-moustache-construction", "grooming-natural-moustache"),
    "grooming-handlebar-moustache": ("rule-grooming-moustache-construction", "handlebar-moustache-construction", "grooming-natural-moustache"),
    "grooming-pencil-moustache": ("rule-grooming-moustache-construction", "pencil-moustache-construction", "grooming-natural-moustache"),
    "grooming-walrus-moustache": ("rule-grooming-moustache-construction", "walrus-moustache-construction", "grooming-natural-moustache"),
    "grooming-sideburns": ("rule-grooming-sideburns-and-mutton-chops-construction", "sideburns-family-construction", None),
    "grooming-extended-sideburns": ("rule-grooming-sideburns-and-mutton-chops-construction", "extended-sideburns-construction", "grooming-sideburns"),
    "grooming-mutton-chops": ("rule-grooming-sideburns-and-mutton-chops-construction", "mutton-chops-construction", None),
}

KNOWLEDGE_ONLY = {
    "grooming-medium-stubble": "family-only stubble construction; no variation-specific length or regional condition",
    "grooming-heavy-stubble": "family-only stubble construction; no variation-specific length or regional condition",
    "grooming-goatee-with-moustache": "upper-lip connection is an unresolved choice in the exact construction",
    "grooming-petite-goatee": "moustache and connection are optional or unrecorded; 2-3 cm width is not represented",
    "grooming-natural-moustache": "supporting family concept, not one named moustache construction",
}


def _observed(profile):
    construction = profile["construction"]
    observations = {}
    for name, requirement in construction.get("regions", {}).items():
        item = {"clear_view": True}
        for field in ("coverage", "length", "connection", "edge"):
            if requirement.get(field) is not None:
                item[field] = requirement[field]
        observations[name] = item
    if construction.get("edge") is not None:
        observations.setdefault("overall", {"clear_view": True})["edge"] = construction["edge"]
    return observations


@pytest.mark.parametrize("canonical,doc_id,claim_id,parent", [
    (canonical, *details) for canonical, details in NEW_PROFILES.items()
])
def test_new_profiles_use_exact_construction_and_shared_evaluator(source, canonical, doc_id, claim_id, parent):
    profile = source.lookup_internal_grooming_profile(canonical)
    assert profile and profile["complete"] and profile["construction"]
    if parent:
        assert profile["variant_of"]["canonical_id"] == parent
    else:
        assert "variant_of" not in profile
    claim = next(item for item in profile["claims"] if item["doc_id"] == doc_id and item["claim_id"] == claim_id)
    assert claim["essential"] and claim["role"] == "construction"
    result = run(source, profiles=(canonical,), regions=_observed(profile))["beard"][0]
    assert result["coverage"] == "executable"
    assert result["status"] != WITHHELD
    assert result["dimensions"]["physical"]["status"] in (SUPPORTED, CONDITIONAL)
    assert result["canonical_id"] == canonical
    assert result["internal_only"] is True and result["customer_eligible"] is False


@pytest.mark.parametrize("canonical,reason", KNOWLEDGE_ONLY.items())
def test_remaining_profiles_stay_knowledge_only_without_invented_interpretation(source, canonical, reason):
    result = run(source, profiles=(canonical,))["beard"][0]
    assert result["coverage"] == "knowledge_only"
    assert result["status"] == "knowledge_only"
    assert result["construction"]
    assert "dimensions" not in result
    assert not result["customer_eligible"]
    assert reason


def test_full_beard_variation_distinguishes_length_and_keeps_alternatives_honest(source):
    profile = source.lookup_internal_grooming_profile("grooming-bandholz-beard")
    short = run(source, profiles=("grooming-bandholz-beard",),
                regions={**_observed(profile), "overall": {"coverage": "full", "length": "short", "clear_view": True}})["beard"][0]
    assert short["dimensions"]["physical"]["status"] == CONFLICT
    assert short["alternatives_status"] == "unavailable"
    assert not short["alternatives"]


def test_chin_curtain_preserves_a_protected_moustache(source):
    profile = source.lookup_internal_grooming_profile("grooming-chin-curtain-beard")
    result = run(source, profiles=("grooming-chin-curtain-beard",), regions=_observed(profile),
                 protected=["moustache"])["beard"][0]
    assert result["dimensions"]["preservation"]["status"] == CONFLICT
    assert not any(finding["status"] == SUPPORTED for finding in result["dimensions"]["preservation"]["findings"])


def test_missing_variation_evidence_is_not_filled_from_parent(index, monkeypatch):
    fixture = deepcopy(index)
    term = fixture["by_canonical"][("term", "grooming-bandholz-beard")]
    term["payload"]["profile"]["claim_references"][0]["claim_id"] = "missing-variation-construction"
    monkeypatch.setattr(knowledge, "_load_corpus_index", lambda: fixture)
    result = run(knowledge.CatalogKnowledgeSource(), profiles=("grooming-bandholz-beard",))["beard"][0]
    assert result["coverage"] == "executable"
    assert result["status"] == WITHHELD
    assert result["construction"] is None
    assert result["transformation"] == []
    assert all(dimension["status"] == WITHHELD for dimension in result["dimensions"].values())
