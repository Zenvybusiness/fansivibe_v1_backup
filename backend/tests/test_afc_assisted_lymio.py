"""Focused acceptance test for genuine founder-supplied Lymio Polo T-Shirt (B0DP7PQX5Y)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.acquisition_service import (
    parse_amazon_product_text,
    prepare_assisted_amazon_draft,
)

LYMIO_URL = "https://www.amazon.in/dp/B0DP7PQX5Y"
LYMIO_RAW_TEXT = """Brand: Lymio

About this item:

- Men T-Shirt || T-Shirt for Men || Polo T Shirt || T-Shirt (Pack of 2)
- Regular fit for a comfortable and relaxed feel
- Stylish | Casual
- Classic design with collarneck
- Perfect for casual wear or sports activities

Additional information:

Manufacturer: J B Fashion, J B fashion_Surat-395004
Packer: J B Fashion_Surat-395004
Importer: J B Fashion_Surat-395004
Item weight: 300 g
Dimensions: 28 x 24 x 1 centimeters
Net quantity: 1 Count
Generic name: T-Shirt

Style:

Colour: Beige
Fitting type: Regular Fit
Style name: Single
Neck style: Collared Neck
Sleeve type: Half Sleeve
Shirt form type: Polo Shirt
Collar style: Polo Collar
Pattern: Solid
Top style: Polo, Half Sleeve, Regular Fit, Pullover
Season: All
Apparel closure type: Button
Cuff style: No Cuff
Apparel occasion and lifestyle: Casual

Item details:

Brand name: Lymio
Model name: POLO 40 to 43
Style number: POLO 40 to 43
Unit count: 1 Count
Country of origin: India
Number of items: 1
Age range: Adult
Item type name: T-Shirt
Manufacturer part number: Polo-43-Chiku-M

Best sellers rank:

385 in Clothing & Accessories.
9 in Men's Polos.

Customer rating: 3.6 out of 5.
Review count: 2,031."""


def test_lymio_raw_text_parsing_and_non_fabrication() -> None:
    parsed = parse_amazon_product_text(LYMIO_RAW_TEXT, source_url=LYMIO_URL)
    f = parsed["fields"]

    assert f["asin"] == "B0DP7PQX5Y"
    assert f["brand"] == "Lymio"
    assert f["manufacturer"] == "J B Fashion, J B fashion_Surat-395004"
    assert f["model_name"] == "POLO 40 to 43"
    assert f["style_number"] == "POLO 40 to 43"
    assert f["manufacturer_part_number"] == "Polo-43-Chiku-M"
    assert f["country_of_origin"] == "India"
    assert f["gender"] == "Men"
    assert f["primary_category"] == "Clothing"
    assert f["primary_subcategory"] == "T-shirts and polos"
    assert f["color"] == "Beige"
    assert f["fit"] == "Regular Fit"
    assert f["neck_style"] == "Collared Neck"
    assert f["collar_style"] == "Polo Collar"
    assert f["sleeve_type"] == "Half Sleeve"
    assert f["pattern"] == "Solid"
    assert f["closure_type"] == "Button"
    assert f["cuff_style"] == "No Cuff"
    assert f["season"] == "All"
    assert f["occasion"] == "Casual"
    assert f["rating"] == 3.6
    assert f["review_count"] == 2031
    assert len(f["bestseller_rank"]) == 2

    # Missing facts MUST remain absent / None
    assert f.get("material") is None
    assert f.get("price") is None
    assert f.get("mrp") is None
    assert f.get("availability") is None
    assert f.get("size") is None
    assert parsed["confirmed_variants"] == []
    assert parsed["mpn_hint_note"] is not None
    assert parsed["independently_verified_against_amazon"] is False

    # Quantity conflict between Pack of 2 and 1 Count / number_of_items=1 MUST be flagged
    codes = {c["code"] for c in parsed["source_conflicts"]}
    assert "QUANTITY_CONFLICT" in codes


def test_lymio_assisted_draft_pipeline_and_storage_gate() -> None:
    res = prepare_assisted_amazon_draft(
        original_product_url=LYMIO_URL,
        asin="B0DP7PQX5Y",
        raw_product_text=LYMIO_RAW_TEXT,
        observed_at="2026-12-31",
        source_permission_note="Founder-supplied listing text for internal review only",
        persist_draft=True,
        storage_authorized=False,
    )

    assert res["asin"] == "B0DP7PQX5Y"
    assert res["collection_code"] == "AMZ-B0DP7PQX5Y"
    assert res["draft_action"] == "preview_only_storage_permission_required"
    assert res["storage_blocker"] is not None
    assert res["catalogue_entry_id"] is None
    assert res["publication_status"] == "not_published"
    assert res["auto_publish_allowed"] is False
    assert res["price_history_allowed"] is False
    assert res["customer_buy_url"] is None
    assert res["image_status"] == "MISSING_PRODUCT_IMAGE"
    assert res["independently_verified_against_amazon"] is False
    assert res["verification_status"] == "founder_supplied_unverified"

    # Fashion intelligence enrichment (derived, separate from source facts)
    fe = res["fashion_enrichment"]
    dg = fe["provenance_buckets"]["derived_general_guidance"]
    assert "navy" in (dg["compatible_colors"] or [])
    assert "casual" in (dg["style_classification"] or [])
    assert "smart-casual" in (dg["style_classification"] or [])
    assert dg["fit_guarantee"] is False
    assert dg["personal_recommendation"] is False
    assert any(c["code"] == "QUANTITY_CONFLICT" for c in fe["conflicts"])
