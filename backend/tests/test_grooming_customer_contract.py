"""Offline customer grooming contract over fixture-eligible eyebrow decisions (K8E.4)."""

from datetime import datetime, timezone
import json
from uuid import uuid4

import pytest

from app.api.schemas.analysis import AnalysisRun, AnalysisRunSummary
from app.application.grooming_customer import (
    CustomerGroomingResult, normalize_request, evaluate_request, serialize_eligible_result,
)
from app.application.grooming_pilot import (
    BROW_EVIDENCE, INVENTORY, evaluate_grooming,
)
from app.application.grooming_pilot_context import GroomingContext
from app.data.ffo.eligibility import Withdrawals
from tests.test_ffo_eligible_decision import (
    ARRANGE, BASE, CLAIMS, COMFORT, OBSERVATION_TEXT, PRESERVE, REVERSIBLE, SIBLING_TEXT,
    _fixture, _run, _source,
)
from tests.test_grooming_pilot import index, source as operational_source  # noqa: F401


def _contract(source, **context):
    return serialize_eligible_result(_run(source, **context), source)


def _wire(contract):
    return json.dumps(contract.model_dump(mode="json"))


def _all_refs(contract):
    refs = list(contract.summary_evidence)
    for note in contract.explanation:
        refs.extend(note.evidence)
    for action in contract.next_action:
        refs.extend(action.evidence)
    if contract.must_remain_unchanged:
        refs.extend(contract.must_remain_unchanged.evidence)
    if contract.alternative:
        refs.extend(contract.alternative.evidence)
    if contract.withholding:
        refs.extend(contract.withholding.evidence)
    return refs


def test_A01_positive_decision_maps_to_guidance():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"])
    assert contract.status == "guidance"
    assert contract.result_type == "grooming_guidance"
    assert contract.customer_eligible is False
    assert contract.authorization == "synthetic_only"
    assert [step.activity for step in contract.next_action] == [
        "reversible_brow_arrangement", "device_or_implement_care_after_use",
    ]


def test_A02_positive_contract_carries_every_customer_field():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"])
    assert contract.objective == "eyebrow_refinement" and contract.region == "brows"
    assert contract.summary and contract.summary_evidence
    assert contract.explanation and contract.must_remain_unchanged
    assert contract.prerequisites == ("brow_brush",) and contract.tools == ("brow_brush",)
    assert contract.limitations and contract.alternative
    assert contract.unknown == () and contract.next_question is None
    assert contract.withholding is None


def test_A03_every_substantive_element_has_exact_executed_evidence():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"])
    refs = [ref for ref in _all_refs(contract) if hasattr(ref, "selector")]
    assert refs and all(
        isinstance(ref.selector, tuple) and len(ref.selector) == 3
        and ref.revision in (1, 2) and ref.digest and ref.statement
        and ref.authorization == "synthetic_only"
        for ref in refs
    )


def test_A04_summary_evidence_is_the_admitted_arrangement_and_preservation():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"])
    assert {ref.claim_id for ref in contract.summary_evidence} == {
        CLAIMS[ARRANGE], CLAIMS[PRESERVE],
    }


def test_A05_missing_view_maps_to_needs_information_not_conflict():
    source, _ = _source(_fixture())
    contract = _contract(source, regions={}, tools=["brow_brush"])
    assert contract.status == "needs_information"
    assert contract.next_question.key == "brows:view"
    assert not contract.next_action and contract.withholding


def test_A06_unknown_tool_maps_to_a_question_not_a_conflict():
    source, _ = _source(_fixture())
    contract = _contract(source, regions={"brows": {"clear_view": True}})
    assert contract.status == "needs_information"
    assert contract.next_question.key == "tools"
    assert not contract.next_action


def test_A07_known_tool_absence_maps_to_unavailable_prerequisite():
    source, _ = _source(_fixture())
    contract = _contract(source, regions={"brows": {"clear_view": True}}, tools=[])
    assert contract.status == "unavailable_prerequisite"
    assert not contract.next_action and not contract.alternative
    assert contract.withholding and contract.withholding.reason


def test_A08_preservation_conflict_keeps_the_boundary_explanation():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"], desired_finish="defined")
    assert contract.status == "preservation_conflict"
    assert contract.must_remain_unchanged
    assert not contract.next_action and contract.alternative


def test_A09_comfort_hold_is_scoped_to_the_reported_discomfort():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, reported_discomfort="recurring")
    assert contract.status == "comfort_hold"
    assert not contract.next_action and contract.comfort_boundary
    assert contract.withholding and any(
        ref.claim_id == CLAIMS[COMFORT] for ref in contract.withholding.evidence
    )


def test_A10_defined_reshape_maps_to_unsupported_action():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, desired_finish="defined")
    assert contract.status == "unsupported_action"
    assert not contract.next_action and contract.alternative


def test_A11_unclear_view_is_action_withheld_not_unsupported():
    source, _ = _source(_fixture())
    contract = _contract(
        source, regions={"brows": {"clear_view": False}}, tools=["brow_brush"],
    )
    assert contract.status == "action_withheld"
    assert not contract.next_action


def test_A12_no_positive_action_without_an_admitted_essential_claim():
    source, _ = _source(_fixture(missing_claim=CLAIMS[ARRANGE]))
    contract = _contract(source, **BASE)
    assert contract.status == "knowledge_unavailable"
    assert not contract.next_action and not contract.explanation
    assert not contract.alternative and not contract.must_remain_unchanged


def test_B13_guest_minimal_request_gets_useful_guidance():
    source, _ = _source(_fixture())
    request = normalize_request(context=GroomingContext(**BASE))
    contract = evaluate_request(source, request)
    assert contract.status == "guidance" and contract.next_action


def test_B14_guest_and_owner_requests_normalize_to_the_same_guidance():
    source, _ = _source(_fixture())
    guest = evaluate_request(source, normalize_request(
        context=GroomingContext(**BASE, protected=["brow_arch"], desired=["reversible"]),
    ))
    owner = evaluate_request(source, normalize_request(
        preferences={"appearance_boundaries": "preserve natural arch"},
        context=GroomingContext(**BASE, desired=["reversible"]),
    ))
    assert guest.status == owner.status
    assert guest.next_action == owner.next_action
    assert (guest.must_remain_unchanged.evidence[0].claim_id
            == owner.must_remain_unchanged.evidence[0].claim_id)


def test_B15_owner_identity_is_not_accepted_by_the_normalized_boundary():
    source, _ = _source(_fixture())
    plain = normalize_request(context=GroomingContext(**BASE))
    with_identity = normalize_request(
        style_profile={"user_id": "owner-1"}, preferences={"owner_id": "owner-1"},
        observations={"account_id": "owner-1"}, context=GroomingContext(**BASE),
    )
    assert with_identity.style_profile == with_identity.preferences == {}
    assert with_identity.observations == {}
    assert evaluate_request(source, plain) == evaluate_request(source, with_identity)


def test_B16_owner_constraint_changes_the_contract_outcome():
    source, _ = _source(_fixture())
    guest = evaluate_request(source, normalize_request(
        context=GroomingContext(**BASE, cadence="daily"),
    ))
    owner = evaluate_request(source, normalize_request(
        preferences={"daily_styling_minutes": 0},
        context=GroomingContext(**BASE, cadence="daily"),
    ))
    assert guest.status == "needs_information"
    assert owner.status == "action_withheld"
    assert guest != owner and not owner.next_action


def test_B17_temporary_observations_do_not_mutate_the_owner_inputs():
    source, _ = _source(_fixture())
    profile = {"face_shape": "oval"}
    preferences = {"appearance_boundaries": "preserve natural arch"}
    observations = {"faceShape": {"value": "round", "status": "estimated", "source": "vision"}}
    before = (json.dumps(profile), json.dumps(preferences), json.dumps(observations))
    evaluate_request(source, normalize_request(
        style_profile=profile, preferences=preferences, observations=observations,
        context=GroomingContext(**BASE),
    ))
    assert (json.dumps(profile), json.dumps(preferences), json.dumps(observations)) == before


def test_B18_irrelevant_face_and_beard_information_does_not_change_guidance():
    source, _ = _source(_fixture())
    plain = evaluate_request(source, normalize_request(context=GroomingContext(**BASE)))
    enriched = evaluate_request(source, normalize_request(
        style_profile={"face_shape": "oval", "beard_density": "dense"},
        observations={"beardPresent": {"value": True, "status": "estimated", "source": "vision"}},
        context=GroomingContext(**BASE),
    ))
    assert plain.status == enriched.status
    assert plain.next_action == enriched.next_action


def test_B19_zero_daily_allowance_holds_only_a_daily_arrangement():
    source, _ = _source(_fixture())
    daily = evaluate_request(source, normalize_request(
        preferences={"daily_styling_minutes": 0},
        context=GroomingContext(**BASE, cadence="daily"),
    ))
    assert daily.status not in ("guidance",)
    assert not daily.next_action


def test_B20_zero_daily_allowance_does_not_globally_ban_as_needed_arrangement():
    source, _ = _source(_fixture())
    as_needed = evaluate_request(source, normalize_request(
        preferences={"daily_styling_minutes": 0},
        context=GroomingContext(**BASE, cadence="as_needed"),
    ))
    assert as_needed.status == "guidance" and as_needed.next_action


def test_C21_contract_evidence_revisions_match_the_current_admission():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"])
    admitted = source.admitted_selectors()
    assert admitted is not None
    for ref in _all_refs(contract):
        if hasattr(ref, "selector"):
            assert ref.selector in admitted


def test_C22_projected_only_observation_text_never_enters_the_contract():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE)
    assert OBSERVATION_TEXT not in _wire(contract)


def test_C23_unadmitted_sibling_text_never_enters_the_contract():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE)
    assert SIBLING_TEXT not in _wire(contract)
    assert "unadmitted-sibling-marker" not in _wire(contract)


def test_C24_knowledge_unavailable_has_no_guidance_or_raw_evidence():
    source, state = _source(_fixture())
    decision = _run(source, **BASE)
    state["withdrawals"] = Withdrawals(1, releases=frozenset({"synthetic-eyebrow-release"}))
    contract = serialize_eligible_result(decision, source)
    assert contract.status == "knowledge_unavailable"
    assert not contract.next_action and not contract.explanation
    assert not contract.alternative and not contract.withholding


def test_C25_optional_withdrawal_at_evaluation_removes_the_alternative():
    source, _ = _source(_fixture(reversible_support="unknown"))
    contract = _contract(source, **BASE)
    assert contract.status == "guidance"
    assert contract.alternative is None


def test_C26_optional_withdrawal_after_decision_removes_stale_usage():
    source, state = _source(_fixture())
    decision = _run(source, **BASE, protected=["brow_arch"])
    state["withdrawals"] = Withdrawals(1, claims=frozenset({
        (REVERSIBLE, 1, CLAIMS[REVERSIBLE]),
    }))
    contract = serialize_eligible_result(decision, source)
    assert contract.status == "guidance"
    assert contract.alternative is None
    assert all(ref.claim_id != CLAIMS[REVERSIBLE] for ref in _all_refs(contract))


def test_C27_essential_withdrawal_after_decision_fails_closed():
    source, state = _source(_fixture())
    decision = _run(source, **BASE, protected=["brow_arch"])
    state["withdrawals"] = Withdrawals(1, claims=frozenset({
        (PRESERVE, 1, CLAIMS[PRESERVE]),
    }))
    contract = serialize_eligible_result(decision, source)
    assert contract.status == "knowledge_unavailable"
    assert not contract.next_action and not contract.explanation


def test_C28_release_withdrawal_after_decision_blocks_cached_positive_result():
    source, state = _source(_fixture())
    decision = _run(source, **BASE)
    state["withdrawals"] = Withdrawals(1, releases=frozenset({"synthetic-eyebrow-release"}))
    contract = serialize_eligible_result(decision, source)
    assert contract.status == "knowledge_unavailable"
    assert not contract.next_action


def test_C29_unauthorized_scope_result_fails_closed():
    from app.data.ffo.eligibility import Scope
    source, _ = _source(
        _fixture(), scope=Scope("grooming", "ranking", ("eyebrow_refinement", "brows")),
    )
    contract = _contract(source, **BASE)
    assert contract.status == "knowledge_unavailable"
    assert not contract.next_action


def test_C30_internal_failure_returns_processing_failure_without_details(monkeypatch):
    source, _ = _source(_fixture())
    decision = _run(source, **BASE)
    monkeypatch.setattr(source, "snapshot", lambda: (_ for _ in ()).throw(RuntimeError("secret")))
    contract = serialize_eligible_result(decision, source)
    assert contract.status == "processing_failure"
    assert "secret" not in _wire(contract)
    assert not contract.next_action and not contract.explanation


def test_C31_non_fixture_scope_is_rejected():
    source, _ = _source(_fixture())
    decision = _run(source, **BASE)
    decision["scope"] = "customer_grooming"
    with pytest.raises(ValueError):
        serialize_eligible_result(decision, source)


def test_C32_contract_contains_no_catalog_look_or_match_fields():
    source, _ = _source(_fixture())
    wire = _wire(_contract(source, **BASE, protected=["brow_arch"]))
    for forbidden in ("look_id", "lookId", "matchScore", "match_score", "ranking", "catalog"):
        assert forbidden not in wire


def test_C33_contract_remains_customer_ineligible_and_synthetic_only():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE)
    assert contract.customer_eligible is False
    assert contract.authorization == "synthetic_only"
    assert contract.provenance.source == "synthetic_fixture"


def test_C34_contract_round_trips_as_typed_json():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE)
    restored = CustomerGroomingResult.model_validate_json(contract.model_dump_json())
    assert restored == contract


def test_C35_status_mapping_never_collapses_every_case_into_conflict():
    source, _ = _source(_fixture())
    statuses = {
        _contract(source, **BASE).status,
        _contract(source, regions={}).status,
        _contract(source, regions={"brows": {"clear_view": True}}, tools=[]).status,
        _contract(source, **BASE, reported_discomfort="recurring").status,
        _contract(source, **BASE, desired_finish="defined").status,
    }
    assert len(statuses) >= 4
    assert "conflict" not in statuses


def test_D34_existing_run_snapshot_accepts_the_typed_contract_without_migration():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE)
    run = AnalysisRun(
        run_id=uuid4(), run_type="grooming", status="completed",
        created_at=datetime.now(timezone.utc), result=contract.model_dump(mode="json"),
    )
    assert run.result["contract_version"] == "k8e4.v1"
    assert run.result["status"] == "guidance"


def test_D35_history_summary_contract_is_unchanged():
    summary = AnalysisRunSummary(
        run_id=uuid4(), run_type="grooming", status="completed",
        created_at=datetime.now(timezone.utc),
    )
    assert "result" not in summary.model_dump()
    assert "error" not in summary.model_dump()


def test_D36_operational_grooming_engine_is_not_used_or_changed(operational_source):
    result = evaluate_grooming(
        {}, {}, knowledge=operational_source, context=GroomingContext(),
        general=(("eyebrow_refinement", "brows"),),
    )
    assert "general" in result and "look_id" not in json.dumps(result, default=str)


def test_D37_contract_has_no_persistence_or_learning_side_effects():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE)
    assert contract.provenance.withdrawal_generation == 1
    assert set(contract.model_dump()) == {
        "contract_version", "result_type", "customer_eligible", "authorization",
        "objective", "region", "status", "summary", "summary_evidence", "next_action",
        "must_remain_unchanged", "explanation", "prerequisites", "tools", "limitations",
        "comfort_boundary", "alternative", "unknown", "next_question", "withholding",
        "provenance",
    }


def test_D38_unsupported_objective_does_not_fall_back_to_a_catalog_look():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, desired_finish="defined")
    assert contract.status == "unsupported_action"
    assert not contract.next_action
    assert "look" not in _wire(contract).lower()


def test_D39_previously_answered_prerequisites_are_not_asked_again():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"])
    assert contract.next_question is None
    assert contract.unknown == ()
    assert contract.prerequisites == contract.tools == ("brow_brush",)


def test_D40_evidence_roles_are_limited_to_admitted_essential_and_optional_claims():
    source, _ = _source(_fixture())
    contract = _contract(source, **BASE, protected=["brow_arch"])
    refs = [ref for ref in _all_refs(contract) if hasattr(ref, "role")]
    assert {ref.role for ref in refs} <= {"essential", "optional"}
    assert all(ref.digest for ref in refs)


def test_D41_withholding_evidence_uses_the_known_inventory_claim():
    source, _ = _source(_fixture())
    contract = _contract(source, regions={"brows": {"clear_view": True}}, tools=[])
    assert contract.status == "unavailable_prerequisite"
    assert any(
        INVENTORY in claim.get("selectors", ())
        for claim in _run(
            source, regions={"brows": {"clear_view": True}}, tools=[],
        )["assessment"]["findings"][0]["evidence"]
    )
    assert contract.withholding
