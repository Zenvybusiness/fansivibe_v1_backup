"""AFC-04 — Autonomous Product Information Acquisition & Evidence Engine.

Zero migrations, fail-closed, deterministic-first:
  AFC-03 acquisition task -> source authorization & SSRF/size check
  -> deterministic extraction (feed / JSON-LD / HTML / CSV / JSON)
  -> optional local AI fallback (qwen3-vl:4b-instruct, untrusted observation)
  -> WP-01 normalization -> field_evidence & conflict preservation
  -> WP-03 JSON v1.0 package validation -> AFC-05 visual handoff (no R2 writes).
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import html as html_lib
import io
import ipaddress
import json
import re
import socket
from typing import Any, Callable, Optional

from app.domain.services.fashion_matching import (
    normalize_brand,
    normalize_color,
    normalize_identifier,
    normalize_material,
    normalize_size,
)
from app.domain.services.source_acquisition import (
    COLLECTION_PACKAGE_SCHEMA_VERSION,
    get_source_capability,
    validate_collection_package,
    validate_safe_url,
)

MAX_SOURCE_BYTES = 5 * 1024 * 1024  # 5 MB HTML/JSON/CSV cap
_JSON_LD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.S | re.I,
)
_PRICE_RE = re.compile(r"(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d{1,2})?)", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_FORMULA_PREFIXES = ("=", "+", "-", "@")

_REQUIRED_BY_CATEGORY: dict[str, tuple[str, ...]] = {
    "Clothing": ("brand", "title", "material", "fit", "color"),
    "Footwear": ("brand", "title", "material", "color"),
    "Accessories": ("brand", "title", "color"),
    "Beard and grooming": ("brand", "title"),
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_inr_price(raw: Any) -> Optional[float]:
    """Parse Indian currency strings safely (never fabricates a price)."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return round(float(raw), 2) if raw >= 0 else None
    text = str(raw).strip()
    if not text:
        return None
    m = _PRICE_RE.search(text)
    if not m:
        return None
    try:
        val = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    return round(val, 2) if val >= 0 else None


def _sanitize_cell(value: Any) -> str:
    text = html_lib.unescape(str(value or "")).strip()
    if text and text[0] in _FORMULA_PREFIXES and not re.match(r"^-?\d+(\.\d+)?$", text):
        return "'" + text
    return text


def validate_url_with_dns(
    url: str,
    *,
    allowed_domains: tuple[str, ...] = (),
    resolver: Optional[Callable[[str], list[str]]] = None,
) -> tuple[bool, Optional[str]]:
    """Extend WP-03 validate_safe_url with DNS private/metadata IP checks."""
    ok, err = validate_safe_url(url, allowed_domains=allowed_domains)
    if not ok:
        return False, err
    from urllib.parse import urlparse

    host = (urlparse(url.strip()).hostname or "").strip().lower()
    if not host:
        return False, "Missing hostname."
    if resolver is not None:
        ips = resolver(host)
    else:
        try:
            infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            ips = list({info[4][0] for info in infos})
        except OSError:
            return False, f"DNS resolution failed for '{host}'."
    for ip_str in ips:
        try:
            ip = ipaddress.ip_address(ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False, f"Resolved IP '{ip_str}' is forbidden (private/loopback/metadata)."
        except ValueError:
            continue
    return True, None


def _make_evidence(
    *,
    field_name: str,
    raw_value: Any,
    normalized_value: Any,
    source_id: str,
    source_url: str,
    observed_at: str,
    extraction_method: str,
    evidence_location: str,
    verification_status: str = "verified_source",
    confidence: str = "high",
) -> dict[str, Any]:
    return {
        "field_name": field_name,
        "raw_value": raw_value,
        "normalized_value": normalized_value,
        "source_id": source_id,
        "source_url": source_url,
        "observed_at": observed_at,
        "extraction_method": extraction_method,
        "evidence_location": evidence_location,
        "verification_status": verification_status,
        "confidence": confidence,
        "conflicts": [],
    }


def merge_field_evidence(
    existing: dict[str, dict[str, Any]],
    incoming: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Preserve conflicting observations side-by-side; never silently overwrite."""
    merged = {k: dict(v) for k, v in existing.items()}
    conflicts: list[dict[str, Any]] = []
    for field, inc in incoming.items():
        if field not in merged:
            merged[field] = dict(inc)
            continue
        cur = merged[field]
        cur_val = cur.get("normalized_value")
        inc_val = inc.get("normalized_value")
        if cur_val in (None, "") and inc_val not in (None, ""):
            merged[field] = dict(inc)
        elif cur_val not in (None, "") and inc_val not in (None, "") and str(cur_val) != str(inc_val):
            conflict_entry = {
                "field": field,
                "existing_raw": cur.get("raw_value"),
                "existing_source": cur.get("source_id"),
                "incoming_raw": inc.get("raw_value"),
                "incoming_source": inc.get("source_id"),
            }
            cur_conflicts = list(cur.get("conflicts") or [])
            cur_conflicts.append(conflict_entry)
            cur["conflicts"] = cur_conflicts
            cur["verification_status"] = "conflict"
            conflicts.append(conflict_entry)
    return merged, conflicts


def _norm_field(name: str, raw: Any) -> Any:
    if raw is None or raw == "":
        return None
    if name == "brand":
        return normalize_brand(str(raw))
    if name == "material":
        return normalize_material(str(raw))
    if name == "color":
        return normalize_color(str(raw))
    if name == "size":
        return normalize_size(str(raw))
    if name in ("article_id", "gtin", "sku"):
        return normalize_identifier(str(raw))
    if name in ("price", "mrp"):
        return parse_inr_price(raw)
    return _TAG_RE.sub(" ", str(raw)).strip()


def extract_from_json_ld(
    html_or_json: str,
    *,
    source_id: str,
    source_url: str,
    observed_at: Optional[str] = None,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Deterministically extract schema.org/Product JSON-LD without executing scripts."""
    ts = observed_at or _utc_now()
    product_obj: Optional[dict[str, Any]] = None

    raw_blobs = _JSON_LD_RE.findall(html_or_json)
    if not raw_blobs and html_or_json.strip().startswith(("{", "[")):
        raw_blobs = [html_or_json.strip()]

    for blob in raw_blobs:
        try:
            parsed = json.loads(blob.strip())
        except json.JSONDecodeError:
            continue
        candidates = parsed if isinstance(parsed, list) else [parsed]
        for obj in candidates:
            if isinstance(obj, dict) and str(obj.get("@type") or "").lower() == "product":
                product_obj = obj
                break
        if product_obj:
            break

    if not product_obj:
        raise ValueError("No valid schema.org/Product JSON-LD found.")

    brand_raw = product_obj.get("brand")
    brand = brand_raw.get("name") if isinstance(brand_raw, dict) else brand_raw
    offers_raw = product_obj.get("offers")
    offer = offers_raw[0] if isinstance(offers_raw, list) and offers_raw else (offers_raw if isinstance(offers_raw, dict) else {})
    images_raw = product_obj.get("image")
    images = [images_raw] if isinstance(images_raw, str) else (images_raw if isinstance(images_raw, list) else [])

    avail_raw = str(offer.get("availability") or "")
    in_stock: Optional[bool] = (
        True if "instock" in avail_raw.lower()
        else False if "outofstock" in avail_raw.lower()
        else None
    )

    fields: dict[str, Any] = {
        "title": product_obj.get("name"),
        "brand": brand,
        "short_description": _TAG_RE.sub(" ", str(product_obj.get("description") or "")).strip() or None,
        "article_id": product_obj.get("sku") or product_obj.get("mpn"),
        "gtin": product_obj.get("gtin13") or product_obj.get("gtin"),
        "color": product_obj.get("color"),
        "material": product_obj.get("material"),
        "price": parse_inr_price(offer.get("price")),
        "currency": offer.get("priceCurrency") or "INR",
        "in_stock": in_stock,
        "product_url": source_url,
        "image_urls": [u for u in images if isinstance(u, str) and u.startswith("https://")],
    }
    evidence: dict[str, dict[str, Any]] = {}
    for k in ("title", "brand", "article_id", "gtin", "color", "material", "price"):
        v = fields.get(k)
        if v is not None and v != "":
            evidence[k] = _make_evidence(
                field_name=k,
                raw_value=v,
                normalized_value=_norm_field(k, v),
                source_id=source_id,
                source_url=source_url,
                observed_at=ts,
                extraction_method="deterministic_json_ld",
                evidence_location=f"jsonld.{k}",
            )
    return fields, evidence


def extract_from_structured_feed(
    record: dict[str, Any],
    *,
    source_id: str,
    source_url: str,
    observed_at: Optional[str] = None,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Extract normalized product fields from an authorized structured JSON/feed object."""
    if not isinstance(record, dict):
        raise ValueError("Structured feed record must be a JSON object.")
    ts = observed_at or _utc_now()
    specs = record.get("specifications") if isinstance(record.get("specifications"), dict) else {}
    fields: dict[str, Any] = {
        "title": record.get("title"),
        "brand": record.get("brand"),
        "short_description": record.get("short_description") or record.get("description"),
        "article_id": record.get("article_id") or record.get("mpn"),
        "gtin": record.get("gtin"),
        "material": record.get("material") or specs.get("material"),
        "fit": record.get("fit") or specs.get("fit"),
        "pattern": record.get("pattern") or specs.get("pattern"),
        "color": record.get("color") or specs.get("color"),
        "price": parse_inr_price(record.get("price") if record.get("price") is not None else record.get("price_inr")),
        "mrp": parse_inr_price(record.get("mrp") if record.get("mrp") is not None else record.get("mrp_inr")),
        "currency": record.get("currency") or "INR",
        "in_stock": record.get("in_stock"),
        "seller": record.get("seller"),
        "product_url": record.get("product_url") or source_url,
        "variants": list(record.get("variants") or []),
        "image_urls": [u for u in (record.get("image_urls") or []) if isinstance(u, str) and u.startswith("https://")],
    }
    evidence: dict[str, dict[str, Any]] = {}
    for k in ("title", "brand", "article_id", "gtin", "material", "fit", "pattern", "color", "price", "mrp"):
        v = fields.get(k)
        if v is not None and v != "":
            evidence[k] = _make_evidence(
                field_name=k,
                raw_value=v,
                normalized_value=_norm_field(k, v),
                source_id=source_id,
                source_url=source_url,
                observed_at=ts,
                extraction_method="structured_feed",
                evidence_location=f"feed.{k}",
            )
    return fields, evidence


def extract_from_supplier_csv(
    csv_text: str,
    *,
    source_id: str = "research_package",
    source_url: str = "https://supplier.local/import.csv",
    observed_at: Optional[str] = None,
) -> list[tuple[dict[str, Any], dict[str, dict[str, Any]]]]:
    """Parse authorized supplier CSV rows with formula-injection neutralization."""
    if len(csv_text.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise ValueError("CSV exceeds maximum allowed size (5 MB).")
    reader = csv.DictReader(io.StringIO(csv_text))
    rows: list[tuple[dict[str, Any], dict[str, dict[str, Any]]]] = []
    for raw_row in reader:
        cleaned = {k.strip().lower(): _sanitize_cell(v) for k, v in raw_row.items() if k}
        rows.append(extract_from_structured_feed(cleaned, source_id=source_id, source_url=source_url, observed_at=observed_at))
    return rows


def acquire_from_task(
    task: dict[str, Any],
    *,
    source_payload: Any = None,
    source_kind: str = "json_ld",
    authorized: bool = False,
    category: str = "Clothing",
    subcategory: str = "Shirts",
    max_bytes: int = MAX_SOURCE_BYTES,
    dns_resolver: Optional[Callable[[str], list[str]]] = None,
    vision_extractor: Optional[Callable[[bytes], dict[str, Any]]] = None,
    screenshot_bytes: Optional[bytes] = None,
    existing_evidence: Optional[dict[str, dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Execute AFC-04 acquisition for one AFC-03 acquisition task (draft-only, no R2 writes)."""
    source_id = str(task.get("source_id") or "").strip().lower()
    source_url = str(task.get("source_url") or "").strip()
    now = _utc_now()

    cap = get_source_capability(source_id)
    is_authorized = authorized or (cap is not None and cap.authorized)
    if not is_authorized:
        return {
            "acquisition_task_id": task.get("acquisition_task_id"),
            "status": "SOURCE_BLOCKED",
            "package": None,
            "package_validation": None,
            "field_evidence": {},
            "conflicts": [],
            "missing_fields": list(task.get("required_product_facts") or []),
            "visual_handoff": [],
            "errors": [{"code": "SOURCE_NOT_AUTHORIZED", "message": f"Source '{source_id}' is not authorized for acquisition."}],
            "auto_publish_allowed": False,
        }

    ok_url, url_err = validate_url_with_dns(source_url, resolver=dns_resolver)
    if not ok_url:
        return {
            "acquisition_task_id": task.get("acquisition_task_id"),
            "status": "INVALID_SOURCE_DATA",
            "package": None,
            "package_validation": None,
            "field_evidence": {},
            "conflicts": [],
            "missing_fields": list(task.get("required_product_facts") or []),
            "visual_handoff": [],
            "errors": [{"code": "UNSAFE_URL", "message": url_err or "Unsafe URL."}],
            "auto_publish_allowed": False,
        }

    # Size limit guard
    if isinstance(source_payload, str) and len(source_payload.encode("utf-8")) > max_bytes:
        return {
            "acquisition_task_id": task.get("acquisition_task_id"),
            "status": "RESOURCE_LIMIT_REACHED",
            "package": None,
            "package_validation": None,
            "field_evidence": {},
            "conflicts": [],
            "missing_fields": list(task.get("required_product_facts") or []),
            "visual_handoff": [],
            "errors": [{"code": "RESPONSE_TOO_LARGE", "message": f"Payload exceeds {max_bytes} bytes."}],
            "auto_publish_allowed": False,
        }

    try:
        if source_kind == "json_ld":
            fields, evidence = extract_from_json_ld(str(source_payload or ""), source_id=source_id, source_url=source_url, observed_at=now)
        elif source_kind == "structured_feed":
            fields, evidence = extract_from_structured_feed(source_payload, source_id=source_id, source_url=source_url, observed_at=now)
        elif source_kind == "supplier_csv":
            rows = extract_from_supplier_csv(str(source_payload or ""), source_id=source_id, source_url=source_url, observed_at=now)
            if not rows:
                raise ValueError("CSV contained zero product rows.")
            fields, evidence = rows[0]
        else:
            raise ValueError(f"Unsupported source_kind '{source_kind}'.")
    except Exception as exc:
        return {
            "acquisition_task_id": task.get("acquisition_task_id"),
            "status": "INVALID_SOURCE_DATA",
            "package": None,
            "package_validation": None,
            "field_evidence": {},
            "conflicts": [],
            "missing_fields": list(task.get("required_product_facts") or []),
            "visual_handoff": [],
            "errors": [{"code": "EXTRACTION_FAILED", "message": str(exc)[:200]}],
            "auto_publish_allowed": False,
        }

    # Optional local AI fallback for unresolved unstructured screenshot evidence (never overwrites verified facts!)
    if vision_extractor is not None and screenshot_bytes is not None:
        ocr_res = vision_extractor(screenshot_bytes)
        if isinstance(ocr_res, dict) and ocr_res.get("ok"):
            ocr_ev = ocr_res.get("field_evidence") or {}
            evidence, _ = merge_field_evidence(evidence, ocr_ev)
            for k, v in (ocr_res.get("fields") or {}).items():
                if (fields.get(k) is None or fields.get(k) == "") and v not in (None, ""):
                    fields[k] = v

    conflicts: list[dict[str, Any]] = []
    if existing_evidence:
        evidence, conflicts = merge_field_evidence(existing_evidence, evidence)

    required = _REQUIRED_BY_CATEGORY.get(category, ("brand", "title"))
    missing = [f for f in required if fields.get(f) in (None, "")]

    variants = list(fields.get("variants") or [])
    if not variants and fields.get("color"):
        variants = [{"color": str(fields["color"]), "size": "", "sku": str(fields.get("article_id") or "")}]

    visual_refs = []
    visual_handoff = []
    for idx, img_url in enumerate(fields.get("image_urls") or []):
        role = "primary" if idx == 0 else "detail"
        visual_refs.append({
            "source_url": img_url,
            "asset_role": role,
            "rights_status": "rights_check_required",
            "attribution_text": f"Reference from {source_id} (AFC-05 rights check required; no rehosting).",
        })
        visual_handoff.append({
            "source_url": img_url,
            "source_id": source_id,
            "candidate_id": task.get("candidate_id"),
            "variant_id": None,
            "intended_role": role,
            "rights_status": "rights_check_required",
            "allow_r2_upload": False,
        })

    # Package source_id stays WP-03 compatible ("research_package" for drafts when source isn't enabled directly)
    pkg_source_id = source_id if (cap is not None and cap.authorized) else "research_package"
    item = {
        "source_product_id": str(fields.get("article_id") or task.get("candidate_id") or "UNKNOWN"),
        "primary_category": category,
        "primary_subcategory": subcategory,
        "title": str(fields.get("title") or ""),
        "brand": str(fields.get("brand") or ""),
        "article_id": str(fields.get("article_id") or ""),
        "gtin": str(fields.get("gtin") or ""),
        "short_description": str(fields.get("short_description") or f"Acquired from {source_id} (pending verification)."),
        "specifications": {
            k: fields[k]
            for k in ("material", "fit", "pattern", "color", "seller", "mrp")
            if fields.get(k) not in (None, "")
        },
        "variants": variants,
        "offers": [{
            "retailer_slug": source_id,
            "product_url": source_url,
            "price": fields.get("price"),
            "currency": fields.get("currency") or "INR",
            "in_stock": fields.get("in_stock"),
            "last_checked_at": now,
        }],
        "visual_refs": visual_refs,
        "field_evidence": evidence,
        "conflicts": conflicts,
        "missing_fields": missing,
    }
    package = {
        "schema_version": COLLECTION_PACKAGE_SCHEMA_VERSION,
        "source_id": pkg_source_id,
        "items": [item],
    }
    validation = validate_collection_package(package)

    if conflicts:
        status = "CONFLICT_REVIEW_REQUIRED"
    elif not validation["valid"]:
        status = "INVALID_SOURCE_DATA"
    elif missing or fields.get("price") is None:
        status = "PARTIAL"
    else:
        status = "ACQUIRED"

    return {
        "acquisition_task_id": task.get("acquisition_task_id"),
        "status": status,
        "package": package,
        "package_validation": validation,
        "field_evidence": evidence,
        "conflicts": conflicts,
        "missing_fields": missing,
        "visual_handoff": visual_handoff,
        "errors": validation["errors"],
        "auto_publish_allowed": False,
    }
