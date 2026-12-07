"""Fixture-only eligible eyebrow decisions over exact admitted FFO claims (K8E.3)."""

from copy import deepcopy
import json

import pytest

from app.application.grooming_eligible import EligibleGroomingKnowledge, evaluate_eligible_eyebrow
from app.application.grooming_pilot import (
    CONDITIONAL, CONFLICT, NEEDS, PROFESSIONAL,
)
from app.application.grooming_pilot_context import GroomingContext
from app.data.ffo import corpus
from app.data.ffo.eligibility import (
    Binding, Decision, Dependency, FixtureEligibility, FixtureRelease, Scope, Withdrawals,
)
from app.infrastructure.external import knowledge
from tests.test_ffo_eligible_fixture import Fixture, _pin, _rule
from tests.test_grooming_pilot import general as operational_general
from tests.test_grooming_pilot import index, source as operational_source  # noqa: F401

SCOPE = Scope("grooming", "conditional_guidance", ("eyebrow_refinement", "brows"))
ARRANGE = "rule-synthetic-grooming-brow-arrangement"
PRESERVE = "rule-synthetic-grooming-brow-preservation"
CARE = "rule-synthetic-grooming-tool-care"
COMFORT = "rule-synthetic-grooming-discomfort"
SAFETY = "rule-synthetic-grooming-discomfort-stop"
REVERSIBLE = "rule-synthetic-grooming-reversible"
TIME = "rule-synthetic-grooming-time"
INVENTORY = "rule-synthetic-grooming-inventory"
PRECISION = "rule-synthetic-grooming-precision"
OBSERVATION = "rule-synthetic-grooming-observation"
SIBLING_TEXT = "Unadmitted synthetic sibling marker."
OBSERVATION_TEXT = "Unadmitted optional observation marker."
BROW_DOC = "rule-general-grooming-practice-brows-and-sideburns"
ROUTINE_DOC = "rule-general-grooming-practice-routines-and-constraints"
CLAIMS = {
    ARRANGE: "arrange-brows-without-removal",
    PRESERVE: "preserve-arch-while-tidying",
    CARE: "tool-care-follows-model-and-use",
    COMFORT: "recurring-discomfort-limits-contact",
    SAFETY: "stop-on-recurring-discomfort",
    REVERSIBLE: "reversible-or-protected-alternatives",
    TIME: "zero-daily-time-keeps-periodic-separate",
    INVENTORY: "zero-budget-and-tool-inventory",
    PRECISION: "brow-trim-or-removal-is-precision-work",
    OBSERVATION: "observe-each-brow",
}
SELECTORS = {
    (ARRANGE, CLAIMS[ARRANGE]): ((BROW_DOC, 1, CLAIMS[ARRANGE]),),
    (PRESERVE, CLAIMS[PRESERVE]): (("rule-general-grooming-brows", 1, CLAIMS[PRESERVE]),),
    (CARE, CLAIMS[CARE]): (("rule-general-grooming-practice-tools", 1, CLAIMS[CARE]),),
    (COMFORT, CLAIMS[COMFORT]): (("rule-general-grooming-practice-products-and-comfort", 1, CLAIMS[COMFORT]),),
    (REVERSIBLE, CLAIMS[REVERSIBLE]): ((ROUTINE_DOC, 1, CLAIMS[REVERSIBLE]),),
    (TIME, CLAIMS[TIME]): ((ROUTINE_DOC, 1, CLAIMS[TIME]),),
    (INVENTORY, CLAIMS[INVENTORY]): ((ROUTINE_DOC, 1, CLAIMS[INVENTORY]),),
    (PRECISION, CLAIMS[PRECISION]): ((BROW_DOC, 1, CLAIMS[PRECISION]),),
}
BASE = {"regions": {"brows": {"clear_view": True}}, "tools": ["brow_brush"]}


def _doc(doc_id, claim_id, *, support="supported", local=(), statement, limitations):
    document = _rule(doc_id, claim_id, support=support, local=local)
    claim = document["claims"][0]
    claim["statement"] = statement
    claim["applicability"] = {
        "scope": "Synthetic eyebrow arrangement fixture",
        "conditions": {"objective": "eyebrow_refinement", "region": "brows"},
    }
    claim["limitations"] = limitations
    return document


def _documents(*, arrangement_support="limited", reversible_support="limited",
               observation_support="unknown", missing_claim=None):
    documents = [
        _doc(ARRANGE, CLAIMS[ARRANGE], support=arrangement_support,
             local=(PRESERVE, CARE, COMFORT, REVERSIBLE, TIME, INVENTORY, PRECISION, OBSERVATION),
             statement="Synthetic fixture: arrange brow hairs temporarily with a clean soft brush or comb without removing hair.",
             limitations=["Synthetic fixture only; arrangement does not promise symmetry or hold."]),
        _doc(PRESERVE, CLAIMS[PRESERVE], support="limited",
             statement="Synthetic fixture: protect the existing arch and main outline while tidying.",
             limitations=["Synthetic fixture only; no face-shape or template guidance."]),
        _doc(CARE, CLAIMS[CARE], support="supported",
             statement="Synthetic fixture: clean and store the manual implement according to its instructions.",
             limitations=["Synthetic fixture only; follow the actual model instructions."]),
        _doc(COMFORT, CLAIMS[COMFORT], support="supported", local=(SAFETY,),
             statement="Synthetic fixture: recurring discomfort limits further contact and warrants qualified assessment.",
             limitations=["Synthetic fixture only; no diagnosis or treatment."]),
        _doc(SAFETY, CLAIMS[SAFETY], support="supported",
             statement="Synthetic fixture: stop the affected contact when discomfort recurs.",
             limitations=["Synthetic fixture only."]),
        _doc(REVERSIBLE, CLAIMS[REVERSIBLE], support=reversible_support,
             statement="Synthetic fixture: keep the natural arch and outline unchanged when reversibility is requested.",
             limitations=["Synthetic fixture only; arrangement may not produce a close finish."]),
        _doc(TIME, CLAIMS[TIME], support="limited",
             statement="Synthetic fixture: an explicit zero daily allowance excludes a daily step.",
             limitations=["Synthetic fixture only; zero and unknown are distinct."]),
        _doc(INVENTORY, CLAIMS[INVENTORY], support="limited",
             statement="Synthetic fixture: use only confirmed compatible tools and existing products.",
             limitations=["Synthetic fixture only; no assumed ownership or price."]),
        _doc(PRECISION, CLAIMS[PRECISION], support="limited",
             statement="Synthetic fixture: reshaping or removal is precision work outside reversible arrangement.",
             limitations=["Synthetic fixture only; reshortened or removed hair regrows slowly."]),
        _doc(OBSERVATION, CLAIMS[OBSERVATION], support=observation_support,
             statement=OBSERVATION_TEXT,
             limitations=["Synthetic fixture only."]),
    ]
    arrangement = documents[0]
    arrangement["claims"].append(deepcopy({
        **arrangement["claims"][0], "claim_id": "unadmitted-sibling-marker", "statement": SIBLING_TEXT,
    }))
    if missing_claim is not None:
        arrangement["claims"] = [
            claim for claim in arrangement["claims"] if claim["claim_id"] != missing_claim
        ]
    return documents


def _fixture(*, omit=frozenset(), **kwargs):
    documents = _documents(**kwargs)
    by_id = {document["doc_id"]: document for document in documents}
    pins = {
        name: _pin(by_id[name], claim_id) for name, claim_id in CLAIMS.items()
    }
    arrangement = Binding(pins[ARRANGE], SCOPE, (
        Dependency(pins[PRESERVE], "essential"), Dependency(pins[CARE], "essential"),
        Dependency(pins[COMFORT], "essential"), Dependency(pins[REVERSIBLE], "optional"),
        Dependency(pins[TIME], "optional"), Dependency(pins[INVENTORY], "optional"),
        Dependency(pins[PRECISION], "optional"), Dependency(pins[OBSERVATION], "optional"),
    ))
    bindings = (
        arrangement,
        Binding(pins[PRESERVE], SCOPE), Binding(pins[CARE], SCOPE),
        Binding(pins[COMFORT], SCOPE, (Dependency(pins[SAFETY], "essential"),)),
        Binding(pins[SAFETY], SCOPE), Binding(pins[REVERSIBLE], SCOPE), Binding(pins[TIME], SCOPE),
        Binding(pins[INVENTORY], SCOPE), Binding(pins[PRECISION], SCOPE),
        Binding(pins[OBSERVATION], SCOPE),
    )
    members = tuple(binding for binding in bindings if binding.pin.document_id not in omit)
    release = FixtureRelease(
        "synthetic-eyebrow-release", "simulated-eyebrow-release",
        corpus.content_digest(documents), 1, members, frozenset({arrangement}),
    )
    reviews = tuple(Decision(f"simulated-review-{index}", binding) for index, binding in enumerate(bindings))
    usages = tuple(Decision(f"simulated-usage-{index}", binding) for index, binding in enumerate(bindings))
    authority = {
        (role, decision.event_id): decision.binding
        for role, decisions in (("review", reviews), ("usage", usages))
        for decision in decisions
    }
    fixture = Fixture(documents, release, reviews, usages, authority)
    fixture.authorize_fixture_release()
    return fixture


def _source(fixture, *, scope=SCOPE, state=None):
    state = state or {"withdrawals": Withdrawals(1)}
    root = next(binding.pin for binding in fixture.release.members if binding.pin.document_id == ARRANGE)
    return EligibleGroomingKnowledge(
        fixture.boundary(), scope=scope, root=root, selectors=SELECTORS,
        withdrawals=lambda: state["withdrawals"],
    ), state


def _run(source, **context):
    return evaluate_eligible_eyebrow(source, {}, {}, context=GroomingContext(**context))


def _activities(entry):
    return [activity["activity"] for activity in entry.get("activities", ())]


def test_A01_valid_synthetic_eligible_arrangement():
    source, _ = _source(_fixture())
    result = _run(source, **BASE, protected=["brow_arch"])
    entry, decision = result["assessment"], result["decision"]
    assert result["scope"] == "fixture_eligible_eyebrow_decision"
    assert result["authorization"] == "synthetic_only" and not result["customer_eligible"]
    assert entry["status"] == CONDITIONAL
    assert _activities(entry) == ["reversible_brow_arrangement", "device_or_implement_care_after_use"]
    assert decision["outcome"] == "conditional_arrangement_guidance"
    assert all(decision["required_evidence"][name]["present"]
               for name in ("arrangement", "preservation", "care", "comfort"))
    assert decision["must_remain_unchanged"]["claim_id"] == "preserve-arch-while-tidying"
    executed = {claim["claim_id"] for claim in entry["supporting_claims"]}
    assert {"arrange-brows-without-removal", "preserve-arch-while-tidying",
            "tool-care-follows-model-and-use"} <= executed
    assert entry["alternatives"]


def test_A02_unknown_view_needs_clarification():
    source, _ = _source(_fixture())
    result = _run(source, regions={}, tools=["brow_brush"])
    entry = result["assessment"]
    assert entry["status"] == NEEDS and not entry["activities"]
    assert result["decision"]["outcome"] == "clarification"
    assert [question["key"] for question in result["follow_up_questions"]] == ["brows:view"]
    assert not [issue for issue in entry["knowledge_issues"]
                if issue["reason"] != "optional_claims_omitted"]


def test_A03_explicitly_inadequate_view_holds_action():
    source, _ = _source(_fixture())
    result = _run(source, regions={"brows": {"clear_view": False}}, tools=["brow_brush"])
    assert result["assessment"]["status"] == CONFLICT
    assert not result["assessment"]["activities"]
    assert result["decision"]["outcome"] == "action_withheld"


def test_A04_unknown_tool_availability_needs_clarification():
    source, _ = _source(_fixture())
    result = _run(source, regions={"brows": {"clear_view": True}})
    assert result["assessment"]["status"] == NEEDS
    assert any(question["key"] == "tools" for question in result["follow_up_questions"])
    assert not result["assessment"]["activities"]


def test_A05_explicit_absence_of_suitable_tool_holds_action():
    source, _ = _source(_fixture())
    result = _run(source, regions={"brows": {"clear_view": True}}, tools=[])
    entry = result["assessment"]
    assert entry["status"] == CONFLICT and not entry["activities"]
    assert not any(question["key"] == "tools" for question in result["follow_up_questions"])


def test_A06_natural_arch_preservation_is_bound_to_an_admitted_claim():
    source, _ = _source(_fixture())
    result = _run(source, **BASE, protected=["brow_arch"])
    entry = result["assessment"]
    assert entry["status"] == CONDITIONAL
    finding = next(item for item in entry["findings"] if "natural arch" in item["reason"])
    claim = finding["evidence"][0]
    assert claim["claim_id"] == "preserve-arch-while-tidying"
    assert claim["projection"]["doc_id"] == PRESERVE


def test_A07_existing_asymmetry_kept_without_correction():
    source, _ = _source(_fixture())
    result = _run(source, regions={"brows": {"clear_view": True, "asymmetry": "visible"}},
                  tools=["brow_brush"], protected=["brow_arch"])
    entry = result["assessment"]
    assert entry["status"] == CONDITIONAL and entry["activities"]
    assert any("observed asymmetry" in finding["reason"] for finding in entry["findings"])


def test_A08_reshaping_request_is_outside_supported_scope():
    source, _ = _source(_fixture())
    result = _run(source, **BASE, desired_finish="defined")
    entry = result["assessment"]
    assert entry["status"] == PROFESSIONAL and not entry["activities"]
    assert result["decision"]["outcome"] == "unsupported_objective"
    assert result["decision"]["alternative"]


def test_A09_reported_discomfort_limits_action():
    source, _ = _source(_fixture())
    result = _run(source, **BASE, reported_discomfort="recurring")
    entry = result["assessment"]
    assert entry["status"] == PROFESSIONAL and not entry["activities"]
    assert result["decision"]["outcome"] == "action_withheld"
    assert result["decision"]["required_evidence"]["comfort"]["present"]
    assert any(claim["claim_id"] == "recurring-discomfort-limits-contact"
               for finding in entry["findings"] for claim in finding["evidence"])


def test_A10_explicit_no_removal_boundary_keeps_reversible_arrangement():
    source, _ = _source(_fixture())
    result = _run(source, **BASE, no_cutting=True, protected=["brow_arch"])
    entry = result["assessment"]
    assert entry["status"] == CONDITIONAL
    assert set(_activities(entry)) == {
        "reversible_brow_arrangement", "device_or_implement_care_after_use",
    }


def test_B11_guest_minimal_inputs_receive_useful_result():
    source, _ = _source(_fixture())
    result = _run(source, **BASE)
    assert result["inputs"]["protected"] == []
    assert result["assessment"]["status"] == CONDITIONAL
    assert result["decision"]["outcome"] == "conditional_arrangement_guidance"


def test_B12_returning_user_reuses_saved_boundaries():
    source, _ = _source(_fixture())
    preferences = {
        "appearance_boundaries": "preserve natural arch",
        "structured_goals": [{
            "category": "beard", "status": "in_progress",
            "desiredOutcome": "reversible refinement",
        }],
    }
    result = evaluate_eligible_eyebrow(source, {}, preferences, context=GroomingContext(**BASE))
    assert {"brow_arch"} <= set(result["inputs"]["protected"])
    assert "reversible" in result["inputs"]["desired"]
    assert result["assessment"]["status"] == CONDITIONAL
    assert result["decision"]["must_remain_unchanged"]["claim_id"] == "preserve-arch-while-tidying"


def test_B13_guest_and_owner_normalized_inputs_agree():
    source, _ = _source(_fixture())
    guest = _run(source, **BASE, protected=["brow_arch"], desired=["reversible"])
    owner = evaluate_eligible_eyebrow(
        source, {}, {"appearance_boundaries": "preserve natural arch"},
        context=GroomingContext(**BASE, desired=["reversible"]),
    )
    assert guest["inputs"]["protected"] == owner["inputs"]["protected"]
    assert guest["inputs"]["desired"] == owner["inputs"]["desired"]
    assert guest["assessment"]["status"] == owner["assessment"]["status"]
    assert _activities(guest["assessment"]) == _activities(owner["assessment"])


def test_B14_irrelevant_face_and_beard_information_is_ignored():
    source, _ = _source(_fixture())
    baseline = _run(source, **BASE)
    style = {
        "face_shape": "oval", "beard_density": "dense", "beard_length_category": "long",
        "_provenance_face_shape": {"value": "oval", "source": "user", "confirmed_by_user": True},
    }
    observations = {"beardPresent": {"value": True, "status": "estimated", "source": "vision"}}
    result = evaluate_eligible_eyebrow(source, style, {}, observations=observations,
                                       context=GroomingContext(**BASE))
    assert result["assessment"]["status"] == baseline["assessment"]["status"]
    assert _activities(result["assessment"]) == _activities(baseline["assessment"])
    assert result["follow_up_questions"] == []
    assert result["inputs"]["appearance"]["beardDensity"]["value"] == "dense"


def test_B15_temporary_reshape_conflicts_with_durable_preservation():
    source, _ = _source(_fixture())
    preferences = {"appearance_boundaries": "preserve natural arch"}
    result = evaluate_eligible_eyebrow(source, {}, preferences,
                                       context=GroomingContext(**BASE, desired_finish="defined"))
    entry = result["assessment"]
    assert entry["status"] == CONFLICT and not entry["activities"]
    assert result["decision"]["outcome"] == "preservation_conflict"
    assert result["decision"]["alternative"]
    assert "brow_arch" in result["inputs"]["protected"]


def test_B16_known_zero_budget_uses_only_existing_resources():
    source, _ = _source(_fixture())
    result = evaluate_eligible_eyebrow(
        source, {}, {"max_budget": 0, "budget_currency": "INR"}, context=GroomingContext(**BASE),
    )
    entry = result["assessment"]
    assert entry["status"] == CONDITIONAL
    inventory = next(finding for finding in entry["findings"] if "Exclude purchases" in finding["reason"])
    assert inventory["evidence"][0]["claim_id"] == "zero-budget-and-tool-inventory"


def test_B17_known_zero_daily_allowance_holds_daily_action():
    source, _ = _source(_fixture())
    result = evaluate_eligible_eyebrow(
        source, {}, {"daily_styling_minutes": 0},
        context=GroomingContext(**BASE, cadence="daily"),
    )
    entry = result["assessment"]
    assert entry["status"] == CONFLICT and not entry["activities"]
    assert any(claim["claim_id"] == "zero-daily-time-keeps-periodic-separate"
               for finding in entry["findings"] for claim in finding["evidence"])


def test_B18_unknown_and_explicit_tool_absence_are_distinct():
    source, _ = _source(_fixture())
    unknown = _run(source, regions={"brows": {"clear_view": True}})
    absent = _run(source, regions={"brows": {"clear_view": True}}, tools=[])
    assert unknown["assessment"]["status"] == NEEDS
    assert any(question["key"] == "tools" for question in unknown["follow_up_questions"])
    assert absent["assessment"]["status"] == CONFLICT
    assert not any(question["key"] == "tools" for question in absent["follow_up_questions"])


def test_B19_previously_answered_prerequisites_are_not_reasked():
    source, _ = _source(_fixture())
    result = _run(source, **BASE, protected=["brow_arch"])
    assert result["follow_up_questions"] == []
    assert result["assessment"]["missing_information"] == []


def test_B20_multiple_missing_inputs_are_prioritized_and_capped():
    source, _ = _source(_fixture())
    result = _run(source, regions={})
    questions = result["follow_up_questions"]
    keys = [question["key"] for question in questions]
    assert keys == ["brows:view", "tools"]
    assert len(questions) <= 3 and len(set(keys)) == len(keys)
    assert [question["priority"] for question in questions] == sorted(
        question["priority"] for question in questions
    )
    assert not result["assessment"]["activities"]


@pytest.mark.parametrize(("omitted_doc", "scenario"), [
    (PRESERVE, "22-preservation"), (CARE, "23-care"), (COMFORT, "24-comfort"), (SAFETY, "25-transitive"),
], ids=lambda value: value)
def test_C22_C25_missing_essential_or_transitive_claim_blocks_action(omitted_doc, scenario):
    fixture = _fixture(omit=frozenset({omitted_doc}))
    source, _ = _source(fixture)
    result = _run(source, **BASE)
    entry = result["assessment"]
    assert entry["status"] != CONDITIONAL or not entry["activities"]
    assert result["decision"]["outcome"] == "knowledge_unavailable"
    assert not entry["activities"]
    assert not result["follow_up_questions"]


def test_C21_missing_arrangement_claim_is_not_reconstructed():
    source, _ = _source(_fixture(missing_claim=CLAIMS[ARRANGE]))
    result = _run(source, **BASE)
    assert result["assessment"]["status"] != CONDITIONAL
    assert result["decision"]["outcome"] == "knowledge_unavailable"
    assert not result["assessment"]["activities"]


def test_C26_ineligible_optional_explanation_is_omitted():
    source, _ = _source(_fixture(observation_support="unknown"))
    result = _run(source, **BASE)
    assert result["assessment"]["status"] == CONDITIONAL
    assert any(issue["reason"] == "optional_claims_omitted"
               for issue in result["assessment"]["knowledge_issues"])
    assert OBSERVATION_TEXT not in json.dumps(result, default=str)


def test_C27_ineligible_optional_alternative_is_removed():
    source, _ = _source(_fixture(reversible_support="unknown"))
    result = _run(source, **BASE)
    entry = result["assessment"]
    assert entry["status"] == CONDITIONAL and entry["activities"]
    assert entry["alternatives"] == []
    assert entry["alternatives_status"] == "unavailable"


def test_C28_unauthorized_scope_is_rejected():
    other = Scope("grooming", "conditional_guidance", ("eyebrow_refinement", "chin"))
    source, _ = _source(_fixture(), scope=other)
    result = _run(source, **BASE)
    assert result["decision"]["outcome"] == "knowledge_unavailable"
    assert not result["assessment"]["activities"]
    assert not result["follow_up_questions"]


def test_C29_withdrawal_blocks_essential_and_optional_claims_without_stale_reuse():
    source, state = _source(_fixture())
    assert _run(source, **BASE)["assessment"]["activities"]
    state["withdrawals"] = Withdrawals(1, claims=frozenset({
        (PRESERVE, 1, CLAIMS[PRESERVE]),
    }))
    withdrawn = _run(source, **BASE)
    assert withdrawn["decision"]["outcome"] == "knowledge_unavailable"
    assert not withdrawn["assessment"]["activities"]
    state["withdrawals"] = Withdrawals(1, claims=frozenset({
        (REVERSIBLE, 1, CLAIMS[REVERSIBLE]),
    }))
    optional = _run(source, **BASE)
    assert optional["assessment"]["status"] == CONDITIONAL
    assert optional["assessment"]["alternatives"] == []
    state["withdrawals"] = Withdrawals(1)
    restored = _run(source, **BASE)
    assert restored["assessment"]["alternatives"]


def test_C30_withdrawn_release_prevents_all_positive_decisions():
    fixture = _fixture()
    source, state = _source(fixture)
    state["withdrawals"] = Withdrawals(1, releases=frozenset({fixture.release.release_id}))
    result = _run(source, **BASE)
    assert result["decision"]["outcome"] == "knowledge_unavailable"
    assert not result["assessment"]["activities"]
    assert not result["follow_up_questions"]


def test_C31_mixed_document_sibling_does_not_leak():
    source, _ = _source(_fixture())
    result = _run(source, **BASE)
    wire = json.dumps(result, default=str)
    assert SIBLING_TEXT not in wire and "unadmitted-sibling-marker" not in wire
    assert all(claim["claim_id"] != "unadmitted-sibling-marker"
               for claim in result["assessment"]["supporting_claims"])


def test_C32_real_draft_knowledge_cannot_enter_the_eligible_path():
    fixture = _fixture()
    real = corpus.load_documents()
    with pytest.raises(ValueError, match="explicitly synthetic"):
        FixtureEligibility(real, release=fixture.release, reviews=fixture.reviews, usages=fixture.usages,
                           simulate_authority=lambda *args: True)


def test_C33_eligible_path_has_no_internal_source_fallback(monkeypatch):
    def fail():
        raise AssertionError("internal corpus fallback attempted")

    monkeypatch.setattr(knowledge, "_load_corpus_index", fail)
    source, _ = _source(_fixture())
    result = _run(source, **BASE)
    assert result["assessment"]["status"] == CONDITIONAL
    assert result["assessment"]["activities"]
    lookup = source.lookup_internal_grooming_claim("rule-grooming-beard-construction", 1, "boxed-beard-construction")
    assert lookup["claim"] is None and lookup["issue"]["reason"]


def test_C34_operational_grooming_result_is_preserved(operational_source):
    result = operational_general(
        operational_source, "eyebrow_refinement", protected=["brow_arch"],
        regions={"brows": {"clear_view": True}}, tools=["brow_brush"],
    )
    assert result["status"] == CONDITIONAL
    assert result["activities"][0]["activity"] == "reversible_brow_arrangement"
    assert any(claim["claim_id"] == "preserve-arch-while-tidying"
               for claim in result["supporting_claims"])


def test_unsupported_objective_is_not_evaluated():
    source, _ = _source(_fixture())
    result = source.retrieve_internal_general_grooming(objective="clean_shaven", region="chin")
    assert result["claims"] == [] and result["issues"] == [{"reason": "unsupported_objective"}]
    assert not result["customer_eligible"]
    assert source.lookup_internal_grooming_profile("grooming-clean-shaven") is None


def test_owner_inputs_are_not_mutated_and_no_customer_contract_is_exposed():
    source, _ = _source(_fixture())
    style = {"face_shape": "oval"}
    preferences = {"appearance_boundaries": "preserve natural arch", "daily_styling_minutes": 5}
    before = deepcopy((style, preferences))
    result = _run(source, **BASE, protected=["brow_arch"])
    assert (style, preferences) == before
    assert result["customer_eligible"] is False
    assert "match_score" not in json.dumps(result) and "look_id" not in json.dumps(result)
