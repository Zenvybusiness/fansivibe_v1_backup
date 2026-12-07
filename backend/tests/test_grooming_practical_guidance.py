"""K8R.2 contextual General Grooming behavior against actual draft evidence."""

import pytest

from app.application.grooming_pilot import CONDITIONAL, CONFLICT, NEEDS, WITHHELD
from tests.test_grooming_pilot import general, index, region, run, source

BROW = {"regions": {"brows": {"clear_view": True}}}
SHAVE = {
    "tools": ["manual_razor"],
    "regions": {"chin": region()},
    "product_tolerance": "tolerated",
}


@pytest.mark.parametrize(
    "tools,expected",
    [(["comb"], CONDITIONAL), ([], CONFLICT), (None, NEEDS), (["manual_razor"], CONFLICT)],
)
def test_tool_status_and_no_purchase_alternative(source, tools, expected):
    result = general(source, "tools", requested_activity="eyebrow_refinement",
                     tools=tools, preferences={"max_budget": 0}, **BROW)
    assert result["coverage"] == "supporting" and result["status"] == expected
    task = result["activity_assessment"]
    if expected == CONDITIONAL:
        assert task["activities"][0]["required_resources"] == ["comb"]
        assert task["activities"][1]["activity"] == "device_or_implement_care_after_use"
    elif expected == CONFLICT:
        assert result["alternatives"] and not task["activities"]
    else:
        assert any(gap["key"] == "tools" for gap in result["missing_information"])


@pytest.mark.parametrize("products,optional", [
    (["shave_prep", "post_grooming_product"], True), (["shave_prep"], False),
])
def test_product_categories_existing_resources_and_tolerance(source, products, optional):
    result = general(source, "products", "chin", requested_activity="clean_shaven",
                     existing_products=products, avoid_purchases=True, **SHAVE)
    task = result["activity_assessment"]
    assert task["activities"][0]["required_resources"] == ["manual_razor", "shave_prep"]
    assert bool(task["optional_activities"]) is optional
    assert any("existing resources only" in finding["reason"] for finding in result["findings"])
    assert any("shaving cream or gel" in finding["reason"] for finding in result["findings"])


@pytest.mark.parametrize("cadence,prefs,expected", [
    ("daily", {"daily_styling_minutes": 5}, CONDITIONAL),
    ("daily", {"daily_styling_minutes": 0}, CONFLICT),
    ("periodic", {"weekly_maintenance_minutes": 0}, CONFLICT),
    ("periodic", {"weekly_maintenance_minutes": 5}, CONDITIONAL),
    ("as_needed", {"daily_styling_minutes": 0, "max_budget": 0}, CONDITIONAL),
    ("one_time", {"daily_styling_minutes": 0, "weekly_maintenance_minutes": 0}, CONDITIONAL),
    ("unresolved", {}, NEEDS),
])
def test_routine_respects_explicit_cadence(source, cadence, prefs, expected):
    result = general(source, "routine", activities=["eyebrow_refinement"], tools=["brow_brush"],
                     cadence=cadence, preferences=prefs, current_routine=["daily"], **BROW)
    assert result["coverage"] == "composed" and result["status"] == expected
    if expected == CONDITIONAL:
        assert result["activities"][0]["frequency"] == cadence
    else:
        assert not result["activities"]


@pytest.mark.parametrize("claim,expected", [
    ("recurring-discomfort-limits-contact", WITHHELD),
    ("moisturizer-and-retained-hair-conditioning", CONDITIONAL),
])
def test_comfort_safeguard_required_but_optional_product_evidence_is_optional(source, monkeypatch, claim, expected):
    original = source.retrieve_internal_general_grooming

    def without_claim(**kwargs):
        pack = original(**kwargs)
        return {**pack, "claims": [item for item in pack["claims"] if item["claim_id"] != claim]}

    monkeypatch.setattr(source, "retrieve_internal_general_grooming", without_claim)
    output = run(source, general=(("clean_shaven", "chin"),),
                 reported_discomfort="recurring" if expected == WITHHELD else "none",
                 existing_products=["shave_prep", "post_grooming_product"], **SHAVE)
    task = output["general"][0]
    assert task["status"] == expected
    assert not task["optional_activities"] and not output["follow_up_questions"]
    assert bool(task["activities"]) is (expected == CONDITIONAL)
    assert all(item["claim_id"] != claim for item in task["supporting_claims"])


def test_practical_constraints_reuse_confirmed_workplace_and_inventory(source):
    result = general(source, "practical_constraints", requested_activity="retained_stubble",
                     workplace="clean_shaven_only", tools=["guarded_trimmer"],
                     preferences={"max_budget": 0, "budget_currency": "INR"})
    assert result["status"] == CONFLICT
    assert not result["missing_information"] and not result["activities"]
    assert {item["claim_id"] for item in result["supporting_claims"]} == {
        "zero-budget-and-tool-inventory", "confirm-workplace-and-skill-constraints",
    }


def test_routine_without_requested_cadence_does_not_invent_schedule(source):
    output = run(source, general=(("routine", "chin"),), activities=["clean_shaven"],
                 existing_products=["shave_prep"], **SHAVE)
    result = output["general"][0]
    assert result["tasks"][0]["region"] == "chin"
    assert not result["activities"]
    assert [question["key"] for question in output["follow_up_questions"]] == ["cadence"]


def test_product_question_does_not_invent_compatibility(source):
    result = general(source, "products", requested_activity="eyebrow_refinement",
                     tools=["brow_brush"], existing_products=["post_grooming_product"], **BROW)
    assert result["status"] == WITHHELD
    assert not result["supporting_claims"]
    assert result["activity_assessment"]["activities"]


def test_combined_deduplicates_unknown_shared_tool_inventory(source):
    output = run(source, general=(("combined_minimal", None),),
                 activities=["eyebrow_refinement", "sideburn_refinement"],
                 regions={"brows": {"clear_view": True}, "sideburns": {"clear_view": True}},
                 technique_scope_confirmed=True)
    assert [item["key"] for item in output["follow_up_questions"]] == ["tools"]
    assert not output["general"][0]["activities"]


def test_combined_keeps_independent_activity_when_technique_evidence_is_missing(source, monkeypatch):
    original = source.retrieve_internal_general_grooming

    def without_sideburn_pin(**kwargs):
        pack = original(**kwargs)
        return {**pack, "claims": [item for item in pack["claims"]
                                  if item["claim_id"] != "sideburn-edge-keep-endpoint"]}

    monkeypatch.setattr(source, "retrieve_internal_general_grooming", without_sideburn_pin)
    output = run(source, general=(("combined_minimal", None),),
                 activities=["eyebrow_refinement", "sideburn_refinement"], tools=["comb", "detail_trimmer"],
                 regions={"brows": {"clear_view": True}, "sideburns": {"clear_view": True}},
                 technique_scope_confirmed=True)
    result = output["general"][0]
    assert [task["status"] for task in result["tasks"]] == [CONDITIONAL, WITHHELD]
    assert all(activity["regions"] == ["brows"] for activity in result["activities"])
    assert result["activities"] and not output["follow_up_questions"]


def test_held_activity_does_not_suppress_shared_question_for_another_activity(source):
    output = run(source, general=(("combined_minimal", None),),
                 activities=["sideburn_refinement", "eyebrow_refinement"],
                 regions={"brows": {"clear_view": True}, "sideburns": {"clear_view": False}},
                 technique_scope_confirmed=True)
    result = output["general"][0]
    assert [task["status"] for task in result["tasks"]] == [CONFLICT, NEEDS]
    assert [item["key"] for item in output["follow_up_questions"]] == ["tools"]
