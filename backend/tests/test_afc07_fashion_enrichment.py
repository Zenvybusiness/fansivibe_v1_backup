"""AFC-07 — Unified Fashion Intelligence Enrichment Tests."""

from __future__ import annotations

from app.application.catalogue_intelligence import enrich_product_fashion_intelligence


def test_01_nobero_oxford_shirt_enrichment_and_m3_refs():
    res1 = enrich_product_fashion_intelligence(
        primary_category="Clothing",
        primary_subcategory="Shirts",
        verified_facts={
            "brand": "NOBERO",
            "title": "Men's Oxford Solid Cotton Shirt",
            "color": "Coral Dust",
            "material": "Cotton",
            "fit": "Regular Fit",
        },
        unverified_observations={
            "price": "1299",
            "title": "NOBERO Men's Oxford Solid Cotton Shirt",
        },
    )
    res2 = enrich_product_fashion_intelligence(
        primary_category="Clothing",
        primary_subcategory="Shirts",
        verified_facts={
            "brand": "NOBERO",
            "title": "Men's Oxford Solid Cotton Shirt",
            "color": "Coral Dust",
            "material": "Cotton",
            "fit": "Regular Fit",
        },
        unverified_observations={
            "price": "1299",
            "title": "NOBERO Men's Oxford Solid Cotton Shirt",
        },
    )
    assert res1 == res2  # Deterministic & idempotent
    assert res1["enrichment_scope"] == "clothing"
    assert res1["promotes_to_m3"] is False
    assert res1["authorizes_publication"] is False
    assert res1["modifies_affiliate_status"] is False
    assert res1["modifies_visual_rights"] is False

    pb = res1["provenance_buckets"]
    # Real authoritative M3 docs matched
    doc_ids = {r["doc_id"] for r in pb["m3_knowledge_refs"]}
    assert "term-cotton" in doc_ids
    assert "term-oxford-shirt" in doc_ids
    assert "term-regular-fit" in doc_ids
    assert all(r["provenance"] == "existing_m3_authoritative" for r in pb["m3_knowledge_refs"])

    # Derived guidance separated, never guaranteed fit or personalized
    g = pb["derived_general_guidance"]
    assert g["source_layer"] == "derived_general_guidance"
    assert g["fit_guarantee"] is False
    assert g["personal_recommendation"] is False
    assert "office" in g["occasion_suitability"]
    assert "navy" in g["compatible_colors"]
    assert "loafers" in g["compatible_footwear"]

    # OCR observation never promoted into verified facts
    assert "price" not in pb["verified_facts"]
    assert pb["unverified_observations"]["price"] == "1299"

    # Missing fabric percentage & measurements stay explicitly unknown
    assert "cotton_percentage" in pb["unknown_attributes"]
    assert "body_measurements" in pb["unknown_attributes"]
    assert "pattern" in pb["unknown_attributes"]


def test_02_conflict_visibility_between_verified_and_ocr():
    res = enrich_product_fashion_intelligence(
        primary_category="Clothing",
        primary_subcategory="Shirts",
        verified_facts={"color": "Coral Dust", "material": "Cotton"},
        unverified_observations={"color": "Pink", "material": "Cotton"},
    )
    assert len(res["conflicts"]) == 1
    assert res["conflicts"][0]["field"] == "color"
    assert res["conflicts"][0]["verified_fact"] == "Coral Dust"
    assert res["conflicts"][0]["unverified_observation"] == "Pink"


def test_03_category_aware_footwear_and_hairstyle_do_not_force_clothing():
    # Synthetic footwear fixture
    fw = enrich_product_fashion_intelligence(
        primary_category="Footwear",
        primary_subcategory="Loafers",
        verified_facts={"title": "Leather Loafers", "color": "Black", "material": "Leather"},
    )
    assert fw["enrichment_scope"] == "footwear"
    assert fw["provenance_buckets"]["derived_general_guidance"]["layering_compatibility"] is None
    assert fw["provenance_buckets"]["derived_general_guidance"]["outfit_compositions"] is None
    assert any(r["doc_id"] == "term-loafers" for r in fw["provenance_buckets"]["m3_knowledge_refs"])

    # Synthetic hairstyle fixture
    hs = enrich_product_fashion_intelligence(
        primary_category="Hairstyles",
        primary_subcategory="Short",
        verified_facts={"title": "Textured Quiff"},
    )
    assert hs["enrichment_scope"] == "non_clothing"
    assert hs["provenance_buckets"]["derived_general_guidance"]["compatible_garments"] is None
    assert hs["provenance_buckets"]["derived_general_guidance"]["compatible_colors"] is None
