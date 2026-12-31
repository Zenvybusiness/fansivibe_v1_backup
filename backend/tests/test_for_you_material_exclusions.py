from uuid import UUID, uuid4

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.for_you import PersonalizeForYou
from app.domain.ports.repositories import ProductFilterCriteria, UserProfileRecord
from app.domain.services.personalization import PersonalizationPreferences
from tests.test_for_you_personalization import (
    FakeCandidateRepository,
    FakeUserStateRepository,
    _make_sample_product,
)


def _for_you(products, user_id, *, stored_exclusions=()):
    state = FakeUserStateRepository()
    state.profiles[user_id] = UserProfileRecord(
        user_id=user_id,
        display_name="Fixture customer",
        style_profile={},
        preferences={
            "explicit_style_preferences": {
                "excludedMaterials": list(stored_exclusions),
            }
        },
        settings={},
        flags={},
        version=1,
    )
    return PersonalizeForYou(
        RetrieveProductCandidates(FakeCandidateRepository(products)),
        user_state_repo=state,
    )


def _run(use_case, user_id, *, preferences=None, criteria=None):
    return use_case(
        user_id=user_id,
        preferences=preferences,
        criteria=criteria or ProductFilterCriteria(include_synthetic=True),
        page_size=100,
    )


def test_explicit_material_exclusions_filter_only_exact_known_materials_before_ranking():
    linen = _make_sample_product(id=UUID(int=1), material="linen")
    cotton = _make_sample_product(id=UUID(int=2), material="cotton")
    wool = _make_sample_product(id=UUID(int=3), material="wool")
    approximate_wool = _make_sample_product(id=UUID(int=4), material="merino")
    unknown = _make_sample_product(id=UUID(int=5), material="")
    customer_a, customer_b = uuid4(), uuid4()
    use_case = _for_you(
        [linen, cotton, wool, approximate_wool, unknown],
        customer_a,
        stored_exclusions=("LINEN", "cotton"),
    )

    baseline = _run(use_case, customer_a, preferences=PersonalizationPreferences())
    excluded = _run(use_case, customer_a)
    baseline_scores = {item.id: item.score for item in baseline.items}

    assert [item.id for item in excluded.items] == [wool.id, approximate_wool.id, unknown.id]
    assert [item.score for item in excluded.items] == [baseline_scores[item.id] for item in excluded.items]
    assert excluded.applied_context.preferences.excluded_materials == ("linen", "cotton")
    approximate = next(item for item in excluded.items if item.id == approximate_wool.id)
    unknown_item = next(item for item in excluded.items if item.id == unknown.id)
    assert all(mapping.mapping_kind == "approximate" for mapping in approximate.ffo_bridge.concepts_for_kind("material"))
    assert unknown_item.ffo_bridge.concepts_for_kind("material") == ()
    assert _run(use_case, customer_b).total_count == len((linen, cotton, wool, approximate_wool, unknown))


def test_material_exclusion_preserves_budget_category_fit_and_explicit_precedence():
    linen = _make_sample_product(id=UUID(int=11), material="linen", category="tops", price=2400, fit="relaxed")
    wool = _make_sample_product(id=UUID(int=12), material="wool", category="tops", price=2600, fit="relaxed")
    expensive = _make_sample_product(id=UUID(int=13), material="wool", category="tops", price=5000, fit="relaxed")
    bottom = _make_sample_product(id=UUID(int=14), material="linen", category="bottoms", price=2400, fit="relaxed")
    customer = uuid4()
    use_case = _for_you([linen, wool, expensive, bottom], customer, stored_exclusions=("linen",))
    baseline_use_case = _for_you([linen, wool, expensive, bottom], customer)
    criteria = ProductFilterCriteria(include_synthetic=True, max_price=3000, exclude_categories=("bottoms",))

    baseline = _run(
        baseline_use_case,
        customer,
        preferences=PersonalizationPreferences(preferred_fits=("relaxed",)),
        criteria=criteria,
    )
    result = _run(
        use_case,
        customer,
        preferences=PersonalizationPreferences(preferred_fits=("relaxed",), excluded_materials=("wool",)),
        criteria=criteria,
    )

    assert [item.id for item in baseline.items] == [linen.id, wool.id]
    assert [item.id for item in result.items] == [linen.id]
    assert result.items[0].score == next(item.score for item in baseline.items if item.id == linen.id)
    assert result.applied_criteria.max_price == 3000
    assert result.applied_criteria.exclude_categories == ("bottoms",)
    assert result.applied_context.preferences.preferred_fits == ("relaxed",)
    assert result.applied_context.preferences.excluded_materials == ("wool",)
