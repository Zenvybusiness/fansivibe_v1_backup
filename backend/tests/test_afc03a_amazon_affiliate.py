"""AFC-03A — Manual Amazon Affiliate Verification & Multi-Offer Eligibility Tests."""

from __future__ import annotations

from app.domain.services.affiliate_verification import (
    filter_customer_eligible_offers,
    verify_amazon_affiliate_link,
)

_ORIG = "https://www.amazon.in/dp/B0GQRCK5K2"
_VALID_AFF = "https://www.amazon.in/dp/B0GQRCK5K2?tag=fansivibe-21"


def test_01_valid_verified_amazon_affiliate_link():
    res = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_VALID_AFF,
        expected_tag="fansivibe-21",
        founder_confirmed=True,
    )
    assert res["status"] == "VERIFIED"
    assert res["customer_eligible"] is True
    assert res["affiliate_asin"] == "B0GQRCK5K2"
    assert res["tag_found"] == "fansivibe-21"


def test_02_missing_and_unconfirmed_amazon_link():
    assert verify_amazon_affiliate_link(original_product_url=_ORIG, affiliate_url="")["status"] == "MISSING_AFFILIATE_LINK"
    pending = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_VALID_AFF,
        expected_tag="fansivibe-21",
        founder_confirmed=False,
    )
    assert pending["status"] == "PENDING_FOUNDER_CONFIRMATION"
    assert pending["customer_eligible"] is False


def test_03_asin_variant_and_tag_mismatches():
    wrong_asin = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url="https://www.amazon.in/dp/B0OTHER0001?tag=fansivibe-21",
        expected_tag="fansivibe-21",
        founder_confirmed=True,
    )
    assert wrong_asin["status"] == "ASIN_MISMATCH" and wrong_asin["customer_eligible"] is False

    wrong_var = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url=_VALID_AFF,
        expected_variant_asin="B0VAR000002",
        expected_tag="fansivibe-21",
        founder_confirmed=True,
    )
    assert wrong_var["status"] == "VARIANT_MISMATCH" and wrong_var["customer_eligible"] is False

    wrong_tag = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url="https://www.amazon.in/dp/B0GQRCK5K2?tag=wrongtag-21",
        expected_tag="fansivibe-21",
        founder_confirmed=True,
    )
    assert wrong_tag["status"] == "TAG_MISMATCH" and wrong_tag["customer_eligible"] is False


def test_04_unverified_short_link_blocked_until_expanded():
    unv = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url="https://amzn.to/3AbCdEf",
        founder_confirmed=True,
    )
    assert unv["status"] == "UNVERIFIED_SHORT_LINK" and unv["customer_eligible"] is False

    ok = verify_amazon_affiliate_link(
        original_product_url=_ORIG,
        affiliate_url="https://amzn.to/3AbCdEf",
        expanded_destination_url=_VALID_AFF,
        expected_tag="fansivibe-21",
        founder_confirmed=True,
    )
    assert ok["status"] == "VERIFIED" and ok["customer_eligible"] is True


def test_05_multi_offer_keeps_non_amazon_and_blocks_sole_unverified_amazon():
    # Mixed: unverified Amazon excluded, Flipkart standard HTTPS link remains publishable
    mixed = filter_customer_eligible_offers(
        [
            {"retailer_slug": "amazon_in", "product_url": _ORIG, "affiliate_url": None},
            {"retailer_slug": "flipkart", "product_url": "https://www.flipkart.com/shirt/p/itm1"},
        ],
        expected_amazon_tag="fansivibe-21",
    )
    assert mixed["commercial_blocked"] is False
    assert len(mixed["eligible_offers"]) == 1
    assert mixed["eligible_offers"][0]["retailer_slug"] == "flipkart"
    assert mixed["excluded_offers"][0]["reason"] == "MISSING_AFFILIATE_LINK"

    # Sole unverified Amazon blocks commercial publish
    sole = filter_customer_eligible_offers(
        [{"retailer_slug": "amazon_in", "product_url": _ORIG, "affiliate_url": None}],
        expected_amazon_tag="fansivibe-21",
    )
    assert sole["commercial_blocked"] is True
    assert sole["eligible_offers"] == []

    # Rights takedown overrides all offers
    takedown = filter_customer_eligible_offers(
        [{"retailer_slug": "flipkart", "product_url": "https://www.flipkart.com/shirt/p/itm1"}],
        rights_takedown=True,
    )
    assert takedown["commercial_blocked"] is True
    assert takedown["eligible_offers"] == []
