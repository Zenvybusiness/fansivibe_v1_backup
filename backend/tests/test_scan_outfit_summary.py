from app.application.scan_outfit_summary import scan_outfit_summary


def test_incomplete_or_uncertain_scan_has_no_score():
    assert scan_outfit_summary({"needs_review": False, "candidates": []})["status"] == "insufficient_evidence"
    assert scan_outfit_summary({"needs_review": True, "candidates": [
        {"category": "tops", "color": "black", "needs_review": False},
        {"category": "bottoms", "color": "white", "needs_review": False},
    ]})["status"] == "insufficient_evidence"


def test_complete_observations_use_existing_rules_without_occasion_or_fit_claims():
    result = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "tops", "color": "black", "needs_review": False},
        {"category": "bottoms", "color": "white", "needs_review": False},
    ]})
    assert result["source"] == "complete_look_rules"
    assert 0 <= result["points"] <= 100
    assert result["reasons"]
    assert set(result["dimensions"]) == {"colour"}
    assert "occasion" not in result["dimensions"]


def test_uncertain_candidates_do_not_supply_missing_slots():
    result = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "tops", "color": "black", "needs_review": False},
        {"category": "bottoms", "color": "white", "needs_review": True},
    ]})
    assert "points" not in result


def test_color_aliases_normalize_before_compatibility_scoring():
    result = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "tops", "color": "white", "material": "cotton", "needs_review": False},
        {"category": "outerwear", "color": "dark blue", "material": "denim", "needs_review": False},
        {"category": "bottoms", "color": "dark blue", "material": "denim", "needs_review": False},
    ]})
    assert result["status"] == "rule_based"
    assert result["dimensions"]["colour"] >= 20.0
    assert "Try a neutral colour with one of the contrasting pieces." not in result["improvements"]


def test_unrecognized_color_does_not_trigger_false_clash_score():
    result = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "tops", "color": "emerald", "needs_review": False},
        {"category": "bottoms", "color": "emerald", "needs_review": False},
    ]})
    assert result["status"] == "insufficient_evidence"
    assert "points" not in result


def test_one_piece_dress_alone_uses_neutral_colour_and_no_fabricated_slots():
    result = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "one_piece", "subcategory": "dress", "color": "black", "material": "cotton", "needs_review": False},
    ]})
    assert result["status"] == "rule_based"
    assert result["source"] == "complete_look_rules"
    assert "Complete one-piece foundation" in result["reasons"]
    assert "Complete top and bottom foundation" not in result["reasons"]
    assert result["dimensions"]["colour"] == 12.5


def test_one_piece_jumpsuit_alone_supported():
    result = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "one_piece", "subcategory": "jumpsuit", "color": "navy", "needs_review": False},
    ]})
    assert result["status"] == "rule_based"
    assert "Complete one-piece foundation" in result["reasons"]


def test_one_piece_dress_with_jacket_evaluates_colour_and_layer():
    result = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "one_piece", "subcategory": "dress", "color": "black", "needs_review": False},
        {"category": "outerwear", "subcategory": "jacket", "color": "beige", "needs_review": False},
    ]})
    assert result["status"] == "rule_based"
    assert "Complete one-piece foundation" in result["reasons"]
    assert "Layered outerwear included" in result["reasons"]
    assert result["dimensions"]["colour"] >= 20.0


def test_one_piece_with_accessories_scored_once():
    single = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "one_piece", "subcategory": "romper", "color": "white", "needs_review": False},
        {"category": "accessories", "subcategory": "belt", "color": "brown", "needs_review": False},
    ]})
    duplicated = scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "one_piece", "subcategory": "romper", "color": "white", "needs_review": False},
        {"category": "one_piece", "subcategory": "romper", "color": "white", "needs_review": False},
        {"category": "accessories", "subcategory": "belt", "color": "brown", "needs_review": False},
    ]})
    assert single["status"] == "rule_based"
    assert "Finishing accessory included" in single["reasons"]
    assert duplicated["points"] == single["points"]


def test_unknown_category_and_low_confidence_one_piece_withhold_score():
    assert scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "cape", "color": "black", "needs_review": False},
    ]})["status"] == "insufficient_evidence"
    assert scan_outfit_summary({"needs_review": False, "candidates": [
        {"category": "one_piece", "subcategory": "dress", "color": "black", "needs_review": True},
    ]})["status"] == "insufficient_evidence"
