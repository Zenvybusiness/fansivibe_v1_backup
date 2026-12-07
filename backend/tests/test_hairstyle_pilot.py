from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.api.schemas.users import GoalView
from app.application.hairstyle_pilot import RequestContext, evaluate_hairstyles
from app.data.ffo.visual_references import VisualManifest
from app.domain.value_objects import HairstylePreferences
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def by_id(payload):
    return {row["canonical_id"]: row for row in payload["evaluations"]}


def evaluate(**kwargs):
    return by_id(evaluate_hairstyles(kwargs.pop("style_profile", {}), kwargs.pop("preferences", {}), **kwargs))


def goal(outcome, preserve=None):
    return {"category": "hair", "status": "planned", "desiredOutcome": outcome,
            "preserveCharacteristics": preserve}


def test_fixture_maps_existing_user_values_and_retains_conflict():
    fixture = json.loads((SCRIPTS / "hairstyle_pilot_fixture.json").read_bytes())
    for item in fixture["preferences"]["structured_goals"]:
        GoalView.model_validate(item)
    before = deepcopy(fixture)
    result = evaluate(
        style_profile=fixture["style_profile"], preferences=fixture["preferences"],
        observations=fixture["hairBeardObservations"],
        request=RequestContext(checks=(("dry_front_lift_holds", True),), boundaries=("no_heat",)),
        look_preferences=HairstylePreferences(preferredLookIds=frozenset({"textured_quiff"})),
    )["hair-textured-quiff"]
    used = result["used_inputs"]
    assert used["appearance_context"]["hairType"]["state"] == "confirmed"
    assert used["appearance_context"]["hairType"]["value"] == "wavy"
    assert used["appearance_context"]["hairType"]["conflict"]["state"] == "estimated"
    assert used["appearance_context"]["hairLengthCategory"]["state"] == "manual"
    assert used["appearance_context"]["hairDensity"]["state"] == "image_estimate"
    assert used["temporary"]["reported_result"] is True
    assert result["dimensions"]["physical_feasibility"]["status"] == "supported_by_available_evidence"
    assert result["dimensions"]["goal_alignment"]["status"] == "aligned"
    assert result["dimensions"]["preference_alignment"]["status"] == "related_only"
    assert result["dimensions"]["transformation"]["status"] == "reversible_styling"
    assert result["conflicts"] and fixture == before


def test_general_length_and_image_estimate_cannot_resolve_dry_front_reach():
    result = evaluate(style_profile={"hair_length_cm": 25})["hair-textured-quiff"]
    assert result["decision_status"] == "needs_information"
    assert "dry_front_lift_holds" in result["missing_information"]
    assert result["used_inputs"]["appearance_context"]["hairLengthCm"]["state"] == "unverified"


def test_pompadour_zero_minutes_does_not_invent_required_effort():
    row = evaluate(
        preferences={"daily_styling_minutes": 0, "structured_goals": [goal("Front lift")]},
    )["hair-classic-pompadour"]
    assert row["dimensions"]["practical_suitability"]["status"] == "uncertain_effort"
    assert row["used_inputs"]["daily_styling_minutes"] == 0
    assert row["dimensions"]["transformation"]["status"] == "intermediate_or_grow_out"
    assert "localized quiff" in row["alternatives"][0]["reason"]
    assert row["alternatives"][0]["status"] == "conditional"
    assert any("0 minutes" in item for item in row["alternatives"][0]["unresolved_requirements"])


def test_crop_aligns_with_coverage_and_preservation_tradeoff_is_explicit():
    request = RequestContext(preferred_features=("forehead coverage",))
    crop = evaluate(
        preferences={"structured_goals": [goal("Forehead coverage")]}, request=request,
    )["hair-french-crop"]
    assert crop["dimensions"]["goal_alignment"]["status"] == "aligned"
    assert crop["dimensions"]["preference_alignment"]["status"] == "aligned"
    quiff = evaluate(preferences={"structured_goals": [goal("Front lift", "Forehead coverage")]})["hair-textured-quiff"]
    assert quiff["dimensions"]["goal_alignment"]["status"] == "tradeoff"


def test_goal_phrase_negation_does_not_create_positive_intent():
    row = evaluate(preferences={"structured_goals": [goal("Avoid front lift")]})["hair-textured-quiff"]
    assert row["dimensions"]["goal_alignment"]["status"] == "unknown"


def test_unmapped_preservation_limits_alignment():
    row = evaluate(preferences={"structured_goals": [
        goal("Front lift", "Keep my usual hairline appearance"),
    ]})["hair-textured-quiff"]
    assert row["dimensions"]["goal_alignment"]["status"] == "partially_aligned"
    assert "should stay unchanged" in " ".join(row["follow_up_questions"])


def test_inferred_and_outdated_run_evidence_are_distinct():
    row = evaluate(observations={
        "hairType": {"value": "coily", "source": "run", "status": "inferred"},
        "hairDensity": {"value": "dense", "source": "run", "status": "outdated"},
    })["hair-two-strand-twists"]
    assert row["used_inputs"]["appearance_context"]["hairType"]["state"] == "inferred"
    assert "hairDensity" not in row["used_inputs"]["appearance_context"]
    assert row["dimensions"]["physical_feasibility"]["status"] == "insufficient_information"


def test_bob_and_cornrows_retain_construction_and_tension_uncertainty():
    rows = evaluate()
    bob = rows["hair-graduated-bob"]
    cornrows = rows["hair-cornrows"]
    assert bob["dimensions"]["physical_feasibility"]["status"] == "professional_assessment_required"
    assert "internal graduation" in " ".join(bob["missing_information"])
    assert cornrows["dimensions"]["physical_feasibility"]["status"] == "professional_assessment_required"
    assert "tension tolerance" in " ".join(cornrows["missing_information"])


def test_twist_sample_and_unknown_ponytail_anchor_reach():
    rows = evaluate(
        style_profile={"hair_type": "coily", "hair_density": "dense"},
        request=RequestContext(checks=(("individual_twist_holds", True),)),
    )
    twists = rows["hair-two-strand-twists"]
    assert twists["used_inputs"]["appearance_context"]["hairType"]["value"] == "coily"
    assert twists["dimensions"]["physical_feasibility"]["status"] == "conditional"
    assert rows["hair-ponytail"]["dimensions"]["physical_feasibility"]["status"] == "insufficient_information"
    assert "sections_reach_anchor" in rows["hair-ponytail"]["missing_information"]


def test_explicit_preference_and_essential_technique_conflict():
    rows = evaluate(request=RequestContext(
        excluded_features=("front lift",), boundaries=("no_scalp_attached_braids", "no_heat", "no_product"),
    ))
    assert rows["hair-textured-quiff"]["dimensions"]["preference_alignment"]["status"] == "conflict"
    assert rows["hair-textured-quiff"]["dimensions"]["practical_suitability"]["status"] == "uncertain_effort"
    assert rows["hair-cornrows"]["dimensions"]["practical_suitability"]["status"] == "known_conflict"
    assert rows["hair-cornrows"]["decision_status"] == "known_conflict"


def test_negative_direct_check_differs_from_missing_information():
    row = evaluate(request=RequestContext(checks=(("sections_reach_anchor", False),)))["hair-ponytail"]
    assert row["dimensions"]["physical_feasibility"]["status"] == "known_conflict"
    assert row["alternatives"][0]["claim_ids"] == ("partial-up-to-whole-anchor-or-bun",)
    assert row["alternatives"][0]["status"] == "conditional"
    assert any("different anchor" in item for item in row["alternatives"][0]["unresolved_requirements"])


def run_verification_case(case):
    fixture = json.loads((SCRIPTS / "hairstyle_pilot_verification.json").read_bytes())[case]
    context = fixture.get("request_context", {})
    return evaluate_hairstyles(
        fixture["style_profile"], fixture["preferences"], observations=fixture.get("hairBeardObservations"),
        request=RequestContext(
            checks=tuple(context.get("checks", {}).items()),
            preferred_features=tuple(context.get("preferred_features", ())),
            excluded_features=tuple(context.get("excluded_features", ())),
            boundaries=tuple(context.get("boundaries", ())),
        ),
    )


def test_front_lift_alternative_and_unanswered_backward_check():
    result = run_verification_case("A")
    rows = by_id(result)
    alternative = rows["hair-classic-pompadour"]["alternatives"][0]
    assert "localized quiff" in alternative["reason"]
    assert not any("dry front" in item for item in alternative["unresolved_requirements"])
    assert [q["id"] for q in result["follow_up_questions"]] == ["dry_backward_sweep_holds"]
    assert "effort of the actual routine" in rows["hair-textured-quiff"]["missing_information"]


def test_no_forehead_exposure_alternative_and_shared_preservation_question():
    result = run_verification_case("D")
    rows = by_id(result)
    for key in ("hair-classic-pompadour", "hair-textured-quiff"):
        assert rows[key]["dimensions"]["preference_alignment"]["status"] == "conflict"
        assert not rows[key]["alternatives"]
    assert not rows["hair-french-crop"]["alternatives"]
    assert result["follow_up_questions"] == [{
        "id": "preservation",
        "question": "Which observable hair characteristic should stay unchanged?",
        "canonical_ids": ["hair-french-crop"],
    }]


def test_failed_anchor_prioritizes_a_different_anchor_question():
    result = run_verification_case("B")
    assert [q["id"] for q in result["follow_up_questions"]] == [
        "alternate:sections_reach_anchor", "dry_backward_sweep_holds",
    ]
    row = by_id(result)["hair-ponytail"]
    assert row["dimensions"]["physical_feasibility"]["status"] == "known_conflict"
    assert "sections_reach_anchor" not in row["missing_information"]


def test_technique_exclusion_withholds_scalp_followup_and_preserves_alternative():
    result = run_verification_case("C")
    row = by_id(result)["hair-cornrows"]
    assert row["dimensions"]["practical_suitability"]["status"] == "known_conflict"
    assert "cornrow_path_reachable" in row["missing_information"]
    assert [q["id"] for q in result["follow_up_questions"]] == ["goal"]
    assert "hair-cornrows" not in result["follow_up_questions"][0]["canonical_ids"]
    alternative = row["alternatives"][0]
    assert "individual twists" in alternative["reason"]
    assert any("no heat, no product" in item for item in alternative["unresolved_requirements"])


def test_independent_construction_checks_share_a_comparison_budget():
    result = evaluate_hairstyles({}, {"structured_goals": [
        goal("Front lift", "Keep my usual hairline appearance"),
        goal("Face framing"), goal("Gathered hair"),
    ]})
    questions = result["follow_up_questions"]
    assert [q["id"] for q in questions] == [
        "preservation", "dry_front_lift_holds", "dry_backward_sweep_holds",
    ]
    assert len(questions[0]["canonical_ids"]) > 1
    assert sum(len(row["follow_up_questions"]) for row in result["evaluations"]) == 3
    assert "sections_reach_anchor" in by_id(result)["hair-ponytail"]["missing_information"]


def test_sparse_comparison_surfaces_one_shared_goal_question():
    result = run_verification_case("F")
    assert [q["id"] for q in result["follow_up_questions"]] == ["goal"]
    assert len(result["follow_up_questions"][0]["canonical_ids"]) == 7
    assert not run_verification_case("E")["follow_up_questions"]


def test_alternative_with_failed_target_check_is_withheld():
    result = evaluate(
        preferences={"structured_goals": [goal("Front lift")]},
        request=RequestContext(checks=(("dry_front_lift_holds", False),)),
    )
    assert not result["hair-classic-pompadour"]["alternatives"]


@pytest.mark.parametrize("stale", [False, True])
def test_missing_or_stale_required_claim_blocks_conclusions(stale):
    profiles = CatalogKnowledgeSource().retrieve_internal_hairstyle_profiles()
    profile = next(item for item in profiles if item["canonical_id"] == "hair-textured-quiff")
    if stale:
        profile["claims"][0]["revision"] = 2
    else:
        profile["claims"].pop(0)
    source = SimpleNamespace(retrieve_internal_hairstyle_profiles=lambda: profiles)
    row = evaluate(knowledge=source)["hair-textured-quiff"]
    assert row["decision_status"] == "knowledge_unavailable"
    assert all(dimension["status"] == "unavailable" for dimension in row["dimensions"].values())
    assert not row["alternatives"]


def test_sparse_evaluation_preserves_claim_trace_and_draft_boundary():
    rows = evaluate()
    assert len(rows) == 7
    assert sum(len(row["knowledge_claims"]) for row in rows.values()) == 39
    for row in rows.values():
        assert row["internal_only"] and not row["customer_eligible"] and not row["training_eligible"]
        assert row["visual_references"] == [] and row["used_inputs"]["appearance_context"] == {}
        pins = {claim["claim_id"]: claim for claim in row["knowledge_claims"]}
        assert all(pin["document_status"] == "draft" for pin in pins.values())
        for entry in (*row["dimensions"].values(), *row["alternatives"]):
            assert set(entry["claim_ids"]) <= pins.keys()
        assert len(row["follow_up_questions"]) <= 2


def test_mixed_visual_projection_does_not_change_decisions():
    # Use the real manifest metadata but leave actual file loading to the
    # separately run smoke check. The portable test never accesses local media.
    manifest = VisualManifest.model_validate_json((SCRIPTS / "textured_quiff_visual_manifest.json").read_bytes())
    registry = SimpleNamespace(
        list_internal=lambda canonical: tuple(s for s in manifest.sets if s.canonical_id == canonical),
        customer_eligible=lambda _: False, training_eligible=lambda _: False,
    )
    without = evaluate()
    with_visuals = evaluate(visuals=registry)
    cornrows = with_visuals["hair-cornrows"]["visual_references"]
    assert {record["reference_type"] for record in cornrows} == {"synthetic_matched", "real_independent"}
    real = next(record for record in cornrows if not record["matched"])
    assert all(asset["photo_source"]["license"] for asset in real["assets"])
    assert all(not record["customer_eligible"] and not record["training_eligible"] for record in cornrows)
    for row in with_visuals.values():
        del row["visual_references"]
    for row in without.values():
        del row["visual_references"]
    assert with_visuals == without
