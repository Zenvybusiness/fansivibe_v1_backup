"""AFC-03 — Autonomous Product Research & Discovery Engine acceptance tests (isolated fixtures)."""

from __future__ import annotations

from app.domain.services.collection_planner import CollectionObjective, generate_collection_plan
from app.domain.services.fashion_matching import ProductMatchInput
from app.domain.services.product_discovery import (
    LocalCatalogueDiscoveryAdapter,
    canonicalize_product_url,
    generate_research_queries,
    list_registered_discovery_sources,
    run_discovery_task,
)


def _five_shirt_task():
    plan = generate_collection_plan(CollectionObjective(
        name="Five Shirts",
        target_count=5,
        categories=(("Clothing", "Shirts"),),
    ))
    return plan["discovery_tasks"][0]


def test_01_query_generation_deterministic():
    t = _five_shirt_task()
    q1 = generate_research_queries(t)
    q2 = generate_research_queries(t)
    assert q1 == q2
    assert len(q1) >= 2
    assert "shirts" in q1[0].lower()


def test_02_source_blocked_when_no_authorized_adapter():
    t = _five_shirt_task()
    unauth = LocalCatalogueDiscoveryAdapter(source_id="amazon_in", records=[], authorized=False)
    res = run_discovery_task(t, adapters=[unauth])
    assert res["status"] == "SOURCE_BLOCKED"
    assert res["rejected_unauthorized_sources"] == ["amazon_in"]
    assert res["candidates"] == []
    assert res["acquisition_tasks"] == []
    assert res["auto_publish_allowed"] is False


def test_03_authorized_discovery_dedup_relevance_and_budget_uncertainty():
    t = _five_shirt_task()
    t["limits"]["max_candidates_per_task"] = 10
    adapter = LocalCatalogueDiscoveryAdapter(
        source_id="approved_brand_fixture",
        allowed_domains=("brand.example.com",),
        records=[
            {
                "listing_id": "SH-101",
                "title": "White Regular Fit Smart Casual Cotton Shirt",
                "brand": "ExampleCo",
                "subcategory": "Shirts",
                "color": "white",
                "price_inr": 899,
                "product_url": "https://brand.example.com/p/sh-101?utm_source=test&ref=abc",
            },
            # Tracking-param duplicate of SH-101
            {
                "listing_id": "SH-101-DUP",
                "title": "White Regular Fit Smart Casual Cotton Shirt",
                "brand": "ExampleCo",
                "subcategory": "Shirts",
                "price_inr": 899,
                "product_url": "https://brand.example.com/p/sh-101?fbclid=xyz",
            },
            # Missing price (must be PRESERVED, not dropped!)
            {
                "listing_id": "SH-102",
                "title": "White Cotton Shirt",
                "brand": "ExampleCo",
                "subcategory": "Shirts",
                "price_inr": None,
                "product_url": "https://brand.example.com/p/sh-102",
            },
            # Irrelevant category (jeans) that shares a query keyword
            {
                "listing_id": "JN-900",
                "title": "Smart Casual Blue Jeans",
                "brand": "ExampleCo",
                "subcategory": "Jeans",
                "price_inr": 799,
                "product_url": "https://brand.example.com/p/jn-900",
            },
            # Over budget
            {
                "listing_id": "SH-EXP",
                "title": "White Luxury Linen Shirt",
                "brand": "ExampleCo",
                "subcategory": "Shirts",
                "price_inr": 4500,
                "product_url": "https://brand.example.com/p/sh-exp",
            },
            # Unsafe SSRF URL
            {
                "listing_id": "SH-SSRF",
                "title": "White Shirt",
                "brand": "Bad",
                "subcategory": "Shirts",
                "price_inr": 500,
                "product_url": "http://169.254.169.254/latest/meta-data/",
            },
        ],
    )
    existing = (ProductMatchInput(
        source_name="other_source",
        source_product_id="EXIST-1",
        brand="ExampleCo",
        title="White Regular Fit Smart Casual Cotton Shirt",
        category="Clothing",
        subcategory="Shirts",
    ),)
    res = run_discovery_task(
        t,
        adapters=[adapter],
        existing_listing_ids=("ALREADY-IN-DB",),
        existing_products=existing,
    )
    assert res["status"] == "PARTIAL"  # unsafe SSRF URL logged as error
    assert len(res["candidates"]) == 2
    assert len(res["acquisition_tasks"]) == 2
    urls = [c["canonical_url"] for c in res["candidates"]]
    assert "https://brand.example.com/p/sh-101" in urls
    assert "https://brand.example.com/p/sh-102" in urls
    assert res["skipped"]["duplicate"] >= 1
    assert res["skipped"]["irrelevant"] >= 1
    assert res["skipped"]["budget"] >= 1
    assert res["skipped"]["unsafe_url"] >= 1
    assert len(res["queries_tried"]) >= 2
    # Budget uncertainty preserved
    c_no_price = [c for c in res["candidates"] if c["listing_id"] == "SH-102"][0]
    assert c_no_price["budget_note"] == "budget_unknown_preserved"
    # Never treated as verified spec or published
    assert all(c["is_verified_spec"] is False and c["is_published"] is False for c in res["candidates"])
    # Never auto-merges cross-retailer hint
    c_match = [c for c in res["candidates"] if c["listing_id"] == "SH-101"][0]
    assert all(h["auto_merge_allowed"] is False for h in c_match["match_hints"])
    # AFC-04 contract shape
    acq = res["acquisition_tasks"][0]
    assert acq["schema_version"] == "1.0"
    assert acq["auto_publish_allowed"] is False
    assert acq["target_package_schema"] == "1.0"


def test_04_url_canonicalization_blocks_ssrf_and_strips_tracking():
    canon, err = canonicalize_product_url("https://brand.example.com/p/1?utm_medium=cpc&size=M&gclid=123", allowed_domains=("brand.example.com",))
    assert err is None
    assert canon == "https://brand.example.com/p/1?size=M"
    bad, berr = canonicalize_product_url("https://127.0.0.1/secret")
    assert bad is None and berr
    wrong_dom, werr = canonicalize_product_url("https://evil.example.org/p/1", allowed_domains=("brand.example.com",))
    assert wrong_dom is None and werr


def test_05_source_failure_fallback_and_empty():
    t = _five_shirt_task()

    class _FailingAdapter:
        source_id = "flaky"
        authorized = True
        allowed_domains = ("good.example.com",)
        rate_limit_rpm = 10

        def discover(self, query, limit=5):
            raise RuntimeError("timeout")

    good = LocalCatalogueDiscoveryAdapter(
        source_id="good",
        allowed_domains=("good.example.com",),
        records=[{
            "listing_id": "G-1",
            "title": "White Regular Fit Shirt",
            "brand": "GoodBrand",
            "subcategory": "Shirts",
            "price_inr": 799,
            "product_url": "https://good.example.com/p/g1",
        }],
    )
    res = run_discovery_task(t, adapters=[_FailingAdapter(), good])
    assert res["status"] == "PARTIAL"
    assert len(res["candidates"]) == 1
    assert any(e["source_id"] == "flaky" for e in res["errors"])

    empty = LocalCatalogueDiscoveryAdapter(source_id="empty_src", records=[])
    assert run_discovery_task(t, adapters=[empty])["status"] == "EMPTY"


def test_06_registry_transparency_no_unauthorized_activation():
    sources = list_registered_discovery_sources()
    by_id = {s["source_id"]: s for s in sources}
    assert by_id["amazon_in"]["authorized"] is False
    assert by_id["flipkart"]["authorized"] is False
    assert by_id["myntra"]["authorized"] is False
    assert by_id["founder_studio"]["authorized"] is True
    assert by_id["research_package"]["authorized"] is True
