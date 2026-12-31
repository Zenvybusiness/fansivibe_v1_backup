"""AFC-11B/C/E/F — Safe Feed Sync, Fail-Closed Retailer Permissions & Visual Rights Governance.

Zero new dependencies, zero new migrations, zero live retailer downloads.
- Streaming CSV & XXE-safe XML parsing (explicitly rejects <!DOCTYPE / <!ENTITY / external entities).
- Partial or failed feeds NEVER trigger mass withdrawal of existing products.
- Unknown retailer permissions always fail closed (`False`).
- Myntra: original-only images (no thumbnail, resize, format conversion, crop, bg removal, AI edit, or try-on).
- Admitad: preserves pre-affiliated feed links verbatim (never shortens/rewrites).
- Amazon: zero price-history retention; short links only; mobile app unapproved by default.
"""

from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any, Optional

_XML_UNSAFE_RE = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)\b", re.I)

PERMISSION_DIMENSIONS = frozenset({
    "feed_acquisition",
    "product_data_storage",
    "product_data_display",
    "original_image_storage",
    "original_image_display",
    "image_resize_or_modify",
    "ai_attribute_processing",
    "ai_fashion_enrichment",
    "personalized_recommendations",
    "virtual_tryon",
    "price_comparison",
    "price_history_retention",
    "affiliate_link_display",
    "customer_publication",
})


@dataclass(frozen=True)
class RetailerPermissionProfile:
    retailer_id: str
    program_id: str
    approved_ad_space: Optional[str] = None
    allowed_traffic_types: tuple[str, ...] = ()
    permissions: dict[str, bool] = field(default_factory=dict)
    retention_policy: str = "delete_on_termination"
    image_rule: str = "blocked_until_authorized"
    note: str = ""

    def allows(self, dimension: str, *, traffic_type: Optional[str] = None) -> bool:
        if dimension not in PERMISSION_DIMENSIONS:
            return False  # Unknown permission fails closed.
        if traffic_type and traffic_type not in self.allowed_traffic_types:
            return False  # Website/Instagram approval never authorizes mobile_app.
        return self.permissions.get(dimension, False) is True


RETAILER_PERMISSIONS: dict[str, RetailerPermissionProfile] = {
    "amazon_in_assisted": RetailerPermissionProfile(
        retailer_id="amazon_in",
        program_id="amazon_in_associates",
        approved_ad_space=None,
        allowed_traffic_types=(),  # Mobile app not yet approved.
        permissions={
            "feed_acquisition": False,
            "product_data_storage": True,
            "product_data_display": False,
            "original_image_storage": False,
            "original_image_display": False,
            "image_resize_or_modify": False,
            "ai_attribute_processing": True,  # Permitted local OCR evidence only
            "ai_fashion_enrichment": True,
            "personalized_recommendations": False,
            "virtual_tryon": False,
            "price_comparison": False,
            "price_history_retention": False,  # Strictly prohibited
            "affiliate_link_display": False,  # Blocked until mobile app approved + proof
            "customer_publication": False,
        },
        retention_policy="no_amazon_price_history",
        image_rule="no_amazon_image_rehosting",
        note="Short links (link.amazon / amzn.to) only; zero redirect probing.",
    ),
    "admitad_myntra": RetailerPermissionProfile(
        retailer_id="myntra",
        program_id="admitad_india_myntra",
        approved_ad_space=None,
        allowed_traffic_types=(),  # Mobile app not yet approved.
        permissions={
            "feed_acquisition": False,
            "product_data_storage": False,
            "product_data_display": False,
            "original_image_storage": False,
            "original_image_display": False,
            "image_resize_or_modify": False,  # Strictly prohibited for Myntra
            "ai_attribute_processing": False,
            "ai_fashion_enrichment": False,
            "personalized_recommendations": False,
            "virtual_tryon": False,
            "price_comparison": False,
            "price_history_retention": False,
            "affiliate_link_display": False,
            "customer_publication": False,
        },
        retention_policy="delete_all_on_termination",
        image_rule="original_only_no_transform",
        note="Myntra native-app orders are not commissionable per Admitad support; preserve feed links verbatim.",
    ),
    "synthetic_authorized_feed": RetailerPermissionProfile(
        retailer_id="synthetic_retailer",
        program_id="synthetic_test_program",
        approved_ad_space="test_mobile_app",
        allowed_traffic_types=("mobile_app",),
        permissions={
            "feed_acquisition": True,
            "product_data_storage": True,
            "product_data_display": True,
            "original_image_storage": True,
            "original_image_display": True,
            "image_resize_or_modify": True,
            "ai_attribute_processing": True,
            "ai_fashion_enrichment": True,
            "personalized_recommendations": False,
            "virtual_tryon": False,
            "price_comparison": True,
            "price_history_retention": True,
            "affiliate_link_display": True,
            "customer_publication": False,  # Mode 2 founder review still mandatory
        },
        retention_policy="delete_all_on_termination",
        image_rule="authorized_synthetic_fixture",
        note="Test fixture only — never grants real retailer authorization.",
    ),
}


def check_retailer_permission(
    source_id: str,
    dimension: str,
    *,
    traffic_type: Optional[str] = None,
) -> bool:
    prof = RETAILER_PERMISSIONS.get((source_id or "").strip().lower())
    if prof is None:
        return False
    return prof.allows(dimension, traffic_type=traffic_type)


def can_transform_image(source_id: str) -> bool:
    """Strictly False for Myntra and any unknown/unapproved source."""
    return check_retailer_permission(source_id, "image_resize_or_modify")


def _normalize_row(raw: dict[str, Any]) -> dict[str, Any]:
    def _val(*keys: str) -> Optional[str]:
        for k in keys:
            v = raw.get(k)
            if v is not None and str(v).strip() != "":
                return str(v).strip()
        return None

    price_raw = _val("price", "sale_price")
    price = None
    if price_raw is not None:
        try:
            price = float(price_raw)
        except ValueError:
            price = None

    return {
        "source_product_id": _val("id", "source_product_id", "sku", "offer_id"),
        "title": _val("name", "title"),
        "brand": _val("vendor", "brand"),
        "category": _val("category", "primary_category"),
        "price": price,
        "currency": _val("currency") or ("INR" if price is not None else None),
        "available": (_val("available", "in_stock") or "").lower() in ("true", "1", "yes", "in_stock")
        if _val("available", "in_stock") is not None
        else None,
        "affiliate_url": _val("url", "affiliate_url"),  # Preserved verbatim for Admitad feeds.
        "image_url": _val("picture", "image_url"),
        "color": _val("color"),
        "material": _val("material"),
        "size": _val("size"),
    }


def parse_csv_feed(text: str) -> dict[str, Any]:
    """Stream-parse CSV feed rows safely; preserves missing fields as None."""
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    duplicates = 0
    invalid = 0
    reader = csv.DictReader(io.StringIO(text or ""))
    for raw in reader:
        norm = _normalize_row(raw)
        sid = norm["source_product_id"]
        if not sid or not norm["title"]:
            invalid += 1
            continue
        if sid in seen:
            duplicates += 1
            continue
        seen.add(sid)
        items.append(norm)
    return {"items": items, "duplicates": duplicates, "invalid": invalid, "complete": invalid == 0}


def parse_xml_feed(xml_text: str) -> dict[str, Any]:
    """XXE-safe XML feed parser (rejects DTD / external entities explicitly)."""
    if not xml_text or _XML_UNSAFE_RE.search(xml_text):
        raise ValueError("XML DTD or external entities are prohibited.")
    root = ET.fromstring(xml_text)
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    duplicates = 0
    invalid = 0
    for elem in root.iter():
        if elem.tag.lower() not in ("offer", "item", "product"):
            continue
        raw: dict[str, Any] = dict(elem.attrib)
        for child in elem:
            if child.text and child.text.strip():
                raw[child.tag.lower()] = child.text.strip()
        norm = _normalize_row(raw)
        sid = norm["source_product_id"]
        if not sid or not norm["title"]:
            invalid += 1
            continue
        if sid in seen:
            duplicates += 1
            continue
        seen.add(sid)
        items.append(norm)
    return {"items": items, "duplicates": duplicates, "invalid": invalid, "complete": invalid == 0}


def diff_feed_snapshot(
    existing_by_id: dict[str, dict[str, Any]],
    incoming: list[dict[str, Any]],
    *,
    feed_complete: bool,
) -> dict[str, Any]:
    """Incremental feed diff — NEVER marks missing products withdrawn if feed is incomplete."""
    new_items: list[dict[str, Any]] = []
    updated_items: list[dict[str, Any]] = []
    unchanged = 0
    seen_ids: set[str] = set()

    for item in incoming:
        sid = item["source_product_id"]
        seen_ids.add(sid)
        prev = existing_by_id.get(sid)
        if prev is None:
            new_items.append(item)
        elif (
            prev.get("price") != item.get("price")
            or prev.get("available") != item.get("available")
            or prev.get("title") != item.get("title")
        ):
            updated_items.append(item)
        else:
            unchanged += 1

    # Partial/failed feeds MUST NOT trigger mass withdrawal.
    withdrawn_ids = sorted(set(existing_by_id) - seen_ids) if feed_complete else []
    return {
        "new": new_items,
        "updated": updated_items,
        "unchanged": unchanged,
        "withdrawn_ids": withdrawn_ids,
        "mass_withdrawal_suppressed": not feed_complete,
    }
