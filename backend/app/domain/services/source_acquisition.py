"""Unified Retailer Acquisition, Source Capability Registry & Collection Package (WP-03).

Fail-closed by design:
- Publicly accessible retailer websites are NOT enabled for automated collection.
- Only `founder_studio` and `research_package` are enabled without partner credentials.
- Strict HTTPS + SSRF/loopback/private-IP URL validation.
- Preserves original source values; never fabricates missing specs or auto-downloads restricted images.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import ipaddress
from typing import Any, Literal, Optional, Protocol
from urllib.parse import urlparse

COLLECTION_PACKAGE_SCHEMA_VERSION = "1.0"
MAX_PACKAGE_ITEMS = 50
MAX_PACKAGE_BYTES = 2 * 1024 * 1024  # 2 MB JSON guard

AcquisitionMode = Literal[
    "authorized_api",
    "approved_feed",
    "permitted_extract",
    "research_package",
    "founder_studio",
]
RetryClass = Literal["retryable", "non_retryable", "blocked"]


@dataclass(frozen=True)
class SourceCapability:
    source_id: str
    display_name: str
    supported_modes: tuple[AcquisitionMode, ...]
    authorized: bool
    status: Literal["ENABLED", "NOT_CONFIGURED", "BLOCKED_AUTH"]
    allowed_domains: tuple[str, ...]
    supported_categories: tuple[str, ...]
    available_fields: tuple[str, ...]
    image_usage_policy: str
    storage_policy: str
    price_refresh_policy: str
    auth_requirement: str
    rate_limit_rpm: int
    attribution_requirement: str
    blocker_reason: Optional[str] = None


# Fail-closed registry (WP03-A): zero invented credentials or retailer permissions
SOURCE_REGISTRY: dict[str, SourceCapability] = {
    "founder_studio": SourceCapability(
        source_id="founder_studio",
        display_name="Founder Combined Content Studio",
        supported_modes=("founder_studio",),
        authorized=True,
        status="ENABLED",
        allowed_domains=(),
        supported_categories=("Clothing", "Footwear", "Accessories", "Hairstyles", "Beard and grooming", "Complete outfits", "Appearance education and trends"),
        available_fields=("title", "brand", "specs", "variants", "offers", "media", "provenance"),
        image_usage_policy="Founder-verified original or explicitly authorized images only.",
        storage_policy="Private R2 after explicit founder rights confirmation.",
        price_refresh_policy="Manual HTTPS verification (14-day max freshness TTL).",
        auth_requirement="Local HMAC-signed Admin Studio session.",
        rate_limit_rpm=60,
        attribution_requirement="Per-asset provenance metadata required.",
    ),
    "research_package": SourceCapability(
        source_id="research_package",
        display_name="Approved Structured Collection Package (JSON v1.0)",
        supported_modes=("research_package",),
        authorized=True,
        status="ENABLED",
        allowed_domains=(),
        supported_categories=("Clothing", "Footwear", "Accessories", "Hairstyles", "Beard and grooming", "Complete outfits", "Appearance education and trends"),
        available_fields=("title", "brand", "gtin", "article_id", "specs", "variants", "offers", "visual_refs", "evidence"),
        image_usage_policy="References stored as URLs; never auto-downloaded or rehosted.",
        storage_policy="No automatic R2 writes; rights status preserved per ref.",
        price_refresh_policy="Recorded timestamp preserved (14-day TTL enforced).",
        auth_requirement="Local Admin Studio session / operator auth.",
        rate_limit_rpm=30,
        attribution_requirement="Source URL and license label required per visual ref.",
    ),
    "amazon_in": SourceCapability(
        source_id="amazon_in",
        display_name="Amazon India",
        supported_modes=("authorized_api", "approved_feed"),
        authorized=False,
        status="BLOCKED_AUTH",
        allowed_domains=("www.amazon.in", "amazon.in"),
        supported_categories=("Clothing", "Footwear", "Accessories", "Beard and grooming"),
        available_fields=("asin", "title", "brand", "price", "mrp", "availability", "images"),
        image_usage_policy="PA-API / official license terms only; no hotlinking or scraping.",
        storage_policy="Do not copy/rehost images without explicit Amazon license.",
        price_refresh_policy="PA-API cache compliance required (no high-frequency polling).",
        auth_requirement="Amazon PA-API / Creators API credentials & Associates enrollment.",
        rate_limit_rpm=0,
        attribution_requirement="Amazon price/timestamp disclosure required.",
        blocker_reason="No authorized Amazon India API credentials enrolled.",
    ),
    "flipkart": SourceCapability(
        source_id="flipkart",
        display_name="Flipkart",
        supported_modes=("authorized_api", "approved_feed"),
        authorized=False,
        status="BLOCKED_AUTH",
        allowed_domains=("www.flipkart.com", "flipkart.com"),
        supported_categories=("Clothing", "Footwear", "Accessories", "Beard and grooming"),
        available_fields=("fsn", "title", "brand", "price", "mrp", "availability", "images"),
        image_usage_policy="Official Flipkart Affiliate API terms only.",
        storage_policy="No unauthorized image download or rehosting.",
        price_refresh_policy="Per Flipkart API feed SLA.",
        auth_requirement="Flipkart Affiliate API token & account approval.",
        rate_limit_rpm=0,
        attribution_requirement="Flipkart attribution required.",
        blocker_reason="No authorized Flipkart Affiliate API credentials enrolled.",
    ),
    "myntra": SourceCapability(
        source_id="myntra",
        display_name="Myntra",
        supported_modes=("approved_feed", "authorized_api"),
        authorized=False,
        status="NOT_CONFIGURED",
        allowed_domains=("www.myntra.com", "myntra.com"),
        supported_categories=("Clothing", "Footwear", "Accessories"),
        available_fields=("style_id", "title", "brand", "price", "mrp", "sizes", "colors"),
        image_usage_policy="Authorized partner feed / brand permission only.",
        storage_policy="No scraping or unauthorized image rehosting.",
        price_refresh_policy="Per partner feed cadence.",
        auth_requirement="Myntra partner/affiliate network enrollment (e.g. CueLinks/Optimise).",
        rate_limit_rpm=0,
        attribution_requirement="Retailer attribution required.",
        blocker_reason="No authorized Myntra partner feed configured.",
    ),
    "ajio": SourceCapability(
        source_id="ajio",
        display_name="AJIO",
        supported_modes=("approved_feed",),
        authorized=False,
        status="NOT_CONFIGURED",
        allowed_domains=("www.ajio.com", "ajio.com"),
        supported_categories=("Clothing", "Footwear", "Accessories"),
        available_fields=("product_code", "title", "brand", "price", "mrp", "sizes"),
        image_usage_policy="Authorized partner feed only.",
        storage_policy="No scraping or unauthorized rehosting.",
        price_refresh_policy="Per partner feed cadence.",
        auth_requirement="AJIO affiliate/partner enrollment.",
        rate_limit_rpm=0,
        attribution_requirement="Retailer attribution required.",
        blocker_reason="No authorized AJIO feed configured.",
    ),
    "meesho": SourceCapability(
        source_id="meesho",
        display_name="Meesho",
        supported_modes=("approved_feed",),
        authorized=False,
        status="NOT_CONFIGURED",
        allowed_domains=("www.meesho.com", "meesho.com"),
        supported_categories=("Clothing", "Footwear", "Accessories"),
        available_fields=("product_id", "title", "price", "variants"),
        image_usage_policy="Authorized supplier/partner permission only.",
        storage_policy="No scraping or unauthorized rehosting.",
        price_refresh_policy="Per partner feed cadence.",
        auth_requirement="Meesho authorized supplier/partner feed.",
        rate_limit_rpm=0,
        attribution_requirement="Source attribution required.",
        blocker_reason="No authorized Meesho feed configured.",
    ),
    "brand_website": SourceCapability(
        source_id="brand_website",
        display_name="Official Brand Websites",
        supported_modes=("permitted_extract", "approved_feed"),
        authorized=False,
        status="NOT_CONFIGURED",
        allowed_domains=(),
        supported_categories=("Clothing", "Footwear", "Accessories", "Beard and grooming"),
        available_fields=("title", "brand", "article_id", "specs", "variants", "offers"),
        image_usage_policy="Written brand authorization required before rehosting.",
        storage_policy="No automated crawling without explicit permission.",
        price_refresh_policy="Manual HTTPS verification (14-day TTL).",
        auth_requirement="Per-brand written permission allowlist.",
        rate_limit_rpm=0,
        attribution_requirement="Brand attribution required.",
        blocker_reason="No brand domains explicitly allowlisted yet.",
    ),
    "authorized_supplier": SourceCapability(
        source_id="authorized_supplier",
        display_name="Authorized Supplier Feeds",
        supported_modes=("approved_feed",),
        authorized=False,
        status="NOT_CONFIGURED",
        allowed_domains=(),
        supported_categories=("Clothing", "Footwear", "Accessories"),
        available_fields=("sku", "gtin", "title", "brand", "specs", "variants", "price", "media"),
        image_usage_policy="Per supplier license contract.",
        storage_policy="Allowed only with verified license.",
        price_refresh_policy="Per supplier feed SLA.",
        auth_requirement="Signed supplier agreement & feed credentials.",
        rate_limit_rpm=0,
        attribution_requirement="Supplier attribution required.",
        blocker_reason="No supplier feed contract configured.",
    ),
}


def get_source_capability(source_id: str) -> Optional[SourceCapability]:
    return SOURCE_REGISTRY.get((source_id or "").strip().lower())


def list_source_capabilities() -> list[dict[str, Any]]:
    return [asdict(cap) for cap in SOURCE_REGISTRY.values()]


def validate_safe_url(url: str, *, allowed_domains: tuple[str, ...] = ()) -> tuple[bool, Optional[str]]:
    """Enforce HTTPS, reject loopback/private/link-local/metadata IPs, and check domain allowlist."""
    if not url or not isinstance(url, str):
        return False, "URL is empty."
    raw = url.strip()
    if len(raw) > 2000:
        return False, "URL exceeds maximum length (2000)."
    parsed = urlparse(raw)
    if parsed.scheme.lower() != "https":
        return False, "Only HTTPS URLs are permitted."
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "URL missing hostname."
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        return False, "Loopback/local hostnames are rejected."
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False, "Private, loopback, or metadata IP addresses are rejected."
    except ValueError:
        pass
    if allowed_domains and not any(host == d or host.endswith("." + d) for d in allowed_domains):
        return False, f"Domain '{host}' is not in the source allowlist."
    return True, None


class AcquisitionAdapter(Protocol):
    source_id: str

    def capabilities(self) -> SourceCapability: ...
    def validate_ref(self, ref: str) -> tuple[bool, Optional[str]]: ...
    def acquire(self, ref: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class PackageValidationIssue:
    item_index: Optional[int]
    field: str
    code: str
    message: str
    severity: Literal["error", "warning"] = "error"


def validate_collection_package(package: dict[str, Any]) -> dict[str, Any]:
    """Validate a v1.0 JSON collection package (WP03-F) without side effects."""
    issues: list[PackageValidationIssue] = []
    if not isinstance(package, dict):
        return {"valid": False, "schema_version": None, "item_count": 0, "errors": [{"field": "root", "code": "INVALID_PACKAGE", "message": "Package must be a JSON object."}], "warnings": []}

    schema_ver = str(package.get("schema_version") or "").strip()
    if schema_ver != COLLECTION_PACKAGE_SCHEMA_VERSION:
        issues.append(PackageValidationIssue(None, "schema_version", "UNSUPPORTED_SCHEMA", f"Unsupported schema_version '{schema_ver}'; expected '{COLLECTION_PACKAGE_SCHEMA_VERSION}'."))

    source_id = str(package.get("source_id") or "").strip().lower()
    cap = get_source_capability(source_id)
    if cap is None:
        issues.append(PackageValidationIssue(None, "source_id", "UNKNOWN_SOURCE", f"Unknown source_id '{source_id}'."))
    elif not cap.authorized:
        issues.append(PackageValidationIssue(None, "source_id", "SOURCE_NOT_AUTHORIZED", f"Source '{source_id}' is {cap.status}: {cap.blocker_reason}"))

    items = package.get("items")
    if not isinstance(items, list) or len(items) == 0:
        issues.append(PackageValidationIssue(None, "items", "EMPTY_ITEMS", "Package must include a non-empty 'items' array."))
        items = []
    elif len(items) > MAX_PACKAGE_ITEMS:
        issues.append(PackageValidationIssue(None, "items", "TOO_MANY_ITEMS", f"Package exceeds max {MAX_PACKAGE_ITEMS} items."))

    for idx, item in enumerate(items[:MAX_PACKAGE_ITEMS]):
        if not isinstance(item, dict):
            issues.append(PackageValidationIssue(idx, "item", "INVALID_ITEM", "Each item must be an object."))
            continue
        for req in ("source_product_id", "title", "primary_category", "primary_subcategory", "short_description"):
            if not str(item.get(req) or "").strip():
                issues.append(PackageValidationIssue(idx, req, "MISSING_REQUIRED", f"Missing required field '{req}'."))
        # Optional missing-field warnings (never fabricate!)
        for opt in ("brand", "material", "fit", "article_id", "gtin"):
            if not item.get(opt) and not (item.get("specifications") or {}).get(opt):
                issues.append(PackageValidationIssue(idx, opt, "MISSING_OPTIONAL", f"Optional field '{opt}' absent (will remain blank).", severity="warning"))
        for o_idx, offer in enumerate(item.get("offers") or []):
            if isinstance(offer, dict) and offer.get("product_url"):
                ok, err = validate_safe_url(str(offer["product_url"]))
                if not ok:
                    issues.append(PackageValidationIssue(idx, f"offers[{o_idx}].product_url", "UNSAFE_URL", err or "Invalid URL."))
        for m_idx, vref in enumerate(item.get("visual_refs") or []):
            if isinstance(vref, dict) and vref.get("source_url"):
                ok, err = validate_safe_url(str(vref["source_url"]))
                if not ok:
                    issues.append(PackageValidationIssue(idx, f"visual_refs[{m_idx}].source_url", "UNSAFE_URL", err or "Invalid URL."))
                if str(vref.get("rights_status") or "").strip().lower() != "approved_for_public":
                    issues.append(PackageValidationIssue(idx, f"visual_refs[{m_idx}].rights_status", "RIGHTS_UNVERIFIED", "Visual reference is not approved_for_public; kept as non-public reference only.", severity="warning"))

    errors = [asdict(i) for i in issues if i.severity == "error"]
    warnings = [asdict(i) for i in issues if i.severity == "warning"]
    return {
        "valid": len(errors) == 0,
        "schema_version": schema_ver,
        "source_id": source_id,
        "item_count": len(items),
        "errors": errors,
        "warnings": warnings,
    }
