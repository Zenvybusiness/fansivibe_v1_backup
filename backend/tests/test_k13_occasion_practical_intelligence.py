from __future__ import annotations

import pytest

from app.application import occasion_practical_intelligence as k13
from app.data.ffo import corpus
from app.domain.owner_context import OwnerContext


@pytest.fixture(scope="module")
def docs() -> list[dict]:
    return corpus.load_documents()


@pytest.fixture(scope="module")
def index(docs: list[dict]) -> dict:
    return corpus.build_index(docs)


def _elig() -> k13.OccasionKnowledgeEligibility:
    return k13.OccasionKnowledgeEligibility.internal()


def _base_request(index: dict, **overrides) -> k13.OccasionPracticalRequest:
    defaults = dict(
        evaluation_index=index,
        knowledge_eligibility=_elig(),
    )
    defaults.update(overrides)
    return k13.OccasionPracticalRequest(**defaults)


def test_missing_occasion_question_answers_into_request_context_without_profile_write(index: dict) -> None:
    interaction = k13.OccasionPracticalInteraction.create(_base_request(index))
    question = next(q for q in interaction.evaluation.clarification_questions if q.question_id == "specify_occasion")
    clarified = interaction.answer(question.question_id, "office")
    assert clarified.request.occasion == "office"
    assert clarified.evaluation.resolved_occasion["canonical_id"] == "office"
    assert k13.decision_request_context(clarified.request) == {
        "occasion": "office", "activity": None, "request_budget_cap": None,
        "request_budget_currency": None, "request_styling_minutes": None,
        "answer_provenance": ({"question_id": "specify_occasion", "value": "office", "source": "temporary_clarification"},),
    }


def test_temporary_budget_answer_is_validated_and_projects_without_profile_write(index: dict) -> None:
    interaction = k13.OccasionPracticalInteraction.create(_base_request(index, occasion="office"))
    question = next(q for q in interaction.evaluation.clarification_questions if q.question_id == "clarify_budget")
    clarified = interaction.answer(question.question_id, "5000 INR")
    assert clarified.request.max_budget == 5000
    assert clarified.request.budget_currency == "INR"
    projected = k13.decision_request_context(clarified.request)
    assert projected["request_budget_cap"] == 5000
    assert projected["request_budget_currency"] == "INR"
    assert projected["answer_provenance"] == ({
        "question_id": "clarify_budget", "value": "5000 INR", "source": "temporary_clarification",
    },)
    assert clarified.request.temporary_context["request_budget_source"] == "temporary_clarification"
    with pytest.raises(ValueError, match="supported currency"):
        interaction.answer(question.question_id, "5000 XYZ")


def test_occasion_and_dress_code_distinctions_and_precedence_policy(index: dict) -> None:
    interview = k13.evaluate_occasion_practical(_base_request(
        index, occasion="interview", operational_vocabulary="ai_stylist_intent", operational_code="interview",
    ))
    office = k13.evaluate_occasion_practical(_base_request(index, occasion="office"))
    assert interview.resolved_occasion["canonical_id"] == "interview"
    assert interview.resolved_occasion["legacy_code"] == "office"
    assert office.resolved_occasion["canonical_id"] == "office"

    wedding = k13.evaluate_occasion_practical(_base_request(index, occasion="wedding"))
    formal_event = k13.evaluate_occasion_practical(_base_request(index, occasion="formal-social-event"))
    assert wedding.resolved_occasion["canonical_id"] == "wedding"
    assert formal_event.resolved_occasion["canonical_id"] == "formal-social-event"

    dinner = k13.evaluate_occasion_practical(_base_request(index, occasion="dinner"))
    date = k13.evaluate_occasion_practical(_base_request(index, occasion="date"))
    assert dinner.resolved_occasion["canonical_id"] == "dinner"
    assert date.resolved_occasion["canonical_id"] == "date"

    ambig = k13.evaluate_occasion_practical(_base_request(index, occasion="formal"))
    assert ambig.resolved_occasion["ambiguous"] is True
    assert ambig.subject_findings["occasion_taxonomy_and_relationships"].status == "needs_information"

    # Host vs employer conflicting hard requirements are evaluated together, not silently prioritized
    conflict_eval = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        explicit_requirements=(
            k13.ExplicitRequirement("r1", "explicit_host_requirement", "dress_code", "black_tie"),
            k13.ExplicitRequirement("r2", "explicit_employer_requirement", "dress_code", "business_casual"),
        ),
    ))
    assert conflict_eval.overall_status == "conflict"
    assert any(c.category == "dress_requirement_conflict" for c in conflict_eval.conflicts)

    # Garment category alone does not establish formality
    unknown_shirt = k13.PracticalGarmentItem(item_id="s1", category="shirt")
    formality_eval = k13.evaluate_occasion_practical(_base_request(
        index, occasion="office", items=(unknown_shirt,),
    ))
    assert formality_eval.subject_findings["formality_and_situational_appropriateness"].status == "needs_information"


def test_lifestyle_and_user_model_consumption(index: dict) -> None:
    owner_walking = OwnerContext(
        daily_routine="mostly_standing",
        regular_activities=("walking",),
        comfort_requirements=("non_restrictive_fit",),
        lifestyle_note="prefers breathable layers",
    )
    tight_heel = k13.PracticalGarmentItem(
        item_id="heel1", category="footwear", role="footwear",
        fit="tight", footwear_support="unsupportive",
    )
    res_walk = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        items=(tight_heel,),
        user_context=k13.PracticalUserContext(
            owner_context=owner_walking,
            daily_routine=owner_walking.daily_routine,
            regular_activities=owner_walking.regular_activities,
            comfort_requirements=owner_walking.comfort_requirements,
            lifestyle_note=owner_walking.lifestyle_note,
        ),
    ))
    assert res_walk.overall_status == "conflict"
    assert any(c.category == "personal_boundary_conflict" for c in res_walk.conflicts)
    assert any(c.category == "movement_or_functional_conflict" for c in res_walk.conflicts)
    # Free-text lifestyleNote stays provided_uninterpreted
    note_entry = [u for u in res_walk.user_model_consumption if u["field"] == "lifestyleNote_and_practicalRestrictions"]
    assert note_entry and note_entry[0]["classification"] == "provided_uninterpreted"
    # Temporary office selection does not establish confirmed occupation
    occ_entry = [u for u in res_walk.user_model_consumption if u["field"] == "confirmed_occupation"]
    assert occ_entry and occ_entry[0]["classification"] == "unknown"


def test_weather_and_environment_handling(index: dict) -> None:
    cotton_shirt = k13.PracticalGarmentItem(item_id="c1", category="shirt", material="cotton")
    outdoor_rain = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="commuting",
        exposure="outdoor",
        weather=k13.WeatherContext(kind="observation", conditions=("rain",), exposure="outdoor"),
        items=(cotton_shirt,),
    ))
    indoor_rain = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        exposure="indoor",
        weather=k13.WeatherContext(kind="observation", conditions=("rain",), exposure="indoor"),
        items=(cotton_shirt,),
    ))
    assert any("waterproofing" in lim.lower() for lim in outdoor_rain.conditional_limitations)
    assert any("indoor" in lim.lower() for lim in indoor_rain.conditional_limitations)

    stale_weather = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="outdoor-activity",
        exposure="outdoor",
        weather=k13.WeatherContext(kind="forecast", is_stale=True, conditions=("cold",)),
        items=(cotton_shirt,),
    ))
    assert stale_weather.subject_findings["weather_climate_and_seasonal_intelligence"].status == "needs_information"


def test_time_budget_ownership_and_availability(index: dict) -> None:
    # Excessive prep time -> conflict; unknown care -> stays unknown
    slow_suit = k13.PracticalGarmentItem(
        item_id="suit1", category="suit", preparation_minutes=30, ownership_state="verified_owned", availability_state="available",
    )
    time_eval = k13.evaluate_occasion_practical(_base_request(
        index, occasion="meeting", preparation_time_minutes=10, items=(slow_suit,),
    ))
    assert time_eval.overall_status == "conflict"
    assert any(c.category == "time_and_effort_conflict" for c in time_eval.conflicts)
    assert any("care instructions" in lim.lower() for lim in time_eval.conditional_limitations)

    # Unavailable owned item
    laundry_shirt = k13.PracticalGarmentItem(
        item_id="l1", category="shirt", ownership_state="verified_owned", availability_state="in_laundry",
    )
    avail_eval = k13.evaluate_occasion_practical(_base_request(
        index, occasion="office", items=(laundry_shirt,), inventory_completeness="partial",
    ))
    assert avail_eval.overall_status == "conflict"
    assert any("in_laundry" in c.statement for c in avail_eval.conflicts)
    assert any("no definitive wardrobe gap" in lim.lower() for lim in avail_eval.conditional_limitations)

    # Mixed currencies & unknown price
    usd_item = k13.PracticalGarmentItem(item_id="u1", category="shirt", owned=False, price=50.0, currency="USD")
    inr_item = k13.PracticalGarmentItem(item_id="i1", category="trousers", owned=False, price=2000.0, currency="INR")
    unknown_price = k13.PracticalGarmentItem(item_id="p1", category="shoes", owned=False, price=None)
    mixed_eval = k13.evaluate_occasion_practical(_base_request(
        index, occasion="office", max_budget=3000.0, budget_currency="INR", items=(usd_item, inr_item, unknown_price),
    ))
    assert mixed_eval.overall_status == "conflict"
    assert any(c.conflict_id == "mixed_currency" for c in mixed_eval.conflicts)
    assert any("price is unknown" in lim.lower() for lim in mixed_eval.conditional_limitations)


def test_multi_context_alternatives_and_interaction(index: dict) -> None:
    casual_tee = k13.PracticalGarmentItem(
        item_id="tee1", category="t_shirt", construction="knit", ownership_state="verified_owned", availability_state="available",
    )
    formal_blazer = k13.PracticalGarmentItem(
        item_id="blz1", category="blazer", construction="tailored", ownership_state="verified_owned", availability_state="available",
    )
    # Multi-context: work + dinner
    mc_eval = k13.evaluate_occasion_practical(_base_request(
        index,
        purpose="multi_context_evaluation",
        trip_duration_days=3,
        items=(casual_tee,),
        contexts=(
            k13.MultiContextSpec("ctx_work", occasion="office", explicit_requirements=(
                k13.ExplicitRequirement("w1", "explicit_employer_requirement", "dress_code", "business_formal"),
            )),
            k13.MultiContextSpec("ctx_dinner", occasion="dinner"),
        ),
    ))
    assert mc_eval.multi_context_findings["active"] is True
    assert mc_eval.multi_context_findings["trip_duration_days"] == 3
    assert mc_eval.overall_status == "conflict"

    # Alternatives: rejecting preserved-item mutation & no_alternative
    bad_alt = k13.PracticalAlternativeSpec(
        alternative_id="alt_bad", replaces_item_ids=("tee1",), adds_items=(formal_blazer,),
    )
    alt_eval = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        items=(casual_tee,),
        preserved_item_ids=("tee1",),
        alternatives=(bad_alt,),
        explicit_requirements=(k13.ExplicitRequirement("e1", "explicit_employer_requirement", "dress_code", "business_formal"),),
    ))
    assert alt_eval.actual_alternative_evaluations[0].status == "conflict"
    assert alt_eval.subject_findings["practical_conflicts_tradeoffs_and_alternatives"].status == "no_alternative"

    # Interaction: bounded <= 3 questions, temporary answer updates finding without mutating persistent state
    interaction = k13.OccasionPracticalInteraction.create(_base_request(index, occasion="formal"))
    assert 1 <= len(interaction.evaluation.clarification_questions) <= 3
    answered = interaction.answer("indoor_or_outdoor", "outdoor")
    assert answered.request.exposure == "outdoor"
    assert answered.evaluation.contextual_information_scope["user_state_mutated"] is False


def test_eligibility_fail_closed_and_published_digest_preserved(docs: list[dict], index: dict) -> None:
    published_docs = [d for d in docs if d["status"] == "published"]
    assert corpus.content_digest(published_docs) == "ebc7d76e9810cf9ba137ed3db65872e7db2afa4aac8ea6802baeca6a6ab06bc9"

    # Default eligibility (synthetic_internal=False) fails closed
    closed_eval = k13.evaluate_occasion_practical(k13.OccasionPracticalRequest(
        occasion="office", evaluation_index=index,
    ))
    assert closed_eval.overall_status == "knowledge_unavailable"

    # Stale essential doc fails closed
    stale_eval = k13.evaluate_occasion_practical(k13.OccasionPracticalRequest(
        occasion="office",
        evaluation_index=index,
        knowledge_eligibility=k13.OccasionKnowledgeEligibility(
            synthetic_internal=True,
            stale_doc_ids=frozenset({"rule-k13-dress-code-intelligence"}),
        ),
    ))
    assert stale_eval.overall_status == "knowledge_unavailable"

    # All 16 subjects present in internal evaluation
    ok_eval = k13.evaluate_occasion_practical(_base_request(index, occasion="office"))
    assert set(ok_eval.subject_findings.keys()) == set(k13.K13_SUBJECTS)


@pytest.mark.parametrize(
    "scenario_id,kwargs,expected_status",
    [
        ("A_outdoor_wedding_hot", {"occasion": "wedding", "exposure": "outdoor", "weather": k13.WeatherContext(kind="forecast", conditions=("heat",), exposure="outdoor")}, "needs_information"),
        ("B_interview_owned_only", {"occasion": "interview", "owned_only": True, "items": (k13.PracticalGarmentItem(item_id="b1", category="shirt", construction="tailored", ownership_state="verified_owned", availability_state="available"),)}, "needs_information"),
        ("C_office_streetwear_pref", {"occasion": "office", "user_context": k13.PracticalUserContext(preferred_aesthetics=("streetwear",))}, "needs_information"),
        ("D_sophisticated_no_tight", {"occasion": "dinner", "desired_expression": "sophisticated", "user_context": k13.PracticalUserContext(comfort_requirements=("non_restrictive_fit",)), "items": (k13.PracticalGarmentItem(item_id="d1", category="trousers", fit="tight"),)}, "conflict"),
        ("E_max_budget_inr_0", {"occasion": "casual-outing", "max_budget": 0.0, "budget_currency": "INR", "items": (k13.PracticalGarmentItem(item_id="e1", category="shirt", owned=False, price=500.0, currency="INR"),)}, "conflict"),
        ("F_unknown_price", {"occasion": "office", "max_budget": 1000.0, "budget_currency": "INR", "items": (k13.PracticalGarmentItem(item_id="f1", category="shirt", owned=False, price=None),)}, "needs_information"),
        ("G_walking_standing_hours", {"occasion": "office", "activity": "walking and standing", "items": (k13.PracticalGarmentItem(item_id="g1", category="footwear", role="footwear", footwear_support="unsupportive"),)}, "conflict"),
        ("H_ten_minutes_prep", {"occasion": "meeting", "preparation_time_minutes": 10, "items": (k13.PracticalGarmentItem(item_id="h1", category="shirt", preparation_minutes=20),)}, "conflict"),
        ("I_three_day_business_trip", {"purpose": "multi_context_evaluation", "trip_duration_days": 3, "contexts": (k13.MultiContextSpec("c1", occasion="meeting"),)}, "needs_information"),
        ("J_work_then_dinner", {"purpose": "multi_context_evaluation", "contexts": (k13.MultiContextSpec("w", occasion="office"), k13.MultiContextSpec("d", occasion="dinner"))}, "needs_information"),
        ("K_preserved_garment_conflict", {"occasion": "office", "preserved_item_ids": ("k1",), "items": (k13.PracticalGarmentItem(item_id="k1", category="t_shirt", construction="knit"),), "explicit_requirements": (k13.ExplicitRequirement("ek", "explicit_employer_requirement", "dress_code", "business_formal"),)}, "conflict"),
        ("L_host_non_default_dress_code", {"occasion": "dinner", "explicit_requirements": (k13.ExplicitRequirement("el", "explicit_host_requirement", "dress_code", "black_tie"),)}, "needs_information"),
        ("M_weather_stale", {"occasion": "outdoor-activity", "exposure": "outdoor", "weather": k13.WeatherContext(kind="observation", is_stale=True)}, "needs_information"),
        ("N_temporary_correction", {"occasion": "office", "temporary_context": {"corrected": True}}, "needs_information"),
        ("O_confirmed_lifestyle_change", {"occasion": "office", "user_context": k13.PracticalUserContext(daily_routine="mostly_standing", regular_activities=("walking",))}, "needs_information"),
        ("P_insufficient_info", {"purpose": "general_contextual_guidance"}, "needs_information"),
        ("Q_host_vs_personal_boundary", {"occasion": "party", "explicit_requirements": (k13.ExplicitRequirement("eq", "explicit_host_requirement", "dress_code", "cocktail_attire"),), "user_context": k13.PracticalUserContext(personal_boundaries=("modest_coverage",))}, "conflict"),
        ("R_free_unowned_zero_budget", {"occasion": "casual-outing", "max_budget": 0.0, "budget_currency": "INR", "owned_only": True, "items": (k13.PracticalGarmentItem(item_id="r1", category="shirt", owned=False, price=0.0, currency="INR"),)}, "conflict"),
        ("S_unavailable_owned_garment", {"occasion": "office", "items": (k13.PracticalGarmentItem(item_id="s1", category="shirt", ownership_state="verified_owned", availability_state="in_laundry"),)}, "conflict"),
        ("T_alt_aesthetic_violates_practical", {"occasion": "office", "max_budget": 100.0, "budget_currency": "INR", "items": (k13.PracticalGarmentItem(item_id="t0", category="shirt", ownership_state="verified_owned", availability_state="available"),), "alternatives": (k13.PracticalAlternativeSpec("alt_t", replaces_item_ids=("t0",), adds_items=(k13.PracticalGarmentItem(item_id="t1", category="shirt", construction="tailored", owned=False, price=500.0, currency="INR"),)),)}, "no_alternative"),
    ],
)
def test_representative_scenarios_a_through_t(index: dict, scenario_id: str, kwargs: dict, expected_status: str) -> None:
    res = k13.evaluate_occasion_practical(_base_request(index, **kwargs))
    assert res.overall_status == expected_status, (scenario_id, res.overall_status, res.conflicts)


def test_footwear_heel_label_conditional_not_conflict(index: dict) -> None:
    res = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        activity="walking and standing",
        weather=k13.WeatherContext(kind="observation", temperature_c=22.0, conditions=("clear",), exposure="indoor"),
        items=(k13.PracticalGarmentItem(item_id="g_heel", category="footwear", role="footwear", footwear_support="heeled", construction="tailored"),),
    ))
    assert res.overall_status != "conflict"
    assert res.subject_findings["comfort_movement_and_functional_intelligence"].status == "supported_with_conditions"
    assert not any(c.conflict_id == "footwear_movement_g_heel" for c in res.conflicts)
    assert any("heel label" in lim for lim in res.conditional_limitations)


def test_eligibility_binding_and_customer_eligible_not_standalone(index: dict) -> None:
    # customer_eligible=True alone without document/revision/digest/claim/capability/purpose/scope binding fails closed
    res = k13.evaluate_occasion_practical(k13.OccasionPracticalRequest(
        occasion="office",
        knowledge_eligibility=k13.OccasionKnowledgeEligibility(customer_eligible=True),
        evaluation_index=index,
    ))
    assert res.overall_status == "knowledge_unavailable"

    # Digest mismatch fails closed even with synthetic_internal=True
    res_bad_digest = k13.evaluate_occasion_practical(k13.OccasionPracticalRequest(
        occasion="office",
        knowledge_eligibility=k13.OccasionKnowledgeEligibility(
            synthetic_internal=True,
            expected_digests=(("rule-k13-occasion-context-fundamentals", "bad_digest"),),
        ),
        evaluation_index=index,
    ))
    assert res_bad_digest.overall_status == "knowledge_unavailable"

    # Capability/purpose/usage_scope mismatch fails closed
    res_bad_scope = k13.evaluate_occasion_practical(k13.OccasionPracticalRequest(
        occasion="office",
        knowledge_eligibility=k13.OccasionKnowledgeEligibility(
            synthetic_internal=True,
            required_capability="other_capability",
        ),
        evaluation_index=index,
    ))
    assert res_bad_scope.overall_status == "knowledge_unavailable"


def test_lower_evaluator_findings_affect_k13_decisions(index: dict) -> None:
    res = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        weather=k13.WeatherContext(kind="observation", temperature_c=22.0, conditions=("clear",), exposure="indoor"),
        items=(k13.PracticalGarmentItem(item_id="s1", category="shirt", construction="tailored"),),
        k11_findings=({"status": "conflict", "statement": "K11 outfit coherence conflict between items."},),
    ))
    assert res.overall_status == "conflict"
    assert any(c.conflict_id == "k11_finding_0" for c in res.conflicts)


def test_trip_duration_affects_findings(index: dict) -> None:
    # 3-day trip with dry-clean-only garment and no_laundry is conditional (rewearable), NOT a conflict
    res_cond = k13.evaluate_occasion_practical(_base_request(
        index,
        purpose="multi_context_evaluation",
        trip_duration_days=3,
        temporary_practical_requirements=("no_laundry",),
        weather=k13.WeatherContext(kind="forecast", temperature_c=20.0, conditions=("clear",)),
        items=(k13.PracticalGarmentItem(item_id="s1", category="shirt", construction="tailored", care_instructions=("dry_clean_only",)),),
        contexts=(k13.MultiContextSpec("c1", occasion="meeting"),),
    ))
    assert res_cond.overall_status != "conflict"
    assert not res_cond.multi_context_findings["cross_context_conflicts"]
    assert any("rewear" in lim.lower() or "special-care" in lim.lower() for lim in res_cond.multi_context_findings["limitations"])

    # Explicit single_wear requirement with no_laundry and fewer items than days IS a demonstrated conflict
    res_conf = k13.evaluate_occasion_practical(_base_request(
        index,
        purpose="multi_context_evaluation",
        trip_duration_days=3,
        temporary_practical_requirements=("no_laundry", "single_wear"),
        weather=k13.WeatherContext(kind="forecast", temperature_c=20.0, conditions=("clear",)),
        items=(k13.PracticalGarmentItem(item_id="s1", category="shirt", construction="tailored", care_instructions=("dry_clean_only",)),),
        contexts=(k13.MultiContextSpec("c1", occasion="meeting"),),
    ))
    assert res_conf.multi_context_findings["overall_status"] == "conflict"
    assert res_conf.multi_context_findings["cross_context_conflicts"]


def test_preparation_time_preference_vs_explicit_deadline(index: dict) -> None:
    item = k13.PracticalGarmentItem(item_id="g1", category="shirt", construction="tailored", preparation_minutes=25)
    # Recurring daily_styling_minutes=10 is soft context -> conditional, NOT hard conflict
    res_pref = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="wedding",
        weather=k13.WeatherContext(kind="observation", temperature_c=22.0, conditions=("clear",), exposure="indoor"),
        items=(item,),
        user_context=k13.PracticalUserContext(daily_styling_minutes=10),
    ))
    assert res_pref.overall_status != "conflict"
    assert res_pref.subject_findings["time_effort_and_maintenance_intelligence"].status == "supported_with_conditions"

    # Explicit temporary preparation_time_minutes=10 IS a hard deadline -> conflict
    res_hard = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="wedding",
        weather=k13.WeatherContext(kind="observation", temperature_c=22.0, conditions=("clear",), exposure="indoor"),
        items=(item,),
        preparation_time_minutes=10,
        user_context=k13.PracticalUserContext(daily_styling_minutes=10),
    ))
    assert res_hard.overall_status == "conflict"
    assert any(c.conflict_id == "prep_time_g1" for c in res_hard.conflicts)


def test_missing_budget_currency_and_zero_budget_semantics(index: dict) -> None:
    usd_item = k13.PracticalGarmentItem(item_id="u1", category="shirt", construction="tailored", owned=False, price=150.0, currency="USD")
    # Missing budget_currency does not compare USD price against max_budget
    res_missing_cur = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        weather=k13.WeatherContext(kind="observation", temperature_c=22.0, conditions=("clear",), exposure="indoor"),
        items=(usd_item,),
        max_budget=100.0,
        budget_currency=None,
    ))
    assert res_missing_cur.overall_status == "needs_information"

    # Zero budget (0 INR) is distinct from owned_only (free unowned item allowed)
    free_unowned = k13.PracticalGarmentItem(item_id="f1", category="shirt", construction="tailored", owned=False, price=0.0, currency="INR")
    res_zero = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="office",
        weather=k13.WeatherContext(kind="observation", temperature_c=22.0, conditions=("clear",), exposure="indoor"),
        items=(free_unowned,),
        max_budget=0.0,
        budget_currency="INR",
        owned_only=False,
    ))
    assert res_zero.overall_status != "conflict"


def test_weather_location_mismatch_and_self_reported(index: dict) -> None:
    res_loc = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="outdoor-activity",
        location="Mumbai",
        weather=k13.WeatherContext(kind="observation", location="Delhi", temperature_c=28.0, conditions=("clear",)),
        items=(k13.PracticalGarmentItem(item_id="s1", category="shirt"),),
    ))
    assert res_loc.overall_status == "needs_information"

    res_self = k13.evaluate_occasion_practical(_base_request(
        index,
        occasion="outdoor-activity",
        weather=k13.WeatherContext(kind="self_reported", temperature_c=28.0, conditions=("clear",)),
        items=(k13.PracticalGarmentItem(item_id="s1", category="shirt"),),
    ))
    assert res_self.subject_findings["weather_climate_and_seasonal_intelligence"].status == "supported_with_conditions"
    assert any("customer-reported" in lim for lim in res_self.conditional_limitations)
