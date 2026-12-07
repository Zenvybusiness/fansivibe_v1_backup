"""Shared eligible grooming over isolated synthetic releases and real evaluators."""

from copy import deepcopy
from dataclasses import replace

import pytest

from app.application.grooming_customer import EligibleGroomingInteraction
from app.application.grooming_eligible import GroomingAdmission, GroomingGrant, beard_scope, general_scope
from app.application.grooming_pilot import (
    BROW_PRESERVE, COMFORT, INVENTORY, LENGTH, PRESERVE, REGROWTH, REVERSIBLE, ROUTINE, TOOL_CARE,
    _ACTIONS, _ARRANGEMENT_TOOLS, _BROW_PRECISION, _CONSTRUCTIONS, _PREP, _PRODUCT,
)
from app.data.ffo import corpus
from app.data.ffo.eligibility import Binding, Decision, Dependency, FixtureRelease, Withdrawals
from tests.test_ffo_eligible_fixture import Fixture, MARK, _pin, _rule
from tests.test_grooming_interaction import owner, selection
from tests.test_grooming_pilot import BOXED, FULL, regions

BROW = general_scope("eyebrow_refinement", "brows")
SIDE = general_scope("sideburn_refinement", "sideburns")
TOOLS = general_scope("tools", None)
ROUTINE_SCOPE = general_scope("combined_minimal", None)
BROW_INPUT = {"regions": {"brows": {"clear_view": True}}, "tools": ["comb"]}
SIDE_INPUT = {"regions": {"sideburns": {"clear_view": True}}, "tools": ["detail_trimmer"],
              "technique_scope_confirmed": True}
MARKER = "UNADMITTED-SIBLING-PRIVATE-MARKER"


@pytest.fixture(scope="module")
def terms():
    documents = corpus.load_documents()
    return {document["canonical_id"]: document for document in documents if document["doc_type"] == "term"}


def release(terms, *, omit=frozenset(), scope_override=None, stale=None, conflict=False,
            families=(), additional_scopes=None):
    documents, members, roots, grants, pins = [], [], [], {}, {}
    sets = {
        BROW: (_ACTIONS["eyebrow_refinement"][1], BROW_PRESERVE, TOOL_CARE, COMFORT, REVERSIBLE, INVENTORY, _BROW_PRECISION),
        SIDE: (_ACTIONS["sideburn_refinement"][1], TOOL_CARE, COMFORT),
        TOOLS: (_ARRANGEMENT_TOOLS, TOOL_CARE),
        ROUTINE_SCOPE: (ROUTINE,),
        beard_scope(FULL): (_CONSTRUCTIONS[FULL], PRESERVE, REGROWTH, COMFORT, LENGTH),
        beard_scope(BOXED): (_CONSTRUCTIONS[BOXED], PRESERVE, REGROWTH, COMFORT, LENGTH),
    }
    sets.update(additional_scopes or {})
    for canonical in families:
        selectors = (_CONSTRUCTIONS[canonical],) if canonical in _CONSTRUCTIONS else (LENGTH,)
        sets[beard_scope(canonical)] = (*selectors, PRESERVE, REGROWTH, COMFORT)
    for index, (scope, selectors) in enumerate(sets.items()):
        bound_scope = scope_override if scope == BROW and scope_override is not None else scope
        stem = f"synthetic-k8r4-{index}"
        doc_ids = [f"rule-{stem}-{i}" for i in range(len(selectors))]
        profile = scope.capability == "grooming.beard"
        scoped_pins = []
        mapping = {}
        for i, (doc_id, selector) in enumerate(zip(doc_ids, selectors, strict=True)):
            document = _rule(doc_id, selector[2], local=tuple(doc_ids[1:]) if i == 0 and not profile else (),
                             kind="construction" if i == 0 and profile else "practical_guidance")
            document["claims"][0]["applicability"]["conditions"] = {"fixture_selection": list(scope.applicability)}
            if i == 0:
                document["claims"].append({**deepcopy(document["claims"][0]), "claim_id": "private-sibling",
                                           "statement": MARKER})
            documents.append(document)
            pin = _pin(document, selector[2])
            if stale is not None and scope == BROW and i == 0:
                pin = replace(pin, **stale)
            scoped_pins.append(pin)
            pins[(scope, selector)] = pin
            mapping[doc_id, selector[2]] = (selector,)
        roles = ["optional" if selector in {REVERSIBLE, INVENTORY, _BROW_PRECISION} else "essential" for selector in selectors]
        if profile:
            document = deepcopy(terms[scope.applicability[0]])
            # Reuse the schema-valid provenance placeholder from the existing
            # fixture pattern. The evaluator and response never consume confidence.
            document.update(doc_id=f"term-{stem}", status="published",
                            provenance={**terms["denim"]["provenance"], "source": MARK})
            document["payload"]["profile"]["claim_references"] = [
                {"doc_id": pin.document_id, "revision": pin.revision, "claim_id": pin.claim_id,
                 "role": "construction" if i == 0 else "practicality", "essential": True}
                for i, pin in enumerate(scoped_pins)
            ]
            documents.append(document)
            root = _pin(document)
            edges = tuple(Dependency(pin, role) for pin, role in zip(scoped_pins, roles, strict=True))
            start = 0
        else:
            root = scoped_pins[0]
            edges = tuple(Dependency(pin, role) for pin, role in zip(scoped_pins[1:], roles[1:], strict=True))
            start = 1
        binding = Binding(root, bound_scope, edges)
        roots.append(binding)
        members.append(binding)
        members.extend(Binding(pin, bound_scope) for selector, pin in zip(selectors[start:], scoped_pins[start:], strict=True)
                       if (scope, selector) not in omit)
        grants[scope] = GroomingGrant(root, mapping)
    release = FixtureRelease("k8r4-synthetic-release", "k8r4-simulated-release", corpus.content_digest(documents),
                             1, tuple(members), frozenset(roots),
                             frozenset({grants[BROW].root}) if conflict else frozenset())
    reviews = tuple(Decision(f"review-{i}", x) for i, x in enumerate(members))
    usages = tuple(Decision(f"usage-{i}", x) for i, x in enumerate(members))
    authority = {(role, item.event_id): item.binding
                 for role, decisions in (("review", reviews), ("usage", usages)) for item in decisions}
    fixture = Fixture(documents, release, reviews, usages, authority)
    fixture.authorize_fixture_release()
    return fixture, grants, pins


def reader(terms, **kwargs):
    fixture, grants, pins = release(terms, **kwargs)
    state = {"value": Withdrawals(1)}
    return GroomingAdmission(fixture.boundary(), grants, lambda: state["value"]), state, pins


def brow(**context):
    return selection(("eyebrow_refinement", None), **{**BROW_INPUT, **context})


@pytest.mark.parametrize("canonical,length", [(FULL, "medium"), (BOXED, "short")])
def test_positive_beard_scope_and_distinct_visual_uncertainty(terms, canonical, length):
    admission, _, _ = reader(terms)
    local = regions(length=length)
    local["neckline"]["edge"] = "defined" if canonical == BOXED else "natural"
    local["overall"]["edge"] = "defined" if canonical == BOXED else "natural"
    result = EligibleGroomingInteraction.guest(admission, selection(profiles=[canonical], regions=local)).response
    item, = result.assessments
    assert item.status in ("guidance", "conditional_guidance") and item.result_type == "beard_profile"
    assert any(note.dimension == "physical" for note in item.findings)
    assert any(note.dimension == "visual" and "unassessed" in note.statement for note in item.findings)
    assert not item.actions and item.construction and item.construction.evidence
    assert MARKER not in result.model_dump_json()


def test_direct_and_supporting_use_distinct_grants_and_no_score(terms):
    admission, _, _ = reader(terms)
    request = selection(("sideburn_refinement", None), ("tools", None), requested_activity="eyebrow_refinement",
                        **SIDE_INPUT)
    result = EligibleGroomingInteraction.guest(admission, request).response
    direct, supporting = result.assessments
    assert direct.actions and direct.provenance.scope_capability == "grooming.direct"
    assert supporting.findings and not supporting.actions
    assert supporting.provenance.scope_capability == "grooming.supporting"
    assert all(ref.capability == "grooming.supporting" for note in supporting.findings for ref in note.evidence)
    assert "score" not in result.model_dump_json() and not result.customer_eligible


def test_support_grant_does_not_unlock_direct_action(terms):
    fixture, grants, _ = release(terms)
    admission = GroomingAdmission(fixture.boundary(), {TOOLS: grants[TOOLS]}, lambda: Withdrawals(1))
    request = selection(("tools", None), ("eyebrow_refinement", None),
                        requested_activity="eyebrow_refinement", **BROW_INPUT)
    support, direct = EligibleGroomingInteraction.guest(admission, request).response.assessments
    assert support.findings and not support.actions
    assert direct.status == "knowledge_unavailable" and not direct.actions


def test_composition_retains_supported_child_and_does_not_admit_sibling(terms):
    admission, _, _ = reader(terms)
    result = EligibleGroomingInteraction.guest(admission, selection(
        ("combined_minimal", None), activities=["eyebrow_refinement", "neckline_refinement"], **BROW_INPUT,
    )).response
    item, = result.assessments
    assert item.status == "partial_guidance" and not item.actions
    first, second = item.children
    assert first.actions and second.status == "knowledge_unavailable" and not second.actions
    assert first.provenance.scope_applicability == ("eyebrow_refinement", "brows")


@pytest.mark.parametrize("change", [
    {"capability": "grooming.beard"}, {"purpose": "explanation"}, {"purpose": "ranking"},
    {"applicability": ("eyebrow_refinement", "chin")},
])
def test_scope_mismatch_denies_before_questions(terms, change):
    admission, _, _ = reader(terms, scope_override=replace(BROW, **change))
    result = EligibleGroomingInteraction.guest(admission, brow(tools=None)).response
    assert result.status == "knowledge_unavailable" and not result.questions


@pytest.mark.parametrize("changes", [{"revision": 2}, {"digest": "0" * 64}])
def test_stale_root_never_serializes_positive(terms, changes):
    admission, _, _ = reader(terms, stale=changes)
    assert EligibleGroomingInteraction.guest(admission, brow()).response.status == "knowledge_unavailable"


def test_essential_safeguard_blocks_and_optional_alternative_is_omitted(terms):
    admission, _, _ = reader(terms, omit={(BROW, COMFORT)})
    assert EligibleGroomingInteraction.guest(admission, brow()).response.status == "knowledge_unavailable"
    admission, _, _ = reader(terms, omit={(BROW, REVERSIBLE)})
    result = EligibleGroomingInteraction.guest(admission, brow()).response.assessments[0]
    assert result.actions and all(note.dimension != "alternative" for note in result.findings)


def test_withdrawing_construction_does_not_fall_back_to_another_profile(terms):
    admission, state, pins = reader(terms)
    pin = pins[beard_scope(BOXED), _CONSTRUCTIONS[BOXED]]
    state["value"] = Withdrawals(1, claims=frozenset({(pin.document_id, pin.revision, pin.claim_id)}))
    result = EligibleGroomingInteraction.guest(admission, selection(profiles=[BOXED, FULL])).response
    assert result.assessments[0].status == "knowledge_unavailable"
    assert result.assessments[1].status == "needs_information"


def test_returning_interaction_reuses_owner_guard_without_exposing_snapshot(terms):
    admission, _, _ = reader(terms)
    request = brow(tools=None)
    record = owner({"beard_color": "SECRET-OWNER-ATTRIBUTE"}, {"max_budget": 0})
    before = deepcopy((record, request.model_dump()))
    owner_state = EligibleGroomingInteraction.returning(admission, request, owner=record)
    guest = EligibleGroomingInteraction.guest(admission, request)
    assert owner_state.response.questions == guest.response.questions
    updated = owner_state.answer("tools", ["comb"])
    assert updated.response.assessments[0].actions
    assert {(basis.requirement, basis.source) for basis in updated.response.assessments[0].context_basis} == {
        ("tool_inventory", "request_context"), ("purchase_boundary", "owner_record"),
    }
    assert not updated.response.questions
    assert updated.answer("tools", []).response.status == "unavailable_prerequisite"
    assert "SECRET-OWNER-ATTRIBUTE" not in updated.response.model_dump_json()
    assert (record, request.model_dump()) == before
    with pytest.raises(ValueError):
        owner_state.answer("tools", ["unsupported-tool"])
    with pytest.raises(ValueError):
        owner_state.answer("owner_id", "spoof")


def test_optional_essential_release_and_old_generation_withdrawal(terms):
    admission, state, pins = reader(terms)
    original = EligibleGroomingInteraction.guest(admission, brow())
    alternative = pins[BROW, REVERSIBLE]
    state["value"] = Withdrawals(1, claims=frozenset({(alternative.document_id, 1, alternative.claim_id)}))
    updated = original.refresh().response.assessments[0]
    assert updated.actions and all(note.dimension != "alternative" for note in updated.findings)
    tool_care = pins[BROW, TOOL_CARE]
    state["value"] = Withdrawals(1, claims=frozenset({(tool_care.document_id, 1, tool_care.claim_id)}))
    assert original.refresh().response.status == "knowledge_unavailable"
    state["value"] = Withdrawals(1, releases=frozenset({"k8r4-synthetic-release"}))
    assert original.refresh().response.status == "knowledge_unavailable"
    state["value"] = Withdrawals(0)
    assert original.refresh().response.status == "knowledge_unavailable"


def test_current_scope_is_rechecked_before_answer_and_after_preparation(terms, monkeypatch):
    admission, state, pins = reader(terms)
    initial = EligibleGroomingInteraction.guest(admission, brow(tools=None))
    assert initial.response.questions
    pin = pins[BROW, COMFORT]
    withdrawn = Withdrawals(1, claims=frozenset({(pin.document_id, 1, pin.claim_id)}))
    state["value"] = withdrawn
    assert initial.answer("tools", ["comb"]).response.status == "knowledge_unavailable"
    from app.application import grooming_customer
    original = grooming_customer._prepare_response

    def prepare_then_withdraw(*args):
        result = original(*args)
        state["value"] = withdrawn
        return result

    state["value"] = Withdrawals(1)
    monkeypatch.setattr(grooming_customer, "_prepare_response", prepare_then_withdraw)
    refreshed = EligibleGroomingInteraction.guest(admission, brow()).response
    assert refreshed.status == "knowledge_unavailable"
    assert not refreshed.assessments[0].actions


def test_processing_failure_sanitized_and_conflicting_release_denied(terms):
    fixture, grants, _ = release(terms, conflict=True)

    def fail():
        raise RuntimeError("INTERNAL-AUTHORITY-SECRET")

    failure = EligibleGroomingInteraction.guest(GroomingAdmission(fixture.boundary(), grants, fail), brow()).response
    assert failure.status == "processing_failure" and not failure.assessments
    assert "INTERNAL-AUTHORITY-SECRET" not in failure.model_dump_json()
    denied = EligibleGroomingInteraction.guest(
        GroomingAdmission(fixture.boundary(), grants, lambda: Withdrawals(1)), brow(),
    ).response
    assert denied.status == "knowledge_unavailable"


def test_representative_beard_families_share_projection_without_variant_substitution(terms):
    families = ("grooming-stubble", "grooming-classic-goatee", "grooming-sideburns",
                "grooming-mutton-chops", "grooming-clean-shaven", "grooming-natural-moustache")
    admission, _, _ = reader(terms, families=families)
    for canonical in families:
        construction = terms[canonical]["payload"]["profile"]["construction"]
        observed = {name: data for name, data in construction["regions"].items()}
        if construction.get("edge") == "defined":
            observed["overall"] = {**observed.get("overall", {}), "edge": "defined"}
        item = EligibleGroomingInteraction.guest(
            admission, selection(profiles=[canonical], regions=observed),
        ).response.assessments[0]
        if canonical == "grooming-natural-moustache":
            assert item.status == "unsupported_action" and item.construction is None
        else:
            assert item.status in ("conditional_guidance", "guidance") and item.construction
    variation = EligibleGroomingInteraction.guest(
        admission, selection(profiles=["grooming-chevron-moustache"]),
    ).response.assessments[0]
    assert variation.status == "knowledge_unavailable" and variation.construction is None


@pytest.mark.parametrize("context,status", [
    ({"reported_discomfort": "recurring"}, "comfort_hold"),
    ({"desired_finish": "defined", "protected": ["brow_arch"]}, "preservation_conflict"),
])
def test_direct_hold_states_and_exact_executed_refs(terms, context, status):
    admission, _, _ = reader(terms)
    item = EligibleGroomingInteraction.guest(admission, brow(**context)).response.assessments[0]
    assert item.status == status and not item.actions
    assert all(ref.doc_id.startswith("rule-synthetic-") and ref.digest
               for finding in item.findings for ref in finding.evidence)
    assert all("private-sibling" != ref.claim_id for finding in item.findings for ref in finding.evidence)


def test_physical_incompatibility_has_its_own_state(terms):
    admission, _, _ = reader(terms)
    observed = regions(length="medium", cheeks="partial")
    item = EligibleGroomingInteraction.guest(
        admission, selection(profiles=[FULL], regions=observed),
    ).response.assessments[0]
    assert item.status == "physical_incompatibility"


def test_unadmitted_allowance_does_not_generate_a_question(terms):
    admission, _, _ = reader(terms)
    result = EligibleGroomingInteraction.guest(admission, brow(cadence="daily")).response
    assert result.status == "knowledge_unavailable" and not result.questions
    assert not result.assessments[0].actions


def test_mid_serialization_optional_withdrawal_refreshes_without_dropping_action(terms, monkeypatch):
    from app.application import grooming_customer

    admission, state, pins = reader(terms)
    original = grooming_customer._prepare_response
    pin = pins[BROW, REVERSIBLE]

    def prepare_then_withdraw(*args):
        result = original(*args)
        state["value"] = Withdrawals(1, claims=frozenset({(pin.document_id, pin.revision, pin.claim_id)}))
        return result

    monkeypatch.setattr(grooming_customer, "_prepare_response", prepare_then_withdraw)
    item = EligibleGroomingInteraction.guest(admission, brow()).response.assessments[0]
    assert item.actions and all(note.dimension != "alternative" for note in item.findings)


def test_products_and_practical_information_stay_scoped_without_a_shave_grant(terms):
    products = general_scope("products", "chin")
    practical = general_scope("practical_constraints", "chin")
    admission, _, _ = reader(terms, additional_scopes={products: (_PREP, _PRODUCT, INVENTORY),
                                                       practical: (INVENTORY,)})
    request = selection(("products", "chin"), ("practical_constraints", "chin"), ("clean_shaven", "chin"),
                        requested_activity="clean_shaven", tools=["manual_razor"],
                        existing_products=["shave_prep"], avoid_purchases=True)
    support, constraints, direct = EligibleGroomingInteraction.guest(admission, request).response.assessments
    assert support.result_type == constraints.result_type == "supporting_information"
    assert any("shaving cream or gel" in note.statement for note in support.findings)
    assert any("existing resources" in note.statement.lower() for note in constraints.findings)
    assert not support.actions and not constraints.actions
    assert direct.status == "knowledge_unavailable" and not direct.actions
