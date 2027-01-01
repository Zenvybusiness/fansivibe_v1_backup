"""AFC-03A & AFC-03C.1 — Amazon Affiliate Verification, Compliance & Assisted Collection Tests."""

from __future__ import annotations

from app.application.acquisition_service import prepare_assisted_amazon_draft
from app.domain.services.affiliate_verification import (
    filter_customer_eligible_offers,
    is_amazon_retailer,
    verify_amazon_affiliate_link,
)

_ORIG = "https://www.amazon.in/dp/B0GQRCK5K2"
_TAG = "fansivibestor-21"
_VALID_AFF = f"https://www.amazon.in/dp/B0GQRCK5K2?tag={_TAG}"
_SHORT_AFF = "https://amzn.to/3AbCdEf"


def test_01_valid_verified_amazon_affiliate_link():
    res = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_VALID_AFF,
        expected_tag=_TAG,
        require_server_tag=True,
        founder_confirmed=True,
        mobile_app_approved=True,
    )
    assert res["status"] == "VERIFIED"
    assert res["customer_eligible"] is True
    assert res["affiliate_asin"] == "B0GQRCK5K2"
    assert res["tag_found"] == _TAG


def test_02_missing_config_and_unconfirmed_amazon_link_fail_closed():
    no_cfg = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_VALID_AFF,
        expected_tag=None,
        require_server_tag=True,
        founder_confirmed=True,
        mobile_app_approved=True,
    )
    assert no_cfg["status"] == "MISSING_TRACKING_ID_CONFIG"
    assert no_cfg["customer_eligible"] is False

    assert verify_amazon_affiliate_link(original_product_url=_ORIG, affiliate_url="")["status"] == "MISSING_AFFILIATE_LINK"
    pending = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_VALID_AFF,
        expected_tag=_TAG,
        founder_confirmed=False,
        mobile_app_approved=True,
    )
    assert pending["status"] == "PENDING_FOUNDER_CONFIRMATION"
    assert pending["customer_eligible"] is False


def test_03_asin_variant_and_tag_mismatches():
    wrong_asin = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=f"https://www.amazon.in/dp/B0OTHER0001?tag={_TAG}",
        expected_tag=_TAG,
        founder_confirmed=True,
        mobile_app_approved=True,
    )
    assert wrong_asin["status"] == "ASIN_MISMATCH" and wrong_asin["customer_eligible"] is False

    wrong_var = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_VALID_AFF,
        expected_variant_asin="B0VAR000002",
        expected_tag=_TAG,
        founder_confirmed=True,
        mobile_app_approved=True,
    )
    assert wrong_var["status"] == "VARIANT_MISMATCH" and wrong_var["customer_eligible"] is False

    wrong_tag = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url="https://www.amazon.in/dp/B0GQRCK5K2?tag=wrongtag-21",
        expected_tag=_TAG,
        founder_confirmed=True,
        mobile_app_approved=True,
    )
    assert wrong_tag["status"] == "TAG_MISMATCH" and wrong_tag["customer_eligible"] is False


def test_04_short_link_trust_boundary_and_channel_gate():
    unv = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_SHORT_AFF,
        expected_tag=_TAG,
        founder_confirmed=True,
        mobile_app_approved=True,
    )
    assert unv["status"] == "UNVERIFIED_SHORT_LINK" and unv["customer_eligible"] is False

    # Caller-supplied expanded URL alone MUST NOT be treated as independent verification.
    attested = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_SHORT_AFF,
        expanded_destination_url=_VALID_AFF,
        expected_tag=_TAG,
        founder_confirmed=True,
        independent_destination_verified=False,
        mobile_app_approved=True,
    )
    assert attested["status"] == "FOUNDER_ATTESTED_UNVERIFIED_DESTINATION"
    assert attested["destination_verification_level"] == "founder_attested"
    assert attested["customer_eligible"] is False

    # Even independently verified short link is blocked until mobile app channel is approved.
    unapproved = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_SHORT_AFF,
        expanded_destination_url=_VALID_AFF,
        expected_tag=_TAG,
        founder_confirmed=True,
        independent_destination_verified=True,
        mobile_app_approved=False,
    )
    assert unapproved["status"] == "CHANNEL_NOT_APPROVED"
    assert unapproved["customer_eligible"] is False

    # Approved + independently verified short link passes.
    ok = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_SHORT_AFF,
        expanded_destination_url=_VALID_AFF,
        expected_tag=_TAG,
        founder_confirmed=True,
        independent_destination_verified=True,
        mobile_app_approved=True,
    )
    assert ok["status"] == "VERIFIED" and ok["customer_eligible"] is True


def test_05_multi_offer_keeps_non_amazon_and_blocks_sole_unverified_amazon():
    mixed = filter_customer_eligible_offers(
        [
            {"retailer_slug": "amazon_in", "product_url": _ORIG, "affiliate_url": _VALID_AFF, "founder_confirmed": True},
            {"retailer_slug": "flipkart", "product_url": "https://www.flipkart.com/shirt/p/itm1"},
        ],
        expected_amazon_tag=_TAG,
        mobile_app_approved=False,
    )
    assert mixed["commercial_blocked"] is False
    assert len(mixed["eligible_offers"]) == 1
    assert mixed["eligible_offers"][0]["retailer_slug"] == "flipkart"
    assert mixed["excluded_offers"][0]["reason"] == "CHANNEL_NOT_APPROVED"

    sole = filter_customer_eligible_offers(
        [{"retailer_slug": "amazon_in", "product_url": _ORIG, "affiliate_url": None}],
        expected_amazon_tag=_TAG,
        mobile_app_approved=False,
    )
    assert sole["commercial_blocked"] is True
    assert sole["eligible_offers"] == []

    takedown = filter_customer_eligible_offers(
        [{"retailer_slug": "flipkart", "product_url": "https://www.flipkart.com/shirt/p/itm1"}],
        rights_takedown=True,
    )
    assert takedown["commercial_blocked"] is True
    assert takedown["eligible_offers"] == []


def test_06_is_amazon_retailer_helper_catches_slugs_and_urls():
    assert is_amazon_retailer("amazon_in", "https://example.com") is True
    assert is_amazon_retailer("other", _ORIG) is True
    assert is_amazon_retailer("other", _SHORT_AFF) is True
    assert is_amazon_retailer("flipkart", "https://www.flipkart.com/shirt/p/itm1") is False


def test_08_link_amazon_supported_and_lookalikes_rejected():
    from app.domain.services.affiliate_verification import is_short_amazon_url

    # Official link.amazon short domain recognized
    assert is_short_amazon_url("https://link.amazon/B04AKHWdS") is True
    assert is_short_amazon_url("https://amzn.to/3AbCdEf") is True

    # Lookalike / deceptive domains rejected
    for fake in [
        "https://link.amazon.evil.com/B04AKHWdS",
        "https://fake-link.amazon/B04AKHWdS",
        "https://link-amazon.com/B04AKHWdS",
        "https://evil.com/link.amazon/B04AKHWdS",
    ]:
        assert is_short_amazon_url(fake) is False
        res = verify_amazon_affiliate_link(
            original_product_url="https://www.amazon.in/NOBERO-Oxford-Cotton-1M-TWSH-R0009-CDT7_Coral-Dust_48/dp/B0H8SWQBNL?psc=1",
            affiliate_url=fake,
            expected_tag=_TAG,
            founder_confirmed=True,
            mobile_app_approved=False,
        )
        assert res["status"] == "INVALID_DESTINATION" and res["customer_eligible"] is False

    # Unsafe URL scheme rejected
    bad_scheme = verify_amazon_affiliate_link(
        original_product_url="https://www.amazon.in/dp/B0H8SWQBNL",
        affiliate_url="http://link.amazon/B04AKHWdS",
        expected_tag=_TAG,
        founder_confirmed=True,
        mobile_app_approved=False,
    )
    assert bad_scheme["status"] == "INVALID_URL" and bad_scheme["customer_eligible"] is False

    # Genuine NOBERO link.amazon short link without destination proof fails closed
    no_exp = verify_amazon_affiliate_link(
        original_product_url="https://www.amazon.in/NOBERO-Oxford-Cotton-1M-TWSH-R0009-CDT7_Coral-Dust_48/dp/B0H8SWQBNL?psc=1",
        affiliate_url="https://link.amazon/B04AKHWdS",
        expected_tag=_TAG,
        founder_confirmed=True,
        mobile_app_approved=False,
    )
    assert no_exp["status"] == "UNVERIFIED_SHORT_LINK"
    assert no_exp["is_short_link"] is True
    assert no_exp["customer_eligible"] is False
    assert no_exp["original_asin"] == "B0H8SWQBNL"

    # Founder-attested link.amazon stays FOUNDER_ATTESTED_UNVERIFIED_DESTINATION
    att = verify_amazon_affiliate_link(
        original_product_url="https://www.amazon.in/NOBERO-Oxford-Cotton-1M-TWSH-R0009-CDT7_Coral-Dust_48/dp/B0H8SWQBNL?psc=1",
        affiliate_url="https://link.amazon/B04AKHWdS",
        expanded_destination_url=f"https://www.amazon.in/dp/B0H8SWQBNL?tag={_TAG}",
        expected_tag=_TAG,
        founder_confirmed=True,
        independent_destination_verified=False,
        mobile_app_approved=False,
    )
    assert att["status"] == "FOUNDER_ATTESTED_UNVERIFIED_DESTINATION"
    assert att["destination_verification_level"] == "founder_attested"
    assert att["customer_eligible"] is False


def test_07_assisted_draft_preserves_unknowns_rights_and_no_publish(monkeypatch):

    monkeypatch.setenv("AMAZON_ASSOCIATE_TAG", _TAG)
    monkeypatch.setenv("AMAZON_MOBILE_APP_APPROVED", "false")
    from app.config.settings import get_settings
    get_settings.cache_clear()
    try:
        res = prepare_assisted_amazon_draft(
            original_product_url=_ORIG,
            asin="B0GQRCK5K2",
            product_info={"brand": "TestBrand"},
            screenshot_bytes=b"fake-png",
            screenshot_ocr_fn=lambda b, num_ctx, max_tokens: {
                "model": "qwen3-vl:4b-instruct",
                "num_ctx": num_ctx,
                "max_tokens": max_tokens,
                "fields": {"title": "Oxford Shirt", "color": "Blue"},
            },
            authorized_images=[
                {
                    "source_url": "https://cdn.example.com/owned.jpg",
                    "variant_id": "var-blue",
                    "rights_status": "approved_for_public",
                    "rights_evidence_ref": "founder-photo-001",
                },
                {
                    "source_url": "https://m.media-amazon.com/images/I/x.jpg",
                    "rights_status": "rights_check_required",
                },
            ],
            affiliate_short_link=_SHORT_AFF,
            expanded_destination_url=_VALID_AFF,
            founder_confirmed=True,
        )
        assert res["auto_publish_allowed"] is False
        assert res["price_history_allowed"] is False
        assert res["customer_buy_url"] is None
        assert res["draft"]["title"] == "Oxford Shirt"
        assert res["draft"]["brand"] == "TestBrand"
        assert res["draft"]["material"] is None  # Unknown stays None
        assert res["ocr_evidence"]["verification_status"] == "unverified_ocr"
        assert len(res["images"]["accepted"]) == 1
        assert res["images"]["accepted"][0]["variant_id"] == "var-blue"
        assert len(res["images"]["rejected"]) == 1
        assert res["affiliate_verification"]["status"] == "FOUNDER_ATTESTED_UNVERIFIED_DESTINATION"
    finally:
        get_settings.cache_clear()


def test_09_assisted_batch_sequential_isolation_and_dedup(monkeypatch):
    monkeypatch.setenv("AMAZON_ASSOCIATE_TAG", _TAG)
    monkeypatch.setenv("AMAZON_MOBILE_APP_APPROVED", "false")
    from app.config.settings import get_settings
    from app.application.acquisition_service import process_assisted_amazon_batch
    get_settings.cache_clear()
    try:
        batch = process_assisted_amazon_batch([
            {
                "original_product_url": "https://www.amazon.in/dp/B0SYNTH001",
                "asin": "B0SYNTH001",
                "product_info": {"brand": "SynthA", "title": "Synthetic Shirt 1"},
                "affiliate_short_link": "https://link.amazon/Synth01",
                "expanded_destination_url": f"https://www.amazon.in/dp/B0SYNTH001?tag={_TAG}",
                "founder_confirmed": True,
            },
            {
                "original_product_url": "https://www.amazon.in/dp/B0SYNTH001",
                "asin": "B0SYNTH001",
            },
            {
                "original_product_url": "https://www.amazon.in/dp/B0SYNTH002",
                "asin": "B0WRONG999",
            },
            {
                "original_product_url": "https://www.amazon.in/dp/B0SYNTH003",
                "asin": "B0SYNTH003",
                "product_info": {"brand": "SynthC", "title": "Synthetic Shirt 3"},
            },
        ])
        assert batch["auto_publish_allowed"] is False
        assert batch["price_history_allowed"] is False
        assert batch["counts"] == {"prepared": 2, "duplicate": 1, "failed": 1}
        assert [r["status"] for r in batch["results"]] == ["prepared", "duplicate", "failed", "prepared"]
        assert batch["results"][2]["code"] == "ASIN_MISMATCH"
        assert batch["results"][0]["result"]["customer_buy_url"] is None
    finally:
        get_settings.cache_clear()


def test_redirect_to_offer_independent_freshness_safety_and_amazon_gates(monkeypatch):
    """Commercial Final: direct /v1/discovery/offers/{id}/redirect fails closed without catalogue serialization."""
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from uuid import uuid4
    from fastapi.testclient import TestClient
    from app.api.deps import get_candidate_repository, get_discovery_event_repository, get_optional_user_id
    from app.config.settings import get_settings
    from app.domain.ports.repositories import ProductOfferRecord
    from app.infrastructure.db.models import CatalogueEntry
    from app.main import app

    now = datetime.now(timezone.utc)
    prod_id = uuid4()
    ret_myntra = uuid4()
    ret_amz = uuid4()
    recorded_clicks: list[dict] = []

    def _offer(slug, domain, name, url, *, aff=None, price=1999.0, checked=now, active=True):
        return ProductOfferRecord(
            id=uuid4(),
            product_id=prod_id,
            retailer_id=ret_amz if slug == "amazon_in" else ret_myntra,
            retailer_name=name,
            retailer_slug=slug,
            retailer_domain=domain,
            price=price,
            product_url=url,
            affiliate_url=aff,
            last_checked_at=checked,
            is_active=active,
        )

    amz_valid_offer = _offer(
        "amazon_in", "amazon.in", "Amazon India",
        "https://www.amazon.in/dp/B0VALID123",
        aff=f"https://www.amazon.in/dp/B0VALID123?tag={_TAG}",
    )
    offers_map = {
        "fresh_myn": _offer("myntra", "myntra.com", "Myntra", "https://www.myntra.com/p/1"),
        "inactive": _offer("myntra", "myntra.com", "Myntra", "https://www.myntra.com/p/2", active=False),
        "stale": _offer("myntra", "myntra.com", "Myntra", "https://www.myntra.com/p/3", checked=now - timedelta(days=15)),
        "unverified": _offer("myntra", "myntra.com", "Myntra", "https://www.myntra.com/p/4", checked=None),
        "unsafe_http": _offer("myntra", "myntra.com", "Myntra", "http://www.myntra.com/p/5"),
        "unsafe_host": _offer("myntra", "evil.example", "Evil", "https://evil.example/p/6", checked=now),
        "bad_domain": _offer("myntra", "myntra.com", "Myntra", "https://phish.example.com/p/7"),
        "amz_no_tag": _offer("amazon_in", "amazon.in", "Amazon India", "https://www.amazon.in/dp/B0NOTAG123"),
        "amz_valid": amz_valid_offer,
    }
    by_id = {o.id: o for o in offers_map.values()}

    class _FakeSession:
        def execute(self, _stmt):
            entry = CatalogueEntry(
                id=uuid4(),
                collection_code="FV-TEST-AMZ",
                target_product_id=prod_id,
                extension_payload={
                    "amazon_affiliate_verifications": {
                        str(amz_valid_offer.id): {
                            "product_url": amz_valid_offer.product_url,
                            "affiliate_url": amz_valid_offer.affiliate_url,
                            "variant_id": None,
                            "founder_confirmed": True,
                        }
                    }
                },
            )
            return SimpleNamespace(scalars=lambda: SimpleNamespace(first=lambda: entry))

    class _FakeCandRepo:
        _session = _FakeSession()
        def get_offer_by_id(self, oid):
            return by_id.get(oid)

    class _FakeEventRepo:
        def persist_events_batch(self, *, events, user_id=None, guest_session_id=None):
            recorded_clicks.extend(events)

    app.dependency_overrides[get_candidate_repository] = lambda: _FakeCandRepo()
    app.dependency_overrides[get_discovery_event_repository] = lambda: _FakeEventRepo()
    app.dependency_overrides[get_optional_user_id] = lambda: None
    client = TestClient(app)
    try:
        monkeypatch.delenv("AMAZON_ASSOCIATE_TAG", raising=False)
        monkeypatch.setenv("AMAZON_MOBILE_APP_APPROVED", "false")
        monkeypatch.delenv("AMAZON_MOBILE_APP_APPROVAL_EVIDENCE_REF", raising=False)
        get_settings.cache_clear()

        r_ok = client.get(f"/v1/discovery/offers/{offers_map['fresh_myn'].id}/redirect", follow_redirects=False)
        assert r_ok.status_code == 307 and r_ok.headers["location"] == "https://www.myntra.com/p/1"
        assert len(recorded_clicks) == 1

        r_inact = client.get(f"/v1/discovery/offers/{offers_map['inactive'].id}/redirect", follow_redirects=False)
        assert r_inact.status_code == 410 and r_inact.json()["error"]["code"] == "OFFER_INACTIVE"

        r_stale = client.get(f"/v1/discovery/offers/{offers_map['stale'].id}/redirect", follow_redirects=False)
        assert r_stale.status_code == 410 and r_stale.json()["error"]["code"] == "OFFER_STALE"

        r_unver = client.get(f"/v1/discovery/offers/{offers_map['unverified'].id}/redirect", follow_redirects=False)
        assert r_unver.status_code == 410 and r_unver.json()["error"]["code"] == "OFFER_UNVERIFIED"

        r_http = client.get(f"/v1/discovery/offers/{offers_map['unsafe_http'].id}/redirect", follow_redirects=False)
        assert r_http.status_code == 400 and r_http.json()["error"]["code"] == "INVALID_URL"

        r_dom = client.get(f"/v1/discovery/offers/{offers_map['bad_domain'].id}/redirect", follow_redirects=False)
        assert r_dom.status_code == 403 and r_dom.json()["error"]["code"] == "UNAUTHORIZED_DESTINATION"

        r_amz_notag = client.get(f"/v1/discovery/offers/{offers_map['amz_no_tag'].id}/redirect", follow_redirects=False)
        assert r_amz_notag.status_code == 403 and r_amz_notag.json()["error"]["code"] == "MISSING_TRACKING_ID_CONFIG"

        # Configure server tag, keep mobile app approval false -> CHANNEL_NOT_APPROVED
        monkeypatch.setenv("AMAZON_ASSOCIATE_TAG", _TAG)
        get_settings.cache_clear()
        r_amz_ch = client.get(f"/v1/discovery/offers/{amz_valid_offer.id}/redirect", follow_redirects=False)
        assert r_amz_ch.status_code == 403 and r_amz_ch.json()["error"]["code"] == "CHANNEL_NOT_APPROVED"
        assert len(recorded_clicks) == 1  # zero clicks recorded for blocked redirects

        # Enable mobile app approval with evidence ref -> 307 to verified affiliate_url + click tracked
        monkeypatch.setenv("AMAZON_MOBILE_APP_APPROVED", "true")
        monkeypatch.setenv("AMAZON_MOBILE_APP_APPROVAL_EVIDENCE_REF", "founder-approval-ref-001")
        get_settings.cache_clear()
        r_amz_ok = client.get(f"/v1/discovery/offers/{amz_valid_offer.id}/redirect", follow_redirects=False)
        assert r_amz_ok.status_code == 307 and r_amz_ok.headers["location"] == amz_valid_offer.affiliate_url
        assert len(recorded_clicks) == 2
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
