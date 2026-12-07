from __future__ import annotations

import json
from dataclasses import replace

import pytest

from app.application import color_intelligence as k9
from app.application import garment_intelligence as k10
from app.application.outfit_intelligence import (
    CompleteOutfitEvaluation,
    CompleteOutfitItem,
    CompleteOutfitRequest,
    FeedbackEvent,
    K11_SUBJECTS,
    KnowledgeEligibility,
    OutfitAlternativeSpec,
    OutfitInteraction,
    SUBJECT_CLAIM_IDS,
    answer_clarification,
    correct_item,
    evaluate_alternative,
    evaluate_complete_outfit,
    no_alternative,
)
from app.data.ffo import corpus
from app.domain.learning_controls import LearningControls
from app.domain.services.analysis_rules import FeedbackContext

INDEX = corpus.build_index(corpus.load_documents())


def req(items=(), **overrides):
    return CompleteOutfitRequest(
        current_items=tuple(items),
        knowledge_eligibility=KnowledgeEligibility.internal(),
        evaluation_index=INDEX,
        **overrides,
    )


def top(item_id="top1", **overrides):
    values = dict(item_id=item_id, name="Shirt", category="tops", color="white", material="cotton", owned=True, available=True, role="top", information_state="confirmed")
    values.update(overrides)
    return CompleteOutfitItem(**values)


def bottom(item_id="bottom1", **overrides):
    values = dict(item_id=item_id, name="Trousers", category="bottoms", color="black", material="cotton", owned=True, available=True, role="bottom", information_state="confirmed")
    values.update(overrides)
    return CompleteOutfitItem(**values)


def separates(**overrides):
    return req((top(), bottom()), formula_id="everyday-separates", **overrides)


def evaluation(**overrides):
    return evaluate_complete_outfit(separates(**overrides))


def test_baseline_k11_1_corpus_and_sixteen_dimensions():
    result = evaluation()
    assert len(K11_SUBJECTS) == 16
    assert set(result.dimensions) == set(K11_SUBJECTS)
    assert set(SUBJECT_CLAIM_IDS) == set(K11_SUBJECTS)
    assert result.evaluation_version == "k11.2.v1"
    assert result.knowledge_eligibility["customer_eligible"] is False
    assert result.learning_boundary["persisted"] is False


def test_a_separates_based_composition_with_optional_accessory_absent():
    result = evaluation()
    assert result.missing_required_roles == ()
    assert "functional_accessory" in result.optional_additions
    assert not any("accessory" in role for role in result.missing_required_roles)
    assert result.dimensions["outfit_fundamentals_composition"].status != "needs_information"


def test_b_full_body_formula_without_separate_top_and_bottom():
    item = CompleteOutfitItem(item_id="dress", name="Dress", category="tops", color="black", owned=True, role="full_body_garment", subcategory="dress")
    result = evaluate_complete_outfit(req((item,), formula_id="full-body-garment-outfit"))
    assert result.missing_required_roles == ()
    assert result.applicable_formula["formula_id"] == "full-body-garment-outfit"
    assert "top" not in result.missing_required_roles
    assert "bottom" not in result.missing_required_roles


def test_c_traditional_multi_piece_formula():
    item = CompleteOutfitItem(item_id="traditional", name="Traditional piece", category="tops", color="red", owned=True, role="traditional_component", subcategory="traditional component")
    result = evaluate_complete_outfit(req((item,), formula_id="traditional-multi-piece"))
    assert result.missing_required_roles == ()
    assert result.applicable_formula["formula_id"] == "traditional-multi-piece"
    assert "top" not in result.missing_required_roles and "bottom" not in result.missing_required_roles


def test_d_required_role_missing_versus_optional_role_missing():
    result = evaluate_complete_outfit(req((top(),), formula_id="everyday-separates"))
    assert "bottom" in result.missing_required_roles
    assert "bottom" not in result.optional_additions
    assert result.optional_additions
    optional = [role for role in result.optional_additions if role not in result.missing_required_roles]
    assert optional


def test_e_multiple_accessories_with_distinct_functions():
    accessory1 = CompleteOutfitItem(item_id="a1", name="Belt", category="accessories", color="black", material="leather", owned=True, role="functional_accessory", subcategory="belt", properties={"purpose": "functional", "belt_loop_check": True})
    accessory2 = CompleteOutfitItem(item_id="a2", name="Watch", category="accessories", color="gold", material="metal", owned=True, role="decorative_accessory", subcategory="watch", properties={"purpose": "decorative"})
    result = evaluate_complete_outfit(req((top(), bottom(), accessory1, accessory2), formula_id="everyday-separates"))
    resolved = {item["name"]: item for item in result.resolved_outfit_items}
    assert resolved["Belt"]["subcategory"] == "belt"
    assert resolved["Watch"]["subcategory"] == "watch"
    assert resolved["Belt"]["properties"]["purpose"] == "functional"
    assert resolved["Watch"]["properties"]["purpose"] == "decorative"


def test_f_generic_accessory_remains_unresolved():
    item = CompleteOutfitItem(item_id="a", name="Accessory", category="accessories", color="black", owned=True, role="functional_accessory")
    result = evaluate_complete_outfit(req((top(), bottom(), item), formula_id="everyday-separates"))
    assert not any(name in result.dimensions["accessories"].conditions for name in ("belt", "watch", "jewelry"))
    assert any("unresolved" in c.casefold() for c in result.dimensions["accessories"].conditions)
    assert item.subcategory is None


def test_g_footwear_subtype_and_hem_relationship_with_adequate_evidence():
    shoe = CompleteOutfitItem(item_id="shoe", name="Sneakers", category="footwear", subcategory="sneakers", color="white", material="leather", owned=True, role="footwear", properties={"hem_relationship": "cropped", "construction": ["upper"], "coverage": "partial", "activity": "walking"})
    result = evaluate_complete_outfit(req((top(), bottom(), shoe), formula_id="everyday-separates"))
    assert shoe.subcategory == "sneakers"
    assert shoe.properties["hem_relationship"] == "cropped"
    assert result.dimensions["footwear"].status == "supported_with_conditions"
    assert not any("Hem relationship not supplied" in c for c in result.dimensions["footwear"].conditions)


def test_h_layering_visual_guidance_with_insufficient_physical_ease_evidence():
    outer = CompleteOutfitItem(item_id="jacket", name="Jacket", category="outerwear", color="black", material="wool", owned=True, role="outer_layer", construction=())
    result = evaluate_complete_outfit(req((top(), bottom(), outer), formula_id="layered-outfit"))
    conditions = result.dimensions["layering"].conditions + result.dimensions["layering"].limitations
    assert any("Visual layering" in c for c in conditions)
    assert any("Insufficient ease" in c for c in conditions)
    assert not any("physical feasibility verified" in c.lower() for c in conditions)


def test_i_unknown_pattern_does_not_become_solid():
    result = evaluation()
    assert all(item["pattern"] is None for item in result.resolved_outfit_items if item["category"] in {"tops", "bottoms"})
    assert any("Unknown pattern does not become solid" in c for c in result.dimensions["material_texture_pattern"].conditions)


def test_j_fit_silhouette_and_proportion_remain_independent():
    item = top(fit="slim", silhouette="wide", properties={"proportion": "intentional", "length": "cropped"})
    result = evaluate_complete_outfit(req((item, bottom()), formula_id="everyday-separates"))
    statement = result.dimensions["fit_silhouette_proportion"].findings[0].statement
    for word in ("Fit", "silhouette", "visual proportion", "physical fit"):
        assert word.casefold() in statement.casefold()
    assert item.fit == "slim" and item.silhouette == "wide"


def test_k_k9_color_evaluation_reused_without_duplicated_rules(monkeypatch):
    calls = []
    original = k9.evaluate_color

    def spy(request, context=None, gate=None, index=None):
        calls.append(request)
        return original(request, context, gate, index)

    monkeypatch.setattr(k9, "evaluate_color", spy)
    result = evaluation()
    assert len(calls) == 1
    k9_refs = result.dimensions["outfit_color_coordination"].claim_refs
    assert any(ref.get("doc_id", "").startswith("rule-color") for ref in k9_refs if ref.get("doc_id"))
    assert result.dimensions["outfit_color_coordination"].findings[0].subject == "outfit_color_coordination"


def test_l_k10_garment_evaluation_reused_without_unsupported_physical_fit_claims(monkeypatch):
    calls = []
    original = k10.evaluate_garment

    def spy(request, context=None, gate=None, index=None):
        calls.append(request)
        return original(request, context, gate, index)

    monkeypatch.setattr(k10, "evaluate_garment", spy)
    result = evaluation()
    assert len(calls) == 2
    assert calls[0].items[0].item_id == "top1"
    assert calls[1].items[0].item_id == "bottom1"
    serialized = json.dumps(result.to_dict()).lower()
    assert "physical fit verified" not in serialized
    assert "comfort guaranteed" not in serialized
    assert "physical fit" in serialized
    assert "no measurement/physical-fit inference" in serialized


def test_m_confirmed_preferences_versus_temporary_task_requirements(monkeypatch):
    seen = []
    original = k10.evaluate_garment

    def spy(request, context=None, gate=None, index=None):
        seen.append((request, context))
        return original(request, context, gate, index)

    monkeypatch.setattr(k10, "evaluate_garment", spy)
    context = replace(k10.GarmentUserContext(), preferred_fits=("relaxed",), preferred_colors=("blue",))
    request = req((top(), bottom()), user_context=context, temporary_context={"preferred_fit": "slim"})
    evaluate_complete_outfit(request)
    assert seen[0][0].temporary_preferred_fit == "slim"
    assert seen[0][1].preferred_fits == ("relaxed",)
    assert request.user_context.preferred_fits == ("relaxed",)
    assert request.temporary_context["preferred_fit"] == "slim"


def test_n_category_specific_fit_preference_versus_general_fit_preference():
    context = replace(k10.GarmentUserContext(), preferred_fits=("relaxed",), preferred_fits_by_category={"tops": "slim"})
    result = evaluate_complete_outfit(req((top(), bottom()), user_context=context))
    assert context.preferred_fits == ("relaxed",)
    assert context.preferred_fits_by_category["tops"] == "slim"
    consumption = {row["field"]: row for row in result.information_consumption}
    assert consumption["preferred_fits"]["available"]
    assert consumption["preferred_fits_by_category"]["available"]


def test_o_no_purchase_transformation_using_actual_owned_candidates():
    replacement = top(item_id="top1", name="Owned replacement", color="blue", owned=True, available=True)
    spec = OutfitAlternativeSpec(kind="replacement", alternative_id="owned", item=replacement, replaces_item_id="top1", preserve=("occasion",))
    result = evaluate_alternative(req((top(), bottom()), no_purchase=True, pinned_item_ids=(), formula_id="everyday-separates"), spec)
    assert result.status in {"supported", "supported_with_conditions"}
    evaluation_result = result.evaluation
    assert evaluation_result is not None
    assert all(item["owned"] for item in evaluation_result["resolved_outfit_items"] if item["item_id"] in {"top1", "bottom1"})
    assert result.conflicts == ()


def test_o_no_purchase_rejects_unowned_replacement():
    replacement = top(item_id="new", name="Unowned", owned=False)
    spec = OutfitAlternativeSpec(kind="replacement", alternative_id="unowned", item=replacement, replaces_item_id="top1")
    result = evaluate_alternative(req((top(), bottom()), no_purchase=True, formula_id="everyday-separates"), spec)
    assert result.status in {"blocked", "conflict"}
    assert result.conflicts


def test_p_zero_budget_and_unknown_availability():
    result = evaluation(max_budget=0, no_purchase=True, min_budget=None, budget_currency=None)
    assert result.dimensions["occasion_lifestyle_practical"].status == "supported_with_conditions"
    assert not any("Budget unknown" in c for c in result.dimensions["occasion_lifestyle_practical"].conditions)
    assert all(item["available"] is not False for item in result.resolved_outfit_items)
    assert result.learning_boundary["no_permanent_preference_inference"]
    unknown = evaluation(max_budget=None, no_purchase=False)
    assert any("Budget unknown" in c for c in unknown.dimensions["occasion_lifestyle_practical"].conditions)


def test_q_selected_garment_preserved_during_refinement():
    spec = OutfitAlternativeSpec(kind="replacement", alternative_id="x", item=top(item_id="top2"), replaces_item_id="top1")
    result = evaluate_alternative(req((top(), bottom()), pinned_item_ids=("top1",), selected_item_ids=("top1",), preserve=("preserve_selected_garments",), formula_id="everyday-separates"), spec)
    assert result.status == "conflict"
    assert any("top1" in c for c in result.conflicts)


def test_r_candidate_rejected_when_preserved_garment_changes():
    spec = OutfitAlternativeSpec(kind="replacement", alternative_id="x", item=bottom(item_id="bottom2"), replaces_item_id="bottom1", preserve=("preserve_selected_garments",))
    result = evaluate_alternative(req((top(), bottom()), pinned_item_ids=("bottom1",), selected_item_ids=("bottom1",), preserve=("preserve",), formula_id="everyday-separates"), spec)
    assert result.status in {"conflict", "blocked"}
    assert any("bottom1" in c for c in result.conflicts)


def test_s_alternative_re_evaluated_across_relevant_outfit_dimensions():
    replacement = top(item_id="top1", color="red", material="silk", silhouette="relaxed", properties={"pattern": "check"})
    spec = OutfitAlternativeSpec(kind="replacement", alternative_id="x", item=replacement, replaces_item_id="top1")
    result = evaluate_alternative(separates(), spec)
    assert result.evaluation is not None
    revised = result.evaluation
    for key in ("outfit_color_coordination", "material_texture_pattern", "fit_silhouette_proportion", "occasion_lifestyle_practical", "evidence_confidence_limitations"):
        assert key in revised["dimensions"]
    assert revised["resolved_outfit_items"][0]["color"] == "red" or any(item["color"] == "red" for item in revised["resolved_outfit_items"])


def test_t_no_valid_alternative_returns_no_alternative():
    result = evaluate_complete_outfit(req((top(), bottom()), alternatives=(OutfitAlternativeSpec(kind="no_alternative", alternative_id="x"),), formula_id="everyday-separates"))
    assert result.overall_status == "no_alternative" or result.alternatives[0].status == "no_alternative"
    assert evaluate_alternative(separates(), OutfitAlternativeSpec(kind="no_alternative", alternative_id="x")).status == "no_alternative"
    assert no_alternative().status == "no_alternative"


def test_u_unknown_dress_code_does_not_produce_verified_occasion_suitability():
    result = evaluation(occasion="office")
    assert any("dress code" in c.casefold() or "dress requirement" in c.casefold() for c in result.dimensions["occasion_lifestyle_practical"].conditions)
    assert not any("dress code verified" in c.casefold() for c in result.dimensions["occasion_lifestyle_practical"].conditions)
    assert result.dimensions["occasion_lifestyle_practical"].status != "supported"


def test_v_complete_appearance_withheld_without_adequate_evidence():
    result = evaluation()
    assert result.dimensions["complete_appearance"].status == "knowledge_unavailable"
    assert not any("attractiveness verified" in f.statement.lower() for f in result.dimensions["complete_appearance"].findings)


def test_w_explicit_restriction_versus_uninterpreted_free_text():
    restriction = "Avoid anything that makes my arms feel cold, but only if my boss notices."
    result = evaluation(practical_restrictions=restriction, hard_requirements=(), temporary_requirements=("verified no red",))
    assert restriction not in result.conflicts
    assert restriction not in result.blocked
    consumption = {row["field"]: row for row in result.information_consumption}["practical_restrictions"]
    assert consumption["consumption"] == "provided_uninterpreted"


def test_x_combination_dislike_does_not_become_individual_garment_dislike():
    event = FeedbackEvent(event_type="disliked_combination", combination_item_ids=("top1", "bottom1"), attribution="combination")
    result = evaluation(feedback_events=(event,))
    feedback = result.dimensions["feedback_history_learning"]
    combined = "\n".join(f.statement for f in feedback.findings).lower()
    assert "combination-specific" in combined
    assert "does not imply each garment was disliked" in combined
    assert "top1 individually disliked" not in combined
    assert "bottom1 individually disliked" not in combined


def test_y_save_versus_actual_wear_distinction():
    result = evaluation(feedback_events=(FeedbackEvent(event_type="saved", item_ids=("top1",)), FeedbackEvent(event_type="worn", item_ids=("top1",))))
    statements = "\n".join(f.statement for f in result.dimensions["feedback_history_learning"].findings).lower()
    assert "saved outfit evidence does not imply actual wear" in statements
    assert "actual wear evidence does not prove satisfaction" in statements
    boundary = result.learning_boundary
    assert boundary["saved_does_not_equal_worn"]
    assert boundary["worn_does_not_equal_liked"]
    saved_only = evaluation(feedback_events=(FeedbackEvent(event_type="saved", item_ids=("top1",)),)).dimensions["feedback_history_learning"]
    assert "does not imply actual wear" in "\n".join(f.statement for f in saved_only.findings)


def test_z_temporary_answer_and_correction_re_evaluation():
    accessory = CompleteOutfitItem(item_id="a", name="Accessory", category="accessories", color="black", owned=True)
    interaction = OutfitInteraction.create(req((top(), bottom(), accessory), formula_id="everyday-separates"))
    question = next(q for q in interaction.evaluation.clarification_questions if q.question_id == "accessory_functional_decorative")
    answered = interaction.answer(question.question_id, "functional")
    assert answered.answers == ((question.question_id, "functional"),)
    assert answered.request.current_items[-1].properties["purpose"] == "functional"
    assert interaction.request.current_items[-1].properties == {}
    corrected = answered.correct_item("top1", color="blue", pattern="check", silhouette="relaxed", fit="slim")
    corrected_item = next(item for item in corrected.request.current_items if item.item_id == "top1")
    assert corrected_item.color == "blue" and corrected_item.pattern == "check" and corrected_item.silhouette == "relaxed" and corrected_item.fit == "slim"
    assert corrected.evaluation.dimensions["material_texture_pattern"].findings[0].subject == "material_texture_pattern"
    assert corrected.evaluation.learning_boundary["persisted"] is False


def test_answer_clarification_helpers_and_invalid_answers():
    interaction = OutfitInteraction.create(separates())
    question = interaction.evaluation.clarification_questions[0]
    answered = answer_clarification(interaction, question.question_id, "top1" if question.kind == "text" else question.options[0])
    assert answered.answers
    with pytest.raises(ValueError):
        interaction.answer("not-a-question", "x")
    with pytest.raises(ValueError):
        interaction.answer(question.question_id, "")
    if question.kind == "choice" and question.options:
        with pytest.raises(ValueError):
            interaction.answer(question.question_id, "not-an-option")
    corrected = correct_item(separates(), "top1", color="blue")
    assert next(item for item in corrected.request.current_items if item.item_id == "top1").color == "blue"
    with pytest.raises(ValueError):
        corrected.correct_item("top1", unsupported_field=True)


def test_maximum_three_questions_and_only_relevant_questions():
    accessory = CompleteOutfitItem(item_id="a", name="Accessory", category="accessories", owned=True)
    result = evaluate_complete_outfit(req((top(), accessory), formula_id="everyday-separates"))
    assert len(result.clarification_questions) <= 3
    ids = [q.question_id for q in result.clarification_questions]
    assert len(ids) == len(set(ids))
    known = evaluation(occasion="office", dress_requirements=("formal",), pinned_item_ids=("top1",), desired_direction="more_formal", max_budget=0, no_purchase=True)
    known_ids = [q.question_id for q in known.clarification_questions]
    assert "purchase_allowed" not in known_ids
    assert "occasion_dress_requirement" not in known_ids
    assert "which_garment_unchanged" not in known_ids


def test_essential_claims_fail_closed_optional_unavailable_claims_are_omitted():
    from app.data.ffo.outfit_access import SUBJECT_RULES
    from app.application.outfit_intelligence import _claim_refs, _claim_refs_strict

    subject = K11_SUBJECTS[0]
    doc_id = SUBJECT_RULES[subject]
    claims = [claim["claim_id"] for claim in INDEX["by_id"][doc_id].get("claims") or ()]
    assert len(claims) >= 2
    request = req()
    required = (claims[0],)
    optional = (claims[1],)
    unavailable = replace(request, knowledge_eligibility=replace(request.knowledge_eligibility, unavailable_claim_ids=frozenset({(doc_id, claims[1])})))
    partial = _claim_refs(subject, required + optional, unavailable)
    partial_ids = {ref.get("claim_id") for ref in partial}
    assert claims[0] in partial_ids
    assert claims[1] not in partial_ids
    assert _claim_refs_strict(subject, required, unavailable, optional)
    unavailable_required = replace(request, knowledge_eligibility=replace(request.knowledge_eligibility, unavailable_claim_ids=frozenset({(doc_id, claims[0])})))
    assert _claim_refs_strict(subject, required, unavailable_required, optional) == ()
    assert _claim_refs(subject, required + optional, unavailable_required)  # optional/remaining claims can remain, but required absence is detectable.


def test_disliked_patterns_remain_soft_without_explicit_exclusion_or_hard_restriction():
    item = top(pattern="check")
    disliked = evaluate_complete_outfit(req((item, bottom()), formula_id="everyday-separates", temporary_context={"dislikedPatterns": ["check"]}))
    assert disliked.conflicts == ()
    assert disliked.blocked == ()
    assert disliked.overall_status != "blocked"


def test_missing_stale_withdrawn_ineligible_and_unknown_claims_fail_closed():
    from app.data.ffo.outfit_access import SUBJECT_RULES

    subject = K11_SUBJECTS[0]
    k11_doc_id = SUBJECT_RULES[subject]
    doc = INDEX["by_id"][k11_doc_id]
    all_claims = frozenset((k11_doc_id, claim["claim_id"]) for claim in doc.get("claims") or ())
    base = req((top(), bottom()), formula_id="everyday-separates")

    def with_eligibility(**kwargs):
        return replace(base, knowledge_eligibility=replace(base.knowledge_eligibility, **kwargs))

    assert evaluate_complete_outfit(with_eligibility(unavailable_doc_ids=frozenset({k11_doc_id}))).dimensions[subject].status == "knowledge_unavailable"
    assert evaluate_complete_outfit(with_eligibility(unavailable_claim_ids=all_claims)).dimensions[subject].status == "knowledge_unavailable"
    assert evaluate_complete_outfit(with_eligibility(stale_doc_ids=frozenset({k11_doc_id}))).dimensions[subject].status == "knowledge_unavailable"
    assert evaluate_complete_outfit(with_eligibility(withdrawn_doc_ids=frozenset({k11_doc_id}))).dimensions[subject].status == "knowledge_unavailable"
    assert evaluate_complete_outfit(with_eligibility(synthetic_internal=False, customer_eligible=False)).dimensions[subject].status == "knowledge_unavailable"
    assert evaluate_complete_outfit(with_eligibility(unavailable_doc_ids=frozenset({"not-a-real-doc"}))).dimensions[subject].status != "knowledge_unavailable"
    with pytest.raises((ValueError, TypeError)):
        evaluate_complete_outfit(replace(base, current_items=None))


def test_invalid_inputs_unknown_information_and_not_applicable():
    with pytest.raises(ValueError):
        correct_item(separates(), "missing", color="blue")
    with pytest.raises(ValueError):
        OutfitInteraction.create(separates()).answer("not_a_question", "x")
    result = evaluation()
    assert result.dimensions["material_texture_pattern"].conditions or result.dimensions["material_texture_pattern"].status
    item = top(information_state="unknown")
    assert item.information_state in {"confirmed", "observed", "estimated", "accepted_estimate", "unknown"}
    assert evaluate_complete_outfit(req((item,), formula_id="everyday-separates")).dimensions["evidence_confidence_limitations"].status == "supported_with_conditions"


def test_learning_controls_and_no_persistence():
    result = evaluation(feedback_events=(FeedbackEvent(event_type="liked", item_ids=("top1",)),), learning_controls=LearningControls(enabled=False))
    assert result.dimensions["feedback_history_learning"].status == "blocked"
    assert result.learning_boundary["writes"] == 0
    assert result.learning_boundary["durable_updates"] == 0
    assert result.learning_boundary["automatic_learning"] is False
    assert result.learning_boundary["temporary_only"] is True
    original = separates()
    evaluate_alternative(original, OutfitAlternativeSpec(kind="replacement", alternative_id="x", item=top(item_id="top1"), replaces_item_id="top1"))
    assert original == separates()


def test_from_owner_reuses_existing_user_model_contracts():
    profile = {"preferences": {"preferred_fits": ["slim"], "explicit_style_preferences": {"preferredColors": ["black"]}}, "style_profile": {"style_type": "minimalist"}}
    request = CompleteOutfitRequest.from_owner(profile, (), evaluation_index=INDEX, knowledge_eligibility=KnowledgeEligibility.internal())
    assert isinstance(request.user_context, k10.GarmentUserContext)
    assert isinstance(request.color_context, k9.ColorUserContext)
    assert request.user_context.preferred_fits == ("slim",)
    assert request.user_context.style_identity == "minimalist"


def test_supported_user_model_fields_reported_not_falsely_consumed():
    result = evaluation()
    rows = {row["field"]: row for row in result.information_consumption}
    for field in ("preferred_colors", "disliked_colors", "preferred_fits", "preferred_fits_by_category", "practical_restrictions", "learning_controls", "source"):
        assert field in rows
    assert rows["practical_restrictions"]["consumption"] == "provided_uninterpreted"
    assert result.information_consumption
    empty_rows = {row["field"]: row for row in evaluate_complete_outfit(req()).information_consumption}
    assert empty_rows["feedback"]["consumption"] == "not_applicable"


def test_paired_user_model_preferences_affect_actual_findings():
    base_items = (
        top(item_id="top1", color="navy", fit="regular", material="cotton", owned=True),
        bottom(item_id="bot1", color="beige", fit="slim", material="cotton", owned=True),
    )
    navy_pref = evaluate_complete_outfit(req(base_items, color_context=k9.ColorUserContext(preferred_colors=("navy",))))
    olive_pref = evaluate_complete_outfit(req(base_items, color_context=k9.ColorUserContext(preferred_colors=("olive",))))
    assert [f.statement for f in navy_pref.visual_coordination_findings] != [f.statement for f in olive_pref.visual_coordination_findings]
    assert any("navy" in f.statement.casefold() for f in navy_pref.personalization_findings)

    reg_fit = evaluate_complete_outfit(req(base_items, user_context=k10.GarmentUserContext(preferred_fits_by_category={"tops": ("regular",)})))
    over_fit = evaluate_complete_outfit(req(base_items, user_context=k10.GarmentUserContext(preferred_fits_by_category={"tops": ("oversized",)})))
    assert [f.statement for f in reg_fit.personalization_findings] != [f.statement for f in over_fit.personalization_findings]
    assert any("regular" in f.statement.casefold() for f in reg_fit.personalization_findings)
