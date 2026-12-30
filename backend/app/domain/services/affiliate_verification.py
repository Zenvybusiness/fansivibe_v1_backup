"""AFC-03A — Manual Amazon Affiliate Verification & Customer Offer Gate (zero migrations).

Reuses existing `retailer_offers.affiliate_url`, `retailers.affiliate_network`,
`retailers.affiliate_url_template`, and `catalogue_audit_events`.
- Never invents/generates affiliate links.
- Never treats shortened links (amzn.to / amzn.in) as verified without matching destination ASIN.
- Never prioritizes retailers by commission.
- Excludes unverified Amazon offers without blocking otherwise eligible products that carry valid non-Amazon offers.
"""

from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from app.domain.services.source_acquisition import validate_safe_url

_AMAZON_HOSTS = frozenset({"www.amazon.in", "amazon.in", "m.amazon.in"})
_SHORT_HOSTS = frozenset({"amzn.to", "www.amzn.to", "amzn.in", "a.co"})
_ASIN_RE = re.compile(r"/(?:dp|gp/product|gp/aw/d|exec/obidos/asin)/([A-Z0-9]{10})(?:[/?#]|$)", re.I)


def is_amazon_url(url: str) -> bool:
    host = (urlparse((url or "").strip()).hostname or "").lower()
    return host in _AMAZON_HOSTS or host in _SHORT_HOSTS


def is_short_amazon_url(url: str) -> bool:
    host = (urlparse((url or "").strip()).hostname or "").lower()
    return host in _SHORT_HOSTS


def extract_amazon_asin(url: str) -> Optional[str]:
    """Extract canonical 10-char Amazon ASIN from a standard product URL."""
    if not url:
        return None
    m = _ASIN_RE.search(url.strip())
    return m.group(1).upper() if m else None


def verify_amazon_affiliate_link(
    *,
    original_product_url: str,
    affiliate_url: Optional[str],
    expected_tag: Optional[str] = None,
    expected_variant_asin: Optional[str] = None,
    expanded_destination_url: Optional[str] = None,
    founder_confirmed: bool = False,
) -> dict[str, Any]:
    """Deterministically verify a founder-pasted Amazon Associates link (never fabricates proof)."""
    if not affiliate_url or not str(affiliate_url).strip():
        return {
            "status": "MISSING_AFFILIATE_LINK",
            "customer_eligible": False,
            "reason": "Amazon affiliate URL is empty.",
            "original_asin": extract_amazon_asin(original_product_url),
            "affiliate_asin": None,
            "tag_found": None,
        }

    aff = str(affiliate_url).strip()
    ok_url, url_err = validate_safe_url(aff)
    if not ok_url:
        return {
            "status": "INVALID_URL",
            "customer_eligible": False,
            "reason": url_err or "Affiliate URL must be a safe HTTPS URL.",
            "original_asin": extract_amazon_asin(original_product_url),
            "affiliate_asin": None,
            "tag_found": None,
        }

    orig_asin = extract_amazon_asin(original_product_url)
    target_url = aff

    if is_short_amazon_url(aff):
        if not expanded_destination_url or not str(expanded_destination_url).strip():
            return {
                "status": "UNVERIFIED_SHORT_LINK",
                "customer_eligible": False,
                "reason": "Shortened Amazon link cannot be verified solely by domain; supply expanded destination URL.",
                "original_asin": orig_asin,
                "affiliate_asin": None,
                "tag_found": None,
            }
        ok_exp, exp_err = validate_safe_url(str(expanded_destination_url).strip())
        if not ok_exp:
            return {
                "status": "INVALID_URL",
                "customer_eligible": False,
                "reason": exp_err or "Expanded destination URL is invalid.",
                "original_asin": orig_asin,
                "affiliate_asin": None,
                "tag_found": None,
            }
        target_url = str(expanded_destination_url).strip()

    parsed = urlparse(target_url)
    if (parsed.hostname or "").lower() not in _AMAZON_HOSTS:
        return {
            "status": "INVALID_DESTINATION",
            "customer_eligible": False,
            "reason": f"Destination host '{parsed.hostname}' is not an approved Amazon India host.",
            "original_asin": orig_asin,
            "affiliate_asin": None,
            "tag_found": None,
        }

    aff_asin = extract_amazon_asin(target_url)
    if orig_asin and aff_asin != orig_asin:
        return {
            "status": "ASIN_MISMATCH",
            "customer_eligible": False,
            "reason": f"Affiliate ASIN '{aff_asin}' does not match original ASIN '{orig_asin}'.",
            "original_asin": orig_asin,
            "affiliate_asin": aff_asin,
            "tag_found": None,
        }
    if expected_variant_asin and aff_asin != expected_variant_asin.upper():
        return {
            "status": "VARIANT_MISMATCH",
            "customer_eligible": False,
            "reason": f"Affiliate ASIN '{aff_asin}' does not match expected variant ASIN '{expected_variant_asin.upper()}'.",
            "original_asin": orig_asin,
            "affiliate_asin": aff_asin,
            "tag_found": None,
        }

    qs = parse_qs(parsed.query)
    tag_found = (qs.get("tag") or [None])[0]
    if expected_tag and (not tag_found or tag_found.strip().lower() != expected_tag.strip().lower()):
        return {
            "status": "TAG_MISMATCH",
            "customer_eligible": False,
            "reason": f"Affiliate tag '{tag_found}' does not match expected tag '{expected_tag}'.",
            "original_asin": orig_asin,
            "affiliate_asin": aff_asin,
            "tag_found": tag_found,
        }

    if not founder_confirmed:
        return {
            "status": "PENDING_FOUNDER_CONFIRMATION",
            "customer_eligible": False,
            "reason": "Link checks passed; explicit founder confirmation required before customer display.",
            "original_asin": orig_asin,
            "affiliate_asin": aff_asin,
            "tag_found": tag_found,
        }

    return {
        "status": "VERIFIED",
        "customer_eligible": True,
        "reason": "Verified matching Amazon product, tracking identity, and explicit founder confirmation.",
        "original_asin": orig_asin,
        "affiliate_asin": aff_asin,
        "tag_found": tag_found,
    }


def filter_customer_eligible_offers(
    offers: list[dict[str, Any]],
    *,
    expected_amazon_tag: Optional[str] = None,
    rights_takedown: bool = False,
) -> dict[str, Any]:
    """Separate customer-facing buying offers from excluded/unverified ones without blocking valid products."""
    if rights_takedown:
        return {
            "eligible_offers": [],
            "excluded_offers": [{"offer": o, "reason": "rights_takedown"} for o in offers],
            "commercial_blocked": True,
        }

    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for offer in offers:
        slug = str(offer.get("retailer_slug") or "").strip().lower()
        orig_url = str(offer.get("product_url") or "").strip()
        if slug in ("amazon_in", "amazon") or is_amazon_url(orig_url):
            check = verify_amazon_affiliate_link(
                original_product_url=orig_url,
                affiliate_url=offer.get("affiliate_url"),
                expected_tag=expected_amazon_tag,
                expected_variant_asin=offer.get("expected_variant_asin"),
                expanded_destination_url=offer.get("expanded_destination_url"),
                founder_confirmed=bool(offer.get("founder_confirmed")),
            )
            if check["customer_eligible"]:
                eligible.append({**offer, "buy_url": offer["affiliate_url"], "verification_status": "VERIFIED"})
            else:
                excluded.append({"offer": offer, "reason": check["status"], "detail": check["reason"]})
        else:
            ok_std, std_err = validate_safe_url(orig_url)
            if ok_std:
                buy_url = offer.get("affiliate_url") or orig_url
                eligible.append({**offer, "buy_url": buy_url, "verification_status": "STANDARD_HTTPS"})
            else:
                excluded.append({"offer": offer, "reason": "INVALID_URL", "detail": std_err})

    return {
        "eligible_offers": eligible,
        "excluded_offers": excluded,
        "commercial_blocked": len(eligible) == 0,
    }
