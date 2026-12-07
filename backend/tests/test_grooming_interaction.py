"""K8R.3 interaction tests over real local grooming projections and owner fixtures."""

from copy import deepcopy
from uuid import UUID

import pytest

from app.application.grooming_interaction import GroomingInteraction, GroomingSelection
from app.application.grooming_pilot import CONDITIONAL, CONFLICT, NEEDS
from app.application.grooming_pilot_context import GroomingContext
from app.domain.ports.repositories import UserProfileRecord
from tests.test_grooming_pilot import FULL, index, source


def selection(*objectives, profiles=(), **context):
    return GroomingSelection(profiles=profiles, general=objectives, context=GroomingContext(**context))


def owner(style=None, preferences=None):
    return UserProfileRecord(UUID(int=1), "Fixture", style or {}, preferences or {}, {}, {}, 1)


def test_guest_minimal_beard_uses_existing_prioritized_questions(source):
    result = GroomingInteraction.guest(selection(profiles=(FULL,)), knowledge=source)
    assert result.journey == "guest"
    assert result.resolved_inputs["appearance"]["beardPresent"]["state"] == "unknown"
    assert result.assessment["beard"][0]["status"] == NEEDS
    assert 0 < len(result.questions) <= 3
    assert len({question.key for question in result.questions}) == len(result.questions)
    assert all(question.affected == (FULL,) for question in result.questions)
    assert "inputs" not in result.assessment


def test_identity_values_cannot_select_owners_or_enter_guest_context(source):
    with pytest.raises(ValueError, match="owner_id"):
        GroomingSelection.model_validate({"general": [("eyebrow_refinement", None)], "owner_id": "other"})
    request = selection(("eyebrow_refinement", None), regions={"brows": {"clear_view": True}}, tools=["comb"])
    result = GroomingInteraction.guest(request, observations={"owner_id": "other"}, knowledge=source)
    assert result.resolved_inputs["appearance"]["beardPresent"]["state"] == "unknown"
    assert "other" not in repr(result.resolved_inputs)


def test_equivalent_guest_owner_and_irrelevant_conflicts_do_not_block_brow(source):
    request = selection(("eyebrow_refinement", None), regions={"brows": {"clear_view": True}}, tools=["comb"])
    guest = GroomingInteraction.guest(request, knowledge=source)
    record = owner({"beard_present": False, "beard_color": "black", "face_shape": "oval",
                    "_provenance_beard_present": {"value": False, "confirmed_by_user": True}})
    returning = GroomingInteraction.returning(request, owner=record, knowledge=source, observations={
        "beardPresent": {"value": True, "status": "estimated"},
        "faceShape": {"value": "round", "status": "estimated"},
    })
    assert returning.assessment == guest.assessment
    assert returning.questions == guest.questions == ()
    evidence = returning.resolved_inputs["appearance"]["beardPresent"]
    assert evidence["state"] == "confirmed" and evidence["value"] is False
    assert evidence["conflict"]["state"] == "estimated"


@pytest.mark.parametrize("state", ["outdated", "insufficient_evidence"])
def test_unusable_observation_has_no_executed_value(source, state):
    result = GroomingInteraction.guest(selection(profiles=(FULL,)), knowledge=source,
                                       observations={"beardPresent": {"value": True, "status": state}})
    presence = result.resolved_inputs["appearance"]["beardPresent"]
    assert (presence["state"], presence["value"]) == (state, None)


def test_shared_face_shape_and_existing_owner_requirements(source):
    record = owner({
        "facial_profile": {"subjects": {"face_shape": {"value": "oval", "status": "estimated"}}},
        "beard_length_category": "medium",
        "_provenance_beard_length_category": {"value": "medium", "status": "estimated", "confirmed_by_user": True},
    }, {"max_budget": 0, "daily_styling_minutes": 0,
        "structured_goals": [{"category": "beard", "status": "planned", "desiredOutcome": "reversible refinement",
                              "preserveCharacteristics": "preserve natural arch"}]})
    request = selection(("eyebrow_refinement", None), desired=["natural_outline"], cadence="as_needed",
                        regions={"brows": {"clear_view": True}}, tools=["comb"])
    snapshot = deepcopy((record, request.model_dump()))
    result = GroomingInteraction.returning(request, owner=record, knowledge=source)
    assert result.resolved_inputs["appearance"]["faceShape"]["state"] == "estimated"
    assert result.resolved_inputs["appearance"]["beardLengthCategory"]["state"] == "accepted_estimate"
    assert result.resolved_inputs["desired"] == ["natural_outline", "reversible"]
    assert result.resolved_inputs["protected"] == ["brow_arch"]
    assert result.assessment["general"][0]["activities"]
    assert (record, request.model_dump()) == snapshot


def test_answer_and_correction_reevaluate_without_mutating_the_request(source):
    request = selection(("eyebrow_refinement", None), regions={"brows": {"clear_view": True}})
    original = GroomingInteraction.guest(request, knowledge=source)
    assert [(question.key, question.answer_target) for question in original.questions] == [("tools", "tools")]
    assert original.assessment["general"][0]["status"] == NEEDS
    updated = original.answer("tools", ["comb"])
    assert updated.assessment["general"][0]["status"] == CONDITIONAL
    assert updated.questions == ()
    assert updated.answer("tools", ["comb"]).assessment == updated.assessment
    corrected = updated.answer("tools", [])
    assert corrected.assessment["general"][0]["status"] == CONFLICT
    assert request.context.tools is original.context.tools is None
    assert updated.context.tools == {"comb"} and corrected.context.tools == set()


@pytest.mark.parametrize("key,value", [("tools", ["unknown-tool"]), ("tools", None), ("beardPresent", True)])
def test_invalid_and_unrelated_answers_are_rejected(source, key, value):
    original = GroomingInteraction.guest(selection(("eyebrow_refinement", None)), knowledge=source)
    with pytest.raises(ValueError):
        original.answer(key, value)


def test_regional_answer_preserves_sibling_details_and_independent_action(source):
    result = GroomingInteraction.guest(selection(
        ("combined_minimal", None), activities=["eyebrow_refinement", "sideburn_refinement"],
        tools=["comb", "detail_trimmer"], regions={"brows": {"clear_view": True}, "sideburns": {"clear_view": True}},
    ), knowledge=source)
    assert [question.key for question in result.questions] == ["boundary:sideburns"]
    updated = result.answer("boundary:sideburns", False)
    tasks = updated.assessment["general"][0]["tasks"]
    assert tasks[0]["activities"] and tasks[1]["status"] == CONFLICT
    assert updated.context.technique_scope_confirmed is None
    assert updated.context.regions == result.context.regions
    assert updated.answer("boundary:sideburns", True).assessment["general"][0]["tasks"][1]["activities"]


def test_allowance_answer_is_temporary_and_preserves_zero(source):
    record = owner(preferences={"max_budget": 0})
    request = selection(("routine", None), activities=["eyebrow_refinement"], cadence="periodic",
                        regions={"brows": {"clear_view": True}}, tools=["comb"])
    result = GroomingInteraction.returning(request, owner=record, knowledge=source)
    assert [q.key for q in result.questions] == ["periodic_allowance"]
    blocked = result.answer("periodic_allowance", 0)
    assert blocked.assessment["general"][0]["status"] == CONFLICT
    supported = blocked.answer("periodic_allowance", 10)
    assert supported.assessment["general"][0]["activities"]
    assert supported.resolved_inputs["practical"]["weekly_maintenance_minutes"] is None
    assert "weekly_maintenance_minutes" not in record.preferences
    assert request.context.weekly_maintenance_minutes is None


def test_regional_evidence_answer_reuses_existing_scope_without_inference(source):
    record = owner({"beard_density": "dense", "beard_length_category": "medium"})
    result = GroomingInteraction.returning(
        selection(("retained_stubble", "chin"), tools=["guarded_trimmer"],
                  regions={"chin": {"clear_view": True}}), owner=record, knowledge=source,
    )
    assert [q.key for q in result.questions] == ["chin:stubble"]
    updated = result.answer("chin:stubble", {"coverage": "partial", "length": "short"})
    assert updated.assessment["general"][0]["activities"]
    assert updated.context.regions["chin"].clear_view is True
    assert updated.context.regions["chin"].connection is None
    assert result.context.regions["chin"].coverage is None


def test_explicit_profile_exclusion_is_used_without_saved_look_assumptions(source):
    result = GroomingInteraction.returning(selection(profiles=(FULL,), excluded_profiles=[FULL]),
                                           owner=owner({"saved_looks": [FULL]}), knowledge=source)
    beard = result.assessment["beard"][0]
    assert beard["dimensions"]["preference"]["status"] == CONFLICT
    assert not beard["alternatives"]


def test_existing_profiles_and_objectives_use_same_internal_entry(source):
    profiles = tuple(item["canonical_id"] for item in source.retrieve_internal_grooming_profiles())
    objectives = (
        "clean_shaven", "retained_stubble", "selective_removal", "eyebrow_refinement",
        "sideburn_refinement", "neckline_refinement", "skin_comfort", "combined_minimal",
        "routine", "tools", "products", "practical_constraints",
    )
    result = GroomingInteraction.guest(selection(*[(item, None) for item in objectives], profiles=profiles),
                                       knowledge=source)
    assert sum(item["coverage"] == "executable" for item in result.assessment["beard"]) == 33
    assert sum(item["coverage"] == "knowledge_only" for item in result.assessment["beard"]) == 5
    assert [item["objective"] for item in result.assessment["general"]] == list(objectives)
    assert not result.assessment["customer_eligible"]
