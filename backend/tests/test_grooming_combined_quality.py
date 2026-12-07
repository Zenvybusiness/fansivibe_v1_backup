"""K8C.3 combined verification over actual local FFO projections."""
from copy import deepcopy

import pytest

from tests.test_grooming_pilot import (BOXED, CIRCLE, CLASSIC, FULL, VAN_DYKE, beard, general,
                               index, region, regions, run, source)
from app.application.grooming_pilot import CONDITIONAL, CONFLICT, NEEDS, PROFESSIONAL, SUPPORTED, WITHHELD
from app.infrastructure.external import knowledge


def test_regional_stubble_does_not_use_overall_coverage(source):
    result = general(source, "retained_stubble", "cheeks", regions={
        "overall": region(), "cheeks": {"coverage": "none", "clear_view": True},
    }, tools=["guarded_trimmer"])
    assert result["status"] == CONFLICT and not result["activities"]


def test_absence_cannot_satisfy_required_connection(source):
    observed = regions(length="medium")
    observed["sideburns"] = {"coverage": "none"}
    result = beard(source, regions=observed)
    assert result["dimensions"]["physical"]["status"] == CONFLICT


def test_combined_competing_finishes_are_held(source):
    result = run(source, general=(("clean_shaven", "chin"), ("retained_stubble", "chin")),
                 regions={"chin": region(), "overall": region()}, tools=["electric_shaver", "guarded_trimmer"],
                 electric_mode="dry")
    assert all(item["status"] == CONFLICT and not item["activities"] for item in result["general"])
    assert not result["follow_up_questions"]


def test_temporary_coverage_does_not_override_confirmed_absence(source):
    style = {"beard_present": False, "_provenance_beard_present": {
        "value": False, "source": "user", "confirmed_by_user": True,
    }}
    result = run(source, style=style, general=(("retained_stubble", "chin"), ("eyebrow_refinement", "brows")),
                 regions={"overall": region(), "chin": region(), "brows": {"clear_view": True}},
                 tools=["guarded_trimmer", "brow_brush"])
    stubble, brow = result["general"]
    assert result["inputs"]["appearance"]["beardPresent"]["value"] is False
    assert stubble["status"] == NEEDS and not stubble["activities"]
    assert any(g["key"] == "conflict:temporary_beard_presence" for g in stubble["missing_information"])
    assert brow["activities"]

def _mutated_index(index, case):
    if case not in {"R01", "R02", "R03", "R04", "R14"}:
        return index
    fixture = deepcopy(index)
    if case == "R01":
        fixture["by_id"]["rule-grooming-beard-construction"]["claims"] = []
    elif case == "R02":
        fixture["by_id"]["rule-grooming-goatee-construction"]["version"] = 2
    elif case == "R03":
        document = fixture["by_id"]["rule-grooming-facial-visual-effects"]
        document["claims"] = [c for c in document["claims"] if c["claim_id"] != "jaw-edge-definition"]
    elif case == "R04":
        document = fixture["by_canonical"]["term", "grooming-friendly-mutton-chops"]
        document["payload"]["profile"]["construction"]["regions"]["moustache"] = {"coverage": "none"}
    else:
        document = fixture["by_id"]["rule-general-grooming-practice-face-and-neck"]
        next(c for c in document["claims"] if c["claim_id"] == "electric-shave-by-device-mode")["support"] = "unknown"
    return fixture


def _confirmed(present):
    return {"beard_present": present, "_provenance_beard_present": {
        "value": present, "source": "user", "confirmed_by_user": True,
    }}


FULL_TOOLS = ["manual_razor", "guarded_trimmer", "detail_trimmer"]
PERIODIC = {"daily_styling_minutes": 0, "weekly_maintenance_minutes": 25, "max_budget": 0, "budget_currency": "INR"}
DISCONNECTED = {**regions(connection="disconnected", cheeks="partial"),
                "connectors": {"coverage": "none", "clear_view": True}}
BROW = {"regions": {"brows": {"clear_view": True}}, "tools": ["brow_brush"], "protected": ["brow_arch"]}
ELECTRIC = {"regions": {"chin": region()}, "tools": ["electric_shaver"], "electric_mode": "dry"}
MUTTON = "grooming-friendly-mutton-chops"
HAIR_COORDINATION = {"structured_goals": [
    {"status": "in_progress", "category": "beard", "desiredChanges": "Hair-and-beard coordination"},
]}

# Each row is an actual evaluator request. Expected outputs include status,
# preservation, and activity checks rather than assertions about source text alone.
CASES = {
    "B01": ({"profiles": (FULL, CLASSIC, VAN_DYKE), "style": _confirmed(True), "regions": DISCONNECTED,
             "protected": ["moustache"], "tools": FULL_TOOLS}, (CONFLICT, CONFLICT, CONDITIONAL)),
    "B02": ({"profiles": (BOXED,), "regions": regions(), "desired": ["jaw_definition"], "tools": FULL_TOOLS}, (CONDITIONAL,)),
    "B03": ({"profiles": (CIRCLE,), "regions": DISCONNECTED, "tools": FULL_TOOLS}, (CONFLICT,)),
    "B04": ({"profiles": (FULL,), "style": _confirmed(False), "recently_shaved": True, "regions": {
        area: {"coverage": "none"} for area in ("overall", "cheeks", "jawline", "chin", "moustache", "sideburns")}}, (CONDITIONAL,)),
    "B05": ({"profiles": (FULL,), "regions": regions(length="medium"), "desired": ["fuller_appearance"]}, (CONDITIONAL,)),
    "B06": ({"profiles": (BOXED,), "regions": regions(length="long"), "protected": ["moustache", "chin_length"], "tools": FULL_TOOLS}, (CONFLICT,)),
    "B07": ({"profiles": (BOXED,), "regions": regions(), "preferences": {"dislikes": "sharp outlines"}}, (CONFLICT,)),
    "B08": ({"profiles": (BOXED,), "regions": regions(length="long"), "preferences": PERIODIC,
             "tools": ["guarded_trimmer", "detail_trimmer"]}, (CONDITIONAL,)),
    "B09": ({"profiles": (FULL,), "style": _confirmed(True), "regions": regions(length="medium"),
             "observations": {"beardPresent": {"value": False, "status": "estimated", "source": "vision"}}}, (NEEDS,)),
    "B10": ({"profiles": (FULL, CIRCLE)}, (NEEDS, NEEDS)),
    "B11": ({"profiles": (CLASSIC,), "style": {"current_beard_style_id": "structured_goatee",
             "_provenance_current_beard_style_id": {"source": "user", "value": "structured_goatee"}}}, (NEEDS,)),
    "B12": ({"profiles": (MUTTON,), "regions": {"cheeks": region(length="medium"), "jawline": region(length="medium"),
             "chin": {"coverage": "none"}, "moustache": region(length="medium", connection="connected")},
             "protected": ["moustache"]}, (CONDITIONAL,)),
    "B13": ({"profiles": ("grooming-horseshoe-moustache", "grooming-soul-patch"),
             "regions": {"moustache": region(length="long"), "connectors": region("partial", "medium", connection="connected"),
                         "cheeks": {"coverage": "none"}, "chin": {"coverage": "none"}, "under_lip": region(),
                         "neckline": {"coverage": "full", "clear_view": False}}}, (CONDITIONAL, CONDITIONAL)),
    "B14": ({"profiles": (FULL,), "regions": regions(length="medium"), "preferences": HAIR_COORDINATION}, (CONDITIONAL,)),
    "G01": ({"general": (("clean_shaven", "chin"),), **ELECTRIC}, (CONDITIONAL,)),
    "G02": ({"general": (("selective_removal", "cheeks"),), "regions": {"cheeks": region()},
             "tools": ["electric_shaver"], "electric_mode": "dry", "clear_regions": ["cheeks"],
             "protected": ["moustache", "chin_length"], "technique_scope_confirmed": True}, (CONDITIONAL,)),
    "G03": ({"general": (("eyebrow_refinement", "brows"),), **BROW, "no_cutting": True}, (CONDITIONAL,)),
    "G04": ({"general": (("eyebrow_refinement", "brows"),),
             **{**BROW, "regions": {"brows": {"clear_view": True, "asymmetry": "visible"}}}}, (CONDITIONAL,)),
    "G05": ({"general": (("sideburn_refinement", "sideburns"),), "regions": {"sideburns": {"clear_view": True}},
             "protected": ["sideburn_endpoints", "hairstyle"], "tools": ["detail_trimmer"], "technique_scope_confirmed": True}, (CONDITIONAL,)),
    "G06": ({"general": (("neckline_refinement", "neckline"),), "regions": {"neckline": {"clear_view": True}},
             "protected": ["beard"], "tools": ["detail_trimmer"], "technique_scope_confirmed": True}, (CONDITIONAL,)),
    "G07": ({"general": (("clean_shaven", "chin"),), **ELECTRIC, "reported_discomfort": "recurring"}, (PROFESSIONAL,)),
    "G08": ({"general": (("clean_shaven", "chin"), ("skin_comfort", None)), "regions": {"chin": region()},
             "tools": ["manual_razor", "shave_prep"]}, (NEEDS, NEEDS)),
    "G09": ({"general": (("clean_shaven", "chin"),), **ELECTRIC, "preferences": PERIODIC}, (CONDITIONAL,)),
    "G10": ({"general": (("clean_shaven", "chin"),), "regions": {"chin": region()}, "tools": ["electric_shaver"]}, (NEEDS,)),
    "G11": ({"general": (("combined_minimal", None),), "activities": ["eyebrow_refinement", "sideburn_refinement"],
             "regions": {"brows": {"clear_view": True}, "sideburns": {"clear_view": True}},
             "tools": ["brow_brush", "detail_trimmer"], "technique_scope_confirmed": True, "preferences": PERIODIC}, (CONDITIONAL,)),
    "G12": ({"general": (("retained_stubble", "chin"),), "workplace": "clean_shaven_only"}, (CONFLICT,)),
    "G13": ({"general": (("eyebrow_refinement", "brows"), ("sideburn_refinement", "sideburns")), **BROW, "no_cutting": True}, (CONDITIONAL, CONFLICT)),
    "G14": ({"general": (("clean_shaven", "chin"), ("retained_stubble", "chin")), **ELECTRIC,
             "preferences": {"appearance_boundaries": "preserve the shape from my last event"}}, (CONFLICT, CONFLICT)),
    "R01": ({"profiles": (BOXED,)}, (WITHHELD,)),
    "R02": ({"profiles": (CLASSIC,)}, (WITHHELD,)),
    "R03": ({"profiles": (BOXED,), "desired": ["jaw_definition"], "regions": regions(),
             "tools": FULL_TOOLS}, (CONDITIONAL,)),
    "R04": ({"profiles": (MUTTON,)}, (WITHHELD,)),
    "R05": ({"general": (("combined_minimal", None),), "activities": ["eyebrow_refinement"], **BROW}, (CONDITIONAL,)),
    "R06": ({"profiles": ("grooming-bandholz-beard",), "regions": regions(length="long")}, (CONDITIONAL,)),
    "R07": ({"general": (("eyebrow_refinement", "chin"),)}, (NEEDS,)),
    "R08": ({"general": (("eyebrow_refinement", "brows"),), **BROW,
             "preferences": {"appearance_boundaries": "preserve the shape from my last event"}}, (NEEDS,)),
    "R09": ({"style": _confirmed(False), "general": (("retained_stubble", "chin"), ("eyebrow_refinement", "brows")),
             "regions": {"chin": region(), "brows": {"clear_view": True}}, "tools": ["guarded_trimmer", "brow_brush"]}, (NEEDS, CONDITIONAL)),
    "R10": ({"profiles": (FULL,), "regions": DISCONNECTED, "tools": FULL_TOOLS, "protected": ["moustache"]}, (CONFLICT,)),
    "R11": ({"profiles": (BOXED,), "excluded_profiles": [BOXED], "general": (("eyebrow_refinement", "brows"),), **BROW}, (CONFLICT, CONDITIONAL)),
    "R12": ({"profiles": (FULL, CIRCLE), "general": (("neckline_refinement", "neckline"),)}, (NEEDS, NEEDS, NEEDS)),
    "R13": ({"profiles": (FULL,), "general": (("eyebrow_refinement", "brows"),), **BROW}, (NEEDS, CONDITIONAL)),
    "R14": ({"general": (("clean_shaven", "chin"),), **ELECTRIC}, (WITHHELD,)),
    "PROFILE-natural-full": ({"profiles": ("grooming-natural-full-beard",), "regions": regions(length="medium")}, (CONDITIONAL,)),
    "PROFILE-clean-shaven": ({"profiles": ("grooming-clean-shaven",), "style": _confirmed(False), "regions": {
        area: {"coverage": "none", "clear_view": True} for area in ("overall", "cheeks", "chin", "moustache")
    }}, (CONDITIONAL,)),
    "PROFILE-light-stubble": ({"profiles": ("grooming-light-stubble",),
                               "regions": {"overall": region("full", "stubble")}}, (CONDITIONAL,)),
}


@pytest.fixture(scope="module")
def audit(index):
    result = {}
    for case, (inputs, _) in CASES.items():
        with pytest.MonkeyPatch.context() as patch:
            snapshot = _mutated_index(index, case)
            patch.setattr(knowledge, "_load_corpus_index", lambda: snapshot)
            result[case] = run(knowledge.CatalogKnowledgeSource(), **inputs)
    return result


@pytest.mark.parametrize("case", CASES)
def test_combined_scenarios(case, audit):
    result = audit[case]
    outcomes = result["beard"] + result["general"]
    assert tuple(entry["status"] for entry in outcomes) == CASES[case][1]
    assert all(not entry["customer_eligible"] for entry in outcomes)
    assert len(result["follow_up_questions"]) <= 3
    assert len({q["question"] for q in result["follow_up_questions"]}) == len(result["follow_up_questions"])
    for entry in outcomes:
        if entry["status"] in (WITHHELD, PROFESSIONAL) or entry["status"] == CONFLICT and not entry.get("tasks"):
            assert not entry.get("activities")
        assert entry["alternatives_status"] == ("conditional" if entry["alternatives"] else "unavailable")


def test_combined_outcome_details(audit):
    beard_case = lambda case: audit[case]["beard"][0]
    general_case = lambda case: audit[case]["general"][0]
    assert [a["canonical_id"] for a in beard_case("B01")["alternatives"]] == [VAN_DYKE]
    assert beard_case("B02")["dimensions"]["visual"]["status"] == CONDITIONAL
    assert beard_case("B05")["dimensions"]["physical"]["status"] == SUPPORTED
    assert "conflict" in audit["B09"]["inputs"]["appearance"]["beardPresent"]
    assert not beard_case("B11")["transformation"]
    assert audit["B11"]["inputs"]["appearance"]["currentBeardStyleId"]["state"] == "manual"
    assert beard_case("B12")["dimensions"]["physical"]["status"] == SUPPORTED
    assert all(r["dimensions"]["physical"]["status"] == SUPPORTED for r in audit["B13"]["beard"])
    assert not any("neckline:" in g["key"] for r in audit["B13"]["beard"] for g in r["missing_information"])
    effect, = beard_case("B14")["dimensions"]["visual"]["findings"]
    assert effect["unresolved_evidence"][0]["claim"]["support"] == "unknown" and not effect["evidence"]
    assert general_case("G02")["activities"][0]["regions"] == ["cheeks"]
    assert any("observed asymmetry" in finding["reason"] for finding in general_case("G04")["findings"])
    assert all(item["activity"] != "manual_shave" for item in general_case("G07")["activities"])
    assert {item["frequency"] for item in general_case("G11")["activities"]} == {"periodic", "as_needed"}
    assert beard_case("R03")["dimensions"]["visual"]["status"] == NEEDS
    assert any(c["claim"]["support"] == "unknown" for c in general_case("R05")["projected_only_claims"])
    assert beard_case("R06")["dimensions"]["physical"]["status"] == SUPPORTED
    assert not audit["R11"]["follow_up_questions"]
    assert len(audit["R12"]["follow_up_questions"]) == 3
    assert sum(len(r["missing_information"]) for r in audit["R12"]["beard"]) > 3
    assert not general_case("R14")["activities"]
    assert all(beard_case(case)["dimensions"]["physical"]["status"] == SUPPORTED
               for case in ("PROFILE-natural-full", "PROFILE-clean-shaven", "PROFILE-light-stubble"))


def test_consumption_keeps_explicit_empty_false_zero_and_unverified(source):
    style = {
        "beard_present": False, "beard_density": "dense",
        "_provenance_beard_present": {"value": False, "source": "user", "confirmed_by_user": False},
    }
    preferences = {"daily_styling_minutes": 0, "weekly_maintenance_minutes": 0, "max_budget": 0}
    before = deepcopy((style, preferences))
    result = run(source, style=style, preferences=preferences, general=(("selective_removal", None),),
                 clear_regions=[], tools=[], no_cutting=False)
    inputs = result["inputs"]
    assert inputs["appearance"]["beardPresent"]["value"] is False
    assert inputs["appearance"]["beardPresent"]["state"] == "manual"
    assert inputs["appearance"]["beardDensity"]["state"] == "unverified"
    assert inputs["appearance"]["faceShape"]["state"] == "unknown"
    assert inputs["temporary"]["clear_regions"] == inputs["temporary"]["tools"] == []
    assert inputs["practical"]["daily_styling_minutes"] == inputs["practical"]["max_budget"] == 0
    assert result["general"][0]["status"] == SUPPORTED and not result["general"][0]["activities"]
    assert (style, preferences) == before


def test_irrelevant_region_does_not_block_an_independent_finish(source):
    result = run(source, general=(("clean_shaven", "chin"), ("retained_stubble", "brows")), **ELECTRIC)
    assert result["general"][0]["activities"]
    assert result["general"][1]["status"] == NEEDS


def test_routine_holds_only_conflicting_children(source):
    result = general(source, "combined_minimal", activities=["clean_shaven", "retained_stubble", "eyebrow_refinement"],
                     **BROW)
    assert [item["status"] for item in result["tasks"]] == [CONFLICT, CONFLICT, CONDITIONAL]
    assert {item["activity"] for item in result["activities"]} == {
        "reversible_brow_arrangement", "device_or_implement_care_after_use",
    }


def _walk_results(result):
    for entry in result["beard"] + result["general"]:
        yield entry
        yield from entry.get("tasks", ())


def test_audit_records_exact_pins_and_diagnostics(audit, index):
    """Print a compact reproducible evidence trace with pytest -s."""
    pins, projected, unknown, omitted = set(), set(), set(), set()
    for case, result in audit.items():
        snapshot = _mutated_index(index, case)
        outcomes = result["beard"] + result["general"]
        case_pins = set()
        for row in _walk_results(result):
            for name, target in (("supporting_claims", case_pins), ("projected_only_claims", projected)):
                for claim in row[name]:
                    pin = (claim["doc_id"], claim["revision"], claim["claim_id"])
                    actual = snapshot["by_id"][pin[0]]
                    assert actual["version"] == pin[1] and claim["claim"] in actual["claims"]
                    if name == "supporting_claims":
                        assert claim["claim"]["support"] in ("limited", "supported")
                    target.add(pin)
                    if claim["claim"].get("support") == "unknown":
                        unknown.add(pin)
            omitted.update(issue["reason"] for issue in row["knowledge_issues"])
        pins.update(case_pins)
        print(case, ",".join(item["status"] for item in outcomes),
              ", ".join(f"{doc}@{version}#{claim}" for doc, version, claim in sorted(case_pins))
              or "(no executed pins)")
    print("PIN_TOTALS", len(pins), "projected", len(projected), "unknown", len(unknown), "diagnostics", sorted(omitted))
    print("PINS", *(f"{doc}@{version}#{claim}" for doc, version, claim in sorted(pins)), sep="\n")
    for case in ("B10", "G08", "G10", "R12"):
        print("QUESTIONS", case, audit[case]["follow_up_questions"])
