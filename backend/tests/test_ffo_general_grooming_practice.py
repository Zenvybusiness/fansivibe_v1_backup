"""Knowledge-level checks for independent General Grooming practice."""

import pytest

from app.data.ffo import corpus


PREFIX = "rule-general-grooming-practice-"


@pytest.fixture(scope="module")
def index():
    return corpus.build_index(corpus.load_documents())


@pytest.mark.parametrize(
    "rule, claim_id, condition, expected, support",
    [
        ("face-and-neck", "manual-shave-for-close-finish", "objective", "closer finish", "supported"),
        ("face-and-neck", "guarded-shortening-retains-stubble", "objective", "retain visible stubble", "supported"),
        ("brows-and-sideburns", "brow-trim-or-removal-is-precision-work", "requires", "agreed arch and outline", "supported"),
        ("brows-and-sideburns", "sideburn-edge-keep-endpoint", "requires", "confirmed endpoint", "supported"),
        ("face-and-neck", "neck-edge-refine-with-beard-preserved", "preserve", "retained beard", "supported"),
        ("face-and-neck", "clear-outside-protected-outline", "requires", "confirmed keep and clear regions", "supported"),
        ("products-and-comfort", "recurring-discomfort-limits-contact", "requires", "reported area and reaction", "supported"),
        ("products-and-comfort", "unknown-tolerance-keeps-product-optional", "alternative", "known compatible product", "supported"),
        ("routines-and-constraints", "zero-daily-time-keeps-periodic-separate", "requires", "separate periodic allowance", "limited"),
        ("routines-and-constraints", "zero-budget-and-tool-inventory", "alternative", "confirmed compatible", "limited"),
        ("tools", "cutting-tools-by-selected-task", "requires", "compatible head, blade or guard", "supported"),
        ("routines-and-constraints", "zero-budget-and-tool-inventory", "requires", "actually available", "limited"),
        ("brows-and-sideburns", "arrange-brows-without-removal", "requires", "clean suitable brush or comb", "limited"),
        ("routines-and-constraints", "compose-only-needed-activities", "required", "applicable tool care", "limited"),
        ("routines-and-constraints", "reversible-or-protected-alternatives", "alternative", "omit the affected region", "limited"),
        ("routines-and-constraints", "missing-evidence-blocks-specific-guidance", "alternative", "otherwise defer", "unknown"),
    ],
    ids=[
        "clean-shaven", "light-stubble", "brow-arch", "sideburn-length",
        "neckline-and-beard", "preserve-moustache", "recurring-discomfort", "unknown-tolerance",
        "zero-daily-time", "zero-budget", "limited-tools", "unknown-tools",
        "reversible-arrangement", "combined-minimal-routine", "conflict", "missing-evidence",
    ],
)
def test_practice_scenario_conditions(index, rule, claim_id, condition, expected, support):
    doc = index["by_id"][PREFIX + rule]
    claim = next(claim for claim in doc["claims"] if claim["claim_id"] == claim_id)
    value = claim["applicability"]["conditions"][condition]
    assert expected in (" ".join(value) if isinstance(value, list) else value)
    assert claim["limitations"]
    assert claim["support"] == support
    assert bool(claim["evidence"]) == (support != "unknown")


def test_practice_rules_are_customer_ineligible(index):
    for doc in index["by_id"].values():
        if not doc["doc_id"].startswith(PREFIX):
            continue
        assert doc["version"] == 1 and doc["status"] == "draft"
        assert doc["provenance"]["confidence"] is None
        assert not corpus.is_customer_evidence(doc, index)
        for claim in doc["claims"]:
            assert claim["limitations"] and claim["applicability"]["conditions"]
            if claim["support"] == "unknown":
                assert claim["evidence"] is None
            else:
                assert claim["evidence"]
                assert all(
                    ref["doc_id"] in index["by_id"] if ref["kind"] == "local"
                    else ref["reference"].startswith("https://") and ref["locator"]
                    for ref in claim["evidence"]
                )


def test_selective_removal_respects_revision_pinned_construction(index):
    by_id = index["by_id"]
    term = by_id["term-grooming-friendly-mutton-chops"]
    assert term["version"] == 1
    profile = term["payload"]["profile"]
    assert profile["construction"]["regions"]["moustache"]["connection"] == "connected"
    pin, = profile["claim_references"]
    assert pin["claim_id"] == "friendly-mutton-chops-construction"
    assert by_id[pin["doc_id"]]["version"] == pin["revision"] == 1
    selective = next(
        claim for claim in by_id[PREFIX + "face-and-neck"]["claims"]
        if claim["claim_id"] == "clear-outside-protected-outline"
    )
    assert "pause if it conflicts with protected hair" in selective["applicability"]["conditions"]["preserve"]
    for doc_id, claim_id in [
        ("rule-grooming-growth-requirements", "sideburns-and-mutton-chops-regional-requirement"),
        ("rule-grooming-transformations", "narrower-styles-clear-specific-regions"),
    ]:
        assert {"kind": "local", "doc_id": doc_id} in selective["evidence"]
        doc = by_id[doc_id]
        assert doc["version"] == 2
        claim = next(claim for claim in doc["claims"] if claim["claim_id"] == claim_id)
        assert "Friendly mutton chops retain" in (
            claim["statement"] + " ".join(claim["applicability"]["conditions"].values())
        )


def test_routine_steps_and_zero_constraints_stay_distinct(index):
    doc = index["by_id"][PREFIX + "routines-and-constraints"]
    claims = {claim["claim_id"]: claim for claim in doc["claims"]}
    routine = claims["compose-only-needed-activities"]["applicability"]["conditions"]
    assert set(routine["frequency"]) == {"daily", "periodic", "as_needed"}
    assert "tolerated comfort products" in routine["optional"]
    assert set(routine["required"]).isdisjoint(routine["optional"])
    assert "zero daily allowance excludes a daily grooming step" in (
        claims["zero-daily-time-keeps-periodic-separate"]["statement"]
    )
    inventory = claims["zero-budget-and-tool-inventory"]["statement"]
    assert "zero budget rules out paid additions" in inventory
    assert "Treat unknown availability as unresolved" in inventory
