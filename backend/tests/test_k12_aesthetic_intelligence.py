"""Focused executable tests for K12.2 aesthetic decision and interaction intelligence."""
from __future__ import annotations

import pytest

from app.application import aesthetic_intelligence as k12
from app.application import color_intelligence as k9
from app.application import outfit_intelligence as k11
from app.data.ffo import aesthetic_access


@pytest.fixture(scope="module")
def idx() -> dict:
    return k9.default_index()


def _internal() -> k12.AestheticKnowledgeEligibility:
    return k12.AestheticKnowledgeEligibility.internal()


# ---------------------------------------------------------------------------
# 1. Knowledge and recognition
# ---------------------------------------------------------------------------

def test_all_16_subjects_and_18_profiles_consumable(idx: dict) -> None:
    items = (
        k12.AestheticItem(item_id="t1", category="tops", subcategory="shirt", role="top", color="white", material="cotton", construction="collared", fit="relaxed", silhouette="straight"),
        k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="navy", material="wool", fit="relaxed", silhouette="wide"),
    )
    res = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation",
        items=items,
        target_aesthetics=k12.ALL_18_AESTHETICS,
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert res.contract_version == "k12.2.v1"
    assert tuple(res.subject_findings.keys()) == k12.K12_SUBJECTS
    for subj, dim in res.subject_findings.items():
        assert dim.status != "knowledge_unavailable", subj
        assert dim.findings, subj
    interp_ids = {i["aesthetic_id"] for i in res.multiple_plausible_interpretations}
    assert set(k12.ALL_18_AESTHETICS) <= interp_ids


def test_minimalist_relaxed_and_classic_without_formal_occasion(idx: dict) -> None:
    items = (
        k12.AestheticItem(item_id="t1", category="tops", subcategory="shirt", role="top", color="white", material="poplin", construction="collared", fit="relaxed", silhouette="wide", pattern="solid"),
        k12.AestheticItem(item_id="b1", category="bottoms", subcategory="pleated-trousers", role="bottom", color="charcoal", material="wool", fit="relaxed", silhouette="wide", pattern="solid"),
    )
    res = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation",
        items=items,
        target_aesthetics=("minimalist", "classic"),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert res.overall_status == "supported_with_conditions"
    minimalist = next(i for i in res.multiple_plausible_interpretations if i["aesthetic_id"] == "minimalist")
    assert any("relaxed" in s or "wide" in s for s in minimalist["supporting_characteristics"])
    assert not minimalist["tensions"]
    classic = next(i for i in res.multiple_plausible_interpretations if i["aesthetic_id"] == "classic")
    assert classic["supporting_characteristics"]


def test_neutral_colors_and_sneakers_alone_insufficient_and_tag_conflict(idx: dict) -> None:
    neutral_only = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="garment_evaluation",
        items=(k12.AestheticItem(item_id="g1", category="tops", color="beige"),),
        target_aesthetics=("quiet-luxury",),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    ql = next(i for i in neutral_only.multiple_plausible_interpretations if i["aesthetic_id"] == "quiet-luxury")
    assert "insufficient" in (ql["limitation"] or "").lower()

    sneakers_only = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="garment_evaluation",
        items=(k12.AestheticItem(item_id="f1", category="footwear", subcategory="sneakers", footwear_subtype="sneakers", role="footwear", color="white"),),
        target_aesthetics=("streetwear",),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    sw = next(i for i in sneakers_only.multiple_plausible_interpretations if i["aesthetic_id"] == "streetwear")
    assert "do not automatically establish streetwear" in (sw["limitation"] or "").lower()

    tag_conflict = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="garment_evaluation",
        items=(k12.AestheticItem(
            item_id="h1", category="tops", subcategory="t-shirt", role="top",
            color="neon", construction="distressed", pattern="graphic",
            catalog_style_tags=("quiet-luxury",), evidence_source="catalog_style_tag",
        ),),
        target_aesthetics=("quiet-luxury",),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert any(t.get("catalog_tag") == "quiet-luxury" for t in tag_conflict.potential_aesthetic_tensions)


def test_unknown_pattern_silhouette_and_generic_accessory_unresolved(idx: dict) -> None:
    res = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation",
        items=(
            k12.AestheticItem(item_id="t1", category="tops", subcategory="shirt", role="top", color="white"),
            k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="black"),
            k12.AestheticItem(item_id="a1", category="accessories", role="accessory"),
        ),
        target_aesthetics=("minimalist",),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    min_interp = next(i for i in res.multiple_plausible_interpretations if i["aesthetic_id"] == "minimalist")
    assert "pattern" in min_interp["missing_domains"]
    assert "fit_and_silhouette" in min_interp["missing_domains"]
    assert "accessory_subtype_unresolved:a1" in res.missing_optional_information
    assert res.subject_findings["footwear_and_accessory_aesthetics"].status == "needs_information"


# ---------------------------------------------------------------------------
# 2. Semantic distinctions
# ---------------------------------------------------------------------------

def test_semantic_distinctions_and_relaxed_ambiguity(idx: dict) -> None:
    res = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="general_understanding",
        style_concepts=("grunge", "punk", "quiet-luxury", "old-money-inspired", "indian-fashion", "relaxed"),
        desired_expression="polished",
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    by_q = {c["query"]: c for c in res.resolved_aesthetic_concepts}
    assert by_q["grunge"]["canonical_id"] == "grunge"
    assert by_q["punk"]["canonical_id"] == "punk"
    assert by_q["old-money-inspired"]["concept_kind"] == "substyle"
    assert "quiet-luxury" in by_q["old-money-inspired"]["distinct_from"]
    assert by_q["indian-fashion"]["concept_kind"] == "cultural_tradition"
    assert by_q["relaxed"]["resolution"] == "ambiguous"
    assert res.resolved_desired_expressions[0]["expression_id"] == "polished"
    assert any("formal" in lim.lower() for lim in res.resolved_desired_expressions[0]["practical_limitations"])
    assert any(q.question_id == "relaxed_meaning" for q in res.clarification_questions)


# ---------------------------------------------------------------------------
# 3. Personalization & K11 disliked-aesthetic defect fix
# ---------------------------------------------------------------------------

def test_multiple_preferences_cleared_soft_dislike_hard_exclusion_and_temporary(idx: dict) -> None:
    items = (
        k12.AestheticItem(item_id="t1", category="tops", subcategory="t-shirt", role="top", color="black", fit="relaxed"),
        k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="charcoal", fit="relaxed"),
    )
    # Multiple preferences + explicitly cleared dislikes
    res_multi = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="personal_style_alignment",
        items=items,
        user_context=k12.AestheticUserContext(
            preferred_aesthetics=("minimalist", "classic"),
            disliked_aesthetics=(),
        ),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert any("minimalist, classic" in f.statement for f in res_multi.personal_alignment_findings)
    assert any("explicitly cleared" in f.statement.lower() for f in res_multi.personal_alignment_findings)

    # Soft dislike vs temporary request -> disclosed as soft preference tension, temporary exploration remains possible
    res_soft = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="personal_style_alignment",
        items=items,
        user_context=k12.AestheticUserContext(disliked_aesthetics=("punk",), temporary_direction="punk"),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert res_soft.overall_status == "supported_with_conditions"
    assert not res_soft.blocked_reasons
    assert any("punk" in f.statement.lower() and "soft dislike" in f.statement.lower() for f in res_soft.personal_alignment_findings)
    assert any(t.get("soft_preference") is True and t.get("aesthetic_id") == "punk" for t in res_soft.potential_aesthetic_tensions)

    # Genuine incompatible requirements -> conflict
    res_conflict = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="transformation",
        items=items,
        preserve=("streetwear",),
        transformation_direction="more-classic-inspired",
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert res_conflict.overall_status == "conflict"
    assert res_conflict.explicit_conflicts

    # Explicit hard exclusion -> blocked
    res_hard = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="personal_style_alignment",
        items=(
            k12.AestheticItem(item_id="t1", category="tops", subcategory="t-shirt", role="top", color="black", fit="tight-fitting"),
            k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="black", fit="regular"),
        ),
        user_context=k12.AestheticUserContext(explicit_exclusions=("tight-fitting",)),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert res_hard.overall_status == "blocked"
    assert any("tight-fitting" in b for b in res_hard.blocked_reasons)


def test_k11_disliked_aesthetic_propagation_and_k12_connection(idx: dict) -> None:
    items = (
        k11.CompleteOutfitItem(item_id="t1", name="Tee", category="tops", subcategory="t-shirt", role="top", color="black", fit="relaxed"),
        k11.CompleteOutfitItem(item_id="b1", name="Trousers", category="bottoms", subcategory="trousers", role="bottom", color="charcoal", fit="relaxed"),
    )
    owner_profile = {
        "preferences": {
            "explicit_style_preferences": {
                "preferredAesthetics": ["minimalist"],
                "dislikedAesthetics": ["punk"],
            }
        }
    }
    owner_req = k11.CompleteOutfitRequest.from_owner(
        owner_profile,
        current_items=items,
        desired_direction="punk",
        knowledge_eligibility=k11.KnowledgeEligibility.internal(),
        evaluation_index=idx,
    )
    owner_eval = k11.evaluate_complete_outfit(owner_req)
    assert owner_eval.dimensions["style_identity_aesthetic"].status == "conflict"
    assert any("punk" in c.lower() for c in owner_eval.conflicts)
    assert not owner_eval.blocked  # soft dislike remains soft

    # Guest request must not receive owner's dislikes
    guest_req = k11.CompleteOutfitRequest(
        current_items=items,
        desired_direction="punk",
        knowledge_eligibility=k11.KnowledgeEligibility.internal(),
        evaluation_index=idx,
    )
    guest_eval = k11.evaluate_complete_outfit(guest_req)
    assert guest_eval.dimensions["style_identity_aesthetic"].status != "conflict"

    # Explicitly cleared dislikes do not fall back
    cleared_profile = {
        "preferences": {
            "explicit_style_preferences": {
                "preferredAesthetics": ["minimalist"],
                "dislikedAesthetics": [],
            }
        }
    }
    cleared_req = k11.CompleteOutfitRequest.from_owner(
        cleared_profile,
        current_items=items,
        desired_direction="punk",
        knowledge_eligibility=k11.KnowledgeEligibility.internal(),
        evaluation_index=idx,
    )
    assert cleared_req.disliked_aesthetics == ()
    cleared_eval = k11.evaluate_complete_outfit(cleared_req)
    assert cleared_eval.dimensions["style_identity_aesthetic"].status != "conflict"

    # K11 -> K12 explicit internal connection
    k12_connected_req = k11.CompleteOutfitRequest.from_owner(
        owner_profile,
        current_items=items,
        desired_direction="polished",
        include_k12_aesthetic=True,
        knowledge_eligibility=k11.KnowledgeEligibility.internal(),
        k12_eligibility=k11.KnowledgeEligibility.internal(),
        evaluation_index=idx,
    )
    k12_connected_eval = k11.evaluate_complete_outfit(k12_connected_req)
    style_dim = k12_connected_eval.dimensions["style_identity_aesthetic"]
    assert style_dim.limitations != ("No K12; name alone doesn’t prove consistency.",)
    assert any(f.claim_refs for f in style_dim.findings)


# ---------------------------------------------------------------------------
# 4. Outfit, blending, and complete appearance (K7 independent)
# ---------------------------------------------------------------------------

def test_partial_outfit_blending_and_k7_independence(idx: dict) -> None:
    partial = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation",
        items=(k12.AestheticItem(item_id="t1", category="tops", subcategory="shirt", role="top", color="white"),),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert partial.overall_status == "needs_information"
    assert "bottom_garment_missing_for_complete_outfit" in partial.missing_essential_information

    blending = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="aesthetic_blending",
        items=(
            k12.AestheticItem(item_id="t1", category="tops", subcategory="kurta", role="top", color="ivory", material="linen"),
            k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="charcoal", fit="relaxed", silhouette="wide"),
        ),
        target_aesthetics=("traditional-inspired", "contemporary-fusion"),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert blending.overall_status == "supported_with_conditions"
    assert blending.blending_and_coherence_findings
    assert "complete_appearance_grooming_and_hairstyle_unavailable" in blending.missing_optional_information
    assert blending.subject_findings["complete_appearance_aesthetics"].status == "needs_information"


# ---------------------------------------------------------------------------
# 5. Transformation, alternatives, and practical constraints
# ---------------------------------------------------------------------------

def test_transformation_alternatives_pinned_budget_and_no_alternative(idx: dict) -> None:
    shirt = k12.AestheticItem(item_id="t1", category="tops", subcategory="t-shirt", role="top", color="white", owned=True)
    trousers = k12.AestheticItem(item_id="b1", category="bottoms", subcategory="pleated-trousers", role="bottom", color="navy", fit="relaxed", silhouette="wide", owned=True)
    loafers = k12.AestheticItem(item_id="f_good", category="footwear", subcategory="loafers", footwear_subtype="loafers", role="footwear", color="brown", owned=True)
    ripped_sneakers = k12.AestheticItem(item_id="f_bad", category="footwear", subcategory="athletic-sneakers", footwear_subtype="athletic sneakers", role="footwear", construction="distressed", owned=True)
    unowned_blazer = k12.AestheticItem(item_id="o1", category="outerwear", subcategory="jacket", role="outer_layer", color="navy", owned=False, price=200.0, currency="EUR", requires_purchase=True)

    res = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="transformation",
        items=(shirt, trousers),
        desired_expression="polished",
        transformation_direction="more-polished",
        pinned_item_ids=("b1",),
        no_purchase=True,
        max_budget=0.0,
        budget_currency="USD",
        alternatives=(
            k12.AestheticAlternativeSpec(alternative_id="alt_good", kind="add", item=loafers),
            k12.AestheticAlternativeSpec(alternative_id="alt_bad_dir", kind="add", item=ripped_sneakers),
            k12.AestheticAlternativeSpec(alternative_id="alt_pinned", kind="replacement", replaces_item_id="b1", item=loafers),
            k12.AestheticAlternativeSpec(alternative_id="alt_unowned", kind="add", item=unowned_blazer, requires_purchase=True),
        ),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    by_id = {a.alternative_id: a for a in res.actual_alternative_evaluations}
    assert by_id["alt_good"].status == "supported_with_conditions"
    assert by_id["alt_bad_dir"].status == "conflict"
    assert by_id["alt_pinned"].status == "conflict"
    assert by_id["alt_unowned"].status == "blocked"
    assert any("Physical fit unknown" in lim for lim in res.physical_and_practical_limitations)

    # No eligible alternative -> overall status no_alternative
    no_alt_res = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="transformation",
        items=(shirt, trousers),
        transformation_direction="more-polished",
        no_purchase=True,
        alternatives=(k12.AestheticAlternativeSpec(alternative_id="alt_unowned", kind="add", item=unowned_blazer, requires_purchase=True),),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert no_alt_res.overall_status == "no_alternative"


# ---------------------------------------------------------------------------
# 6. Interaction and eligibility fail-closed
# ---------------------------------------------------------------------------

def test_interaction_and_eligibility_fail_closed(idx: dict) -> None:
    req = k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation",
        items=(
            k12.AestheticItem(item_id="t1", category="tops", subcategory="shirt", role="top", color="white", fit="relaxed"),
            k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="navy", fit="relaxed"),
        ),
        style_concepts=("relaxed",),
        desired_expression="polished",
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    )
    interaction = k12.AestheticInteraction.create(req)
    assert len(interaction.evaluation.clarification_questions) <= 3
    assert interaction.evaluation.supporting_characteristics  # useful findings before clarification

    updated = interaction.answer("relaxed_meaning", "fit")
    assert updated.answers == (("relaxed_meaning", "fit"),)
    assert updated.evaluation.user_model_consumption

    with pytest.raises(ValueError):
        interaction.answer("relaxed_meaning", "invalid_choice")

    corrected = updated.correct_item("t1", pattern="solid")
    assert any(i["pattern"] == "solid" for i in corrected.evaluation.evaluated_item_identities)

    # Default eligibility (customer_eligible=False, synthetic_internal=False) must fail closed
    inelig = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation",
        items=req.items,
        evaluation_index=idx,
    ))
    assert inelig.overall_status == "knowledge_unavailable"
    assert inelig.eligibility_state["customer_eligible"] is False

    # Stale/withdrawn essential doc fails closed
    withdrawn = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation",
        items=req.items,
        knowledge_eligibility=k12.AestheticKnowledgeEligibility(
            synthetic_internal=True,
            withdrawn_doc_ids=frozenset({"rule-k12-visual-aesthetic-characteristics"}),
        ),
        evaluation_index=idx,
    ))
    assert withdrawn.overall_status == "knowledge_unavailable"


# 8. K12.3 Quality Checks: Soft Dislike Alternatives, 7 Domains, K9/K10/K11 Reuse, User Model Impact
def test_soft_dislike_does_not_reject_suitable_alternative_while_hard_exclusion_blocks(idx: dict) -> None:
    items = (
        k12.AestheticItem(item_id="t1", category="tops", subcategory="t-shirt", role="top", color="black", fit="relaxed"),
        k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="charcoal", fit="relaxed"),
    )
    alt_item = k12.AestheticItem(
        item_id="j1", category="outerwear", subcategory="blazer", role="outer_layer",
        color="navy", construction="tailored", fit="relaxed", owned=True,
    )
    res_soft_alt = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="alternative_comparison",
        items=items,
        user_context=k12.AestheticUserContext(disliked_aesthetics=("classic",), temporary_direction="classic"),
        alternatives=(k12.AestheticAlternativeSpec(alternative_id="a1", kind="add", item=alt_item),),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert res_soft_alt.overall_status == "supported_with_conditions"
    assert res_soft_alt.actual_alternative_evaluations[0].status == "supported_with_conditions"

    res_hard_alt = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="alternative_comparison",
        items=items,
        user_context=k12.AestheticUserContext(explicit_exclusions=("tailored",)),
        alternatives=(k12.AestheticAlternativeSpec(alternative_id="a1", kind="add", item=alt_item),),
        knowledge_eligibility=_internal(),
        evaluation_index=idx,
    ))
    assert res_hard_alt.overall_status == "no_alternative"
    assert res_hard_alt.actual_alternative_evaluations[0].status == "blocked"


def test_seven_characteristic_domains_and_k9_k10_k11_reuse(idx: dict) -> None:
    base_items = (
        k12.AestheticItem(item_id="t1", category="tops", subcategory="shirt", role="top", color="white", material="cotton", pattern="solid", construction="tailored", fit="regular", silhouette="straight"),
        k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="navy", material="wool", pattern="solid", construction="tailored", fit="regular", silhouette="straight"),
    )
    with_comp_and_fa = base_items + (
        k12.AestheticItem(item_id="o1", category="outerwear", subcategory="blazer", role="outer_layer", color="navy", construction="tailored"),
        k12.AestheticItem(item_id="f1", category="footwear", subcategory="loafers", role="footwear", footwear_subtype="loafers", color="brown"),
        k12.AestheticItem(item_id="a1", category="accessories", subcategory="belt", role="accessory", accessory_subtype="leather-belt", color="brown"),
    )
    res_base = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation", items=base_items, target_aesthetics=("classic",),
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    res_full = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="outfit_evaluation", items=with_comp_and_fa, target_aesthetics=("classic",),
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    base_supp = set(res_base.supporting_characteristics[0]["characteristics"])
    full_supp = set(res_full.supporting_characteristics[0]["characteristics"])
    assert any(c.startswith("outfit_composition_anchor:") for c in full_supp - base_supp)
    assert any(c.startswith("footwear_aesthetic:") for c in full_supp - base_supp)
    assert any(c.startswith("accessory_aesthetic:") for c in full_supp - base_supp)
    assert res_base.subject_findings["footwear_and_accessory_aesthetics"].status == "not_applicable"
    assert res_full.subject_findings["footwear_and_accessory_aesthetics"].status == "supported_with_conditions"

    # K9/K10/K11 reuse
    assert any("[K9 color]" in f.statement for f in res_full.subject_findings["visual_aesthetic_characteristics"].findings)
    assert any("[K10 garment]" in f.statement for f in res_full.subject_findings["garment_to_aesthetic"].findings)
    assert any("[K11 outfit]" in f.statement for f in res_full.subject_findings["outfit_to_aesthetic"].findings)


def test_user_model_paired_decision_impact(idx: dict) -> None:
    items = (
        k12.AestheticItem(item_id="t1", category="tops", subcategory="t-shirt", role="top", color="black", fit="relaxed", owned=True),
        k12.AestheticItem(item_id="b1", category="bottoms", subcategory="trousers", role="bottom", color="charcoal", fit="relaxed", owned=True),
    )
    pref_min = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="personal_style_alignment", items=items,
        user_context=k12.AestheticUserContext(preferred_aesthetics=("minimalist",)),
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    pref_cls = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="personal_style_alignment", items=items,
        user_context=k12.AestheticUserContext(preferred_aesthetics=("classic",)),
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    assert pref_min.personal_alignment_findings[0].statement != pref_cls.personal_alignment_findings[0].statement

    cleared = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="personal_style_alignment", items=items,
        user_context=k12.AestheticUserContext(preferred_aesthetics=(), disliked_aesthetics=()),
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    assert any("explicitly cleared" in f.statement.lower() for f in cleared.personal_alignment_findings)

    expr_pol = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="desired_expression", items=items, desired_expression="polished",
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    expr_rel = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="desired_expression", items=items, desired_expression="relaxed",
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    assert expr_pol.desired_expression_findings[0].statement != expr_rel.desired_expression_findings[0].statement

    fit_pref = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="personal_style_alignment", items=items,
        user_context=k12.AestheticUserContext(confirmed_fit_preferences=("relaxed",)),
        knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    assert any("relaxed" in f.statement.lower() and "fit preferences" in f.statement.lower() for f in fit_pref.personal_alignment_findings)

    unowned_alt = k12.AestheticAlternativeSpec(
        alternative_id="buy1", kind="add",
        item=k12.AestheticItem(item_id="c1", category="outerwear", subcategory="blazer", role="outer_layer", owned=False, price=150.0, currency="USD"),
        requires_purchase=True,
    )
    res_buy_ok = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="alternative_comparison", items=items, alternatives=(unowned_alt,),
        no_purchase=False, knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    res_no_buy = k12.evaluate_aesthetic(k12.AestheticEvaluationRequest(
        purpose="alternative_comparison", items=items, alternatives=(unowned_alt,),
        no_purchase=True, knowledge_eligibility=_internal(), evaluation_index=idx,
    ))
    assert res_buy_ok.overall_status == "supported_with_conditions"
    assert res_no_buy.overall_status == "no_alternative"
    assert res_no_buy.actual_alternative_evaluations[0].status == "blocked"
