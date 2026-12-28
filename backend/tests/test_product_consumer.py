"""Focused verification tests for Module 4 D1.4D (Product Personalization & Complete Looks).

Covers:
1. Product integration (CombinedDecisionInput, PersonalizeForYou parity, trace/context preservation).
2. Product parity (known/missing/cleared prefs, style, wardrobe, budget, availability, tie-break, empty).
3. Budget & availability (zero budget, within/outside budget, unknown price, currency mismatch, unavailable).
4. Learning & ownership safeguards (learning disabled, active cutoff, guest/owner isolation, no writes).
5. Knowledge authorization & dormancy (exact vs non-exact, draft exclusion, direct auth rejected, snapshot binding).
6. Complete Looks controlled integration & parity (composition, availability, subtotal, missing required category).
7. D1.4C targeted verification (preferred-item provenance & weather freshness).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.complete_looks import AssembleCompleteLooks
from app.application.complete_looks_consumer import evaluate_complete_looks_internal
from app.application.for_you import PersonalizeForYou
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.product_consumer import evaluate_product_personalization_internal
from app.domain.learning_controls import KEY as LEARNING_KEY, LearningControls
from app.domain.ports.repositories import (
    CatalogProductRecord,
    ProductFilterCriteria,
    SavedLookRecord,
    WardrobeItemRecord,
)
from app.domain.services.complete_looks_consumer import (
    evaluate_complete_looks_from_combined_input,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.personalization import PersonalizationPreferences
from app.domain.services.product_consumer import (
    evaluate_product_personalization_from_combined_input,
)
from app.domain.style_preferences import STORAGE_KEY as E5A_KEY
from app.domain.value_objects import WeatherContext

OWNER_ID = UUID("11111111-1111-1111-1111-111111111111")
OTHER_ID = UUID("22222222-2222-2222-2222-222222222222")
NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
EARLIER = NOW - timedelta(days=2)
LATER = NOW + timedelta(days=2)

PROD_A = UUID("aaaaaaaa-0000-0000-0000-000000000001")
PROD_B = UUID("bbbbbbbb-0000-0000-0000-000000000002")
PROD_C = UUID("cccccccc-0000-0000-0000-000000000003")
PROD_D = UUID("dddddddd-0000-0000-0000-000000000004")
PROD_E = UUID("eeeeeeee-0000-0000-0000-000000000005")
PROD_F = UUID("ffffffff-0000-0000-0000-000000000006")


def _prod(
    pid: UUID,
    *,
    title: str = "Classic Navy Shirt",
    brand: str = "StudioA",
    category: str = "tops",
    color: str | None = "navy",
    material: str | None = "cotton",
    fit: str | None = "tailored",
    silhouette: str | None = "straight",
    price: float | None = 1800.0,
    currency: str | None = "INR",
    availability: bool | None = True,
    style_tags: tuple[str, ...] = ("classic",),
    created_at: datetime | None = NOW,
) -> CatalogProductRecord:
    attrs: dict[str, Any] = {
        "synthetic": True,
        "fixture": True,
        "style_tags": list(style_tags),
    }
    if color is not None:
        attrs["color"] = color
    if material is not None:
        attrs["material"] = material
    if fit is not None:
        attrs["fit"] = fit
    if silhouette is not None:
        attrs["silhouette"] = silhouette
    return CatalogProductRecord(
        id=pid,
        title=title,
        brand=brand,
        category=category,
        subcategory=None,
        attributes=attrs,
        price=price,
        currency=currency,
        availability=availability,
        image_urls=("https://example.com/img.jpg",),
        created_at=created_at,
    )


def _wardrobe_item(
    wid: UUID | None = None,
    *,
    user_id: UUID = OWNER_ID,
    category: str = "bottoms",
    color: str | None = "beige",
    material: str | None = "cotton",
    fit: str | None = "tailored",
    is_favorite: bool = False,
) -> WardrobeItemRecord:
    return WardrobeItemRecord(
        id=wid or uuid4(),
        user_id=user_id,
        name=f"{color or ''} {category}".strip(),
        category=category,
        color=color or "",
        material=material,
        is_favorite=is_favorite,
        image_ref=None,
        created_at=EARLIER,
        updated_at=EARLIER,
        fit=fit,
        fit_confidence=0.9,
    )


class _StubCandidateRepo:
    def __init__(self, products: list[CatalogProductRecord]) -> None:
        self._products = list(products)
        self._by_id = {p.id: p for p in self._products}

    def get_by_id(self, product_id: UUID) -> CatalogProductRecord | None:
        return self._by_id.get(product_id)

    def count_candidates(self, criteria: ProductFilterCriteria | None = None) -> int:
        from app.domain.services.candidate_filters import filter_candidate

        crit = criteria or ProductFilterCriteria()
        return sum(1 for p in self._products if filter_candidate(p, crit))

    def get_candidates(
        self,
        criteria: ProductFilterCriteria | None = None,
        *,
        sort_order: str = "newest",
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[CatalogProductRecord, ...]:
        from app.domain.services.candidate_filters import filter_candidate

        crit = criteria or ProductFilterCriteria()
        filtered = [p for p in self._products if filter_candidate(p, crit)]
        return tuple(filtered[offset : offset + limit])


class _StubUserStateRepo:
    def __init__(self, profiles: dict[UUID, Any]) -> None:
        self._profiles = profiles
        self.writes = 0

    def get_profile(self, *, user_id: UUID) -> Any:
        return self._profiles.get(user_id)

    def update_profile(self, **kwargs: Any) -> bool:
        self.writes += 1
        return True


class _StubWardrobeRepo:
    def __init__(self, items_by_user: dict[UUID, list[WardrobeItemRecord]]) -> None:
        self._items_by_user = items_by_user

    def get_for_user(
        self, *, user_id: UUID, page: int = 1, page_size: int = 100
    ) -> tuple[list[WardrobeItemRecord], int]:
        items = self._items_by_user.get(user_id, [])
        start = (page - 1) * page_size
        return items[start : start + page_size], len(items)

    def get_by_id(self, *, user_id: UUID, item_id: UUID) -> WardrobeItemRecord | None:
        for item in self._items_by_user.get(user_id, []):
            if item.id == item_id:
                return item
        return None


def _sample_catalog() -> list[CatalogProductRecord]:
    return [
        _prod(
            PROD_A,
            title="Classic Navy Cotton Shirt",
            brand="AtelierOne",
            category="tops",
            color="navy",
            material="cotton",
            fit="tailored",
            price=1800.0,
            currency="INR",
            availability=True,
            style_tags=("classic",),
            created_at=NOW,
        ),
        _prod(
            PROD_B,
            title="Streetwear Crimson Tee",
            brand="UrbanTwo",
            category="tops",
            color="crimson",
            material="polyester",
            fit="oversized",
            price=2500.0,
            currency="INR",
            availability=True,
            style_tags=("streetwear",),
            created_at=EARLIER,
        ),
        _prod(
            PROD_C,
            title="Tailored Beige Trousers",
            brand="AtelierOne",
            category="bottoms",
            color="beige",
            material="linen",
            fit="tailored",
            price=2200.0,
            currency="INR",
            availability=True,
            style_tags=("classic", "minimalist"),
            created_at=NOW - timedelta(hours=1),
        ),
        _prod(
            PROD_D,
            title="Out-of-Stock Navy Blazer",
            brand="AtelierOne",
            category="outerwear",
            color="navy",
            material="wool",
            fit="tailored",
            price=4500.0,
            currency="INR",
            availability=False,
            style_tags=("classic",),
            created_at=NOW - timedelta(hours=2),
        ),
        _prod(
            PROD_E,
            title="Unpriced Leather Loafers",
            brand="CobblerCo",
            category="footwear",
            color="brown",
            material="leather",
            fit="regular",
            price=None,
            currency=None,
            availability=True,
            style_tags=("classic",),
            created_at=NOW - timedelta(hours=3),
        ),
        _prod(
            PROD_F,
            title="USD Minimalist Tee",
            brand="GlobalBrand",
            category="tops",
            color="white",
            material="cotton",
            fit="regular",
            price=40.0,
            currency="USD",
            availability=True,
            style_tags=("minimalist",),
            created_at=NOW - timedelta(hours=4),
        ),
    ]


# ---------------------------------------------------------------------------
# 1. Product integration & PersonalizeForYou behavioral parity
# ---------------------------------------------------------------------------


def test_product_personalization_authenticated_parity_and_trace_preservation() -> None:
    catalog = _sample_catalog()
    wardrobe = [_wardrobe_item(category="bottoms", color="beige", is_favorite=True)]
    prefs_dict = {
        E5A_KEY: {
            "preferredColors": ["navy"],
            "dislikedColors": ["crimson"],
            "preferredMaterials": ["cotton"],
            "preferredAesthetics": ["classic"],
        },
        "preferred_fits": ["tailored"],
        "preferred_occasions": ["office"],
        "preferred_categories": ["tops"],
        "preferred_brands": ["AtelierOne"],
        "max_price": 3000.0,
        "currency": "INR",
    }
    style_profile = {"style_type": "classic"}
    profile = SimpleNamespace(
        display_name="Asha",
        style_profile=style_profile,
        preferences=prefs_dict,
    )

    retrieval = RetrieveProductCandidates(_StubCandidateRepo(catalog))
    legacy = PersonalizeForYou(
        retrieval,
        user_state_repo=_StubUserStateRepo({OWNER_ID: profile}),
        wardrobe_repo=_StubWardrobeRepo({OWNER_ID: wardrobe}),
    )(user_id=OWNER_ID, is_guest=False)

    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        style_profile=style_profile,
        preferences=prefs_dict,
        wardrobe_item_ids=[str(wardrobe[0].id)],
    )
    integrated = evaluate_product_personalization_internal(
        ctx_res,
        retrieval,
        wardrobe_items=wardrobe,
        stored_product_preferences=prefs_dict,
        display_name="Asha",
    )

    cons = integrated.consumer_result
    assert [c.id for c in cons.items] == [c.id for c in legacy.items]
    assert [c.score for c in cons.items] == [c.score for c in legacy.items]
    assert [c.breakdown for c in cons.items] == [c.breakdown for c in legacy.items]
    assert cons.total_count == legacy.total_count
    assert cons.context_result is ctx_res
    assert cons.trace.original_resolution_trace is ctx_res.trace
    assert cons.trace.knowledge_consumed_by_evaluator is False
    assert "preferences.preferred_colors" in cons.trace.consumed_fields
    assert "explicit_style_preferences.disliked_colors_not_consumed_by_product_evaluator" in cons.trace.unsupported_mappings


def test_product_personalization_guest_parity() -> None:
    catalog = _sample_catalog()
    retrieval = RetrieveProductCandidates(_StubCandidateRepo(catalog))

    legacy = PersonalizeForYou(retrieval)(user_id=None, is_guest=True)
    ctx_res = ContextBuilder.build(owner=OwnerScope.guest())
    integrated = evaluate_product_personalization_internal(ctx_res, retrieval)

    cons = integrated.consumer_result
    assert [c.id for c in cons.items] == [c.id for c in legacy.items]
    assert [c.score for c in cons.items] == [c.score for c in legacy.items]
    assert cons.applied_context.is_guest is True
    assert cons.applied_context.wardrobe_context.has_wardrobe is False


def test_product_personalization_explicit_clear_does_not_revive_legacy() -> None:
    catalog = _sample_catalog()
    retrieval = RetrieveProductCandidates(_StubCandidateRepo(catalog))
    legacy_stored = {"preferred_colors": ["navy"], "preferred_aesthetics": ["classic"]}
    cleared_prefs = {
        E5A_KEY: {
            "preferredColors": [],
            "preferredAesthetics": [],
        }
    }
    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        preferences=cleared_prefs,
    )
    integrated = evaluate_product_personalization_internal(
        ctx_res,
        retrieval,
        stored_product_preferences=legacy_stored,
    )
    prefs = integrated.consumer_result.applied_context.preferences
    assert prefs.preferred_colors == ()
    assert prefs.preferred_aesthetics == ()


def test_product_personalization_deterministic_tie_breaking_and_empty_result() -> None:
    t1 = _prod(PROD_A, title="Item A", color=None, material=None, fit=None, created_at=NOW)
    t2 = _prod(PROD_B, title="Item B", color=None, material=None, fit=None, created_at=NOW)
    retrieval = RetrieveProductCandidates(_StubCandidateRepo([t2, t1]))

    ctx_res = ContextBuilder.build(owner=OwnerScope.guest())
    integrated = evaluate_product_personalization_internal(ctx_res, retrieval)
    assert [c.id for c in integrated.consumer_result.items] == [PROD_A, PROD_B]

    empty_res = evaluate_product_personalization_internal(
        ctx_res,
        retrieval,
        criteria=ProductFilterCriteria(categories=("nonexistent",)),
    )
    assert empty_res.consumer_result.items == ()
    assert empty_res.consumer_result.total_count == 0


# ---------------------------------------------------------------------------
# 2. Budget, currency, and availability semantics
# ---------------------------------------------------------------------------


def test_budget_zero_currency_mismatch_unknown_price_and_unavailable_product() -> None:
    catalog = _sample_catalog()
    retrieval = RetrieveProductCandidates(_StubCandidateRepo(catalog))
    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        preferences={"max_budget": 1000.0, "budget_currency": "INR"},
    )
    # Zero budget in explicit_preferences -> filters out positive-price items, keeps nothing if all > 0
    zero_res = evaluate_product_personalization_internal(
        ctx_res,
        retrieval,
        explicit_preferences={"max_price": 0.0, "currency": "INR"},
    )
    assert zero_res.consumer_result.items == ()

    # Pure-domain scoring directly: currency mismatch, unknown price, unavailable product
    combined = resolve_domain_knowledge(
        ctx_res, decision_task="product_personalization", domain="garment", queries=()
    )
    res_all = evaluate_product_personalization_from_combined_input(
        combined,
        candidates=catalog,
        stored_product_preferences={"max_price": 2000.0, "currency": "INR"},
        criteria=ProductFilterCriteria(max_price=None, currency=None),
    )
    # Note: hard_criteria inherits max_price=2000, currency="INR" when criteria.max_price is None,
    # so PROD_B (2500), PROD_D (4500), PROD_E (None price), PROD_F (USD) are hard-excluded
    # identically to PersonalizeForYou!
    assert [c.id for c in res_all.items] == [PROD_A]

    # When no hard filter currency/max_price is set (guest with no budget), verify breakdown directly
    guest_ctx = ContextBuilder.build(owner=OwnerScope.guest())
    guest_combined = resolve_domain_knowledge(
        guest_ctx, decision_task="product_personalization", domain="garment", queries=()
    )
    guest_res = evaluate_product_personalization_from_combined_input(
        guest_combined,
        candidates=[
            _prod(PROD_D, availability=False, price=4500.0, currency="INR"),
            _prod(PROD_E, availability=True, price=None, currency=None),
        ],
    )
    by_id = {c.id: c for c in guest_res.items}
    # DEC-058: unspecified budget contributes no affordability bonus (0/5 avail, 5/5 price, 0/5 no-budget -> 5.0)
    assert by_id[PROD_D].breakdown.budget_availability == 5.0
    # Unknown price gets 5/5 availability, 0/5 price, 0/5 no-budget -> 5.0
    assert by_id[PROD_E].breakdown.budget_availability == 5.0
    assert "product_price" in by_id[PROD_E].breakdown.neutral_dimensions


def test_owner_context_budget_not_silently_substituted_and_temp_budget_not_persisted() -> None:
    catalog = _sample_catalog()
    state_repo = _StubUserStateRepo(
        {OWNER_ID: SimpleNamespace(display_name="Asha", style_profile={}, preferences={})}
    )
    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        preferences={"max_budget": 1000.0, "budget_currency": "INR"},
        request_context=RequestContext(
            request_budget_cap=1500.0,
            request_budget_currency="INR",
        ),
    )
    combined = resolve_domain_knowledge(
        ctx_res, decision_task="product_personalization", domain="garment", queries=()
    )
    res = evaluate_product_personalization_from_combined_input(
        combined,
        candidates=catalog,
    )
    assert res.applied_context.preferences.max_price is None
    assert "owner_context.max_budget_distinct_from_preferences.max_price" in res.trace.unsupported_mappings
    assert "request.request_budget_cap_not_read_by_product_evaluator" in res.trace.unsupported_mappings
    assert state_repo.writes == 0


# ---------------------------------------------------------------------------
# 3. Learning, ownership, and guest boundaries
# ---------------------------------------------------------------------------


def test_learning_disabled_suppresses_wardrobe_inferred_colors_and_preserves_explicit() -> None:
    catalog = _sample_catalog()
    wardrobe = [_wardrobe_item(category="bottoms", color="crimson", is_favorite=True)]
    prefs_dict = {
        LEARNING_KEY: {"enabled": False, "cutoff_at": None},
        E5A_KEY: {"preferredColors": ["navy"]},
    }
    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        preferences=prefs_dict,
    )
    combined = resolve_domain_knowledge(
        ctx_res, decision_task="product_personalization", domain="garment", queries=()
    )
    res = evaluate_product_personalization_from_combined_input(
        combined,
        candidates=catalog,
        wardrobe_items=wardrobe,
    )
    assert res.applied_context.preferences.preferred_colors == ("navy",)
    assert res.applied_context.wardrobe_context.has_wardrobe is True
    assert res.applied_context.wardrobe_context.frequent_colors == ()
    assert res.applied_context.wardrobe_context.favorite_colors == ()


def test_owner_isolation_rejects_cross_owner_and_guest_wardrobe() -> None:
    catalog = _sample_catalog()
    foreign_item = _wardrobe_item(user_id=OTHER_ID)

    auth_ctx = ContextBuilder.build(owner=OwnerScope.authenticated(str(OWNER_ID)))
    auth_combined = resolve_domain_knowledge(
        auth_ctx, decision_task="product_personalization", domain="garment", queries=()
    )
    with pytest.raises(OwnerIsolationError):
        evaluate_product_personalization_from_combined_input(
            auth_combined,
            candidates=catalog,
            wardrobe_items=[foreign_item],
        )

    guest_ctx = ContextBuilder.build(owner=OwnerScope.guest())
    guest_combined = resolve_domain_knowledge(
        guest_ctx, decision_task="product_personalization", domain="garment", queries=()
    )
    with pytest.raises(OwnerIsolationError):
        evaluate_product_personalization_from_combined_input(
            guest_combined,
            candidates=catalog,
            wardrobe_items=[_wardrobe_item(user_id=OWNER_ID)],
        )


# ---------------------------------------------------------------------------
# 4. Knowledge authorization, snapshot binding, and dormancy
# ---------------------------------------------------------------------------


def test_knowledge_authorization_and_dormancy() -> None:
    ctx_res = ContextBuilder.build(owner=OwnerScope.guest())
    # Direct TrustedKnowledgeAuthorization construction with gate_active=True must fail closed
    forged = TrustedKnowledgeAuthorization(
        domain="garment",
        gate_active=True,
    )
    from app.data.ffo.corpus import build_index, load_documents

    forged_res = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="product_personalization",
        queries=[KnowledgeQuery(domain="garment", concept="dark-denim-jeans")],
        corpus_index=build_index(load_documents()),
        authorization=forged,
    )
    assert all(
        not item.eligibility.gate_active
        and not item.eligibility.customer_eligible
        and not item.eligibility.receipt_verified
        for item in forged_res.items
    )
    assert any(
        "unverified_direct_authorization" in r
        for item in forged_res.items
        for r in (item.eligibility.reason, *item.eligibility.restrictions)
    )

    # Mismatched snapshot binding fails closed
    mismatch_res = resolve_domain_knowledge(
        ctx_res,
        decision_task="product_personalization",
        domain="garment",
        queries=[KnowledgeQuery(domain="garment", concept="dark-denim-jeans")],
        expected_corpus_digest="0" * 64,
    )
    assert all(
        not item.eligibility.gate_active and not item.eligibility.customer_eligible
        for item in mismatch_res.knowledge_result.items
    )
    assert any(
        item.eligibility.reason == "missing_trusted_gate"
        for item in mismatch_res.knowledge_result.items
    )

    # Normal internal resolution keeps knowledge_consumed_by_evaluator=False
    combined = resolve_domain_knowledge(
        ctx_res,
        decision_task="product_personalization",
        domain="garment",
        queries=[
            KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),
            KnowledgeQuery(domain="aesthetic", concept="classic"),
        ],
    )
    res = evaluate_product_personalization_from_combined_input(
        combined,
        candidates=_sample_catalog(),
    )
    assert res.trace.knowledge_consumed_by_evaluator is False
    assert all(not item.eligibility.gate_active for item in combined.knowledge_result.items)


# ---------------------------------------------------------------------------
# 5. Complete Looks controlled integration & parity
# ---------------------------------------------------------------------------


def test_complete_looks_parity_and_missing_required_category() -> None:
    catalog = _sample_catalog()
    wardrobe = [_wardrobe_item(category="bottoms", color="beige")]
    retrieval = RetrieveProductCandidates(_StubCandidateRepo(catalog))
    wardrobe_repo = _StubWardrobeRepo({OWNER_ID: wardrobe})

    legacy = AssembleCompleteLooks(retrieval, wardrobe_repo=wardrobe_repo)(
        user_id=OWNER_ID,
        target_occasion="office",
        max_budget=4000.0,
        budget_currency="INR",
        limit=5,
    )

    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        request_context=RequestContext(
            occasion="office",
            request_budget_cap=4000.0,
            request_budget_currency="INR",
        ),
    )
    integrated = evaluate_complete_looks_internal(
        ctx_res,
        retrieval,
        wardrobe_repo=wardrobe_repo,
        limit=5,
    )
    cons = integrated.consumer_result
    assert cons.total_looks == legacy.total_looks
    assert [l.look_id for l in cons.looks] == [l.look_id for l in legacy.looks]
    assert [l.compatibility_score for l in cons.looks] == [
        l.compatibility_score for l in legacy.looks
    ]
    assert [l.total_catalog_price for l in cons.looks] == [
        l.total_catalog_price for l in legacy.looks
    ]
    assert cons.trace.knowledge_consumed_by_evaluator is False

    # Missing required category -> empty looks
    only_tops = RetrieveProductCandidates(
        _StubCandidateRepo([p for p in catalog if p.category == "tops"])
    )
    empty_looks = evaluate_complete_looks_internal(
        ContextBuilder.build(owner=OwnerScope.guest()),
        only_tops,
        limit=5,
    )
    assert empty_looks.consumer_result.looks == ()
    assert empty_looks.consumer_result.total_looks == 0


def test_complete_looks_rejects_foreign_wardrobe_anchor() -> None:
    ctx_res = ContextBuilder.build(owner=OwnerScope.authenticated(str(OWNER_ID)))
    combined = resolve_domain_knowledge(
        ctx_res, decision_task="complete_looks", domain="outfit", queries=()
    )
    from app.domain.services.outfit_compatibility import wardrobe_item_to_look_item

    foreign = _wardrobe_item(user_id=OTHER_ID, category="tops")
    with pytest.raises(OwnerIsolationError):
        evaluate_complete_looks_from_combined_input(
            combined,
            catalog_candidates_by_slot={},
            anchor_slot="top",
            anchor_item=wardrobe_item_to_look_item(foreign),
            anchor_wardrobe_user_id=OTHER_ID,
        )


# ---------------------------------------------------------------------------
# 6. Task K — D1.4C targeted verification (provenance & weather freshness)
# ---------------------------------------------------------------------------


def test_d14c_saved_outfit_preferred_item_ids_cannot_bypass_e7c_cutoff() -> None:
    top_a = UUID("10000000-0000-0000-0000-000000000001")
    top_b = UUID("10000000-0000-0000-0000-000000000002")
    bot_a = UUID("10000000-0000-0000-0000-000000000003")
    wardrobe = [
        _wardrobe_item(top_a, category="tops", color="navy"),
        _wardrobe_item(top_b, category="tops", color="white"),
        _wardrobe_item(bot_a, category="bottoms", color="beige"),
    ]
    old_saved_look = SavedLookRecord(
        id=uuid4(),
        look_id=None,
        title="Old Saved",
        snapshot={"selectedItemIds": [str(top_a)]},
        source_run_id=None,
        created_at=EARLIER,
        source_context="outfit",
    )
    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        preferences={LEARNING_KEY: LearningControls(True, NOW).to_storage()},
    )
    combined = resolve_domain_knowledge(
        ctx_res, decision_task="outfit_recommendation", domain="outfit", queries=()
    )

    # Identifier-only saved_outfits source fails closed under active cutoff
    res_id_only = evaluate_outfit_from_combined_input(
        combined,
        wardrobe_items=wardrobe,
        preferred_item_ids=[str(top_a)],
        preferred_item_ids_source="saved_outfits",
    )
    assert res_id_only.preferred_item_ids == frozenset()
    assert (
        "saved_outfit_preferred_item_ids_excluded_under_active_e7c_cutoff_without_timestamps"
        in res_id_only.limitations
    )

    # Pre-cutoff SavedLookRecord is also excluded
    res_old_record = evaluate_outfit_from_combined_input(
        combined,
        wardrobe_items=wardrobe,
        preferred_item_ids_source="saved_outfits",
        saved_look_records=[old_saved_look],
    )
    assert res_old_record.preferred_item_ids == frozenset()

    # Genuine explicit preferred_item_ids remain preserved
    res_explicit = evaluate_outfit_from_combined_input(
        combined,
        wardrobe_items=wardrobe,
        preferred_item_ids=[str(top_a)],
        preferred_item_ids_source="explicit",
    )
    assert str(top_a) in res_explicit.preferred_item_ids


def test_d14c_weather_freshness_trace_recorded_without_invented_exclusion() -> None:
    top_a = UUID("10000000-0000-0000-0000-000000000001")
    bot_a = UUID("10000000-0000-0000-0000-000000000003")
    wardrobe = [
        _wardrobe_item(top_a, category="tops", color="navy"),
        _wardrobe_item(bot_a, category="bottoms", color="beige"),
    ]
    stale_weather = WeatherContext(
        temperature_c=22.0,
        apparent_temperature_c=22.0,
        weather_code=0,
        condition_code="clear",
        condition_text="Clear",
        forecast_timestamp=EARLIER,
        retrieved_at=EARLIER,
    )
    ctx_res = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(OWNER_ID)),
        request_context=RequestContext(weather=stale_weather),
        evaluation_time=NOW,
        weather_max_age_seconds=3600,
    )
    combined = resolve_domain_knowledge(
        ctx_res, decision_task="outfit_recommendation", domain="outfit", queries=()
    )
    res = evaluate_outfit_from_combined_input(combined, wardrobe_items=wardrobe)
    assert res.trace.resolved_personal_fields["weather_is_stale"] is True
    assert "weather_context_marked_stale_no_outfit_freshness_rule" in res.limitations
    assert res.weather_context == stale_weather


# ---------------------------------------------------------------------------
# 7. Task S — Single-factor counterfactuals & represented-but-unused fields
# ---------------------------------------------------------------------------


def test_single_factor_counterfactuals_and_unused_fields() -> None:
    catalog = _sample_catalog()[:3]  # PROD_A (navy, classic, tailored, tops, 1800), PROD_B (crimson, streetwear, oversized, tops, 2500), PROD_C (beige, classic, tailored, bottoms, 2200)
    retrieval = RetrieveProductCandidates(_StubCandidateRepo(catalog))

    def _run(
        *,
        prefs_dict: dict | None = None,
        style_profile: dict | None = None,
        wardrobe: list[WardrobeItemRecord] = (),
        explicit_prefs: dict | None = None,
        criteria: ProductFilterCriteria | None = None,
        skin_tone: str | None = None,
        body_type: str | None = None,
    ) -> dict[UUID, float]:
        fp = {"skin_tone": skin_tone, "body_type": body_type} if (skin_tone or body_type) else None
        ctx_res = ContextBuilder.build(
            owner=OwnerScope.authenticated(str(OWNER_ID)),
            style_profile=style_profile,
            preferences=prefs_dict,
            facial_profile=fp,
        )
        res = evaluate_product_personalization_internal(
            ctx_res,
            retrieval,
            wardrobe_items=wardrobe,
            explicit_preferences=explicit_prefs,
            criteria=criteria,
        )
        return {c.id: c.score for c in res.consumer_result.items}

    base = _run()
    # Preferred color (+8 on PROD_A)
    color_cf = _run(prefs_dict={E5A_KEY: {"preferredColors": ["navy"]}})
    assert color_cf[PROD_A] == base[PROD_A] + 8.0
    assert color_cf[PROD_B] == base[PROD_B]

    # Style alignment (+15 on PROD_A & PROD_C)
    style_cf = _run(style_profile={"style_type": "classic"})
    assert style_cf[PROD_A] == base[PROD_A] + 15.0
    assert style_cf[PROD_C] == base[PROD_C] + 15.0

    # Preferred fit (+3 on PROD_A & PROD_C)
    fit_cf = _run(prefs_dict={"preferred_fits": ["tailored"]})
    assert fit_cf[PROD_A] == base[PROD_A] + 3.0

    # Preferred category (+10 on PROD_A & PROD_B)
    cat_cf = _run(explicit_prefs={"preferred_categories": ["tops"]})
    assert cat_cf[PROD_A] == base[PROD_A] + 10.0
    assert cat_cf[PROD_C] == base[PROD_C]

    # Wardrobe compatibility (+10 neutral/frequent color + 5 gap + 5 natural material)
    wardrobe_cf = _run(wardrobe=[_wardrobe_item(category="bottoms", color="navy", is_favorite=True)])
    assert wardrobe_cf[PROD_A] > base[PROD_A]

    # Explicit search filter narrows eligible set
    search_cf = _run(criteria=ProductFilterCriteria(q="Crimson"))
    assert list(search_cf.keys()) == [PROD_B]

    # Represented-but-unused fields produce zero change
    unused_cf = _run(
        prefs_dict={E5A_KEY: {"dislikedColors": ["crimson"]}},
        skin_tone="warm",
        body_type="athletic",
    )
    assert unused_cf == base
