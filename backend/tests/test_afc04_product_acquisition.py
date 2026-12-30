"""AFC-04 — Product Acquisition, Evidence, Local Vision Fallback & AFC-02->03->04 Integration Tests."""

from __future__ import annotations

import json
from types import SimpleNamespace

from app.ai.screenshot_product_extractor import (
    DEFAULT_NUM_CTX,
    PINNED_VISION_MODEL,
    extract_product_from_screenshot,
)
from app.domain.services.collection_planner import CollectionObjective, generate_collection_plan
from app.domain.services.product_acquisition import (
    acquire_from_task,
    extract_from_json_ld,
    extract_from_supplier_csv,
    parse_inr_price,
    validate_url_with_dns,
)
from app.domain.services.product_discovery import (
    LocalCatalogueDiscoveryAdapter,
    run_discovery_task,
)

_SYNTH_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def test_01_inr_currency_parsing():
    assert parse_inr_price("₹1,299.00") == 1299.0
    assert parse_inr_price("Rs. 398") == 398.0
    assert parse_inr_price("INR 2,499") == 2499.0
    assert parse_inr_price(799) == 799.0
    assert parse_inr_price("") is None
    assert parse_inr_price("free") is None
    assert parse_inr_price(-10) is None


def test_02_json_ld_extraction_and_evidence():
    html = """
    <html><head>
    <script type="application/ld+json">
    {"@context":"https://schema.org","@type":"Product","name":"Synthetic Oxford Shirt",
     "brand":{"@type":"Brand","name":"SynthBrand"},"sku":"SYN-OX-1","color":"White",
     "description":"<b>Crisp</b> shirt",
     "image":["https://cdn.example.com/1.jpg","http://insecure.example.com/2.jpg"],
     "offers":{"price":"1,499","priceCurrency":"INR","availability":"https://schema.org/InStock"}}
    </script></head></html>
    """
    fields, ev = extract_from_json_ld(html, source_id="research_package", source_url="https://cdn.example.com/p/1")
    assert fields["brand"] == "SynthBrand"
    assert fields["price"] == 1499.0
    assert fields["in_stock"] is True
    assert fields["image_urls"] == ["https://cdn.example.com/1.jpg"]  # HTTP dropped
    assert ev["brand"]["extraction_method"] == "deterministic_json_ld"
    assert ev["brand"]["normalized_value"] == "synthbrand"


def test_03_supplier_csv_formula_neutralization():
    csv_text = "title,brand,price,color\n=CMD('evil'),SynthCo,₹899,Navy\n"
    rows = extract_from_supplier_csv(csv_text)
    assert len(rows) == 1
    fields, ev = rows[0]
    assert fields["title"].startswith("'")
    assert fields["price"] == 899.0
    assert ev["color"]["normalized_value"] == "navy"


def test_04_dns_ssrf_blocks_private_ip():
    ok, err = validate_url_with_dns(
        "https://evil.example.com/p/1",
        resolver=lambda _host: ["10.0.0.5"],
    )
    assert ok is False and "forbidden" in (err or "").lower()

    ok_pub, err_pub = validate_url_with_dns(
        "https://good.example.com/p/1",
        resolver=lambda _host: ["93.184.216.34"],
    )
    assert ok_pub is True and err_pub is None


def test_05_unauthorized_source_and_size_limit_fail_closed():
    task = {
        "acquisition_task_id": "ACQ-1",
        "candidate_id": "CAND-1",
        "source_id": "amazon_in",
        "source_url": "https://www.amazon.in/dp/B0TEST",
        "required_product_facts": ["brand", "title"],
    }
    res = acquire_from_task(task, source_payload="{}", authorized=False)
    assert res["status"] == "SOURCE_BLOCKED"
    assert res["auto_publish_allowed"] is False

    big_res = acquire_from_task(
        {**task, "source_id": "research_package"},
        source_payload="x" * 100,
        max_bytes=50,
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    assert big_res["status"] == "RESOURCE_LIMIT_REACHED"


def test_06_conflict_preservation_never_overwrites():
    task = {
        "acquisition_task_id": "ACQ-C",
        "candidate_id": "CAND-C",
        "source_id": "research_package",
        "source_url": "https://example.com/p/c",
        "required_product_facts": ["brand", "title"],
    }
    existing_ev = {
        "brand": {
            "field_name": "brand",
            "raw_value": "BrandA",
            "normalized_value": "branda",
            "source_id": "supplier_a",
            "conflicts": [],
        }
    }
    res = acquire_from_task(
        task,
        source_kind="structured_feed",
        source_payload={"title": "Test Shirt", "brand": "BrandB", "color": "White", "material": "Cotton", "fit": "Regular", "price": 999},
        existing_evidence=existing_ev,
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    assert res["status"] == "CONFLICT_REVIEW_REQUIRED"
    assert len(res["conflicts"]) == 1
    assert res["field_evidence"]["brand"]["raw_value"] == "BrandA"
    assert res["field_evidence"]["brand"]["verification_status"] == "conflict"


def test_07_local_vision_extractor_grounding_and_unavailable_fallback():
    assert PINNED_VISION_MODEL == "qwen3-vl:4b-instruct"
    assert DEFAULT_NUM_CTX == 4096

    # Rejects non-image payload
    bad_fmt = extract_product_from_screenshot(b"not-an-image")
    assert bad_fmt["ok"] is False and bad_fmt["error"] == "unsupported_image_format"

    # Drops hallucinated fields lacking raw_text_quotes
    def _mock_post(_url, json=None, timeout=None):
        assert json["model"] == "qwen3-vl:4b-instruct"
        assert json["options"]["num_ctx"] == 4096
        content = {
            "brand": "MockCo",
            "title": "Mock Shirt",
            "material": "100% Silk",  # NO quote -> MUST be dropped!
            "raw_text_quotes": {"brand": "MockCo", "title": "Mock Shirt"},
        }
        return SimpleNamespace(status_code=200, json=lambda: {"message": {"content": __import__("json").dumps(content)}})

    ok_res = extract_product_from_screenshot(_SYNTH_PNG, http_post=_mock_post)
    assert ok_res["ok"] is True
    assert ok_res["rights_status"] == "internal_evidence_only"
    assert ok_res["fields"] == {"brand": "MockCo", "title": "Mock Shirt"}
    assert "material" not in ok_res["fields"]
    assert ok_res["field_evidence"]["brand"]["verification_status"] == "unverified_ocr"

    # Unavailable Ollama graceful fallback
    def _boom(_url, json=None, timeout=None):
        import httpx
        raise httpx.ConnectError("down")

    fail_res = extract_product_from_screenshot(_SYNTH_PNG, http_post=_boom)
    assert fail_res["ok"] is False and "analyzer_unavailable" in fail_res["error"]


def test_08_end_to_end_afc02_to_afc03_to_afc04_synthetic_pipeline():
    """Connected executable pipeline: 'Collect five men's shirts' (SYNTHETIC FIXTURES ONLY)."""
    plan = generate_collection_plan(CollectionObjective(
        name="Synthetic 5-Shirt Pipeline",
        target_count=5,
        categories=(("Clothing", "Shirts"),),
    ))
    assert len(plan["discovery_tasks"]) == 5

    synth_catalog = [
        {
            "listing_id": f"SYN-SH-{i}",
            "title": f"Synthetic Shirt {i} Smart Casual Regular White",
            "brand": "SynthWear",
            "article_id": f"SW-{i:03d}",
            "subcategory": "Shirts",
            "color": "White",
            "material": "Cotton",
            "fit": "Regular",
            "price_inr": 700 + i * 50,
            "product_url": f"https://synth.example.com/p/sh-{i}",
            "image_urls": [f"https://synth.example.com/img/sh-{i}.jpg"],
        }
        for i in range(1, 6)
    ]
    adapter = LocalCatalogueDiscoveryAdapter(
        source_id="research_package",
        allowed_domains=("synth.example.com",),
        records=synth_catalog,
    )
    by_url = {r["product_url"]: r for r in synth_catalog}

    disc = run_discovery_task(plan["discovery_tasks"][0], adapters=[adapter])
    assert len(disc["acquisition_tasks"]) == 5

    acquired_count = 0
    for acq_task in disc["acquisition_tasks"]:
        res = acquire_from_task(
            acq_task,
            source_kind="structured_feed",
            source_payload=by_url[acq_task["source_url"]],
            dns_resolver=lambda _h: ["93.184.216.34"],
        )
        assert res["status"] == "ACQUIRED"
        assert res["package_validation"]["valid"] is True
        assert res["auto_publish_allowed"] is False
        assert res["visual_handoff"][0]["allow_r2_upload"] is False
        assert res["visual_handoff"][0]["rights_status"] == "rights_check_required"
        acquired_count += 1
    assert acquired_count == 5
