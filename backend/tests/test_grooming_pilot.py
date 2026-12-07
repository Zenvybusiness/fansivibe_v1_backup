"""Executed offline K8C.2 scenarios against resolved FFO evidence."""

from copy import deepcopy

import pytest

from app.application.grooming_pilot import CONDITIONAL, CONFLICT, NEEDS, PROFESSIONAL, SUPPORTED, WITHHELD, evaluate_grooming
from app.application.grooming_pilot_context import GroomingContext
from app.data.ffo import corpus
from app.infrastructure.external import knowledge

FULL = "grooming-full-beard"
BOXED = "grooming-short-boxed-beard"
CLASSIC = "grooming-classic-goatee"
CIRCLE = "grooming-circle-beard"
VAN_DYKE = "grooming-van-dyke-beard"


@pytest.fixture(scope="module")
def index():
    return corpus.build_index(corpus.load_documents())


@pytest.fixture
def source(index, monkeypatch):
    monkeypatch.setattr(knowledge, "_load_corpus_index", lambda: index)
    return knowledge.CatalogKnowledgeSource()


def region(coverage="full", length="short", **extra):
    return {"coverage": coverage, "length": length, "clear_view": True, **extra}


def regions(connection="connected", length="short", cheeks="full"):
    return {
        "overall": region(length=length, edge="natural"),
        "cheeks": region(cheeks, length), "jawline": region(length=length),
        "chin": region(length=length), "under_lip": region(length=length),
        "moustache": region(length=length, connection=connection),
        "connectors": region(connection=connection), "sideburns": region(connection="connected"),
        "neckline": {"edge": "natural", "clear_view": True},
    }


def run(source, *, profiles=(), general=(), preferences=None, style=None, observations=None, **context):
    return evaluate_grooming(style or {}, preferences or {}, observations=observations, knowledge=source,
                            profiles=profiles, general=general, context=GroomingContext(**context))


def dim(result, name):
    return result["dimensions"][name]["status"]


def beard(source, canonical=FULL, **kwargs):
    return run(source, profiles=(canonical,), **kwargs)["beard"][0]


def general(source, objective, region_name=None, **kwargs):
    return run(source, general=((objective, region_name),), **kwargs)["general"][0]


def test_01_sparse_cheeks_fuller_chin(source):
    result = run(source, profiles=(FULL, CLASSIC), regions=regions(cheeks="partial"), desired=["chin_focus"],
                 tools=["manual_razor", "guarded_trimmer"])
    full, classic = result["beard"]
    assert dim(full, "physical") == CONFLICT
    assert dim(classic, "physical") == CONDITIONAL and dim(classic, "goal") == SUPPORTED
    assert any(alt["canonical_id"] == CLASSIC for alt in full["alternatives"])


def test_02_disconnected_moustache(source):
    observations = regions(connection="disconnected")
    observations["connectors"] = {"coverage": "none"}
    result = run(source, profiles=(CIRCLE, VAN_DYKE), regions=observations, tools=["manual_razor"])
    circle, separate = result["beard"]
    assert dim(circle, "physical") == CONFLICT
    assert dim(separate, "physical") == CONDITIONAL
    assert [item["canonical_id"] for item in circle["alternatives"]] == [VAN_DYKE]


def test_03_unknown_mouth_corner_connection(source):
    observations = regions()
    observations["connectors"].pop("connection")
    output = run(source, profiles=(CIRCLE,), regions=observations)
    assert dim(output["beard"][0], "physical") == NEEDS
    assert any(item["key"] == "connectors:connection" for item in output["follow_up_questions"])


def test_04_dense_regions_and_sufficient_length(source):
    result = beard(source, regions=regions(length="medium"))
    assert dim(result, "physical") == SUPPORTED
    assert result["status"] != CONFLICT
    assert result["construction"]["regions"]["chin"]["length"] == "medium"


def test_05_jaw_definition_stays_separate_from_feasibility(source):
    result = beard(source, BOXED, regions=regions(cheeks="partial"), desired=["jaw_definition"])
    assert dim(result, "physical") == CONFLICT and dim(result, "visual") == CONDITIONAL
    assert any(item["claim_id"] == "jaw-edge-definition" for item in result["supporting_claims"])


def test_06_fuller_appearance_is_a_visual_effect(source):
    result = beard(source, regions=regions(length="medium"), desired=["fuller_appearance"])
    assert dim(result, "visual") == CONDITIONAL
    finding, = result["dimensions"]["visual"]["findings"]
    assert "no growth increase" in finding["reason"]
    assert finding["evidence"][0]["claim_id"] == "lateral-width-option"


def test_07_recent_shave_does_not_establish_capacity(source):
    result = beard(source, regions={key: {"coverage": "none"} for key in (
        "overall", "cheeks", "jawline", "chin", "moustache", "sideburns",
    )}, recently_shaved=True)
    assert dim(result, "physical") == CONDITIONAL
    assert any(change["kind"] == "regrowth_unverified" for change in result["transformation"])
    assert not any(item["key"].endswith(":length") for item in result["missing_information"])


def test_08_preserve_moustache_during_transformation(source):
    result = beard(source, CLASSIC, regions=regions(), protected=["moustache"])
    assert dim(result, "preservation") == CONFLICT
    allowed = general(source, "selective_removal", "cheeks", regions=regions(),
                      protected=["moustache"], clear_regions=["cheeks"], tools=["electric_shaver"],
                      electric_mode="dry", technique_scope_confirmed=True)
    assert allowed["activities"][0]["regions"] == ["cheeks"]


def test_09_preserve_existing_chin_length(source):
    result = beard(source, BOXED, regions=regions(length="long"), protected=["chin_length"])
    assert dim(result, "preservation") == CONFLICT
    assert any(change["region"] == "chin" and change["kind"] == "shorten" for change in result["transformation"])


def test_10_avoid_sharp_outlines(source):
    result = beard(source, BOXED, regions=regions(), preferences={"dislikes": "sharp outlines"})
    assert dim(result, "preference") == CONFLICT


def test_11_daily_zero_and_separate_weekly_allowance(source):
    prefs = {"daily_styling_minutes": 0, "weekly_maintenance_minutes": 20}
    blocked = beard(source, regions=regions(length="medium"), preferences=prefs, cadence="daily")
    periodic = beard(source, regions=regions(length="medium"), preferences=prefs, cadence="periodic")
    assert dim(blocked, "practical") == CONFLICT
    assert dim(periodic, "practical") == CONDITIONAL and periodic["cadence"] == "periodic"


def test_12_confirmed_estimated_and_accepted_provenance(source):
    style = {"beard_density": "dense", "_provenance_beard_density": {
        "value": "dense", "source": "user", "confirmed_by_user": True,
    }, "beard_length_category": "medium", "_provenance_beard_length_category": {
        "value": "medium", "status": "estimated", "source": "vision", "confirmed_by_user": False,
    }}
    output = run(source, profiles=(FULL,), style=style,
                 observations={"beardDensity": {"value": "sparse", "status": "estimated", "source": "vision"}})
    density = output["inputs"]["appearance"]["beardDensity"]
    assert (density["state"], density["conflict"]["state"], density["coarse"]) == ("confirmed", "estimated", True)
    assert output["inputs"]["appearance"]["beardLengthCategory"]["state"] == "accepted_estimate"
    assert dim(output["beard"][0], "physical") == NEEDS


def test_13_independent_clean_shaven_objective(source):
    output = run(source, general=(("clean_shaven", "chin"),), regions={"chin": region()},
                 tools=["manual_razor", "shave_prep"], product_tolerance="tolerated")
    result, = output["general"]
    assert not output["beard"] and "canonical_id" not in result
    assert result["activities"][0]["activity"] == "manual_shave"


def test_14_brow_tidy_preserves_natural_arch(source):
    result = general(source, "eyebrow_refinement", protected=["brow_arch"],
                     regions={"brows": {"clear_view": True}}, tools=["brow_brush"])
    assert result["activities"][0]["activity"] == "reversible_brow_arrangement"
    assert result["alternatives"][0]["evidence"][0]["claim_id"] == "reversible-or-protected-alternatives"


def test_15_sideburn_refinement_keeps_endpoints(source):
    result = general(source, "sideburn_refinement", protected=["sideburn_endpoints"],
                     regions={"sideburns": {"clear_view": True}}, tools=["detail_trimmer"],
                     technique_scope_confirmed=True)
    assert result["activities"][0]["activity"] == "sideburn_perimeter_only"


def test_16_neckline_refinement_keeps_beard(source):
    result = general(source, "neckline_refinement", protected=["beard"],
                     regions={"neckline": {"clear_view": True}}, tools=["detail_trimmer"],
                     technique_scope_confirmed=True)
    assert result["activities"][0]["activity"] == "neck_edge_only"


def test_17_recurring_discomfort_gates_activity(source):
    result = general(source, "clean_shaven", "chin", reported_discomfort="recurring")
    assert result["status"] == PROFESSIONAL and result["activities"] == []
    assert result["findings"][0]["evidence"][0]["claim_id"] == "recurring-discomfort-limits-contact"


def test_18_zero_budget_uses_existing_limited_tools(source):
    result = general(source, "clean_shaven", "chin", preferences={"max_budget": 0, "budget_currency": "INR"},
                     regions={"chin": region()}, tools=["electric_shaver"], electric_mode="dry")
    assert result["activities"][0]["required_resources"] == ["electric_shaver"]
    assert any("Exclude purchases" in item["reason"] for item in result["findings"])


def test_19_unknown_tools_gate_guidance(source):
    result = general(source, "sideburn_refinement", regions={"sideburns": {"clear_view": True}},
                     technique_scope_confirmed=True)
    assert result["status"] == NEEDS and not result["activities"]
    assert any(item["key"] == "tools" for item in result["missing_information"])


def test_20_combined_routine_runs_only_requested_activities(source):
    result = general(source, "combined_minimal", activities=["eyebrow_refinement", "sideburn_refinement"],
                     regions={"brows": {"clear_view": True}, "sideburns": {"clear_view": True}},
                     tools=["brow_brush", "detail_trimmer"], technique_scope_confirmed=True)
    assert [task["objective"] for task in result["tasks"]] == ["eyebrow_refinement", "sideburn_refinement"]
    assert {item["activity"] for item in result["activities"]} == {
        "reversible_brow_arrangement", "sideburn_perimeter_only", "device_or_implement_care_after_use",
    }


def test_21_workplace_restriction_conflicts_with_appearance(source):
    output = run(source, general=(("retained_stubble", None),), workplace="clean_shaven_only")
    assert output["general"][0]["status"] == CONFLICT
    assert not output["follow_up_questions"]


def test_22_reversible_refinement_when_cutting_excluded(source):
    result = run(source, general=(("eyebrow_refinement", None), ("sideburn_refinement", None)), no_cutting=True,
                 regions={"brows": {"clear_view": True}}, tools=["brow_brush"])
    brow, sideburn = result["general"]
    assert brow["activities"][0]["activity"] == "reversible_brow_arrangement"
    assert sideburn["status"] == CONFLICT and not sideburn["activities"]
    assert not result["follow_up_questions"]


def test_23_missing_essential_claim(index, monkeypatch):
    fixture = deepcopy(index)
    fixture["by_id"]["rule-grooming-beard-construction"]["claims"] = []
    monkeypatch.setattr(knowledge, "_load_corpus_index", lambda: fixture)
    result = beard(knowledge.CatalogKnowledgeSource(), BOXED)
    assert result["status"] == WITHHELD and result["construction"] is None


def test_24_stale_exact_reference(index, monkeypatch):
    fixture = deepcopy(index)
    fixture["by_id"]["rule-grooming-goatee-construction"]["version"] = 2
    monkeypatch.setattr(knowledge, "_load_corpus_index", lambda: fixture)
    result = beard(knowledge.CatalogKnowledgeSource(), CLASSIC)
    assert result["status"] == WITHHELD
    assert any(issue["reason"] == "stale_revision" for issue in result["knowledge_issues"])


def test_25_missing_optional_effect_does_not_invent_guidance(index, monkeypatch):
    fixture = deepcopy(index)
    doc = fixture["by_id"]["rule-grooming-facial-visual-effects"]
    doc["claims"] = [item for item in doc["claims"] if item["claim_id"] != "jaw-edge-definition"]
    monkeypatch.setattr(knowledge, "_load_corpus_index", lambda: fixture)
    result = beard(knowledge.CatalogKnowledgeSource(), BOXED, desired=["jaw_definition"], regions=regions())
    assert result["construction"] and dim(result, "visual") == NEEDS
    assert not any(item["claim_id"] == "jaw-edge-definition" for item in result["supporting_claims"])


def test_26_alternative_with_protected_region_is_rejected(source):
    observations = regions(cheeks="partial", connection="disconnected")
    observations["connectors"] = {"coverage": "none"}
    result = beard(source, FULL, regions=observations, protected=["moustache"], tools=["manual_razor"])
    assert all(item["canonical_id"] != CLASSIC for item in result["alternatives"])
    assert any(item["canonical_id"] == VAN_DYKE for item in result["alternatives"])


def test_27_answered_question_is_not_repeated(source):
    output = run(source, general=(("sideburn_refinement", None),), tools=["detail_trimmer"],
                 regions={"sideburns": {"clear_view": True}}, technique_scope_confirmed=True)
    assert not output["follow_up_questions"]


def test_28_three_question_cap_preserves_all_gaps(source):
    output = run(source, profiles=(FULL, CIRCLE), general=(("neckline_refinement", None),),
                 preferences={"appearance_boundaries": "retain the longer hairs on the left edge"})
    assert len(output["follow_up_questions"]) == 3
    assert len({q["key"] for q in output["follow_up_questions"]}) == 3
    assert output["inputs"]["unmapped_requirements"]["appearance_boundaries"]
    assert sum(len(item["missing_information"]) for item in output["beard"]) > 3


def test_all_38_accessible_12_objectives_accounted_for_and_exact_evidence(source):
    profiles = source.retrieve_internal_grooming_profiles()
    objectives = (
        "clean_shaven", "retained_stubble", "selective_removal", "eyebrow_refinement",
        "sideburn_refinement", "neckline_refinement", "skin_comfort", "combined_minimal",
        "tools", "products", "routine", "practical_constraints",
    )
    output = run(source, profiles=tuple(p["canonical_id"] for p in profiles),
                 general=tuple((objective, None) for objective in objectives))
    assert len(output["beard"]) == 38 and len(output["general"]) == 12
    assert sum(item["coverage"] == "executable" for item in output["beard"]) == 33
    assert {item["canonical_id"] for item in output["beard"] if item["coverage"] == "knowledge_only"} == {
        "grooming-goatee-with-moustache", "grooming-heavy-stubble", "grooming-medium-stubble",
        "grooming-natural-moustache", "grooming-petite-goatee",
    }
    assert all(not item["customer_eligible"] for item in (*output["beard"], *output["general"]))
    for item in (*output["beard"], *output["general"]):
        for claim in item["supporting_claims"]:
            exact = source.lookup_internal_grooming_claim(claim["doc_id"], claim["revision"], claim["claim_id"])
            assert exact["claim"]["claim"] == claim["claim"]
        assert not {x["claim_id"] for x in item["supporting_claims"]} & {
            x["claim_id"] for x in item["projected_only_claims"]
        }
