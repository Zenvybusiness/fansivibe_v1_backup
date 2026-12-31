"""AFC-03A / AFC-03C.1 — Amazon Affiliate Verification, Channel Gate & Customer Offer Gate.

Reuses existing `retailer_offers.affiliate_url`, `retailers.affiliate_network`,
`retailers.affiliate_url_template`, and `catalogue_audit_events`. Zero migrations.
- Never invents/generates affiliate links or probes short-link redirects.
- Never treats caller-supplied expanded_destination_url as independent destination proof.
- Separates server-configured tracking ID from mobile app channel approval (default NOT APPROVED).
- Excludes unverified/unapproved Amazon offers without blocking valid non-Amazon offers.
"""

from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from app.domain.services.source_acquisition import validate_safe_url

_AMAZON_HOSTS = frozenset({"www.amazon.in", "amazon.in", "m.amazon.in"})
_SHORT_HOSTS = frozenset({"amzn.to", "www.amzn.to", "amzn.in", "a.co", "link.amazon"})
_AMAZON_SLUGS = frozenset({"amazon_in", "amazon", "amazon-in", "amazon_india"})
_ASIN_RE = re.compile(r"/(?:dp|gp/product|gp/aw/d|exec/obidos/asin)/([A-Z0-9]{10})(?:[/?#]|$)", re.I)


def is_amazon_url(url: str) -> bool:
    host = (urlparse((url or "").strip()).hostname or "").lower()
    return host in _AMAZON_HOSTS or host in _SHORT_HOSTS


def is_amazon_retailer(retailer_slug: Optional[str], product_url: Optional[str] = None) -> bool:
    slug = str(retailer_slug or "").strip().lower()
    if slug in _AMAZON_SLUGS:
        return True
    return bool(product_url and is_amazon_url(product_url))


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
    require_server_tag: bool = False,
    expected_variant_asin: Optional[str] = None,
    expanded_destination_url: Optional[str] = None,
    founder_confirmed: bool = False,
    independent_destination_verified: bool = False,
    mobile_app_approved: bool = True,
) -> dict[str, Any]:
    """Deterministically verify an Amazon Associates link without fabricating destination proof."""
    orig_asin = extract_amazon_asin(original_product_url)
    base_meta = {
        "original_asin": orig_asin,
        "affiliate_asin": None,
        "tag_found": None,
        "is_short_link": False,
        "destination_verification_level": "unverified",
        "founder_attested": bool(founder_confirmed),
        "independent_destination_verified": bool(independent_destination_verified),
        "mobile_app_approved": bool(mobile_app_approved),
    }

    server_tag = (expected_tag or "").strip() or None
    if require_server_tag and not server_tag:
        return {
            **base_meta,
            "status": "MISSING_TRACKING_ID_CONFIG",
            "customer_eligible": False,
            "reason": "Server-side Amazon Associates tracking ID is not configured.",
        }

    if not affiliate_url or not str(affiliate_url).strip():
        return {
            **base_meta,
            "status": "MISSING_AFFILIATE_LINK",
            "customer_eligible": False,
            "reason": "Amazon affiliate URL is empty.",
        }

    aff = str(affiliate_url).strip()
    ok_url, url_err = validate_safe_url(aff)
    if not ok_url:
        return {
            **base_meta,
            "status": "INVALID_URL",
            "customer_eligible": False,
            "reason": url_err or "Affiliate URL must be a safe HTTPS URL.",
        }

    is_short = is_short_amazon_url(aff)
    base_meta["is_short_link"] = is_short
    target_url = aff

    if is_short:
        if not expanded_destination_url or not str(expanded_destination_url).strip():
            return {
                **base_meta,
                "status": "UNVERIFIED_SHORT_LINK",
                "customer_eligible": False,
                "reason": "Shortened Amazon link cannot be verified solely by domain; destination evidence required.",
            }
        ok_exp, exp_err = validate_safe_url(str(expanded_destination_url).strip())
        if not ok_exp:
            return {
                **base_meta,
                "status": "INVALID_URL",
                "customer_eligible": False,
                "reason": exp_err or "Expanded destination URL is invalid.",
            }
        target_url = str(expanded_destination_url).strip()
        base_meta["destination_verification_level"] = (
            "independent" if independent_destination_verified else "founder_attested"
        )
    else:
        base_meta["destination_verification_level"] = "direct_url"

    parsed = urlparse(target_url)
    if (parsed.hostname or "").lower() not in _AMAZON_HOSTS:
        return {
            **base_meta,
            "status": "INVALID_DESTINATION",
            "customer_eligible": False,
            "reason": f"Destination host '{parsed.hostname}' is not an approved Amazon India host.",
        }

    aff_asin = extract_amazon_asin(target_url)
    base_meta["affiliate_asin"] = aff_asin
    if orig_asin and aff_asin != orig_asin:
        return {
            **base_meta,
            "status": "ASIN_MISMATCH",
            "customer_eligible": False,
            "reason": f"Affiliate ASIN '{aff_asin}' does not match original ASIN '{orig_asin}'.",
        }
    if expected_variant_asin and aff_asin != expected_variant_asin.upper():
        return {
            **base_meta,
            "status": "VARIANT_MISMATCH",
            "customer_eligible": False,
            "reason": f"Affiliate ASIN '{aff_asin}' does not match expected variant ASIN '{expected_variant_asin.upper()}'.",
        }

    qs = parse_qs(parsed.query)
    tag_found = (qs.get("tag") or [None])[0]
    base_meta["tag_found"] = tag_found
    if server_tag and (not tag_found or tag_found.strip().lower() != server_tag.lower()):
        return {
            **base_meta,
            "status": "TAG_MISMATCH",
            "customer_eligible": False,
            "reason": f"Affiliate tag '{tag_found}' does not match expected tag '{server_tag}'.",
        }

    if not founder_confirmed:
        return {
            **base_meta,
            "status": "PENDING_FOUNDER_CONFIRMATION",
            "customer_eligible": False,
            "reason": "Link checks passed; explicit founder confirmation required before customer display.",
        }

    # Short link destination supplied without independent verification stays explicitly unverified.
    if is_short and not independent_destination_verified:
        return {
            **base_meta,
            "status": "FOUNDER_ATTESTED_UNVERIFIED_DESTINATION",
            "customer_eligible": False,
            "reason": "Founder-attested short link saved as draft only; independent destination proof unavailable.",
        }

    if not mobile_app_approved:
        return {
            **base_meta,
            "status": "CHANNEL_NOT_APPROVED",
            "customer_eligible": False,
            "reason": "Amazon mobile application channel approval is not documented; customer display blocked.",
        }

    return {
        **base_meta,
        "status": "VERIFIED",
        "customer_eligible": True,
        "reason": "Verified matching Amazon product, tracking identity, destination proof, and channel approval.",
    }


def filter_customer_eligible_offers(
    offers: list[dict[str, Any]],
    *,
    expected_amazon_tag: Optional[str] = None,
    require_server_tag: bool = False,
    mobile_app_approved: bool = False,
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
        if is_amazon_retailer(slug, orig_url):
            check = verify_amazon_affiliate_link(
                original_product_url=orig_url,
                affiliate_url=offer.get("affiliate_url"),
                expected_tag=expected_amazon_tag,
                require_server_tag=require_server_tag,
                expected_variant_asin=offer.get("expected_variant_asin"),
                expanded_destination_url=offer.get("expanded_destination_url"),
                founder_confirmed=bool(offer.get("founder_confirmed")),
                independent_destination_verified=bool(offer.get("independent_destination_verified")),
                mobile_app_approved=mobile_app_approved,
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
