from dataclasses import replace
from datetime import timedelta

import pytest

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.explanation_intelligence import (
    explain_appearance_and_outfits_internal, explain_outfits_internal, explain_products_internal,
)
from app.domain.ports.repositories import WardrobeItemRecord
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.decision_context import RequestContext
from tests.test_recommendation_intelligence import Catalog, NOW, OWNER, product, session


def _catalog(*records):
    return RetrieveProductCandidates(Catalog(records))


def _id(record):
    return f"product:{record.id}"


def test_score_and_order_follow_the_actual_color_preference():
    navy, white = product(1, "tops", "navy", "cotton", 30), product(2, "tops", "white", "cotton", 30)
    before = explain_products_internal(
        session({"explicit_style_preferences": {"preferredColors": ["navy"]}}),
        _catalog(navy, white),
    )
    after = explain_products_internal(
        session({"explicit_style_preferences": {"preferredColors": ["white"]}}),
        _catalog(navy, white), evaluation_time=NOW + timedelta(hours=1),
    )
    assert before.compare(_id(navy), _id(white)).decision == "first_ranked_ahead"
    assert after.compare(_id(navy), _id(white)).decision == "second_ranked_ahead"
    assert "Matches preferred color 'navy'" in before.why_not(_id(navy)).score.reasons
    assert "Matches preferred color 'navy'" not in after.why_not(_id(navy)).score.reasons
    attribution = before.why_not(_id(navy)).score.personal_attribution
    assert any(item.personal_evidence.field.endswith("preferred_colors") for item in attribution)
    assert after.why_not(_id(white)).binding.evaluation_time == NOW + timedelta(hours=1)
    assert before.why_not(_id(navy)).binding.evaluation_time == NOW
    assert all(not candidate.customer_eligible for candidate in before.candidates)


def test_positive_score_and_holds_survive_independently():
    leather = product(1, "tops", "navy", "leather", 30)
    unknown = replace(product(2, "tops", "navy", "cotton", 30), attributes={"color": "navy"})
    output = explain_products_internal(
        session({"explicit_style_preferences": {
            "preferredColors": ["navy"], "excludedMaterials": ["leather"],
        }}),
        _catalog(leather, unknown),
        request_context=RequestContext(request_budget_cap=40, request_budget_currency="INR"),
    )
    assert output.status == "no_ranked_candidates"
    held = output.why_not(_id(leather))
    assert held.disposition == "held" and held.rank is None
    assert "Matches preferred color 'navy'" in held.score.reasons
    assert any(f.influence == "held_from_ranking" and f.evaluation.status == "supported_incompatible" for f in held.findings)
    assert any(f.evaluation.dimension == "budget_feasibility" and f.evaluation.status == "supported_feasible" for f in held.findings)
    missing = output.why_not(_id(unknown))
    assert any(f.influence == "held_from_ranking" and f.evaluation.status == "unknown" for f in missing.findings)
    assert output.why_not("outside").disposition == "outside_observed_pool"


def test_published_classic_changes_the_actual_outfit_factor_and_order():
    plain = product(1, "tops", "white", "cotton", 40)
    original = product(2, "tops", "white", "cotton", 50)
    tagged = replace(original, attributes={**original.attributes, "style_tags": ["classic"]})
    bottom = product(3, "bottoms", "navy", "cotton", 20)
    before = explain_outfits_internal(session(), _catalog(plain, tagged, bottom), target_aesthetic="classic")
    after = explain_outfits_internal(session(), _catalog(plain, original, bottom), target_aesthetic="classic")
    selected = next(item for item in before.decisions.candidates if item.rank == 1)
    updated = next(item for item in after.decisions.candidates if item.rank == 1)
    assert selected.candidate_id != updated.candidate_id
    assert next(f.contribution for f in selected.score.factors if f.name == "style_concept_match") == 15
    assert next(f.contribution for f in updated.score.factors if f.name == "style_concept_match") == 7.5
    assert "Curated for classic aesthetic" in selected.score.reasons
    assert "Curated for classic aesthetic" not in updated.score.reasons
    assert any(
        ref.document_id == "term-classic" and ref.influence == "operational_style_factor"
        for ref in selected.knowledge_attribution
    )
    assert all(ref.influence != "operational_style_factor" for ref in updated.knowledge_attribution)
    substitution, = before.substitutions
    assert substitution.slot == "top"
    assert substitution.unchanged_slots == ("bottom",)
    assert substitution.additional_purchase_delta == -10
    assert substitution.currency == "INR"
    assert substitution.alternative.diversity_adjusted_score is not None


def test_unknown_substitution_price_cannot_be_explained_as_savings():
    top = product(1, "tops", "white", "cotton", None)
    other = product(2, "tops", "white", "cotton", 40)
    bottom = product(3, "bottoms", "navy", "cotton", 20)
    result = explain_outfits_internal(session(), _catalog(top, other, bottom))
    swap, = result.substitutions
    assert swap.original_subtotal is None or swap.alternative_subtotal is None
    assert swap.additional_purchase_delta is None


def test_shared_appearance_binding_and_owner_isolation():
    top = product(1, "tops", "white", "cotton", 40)
    bottom = product(2, "bottoms", "navy", "cotton", 20)
    actual = explain_appearance_and_outfits_internal(
        session(), _catalog(top, bottom), CombinedAppearanceRequest(include_hairstyle=True, include_grooming=True),
        request_context=RequestContext(occasion="office"),
    )
    selected = next(entry for entry in actual.outfits.decisions.candidates if entry.rank == 1)
    assert actual.hairstyle.candidates[0].binding == selected.binding
    assert actual.grooming.status == "informational_only_suitability_unverified"
    assert actual.grooming.candidates[0].binding == selected.binding
    assert actual.grooming.candidates[0].rank is None
    assert actual.grooming.candidates[0].score is None
    assert actual.grooming.candidates[0].disposition == "general_information"
    assert actual.hairstyle.candidates[0].score.factors == ()
    foreign = WardrobeItemRecord(
        top.id, bottom.id, "Another owner's shirt", "tops", "white", "cotton",
        False, None, NOW, NOW,
    )
    with pytest.raises(OwnerIsolationError):
        explain_outfits_internal(session(), _catalog(top), wardrobe=(foreign,))


def test_actual_tie_break_and_empty_pool_have_distinct_explanations():
    first = product(1, "tops", "white", "cotton", 30)
    second = product(2, "tops", "white", "cotton", 30)
    tie = explain_products_internal(session(), _catalog(second, first))
    assert tie.why_not(_id(first)).rank == 1
    assert tie.why_not(_id(second)).ranking_mechanism == "product_id_ascending_tie_break"
    assert tie.why_not(_id(first)).score.score == tie.why_not(_id(second)).score.score
    empty = explain_outfits_internal(session(), _catalog())
    assert empty.decisions.status == "no_candidates"
    assert empty.decisions.why_not(_id(first)).disposition == "outside_observed_pool"


def test_budget_gate_and_outfit_comparison_do_not_invent_fitness():
    top = product(1, "tops", "white", "cotton", 60)
    out = explain_products_internal(
        session(), _catalog(top),
        request_context=RequestContext(request_budget_cap=30, request_budget_currency="INR"),
    )
    candidate = out.why_not(_id(top))
    assert candidate.disposition == "budget_supported_constraint"
    assert candidate.rank is None
    assert any(
        f.influence == "budget_gate" and f.evaluation.reasons == ("above_budget",)
        for f in candidate.findings
    )
    assert candidate.purchase_subtotal.amount == 60
