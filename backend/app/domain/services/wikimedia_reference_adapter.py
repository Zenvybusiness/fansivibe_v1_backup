"""AFC-12D — Independent Openly-Licensed Fashion Reference Adapter (Wikimedia Commons API).

Zero unauthorized scraping, zero retailer offers/ASINs/prices, zero duplicate catalogue engines.
Enforces strict per-file license allowlisting (fails closed on NC, ND, missing, or unknown licenses).
"""

from __future__ import annotations

import html
import re
from typing import Any, Callable, Optional

import httpx

WIKIMEDIA_API_URL = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "FansivibeCatalogueResearch/0.1 (noncommercial reference pilot; contact: founder@fansivibe.local)"

_ALLOWED_LICENSE_RE = re.compile(
    r"^(?:cc0|cc[\s-]by(?:\s+sa|-sa)?\s*[0-9.]*|public\s+domain|pd(?:-[a-z0-9-]+)?)$",
    re.I,
)
_BLOCKED_LICENSE_RE = re.compile(r"\b(?:nc|nd|non-?commercial|no-?deriv|fair\s+use|copyright)\b", re.I)
_ALLOWED_MIMES = frozenset({"image/jpeg", "image/png", "image/webp"})
_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    txt = html.unescape(_TAG_RE.sub("", str(raw))).strip()
    return txt or None


def is_license_permitted(license_short_name: Optional[str]) -> bool:
    """Strict fail-closed per-asset license check (rejects NC, ND, missing, or unknown)."""
    val = (license_short_name or "").strip()
    if not val:
        return False
    if _BLOCKED_LICENSE_RE.search(val):
        return False
    return bool(_ALLOWED_LICENSE_RE.match(val))


def discover_wikimedia_references(
    query: str,
    *,
    primary_category: str,
    primary_subcategory: str,
    content_family: str = "B",
    limit: int = 4,
    http_get: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Query official Wikimedia Commons MediaWiki API with per-asset license gating."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": "6",  # File: namespace
        "gsrlimit": str(max(limit * 3, 12)),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": "800",
    }
    getter = http_get or httpx.get
    resp = getter(
        WIKIMEDIA_API_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=20.0,
    )
    resp.raise_for_status()
    data = resp.json()
    pages = (data.get("query") or {}).get("pages") or {}

    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for page in sorted(pages.values(), key=lambda p: p.get("index", 999)):
        if len(accepted) >= limit:
            break
        page_id = str(page.get("pageid") or "")
        title = str(page.get("title") or "").removeprefix("File:").strip()
        if not page_id or page_id in seen_ids:
            continue
        seen_ids.add(page_id)

        infos = page.get("imageinfo") or []
        if not infos:
            rejected.append({"page_id": page_id, "title": title, "reason": "missing_imageinfo"})
            continue
        ii = infos[0]
        mime = str(ii.get("mime") or "").lower()
        if mime not in _ALLOWED_MIMES:
            rejected.append({"page_id": page_id, "title": title, "reason": f"unsupported_mime:{mime}"})
            continue
        ext = ii.get("extmetadata") or {}
        lic = _strip_html((ext.get("LicenseShortName") or {}).get("value"))
        if not is_license_permitted(lic):
            rejected.append({"page_id": page_id, "title": title, "reason": f"license_blocked:{lic or 'missing'}"})
            continue
        artist = _strip_html((ext.get("Artist") or {}).get("value")) or "Unknown contributor"
        desc = _strip_html((ext.get("ImageDescription") or {}).get("value"))
        desc_url = ii.get("descriptionurl")
        img_url = ii.get("url")
        accepted.append({
            "source_id": "wikimedia_commons",
            "source_product_id": f"wikimedia:{page_id}",
            "content_family": content_family,
            "primary_category": primary_category,
            "primary_subcategory": primary_subcategory,
            "title": re.sub(r"\.[a-z0-9]+$", "", title, flags=re.I).replace("_", " ").strip(),
            "short_description": (desc[:240] if desc else f"Openly licensed fashion reference from Wikimedia Commons ({lic})."),
            "license": lic,
            "artist": artist,
            "attribution_text": f"{title} — {artist} via Wikimedia Commons ({lic})",
            "source_page_url": desc_url,
            "image_url": img_url,
            "mime_type": mime,
            "pixel_width": ii.get("width"),
            "pixel_height": ii.get("height"),
            "rights_status": "approved_for_public_attribution_required",
            "retailer_offers": [],  # Noncommercial independent reference — zero offers/ASINs/prices.
        })

    return {
        "query": query,
        "discovered": len(pages),
        "accepted": accepted,
        "rejected": rejected,
    }


def _parse_pages(
    pages: dict[str, Any],
    *,
    primary_category: str,
    primary_subcategory: str,
    content_family: str,
    limit: int,
    seen_ids: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for page in sorted(pages.values(), key=lambda p: p.get("index", p.get("pageid", 999))):
        if len(accepted) >= limit:
            break
        page_id = str(page.get("pageid") or "")
        title = str(page.get("title") or "").removeprefix("File:").strip()
        if not page_id or page_id in seen_ids:
            continue
        seen_ids.add(page_id)
        infos = page.get("imageinfo") or []
        if not infos:
            rejected.append({"page_id": page_id, "title": title, "reason": "missing_imageinfo"})
            continue
        ii = infos[0]
        mime = str(ii.get("mime") or "").lower()
        if mime not in _ALLOWED_MIMES:
            rejected.append({"page_id": page_id, "title": title, "reason": f"unsupported_mime:{mime}"})
            continue
        ext = ii.get("extmetadata") or {}
        lic = _strip_html((ext.get("LicenseShortName") or {}).get("value"))
        if not is_license_permitted(lic):
            rejected.append({"page_id": page_id, "title": title, "reason": f"license_blocked:{lic or 'missing'}"})
            continue
        artist = _strip_html((ext.get("Artist") or {}).get("value")) or "Unknown contributor"
        desc = _strip_html((ext.get("ImageDescription") or {}).get("value"))
        accepted.append({
            "source_id": "wikimedia_commons",
            "source_product_id": f"wikimedia:{page_id}",
            "content_family": content_family,
            "primary_category": primary_category,
            "primary_subcategory": primary_subcategory,
            "title": re.sub(r"\.[a-z0-9]+$", "", title, flags=re.I).replace("_", " ").strip(),
            "short_description": (desc[:240] if desc else f"Openly licensed fashion reference from Wikimedia Commons ({lic})."),
            "license": lic,
            "artist": artist,
            "attribution_text": f"{title} — {artist} via Wikimedia Commons ({lic})",
            "source_page_url": ii.get("descriptionurl"),
            "image_url": ii.get("url"),
            "mime_type": mime,
            "pixel_width": ii.get("width"),
            "pixel_height": ii.get("height"),
            "rights_status": "approved_for_public_attribution_required",
            "retailer_offers": [],
        })
    return accepted, rejected


def discover_wikimedia_category_references(
    category_title: str,
    *,
    primary_category: str,
    primary_subcategory: str,
    content_family: str = "B",
    limit: int = 4,
    max_pages: int = 2,
    http_get: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Discover files via official MediaWiki `generator=categorymembers` with bounded pagination."""
    getter = http_get or httpx.get
    cm_title = category_title if category_title.startswith("Category:") else f"Category:{category_title}"
    seen_ids: set[str] = set()
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    discovered = 0
    cont: Optional[str] = None

    for _ in range(max(1, max_pages)):
        if len(accepted) >= limit:
            break
        params: dict[str, str] = {
            "action": "query",
            "format": "json",
            "generator": "categorymembers",
            "gcmtitle": cm_title,
            "gcmtype": "file",
            "gcmlimit": str(max(limit * 3, 12)),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": "800",
        }
        if cont:
            params["gcmcontinue"] = cont
        resp = getter(WIKIMEDIA_API_URL, params=params, headers={"User-Agent": USER_AGENT}, timeout=20.0)
        resp.raise_for_status()
        data = resp.json()
        pages = (data.get("query") or {}).get("pages") or {}
        discovered += len(pages)
        acc, rej = _parse_pages(
            pages,
            primary_category=primary_category,
            primary_subcategory=primary_subcategory,
            content_family=content_family,
            limit=limit - len(accepted),
            seen_ids=seen_ids,
        )
        accepted.extend(acc)
        rejected.extend(rej)
        cont = (data.get("continue") or {}).get("gcmcontinue")
        if not cont:
            break

    return {
        "category": cm_title,
        "discovered": discovered,
        "accepted": accepted,
        "rejected": rejected,
    }
