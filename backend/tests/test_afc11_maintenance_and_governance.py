"""AFC-11 — Feed Sync, Retailer Permissions, Visual Rights & Affiliate Governance Tests."""

from __future__ import annotations

import pytest

from app.domain.services.feed_sync import (
    can_transform_image,
    check_retailer_permission,
    diff_feed_snapshot,
    parse_csv_feed,
    parse_xml_feed,
)


def test_01_csv_feed_streaming_dedup_and_missing_fields():
    csv_text = (
        "id,name,vendor,price,url,available\n"
        "M1,Synthetic Shirt,Synth,999,https://admitad.example/m1,true\n"
        "M1,Synthetic Shirt Dup,Synth,999,https://admitad.example/m1,true\n"
        "M2,Synthetic Chino,,1499,https://admitad.example/m2,\n"
        ",Missing ID,,500,https://bad,\n"
    )
    res = parse_csv_feed(csv_text)
    assert len(res["items"]) == 2
    assert res["duplicates"] == 1
    assert res["invalid"] == 1
    assert res["complete"] is False
    # Affiliate link preserved verbatim; missing fields stay None
    assert res["items"][0]["affiliate_url"] == "https://admitad.example/m1"
    assert res["items"][1]["brand"] is None
    assert res["items"][1]["available"] is None


def test_02_xml_feed_blocks_xxe_and_parses_safe_xml():
    unsafe = '<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><offers><offer id="1"><name>&xxe;</name></offer></offers>'
    with pytest.raises(ValueError, match="prohibited"):
        parse_xml_feed(unsafe)

    safe = (
        "<offers>"
        '<offer id="X1" available="true"><name>Synth Tee</name><price>599</price><url>https://admitad.example/x1</url></offer>'
        '<offer id="X1" available="true"><name>Dup</name></offer>'
        "</offers>"
    )
    res = parse_xml_feed(safe)
    assert len(res["items"]) == 1
    assert res["duplicates"] == 1
    assert res["complete"] is True
    assert res["items"][0]["affiliate_url"] == "https://admitad.example/x1"


def test_03_partial_feed_never_triggers_mass_withdrawal():
    existing = {
        "M1": {"price": 999.0, "available": True, "title": "Shirt 1"},
        "M2": {"price": 1499.0, "available": True, "title": "Shirt 2"},
    }
    incoming = [{"source_product_id": "M1", "price": 899.0, "available": True, "title": "Shirt 1"}]

    partial = diff_feed_snapshot(existing, incoming, feed_complete=False)
    assert len(partial["updated"]) == 1
    assert partial["withdrawn_ids"] == []
    assert partial["mass_withdrawal_suppressed"] is True

    complete = diff_feed_snapshot(existing, incoming, feed_complete=True)
    assert complete["withdrawn_ids"] == ["M2"]
    assert complete["mass_withdrawal_suppressed"] is False


def test_04_fail_closed_retailer_permissions_and_myntra_original_only():
    # Unknown source & unknown permission fail closed
    assert check_retailer_permission("unknown_source", "product_data_display") is False
    assert check_retailer_permission("synthetic_authorized_feed", "nonexistent_perm") is False

    # Website/Instagram traffic never authorizes mobile_app
    assert check_retailer_permission("synthetic_authorized_feed", "feed_acquisition", traffic_type="mobile_app") is True
    assert check_retailer_permission("synthetic_authorized_feed", "feed_acquisition", traffic_type="instagram") is False

    # Amazon: zero price history, mobile app blocked
    assert check_retailer_permission("amazon_in_assisted", "price_history_retention") is False
    assert check_retailer_permission("amazon_in_assisted", "customer_publication") is False
    assert can_transform_image("amazon_in_assisted") is False

    # Myntra: original-only, zero transforms, unapproved until authorized
    assert can_transform_image("admitad_myntra") is False
    assert check_retailer_permission("admitad_myntra", "virtual_tryon") is False
    assert check_retailer_permission("admitad_myntra", "feed_acquisition") is False
