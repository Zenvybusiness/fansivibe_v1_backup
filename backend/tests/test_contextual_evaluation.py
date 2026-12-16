from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.application.contextual_evaluation import _affordability
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.data.ffo import corpus
from app.application.decision_composition import build_shared_decision_session
from app.domain.ports.repositories import WardrobeItemRecord
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.domain.services.outfit_evaluation import OutfitComponentInput
from app.domain.value_objects import WeatherContext

NOW = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)


def _session(**kwargs):
    return build_shared_decision_session(
        evaluation_time=NOW, weather_max_age_seconds=3600, **kwargs
    )


def _evaluate(session, candidate, request, **kwargs):
    _, (result,) = session.evaluate_contextual_fashion(
        [candidate], request_context=request, **kwargs
    )
    return result


def test_published_formality_and_dated_event_counterfactual():
    session = _session()
    candidate = FashionCandidateInput(
        "loafer", "footwear", subcategory="loafers", knowledge_concept_queries=("loafers",)
    )
    office = _evaluate(session, candidate, RequestContext(occasion="office"))
    business = _evaluate(session, candidate, RequestContext(occasion="business"))
    removed = _evaluate(
        session,
        replace(candidate, subcategory=None, knowledge_concept_queries=()),
        RequestContext(occasion="office"),
    )
    assert office.usage_purpose == "decision_evaluation"
    assert office.knowledge_snapshot_digest == corpus.content_digest(corpus.load_documents())
    assert office.knowledge_snapshot_digest == business.knowledge_snapshot_digest
    assert office.dimensions["occasion_suitability"].status == "supported_feasible"
    assert "term-loafers.formality" in office.dimensions["occasion_suitability"].consumed_knowledge_fields
    assert business.dimensions["occasion_suitability"].status != "supported_feasible"
    assert removed.dimensions["occasion_suitability"].status != "supported_feasible"
    assert removed.dimensions["occasion_suitability"].consumed_knowledge_fields == ()

    candidate = replace(
        candidate, source_kind="catalog_product", formality="casual", occasion="casual"
    )
    event = _evaluate(
        session, candidate,
        RequestContext(
            occasion="office", dated_event_type="wedding",
            dated_event_date="2026-12-10", dated_event_time="19:00",
            dress_requirement_override=("formal",),
        ),
    )
    assert event.dimensions["occasion_suitability"].status == "conflicting_information"
    assert event.dimensions["dress_requirement_suitability"].status == "supported_incompatible"
    assert "request.dated_event_time" in event.dimensions["event_applicability"].consumed_personal_fields
    cleared = _evaluate(session, candidate, RequestContext(dress_requirement_override=()))
    assert cleared.dimensions["dress_requirement_suitability"].reasons == ("dress_requirement_cleared",)
    assert "request.occasion" not in cleared.context_result.trace.fields
    assert office.context_result.context.request.occasion == "office"

    without_formality = [
        {**doc, "payload": {key: value for key, value in doc["payload"].items() if key != "formality"}}
        if doc["doc_id"] == "term-loafers" else doc
        for doc in corpus.load_documents()
    ]
    concept = FashionCandidateInput("loafer", "footwear", subcategory="loafers")
    result = evaluate_fashion_candidates_internal(
        office.context_result, [concept], corpus_documents=without_formality,
    )
    assert result.evaluations[0].request_occasion_suitability is None
    unrelated = _evaluate(
        session, replace(concept, subcategory="unknown-identity", knowledge_concept_queries=("loafers",)),
        RequestContext(occasion="office"),
    )
    assert unrelated.dimensions["occasion_suitability"].consumed_knowledge_fields == ()


def test_weather_activity_budget_and_practical_outcomes_are_independent():
    owner = OwnerScope.authenticated(str(uuid4()))
    session = _session(owner=owner, preferences={"practical_restrictions": "no_leather"})
    boots = FashionCandidateInput(
        "boots", "footwear", source_kind="catalog_product", category="footwear",
        material="leather", activity="walking", price=100, currency="inr",
        functional_characteristics={"waterproof": True, "footwear_support": "unsupportive"},
    )
    rain = WeatherContext(13, 12, 61, "rain", "Rain", NOW, NOW)
    request = RequestContext(
        activity="walking", weather=rain, request_budget_cap=100, request_budget_currency="INR"
    )
    wet = _evaluate(session, boots, request)
    assert wet.dimensions["environmental_suitability"].status == "conditional_feasibility"
    assert wet.dimensions["budget_feasibility"].status == "supported_feasible"
    assert wet.dimensions["activity_suitability"].status == "supported_constraint"
    assert wet.dimensions["practical_restrictions:boots:no_leather"].status == "supported_incompatible"

    changed = _evaluate(
        session, boots, replace(request, activity="travel", request_budget_cap=99),
        evaluation_time=NOW + timedelta(hours=2),
    )
    assert changed.dimensions["environmental_suitability"].status == "unknown"
    assert changed.dimensions["activity_suitability"].status == "unknown"
    assert changed.dimensions["budget_feasibility"].status == "supported_constraint"
    assert changed.dimensions["practical_restrictions:boots:no_leather"] == wet.dimensions["practical_restrictions:boots:no_leather"]

    generic = _evaluate(session, replace(boots, functional_characteristics={}), request)
    assert generic.dimensions["environmental_suitability"].status == "information_available"
    assert generic.dimensions["climate_suitability"].status == "unsupported_knowledge"
    clear_weather = replace(rain, condition_code="clear", weather_code=0, condition_text="Clear")
    clear = _evaluate(session, boots, replace(request, weather=clear_weather))
    assert clear.dimensions["environmental_suitability"].status == "information_available"
    future = _evaluate(session, boots, replace(request, weather=replace(rain, retrieved_at=NOW + timedelta(minutes=1))))
    assert future.dimensions["environmental_suitability"].status == "unknown"
    assert _evaluate(session, boots, RequestContext()).dimensions["environmental_suitability"].status == "unknown"


@pytest.mark.parametrize(
    ("cap", "currency", "price", "candidate_currency", "status"),
    [
        (None, "INR", 0, "INR", "not_evaluated"),
        (0, "INR", 0, " inr ", "supported_feasible"),
        (0, "INR", 1, "INR", "supported_constraint"),
        (2, "INR", 1, "INR", "supported_feasible"),
        (1, "USD", 1, "INR", "unknown"),
        (1, "USD", 1, None, "unknown"),
        (1, "USD", None, "USD", "unknown"),
        (1, "USD", -1, "USD", "unknown"),
        (1, "USD", float("nan"), "USD", "unknown"),
    ],
)
def test_individual_budget(cap, currency, price, candidate_currency, status):
    result = _affordability(
        "budget", cap, currency, "request.request_budget_cap", components=(),
        price=price, candidate_currency=candidate_currency, owned=False,
    )
    assert result.status == status


def test_wardrobe_ownership_budget_and_availability():
    owner_id, item_id = uuid4(), uuid4()
    owner = OwnerScope.authenticated(str(owner_id))
    record = WardrobeItemRecord(item_id, owner_id, "Top", "tops", "blue", "cotton", False, None, NOW, NOW)
    top = OutfitComponentInput(
        "top", "top", source_kind="wardrobe_item", owner_id=str(owner_id),
        wardrobe_item_id=str(item_id),
    )
    bottom = OutfitComponentInput("bottom", "bottom", source_kind="catalog_product", price=20, currency="INR")
    candidate = FashionCandidateInput(
        "outfit", "outfit", source_kind="outfit_combination", outfit_components=(top,)
    )
    session = _session(owner=owner)
    zero = RequestContext(request_budget_cap=0)
    owned = _evaluate(session, candidate, zero, wardrobe_items=(record,))
    assert owned.dimensions["budget_feasibility"].evidence_notes == ("additional_purchase_subtotal=0.0",)
    assert owned.dimensions[f"wardrobe_availability:{item_id}"].status == "unknown"

    @dataclass(frozen=True)
    class AvailabilityFixture(WardrobeItemRecord):
        availability_state: str = "unavailable"

    unavailable_record = AvailabilityFixture(
        item_id, owner_id, "Top", "tops", "blue", "cotton", False, None, NOW, NOW
    )
    unavailable = _evaluate(session, candidate, zero, wardrobe_items=(unavailable_record,))
    available = _evaluate(
        session, candidate, zero, wardrobe_items=(replace(unavailable_record, availability_state="available"),)
    )
    assert unavailable.dimensions[f"wardrobe_availability:{item_id}"].status == "supported_constraint"
    assert available.dimensions[f"wardrobe_availability:{item_id}"].status == "supported_feasible"
    assert unavailable.dimensions["budget_feasibility"] == available.dimensions["budget_feasibility"]
    assert _evaluate(session, candidate, zero).dimensions["budget_feasibility"].status == "unknown"
    mixed = _evaluate(
        session, replace(candidate, outfit_components=(top, bottom, bottom)),
        replace(zero, request_budget_cap=20, request_budget_currency="INR"), wardrobe_items=(record,),
    )
    assert mixed.dimensions["budget_feasibility"].evidence_notes == ("additional_purchase_subtotal=20.0",)
    mixed_currency = _evaluate(
        session, replace(candidate, outfit_components=(top, bottom, replace(bottom, component_id="shoe", currency="USD"))),
        replace(zero, request_budget_cap=40, request_budget_currency="INR"), wardrobe_items=(record,),
    )
    assert mixed_currency.dimensions["budget_feasibility"].reasons == ("mixed_purchase_currencies",)
    with pytest.raises(OwnerIsolationError):
        _evaluate(_session(), candidate, zero, wardrobe_items=(record,))
    with pytest.raises(OwnerIsolationError):
        _evaluate(session, candidate, zero, wardrobe_items=(replace(record, user_id=uuid4()),))


def test_maintenance_and_appearance_are_candidate_scoped():
    owner = OwnerScope.authenticated(str(uuid4()))
    session = _session(owner=owner, preferences={"daily_styling_minutes": 0})
    request = CombinedAppearanceRequest(hairstyle_candidate_ids=("textured_quiff",))
    appearance, (hair,) = session.evaluate_contextual_appearance(
        request, request_context=RequestContext(occasion="office")
    )
    assert appearance.personalization_evaluation is not None
    assert hair.candidate_id == "textured_quiff"
    assert hair.dimensions["maintenance_feasibility"].status in {"policy_blocked", "unknown"}
    assert hair.context_result.context.lifestyle.owner_context.daily_styling_minutes == 0
    assert not hair.customer_eligible


def test_maintenance_preference_and_verified_movement_context():
    owner = OwnerScope.authenticated(str(uuid4()))
    preferences = {
        "maintenance_preference": "low",
        "lifestyle": {"comfortRequirements": ["freedom_of_movement"]},
    }
    candidate = FashionCandidateInput(
        "top", "garment", source_kind="catalog_product", occasion="office",
        functional_characteristics={"maintenance_effort": "high", "movement_ease": "restrictive"},
    )
    request = RequestContext(occasion="office", activity="commuting")
    low = _evaluate(_session(owner=owner, preferences=preferences), candidate, request)
    high = _evaluate(
        _session(owner=owner, preferences={**preferences, "maintenance_preference": "high"}),
        candidate, request,
    )
    assert low.dimensions["maintenance_feasibility"].status == "conditional_feasibility"
    assert high.dimensions["maintenance_feasibility"].status == "unknown"
    assert low.dimensions["lifestyle_suitability"].status == "supported_constraint"
    assert low.dimensions["occasion_suitability"] == high.dimensions["occasion_suitability"]
    assert low.dimensions["occasion_suitability"].status == "supported_compatible"


def test_occasion_identity_remains_separate_from_eligible_suitability():
    candidate = FashionCandidateInput("top", "garment", source_kind="catalog_product")
    session = _session()
    office = _evaluate(session, candidate, RequestContext(occasion="office"))
    unknown = _evaluate(session, candidate, RequestContext(occasion="unrecognized-situation"))
    assert office.dimensions["occasion_suitability"].status == "ineligible_knowledge"
    assert office.dimensions["occasion_suitability"].evidence_notes != unknown.dimensions["occasion_suitability"].evidence_notes
    assert office.dimensions["occasion_suitability"].consumed_knowledge_fields == ()
    assert unknown.dimensions["occasion_suitability"].status == "unsupported_knowledge"


def test_practical_requirements_are_independent_and_do_not_promote_generic_properties():
    owner = OwnerScope.authenticated(str(uuid4()))
    candidate = FashionCandidateInput(
        "coat", "garment", source_kind="catalog_product",
        composition_percentages={"cotton": 60},
        functional_characteristics={"waterproof": True, "breathable": False},
    )
    request = RequestContext()
    restricted = _evaluate(
        _session(owner=owner, preferences={
            "practical_restrictions": "no_leather, waterproof_required, breathable_required, medical",
        }),
        candidate, request,
    )
    assert restricted.dimensions["practical_restrictions:coat:no_leather"].status == "unknown"
    assert restricted.dimensions["practical_restrictions:coat:waterproof_required"].status == "supported_feasible"
    assert restricted.dimensions["practical_restrictions:coat:breathable_required"].status == "supported_incompatible"
    assert restricted.dimensions["practical_restrictions:coat:medical"].status == "policy_blocked"
    cleared = _evaluate(_session(owner=owner, preferences={"practical_restrictions": None}), candidate, request)
    assert cleared.dimensions["practical_restrictions"].status == "not_evaluated"
    assert restricted.dimensions["environmental_suitability"] == cleared.dimensions["environmental_suitability"]
    synthetic = _evaluate(
        _session(), replace(candidate, source_kind="synthetic_fixture", is_synthetic=True), request,
    )
    assert synthetic.is_synthetic
    assert not synthetic.customer_eligible
