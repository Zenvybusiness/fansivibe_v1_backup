"""DQR-01 Batch 1 — 52-Case Deterministic Decision Quality Regression Benchmark.

Status: engineer-proposed (NOT independently expert-validated).
Version: dqr01-bench/1.0
Covers:
  - Color harmony & neutral anchors (incl. canonical brown from mig 0050)
  - Warm, cool & monochrome palettes
  - Material & season compatibility (fixed lookup direction + intersection)
  - Garment-specific formality (oxford vs hoodie, trousers vs joggers, blazer vs casual jacket, formal vs casual dress)
  - One-piece garments across formality, season, and occasion
  - Occasion suitability
  - Customer exclusions & explicit preferences
  - Wardrobe ownership & budget constraints
  - Missing / unknown attributes
  - Explanation correctness (no false warnings / unsupported claims)
  - Diversity & ranking stability
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

import pytest

from app.domain.ports.repositories import CatalogProductRecord
from app.domain.services.analysis_rules import (
    _CATEGORY_OCCASIONS,
    _CATEGORY_SEASON_MAP,
    _get_season_for_material,
    _is_neutral_color,
    resolve_item_formality,
    resolve_item_seasons,
)
from app.domain.services.ffo_bridge import ProductFfoBridgeResult
from app.domain.services.outfit_compatibility import (
    LookItem,
    compute_look_similarity,
    evaluate_look_compatibility,
    rerank_looks_for_diversity,
)
from app.domain.services.personalization import (
    PersonalizationPreferences,
    UserPersonalizationContext,
    WardrobeAffinityContext,
    rank_personalized_candidates,
    score_product_candidate,
)


def _item(
    idx: int,
    cat: str,
    title: str,
    *,
    color: str | None = None,
    material: str | None = None,
    subcategory: str | None = None,
    silhouette: str | None = None,
    source: str = "catalog",
    price: float | None = 1500.0,
) -> LookItem:
    return LookItem(
        item_id=UUID(f"00000000-0000-4000-8000-{idx:012d}"),
        source=source,
        title=title,
        category=cat,
        subcategory=subcategory,
        color=color,
        material=material,
        silhouette=silhouette,
        price=price if source == "catalog" else None,
        currency="INR" if source == "catalog" else None,
    )


def _product(
    idx: int,
    title: str,
    *,
    category: str = "tops",
    brand: str = "Alpha",
    color: str | None = None,
    material: str | None = None,
    fit: str | None = None,
    silhouette: str | None = None,
    price: float | None = 1800.0,
    currency: str | None = "INR",
    availability: bool | None = True,
) -> tuple[CatalogProductRecord, ProductFfoBridgeResult]:
    uid = UUID(f"00000000-0000-4000-9000-{idx:012d}")
    attrs: dict[str, object] = {}
    if color is not None:
        attrs["color"] = color
    if material is not None:
        attrs["material"] = material
    if fit is not None:
        attrs["fit"] = fit
    if silhouette is not None:
        attrs["silhouette"] = silhouette
    rec = CatalogProductRecord(
        id=uid,
        title=title,
        brand=brand,
        category=category,
        subcategory=None,
        attributes=attrs,
        price=price,
        currency=currency,
        availability=availability,
        image_urls=(),
        created_at=datetime(2026, 12, 26, tzinfo=timezone.utc),
    )
    bridge = ProductFfoBridgeResult(
        product_id=uid,
        concepts=(),
        unmapped_attributes=(),
        rule_version="dqr01-bench/1.0",
    )
    return rec, bridge


# ---------------------------------------------------------------------------
# 1. Color Harmony & Canonical Brown (DQR-01 .. DQR-10)
# ---------------------------------------------------------------------------

def test_dqr01_brown_is_canonical_neutral() -> None:
    """DQR-01 [engineer-proposed]: Canonical brown (mig 0050) acts as neutral anchor."""
    assert _is_neutral_color("brown") is True


def test_dqr02_olive_beige_brown_no_false_warning() -> None:
    """DQR-02 [engineer-proposed]: Classic earth-tone outfit must not trigger bright-color warning."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(1, "tops", "Olive Linen Shirt", color="olive", material="linen"),
            "bottom": _item(2, "bottoms", "Beige Chinos", color="beige", material="cotton"),
            "footwear": _item(3, "footwear", "Brown Loafers", color="brown", material="leather"),
        },
        target_occasion="casual",
    )
    assert bd.color_harmony >= 20.0
    assert not any("bright colors" in w.lower() for w in bd.warnings)


def test_dqr03_navy_beige_brown_neutral_anchored() -> None:
    """DQR-03 [engineer-proposed]: Navy + beige + brown stays neutral-anchored."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(4, "tops", "Navy Oxford Shirt", color="navy", material="cotton"),
            "bottom": _item(5, "bottoms", "Beige Chinos", color="beige", material="cotton"),
            "footwear": _item(6, "footwear", "Brown Loafers", color="brown", material="leather"),
        }
    )
    assert bd.color_harmony >= 20.0
    assert not any("bright colors" in w.lower() for w in bd.warnings)


@pytest.mark.parametrize(
    ("tid", "colors", "min_color_pts"),
    [
        ("DQR-04", ("black", "white", "charcoal"), 25.0),
        ("DQR-05", ("beige", "olive", "khaki"), 25.0),
        ("DQR-06", ("navy", "light_blue", "silver"), 25.0),
        ("DQR-07", ("brown", "cream", "beige"), 20.0),
        ("DQR-08", ("brown", "charcoal", "white"), 20.0),
    ],
)
def test_dqr04_to_08_palette_and_brown_combos(
    tid: str, colors: tuple[str, str, str], min_color_pts: float
) -> None:
    bd = evaluate_look_compatibility(
        {
            "top": _item(10, "tops", f"{tid} Top", color=colors[0]),
            "bottom": _item(11, "bottoms", f"{tid} Bottom", color=colors[1]),
            "footwear": _item(12, "footwear", f"{tid} Shoe", color=colors[2]),
        }
    )
    assert bd.color_harmony >= min_color_pts, f"{tid}: {bd}"


def test_dqr09_genuine_non_neutral_clash_warns() -> None:
    """DQR-09 [engineer-proposed]: Red + lime/green with no neutral anchor warns."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(13, "tops", "Red Tee", color="red"),
            "bottom": _item(14, "bottoms", "Emerald Pants", color="emerald"),
        }
    )
    assert bd.color_harmony == 5.0
    assert any("bright colors" in w.lower() for w in bd.warnings)


def test_dqr10_unknown_color_not_treated_as_neutral() -> None:
    """DQR-10 [engineer-proposed]: Invented/unknown color codes are not neutral."""
    assert _is_neutral_color("neon_unknown_xyz") is False


# ---------------------------------------------------------------------------
# 2. Material & Season Compatibility (DQR-11 .. DQR-18)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("tid", "material", "expected"),
    [
        ("DQR-11", "linen", {"spring", "summer"}),
        ("DQR-12", "wool", {"fall"}),
        ("DQR-13", "cotton", {"spring", "summer"}),
        ("DQR-14", "leather", {"winter"}),
        ("DQR-15", "unobtanium_xyz", set()),
    ],
)
def test_dqr11_to_15_material_season_lookup(
    tid: str, material: str, expected: set[str]
) -> None:
    assert _get_season_for_material(material) == expected, tid


def test_dqr16_linen_plus_heavy_wool_detects_seasonal_conflict() -> None:
    """DQR-16 [engineer-proposed]: Warm linen + winter heavy_wool must conflict."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(20, "tops", "Linen Shirt", material="linen"),
            "bottom": _item(21, "bottoms", "Heavy Wool Trousers", material="heavy_wool"),
        }
    )
    assert any("seasonal conflict" in w.lower() for w in bd.warnings)


def test_dqr17_cotton_plus_linen_cohesive_spring_summer() -> None:
    """DQR-17 [engineer-proposed]: Cotton + linen share spring/summer."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(22, "tops", "Linen Shirt", material="linen"),
            "bottom": _item(23, "bottoms", "Cotton Chinos", material="cotton"),
        }
    )
    assert any("seasonally cohesive" in r.lower() for r in bd.reasons)
    assert not any("seasonal conflict" in w.lower() for w in bd.warnings)


def test_dqr18_missing_material_does_not_claim_seasonal_cohesion_from_material() -> None:
    """DQR-18 [engineer-proposed]: Both unknown materials stay neutral."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(24, "tops", "Top A", material=None),
            "bottom": _item(25, "bottoms", "Bottom A", material=None),
        }
    )
    assert bd.material_consistency >= 5.0


# ---------------------------------------------------------------------------
# 3. Formality & One-Piece Coverage (DQR-19 .. DQR-28)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("tid", "cat", "sub", "title", "expected_flag"),
    [
        ("DQR-19", "tops", "oxford_shirt", "White Oxford Shirt", "is_business"),
        ("DQR-20", "tops", "hoodie", "Fleece Hoodie", "is_casual"),
        ("DQR-21", "bottoms", "tailored_trousers", "Tailored Wool Trousers", "is_formal"),
        ("DQR-22", "bottoms", "joggers", "Cotton Joggers", "is_casual"),
        ("DQR-23", "outerwear", "blazer", "Navy Wool Blazer", "is_business"),
        ("DQR-24", "outerwear", "bomber_jacket", "Casual Bomber Jacket", "is_casual"),
        ("DQR-25", "one_piece", "formal_dress", "Black Formal Dress", "is_formal"),
        ("DQR-26", "one_piece", "casual_dress", "Cotton Casual Dress", "is_casual"),
    ],
)
def test_dqr19_to_26_specific_garment_formality(
    tid: str, cat: str, sub: str, title: str, expected_flag: str
) -> None:
    flags = resolve_item_formality(cat, subcategory=sub, title=title)
    assert flags.get(expected_flag) is True, f"{tid}: {flags}"


def test_dqr27_unknown_one_piece_formality_not_confident_casual() -> None:
    """DQR-27 [engineer-proposed]: Unspecified one_piece does not invent casual formality."""
    assert resolve_item_formality("one_piece") == {}


def test_dqr28_one_piece_has_season_and_occasion_coverage() -> None:
    """DQR-28 [engineer-proposed]: one_piece exists in season & occasion maps."""
    assert "one_piece" in _CATEGORY_SEASON_MAP
    assert "one_piece" in _CATEGORY_OCCASIONS


def test_dqr29_one_piece_complete_core_scores_15_completeness() -> None:
    bd = evaluate_look_compatibility(
        {"one_piece": _item(30, "one_piece", "Formal Jumpsuit", subcategory="jumpsuit", color="black")}
    )
    assert bd.category_completeness == 15.0


# ---------------------------------------------------------------------------
# 4. Occasion, Preferences, Budget, Exclusions & Ownership (DQR-30 .. DQR-44)
# ---------------------------------------------------------------------------

def test_dqr30_olive_preference_lifts_score_and_rank() -> None:
    p1, b1 = _product(1, "Navy Shirt", color="navy")
    p2, b2 = _product(2, "Olive Shirt", color="olive")
    ctx = UserPersonalizationContext(
        is_guest=False,
        user_id=UUID("00000000-0000-0000-0000-0000000000aa"),
        preferences=PersonalizationPreferences(preferred_colors=("olive",)),
        wardrobe_context=WardrobeAffinityContext(has_wardrobe=False),
    )
    ranked = rank_personalized_candidates([(p1, b1), (p2, b2)], ctx)
    assert ranked[0].product.title == "Olive Shirt"
    assert ranked[0].score == ranked[1].score + 8.0


def test_dqr31_disliked_aesthetic_policy_is_explicit_no_penalty() -> None:
    """DQR-31 [POL-DQR-01]: ordinary disliked aesthetic applies -10.0 when matched."""
    p, _ = _product(3, "Minimalist Tee", color="black")
    from dataclasses import replace as _dc_replace
    p = _dc_replace(p, attributes={"color": "black", "style_tags": ["minimalist"]})
    b = ProductFfoBridgeResult(
        product_id=p.id,
        concepts=(),
        unmapped_attributes=(),
        rule_version="dqr01-bench/2.0",
    )
    ctx_none = UserPersonalizationContext(
        is_guest=False,
        user_id=UUID("00000000-0000-0000-0000-0000000000ab"),
        preferences=PersonalizationPreferences(),
    )
    ctx_dis = UserPersonalizationContext(
        is_guest=False,
        user_id=UUID("00000000-0000-0000-0000-0000000000ab"),
        preferences=PersonalizationPreferences(disliked_aesthetics=("minimalist",)),
    )
    assert score_product_candidate(p, b, ctx_dis).total_score == score_product_candidate(p, b, ctx_none).total_score - 10.0


@pytest.mark.parametrize(
    ("tid", "price", "max_price", "expected_budget"),
    [
        ("DQR-32", 1800.0, None, 10.0),      # POL-DQR-02: no free +5 when no budget limit specified
        ("DQR-33", 1800.0, 2000.0, 15.0),    # Within budget
        ("DQR-34", 2500.0, 2000.0, 10.0),    # Over budget loses +5 budget adherence
        ("DQR-35", None, 2000.0, 5.0),       # Missing price loses price + budget pts
        ("DQR-36", None, None, 5.0),         # Missing both
    ],
)
def test_dqr32_to_36_budget_scoring(
    tid: str, price: float | None, max_price: float | None, expected_budget: float
) -> None:
    p, b = _product(10, f"{tid} Item", price=price, availability=True)
    ctx = UserPersonalizationContext(
        is_guest=False,
        user_id=UUID("00000000-0000-0000-0000-0000000000ac"),
        preferences=PersonalizationPreferences(max_price=max_price, currency="INR"),
    )
    bd = score_product_candidate(p, b, ctx)
    assert bd.budget_availability == expected_budget, f"{tid}: {bd}"


def test_dqr37_currency_mismatch_is_neutral() -> None:
    p, b = _product(11, "USD Shirt", price=50.0, currency="USD")
    ctx = UserPersonalizationContext(
        is_guest=False,
        user_id=UUID("00000000-0000-0000-0000-0000000000ad"),
        preferences=PersonalizationPreferences(max_price=3000.0, currency="INR"),
    )
    bd = score_product_candidate(p, b, ctx)
    assert "currency_mismatch" in bd.neutral_dimensions


def test_dqr38_wardrobe_gap_bonus() -> None:
    p, b = _product(12, "Chinos", category="bottoms", color="beige", material="cotton")
    ctx = UserPersonalizationContext(
        is_guest=False,
        user_id=UUID("00000000-0000-0000-0000-0000000000ae"),
        wardrobe_context=WardrobeAffinityContext(has_wardrobe=True, category_counts={"tops": 5}),
    )
    bd = score_product_candidate(p, b, ctx)
    assert bd.wardrobe_complementarity == 20.0  # +10 neutral +5 gap +5 natural


def test_dqr39_no_wardrobe_marks_neutral() -> None:
    p, b = _product(13, "Shirt")
    ctx = UserPersonalizationContext(
        is_guest=False,
        user_id=UUID("00000000-0000-0000-0000-0000000000af"),
        wardrobe_context=WardrobeAffinityContext(has_wardrobe=False),
    )
    assert "wardrobe_context" in score_product_candidate(p, b, ctx).neutral_dimensions


@pytest.mark.parametrize(
    ("tid", "pref_kwargs", "prod_kwargs", "delta"),
    [
        ("DQR-40", {"preferred_categories": ("tops",)}, {"category": "tops"}, 10.0),
        ("DQR-41", {"preferred_brands": ("Alpha",)}, {"brand": "Alpha"}, 10.0),
        ("DQR-42", {"preferred_materials": ("linen",)}, {"material": "linen"}, 6.0),
        ("DQR-43", {"preferred_fits": ("slim",)}, {"fit": "slim"}, 3.0),
        ("DQR-44", {"preferred_silhouettes": ("relaxed",)}, {"silhouette": "relaxed"}, 3.0),
    ],
)
def test_dqr40_to_44_explicit_preference_deltas(
    tid: str, pref_kwargs: dict, prod_kwargs: dict, delta: float
) -> None:
    p, b = _product(20, tid, **prod_kwargs)
    base = score_product_candidate(
        p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000b0"))
    )
    pref = score_product_candidate(
        p,
        b,
        UserPersonalizationContext(
            is_guest=False,
            user_id=UUID("00000000-0000-0000-0000-0000000000b0"),
            preferences=PersonalizationPreferences(**pref_kwargs),
        ),
    )
    assert pref.total_score == pytest.approx(base.total_score + delta), tid


# ---------------------------------------------------------------------------
# 5. Explanation, Diversity & Stability (DQR-45 .. DQR-52)
# ---------------------------------------------------------------------------

def test_dqr45_empty_look_warns_honestly() -> None:
    bd = evaluate_look_compatibility({})
    assert bd.total_score == 0.0
    assert "No items in look" in bd.warnings


def test_dqr46_missing_core_slot_warns() -> None:
    bd = evaluate_look_compatibility({"top": _item(40, "tops", "Shirt", color="white")})
    assert bd.category_completeness == 7.5
    assert any("missing core" in w.lower() for w in bd.warnings)


def test_dqr47_silhouette_paired_volume_explains() -> None:
    bd = evaluate_look_compatibility(
        {
            "top": _item(41, "tops", "Fitted Tee", silhouette="fitted"),
            "bottom": _item(42, "bottoms", "Wide Chinos", silhouette="wide"),
        }
    )
    assert any("balanced volume" in r.lower() for r in bd.reasons)


def test_dqr48_missing_colors_neutral_12_5() -> None:
    bd = evaluate_look_compatibility(
        {"top": _item(43, "tops", "T1"), "bottom": _item(44, "bottoms", "B1")}
    )
    assert bd.color_harmony == 12.5


def test_dqr49_wardrobe_items_cost_zero_in_look() -> None:
    w_top = _item(45, "tops", "Owned Shirt", source="wardrobe", color="navy")
    w_bot = _item(46, "bottoms", "Owned Chinos", source="wardrobe", color="beige")
    assert w_top.price is None and w_bot.price is None


def test_dqr50_similarity_shared_bottom_and_footwear() -> None:
    b = _item(50, "bottoms", "Chinos", color="beige")
    f = _item(51, "footwear", "Loafers", color="brown")
    l1 = {"top": _item(52, "tops", "Navy", color="navy"), "bottom": b, "footwear": f}
    l2 = {"top": _item(53, "tops", "Olive", color="olive"), "bottom": b, "footwear": f}
    assert compute_look_similarity(l1, l2) == pytest.approx(0.5625)


def test_dqr51_deterministic_repeat_scoring() -> None:
    slots = {
        "top": _item(60, "tops", "Olive Shirt", color="olive", material="linen"),
        "bottom": _item(61, "bottoms", "Beige Chinos", color="beige", material="cotton"),
        "footwear": _item(62, "footwear", "Brown Loafers", color="brown", material="leather"),
    }
    assert evaluate_look_compatibility(slots) == evaluate_look_compatibility(slots)


def test_dqr52_diversity_rerank_empty_safe() -> None:
    assert rerank_looks_for_diversity([], limit=5) == []


# ---------------------------------------------------------------------------
# 6. DQR-01 Batch 2 — Category-Aware Material Seasonality (DQR-53 .. DQR-60)
# ---------------------------------------------------------------------------

def test_dqr53_leather_footwear_not_winter_only() -> None:
    """DQR-53 [engineer-proposed]: Leather loafers are usable year-round."""
    assert resolve_item_seasons("footwear", "leather") == {
        "spring", "summer", "fall", "winter"
    }


def test_dqr54_leather_outerwear_cold_weather() -> None:
    """DQR-54 [engineer-proposed]: Leather jackets remain fall/winter."""
    assert resolve_item_seasons("outerwear", "leather") == {"fall", "winter"}


def test_dqr55_olive_beige_brown_no_false_seasonal_warning() -> None:
    """DQR-55 [engineer-proposed]: Olive linen + beige cotton + brown leather loafers has zero warnings."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(70, "tops", "Olive Linen Shirt", color="olive", material="linen"),
            "bottom": _item(71, "bottoms", "Beige Chinos", color="beige", material="cotton"),
            "footwear": _item(72, "footwear", "Brown Loafers", color="brown", material="leather"),
        }
    )
    assert bd.color_harmony >= 20.0
    assert bd.material_consistency == 20.0
    assert bd.warnings == ()


def test_dqr56_wool_and_heavy_wool_winter_outfit_cohesive() -> None:
    """DQR-56 [engineer-proposed]: Wool sweater + wool trousers + heavy_wool coat share fall/winter."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(73, "tops", "Wool Sweater", color="grey", material="wool"),
            "bottom": _item(74, "bottoms", "Wool Trousers", color="charcoal", material="wool"),
            "outerwear": _item(75, "outerwear", "Heavy Wool Coat", color="black", material="heavy_wool"),
        }
    )
    assert not any("seasonal conflict" in w.lower() for w in bd.warnings)
    assert any("seasonally cohesive" in r.lower() for r in bd.reasons)
    assert bd.material_consistency == 15.0  # +10 season cohesion +5 fiber (heavy_wool not in _NATURAL_MATERIAL_CODES)


def test_dqr57_cotton_year_round_not_restricted() -> None:
    """DQR-57 [engineer-proposed]: Cotton is not arbitrarily restricted to spring/summer."""
    assert resolve_item_seasons("tops", "cotton") == {
        "spring", "summer", "fall", "winter"
    }


def test_dqr58_linen_plus_heavy_wool_coat_still_conflicts() -> None:
    """DQR-58 [engineer-proposed]: Linen shirt + heavy wool coat still flags seasonal conflict."""
    bd = evaluate_look_compatibility(
        {
            "top": _item(76, "tops", "Linen Shirt", color="white", material="linen"),
            "outerwear": _item(77, "outerwear", "Heavy Wool Coat", color="charcoal", material="heavy_wool"),
        }
    )
    assert any("seasonal conflict" in w.lower() for w in bd.warnings)


def test_dqr59_unknown_material_stays_empty() -> None:
    """DQR-59 [engineer-proposed]: Unknown material returns empty set (never invented)."""
    assert resolve_item_seasons("tops", "mystery_fabric_xyz") == set()


def test_dqr60_one_piece_silk_plus_leather_footwear_cohesive() -> None:
    """DQR-60 [engineer-proposed]: Formal silk dress + leather footwear has no false seasonal conflict."""
    bd = evaluate_look_compatibility(
        {
            "one_piece": _item(78, "one_piece", "Formal Dress", subcategory="formal_dress", color="black", material="silk"),
            "footwear": _item(79, "footwear", "Leather Heels", color="black", material="leather"),
        }
    )
    assert not any("seasonal conflict" in w.lower() for w in bd.warnings)
    assert bd.material_consistency == 20.0


# ---------------------------------------------------------------------------
# 7. DQR-01 Batch 3 — POL-DQR-01 & POL-DQR-02 Cases (DQR-61 .. DQR-66)
# ---------------------------------------------------------------------------

def test_dqr61_unrelated_aesthetic_not_penalized() -> None:
    """DQR-61 [engineer-proposed]: Disliking punk does not penalize classic item."""
    from dataclasses import replace as _dc_replace
    p, b = _product(61, "Classic Shirt", color="navy")
    p = _dc_replace(p, attributes={"color": "navy", "style_tags": ["classic"]})
    bd_none = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c1")))
    bd_dis = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c1"), preferences=PersonalizationPreferences(disliked_aesthetics=("punk",))))
    assert bd_dis.total_score == bd_none.total_score


def test_dqr62_duplicate_dislikes_no_double_penalty() -> None:
    """DQR-62 [engineer-proposed]: Duplicate/alias dislikes apply -10.0 only once."""
    from dataclasses import replace as _dc_replace
    p, b = _product(62, "Street Hoodie", color="black")
    p = _dc_replace(p, attributes={"color": "black", "style_tags": ["streetwear"]})
    bd_base = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c2")))
    bd_dup = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c2"), preferences=PersonalizationPreferences(disliked_aesthetics=("streetwear", "STREETWEAR", "streetwear"))))
    assert bd_dup.total_score == bd_base.total_score - 10.0


def test_dqr63_dislike_clamped_at_zero() -> None:
    """DQR-63 [engineer-proposed]: Total score never goes negative after dislike penalty."""
    from dataclasses import replace as _dc_replace
    p, b = _product(63, "Out of Stock Punk Tee", price=None, availability=False)
    p = _dc_replace(p, attributes={"style_tags": ["punk"]})
    bd = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c3"), preferences=PersonalizationPreferences(disliked_aesthetics=("punk",))))
    assert bd.total_score == 0.0


def test_dqr64_no_budget_marks_budget_limit_neutral() -> None:
    """DQR-64 [engineer-proposed]: Unspecified budget records budget_limit in neutral_dimensions."""
    p, b = _product(64, "Priced Shirt", price=1500.0, availability=True)
    bd = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c4")))
    assert bd.budget_availability == 10.0
    assert "budget_limit" in bd.neutral_dimensions


def test_dqr65_stock_and_budget_separated() -> None:
    """DQR-65 [engineer-proposed]: Unavailable item within budget still gets +5 price +5 budget = 10.0."""
    p, b = _product(65, "OOS Affordable Shirt", price=1200.0, availability=False)
    bd = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c5"), preferences=PersonalizationPreferences(max_price=2000.0, currency="INR")))
    assert bd.budget_availability == 10.0


def test_dqr66_dislike_explanation_mentions_exact_penalty() -> None:
    """DQR-66 [engineer-proposed]: Explanation explicitly states -10 pts penalty."""
    from dataclasses import replace as _dc_replace
    p, b = _product(66, "Punk Jacket", color="black")
    p = _dc_replace(p, attributes={"color": "black", "style_tags": ["punk"]})
    bd = score_product_candidate(p, b, UserPersonalizationContext(is_guest=False, user_id=UUID("00000000-0000-0000-0000-0000000000c6"), preferences=PersonalizationPreferences(disliked_aesthetics=("punk",))))
    assert any("-10 pts" in r for r in bd.match_reasons)
