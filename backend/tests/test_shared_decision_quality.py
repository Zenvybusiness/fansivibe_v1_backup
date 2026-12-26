"""Replay actual offline decisions and reconcile their explanations with source records."""

from dataclasses import replace
from datetime import timedelta
from uuid import UUID

import pytest

from app.application.decision_composition import build_shared_decision_session
from app.application.explanation_intelligence import (
    explain_appearance_and_outfits_internal,
    explain_outfits_internal,
    explain_products_internal,
)
from app.application.recommendation_intelligence import (
    evaluate_product_recommendations_internal,
    recommend_appearance_and_outfits_internal,
    recommend_outfits_internal,
)
from app.data.ffo import corpus
from app.domain.ports.repositories import WardrobeItemRecord
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.value_objects import WeatherContext
from tests.test_explanation_intelligence import _catalog, _id
from tests.test_recommendation_intelligence import NOW, OWNER, product, session


def _assert_bound(explained, assessment, request):
    context = assessment.contextual
    assert explained.candidate_id == assessment.fashion.candidate_id == context.candidate_id
    resolved_request = context.context_result.context.request
    if request.weather is not None and request.weather_freshness_timestamp is None:
        request = replace(request, weather_freshness_timestamp=request.weather.retrieved_at)
    assert resolved_request == request
    assert explained.binding.owner == context.context_result.context.owner
    assert explained.binding.evaluation_time == context.evaluation_time
    assert explained.binding.knowledge_snapshot_digest == context.knowledge_snapshot_digest
    assert explained.binding.usage_purpose == context.usage_purpose == "decision_evaluation"
    assert explained.binding.is_synthetic == context.is_synthetic
    assert explained.binding.is_test_only == context.is_test_only
    assert explained.customer_eligible is context.customer_eligible is False
    held = tuple(f.evaluation for f in explained.findings if f.influence == "held_from_ranking")
    assert held == tuple(dict.fromkeys(assessment.holds))
    assert all(
        dimension in {f.evaluation for f in explained.findings}
        for dimension in context.dimensions.values()
    )


def _assert_products(decisions, explanations, request):
    expected_ranks = {row.id: rank for rank, row in enumerate(decisions.ranked, 1)}
    for source, assessment in zip(decisions.scored, decisions.assessed, strict=True):
        explained = explanations.why_not(_id(source.product))
        _assert_bound(explained, assessment, request)
        assert explained.rank == expected_ranks.get(source.id)
        assert explained.operational_rank == source.rank
        assert explained.score.score == source.score == source.breakdown.total_score
        assert explained.score.reasons == tuple(dict.fromkeys(source.breakdown.match_reasons))
        for factor in explained.score.factors:
            assert factor.contribution == getattr(source.breakdown, factor.name)
            assert 0 <= factor.contribution <= factor.maximum
    ranked = sorted(
        (item for item in explanations.candidates if item.rank is not None),
        key=lambda item: item.rank,
    )
    assert [item.candidate_id for item in ranked] == [_id(item.product) for item in decisions.ranked]


def _assert_outfits(decisions, explanations, request):
    expected_ranks = {row.look.look_id: rank for rank, row in enumerate(decisions.ranked, 1)}
    assert explanations.decisions.status == decisions.status
    for position, source in enumerate(decisions.evaluated, 1):
        explained = explanations.decisions.why_not(source.look.look_id)
        _assert_bound(explained, source.assessment, request)
        assert explained.rank == expected_ranks.get(source.look.look_id)
        assert explained.operational_rank == position
        assert explained.score.score == source.look.compatibility_breakdown.total_score
        assert explained.score.reasons == tuple(dict.fromkeys(source.look.compatibility_breakdown.reasons))
        for factor in explained.score.factors:
            assert factor.contribution == getattr(source.look.compatibility_breakdown, factor.name)
    if decisions.ranked:
        primary = decisions.ranked[0]
        substitutes = [
            (slot, row.look.look_id)
            for slot in primary.look.slots for row in decisions.substitutions(slot)
        ]
        assert [(row.slot, row.alternative.candidate_id) for row in explanations.substitutions] == substitutes
        for substitution in explanations.substitutions:
            assert substitution.original.candidate_id == primary.look.look_id
            assert set(substitution.unchanged_slots) == set(primary.look.slots) - {substitution.slot}


def test_product_replay_reconciles_actual_eligibility_scores_and_explanations():
    plain = product(1, "tops", "white", "cotton", 40)
    navy = product(2, "tops", "navy", "cotton", 40)
    excluded = product(3, "tops", "navy", "leather", 40)
    request = RequestContext(request_budget_cap=40, request_budget_currency="INR")
    shared = session({"explicit_style_preferences": {
        "preferredColors": ["navy"], "excludedMaterials": ["leather"],
    }})
    catalog = _catalog(plain, navy, excluded)
    actual = evaluate_product_recommendations_internal(shared, catalog, request_context=request)
    explained = explain_products_internal(shared, catalog, request_context=request)
    _assert_products(actual, explained, request)
    assert explained == explain_products_internal(shared, catalog, request_context=request)
    assert explained == explain_products_internal(shared, _catalog(excluded, navy, plain), request_context=request)
    assert explained == explain_products_internal(
        shared, _catalog(excluded, navy, navy, plain), request_context=request,
    )
    assert explained.why_not(_id(navy)).rank == 1
    assert explained.why_not(_id(excluded)).disposition == "held"
    assert explained.why_not(_id(excluded)).score.score > explained.why_not(_id(plain)).score.score
    assert explained.why_not(_id(excluded)).purchase_subtotal.amount == 40

    cleared = session({"explicit_style_preferences": {"preferredColors": [], "excludedMaterials": []}})
    updated = explain_products_internal(cleared, catalog, request_context=request)
    assert updated.why_not(_id(plain)).rank == 1
    assert updated.why_not(_id(excluded)).rank is not None
    assert all(
        not reason.startswith("Matches preferred color")
        for item in updated.candidates for reason in item.score.reasons
    )


def test_duplicate_and_fixture_records_do_not_displace_products_on_the_ranked_page():
    genuine = product(2, "tops", "white", "cotton", 30)
    favored = product(1, "tops", "navy", "cotton", 30)
    fixture = replace(favored, id=UUID(int=3), attributes={**favored.attributes, "synthetic": True})
    shared = session({"explicit_style_preferences": {"preferredColors": ["navy"]}})
    clean = explain_products_internal(shared, _catalog(favored, genuine))
    crowded = explain_products_internal(shared, _catalog(*([fixture, favored] * 12), genuine))
    assert crowded == clean


def test_office_outfit_replay_preserves_budget_and_same_slot_alternative():
    owned = WardrobeItemRecord(
        UUID(int=11), OWNER, "Navy trousers", "bottoms", "navy", "cotton",
        False, None, NOW, NOW,
    )
    top = product(1, "tops", "white", "cotton", 40)
    classic = replace(
        product(2, "tops", "beige", "cotton", 50),
        attributes={**top.attributes, "color": "beige", "style_tags": ["classic"]},
    )
    incompatible_currency = product(3, "tops", "white", "cotton", 10, "USD")
    rain = WeatherContext(13, 12, 61, "rain", "Rain", NOW, NOW)
    request = RequestContext(
        occasion="office", activity="walking", weather=rain,
        request_budget_cap=50, request_budget_currency="INR",
    )
    shared = session({"explicit_style_preferences": {"preferredAesthetics": ["classic"]}})
    kwargs = dict(wardrobe=(owned, owned), request_context=request, target_aesthetic="classic")
    retrieval = _catalog(top, classic, incompatible_currency)
    actual = recommend_outfits_internal(shared, retrieval, **kwargs)
    explained = explain_outfits_internal(shared, retrieval, **kwargs)
    _assert_outfits(actual, explained, request)
    assert explained == explain_outfits_internal(shared, retrieval, **kwargs)
    assert len({row.candidate_id for row in explained.decisions.candidates}) == len(explained.decisions.candidates)
    assert actual.ranked[0].look.total_catalog_price == request.request_budget_cap
    substitution, = explained.substitutions
    assert substitution.additional_purchase_delta == -10
    assert substitution.unchanged_slots == ("bottom",)
    assert all(entry.look.currency == "INR" for entry in actual.ranked)
    for result in (substitution.original, substitution.alternative):
        assert any(
            finding.evaluation.dimension.startswith("wardrobe_availability:")
            and finding.evaluation.status == "unknown"
            for finding in result.findings
        )

    blocked = explain_outfits_internal(
        shared, retrieval, wardrobe=(owned,), request_context=replace(
            request, request_budget_cap=39, dress_requirement_override=("formal",),
        ),
    )
    assert not blocked.substitutions
    assert not any(candidate.rank is not None for candidate in blocked.decisions.candidates)
    with pytest.raises(OwnerIsolationError):
        explain_outfits_internal(build_shared_decision_session(), retrieval, **kwargs)


def test_weather_and_owner_changes_recompute_bound_findings_without_widening_eligibility():
    boot = product(1, "footwear", "black", "leather", 50)
    boot = replace(boot, attributes={**boot.attributes, "functional_characteristics": {"waterproof": True}})
    rain = WeatherContext(13, 12, 61, "rain", "Rain", NOW, NOW)
    request = RequestContext(occasion="office", activity="walking", weather=rain)
    shared = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(OWNER)),
        preferences={"practical_restrictions": "no_leather"},
        evaluation_time=NOW, weather_max_age_seconds=3600,
    )
    fresh = explain_products_internal(shared, _catalog(boot), request_context=request)
    stale = explain_products_internal(
        shared, _catalog(boot), request_context=request, evaluation_time=NOW + timedelta(hours=2),
    )
    guest = explain_products_internal(
        build_shared_decision_session(owner=OwnerScope.guest(session_id="distinct"), evaluation_time=NOW),
        _catalog(boot), request_context=request,
    )
    fresh_boot, stale_boot, guest_boot = (run.why_not(_id(boot)) for run in (fresh, stale, guest))
    assert fresh_boot.disposition == stale_boot.disposition == "held"
    assert guest_boot.disposition == "selected"
    assert not guest_boot.binding.owner.is_authenticated
    assert guest_boot.binding.owner.session_id == "distinct"
    for row, status in ((fresh_boot, "conditional_feasibility"), (stale_boot, "unknown")):
        environmental = next(f for f in row.findings if f.evaluation.dimension == "environmental_suitability")
        assert environmental.evaluation.status == status
        assert environmental.influence == "evaluation_only"
        assert not row.customer_eligible
    assert fresh_boot.binding.evaluation_time == NOW
    assert fresh_boot.binding.knowledge_snapshot_digest == corpus.content_digest(corpus.load_documents())
    assert shared.base_context_result.context.request.weather is None


def test_appearance_and_outfit_replay_preserves_independent_legacy_scores():
    retrieval = _catalog(product(1, "tops", "white", "cotton", 40), product(2, "bottoms", "navy", "cotton", 60))
    shared = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(OWNER)),
        style_profile={"hair_type": "wavy", "beard_present": True},
        evaluation_time=NOW,
    )
    request = RequestContext(occasion="office", dress_requirement_override=())
    appearance = CombinedAppearanceRequest(
        include_hairstyle=True, include_grooming=True, available_daily_minutes=0,
    )
    actual = recommend_appearance_and_outfits_internal(shared, retrieval, appearance, request_context=request)
    explained = explain_appearance_and_outfits_internal(shared, retrieval, appearance, request_context=request)
    assert explained == explain_appearance_and_outfits_internal(shared, retrieval, appearance, request_context=request)
    _assert_outfits(actual.outfits, explained.outfits, request)
    for source, output in (
        (actual.appearance.hairstyle_result, explained.hairstyle),
        (actual.appearance.grooming_result, explained.grooming),
    ):
        legacy = source.legacy_consumer_result.recommendation
        assert output.candidates[0].candidate_id == legacy.top.id
        if output is explained.grooming:
            assert output.status == "informational_only_suitability_unverified"
            assert output.candidates[0].rank is None
            assert output.candidates[0].score is None
        else:
            assert output.candidates[0].score.score == legacy.top.matchScore
            assert output.candidates[0].score.factors == ()
        assert all(not row.customer_eligible for row in output.candidates)
    assert explained.relationship_findings == tuple(
        row.dimension_evaluation for row in actual.appearance.cross_domain_relationships
    )
