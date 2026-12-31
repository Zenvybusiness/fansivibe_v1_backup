"""AFC-08 — Unified Quality Assurance, Compliance Gates & Non-Fabricated Content Generation Tests."""

from __future__ import annotations

from app.application.catalogue_intelligence import (
    assess_product_quality_and_content,
    enrich_product_fashion_intelligence,
)


def test_01_nobero_quality_gates_block_missing_rights_and_unapproved_app():
    enr = enrich_product_fashion_intelligence(
        primary_category="Clothing",
        primary_subcategory="Shirts",
        verified_facts={
            "brand": "NOBERO",
            "title": "Men's Oxford Solid Cotton Shirt",
            "color": "Coral Dust",
            "material": "Cotton",
            "fit": "Regular Fit",
        },
        unverified_observations={"price": "1299"},
    )
    qc1 = assess_product_quality_and_content(
        enrichment=enr,
        identity_resolution={"status": "EXACT_MATCH", "conflict_reasons": []},
        affiliate_verification={
            "status": "FOUNDER_ATTESTED_UNVERIFIED_DESTINATION",
            "customer_eligible": False,
        },
        accepted_images_count=0,
        rejected_images_count=1,
        source_governance={
            "source_program_id": "amazon_in_associates",
            "ad_space_authorized": False,
            "data_retention_policy": "no_amazon_price_history",
            "takedown_required": False,
        },
    )
    qc2 = assess_product_quality_and_content(
        enrichment=enr,
        identity_resolution={"status": "EXACT_MATCH", "conflict_reasons": []},
        affiliate_verification={
            "status": "FOUNDER_ATTESTED_UNVERIFIED_DESTINATION",
            "customer_eligible": False,
        },
        accepted_images_count=0,
        rejected_images_count=1,
        source_governance={
            "source_program_id": "amazon_in_associates",
            "ad_space_authorized": False,
            "data_retention_policy": "no_amazon_price_history",
            "takedown_required": False,
        },
    )
    assert qc1 == qc2  # Idempotent
    assert qc1["publication_eligible"] is False
    assert qc1["auto_publish_allowed"] is False
    assert "MISSING_VISUAL_RIGHTS" in qc1["hard_compliance_blockers"]
    assert "FOUNDER_ATTESTED_UNVERIFIED_DESTINATION" in qc1["hard_compliance_blockers"]
    assert "AD_SPACE_NOT_AUTHORIZED" in qc1["hard_compliance_blockers"]

    gc = qc1["generated_content"]
    assert "NOBERO" in gc["summary"]
    assert "price" not in gc["specifications"]  # OCR never promoted to manufacturer specs
    assert gc["care_guidance"] is None  # Never fabricated
    assert gc["styling_guidance"]["fit_guarantee"] is False
    assert gc["styling_guidance"]["personal_recommendation"] is False
    assert "cotton_percentage" in gc["missing_information"]


def test_02_synthetic_rights_cleared_admitad_like_fixture_passes_gates():
    enr = enrich_product_fashion_intelligence(
        primary_category="Clothing",
        primary_subcategory="Shirts",
        verified_facts={"brand": "SynthBrand", "title": "Cotton Oxford Shirt", "color": "White", "material": "Cotton", "fit": "Regular Fit"},
    )
    qc = assess_product_quality_and_content(
        enrichment=enr,
        identity_resolution={"status": "NO_MATCH", "conflict_reasons": []},
        affiliate_verification={"status": "VERIFIED", "customer_eligible": True},
        accepted_images_count=1,
        source_governance={
            "source_program_id": "synthetic_admitad_feed",
            "ad_space_authorized": True,
            "permitted_traffic_types": ["mobile_app"],
            "takedown_required": False,
        },
    )
    assert qc["hard_compliance_blockers"] == []
    assert qc["publication_eligible"] is True
    assert qc["auto_publish_allowed"] is False


def test_03_takedown_and_hard_identity_conflict_cannot_be_bypassed():
    enr = enrich_product_fashion_intelligence(
        primary_category="Clothing",
        primary_subcategory="Shirts",
        verified_facts={"brand": "SynthBrand", "title": "Cotton Oxford Shirt", "color": "White"},
    )
    qc = assess_product_quality_and_content(
        enrichment=enr,
        identity_resolution={"status": "CONFLICT", "conflict_reasons": ["brand_mismatch"]},
        affiliate_verification={"status": "VERIFIED", "customer_eligible": True},
        accepted_images_count=3,
        variant_valid=False,
        source_governance={"ad_space_authorized": True, "takedown_required": True},
    )
    assert qc["publication_eligible"] is False
    assert "HARD_IDENTITY_CONFLICT" in qc["hard_compliance_blockers"]
    assert "INVALID_VARIANT_OWNERSHIP" in qc["hard_compliance_blockers"]
    assert "SOURCE_TAKEDOWN_REQUIRED" in qc["hard_compliance_blockers"]
