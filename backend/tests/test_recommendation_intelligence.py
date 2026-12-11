from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID

import pytest

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.decision_composition import build_shared_decision_session
from app.application.recommendation_intelligence import (
    recommend_appearance_and_outfits_internal, recommend_outfits_internal,
    recommend_products_internal,
)
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.candidate_filters import filter_candidate
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext

NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
OWNER = UUID(int=9)


def product(key, category, color, material, price, currency="INR"):
    return CatalogProductRecord(
        id=UUID(int=key), title=f"{material} {category}", brand="Fixture",
        category=category, subcategory="shirt" if category == "tops" else "trousers",
        price=price, currency=currency, availability=True,
        image_urls=(), attributes={"color": color, "material": material, "composition_percentages": {material: 100}}, created_at=NOW,
    )


class Catalog:
    def __init__(self, records):
        self.records = records

    def count_candidates(self, criteria):
        return sum(filter_candidate(record, criteria) for record in self.records)

    def get_candidates(self, criteria, *, sort_order, offset, limit):
        return [record for record in self.records if filter_candidate(record, criteria)][offset:offset + limit]


def session(preferences=None):
    return build_shared_decision_session(
        owner=OwnerScope.authenticated(str(OWNER)), preferences=preferences,
        evaluation_time=NOW,
    )


def test_retrieval_budget_and_reevaluated_slot_alternatives():
    owned = WardrobeItemRecord(
        UUID(int=4), OWNER, "Navy trousers", "bottoms", "navy", "cotton",
        False, None, NOW, NOW,
    )
    first = product(1, "tops", "white", "cotton", 40)
    second = product(2, "tops", "navy", "linen", 60)
    foreign_currency = product(3, "tops", "navy", "cotton", 10, "USD")
    retrieve = RetrieveProductCandidates(Catalog([first, first, second, foreign_currency]))
    shared = session()
    request = RequestContext(occasion="office", request_budget_cap=60, request_budget_currency="INR")
    class Wardrobe:
        def get_for_user(self, *, user_id, page, page_size):
            assert user_id == OWNER
            return [owned], 1

    result = recommend_outfits_internal(shared, retrieve, wardrobe_repo=Wardrobe(), request_context=request)
    assert result.wardrobe_retrieval_complete is True
    assert len(result.components) == 4
    assert len(result.ranked) == 2
    assert {entry.look.total_catalog_price for entry in result.ranked} == {40, 60}
    assert all(entry.look.is_wardrobe_aware for entry in result.ranked)
    alternate, = result.substitutions("top")
    assert alternate.look.slots["bottom"].item_id == owned.id
    assert alternate.assessment.contextual.candidate_id == alternate.look.look_id
    assert alternate.assessment.contextual.dimensions["budget_feasibility"].status == "supported_feasible"
    assert alternate.look.compatibility_breakdown.total_score == alternate.look.compatibility_score
    assert not alternate.assessment.contextual.customer_eligible

    below = recommend_outfits_internal(
        shared, retrieve, wardrobe=(owned,),
        request_context=RequestContext(request_budget_cap=39, request_budget_currency="INR"),
    )
    assert below.status == "no_feasible_combination"
    assert below.ranked == ()
    assert result.ranked[0].assessment.contextual.context_result.context.request.occasion == "office"

    with pytest.raises(OwnerIsolationError):
        recommend_outfits_internal(build_shared_decision_session(), retrieve, wardrobe=(owned,))


def test_practical_hold_changes_outfit_pool_without_inventing_score_penalty():
    cotton = product(1, "tops", "white", "cotton", 40)
    leather = product(2, "tops", "black", "leather", 50)
    bottom = product(3, "bottoms", "black", "cotton", 20)
    retrieve = RetrieveProductCandidates(Catalog([cotton, leather, bottom]))
    baseline = recommend_outfits_internal(session(), retrieve)
    restricted = recommend_outfits_internal(session({"practical_restrictions": "no_leather"}), retrieve)
    assert len(baseline.ranked) == 2
    assert len(restricted.ranked) == 1
    held = next(row for row in restricted.components if row.contextual.candidate_id == f"product:{leather.id}")
    assert any(hold.status == "supported_incompatible" for hold in held.holds)
    remaining = restricted.ranked[0].look
    assert remaining.compatibility_score == next(
        entry.look.compatibility_score for entry in baseline.ranked if entry.look.look_id == remaining.look_id
    )


def test_product_score_counterfactual_uses_existing_preference_weights():
    blue = product(1, "tops", "navy", "cotton", 40)
    white = product(2, "tops", "white", "linen", 40)
    retrieve = RetrieveProductCandidates(Catalog([blue, white]))
    first, _ = recommend_products_internal(
        session({"explicit_style_preferences": {"preferredColors": ["navy"]}}), retrieve,
    )
    changed, outcomes = recommend_products_internal(
        session({"explicit_style_preferences": {"preferredColors": ["white"]}}), retrieve,
    )
    assert [row.id for row in first] == [blue.id, white.id]
    assert [row.id for row in changed] == [white.id, blue.id]
    assert changed[0].score > changed[1].score
    assert outcomes[0].fashion.personalization_evaluation is not None


def test_combined_appearance_preserves_identity_and_outfit_context():
    retrieve = RetrieveProductCandidates(Catalog([
        product(1, "tops", "white", "cotton", 40), product(2, "bottoms", "navy", "cotton", 60),
    ]))
    context = RequestContext(occasion="office")
    result = recommend_appearance_and_outfits_internal(
        session(), retrieve, CombinedAppearanceRequest(include_hairstyle=True, include_grooming=True),
        request_context=context,
    )
    assert result.appearance.hairstyle_result.legacy_consumer_result.recommendation.top.id
    assert result.appearance.grooming_result.legacy_consumer_result.recommendation.top.id
    assert result.appearance_context
    assert result.outfits.ranked
    outfit_context = result.outfits.ranked[0].assessment.contextual
    assert all(
        item.context_result == outfit_context.context_result
        and item.knowledge_snapshot_digest == outfit_context.knowledge_snapshot_digest
        for item in result.appearance_context
    )


def test_missing_price_is_unknown_and_draft_requires_complete_outfit():
    from app.domain.services.outfit_compatibility import LookSlotDefinition

    top = product(1, "tops", "white", "cotton", None)
    bottom = product(2, "bottoms", "navy", "cotton", 20)
    retrieve = RetrieveProductCandidates(Catalog([top, bottom]))
    result = recommend_outfits_internal(
        session(), retrieve,
        request_context=RequestContext(request_budget_cap=30, request_budget_currency="INR"),
    )
    assert not result.ranked
    pending = next(row for row in result.components if row.contextual.candidate_id == f"product:{top.id}")
    assert pending.contextual.dimensions["budget_feasibility"].status == "unknown"
    draft = recommend_outfits_internal(
        session(), retrieve, slots=(LookSlotDefinition("top", "tops"),),
    )
    assert draft.evaluated
    assert not draft.ranked
    assert draft.evaluated[0].assessment.holds[0].dimension == "outfit_composition_completeness"


def test_owned_one_piece_uses_existing_slot_contract_and_zero_purchase_cost():
    from app.domain.services.outfit_compatibility import LookSlotDefinition

    owned = WardrobeItemRecord(
        UUID(int=5), OWNER, "Cotton dress", "dresses", "navy", "cotton",
        False, None, NOW, NOW,
    )
    result = recommend_outfits_internal(
        session(), RetrieveProductCandidates(Catalog([])), wardrobe=(owned,),
        slots=(LookSlotDefinition("one_piece", "dresses"),),
        request_context=RequestContext(request_budget_cap=0, request_budget_currency="INR"),
    )
    selected, = result.ranked
    assert selected.look.catalog_item_count == 0
    assert selected.look.total_catalog_price == 0
    assert selected.assessment.contextual.dimensions[f"wardrobe_availability:{owned.id}"].status == "unknown"


def test_published_aesthetic_affects_order_through_existing_compatibility_factor():
    plain = product(1, "tops", "white", "cotton", 40)
    classic = product(2, "tops", "white", "cotton", 50)
    bottom = product(3, "bottoms", "navy", "cotton", 20)
    tagged = replace(classic, attributes={**classic.attributes, "style_tags": ["classic"]})
    shared = session()
    result = recommend_outfits_internal(
        shared, RetrieveProductCandidates(Catalog([plain, tagged, bottom])), target_aesthetic="classic",
    )
    without_association = recommend_outfits_internal(
        shared, RetrieveProductCandidates(Catalog([plain, classic, bottom])), target_aesthetic="classic",
    )
    assert result.ranked[0].look.slots["top"].item_id == classic.id
    assert "classic" in result.ranked[0].look.slots["top"].ffo_concepts
    assert result.ranked[0].look.compatibility_breakdown.style_concept_match == 15
    assert without_association.ranked[0].look.slots["top"].item_id == plain.id
    assert without_association.ranked[0].look.compatibility_breakdown.style_concept_match == 7.5


def test_d4_exclusions_hold_verified_conflicts_and_unknown_but_dislikes_remain_ranked():
    leather = product(1, "tops", "navy", "leather", 40)
    cotton = product(2, "tops", "white", "cotton", 40)
    unknown = replace(product(3, "tops", "navy", "cotton", 40), attributes={"color": "navy"})
    retrieve = RetrieveProductCandidates(Catalog([leather, cotton, unknown]))
    excluded, assessments = recommend_products_internal(
        session({"explicit_style_preferences": {
            "preferredColors": ["navy"], "excludedMaterials": ["leather"],
        }}), retrieve,
    )
    assert tuple(row.id for row in excluded) == (cotton.id,)
    held = {row.contextual.candidate_id: row for row in assessments if row.holds}
    assert held[f"product:{leather.id}"].fashion.personalization_evaluation.exclusions_and_boundaries.status == "supported_incompatible"
    assert held[f"product:{unknown.id}"].holds[0].status == "unknown"

    disliked, _ = recommend_products_internal(
        session({"explicit_style_preferences": {"dislikedColors": ["navy"]}}), retrieve,
    )
    assert {row.id for row in disliked} == {leather.id, cotton.id, unknown.id}
